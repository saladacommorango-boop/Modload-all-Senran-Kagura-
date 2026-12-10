/* V026: read-only mesh inventory. Not a model LOD override.
   Only bounded F8/auto diagnostic frames on the main immediate context.
   Never map/read GPU buffer contents, retain COM references or replace a draw. */
typedef struct {U ByteWidth,Usage,BindFlags,CPUAccessFlags,MiscFlags,StructureByteStride;} ModelBufferDesc;
_Static_assert(sizeof(ModelBufferDesc)==24,"D3D11_BUFFER_DESC layout");
typedef void(API*ModelBufferDescFn)(P,ModelBufferDesc*);
typedef void(API*ModelVBGetFn)(P,U,U,P*,U*,U*);
typedef void(API*ModelIBGetFn)(P,P*,U*,U*);
typedef void(API*ModelLayoutGetFn)(P,P*);
#define MODEL_TRACE_LIMIT 1024u
static U model_records,model_dropped,model_opaque,model_unavailable;
static void model_trace_reset(void){model_records=model_dropped=model_opaque=model_unavailable=0;}
static int model_trace_enabled(P c){return model_trace&&c&&capturing(c);}
static void model_trace_opaque(P c){if(model_trace_enabled(c))++model_opaque;}
static void model_trace_summary(void){if(!model_trace)return;Line l;frame_line(&l,"MODEL_TRACE_FRAME");num(&l," capture=",captures);num(&l," records=",model_records);num(&l," dropped=",model_dropped);num(&l," opaque=",model_opaque);num(&l," unavailable=",model_unavailable);write_line(&l);}
static U model_buffer_size(P p){ModelBufferDesc d={0};if(p&&(*(P**)p)[10])((ModelBufferDescFn)(*(P**)p)[10])(p,&d);return d.ByteWidth;}
static U64 model_caller_rva(P caller){
#ifdef _WIN32
 P owner=0,exe=GetModuleHandleW(0);if(caller&&exe&&GetModuleHandleExW(6,(const W*)caller,&owner)&&owner==exe&&(U64)caller>=(U64)exe)return (U64)caller-(U64)exe;
#else
 (void)caller;
#endif
 return 0;
}
/* kind: 0 Draw, 1 DrawIndexed, 2 DrawInstanced, 3 DrawIndexedInstanced.
   The range identity is only meaningful within one process. Buffer identities
   can be reused; shaders and ranges do not identify a character/asset. */
static void model_trace_draw(P c,U kind,U count,U first,int base,U instances,U first_instance,P caller){
 if(!model_trace_enabled(c))return;
 if(model_records>=MODEL_TRACE_LIMIT){++model_dropped;return;}
 P*vt=*(P**)c;int indexed=(kind&1)!=0;
 if(!vt[79]||!vt[83]||!vt[78]||!vt[74]||!vt[76]||(indexed&&!vt[80])){++model_unavailable;return;}
 P vb[32]={0},ib=0,layout=0,ps=0,vs=0;U stride[32]={0},offset[32]={0},fmt=0,iboff=0,topo=0;
 ((ModelVBGetFn)vt[79])(c,0,32,vb,stride,offset);
 if(indexed)((ModelIBGetFn)vt[80])(c,&ib,&fmt,&iboff);
 ((GetTopoFn)vt[83])(c,&topo);
 ((ModelLayoutGetFn)vt[78])(c,&layout);
 ((GetPSFn)vt[74])(c,&ps,0,0);((GetPSFn)vt[76])(c,&vs,0,0);
 U ibbytes=model_buffer_size(ib),mask=0,streams=0,slot0=32,bytes0=0;
 U64 binding=mix(mix(mix(mix(0xcbf29ce484222325ULL,(U64)layout),(U64)ib),fmt),iboff);
 binding=mix(binding,ibbytes);
 for(U i=0;i<32;i++)if(vb[i]){U bytes=model_buffer_size(vb[i]);mask|=1u<<i;++streams;
  if(slot0==32){slot0=i;bytes0=bytes;}
  binding=mix(mix(mix(mix(mix(binding,i),(U64)vb[i]),stride[i]),offset[i]),bytes);
 }
 U64 range=mix(mix(mix(mix(mix(binding,topo),indexed),count),first),(U)base);
 U element=fmt==57?2:fmt==42?4:0;
 int range_valid=indexed&&ib&&element&&((U64)iboff+((U64)first+count)*element<=ibbytes);
 Line l;frame_line(&l,"MODEL_DRAW");num(&l," capture=",captures);num(&l," ordinal=",++model_records);num(&l," kind=",kind);num(&l," topology=",topo);num(&l," count=",count);num(&l," first=",first);add(&l," baseVertex=");if(base<0){add(&l,"-");dec(&l,(U64)(-(long long)base));}else dec(&l,(U)base);num(&l," instances=",instances);num(&l," firstInstance=",first_instance);
 hx(&l," binding=",binding);hx(&l," range=",range);ptr(&l," layout=",layout);ptr(&l," vs=",vs);ptr(&l," ps=",ps);ptr(&l," ib=",ib);num(&l," indexFmt=",fmt);num(&l," indexOffset=",iboff);num(&l," indexBytes=",ibbytes);num(&l," indexRangeValid=",range_valid);hx(&l," vertexMask=",mask);num(&l," streams=",streams);
 if(slot0<32){num(&l," firstSlot=",slot0);ptr(&l," vb=",vb[slot0]);num(&l," stride=",stride[slot0]);num(&l," vertexOffset=",offset[slot0]);num(&l," vertexBytes=",bytes0);}
 ptr(&l," caller=",caller);hx(&l," callerRva=",model_caller_rva(caller));write_line(&l);
 release_ref(ib);release_ref(layout);release_ref(ps);release_ref(vs);for(U i=0;i<32;i++)release_ref(vb[i]);
}
