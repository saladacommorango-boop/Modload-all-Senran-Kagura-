/* V018 experimental material-specific AF. Shader-owned metadata has the same
   lifetime as its shader. Only live, validated MSAA geometry is modified; the
   original sampler is restored after both the original draw and its replay.
   Never retain game textures or SRVs. */
#include "dxbc_map.h"
static const Guid mat_guid={0xf3558421,0x629b,0x4e0d,{0x87,0x1e,0x25,0xda,0xe3,0x63,0x10,0xc7}};
typedef H(API*MatSetData)(P,const Guid*,U,const void*);
typedef H(API*MatGetData)(P,const Guid*,U*,void*);
typedef void(API*MatGetSamplers)(P,U,U,P*);
typedef void(API*MatGetSamplerDesc)(P,AASamplerDesc*);
static struct {AASamplerDesc desc;P sampler;} mat_cache[32];static U mat_cache_count;static P mat_device;
static U mat_tagged,mat_changes,mat_log_count;
static void material_register(P ps,const void*code,SZ size){if(!material_af||!ps)return;MaterialMap map;if(dxbc_material_map(code,size,&map)&&(*(P**)ps)[5]&&OK(((MatSetData)(*(P**)ps)[5])(ps,&mat_guid,sizeof(map),&map))){__atomic_fetch_add(&mat_tagged,1,__ATOMIC_RELAXED);}}
static int material_same(const AASamplerDesc*a,const AASamplerDesc*b){const unsigned char*x=(const unsigned char*)a,*y=(const unsigned char*)b;for(U i=0;i<sizeof(*a);i++)if(x[i]!=y[i])return 0;return 1;}
static void material_clear(void){for(U i=0;i<mat_cache_count;i++)release_ref(mat_cache[i].sampler);mat_cache_count=0;mat_device=0;}
static P material_sampler(P d,const AASamplerDesc*desc){if(mat_device!=d){material_clear();mat_device=d;}for(U i=0;i<mat_cache_count;i++)if(material_same(desc,&mat_cache[i].desc))return mat_cache[i].sampler;
 if(mat_cache_count>=ARR(mat_cache))return 0;P f=original(d,23);if(!f)f=(*(P**)d)[23];P new_sampler=0;if(!f||!OK(((SamplerFn)f)(d,desc,&new_sampler))||!new_sampler){release_ref(new_sampler);return 0;}
 mat_cache[mat_cache_count].desc=*desc;mat_cache[mat_cache_count++].sampler=new_sampler;return new_sampler;}
static int material_color_format(U fmt){switch(fmt){case 28:case 29:case 71:case 72:case 74:case 75:case 77:case 78:case 87:case 91:case 98:case 99:return 1;default:return 0;}}
static int material_texture(P view,U*mips){if(!view)return 0;P res=0;U vd[8]={0};Tex td={0};P*vt=*(P**)view;((GetResourceFn)vt[7])(view,&res);int ok=res&&resource_desc(res,&td);if(ok)((GetViewDescFn)vt[8])(view,vd);release_ref(res);
 if(!ok||td.BindFlags!=8||td.CPUAccessFlags||td.MiscFlags||td.ArraySize!=1||td.SampleDesc.Count!=1||td.SampleDesc.Quality||td.Usage>1||td.Width<64||td.Height<64||td.MipLevels<2||vd[1]!=4||vd[2]!=0||!material_color_format(vd[0]))return 0;
 U n=vd[3]==~0u?td.MipLevels:vd[3];if(n<2||n>td.MipLevels)return 0;*mips=n;return 1;}
static int material_desc(const AASamplerDesc*old,U mips,AASamplerDesc*out){if(!material_af||mips<2||(old->filter!=0x15&&old->filter!=0x55)||!af_repeat(old->u)||!af_repeat(old->v)||!(old->minlod>=0.0f&&old->maxlod>=old->minlod)||!(old->bias>=-1.0f&&old->bias<=1.0f))return 0;
 *out=*old;int unlock=material_unlock&&old->minlod==0&&old->maxlod==0;if(!unlock&&old->maxlod<=old->minlod)return 0;
 if(unlock)out->maxlod=(float)(mips-1);if(old->filter!=0x55||old->aniso<material_af){out->filter=0x55;out->aniso=material_af;}/* User detail is a positive hundredth-of-a-mip reduction, bounded to -1.
    Only the same validated material sampler is affected; no global bias. */
 if(material_detail){float bias=old->bias-(float)material_detail*0.01f;out->bias=bias<-1.0f?-1.0f:bias;}
 return unlock||out->filter!=old->filter||out->aniso!=old->aniso||out->bias!=old->bias;}
static void material_begin(P c,MaterialSaved*save){if(!material_af||c!=main_ctx||!scene.active||scene.failed||!scene.preview||frames_left||!scene.owner)return;
 P*vt=*(P**)c;if(!vt[74]||!vt[75]||!vt[73]||!vt[10])return;P ps=0;((GetPSFn)vt[74])(c,&ps,0,0);if(!ps)return;MaterialMap map={0};U size=sizeof(map);P get=(*(P**)ps)[4];int ok=get&&OK(((MatGetData)get)(ps,&mat_guid,&size,&map))&&size==sizeof(map);release_ref(ps);if(!ok||!map.mask||!scene_safe(c))return;
 for(U i=0;i<16;i++){if(!(map.mask&(1u<<i))||map.texture[i]>=128)continue;P sampler=0;((MatGetSamplers)vt[75])(c,i,1,&sampler);if(!sampler)continue;AASamplerDesc desc={0},changed;((MatGetSamplerDesc)(*(P**)sampler)[7])(sampler,&desc);
  P view=0;U mips=0;((GetSRVFn)vt[73])(c,map.texture[i],1,&view);int eligible=material_texture(view,&mips);release_ref(view);
  P replacement=eligible&&material_desc(&desc,mips,&changed)?material_sampler(scene.owner,&changed):0;
  if(replacement){((AASetSlots)vt[10])(c,i,1,&replacement);save->original[i]=sampler;save->mask|=1u<<i;++mat_changes;if(mat_log_count<32){++mat_log_count;Line l;start(&l,"MATERIAL_AF_APPLIED");num(&l," slot=",i);num(&l," texture=",map.texture[i]);num(&l," mips=",mips);num(&l," AF=",changed.aniso);num(&l," unlocked=",changed.maxlod!=desc.maxlod);num(&l," detail=",material_detail);hx(&l," oldBias_bits=",af_float_bits(desc.bias));hx(&l," newBias_bits=",af_float_bits(changed.bias));write_line(&l);}}else release_ref(sampler);
 }
}
static void material_end(P c,MaterialSaved*save){for(U i=0;i<16;i++)if(save->mask&(1u<<i)){((AASetSlots)(*(P**)c)[10])(c,i,1,&save->original[i]);release_ref(save->original[i]);}save->mask=0;}
