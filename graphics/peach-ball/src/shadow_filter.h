/* V027: selective filtering of the observed RG32_FLOAT field-shadow map.
   Only exact audited pixel shaders with shadowFieldMap at t15/s15.
   Original map, depth map t14, and native shader are never modified.
   One private convolution per eligible live MSAA scene/frame, at 4096^2.
   No support for the enlarged native VSM experiment in this build. */
static const Guid sf_guid={0x1b7138bc,0x8190,0x4fda,{0xa4,0x1e,0x92,0x3c,0xd6,0x2f,0x53,0x74}};
static const struct {U bytes;U64 hash;} sf_known[]={
 {15876,0x6165f24cd4e6c62bULL},{10432,0x66cd288779cb44d0ULL},
 {10300,0xcc01fb9eb75b3649ULL},{16304,0xb1648ec20150bf15ULL},
 {15620,0x5a93c43e406c940fULL},{15712,0xd2b4851cde224e61ULL},
 {16268,0x1eff308ebe05916aULL},{10528,0xdc6ace50d7d3945dULL},
 {10224,0x810164de459507b0ULL},{11140,0xeb921c7b0a361e91ULL}
};
static int sf_known_shader(U size,U64 hash){for(U i=0;i<ARR(sf_known);i++)if(sf_known[i].bytes==size&&sf_known[i].hash==hash)return 1;return 0;}
static U sf_tagged,sf_log_count,sf_bind_logs;
static void shadow_filter_register(P ps,const void*code,SZ size){
 if(!vsm_filter||!ps||!code)return;int candidate=0;for(U i=0;i<ARR(sf_known);i++)if(sf_known[i].bytes==size)candidate=1;if(!candidate)return;
 const unsigned char*b=code;U64 h=0xcbf29ce484222325ULL;for(SZ i=0;i<size;i++)h=mix(h,b[i]);
 if(!sf_known_shader((U)size,h))return;U tag=15;P f=(*(P**)ps)[5];if(f&&OK(((MatSetData)f)(ps,&sf_guid,sizeof(tag),&tag)))__atomic_fetch_add(&sf_tagged,1,__ATOMIC_RELAXED);
}
static const char sf_mild_source[]=
 "Texture2D<float2> m:register(t0);float2 main(float4 p:SV_Position):SV_Target{"
 "uint w,h;m.GetDimensions(w,h);int2 q=int2(p.xy),hi=int2(w,h)-1;"
 "float2 c=m.Load(int3(q,0));float2 a=m.Load(int3(clamp(q+int2(1,0),int2(0,0),hi),0));"
 "float2 b=m.Load(int3(clamp(q-int2(1,0),int2(0,0),hi),0));"
 "float2 d=m.Load(int3(clamp(q+int2(0,1),int2(0,0),hi),0));"
 "float2 e=m.Load(int3(clamp(q-int2(0,1),int2(0,0),hi),0));"
 "float2 v=c*0.5+(a+b+d+e)*0.125;return all(isfinite(v))?v:c;}";
static const char sf_soft_source[]=
 "Texture2D<float2> m:register(t0);float2 main(float4 p:SV_Position):SV_Target{"
 "uint w,h;m.GetDimensions(w,h);int2 q=int2(p.xy),hi=int2(w,h)-1;float2 v=0;"
 "[unroll]for(int y=-1;y<=1;y++){[unroll]for(int x=-1;x<=1;x++){"
 "float k=(x==0?2.0:1.0)*(y==0?2.0:1.0)/16.0;"
 "v+=k*m.Load(int3(clamp(q+int2(x,y),int2(0,0),hi),0));}}"
 "return all(isfinite(v))?v:m.Load(int3(q,0));}";
static struct {P owner,tex,rtv,srv,dc,vs,ps,raster,source;U mode;int attempted,fault;} vsm_field_cache;
static void shadow_filter_frame_end(void){release_ref(vsm_field_cache.source);vsm_field_cache.source=0;vsm_field_cache.attempted=0;}
static void shadow_filter_clear(void){shadow_filter_frame_end();release_ref(vsm_field_cache.rtv);release_ref(vsm_field_cache.srv);release_ref(vsm_field_cache.tex);release_ref(vsm_field_cache.dc);release_ref(vsm_field_cache.vs);release_ref(vsm_field_cache.ps);release_ref(vsm_field_cache.raster);vsm_field_cache.owner=vsm_field_cache.tex=vsm_field_cache.rtv=vsm_field_cache.srv=vsm_field_cache.dc=vsm_field_cache.vs=vsm_field_cache.ps=vsm_field_cache.raster=0;vsm_field_cache.mode=0;vsm_field_cache.fault=0;}
static int sf_desc(P view){if(!view)return 0;P res=0;Tex t={0};U v[8]={0};P*vt=*(P**)view;
 if(!vt[7]||!vt[8])return 0;((GetResourceFn)vt[7])(view,&res);int ok=res&&resource_desc(res,&t);release_ref(res);if(!ok)return 0;((GetViewDescFn)vt[8])(view,v);
 return t.Width==4096&&t.Height==4096&&t.Format==15&&t.MipLevels==1&&t.ArraySize==1&&t.SampleDesc.Count==1&&!t.SampleDesc.Quality&&!t.Usage&&t.BindFlags==0x28&&!t.CPUAccessFlags&&!t.MiscFlags&&v[0]==16&&v[1]==4&&!v[2]&&(v[3]==1||v[3]==~0u);
}
static int sf_prepare(P d,CompileFn compiler){
 if(!d||!compiler||!vsm_filter)return 0;if(vsm_field_cache.owner==d&&vsm_field_cache.mode==vsm_filter&&vsm_field_cache.srv)return 1;
 shadow_filter_clear();vsm_field_cache.attempted=1;vsm_field_cache.owner=d;vsm_field_cache.mode=vsm_filter;P*vt=*(P**)d;
 Tex t={4096,4096,1,1,16,{1,0},0,0x28,0,0};U rv[8]={16,4,0,0,0,0,0,0},sv[8]={16,4,0,1,0,0,0,0};Raster rd={3,1,0,0,0,0,1,0,0,0};
 P df=original(d,27);if(!df)df=vt[27];
 if(!vt[5]||!vt[7]||!vt[9]||!vt[12]||!vt[15]||!vt[22]||!df)goto fail;
 if(!OK(((TexFn)vt[5])(d,&t,0,&vsm_field_cache.tex))||!vsm_field_cache.tex)goto fail;
 if(!OK(((ViewFn)vt[9])(d,vsm_field_cache.tex,(View*)rv,&vsm_field_cache.rtv))||!vsm_field_cache.rtv)goto fail;
 if(!OK(((ViewFn)vt[7])(d,vsm_field_cache.tex,(View*)sv,&vsm_field_cache.srv))||!vsm_field_cache.srv)goto fail;
 if(!OK(((DeferredFn)df)(d,0,&vsm_field_cache.dc))||!vsm_field_cache.dc)goto fail;
 if(!OK(compile_shader(d,compiler,probe_full_vs,"vs_5_0",12,&vsm_field_cache.vs))||!vsm_field_cache.vs)goto fail;
 if(!OK(compile_shader(d,compiler,vsm_filter==1?sf_mild_source:sf_soft_source,"ps_5_0",15,&vsm_field_cache.ps))||!vsm_field_cache.ps)goto fail;
 if(!OK(((StateFn)vt[22])(d,&rd,&vsm_field_cache.raster))||!vsm_field_cache.raster)goto fail;
 message("VSM_FILTER_READY size=4096 privateMiB=128");return 1;
 fail:shadow_filter_clear();vsm_field_cache.attempted=1;vsm_field_cache.fault=1;message("VSM_FILTER_DISABLED prepare failed; original retained");return 0;
}
static int sf_record(P c,P view){P dc=vsm_field_cache.dc,cmd=0;P*vt=*(P**)dc;float vp[6]={0,0,4096,4096,0,1};P empty=0;
 P exec=original(c,58);if(!exec)exec=(*(P**)c)[58];if(!exec)return 0;
 if(!vt[33]||!vt[43]||!vt[44]||!vt[24]||!vt[11]||!vt[9]||!vt[8]||!vt[13]||!vt[114])return 0;
 ((OMFn)vt[33])(dc,1,&vsm_field_cache.rtv,0);((RasterFn)vt[43])(dc,vsm_field_cache.raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);
 ((ShaderSet)vt[11])(dc,vsm_field_cache.vs,0,0);((ShaderSet)vt[9])(dc,vsm_field_cache.ps,0,0);((SetSRVFn)vt[8])(dc,0,1,&view);((DrawFn)vt[13])(dc,3,0);
 ((SetSRVFn)vt[8])(dc,0,1,&empty);((OMFn)vt[33])(dc,0,0,0);
 H hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){release_ref(cmd);return 0;}
 ((ExecuteFn)exec)(c,cmd,1);release_ref(cmd);refresh_context(c);return 1;
}
/* Return an owned original SRV for restoration after the original and replay.
   Cache content only for this frame/first eligible scene. If the engine binds
   a second map, keep it original, do not reuse a differently sourced map. */
static P shadow_filter_begin(P c){
 if(!vsm_filter||native_shadow_size||shadow_installed||compare_active||vsm_field_cache.fault||frames_left||c!=main_ctx||!scene.active||scene.failed||!scene.preview||!scene.owner||scene.n<1||scene.n>2)return 0;
 P*vt=*(P**)c;if(!vt[74]||!vt[73]||!vt[8])return 0;P ps=0;((GetPSFn)vt[74])(c,&ps,0,0);if(!ps)return 0;
 U tag=0,n=sizeof(tag);P get=(*(P**)ps)[4];int tagged=get&&OK(((MatGetData)get)(ps,&sf_guid,&n,&tag))&&n==sizeof(tag)&&tag==15;release_ref(ps);if(!tagged)return 0;
 P view=0;((GetSRVFn)vt[73])(c,15,1,&view);if(!view)return 0;
 if(vsm_field_cache.source){if(vsm_field_cache.source!=view||vsm_field_cache.owner!=scene.owner||vsm_field_cache.mode!=vsm_filter||!scene_safe(c)){release_ref(view);return 0;}}
 else{if(vsm_field_cache.attempted||!sf_desc(view)||!scene_safe(c)){release_ref(view);return 0;}vsm_field_cache.attempted=1;
  if(!sf_prepare(scene.owner,scene_compiler())||!sf_record(c,view)){shadow_filter_clear();vsm_field_cache.attempted=1;vsm_field_cache.fault=1;message("VSM_FILTER_DISABLED record/prepare failed; original retained");release_ref(view);return 0;}
  if(!scene_safe(c)){release_ref(view);return 0;}vsm_field_cache.source=view;((ReleaseFn)(*(P**)view)[1])(view);
  if(sf_log_count<32){++sf_log_count;Line l;start(&l,"VSM_FILTER_ISSUED");num(&l," frame=",frame_id);num(&l," mode=",vsm_filter);num(&l," slot=",15);ptr(&l," original=",view);num(&l," taggedShaders=",sf_tagged);write_line(&l);}
 }
 P set=original(c,8);if(!set)set=(*(P**)c)[8];((SetSRVFn)set)(c,15,1,&vsm_field_cache.srv);
 /* Check actual binding before allowing a draw. Never leave a null or other
    substituted view if D3D rejected the private SRV. */
 P actual=0;((GetSRVFn)(*(P**)c)[73])(c,15,1,&actual);int ok=actual==vsm_field_cache.srv;release_ref(actual);
 if(!ok){((SetSRVFn)set)(c,15,1,&view);release_ref(view);message("VSM_FILTER_SKIPPED replacement binding rejected");return 0;}
 if(sf_bind_logs<32){++sf_bind_logs;Line l;start(&l,"VSM_FILTER_BOUND");num(&l," frame=",frame_id);num(&l," mode=",vsm_filter);num(&l," slot=",15);write_line(&l);}
 return view;
}
static void shadow_filter_end(P c,P old){if(!old)return;P set=original(c,8);if(!set)set=(*(P**)c)[8];((SetSRVFn)set)(c,15,1,&old);release_ref(old);}
