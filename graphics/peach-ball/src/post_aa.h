/* V011 independent presentation-time antialiasing. No game shader replacements.
   FXAA: compact directional contrast implementation (Timothy Lottes' method).
   SMAA: original iryoku SMAA 1x HLSL and LUTs installed separately (MIT).
   V021 TEMP: FXAA or SMAA with conservative temporal accumulation; not motion-vector TAA. */
typedef struct { const void *data; U pitch,slice; } AAData;
typedef struct { U bytes,usage,bind,cpu,misc,stride; } AABufferDesc;
typedef struct { U filter,u,v,w; float bias; U aniso,compare; float border[4],minlod,maxlod; } AASamplerDesc;
_Static_assert(sizeof(AAData)==16 && sizeof(AABufferDesc)==24 && sizeof(AASamplerDesc)==52,"D3D11 AA layouts");
typedef H(API*AACreateBuffer)(P,const AABufferDesc*,const AAData*,P*);
typedef void(API*AASetSlots)(P,U,U,P const*);
typedef struct {P tex,srv,rtv;} AATarget;
typedef struct {P device,dc,vs,raster,ps[4],sampler[2],metrics;AATarget src,out,edge,weight,area,search,history,spatial;U w,h,fmt,mode,history_tick,history_resets;int history_valid,history_msaa,history_capture;} AACache;
static AACache aa;
static U64 post_frames;
static int post_previous_msaa;
static int aa_is_smaa(U mode){return mode==2||mode==4;}
static int aa_is_temporal(U mode){return mode==3||mode==4;}
static const char* post_name(U m){switch(m){case 1:return "FXAA";case 2:return "SMAA_1X";case 3:return "TEMPORAL_EXPERIMENTAL";case 4:return "SMAA_TEMPORAL_EXPERIMENTAL";default:return "OFF";}}
static void aa_drop_target(AATarget*t){release_ref(t->rtv);release_ref(t->srv);release_ref(t->tex);*t=(AATarget){0};}
static void post_clear(void){aa_drop_target(&aa.src);aa_drop_target(&aa.out);aa_drop_target(&aa.edge);aa_drop_target(&aa.weight);aa_drop_target(&aa.area);aa_drop_target(&aa.search);aa_drop_target(&aa.history);aa_drop_target(&aa.spatial);release_ref(aa.dc);release_ref(aa.vs);release_ref(aa.raster);for(U i=0;i<ARR(aa.ps);i++)release_ref(aa.ps[i]);for(U i=0;i<2;i++)release_ref(aa.sampler[i]);release_ref(aa.metrics);aa.device=aa.dc=aa.vs=aa.raster=aa.metrics=0;for(U i=0;i<ARR(aa.ps);i++)aa.ps[i]=0;for(U i=0;i<2;i++)aa.sampler[i]=0;aa.w=aa.h=aa.fmt=aa.mode=0;aa.history_valid=aa.history_msaa=aa.history_capture=0;aa.history_tick=aa.history_resets=0;}
static void post_set_mode(U mode){post_clear();post_mode=mode<=4?mode:0;post_frames=0;post_fault=0;Line l;start(&l,"POSTAA_MODE");num(&l," mode=",post_mode);add(&l," name=");add(&l,post_name(post_mode));write_line(&l);}
static void post_reset_history(void){aa.history_valid=0;}
/* Reject stale history after a long presentation gap, a diagnostic frame,
   or a change in whether the protected MSAA actually ran. No motion vectors. */
static void aa_check_history(U now,int msaa_applied){
 if(!aa_is_temporal(aa.mode)||!aa.history_valid)return;
 const char*why=(frames_left||aa.history_capture)?"capture":(U)(now-aa.history_tick)>100?"gap":aa.history_msaa!=msaa_applied?"msaa_change":0;
 if(why){post_reset_history();if(aa.history_resets++<16){Line l;start(&l,"POSTAA_HISTORY_RESET");add(&l," reason=");add(&l,why);write_line(&l);}}
}
static void post_poll_key(void){if(!post_enabled||!post_hotkey){post_key_down=0;return;}int pd=(GetAsyncKeyState((int)post_hotkey)&0x8000)!=0;if(pd&&!post_key_down){Line l;start(&l,"POSTAA_HOTKEY");num(&l," vk=",post_hotkey);write_line(&l);post_set_mode((post_mode+1)%5);hud_note(2);}post_key_down=pd;}
/* Fullscreen pass samples only private copies. Alpha comes from the current
   unfiltered pixel. FXAA never changes flat regions. */
static const char aa_fxaa[]=
 "Texture2D<float4> image:register(t0);SamplerState linearClamp:register(s0);"
 "float lum(float3 c){return dot(c,float3(0.299,0.587,0.114));}"
 "float4 main(float4 p:SV_Position):SV_Target{uint w,h;image.GetDimensions(w,h);float2 r=1.0/float2(w,h),uv=p.xy*r;"
 "float4 c=image.Load(int3(int2(p.xy),0));float m=lum(c.rgb);"
 "float nw=lum(image.SampleLevel(linearClamp,uv+r*float2(-1,-1),0).rgb);"
 "float ne=lum(image.SampleLevel(linearClamp,uv+r*float2(1,-1),0).rgb);"
 "float sw=lum(image.SampleLevel(linearClamp,uv+r*float2(-1,1),0).rgb);"
 "float se=lum(image.SampleLevel(linearClamp,uv+r*float2(1,1),0).rgb);"
 "float lo=min(m,min(min(nw,ne),min(sw,se))),hi=max(m,max(max(nw,ne),max(sw,se)));"
 "if(hi-lo<max(0.035,hi*0.125))return c;"
 "float2 dir=float2((sw+se)-(nw+ne),(nw+sw)-(ne+se));"
 "float reduce=max((nw+ne+sw+se)*0.03125,0.0078125);"
 "dir=clamp(dir/(min(abs(dir.x),abs(dir.y))+reduce),-8.0,8.0)*r;"
 "float3 a=0.5*(image.SampleLevel(linearClamp,uv-dir/6.0,0).rgb+image.SampleLevel(linearClamp,uv+dir/6.0,0).rgb);"
 "float3 b=0.5*a+0.25*(image.SampleLevel(linearClamp,uv-dir*0.5,0).rgb+image.SampleLevel(linearClamp,uv+dir*0.5,0).rgb);"
 "float y=lum(b);return float4((y<lo||y>hi)?a:b,c.a);}";
/* V021: variance-constrained, contrast-aware history blending. The current
   color always lies inside the clipping interval. Alpha is never averaged.
   Still same-position history, so moving edges can retain some ghosting. */
static const char aa_temporal[]=
 "Texture2D<float4> currentFrame:register(t0);Texture2D<float4> historyFrame:register(t1);"
 "float maxc(float3 v){return max(v.x,max(v.y,v.z));}"
 "float4 main(float4 pos:SV_Position):SV_Target{uint w,h;currentFrame.GetDimensions(w,h);int2 p=int2(pos.xy),maxp=int2(w-1,h-1);"
 "float4 c=currentFrame.Load(int3(p,0));float3 old=historyFrame.Load(int3(p,0)).rgb;float3 lo=c.rgb,hi=c.rgb,sum=0,sq=0;"
 "[unroll]for(int y=-1;y<=1;y++){[unroll]for(int x=-1;x<=1;x++){float3 n=currentFrame.Load(int3(clamp(p+int2(x,y),int2(0,0),maxp),0)).rgb;lo=min(lo,n);hi=max(hi,n);sum+=n;sq+=n*n;}}"
 "float3 mean=sum/9.0;float3 sigma=sqrt(max(sq/9.0-mean*mean,0.0));"
 "float3 lower=max(lo,min(c.rgb,mean-1.25*sigma)),upper=min(hi,max(c.rgb,mean+1.25*sigma));"
 "float3 clipped=clamp(old,lower,upper);float d=maxc(abs(old-c.rgb));float outside=maxc(abs(old-clipped));"
 "float threshold=lerp(0.12,0.055,saturate(2.0*maxc(hi-lo)));"
 "float confidence=saturate(1.0-d/threshold)*saturate(1.0-outside/0.025);"
 "return float4(lerp(c.rgb,clipped,0.40*confidence*confidence),c.a);}";
static const char aa_smaa_prefix[]=
 "cbuffer GkarielMetrics:register(b0){float4 gMetrics;};\n"
 "#define SMAA_RT_METRICS gMetrics\n#define SMAA_HLSL_4\n#define SMAA_REPROJECTION 0\n#define SMAA_PREDICATION 0\n";
static const char *const aa_smaa_suffix[3]={
 "\nTexture2D colorInput:register(t0);float4 main(float4 p:SV_Position):SV_Target{float2 uv=p.xy*gMetrics.xy;float4 o[3];SMAAEdgeDetectionVS(uv,o);return float4(SMAALumaEdgeDetectionPS(uv,o,colorInput),0,0);}\n",
 "\nTexture2D edgeInput:register(t0);Texture2D areaInput:register(t1);Texture2D searchInput:register(t2);float4 main(float4 p:SV_Position):SV_Target{float2 uv=p.xy*gMetrics.xy,pix;float4 o[3];SMAABlendingWeightCalculationVS(uv,pix,o);return SMAABlendingWeightCalculationPS(uv,pix,o,edgeInput,areaInput,searchInput,float4(0,0,0,0));}\n",
 "\nTexture2D colorInput:register(t0);Texture2D blendInput:register(t1);float4 main(float4 p:SV_Position):SV_Target{float2 uv=p.xy*gMetrics.xy;float4 o;SMAANeighborhoodBlendingVS(uv,o);float4 c=SMAANeighborhoodBlendingPS(uv,o,colorInput,blendInput);c.a=colorInput.Load(int3(int2(p.xy),0)).a;return c;}\n"};
#define AA_SHADER_CAP 196608u
static char aa_shader_text[AA_SHADER_CAP];
static unsigned char aa_area_data[160*560*2+1],aa_search_data[64*16+1];
#ifdef _WIN32
IMP int API ReadFile(P,void*,U,U*,P);
static U aa_read(const W*name,void*dst,U capacity){W path[1024];U n=0;while(inipath[n])++n;while(n&&inipath[n-1]!='\\'&&inipath[n-1]!='/')--n;if(!n||!join(path,inipath,n,name))return 0;P f=CreateFileW(path,0x80000000,1,0,3,0x80,0);if(f==(P)(U64)-1)return 0;U got=0;int ok=ReadFile(f,dst,capacity,&got,0);CloseHandle(f);return ok?got:0;}
#elif defined(AA_TEST_FILES)
static U aa_read(const W*name,void*dst,U capacity);
#else
/* Unit tests use fake shader creation; no host network or file dependency. */
static U aa_read(const W*name,void*dst,U capacity){(void)name;(void)dst;(void)capacity;return 0;}
#endif
static U aa_text_copy(char*dst,const char*src){U n=0;while(src[n]){dst[n]=src[n];++n;}return n;}
static int aa_compile(P d,CompileFn compiler,const char*source,const char*entry,U slot,P*out){P blob=0,err=0;const char*profile=slot==12?"vs_5_0":"ps_5_0";H hr=compiler(source,cstrlen(source),entry,0,0,"main",profile,0,0,&blob,&err);if(OK(hr)&&blob){P b=((BlobPtr)(*(P**)blob)[3])(blob);SZ n=((BlobSize)(*(P**)blob)[4])(blob);hr=((ShaderFn)(*(P**)d)[slot])(d,b,n,0,out);}else if(OK(hr))hr=FAIL;
 int ok=OK(hr)&&*out;if(!ok){Line l;start(&l,"POSTAA_SHADER_FAIL");add(&l," shader=");add(&l,entry);hx(&l," hr=",(U)hr);if(err){const char*b=((BlobPtr)(*(P**)err)[3])(err);SZ n=((BlobSize)(*(P**)err)[4])(err);add(&l," details=");for(SZ i=0;b&&i<n&&i<360&&l.n<sizeof(l.b)-3;i++){char ch=b[i];if(!ch)break;l.b[l.n++]=(ch=='\r'||ch=='\n')?' ':ch;}}write_line(&l);}release_ref(err);release_ref(blob);return ok;}
/* V022: tiny device-local cache of compiled post-AA shaders, not render targets.
   A slot is tied to one exact source text, profile and device. No stale history. */
#define POST_SHADER_SLOTS 6u
static struct {P shader;U bytes,slot;char source[AA_SHADER_CAP];} post_shader_cache[POST_SHADER_SLOTS];
static P post_shader_device;
static void post_shader_cache_clear(void){for(U i=0;i<POST_SHADER_SLOTS;i++){release_ref(post_shader_cache[i].shader);post_shader_cache[i].shader=0;post_shader_cache[i].bytes=post_shader_cache[i].slot=0;}post_shader_device=0;}
static int aa_compile_cached(P d,CompileFn compiler,const char*source,const char*entry,U slot,U id,P*out){
 U n=(U)cstrlen(source);if(!post_cache_shaders||id>=POST_SHADER_SLOTS||n>=AA_SHADER_CAP)return aa_compile(d,compiler,source,entry,slot,out);
 if(post_shader_device!=d){post_shader_cache_clear();post_shader_device=d;}
 P old=post_shader_cache[id].shader;int same=old&&post_shader_cache[id].slot==slot&&post_shader_cache[id].bytes==n;
 if(same)for(U i=0;i<n;i++)if(post_shader_cache[id].source[i]!=source[i]){same=0;break;}
 if(same){((ReleaseFn)(*(P**)old)[1])(old);*out=old;Line l;start(&l,"POSTAA_SHADER_CACHE_HIT");add(&l," shader=");add(&l,entry);write_line(&l);return 1;}
 release_ref(old);post_shader_cache[id].shader=0;
 if(!aa_compile(d,compiler,source,entry,slot,out))return 0;
 if(!(*(P**)*out)[1])return 1;
 ((ReleaseFn)(*(P**)*out)[1])(*out);post_shader_cache[id].shader=*out;post_shader_cache[id].bytes=n;post_shader_cache[id].slot=slot;
 for(U i=0;i<n;i++)post_shader_cache[id].source[i]=source[i];return 1;
}
static int aa_target(P d,AATarget*t,U w,U h,U fmt,U bind,const AAData*data){Tex td={w,h,1,1,fmt,{1,0},data?1u:0u,bind,0,0};U vd[8]={fmt,4,0,1,0,0,0,0};P*vt=*(P**)d;
 if(!OK(((TexFn)vt[5])(d,&td,data,&t->tex))||!t->tex)return 0;
 if((bind&8)&&(!OK(((ViewFn)vt[7])(d,t->tex,(View*)vd,&t->srv))||!t->srv))return 0;
 if((bind&0x20)&&(!OK(((ViewFn)vt[9])(d,t->tex,(View*)vd,&t->rtv))||!t->rtv))return 0;return 1;}
static int aa_smaa_prepare(P d,CompileFn compiler){static const char*const presets[]={"#define SMAA_PRESET_LOW\n","#define SMAA_PRESET_MEDIUM\n","#define SMAA_PRESET_HIGH\n","#define SMAA_PRESET_ULTRA\n"};U prefix=aa_text_copy(aa_shader_text,aa_smaa_prefix);prefix+=aa_text_copy(aa_shader_text+prefix,presets[smaa_quality<=3?smaa_quality:2]);U n=aa_read(L"GkarielSMAA.hlsl",aa_shader_text+prefix,AA_SHADER_CAP-prefix-4096);if(n<1000||n>=AA_SHADER_CAP-prefix-4096||aa_read(L"GkarielSMAA_Area.bin",aa_area_data,ARR(aa_area_data))!=ARR(aa_area_data)-1||aa_read(L"GkarielSMAA_Search.bin",aa_search_data,ARR(aa_search_data))!=ARR(aa_search_data)-1){message("POSTAA_SMAA_MISSING run INSTALAR_SMAA.cmd before using mode 2");return 0;}
 for(U i=0;i<3;i++){U end=prefix+n+aa_text_copy(aa_shader_text+prefix+n,aa_smaa_suffix[i]);aa_shader_text[end]=0;if(!aa_compile_cached(d,compiler,aa_shader_text,i==0?"smaa_edges":i==1?"smaa_weights":"smaa_blend",15,2+i,&aa.ps[i]))return 0;}
 AAData area={aa_area_data,320,0},search={aa_search_data,64,0};if(!aa_target(d,&aa.area,160,560,49,8,&area)||!aa_target(d,&aa.search,64,16,61,8,&search))return 0;
 return aa_target(d,&aa.edge,aa.w,aa.h,28,0x28,0)&&aa_target(d,&aa.weight,aa.w,aa.h,28,0x28,0);}
static int aa_supported(const Tex*t){return t->Width>0&&t->Height>0&&t->Width<=8192&&t->Height<=8192&&t->ArraySize==1&&t->MipLevels==1&&t->SampleDesc.Count==1&&t->SampleDesc.Quality==0&&t->Usage==0&&(t->Format==28||t->Format==87);}
static int aa_prepare(P d,const Tex*t,U mode,CompileFn compiler){if(aa.dc&&aa.device==d&&aa.w==t->Width&&aa.h==t->Height&&aa.fmt==t->Format&&aa.mode==mode)return 1;U prepare_started=GetTickCount();post_clear();aa.device=d;aa.w=t->Width;aa.h=t->Height;aa.fmt=t->Format;aa.mode=mode;
 if(!compiler)goto fail;P*vt=*(P**)d;
 /* Use original CreateDeferredContext to leave private contexts unhooked. */
 P deferred=original(d,27);if(!deferred)deferred=vt[27];if(!deferred||!OK(((DeferredFn)deferred)(d,0,&aa.dc))||!aa.dc)goto fail;
 /* Explicit rasterizer for the fullscreen triangle. */
 Raster raster={3,1,0,0,0,0,1,0,0,0};
 if(!aa_compile_cached(d,compiler,probe_full_vs,"post_fullscreen_vs",12,0,&aa.vs))goto fail;
 if(!OK(((StateFn)vt[22])(d,&raster,&aa.raster))||!aa.raster)goto fail;
 AASamplerDesc samp={0x14,3,3,3,0,1,1,{0,0,0,0},0,0};
 if(!OK(((StateFn)vt[23])(d,&samp,&aa.sampler[0]))||!aa.sampler[0])goto fail;
 if(aa_is_smaa(mode)){samp.filter=0;if(!OK(((StateFn)vt[23])(d,&samp,&aa.sampler[1]))||!aa.sampler[1])goto fail;float m[4]={1.0f/aa.w,1.0f/aa.h,(float)aa.w,(float)aa.h};AABufferDesc bd={16,1,4,0,0,0};AAData init={m,0,0};if(!OK(((AACreateBuffer)vt[3])(d,&bd,&init,&aa.metrics))||!aa.metrics)goto fail;if(!aa_smaa_prepare(d,compiler))goto fail;}else if(!aa_compile_cached(d,compiler,aa_fxaa,"fxaa",15,1,&aa.ps[0]))goto fail;
 if(aa_is_temporal(mode)&&(!aa_compile_cached(d,compiler,aa_temporal,"temporal_adaptive",15,5,&aa.ps[3])||!aa_target(d,&aa.history,aa.w,aa.h,aa.fmt,8,0)||!aa_target(d,&aa.spatial,aa.w,aa.h,aa.fmt,0x28,0)))goto fail;
 if(!aa_target(d,&aa.src,aa.w,aa.h,aa.fmt,8,0)||!aa_target(d,&aa.out,aa.w,aa.h,aa.fmt,0x28,0))goto fail;
 {Line l;start(&l,"POSTAA_READY");num(&l," mode=",mode);num(&l," w=",aa.w);num(&l," h=",aa.h);num(&l," fmt=",aa.fmt);num(&l," prepareMs=",(U)(GetTickCount()-prepare_started));if(aa_is_smaa(mode))num(&l," smaaQuality=",smaa_quality);if(aa_is_temporal(mode))add(&l," adaptiveHistory=1");write_line(&l);}return 1;
 fail:post_clear();post_shader_cache_clear();return 0;}
static void aa_pass(P ps,P target,P a,P b,P c,int clear){P dc=aa.dc;P*vt=*(P**)dc;P inputs[3]={a,b,c},empty[3]={0};float zero[4]={0,0,0,0};
 ((OMFn)vt[33])(dc,1,&target,0);if(clear)((ClearRTFn)vt[50])(dc,target,zero);((ShaderSet)vt[9])(dc,ps,0,0);((SetSRVFn)vt[8])(dc,0,3,inputs);((DrawFn)vt[13])(dc,3,0);((SetSRVFn)vt[8])(dc,0,3,empty);((OMFn)vt[33])(dc,0,0,0);}
/* No work is submitted until FinishCommandList succeeds; the only write to
   the real backbuffer is the last copy. RestoreContextState keeps game state. */
static int aa_record(P immediate,P backbuffer){P exec=original(immediate,58);if(!exec)exec=(*(P**)immediate)[58];if(!exec)return 0;P dc=aa.dc,cmd=0;P*vt=*(P**)dc;float vp[6]={0,0,(float)aa.w,(float)aa.h,0,1};
 ((CopyFn)vt[47])(dc,aa.src.tex,backbuffer);((RasterFn)vt[43])(dc,aa.raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);((ShaderSet)vt[11])(dc,aa.vs,0,0);((AASetSlots)vt[10])(dc,0,aa_is_smaa(aa.mode)?2:1,aa.sampler);if(aa_is_smaa(aa.mode))((AASetSlots)vt[16])(dc,0,1,&aa.metrics);
 P spatial_target=aa_is_temporal(aa.mode)&&aa.history_valid?aa.spatial.rtv:aa.out.rtv;
 if(aa_is_smaa(aa.mode)){aa_pass(aa.ps[0],aa.edge.rtv,aa.src.srv,0,0,1);aa_pass(aa.ps[1],aa.weight.rtv,aa.edge.srv,aa.area.srv,aa.search.srv,1);aa_pass(aa.ps[2],spatial_target,aa.src.srv,aa.weight.srv,0,0);}
 else aa_pass(aa.ps[0],spatial_target,aa.src.srv,0,0,0);
 if(aa_is_temporal(aa.mode)&&aa.history_valid)aa_pass(aa.ps[3],aa.out.rtv,aa.spatial.srv,aa.history.srv,0,0);
 if(aa_is_temporal(aa.mode))((CopyFn)vt[47])(dc,aa.history.tex,aa.out.tex);((CopyFn)vt[47])(dc,backbuffer,aa.out.tex);
 H hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){release_ref(cmd);return 0;}((ExecuteFn)exec)(immediate,cmd,1);release_ref(cmd);if(aa_is_temporal(aa.mode))aa.history_valid=1;return 1;}
static void post_process(P swap,P ctx){if(compare_active||!post_enabled||!post_mode||post_fault||!ctx||!swap)return;P back=0,device=0;Tex td={0};BufferFn get=(BufferFn)original(swap,9);const char*step="getbuffer";if(!get||!OK(get(swap,0,&texture2d_iid,&back))||!back)goto fail;
 step="format";if(!resource_desc(back,&td)||!aa_supported(&td))goto fail;
 step="device";((GetDeviceFn)(*(P**)ctx)[3])(ctx,&device);if(!device)goto fail;
 step="prepare";if(!aa_prepare(device,&td,post_mode,scene_compiler()))goto fail;
 {int msaa=preview_left&&preview_commit_enabled;if(msaa!=post_previous_msaa){post_reset_history();post_previous_msaa=msaa;}}
 U now=GetTickCount();int applied=preview_left&&preview_commit_enabled&&preview_last_applied_frame==frame_id;
 aa_check_history(now,applied);
 step="record";if(!aa_record(ctx,back))goto fail;
 if(aa_is_temporal(aa.mode)){aa.history_tick=now;aa.history_msaa=applied;aa.history_capture=frames_left!=0;}
 ++post_frames;if(post_frames==1||post_frames%300==0){Line l;start(&l,"POSTAA_APPLIED");num(&l," mode=",post_mode);num(&l," frames=",post_frames);num(&l," msaaRequested=",post_previous_msaa);num(&l," msaaAppliedThisFrame=",preview_last_applied_frame==frame_id);write_line(&l);}release_ref(device);release_ref(back);return;
 fail:release_ref(device);release_ref(back);post_clear();post_shader_cache_clear();post_fault=1;Line l;start(&l,"POSTAA_SKIPPED");num(&l," mode=",post_mode);add(&l," stage=");add(&l,step);add(&l," disabledUntilModeChange=1");write_line(&l);}
