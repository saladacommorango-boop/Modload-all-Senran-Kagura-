/* Gkariel Graphics V011 - toggleable live MSAA color preview and diagnostics. Win64 ABI, no CRT required. */
typedef unsigned int U;
typedef unsigned long long U64;
typedef unsigned short W;
typedef int H;
typedef void *P;
#ifdef _WIN32
int _fltused=0;
#endif
typedef unsigned long long SZ;
#define API __stdcall
#define IMP __declspec(dllimport)
#define FAIL ((H)0x80004005u)
#define OK(hr) ((hr)>=0)
#define ARR(a) (sizeof(a)/sizeof((a)[0]))
IMP U API GetSystemDirectoryW(W*,U);
IMP U API GetModuleFileNameW(P,W*,U);
IMP P API LoadLibraryW(const W*);
IMP P API GetProcAddress(P,const char*);
IMP int API DisableThreadLibraryCalls(P);
IMP int API InitOnceExecuteOnce(P*,int(API*)(P*,P,P*),P,P*);
IMP void API AcquireSRWLockExclusive(P*);
IMP void API ReleaseSRWLockExclusive(P*);
IMP void API AcquireSRWLockShared(P*);
IMP void API ReleaseSRWLockShared(P*);
IMP int API VirtualProtect(P,SZ,U,U*);
IMP P API CreateFileW(const W*,U,U,P,U,U,P);
IMP int API WriteFile(P,const void*,U,U*,P);
IMP int API CloseHandle(P);
IMP U API GetCurrentProcessId(void);
IMP U API GetTickCount(void);
IMP U API GetPrivateProfileIntW(const W*,const W*,int,const W*);
IMP int API GetModuleHandleExW(U,const W*,P*);
IMP short API GetAsyncKeyState(int);

/* Explicit layout matches DXGI_SWAP_CHAIN_DESC and D3D11_TEXTURE2D_DESC. */
typedef struct { U Count,Quality; } Sample;
typedef struct { U Width,Height,RefreshNum,RefreshDen,Format,Scanline,Scaling; } Mode;
typedef struct { Mode BufferDesc; Sample SampleDesc; U BufferUsage,BufferCount; P OutputWindow; int Windowed; U SwapEffect,Flags; } Swap;
typedef struct { U Width,Height,MipLevels,ArraySize,Format; Sample SampleDesc; U Usage,BindFlags,CPUAccessFlags,MiscFlags; } Tex;
typedef struct { U Format,ViewDimension; } View;
_Static_assert(sizeof(Swap)==72,"DXGI_SWAP_CHAIN_DESC layout");
_Static_assert(__builtin_offsetof(Swap,OutputWindow)==48,"HWND offset");
_Static_assert(sizeof(Tex)==44,"D3D11_TEXTURE2D_DESC layout");
_Static_assert(__builtin_offsetof(Tex,SampleDesc)==20,"sample offset");

static P self,real,once,hook_lock,data_lock;
static W logpath[1024],inipath[1024];
static int enabled=1,trace_bind=1,trace_tex=0,trace_frames=1,auto_capture=0,probe_msaa=1;
static U capture_length=2;
static int gpu_probe_enabled=1, recover_hooks=1, recovery_capture_only=0;
static U scene_samples,scene_target_count=4;
static U render_scale=100,render_scale_reported;static int render_scale_fault;
static U valid_render_scale(U v){return v==125||v==150||v==200?v:100;}
static void scale_register(P ps,const void*code,SZ size);
static U msaa_hotkey,msaa_supported_mask;static int msaa_key_down;
static U native_shadow_size,vsm_filter;
static U valid_vsm_filter(U v){return v<=2?v:0;}
static void shadow_filter_register(P ps,const void*code,SZ size);
static P shadow_filter_begin(P c);
static void shadow_filter_end(P c,P old);
static void shadow_filter_clear(void);
static void shadow_filter_frame_end(void);
static U valid_shadow_size(U v);
static int shadow_installed;
static U compare_hotkey;static int compare_active,compare_key_down,compare_resume_msaa;
/* 0: Peach Ball auto (1 or 2); 1/2: fixed PB; 4: legacy Estival. */
static int scene_profile_matches(U n){return scene_target_count==0?(n==1||n==2):n==scene_target_count;}
static int preview_enabled,preview_key_down,preview_after_capture,preview_queued;
static int preview_auto_start,preview_auto_done;
/* V017 opt-in PB quality/stability settings. Old game profiles unchanged. */
static int preview_resume_resize,preview_resume_capture,preview_resize_pending,preview_keep_cache;
static int perf_trace,shader_dump;
#define PREVIEW_UNLIMITED ((U)~0u)
static U preview_frames=0,preview_left;
static U64 preview_applied,preview_draws,preview_replay_only_frames,preview_frames_seen;
static U preview_last_applied_frame=~0u;
static int preview_commit_enabled=1;
static int post_enabled,post_cache_shaders;static U post_mode,post_hotkey=0x76;
static int hud_enabled;static U hud_duration=1000,af_level;
static int mip_trace,model_trace;
static void model_trace_draw(P c,U kind,U count,U first,int base,U instances,U first_instance,P caller);
static void model_trace_reset(void);
static void model_trace_summary(void);
static void model_trace_opaque(P c);
static U material_af,material_detail,smaa_quality=2;
static U valid_material_detail(U v){return v<=50?v:0;}static int material_unlock,cutout_enabled;
typedef struct {P state;float factor[4];U mask;int active;} CutSaved;
static void coverage_register(P ps,const void*code,SZ size);
static int coverage_begin(P c,CutSaved*save);
static void coverage_end(P c,CutSaved*save,int drew);
static void coverage_clear(void);
typedef struct {P original[16];U mask;} MaterialSaved;
static void material_register(P ps,const void*code,SZ size);
static void material_begin(P c,MaterialSaved*save);
static void material_end(P c,MaterialSaved*save);
static void material_clear(void);
static U sharp_strength,sharp_hotkey=0x75;
static int sharp_active,sharp_fault,sharp_key_down;
static U64 sharp_frames;
static U valid_sharp(U v){return v<=40?v:0;}
static U valid_sharp_hotkey(U v){return v>=0x70&&v<=0x7b&&v!=0x77&&v!=0x78&&v!=post_hotkey?v:0;}
static U valid_af(U v){return v==2||v==4||v==8||v==16?v:0;}
/* Only function keys are accepted. F8/F9 are reserved by the MSAA controls.
   Zero disables runtime switching; it does not disable the configured filter. */
static U valid_post_hotkey(U v){return (v>=0x70&&v<=0x7b&&v!=0x77&&v!=0x78)?v:0;}
static U valid_msaa_hotkey(U v){return valid_post_hotkey(v)&&v!=post_hotkey&&v!=sharp_hotkey?v:0;}
static U valid_compare_hotkey(U v){return valid_msaa_hotkey(v)&&v!=msaa_hotkey?v:0;}
static int scene_seed_color=1,scene_extra_targets=1;
static U rt_count,plain_count,view_count,buffer_count;
static P render_resources[4096]; static U resource_count;
static U64 seen[2048]; static U seen_count;
typedef struct { char b[1024]; U n; } Line;
static void add(Line*l,const char*s){while(*s && l->n<sizeof(l->b)-3)l->b[l->n++]=*s++;}
static void dec(Line*l,U64 v){char b[24];U n=0;do{b[n++]=(char)('0'+v%10);v/=10;}while(v);while(n&&l->n<sizeof(l->b)-3)l->b[l->n++]=b[--n];}
static void hex(Line*l,U64 v){static const char h[]="0123456789ABCDEF";char b[16];U n=0;add(l,"0x");do{b[n++]=h[v&15];v>>=4;}while(v);while(n&&l->n<sizeof(l->b)-3)l->b[l->n++]=b[--n];}
static void num(Line*l,const char*s,U64 v){add(l,s);dec(l,v);}
static void hx(Line*l,const char*s,U64 v){add(l,s);hex(l,v);}
static void ptr(Line*l,const char*s,P v){hx(l,s,(U64)v);}
static void start(Line*l,const char*s){l->n=0;num(l,"t=",GetTickCount());add(l," ");add(l,s);}
static void write_line(Line*l){if(!logpath[0])return;P f=CreateFileW(logpath,4,3,0,4,0x80,0);if(f==(P)(U64)-1)return;l->b[l->n++]='\r';l->b[l->n++]='\n';U n;WriteFile(f,l->b,l->n,&n,0);CloseHandle(f);}
static void message(const char*s){Line l;start(&l,s);write_line(&l);}
static int join(W*dst,const W*base,U n,const W*tail){U i=0;for(;i<n&&i<1023;i++)dst[i]=base[i];while(*tail&&i<1023)dst[i++]=*tail++;dst[i]=0;return !*tail&&n<1023;}
static int API initialize(P*a,P b,P*c){(void)a;(void)b;(void)c;static W path[1024];U n=GetModuleFileNameW(0,path,ARR(path));if(n>0&&n<ARR(path)){while(n&&path[n-1]!='\\'&&path[n-1]!='/')--n;if(!join(logpath,path,n,L"GkarielGraphics.log"))logpath[0]=0;if(!join(inipath,path,n,L"GkarielGraphics.ini"))inipath[0]=0;}
 if(logpath[0]){P f=CreateFileW(logpath,0x40000000,3,0,2,0x80,0);if(f!=(P)(U64)-1)CloseHandle(f);}
 if(inipath[0]){enabled=GetPrivateProfileIntW(L"Diagnostic",L"Enabled",1,inipath)!=0;trace_bind=GetPrivateProfileIntW(L"Diagnostic",L"TraceBindings",1,inipath)!=0;trace_tex=GetPrivateProfileIntW(L"Diagnostic",L"TraceTextureSamples",0,inipath)!=0;
 trace_frames=GetPrivateProfileIntW(L"Diagnostic",L"TraceFrames",1,inipath)!=0;
 auto_capture=GetPrivateProfileIntW(L"Diagnostic",L"AutoCapture",0,inipath)!=0;
 probe_msaa=GetPrivateProfileIntW(L"Diagnostic",L"ProbeMSAA",1,inipath)!=0;
 gpu_probe_enabled=GetPrivateProfileIntW(L"Diagnostic",L"GPUProbe",1,inipath)!=0;
 recover_hooks=GetPrivateProfileIntW(L"Diagnostic",L"RecoverHooks",1,inipath)!=0;
 recovery_capture_only=GetPrivateProfileIntW(L"Diagnostic",L"RecoverOnlyDuringCapture",0,inipath)!=0;
 scene_samples=GetPrivateProfileIntW(L"Diagnostic",L"SceneSamples",0,inipath);if(scene_samples!=2&&scene_samples!=4&&scene_samples!=8)scene_samples=0;
 scene_target_count=GetPrivateProfileIntW(L"Diagnostic",L"SceneTargets",4,inipath);if(scene_target_count!=0&&scene_target_count!=1&&scene_target_count!=2&&scene_target_count!=4){scene_target_count=4;scene_samples=0;}
 scene_seed_color=GetPrivateProfileIntW(L"Diagnostic",L"SceneSeedColor",1,inipath)!=0;
 preview_commit_enabled=GetPrivateProfileIntW(L"Diagnostic",L"PreviewCommit",1,inipath)!=0;
 preview_enabled=GetPrivateProfileIntW(L"Diagnostic",L"PreviewEnabled",0,inipath)!=0;
 preview_auto_start=GetPrivateProfileIntW(L"Diagnostic",L"PreviewAutoStart",0,inipath)!=0;
 preview_resume_resize=GetPrivateProfileIntW(L"Diagnostic",L"ResumeAfterResize",0,inipath)!=0;
 preview_resume_capture=GetPrivateProfileIntW(L"Diagnostic",L"ResumeAfterCapture",0,inipath)!=0;
 preview_keep_cache=GetPrivateProfileIntW(L"Diagnostic",L"KeepCacheOnSkip",0,inipath)!=0;
 perf_trace=GetPrivateProfileIntW(L"Diagnostic",L"PerformanceTrace",0,inipath)!=0;
 shader_dump=GetPrivateProfileIntW(L"Diagnostic",L"DumpPixelShaders",0,inipath)!=0;
 preview_after_capture=GetPrivateProfileIntW(L"Diagnostic",L"PreviewAfterCapture",0,inipath)!=0;
 preview_frames=GetPrivateProfileIntW(L"Diagnostic",L"PreviewFrames",0,inipath);if(preview_frames>1800)preview_frames=600;
 scene_extra_targets=GetPrivateProfileIntW(L"Diagnostic",L"SceneExtraTargets",1,inipath)!=0;
 post_enabled=GetPrivateProfileIntW(L"PostAA",L"Enabled",0,inipath)!=0;post_mode=GetPrivateProfileIntW(L"PostAA",L"Mode",0,inipath);if(post_mode>4)post_mode=0;post_hotkey=valid_post_hotkey(GetPrivateProfileIntW(L"PostAA",L"Hotkey",0x76,inipath));
 hud_enabled=GetPrivateProfileIntW(L"Overlay",L"Enabled",0,inipath)!=0;hud_duration=GetPrivateProfileIntW(L"Overlay",L"DurationMs",1000,inipath);if(hud_duration<250||hud_duration>5000)hud_duration=1000;af_level=valid_af(GetPrivateProfileIntW(L"Textures",L"Anisotropy",0,inipath));
 mip_trace=GetPrivateProfileIntW(L"Textures",L"MipTrace",0,inipath)!=0;
 material_af=valid_af(GetPrivateProfileIntW(L"Textures",L"MaterialAF",0,inipath));material_unlock=GetPrivateProfileIntW(L"Textures",L"MaterialUnlockLOD",0,inipath)!=0;
 material_detail=valid_material_detail(GetPrivateProfileIntW(L"Textures",L"MaterialDetail",0,inipath));
 render_scale=valid_render_scale(GetPrivateProfileIntW(L"Geometry",L"RenderScale",100,inipath));
 model_trace=GetPrivateProfileIntW(L"Geometry",L"ModelTrace",0,inipath)==1;
 cutout_enabled=GetPrivateProfileIntW(L"Geometry",L"AlphaToCoverage",0,inipath)!=0;
 smaa_quality=GetPrivateProfileIntW(L"PostAA",L"SMAAQuality",2,inipath);if(smaa_quality>3)smaa_quality=2;
 sharp_strength=valid_sharp(GetPrivateProfileIntW(L"Clarity",L"Sharpness",0,inipath));sharp_hotkey=valid_sharp_hotkey(GetPrivateProfileIntW(L"Clarity",L"Hotkey",0x75,inipath));sharp_active=sharp_strength&&GetPrivateProfileIntW(L"Clarity",L"Enabled",1,inipath)!=0;
 msaa_hotkey=valid_msaa_hotkey(GetPrivateProfileIntW(L"Diagnostic",L"MSAAHotkey",0,inipath));
 compare_hotkey=valid_compare_hotkey(GetPrivateProfileIntW(L"Diagnostic",L"CompareHotkey",0,inipath));
 post_cache_shaders=GetPrivateProfileIntW(L"PostAA",L"CacheShaders",0,inipath)!=0;
 native_shadow_size=valid_shadow_size(GetPrivateProfileIntW(L"Shadows",L"VSMResolution",0,inipath));
 vsm_filter=valid_vsm_filter(GetPrivateProfileIntW(L"Shadows",L"VSMFilter",0,inipath));
 capture_length=GetPrivateProfileIntW(L"Diagnostic",L"CaptureFrames",2,inipath);if(capture_length<1||capture_length>3)capture_length=2;}
 Line l;start(&l,"GKARIEL GRAPHICS V027 PB17 VSM FIELD FILTER");num(&l," pid=",GetCurrentProcessId());num(&l," enabled=",enabled);num(&l," bindings=",trace_bind);num(&l," textures=",trace_tex);num(&l," traceFrames=",trace_frames);num(&l," captureLength=",capture_length);num(&l," probeMSAA=",probe_msaa);num(&l," gpuProbe=",gpu_probe_enabled);num(&l," recoverHooks=",recover_hooks);num(&l," recoveryCaptureOnly=",recovery_capture_only);num(&l," sceneSamples=",scene_samples);num(&l," sceneTargets=",scene_target_count);num(&l," seedColor=",scene_seed_color);num(&l," extraTargets=",scene_extra_targets);num(&l," previewEnabled=",preview_enabled);num(&l," previewFrames=",preview_frames);num(&l," previewAfterCapture=",preview_after_capture);num(&l," previewCommit=",preview_commit_enabled);num(&l," postEnabled=",post_enabled);num(&l," postMode=",post_mode);num(&l," postHotkey=",post_hotkey);num(&l," overlay=",hud_enabled);num(&l," overlayMs=",hud_duration);num(&l," anisotropy=",af_level);num(&l," mipTrace=",mip_trace);num(&l," sharpness=",sharp_strength);num(&l," sharpActive=",sharp_active);num(&l," sharpHotkey=",sharp_hotkey);num(&l," previewAutoStart=",preview_auto_start);num(&l," resumeResize=",preview_resume_resize);num(&l," resumeCapture=",preview_resume_capture);num(&l," keepCache=",preview_keep_cache);num(&l," performanceTrace=",perf_trace);num(&l," shaderDump=",shader_dump);num(&l," materialAF=",material_af);num(&l," materialUnlockLOD=",material_unlock);num(&l," materialDetail=",material_detail);num(&l," smaaQuality=",smaa_quality);num(&l," cutoutA2C=",cutout_enabled);num(&l," msaaHotkey=",msaa_hotkey);num(&l," cacheShaders=",post_cache_shaders);num(&l," compareHotkey=",compare_hotkey);num(&l," vsmResolution=",native_shadow_size);num(&l," renderScale=",render_scale);num(&l," modelTrace=",model_trace);num(&l," vsmFilter=",vsm_filter);write_line(&l);
 n=GetSystemDirectoryW(path,ARR(path));static W full[1024];if(n>0&&n<ARR(path)&&join(full,path,n,L"\\d3d11.dll"))real=LoadLibraryW(full);
 if(!real||real==self){real=0;message("ERROR system d3d11.dll not loaded");return 1;}
 P pinned=0;if(!GetModuleHandleExW(5,(const W*)&initialize,&pinned)){enabled=0;message("WARNING proxy could not be pinned; hooks disabled");}
 message(preview_auto_start?"System d3d11.dll loaded; MSAA auto-start requested":"System d3d11.dll loaded; live preview initially OFF");return 1;
}
static P real_proc(const char*n){InitOnceExecuteOnce(&once,initialize,0,0);if(!real)return 0;P p=GetProcAddress(real,n);if(!p)message("ERROR missing system export");return p;}

/* Patch only documented slots, preserving the original function per vtable. */
typedef struct { P*table; U slot; P original; P replacement; } Hook;
static Hook hooks[512];static U hook_count;
static P original(P obj,U slot){P*vt=*(P**)obj;P f=0;AcquireSRWLockShared(&hook_lock);for(U i=0;i<hook_count;i++)if(hooks[i].table==vt&&hooks[i].slot==slot){f=hooks[i].original;break;}ReleaseSRWLockShared(&hook_lock);return f;}
static void install(P obj,U slot,P replacement,const char*name){if(!obj)return;P*vt=*(P**)obj;U old=0;int success=0,restore=1;AcquireSRWLockExclusive(&hook_lock);for(U i=0;i<hook_count;i++)if(hooks[i].table==vt&&hooks[i].slot==slot){ReleaseSRWLockExclusive(&hook_lock);return;}
 if(hook_count<ARR(hooks)&&vt[slot]!=replacement&&vt[slot]&&VirtualProtect(&vt[slot],sizeof(P),0x40,&old)){hooks[hook_count].table=vt;hooks[hook_count].slot=slot;hooks[hook_count].original=vt[slot];hooks[hook_count].replacement=replacement;++hook_count;*(P volatile*)&vt[slot]=replacement;U tmp;restore=VirtualProtect(&vt[slot],sizeof(P),old,&tmp);success=1;}
 ReleaseSRWLockExclusive(&hook_lock);Line l;start(&l,success?"HOOK OK ":"HOOK FAILED ");add(&l,name);ptr(&l," vtable=",vt);if(!restore)add(&l," WARNING protection restore failed");write_line(&l);}
static int limit(U*count,U max){int ok;AcquireSRWLockExclusive(&data_lock);ok=*count<max;if(ok)++*count;ReleaseSRWLockExclusive(&data_lock);return ok;}
static void remember(P r){if(!r)return;AcquireSRWLockExclusive(&data_lock);if(resource_count<ARR(render_resources)){for(U i=0;i<resource_count;i++)if(render_resources[i]==r){ReleaseSRWLockExclusive(&data_lock);return;}render_resources[resource_count++]=r;}ReleaseSRWLockExclusive(&data_lock);}
static int known(P r){int yes=0;AcquireSRWLockShared(&data_lock);for(U i=0;i<resource_count;i++)if(render_resources[i]==r){yes=1;break;}ReleaseSRWLockShared(&data_lock);return yes;}
static U64 mix(U64 h,U64 x){return (h^x)*1099511628211ull;}
static int unique(U64 key){int yes=0;AcquireSRWLockExclusive(&data_lock);if(seen_count<ARR(seen)){U i=0;for(;i<seen_count;i++)if(seen[i]==key)break;if(i==seen_count){seen[seen_count++]=key;yes=1;}}ReleaseSRWLockExclusive(&data_lock);return yes;}
static void swaplog(const Swap*d,const char*tag){if(!d)return;Line l;start(&l,tag);num(&l," w=",d->BufferDesc.Width);num(&l," h=",d->BufferDesc.Height);num(&l," fmt=",d->BufferDesc.Format);num(&l," samples=",d->SampleDesc.Count);num(&l," quality=",d->SampleDesc.Quality);num(&l," buffers=",d->BufferCount);num(&l," windowed=",d->Windowed);num(&l," effect=",d->SwapEffect);hx(&l," usage=",d->BufferUsage);hx(&l," flags=",d->Flags);write_line(&l);}

/* Live descriptor inspection: no retained COM references, no texture/shader changes. */
typedef struct { U a; W b,c; unsigned char d[8]; } Guid;
static const Guid texture2d_iid={0x6f15aaf2,0xd208,0x4e89,{0x9a,0xb4,0x48,0x95,0x35,0xd3,0x4f,0x9c}};
typedef H(API*QIFn)(P,const Guid*,P*);
typedef U(API*ReleaseFn)(P);
typedef void(API*GetResourceFn)(P,P*);
typedef void(API*GetTexDescFn)(P,Tex*);
typedef void(API*GetViewDescFn)(P,U*);
static void release_ref(P p){if(p)((ReleaseFn)(*(P**)p)[2])(p);}
static int resource_desc(P r,Tex*td){if(!r)return 0;P t=0;H h=((QIFn)(*(P**)r)[0])(r,&texture2d_iid,&t);if(!OK(h)||!t)return 0;((GetTexDescFn)(*(P**)t)[10])(t,td);release_ref(t);return 1;}
static int view_desc(P v,Tex*td,P*r,U*fmt,U*dimension){if(!v)return 0;P res=0;U desc[8]={0};((GetResourceFn)(*(P**)v)[7])(v,&res);if(!res)return 0;int ok=resource_desc(res,td);if(ok){((GetViewDescFn)(*(P**)v)[8])(v,desc);*r=res;*fmt=desc[0];*dimension=desc[1];}release_ref(res);return ok;}

static P main_ctx,main_swap;
static void refresh_context(P ctx);
static void hud_clear(void);
static void hud_note(U kind);
static void hud_process(P swap,P ctx);
static void post_clear(void);
static void post_shader_cache_clear(void);
static void sharp_clear(void);
static void sharp_process(P swap,P ctx);
static void sharp_poll_key(void);
static void post_reset_history(void);
static void post_poll_key(void);
static void post_process(P swap,P ctx);
static int post_key_down,post_fault;
static void scene_begin(P c,U n,P const*rt,P ds);
static void scene_begin_pb_draw(P c);
static void af_capture_bound(P c);
static void af_status(void);
static void scene_before_om(P c,U n,P const*rt,P ds);
static void scene_end_frame(P c);
static void scene_resize_reset(void);
static void scene_preview_stop(const char*reason);
static void scene_mark_draw(P c,int indexed);
static void scene_replay(P c,U count,U first,int base);
static void scene_clear_color(P c,P v,const float*color);
static void scene_clear_depth(P c,P v,U flags,float depth,unsigned char stencil);
static U scene_exported;
static U frame_id,pass_id,frames_left,captures,trace_events,trace_dropped;
static U pass_draws,pass_indexed,pass_instanced,pass_has_draw;
static int pending_auto,auto_done,key_down;
static P last_ps,last_inputs[128];
static int ps_seen,om_seen;
static U last_rt_count;
static P last_rts[8],last_ds;
/* Separate counters for other/deferred contexts. Do not use the main pass
   state from worker threads. Capture state is atomic for these counters. */
enum { C_DRAW, C_CLEAR, C_OM, C_FINISH, C_EXEC, C_N };
static U context_counts[2][C_N], capture_active, extra_events, rearmed_total, rearm_logs;
static void count_call(P ctx,U type){__atomic_fetch_add(&context_counts[ctx==main_ctx?0:1][type],1,__ATOMIC_RELAXED);}
static void context_summary(void){Line l;start(&l,"CONTEXT_COUNTS");num(&l," frame=",frame_id);for(U k=0;k<2;k++){static const char*names[2][C_N]={{" mainDraw="," mainClear="," mainOM="," mainFinish="," mainExec="},{" otherDraw="," otherClear="," otherOM="," otherFinish="," otherExec="}};for(U i=0;i<C_N;i++)num(&l,names[k][i],__atomic_exchange_n(&context_counts[k][i],0,__ATOMIC_RELAXED));}num(&l," rearmedTotal=",__atomic_load_n(&rearmed_total,__ATOMIC_RELAXED));write_line(&l);}
static void extra_event(P ctx,const char*tag,P obj,U n){if(!__atomic_load_n(&capture_active,__ATOMIC_RELAXED))return;if(__atomic_fetch_add(&extra_events,1,__ATOMIC_RELAXED)>=320)return;Line l;start(&l,tag);ptr(&l," ctx=",ctx);ptr(&l," object=",obj);num(&l," n=",n);write_line(&l);}
static void drift(P s){if(!s||!__atomic_load_n(&capture_active,__ATOMIC_RELAXED))return;P*vt=*(P**)s;static const U slots[]={12,13,20,21,38,39,40,50,53,58,114};for(U k=0;k<ARR(slots);k++){U slot=slots[k];P current=vt[slot];int registered=0,changed=0;AcquireSRWLockShared(&hook_lock);for(U i=0;i<hook_count;i++)if(hooks[i].table==vt&&hooks[i].slot==slot){registered=1;changed=hooks[i].replacement!=current;break;}ReleaseSRWLockShared(&hook_lock);if((!registered||changed)&&unique(mix(mix(0xF01,(U64)vt),slot))){Line l;start(&l,changed?"CONTEXT_SLOT_REPLACED":"CONTEXT_SLOT_UNREGISTERED");ptr(&l," ctx=",s);ptr(&l," table=",vt);num(&l," slot=",slot);ptr(&l," current=",current);write_line(&l);}}}
static int capturing(P s){return s==main_ctx && frames_left!=0;}
static int event_allowed(void){if(trace_events>=2000){++trace_dropped;return 0;}++trace_events;return 1;}
static void frame_line(Line*l,const char*tag){start(l,tag);num(l," frame=",frame_id);num(l," pass=",pass_id);}
static void pass_summary(void){if(!pass_draws&&!pass_indexed&&!pass_instanced)return;Line l;frame_line(&l,"PASS_DRAWS");num(&l," draws=",pass_draws);num(&l," indexed=",pass_indexed);num(&l," instanced=",pass_instanced);if(event_allowed())write_line(&l);}
static void reset_pass(void){pass_draws=pass_indexed=pass_instanced=pass_has_draw=0;ps_seen=0;last_ps=0;for(U i=0;i<128;i++)last_inputs[i]=0;}
/* Read-only F8 inventory: actual Texture2D resource mip count and SRV range.
   Texture and sampler register numbers are independent; do not pair them by slot. */
static U64 mip_keys[256];static U mip_key_count;
static void trace_mip(P v,P r,const Tex*td,U fmt,U dim,U slot){
 if(!mip_trace||dim!=4||!(td->BindFlags&8)||td->SampleDesc.Count!=1||td->ArraySize!=1||mip_key_count>=ARR(mip_keys))return;
 U vd[8]={0};((GetViewDescFn)(*(P**)v)[8])(v,vd);U first=vd[2],levels=vd[3];
 if(first>=td->MipLevels)return;if(levels==~0u)levels=td->MipLevels-first;
 if(!levels||levels>td->MipLevels-first)return;
 U64 k=mix(mix(mix(mix(mix((U64)v,(U64)r),td->Width),td->Height),fmt),((U64)first<<32)|levels);k=mix(mix(k,slot),td->MipLevels);
 for(U i=0;i<mip_key_count;i++)if(mip_keys[i]==k)return;mip_keys[mip_key_count++]=k;
 Line l;frame_line(&l,"TEXTURE_MIP");num(&l," slot=",slot);ptr(&l," res=",r);num(&l," w=",td->Width);num(&l," h=",td->Height);num(&l," fmt=",fmt);num(&l," resourceMips=",td->MipLevels);num(&l," firstMip=",first);num(&l," viewMips=",levels);write_line(&l);
}
static void trace_view(P v,const char*tag,U slot,int only_target){if(!v)return;Tex td;P r=0;U fmt=0,dim=0;if(!view_desc(v,&td,&r,&fmt,&dim))return;if(only_target&&!(td.BindFlags&0xe0)){trace_mip(v,r,&td,fmt,dim,slot);return;}if(!event_allowed())return;Line l;frame_line(&l,tag);num(&l," slot=",slot);ptr(&l," view=",v);ptr(&l," res=",r);num(&l," w=",td.Width);num(&l," h=",td.Height);num(&l," textureFmt=",td.Format);num(&l," viewFmt=",fmt);num(&l," dimension=",dim);num(&l," samples=",td.SampleDesc.Count);hx(&l," bind=",td.BindFlags);write_line(&l);}
typedef void(API*GetSRVFn)(P,U,U,P*);
typedef void(API*GetPSFn)(P,P*,P*,U*);
static void first_draw(P s){if(pass_has_draw)return;pass_has_draw=1;af_capture_bound(s);P ps=0;((GetPSFn)(*(P**)s)[74])(s,&ps,0,0);if(event_allowed()){Line l;frame_line(&l,"PASS_FIRST_DRAW");ptr(&l," ps=",ps);write_line(&l);}release_ref(ps);for(U base=0;base<128;base+=16){P views[16]={0};((GetSRVFn)(*(P**)s)[73])(s,base,16,views);for(U i=0;i<16;i++)if(views[i]){trace_view(views[i],"PASS_INPUT",base+i,1);release_ref(views[i]);}}}
static void trace_om(P s,U n,P const*rt,P ds){if(s!=main_ctx||n>8||(n&&!rt))return;if(!compare_active&&auto_capture&&!auto_done&&scene_profile_matches(n))pending_auto=1;if(!capturing(s)&&!preview_left)return;
 if(om_seen&&last_rt_count==n&&last_ds==ds){int same=1;for(U i=0;i<n;i++)if(last_rts[i]!=rt[i])same=0;if(same)return;}
 om_seen=1;last_rt_count=n;last_ds=ds;for(U i=0;i<n;i++)last_rts[i]=rt[i];if(!capturing(s))return;pass_summary();reset_pass();++pass_id;if(event_allowed()){Line l;frame_line(&l,"PASS_BIND");num(&l," count=",n);write_line(&l);}for(U i=0;i<n;i++)trace_view(rt[i],"PASS_RTV",i,0);trace_view(ds,"PASS_DSV",0,0);}
typedef H(API*TexFn)(P,const Tex*,const void*,P*);
static H API create_tex(P s,const Tex*d,const void*data,P*out){TexFn f=(TexFn)original(s,5);if(!f)return FAIL;H hr=f(s,d,data,out);if(!d)return hr;int rt=(d->BindFlags&0xe0)!=0;P r=OK(hr)&&out?*out:0;if(rt)remember(r);if(rt?limit(&rt_count,1500):(trace_tex&&limit(&plain_count,400))){Line l;start(&l,rt?"TEX_TARGET":"TEX_SAMPLE");ptr(&l," res=",r);num(&l," w=",d->Width);num(&l," h=",d->Height);num(&l," fmt=",d->Format);num(&l," samples=",d->SampleDesc.Count);num(&l," quality=",d->SampleDesc.Quality);num(&l," mips=",d->MipLevels);num(&l," array=",d->ArraySize);num(&l," usage=",d->Usage);hx(&l," bind=",d->BindFlags);hx(&l," cpu=",d->CPUAccessFlags);hx(&l," misc=",d->MiscFlags);num(&l," initial=",data!=0);hx(&l," hr=",(U)hr);write_line(&l);}return hr;}
typedef H(API*ViewFn)(P,P,const View*,P*);
static H view_common(P s,P r,const View*d,P*out,U slot,const char*tag){ViewFn f=(ViewFn)original(s,slot);if(!f)return FAIL;H hr=f(s,r,d,out);if((slot!=7||known(r))&&limit(&view_count,2400)){Line l;start(&l,tag);ptr(&l," res=",r);ptr(&l," view=",OK(hr)&&out?*out:0);if(d){num(&l," fmt=",d->Format);num(&l," dimension=",d->ViewDimension);}else add(&l," desc=default");hx(&l," hr=",(U)hr);write_line(&l);}return hr;}
static H API create_srv(P s,P r,const View*d,P*out){return view_common(s,r,d,out,7,"SRV_TARGET");}
static H API create_rtv(P s,P r,const View*d,P*out){return view_common(s,r,d,out,9,"RTV");}
static H API create_dsv(P s,P r,const View*d,P*out){return view_common(s,r,d,out,10,"DSV");}

typedef void(API*OMFn)(P,U,P const*,P);
static void API om(P s,U n,P const*rt,P ds){OMFn f=(OMFn)original(s,33);if(!f)return;scene_before_om(s,n,rt,ds);f(s,n,rt,ds);count_call(s,C_OM);if(s!=main_ctx)extra_event(s,"OTHER_OM",ds,n);trace_om(s,n,rt,ds);drift(s);refresh_context(s);if(scene_target_count==4)scene_begin(s,n,rt,ds);if(n>8||(n&&!rt))return;U64 h=mix(0x101,n);h=mix(h,(U64)ds);for(U i=0;i<n;i++)h=mix(h,(U64)rt[i]);if(unique(h)){Line l;start(&l,"OM_BIND");num(&l," count=",n);for(U i=0;i<n;i++){num(&l," rt",i);ptr(&l,"=",rt[i]);}ptr(&l," ds=",ds);write_line(&l);}}
typedef void(API*ResolveFn)(P,P,U,P,U,U);
static void API resolve(P s,P dst,U di,P src,U si,U fmt){ResolveFn f=(ResolveFn)original(s,57);if(!f)return;f(s,dst,di,src,si,fmt);U64 h=mix(mix(mix(mix(mix(0x202,(U64)dst),(U64)src),di),si),fmt);if(unique(h)){Line l;start(&l,"RESOLVE");ptr(&l," dst=",dst);num(&l," dstSub=",di);ptr(&l," src=",src);num(&l," srcSub=",si);num(&l," fmt=",fmt);write_line(&l);}}

/* Queued preview requests: 1 = automatic after successful manual F8 capture,
   2 = explicit F9 request during a capture. Only the main swapchain advances.
   A capture and a live preview never overlap. */
static int preview_start(const char*trigger){
 if(compare_active||!preview_enabled||!scene_samples||!scene_seed_color||!recover_hooks||!trace_frames||!trace_bind||!main_ctx||frames_left||preview_left){message("PREVIEW_START_REFUSED check INI or active capture");return 0;}
 render_scale_fault=0;render_scale_reported=0;preview_left=preview_frames?preview_frames:PREVIEW_UNLIMITED;preview_applied=preview_draws=preview_replay_only_frames=preview_frames_seen=0;preview_last_applied_frame=~0u;om_seen=0;
 Line l;start(&l,"PREVIEW_START");add(&l," trigger=");add(&l,trigger);num(&l," frames=",preview_frames);num(&l," unlimited=",preview_frames==0);num(&l," samples=",scene_samples);num(&l," targets=",scene_target_count);num(&l," commit=",preview_commit_enabled);add(&l," colorOnly=1");write_line(&l);return 1;
}
/* Presentation intervals, not GPU execution time. Reset on settings/resize/capture. */
static struct {U last,elapsed,frames,slow,stalls,maxms,applied;U mode,samples;int sharp,msaa,valid; } perf;
static void perf_reset(void){perf.valid=0;}
static void perf_present(U now){if(!perf_trace)return;
 int active=preview_left!=0;U mode=compare_active?0:post_mode;int clarity=compare_active?0:sharp_active;
 if(frames_left||!perf.valid||perf.mode!=mode||perf.samples!=scene_samples||perf.sharp!=clarity||perf.msaa!=active){perf.last=now;perf.elapsed=perf.frames=perf.slow=perf.stalls=perf.maxms=perf.applied=0;perf.mode=mode;perf.samples=scene_samples;perf.sharp=clarity;perf.msaa=active;perf.valid=!frames_left;return;}
 U dt=now-perf.last;perf.last=now;if(dt>120000){perf_reset();return;}++perf.frames;if(active&&preview_last_applied_frame==frame_id)++perf.applied;perf.elapsed+=dt;if(dt>25)++perf.slow;if(dt>50)++perf.stalls;if(dt>perf.maxms)perf.maxms=dt;
 if(perf.elapsed>=5000||perf.frames>=600){Line l;start(&l,"PERF_PRESENT");num(&l," frames=",perf.frames);num(&l," elapsedMs=",perf.elapsed);num(&l," fpsX100=",perf.elapsed?(U64)perf.frames*100000/perf.elapsed:0);num(&l," maxIntervalMs=",perf.maxms);num(&l," over25ms=",perf.slow);num(&l," over50ms=",perf.stalls);num(&l," msaaRequested=",active);num(&l," msaaAppliedFrames=",perf.applied);num(&l," samples=",scene_samples);num(&l," postMode=",mode);num(&l," sharp=",clarity);num(&l," compareOriginal=",compare_active);write_line(&l);perf.elapsed=perf.frames=perf.slow=perf.stalls=perf.maxms=perf.applied=0;}
}
/* V022: switch sample count only at a successful main Present boundary.
   Do not implicitly enable MSAA after F9-off or change a diagnostic mid-capture. */
static U next_msaa_samples(U current,U mask){U v=current;for(U i=0;i<3;i++){v=v==2?4:v==4?8:2;if(mask&(1u<<v))return v;}return current;}
static void msaa_poll_key(int busy){if(!msaa_hotkey){msaa_key_down=0;return;}
 int down=(GetAsyncKeyState((int)msaa_hotkey)&0x8000)!=0;int pressed=down&&!msaa_key_down;msaa_key_down=down;
 if(!pressed)return;
 if(busy||frames_left||preview_queued||preview_resize_pending){message("MSAA_QUALITY_IGNORED busy");return;}
 if(!preview_enabled||!scene_samples){message("MSAA_QUALITY_IGNORED disabled by INI");return;}
 U previous=scene_samples,next=next_msaa_samples(previous,msaa_supported_mask);if(next==previous){message("MSAA_QUALITY_UNCHANGED no alternate supported count");return;}
 int was_active=preview_left!=0;if(was_active)scene_preview_stop("quality change");else scene_resize_reset();
 scene_samples=next;preview_last_applied_frame=~0u;post_reset_history();perf_reset();
 if(was_active)preview_start("QUALITY_HOTKEY");
 Line l;start(&l,"MSAA_QUALITY");num(&l," old=",previous);num(&l," new=",next);num(&l," active=",preview_left!=0);write_line(&l);hud_note(preview_left?1:7);
}
/* V023: A/B at a successful main Present boundary only. The original
   creation-time AF hook cannot be undone; refuse comparison if configured.
   No config rewrite; keep chosen post-AA/clarity modes and private caches.
   Reset temporal history on both transitions. Do not resume a finite preview. */
static int compare_poll_key(int busy){
 if(!compare_hotkey){compare_key_down=0;return compare_active;}
 int down=(GetAsyncKeyState((int)compare_hotkey)&0x8000)!=0;
 int pressed=down&&!compare_key_down;compare_key_down=down;
 if(!pressed)return compare_active;
 if(busy||frames_left||preview_queued||preview_resize_pending||pending_auto||
    (!compare_active&&preview_auto_start&&!preview_auto_done)||
    (!compare_active&&preview_left&&preview_left!=PREVIEW_UNLIMITED)){
  message("COMPARE_IGNORED busy or bounded MSAA session");return compare_active;}
 if(af_level){message("COMPARE_IGNORED creation-time Anisotropy must be 0");hud_note(9);return 0;}
 if(shadow_installed){message("COMPARE_IGNORED native VSM size requires restart with VSMResolution=0");hud_note(10);return 0;}
 post_reset_history();perf_reset();
 if(!compare_active){compare_resume_msaa=preview_left==PREVIEW_UNLIMITED;
  if(preview_left)scene_preview_stop("A/B original");
  compare_active=1;message("COMPARE_ORIGINAL runtime effects suspended");
 }else{compare_active=0;int resume=compare_resume_msaa;compare_resume_msaa=0;
  if(resume)preview_start("COMPARE_RESUME");
  message("COMPARE_MOD previous runtime settings restored");
 }
 hud_note(8);return 1;
}
/* Consume any presses while A/B is active, including the transition frame.
   Held keys must not turn into new presses after returning to the mod. */
static void compare_latch_keys(void){
 post_key_down=post_hotkey&&(GetAsyncKeyState((int)post_hotkey)&0x8000)!=0;
 sharp_key_down=sharp_hotkey&&(GetAsyncKeyState((int)sharp_hotkey)&0x8000)!=0;
 msaa_key_down=msaa_hotkey&&(GetAsyncKeyState((int)msaa_hotkey)&0x8000)!=0;
}
typedef H(API*PresentFn)(P,U,U);
static H API present(P s,U sync,U flags){PresentFn f=(PresentFn)original(s,8);if(!f)return FAIL;if(s==main_swap&&!(flags&1)){scene_end_frame(main_ctx);shadow_filter_frame_end();if(flags==0){post_process(s,main_ctx);sharp_process(s,main_ctx);hud_process(s,main_ctx);}else post_reset_history();}H hr=f(s,sync,flags);if(s==main_swap&&hr!=0)post_reset_history();if(s==main_swap)refresh_context(main_ctx);if(s!=main_swap||(flags&1)||!OK(hr)||hr!=0)return hr;
 af_status();if(perf_trace)perf_present(GetTickCount());
 int capture_finished=0;
 if(frames_left){model_trace_summary();context_summary();pass_summary();reset_pass();Line l;frame_line(&l,"FRAME_END");num(&l," events=",trace_events);num(&l," dropped=",trace_dropped);write_line(&l);--frames_left;if(!frames_left){__atomic_store_n(&capture_active,0,__ATOMIC_RELAXED);message("CAPTURE_COMPLETE");capture_finished=1;hud_note(5);}}
 if(preview_left&&preview_left!=PREVIEW_UNLIMITED&&!--preview_left)scene_preview_stop("frame limit");
 ++frame_id;int down=(GetAsyncKeyState(0x77)&0x8000)!=0;int manual=down&&!key_down;key_down=down;
 int pdown=(GetAsyncKeyState(0x78)&0x8000)!=0;int toggle=pdown&&!preview_key_down;preview_key_down=pdown;
 if(compare_poll_key(manual||toggle||capture_finished)){compare_latch_keys();if(preview_left){om_seen=0;last_rt_count=0;last_ds=0;refresh_context(main_ctx);}return hr;}
 if(manual){message("KEY_F8");hud_note(captures>=4?4:3);}if(toggle)message("KEY_F9");
 post_poll_key();sharp_poll_key();
 int resume_capture=manual&&captures<4&&preview_resume_capture&&(preview_left==PREVIEW_UNLIMITED||preview_resize_pending);
 if(manual&&preview_left&&captures<4)scene_preview_stop("F8 diagnostic");
 if(!preview_left&&!frames_left&&captures<4&&(manual||pending_auto)){
  pending_auto=0;auto_done=1;if(manual)scene_exported=0;mip_key_count=0;++captures;frames_left=capture_length;
  preview_resize_pending=0;
  preview_queued=resume_capture?3:(manual&&preview_after_capture&&preview_enabled&&scene_samples)?1:0;
  if(preview_queued==3){preview_resize_pending=0;message("PREVIEW_QUEUED trigger=F8 resume previous MSAA");}
  else if(preview_queued)message("PREVIEW_QUEUED trigger=F8 after successful capture");
  for(U k=0;k<2;k++)for(U j=0;j<C_N;j++)__atomic_exchange_n(&context_counts[k][j],0,__ATOMIC_RELAXED);
  __atomic_store_n(&extra_events,0,__ATOMIC_RELAXED);__atomic_store_n(&capture_active,1,__ATOMIC_RELAXED);
  Line l;start(&l,"CAPTURE_BEGIN");num(&l," capture=",captures);num(&l," frames=",frames_left);add(&l,manual?" trigger=F8":scene_target_count==0?" trigger=PB_AUTO":scene_target_count==1?" trigger=MRT1":scene_target_count==2?" trigger=MRT2":" trigger=MRT4");write_line(&l);
 }else if(manual)message(frames_left?"CAPTURE_BUSY":"CAPTURE_LIMIT restart game for more BMPs; F9 remains available");
 if(toggle&&!manual){
  if(!preview_enabled||!scene_samples){message("PREVIEW_DISABLED by INI");}
  else if(frames_left){if(preview_queued){preview_queued=0;message("PREVIEW_QUEUE_CANCELLED F9");}else{preview_queued=2;message("PREVIEW_QUEUED trigger=F9 after capture");}}
  else if(preview_resize_pending){preview_resize_pending=0;message("PREVIEW_RESUME_CANCELLED F9");}
  else if(preview_left){preview_queued=0;scene_preview_stop("F9");}
  else if(capture_finished&&preview_queued){preview_queued=0;message("PREVIEW_QUEUE_CANCELLED F9");}
  else{preview_queued=0;preview_start("F9");}
 }
 if(toggle&&!manual)hud_note(1);
 /* One request per launch, after first successful main Present. An explicit
    key or diagnostic wins; never turn back on after F9-off or a resize. */
 if(preview_auto_start&&!preview_auto_done){preview_auto_done=1;if(!manual&&!toggle&&!frames_left&&!preview_left&&preview_start("AUTO_START"))hud_note(1);}
 if(capture_finished&&!frames_left&&!preview_left&&preview_queued){int q=preview_queued;preview_queued=0;if(q==3||q==2||scene_exported){if(preview_start(q==3?"F8_RESUME":q==1?"F8_CAPTURE_OK":"F9_QUEUED"))hud_note(1);}else message("PREVIEW_NOT_STARTED no successful F8 capture");}
 if(preview_resize_pending&&!frames_left&&!preview_left){preview_resize_pending=0;if(preview_start("RESIZE_RESUME"))hud_note(1);}
 msaa_poll_key(manual||toggle||capture_finished);
 if(frames_left){model_trace_reset();pass_id=0;om_seen=0;trace_events=trace_dropped=0;reset_pass();Line l;frame_line(&l,"FRAME_BEGIN");write_line(&l);refresh_context(main_ctx);}else if(preview_left){om_seen=0;last_rt_count=0;last_ds=0;refresh_context(main_ctx);}return hr;}
typedef void(API*SetSRVFn)(P,U,U,P const*);
static void API set_srv(P s,U start_slot,U n,P const*views){SetSRVFn f=(SetSRVFn)original(s,8);if(!f)return;f(s,start_slot,n,views);refresh_context(s);if(!capturing(s)||!views||start_slot>=128||n>128-start_slot||trace_events>=2000)return;for(U i=0;i<n;i++){U k=start_slot+i;if(last_inputs[k]!=views[i]){last_inputs[k]=views[i];trace_view(views[i],"PS_INPUT_REQUEST",k,1);}}}
typedef void(API*SetPSFn)(P,P,P const*,U);
static void API set_ps(P s,P ps,P const*classes,U n){SetPSFn f=(SetPSFn)original(s,9);if(!f)return;f(s,ps,classes,n);refresh_context(s);if(capturing(s)&&(!ps_seen||last_ps!=ps)){ps_seen=1;last_ps=ps;if(event_allowed()){Line l;frame_line(&l,"PS_SET");ptr(&l," ps=",ps);write_line(&l);}}}
typedef void(API*DrawFn)(P,U,U);
typedef void(API*DrawIndexedFn)(P,U,U,int);
typedef void(API*DrawInstancedFn)(P,U,U,U,U);
typedef void(API*DrawIndexedInstancedFn)(P,U,U,U,int,U);
static void API draw(P s,U count,U first){DrawFn f=(DrawFn)original(s,13);if(!f)return;count_call(s,C_DRAW);if(s!=main_ctx)extra_event(s,"OTHER_DRAW",0,13);if(capturing(s)){first_draw(s);++pass_draws;model_trace_draw(s,0,count,first,0,1,0,__builtin_return_address(0));}f(s,count,first);scene_mark_draw(s,0);}
static void API draw_indexed(P s,U count,U first,int base){if(scene_target_count!=4)scene_begin_pb_draw(s);DrawIndexedFn f=(DrawIndexedFn)original(s,12);if(!f)return;count_call(s,C_DRAW);if(s!=main_ctx)extra_event(s,"OTHER_DRAW",0,12);if(capturing(s)){first_draw(s);++pass_indexed;model_trace_draw(s,1,count,first,base,1,0,__builtin_return_address(0));}MaterialSaved saved={0};material_begin(s,&saved);P shadow_saved=shadow_filter_begin(s);if(shadow_saved){DrawIndexedFn current=(DrawIndexedFn)original(s,12);if(current)f=current;}f(s,count,first,base);scene_mark_draw(s,1);scene_replay(s,count,first,base);shadow_filter_end(s,shadow_saved);material_end(s,&saved);}
static void API draw_instanced(P s,U a,U b,U c,U d){DrawInstancedFn f=(DrawInstancedFn)original(s,21);if(!f)return;count_call(s,C_DRAW);if(s!=main_ctx)extra_event(s,"OTHER_DRAW",0,21);if(capturing(s)){first_draw(s);++pass_instanced;model_trace_draw(s,2,a,c,0,b,d,__builtin_return_address(0));}f(s,a,b,c,d);scene_mark_draw(s,0);}
static void API draw_indexed_instanced(P s,U a,U b,U c,int d,U e){DrawIndexedInstancedFn f=(DrawIndexedInstancedFn)original(s,20);if(!f)return;count_call(s,C_DRAW);if(s!=main_ctx)extra_event(s,"OTHER_DRAW",0,20);if(capturing(s)){first_draw(s);++pass_instanced;model_trace_draw(s,3,a,c,d,b,e,__builtin_return_address(0));}f(s,a,b,c,d,e);scene_mark_draw(s,0);}
typedef void(API*ClearRTFn)(P,P,const float*);
typedef void(API*ClearDSFn)(P,P,U,float,unsigned char);
static void API clear_rt(P s,P v,const float*c){ClearRTFn f=(ClearRTFn)original(s,50);if(!f)return;count_call(s,C_CLEAR);if(s!=main_ctx)extra_event(s,"OTHER_CLEAR",v,50);f(s,v,c);scene_clear_color(s,v,c);if(capturing(s)&&event_allowed()){Line l;frame_line(&l,"CLEAR_RTV");ptr(&l," view=",v);write_line(&l);}}
static void API clear_ds(P s,P v,U flags,float depth,unsigned char stencil){ClearDSFn f=(ClearDSFn)original(s,53);if(!f)return;count_call(s,C_CLEAR);if(s!=main_ctx)extra_event(s,"OTHER_CLEAR",v,53);f(s,v,flags,depth,stencil);scene_clear_depth(s,v,flags,depth,stencil);if(capturing(s)&&event_allowed()){Line l;frame_line(&l,"CLEAR_DSV");ptr(&l," view=",v);num(&l," flags=",flags);write_line(&l);}}
static U ps_created;
static U64 shader_dump_keys[256];static U shader_dump_count;
static __attribute__((noinline)) void dump_ps(const void*code,SZ size,U64 hash){
 if(!shader_dump||!code||size<32||size>1048576||!inipath[0])return;
 const unsigned char*b=code;if(b[0]!='D'||b[1]!='X'||b[2]!='B'||b[3]!='C')return;
 AcquireSRWLockExclusive(&data_lock);
 for(U i=0;i<shader_dump_count;i++)if(shader_dump_keys[i]==hash){ReleaseSRWLockExclusive(&data_lock);return;}
 if(shader_dump_count>=ARR(shader_dump_keys)){ReleaseSRWLockExclusive(&data_lock);return;}
 shader_dump_keys[shader_dump_count++]=hash;ReleaseSRWLockExclusive(&data_lock);
 W path[1024],name[40];static const W prefix[]=L"GkarielPS_";static const char hexchars[]="0123456789ABCDEF";U j=0,n=0;for(;prefix[j];j++)name[j]=prefix[j];for(U i=0;i<16;i++)name[j++]=(W)hexchars[(hash>>(60-4*i))&15];name[j++]='.';name[j++]='d';name[j++]='x';name[j++]='b';name[j++]='c';name[j]=0;
 while(inipath[n])++n;while(n&&inipath[n-1]!='\\'&&inipath[n-1]!='/')--n;if(!n||!join(path,inipath,n,name))return;
 P file=CreateFileW(path,0x40000000,3,0,2,0x80,0);if(file==(P)(U64)-1)return;U wrote=0;int ok=WriteFile(file,code,(U)size,&wrote,0)&&wrote==size;CloseHandle(file);Line l;start(&l,"PS_DUMP");hx(&l," hash=",hash);num(&l," bytes=",size);num(&l," saved=",ok);write_line(&l);
}
typedef H(API*CreatePSFn)(P,const void*,SZ,P,P*);
static H API create_ps(P s,const void*code,SZ size,P linkage,P*out){CreatePSFn f=(CreatePSFn)original(s,15);if(!f)return FAIL;H hr=f(s,code,size,linkage,out);if(OK(hr)&&out&&*out&&!linkage){material_register(*out,code,size);coverage_register(*out,code,size);scale_register(*out,code,size);shadow_filter_register(*out,code,size);}if(code&&size&&size<=4194304&&OK(hr)&&out&&*out&&limit(&ps_created,4096)){U64 h=14695981039346656037ull;const unsigned char*b=code;for(SZ i=0;i<size;i++)h=mix(h,b[i]);Line l;start(&l,"PS_CREATE");ptr(&l," ps=",*out);num(&l," bytes=",size);hx(&l," hash=",h);write_line(&l);dump_ps(code,size,h);}return hr;}
typedef H(API*BufferFn)(P,U,const void*,P*);
static H API buffer(P s,U idx,const void*iid,P*out){BufferFn f=(BufferFn)original(s,9);if(!f)return FAIL;H hr=f(s,idx,iid,out);P r=OK(hr)&&out?*out:0;remember(r);if(limit(&buffer_count,200)){Line l;start(&l,"BACKBUFFER");num(&l," index=",idx);ptr(&l," res=",r);hx(&l," hr=",(U)hr);write_line(&l);}return hr;}
typedef H(API*ResizeFn)(P,U,U,U,U,U);
static H API resize(P s,U n,U w,U h,U fmt,U flags){ResizeFn f=(ResizeFn)original(s,13);if(!f)return FAIL;int resume=0;
 if(s==main_swap){resume=preview_resume_resize&&(preview_left==PREVIEW_UNLIMITED||preview_resize_pending);preview_resize_pending=0;perf_reset();hud_clear();post_clear();post_shader_cache_clear();sharp_clear();material_clear();coverage_clear();shadow_filter_clear();sharp_fault=0;sharp_frames=0;post_fault=0;if(preview_left)scene_preview_stop("resize");scene_resize_reset();om_seen=0;last_rt_count=0;last_ds=0;if(preview_queued){preview_queued=0;message("PREVIEW_QUEUE_CANCELLED resize");}}
 H hr=f(s,n,w,h,fmt,flags);if(s==main_swap&&resume&&OK(hr)){preview_resize_pending=1;message("PREVIEW_RESUME_PENDING resize");}Line l;start(&l,"RESIZE");num(&l," n=",n);num(&l," w=",w);num(&l," h=",h);num(&l," fmt=",fmt);hx(&l," flags=",flags);hx(&l," hr=",(U)hr);write_line(&l);return hr;}
typedef H(API*CheckFn)(P,U,U,U*);
static void caps(P d,int is_main){U available=(1u<<2)|(1u<<4)|(1u<<8);static const U fmts[]={28,29,87,91,10,24,45,40,55,20,44,39,2,15,16,27,31,33,34,41,46};static const U counts[]={2,4,8};CheckFn check=(CheckFn)(*(P**)d)[30];for(U i=0;i<ARR(fmts);i++){Line l;start(&l,"MSAA_CAP");num(&l," fmt=",fmts[i]);for(U j=0;j<ARR(counts);j++){U q=0;H hr=check(d,fmts[i],counts[j],&q);if((fmts[i]==28||fmts[i]==45||(scene_target_count==4&&fmts[i]==10))&&(!OK(hr)||!q))available&=~(1u<<counts[j]);add(&l," ");dec(&l,counts[j]);num(&l,"x=",OK(hr)?q:0);if(!OK(hr))hx(&l,"/hr=",(U)hr);}write_line(&l);}if(is_main)msaa_supported_mask=available;}
/* Create and immediately release tiny isolated resources; never bind or draw to them. */
static int probed;
static void probe(P d){if(probed||!probe_msaa||!d)return;probed=1;
 static const U fmts[][3]={{28,28,28},{10,10,10},{44,45,46},{39,41,41},{27,31,31},{2,2,2},{15,16,16},{33,34,34}};
 for(U i=0;i<ARR(fmts);i++)for(U n=2;n<=8;n*=2){int depth=fmts[i][0]==44;Tex td={16,16,1,1,fmts[i][0],{n,0},0,depth?0x48:0x28,0,0};
 U outputdesc[8]={fmts[i][1],depth?5u:6u,0,0,0,0,0,0},srvdesc[8]={fmts[i][2],6,0,0,0,0,0,0};P r=0,out=0,srv=0;
 H texhr=((TexFn)(*(P**)d)[5])(d,&td,0,&r);H outhr=FAIL,srvhr=FAIL;
 if(OK(texhr)&&r){outhr=((ViewFn)(*(P**)d)[depth?10:9])(d,r,(const View*)outputdesc,&out);srvhr=((ViewFn)(*(P**)d)[7])(d,r,(const View*)srvdesc,&srv);}
 Line l;start(&l,"MSAA_PROBE");num(&l," samples=",n);num(&l," textureFmt=",fmts[i][0]);num(&l," outputFmt=",fmts[i][1]);num(&l," srvFmt=",fmts[i][2]);hx(&l," texHR=",(U)texhr);hx(&l," outputHR=",(U)outhr);hx(&l," srvHR=",(U)srvhr);num(&l," allCreated=",OK(texhr)&&OK(outhr)&&OK(srvhr)&&r&&out&&srv);write_line(&l);
 release_ref(srv);release_ref(out);release_ref(r);
 }}
#include "gpu_probe.h"
#include "render_scale.h"
#include "scene_probe.h"
#include "post_aa.h"
#include "texture_af.h"
#include "material_af.h"
#include "coverage.h"
#include "hud.h"
#include "clarity.h"
#include "shadow_native.h"
#include "shadow_filter.h"
#include "model_trace.h"
static void context_hooks(P ctx);
typedef void(API*ImmediateFn)(P,P*);
static void API get_immediate(P d,P*out){ImmediateFn f=(ImmediateFn)original(d,40);if(!f)return;f(d,out);if(out&&*out){context_hooks(*out);refresh_context(*out);if(unique(mix(0x304,(U64)*out))){Line l;start(&l,"GET_IMMEDIATE_CONTEXT");ptr(&l," ctx=",*out);write_line(&l);}}}
static H API create_deferred(P d,U flags,P*out){DeferredFn f=(DeferredFn)original(d,27);if(!f)return FAIL;H h=f(d,flags,out);if(OK(h)&&out&&*out){context_hooks(*out);Line l;start(&l,"DEFERRED_CONTEXT_CREATED");ptr(&l," ctx=",*out);write_line(&l);}return h;}
static H API finish_cmd(P s,int restore,P*out){FinishFn f=(FinishFn)original(s,114);if(!f)return FAIL;H h=f(s,restore,out);count_call(s,C_FINISH);extra_event(s,"FINISH_COMMAND_LIST",OK(h)&&out?*out:0,(U)restore);return h;}
static void API execute_cmd(P s,P cmd,int restore){ExecuteFn f=(ExecuteFn)original(s,58);if(!f)return;count_call(s,C_EXEC);extra_event(s,"EXECUTE_COMMAND_LIST",cmd,(U)restore);model_trace_opaque(s);f(s,cmd,restore);scene_mark_draw(s,0);}
typedef void(API*DrawAutoFn)(P);
typedef void(API*IndirectFn)(P,P,U);
static void API draw_auto(P s){DrawAutoFn f=(DrawAutoFn)original(s,38);if(!f)return;count_call(s,C_DRAW);extra_event(s,"DRAW_AUTO",0,0);if(capturing(s)){first_draw(s);++pass_draws;model_trace_opaque(s);}f(s);scene_mark_draw(s,0);}
static void indirect(P s,P b,U off,U slot){IndirectFn f=(IndirectFn)original(s,slot);if(!f)return;count_call(s,C_DRAW);extra_event(s,"DRAW_INDIRECT",b,slot);if(capturing(s)){first_draw(s);++pass_instanced;model_trace_opaque(s);}f(s,b,off);scene_mark_draw(s,0);}
static void API draw_indexed_indirect(P s,P b,U off){indirect(s,b,off,39);}
static void API draw_indirect(P s,P b,U off){indirect(s,b,off,40);}
static void context_hooks(P ctx){if(!ctx||!trace_bind)return;install(ctx,33,(P)om,"Context.OMSetRenderTargets");install(ctx,57,(P)resolve,"Context.ResolveSubresource");if(trace_frames){install(ctx,8,(P)set_srv,"Context.PSSetShaderResources");install(ctx,9,(P)set_ps,"Context.PSSetShader");install(ctx,12,(P)draw_indexed,"Context.DrawIndexed");install(ctx,13,(P)draw,"Context.Draw");install(ctx,20,(P)draw_indexed_instanced,"Context.DrawIndexedInstanced");install(ctx,21,(P)draw_instanced,"Context.DrawInstanced");install(ctx,38,(P)draw_auto,"Context.DrawAuto");install(ctx,39,(P)draw_indexed_indirect,"Context.DrawIndexedInstancedIndirect");install(ctx,40,(P)draw_indirect,"Context.DrawInstancedIndirect");install(ctx,50,(P)clear_rt,"Context.ClearRenderTargetView");install(ctx,53,(P)clear_ds,"Context.ClearDepthStencilView");install(ctx,58,(P)execute_cmd,"Context.ExecuteCommandList");install(ctx,114,(P)finish_cmd,"Context.FinishCommandList");}}
/* The Microsoft runtime can replace lazy dispatch entries when its pipeline
   state changes. Refresh only known slots on the main immediate context;
   leave external hooks alone. Never cache the old lazy thunk as the new target. */
static void refresh_context(P ctx){
 if(!recover_hooks||!trace_frames||!trace_bind||!ctx||ctx!=main_ctx||(recovery_capture_only&&!frames_left&&!preview_left))return;
 P*vt=*(P**)ctx;
 static const struct {U slot;P replacement;} wanted[]={
  {12,(P)draw_indexed},{13,(P)draw},{20,(P)draw_indexed_instanced},{21,(P)draw_instanced},
  {38,(P)draw_auto},{39,(P)draw_indexed_indirect},{40,(P)draw_indirect},
  {50,(P)clear_rt},{53,(P)clear_ds},{58,(P)execute_cmd},{114,(P)finish_cmd}};
 for(U k=0;k<ARR(wanted);k++){
  U slot=wanted[k].slot;P repl=wanted[k].replacement;
  P current=__atomic_load_n(&vt[slot],__ATOMIC_ACQUIRE);
  if(!current||current==repl)continue;
  P owner=0;int status=0;
  if(!GetModuleHandleExW(6,(const W*)current,&owner)||owner!=real){
   if(unique(mix(mix(0xF11,(U64)current),slot))){Line l;start(&l,"CONTEXT_RECOVERY_SKIPPED");num(&l," slot=",slot);ptr(&l," current=",current);add(&l," reason=external-or-unknown-module");write_line(&l);}continue;
  }
  AcquireSRWLockExclusive(&hook_lock);
  for(U i=0;i<hook_count;i++){
   Hook*h=&hooks[i];if(h->table!=vt||h->slot!=slot||h->replacement!=repl)continue;
   U old=0;if(VirtualProtect(&vt[slot],sizeof(P),0x40,&old)){
    P expect=current;
    /* original() is protected by this same lock, so a new hook cannot
       forward until the corresponding original is updated. */
    if(__atomic_compare_exchange_n(&vt[slot],&expect,repl,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){h->original=current;status=1;}
    U tmp;if(!VirtualProtect(&vt[slot],sizeof(P),old,&tmp))status=status==1?2:-1;
   }else status=-1;
   break;
  }
  ReleaseSRWLockExclusive(&hook_lock);
  if(status>0)__atomic_fetch_add(&rearmed_total,1,__ATOMIC_RELAXED);
  if((status>0&&limit(&rearm_logs,160))||(status<=0&&unique(mix(mix(0xF12,(U64)current),slot)))){Line l;start(&l,status>0?"CONTEXT_REARMED":"CONTEXT_RECOVERY_FAILED");num(&l," slot=",slot);ptr(&l," current=",current);if(status==2)add(&l," WARNING protection restore failed");write_line(&l);}
 }
}
static void device_hooks(P d,P ctx,P sw){if(!enabled)return;if(trace_frames&&trace_bind&&ctx&&sw&&!main_swap){main_ctx=ctx;main_swap=sw;}if(d){caps(d,ctx&&sw&&ctx==main_ctx&&sw==main_swap);if(sw){probe(d);gpu_probe(d,ctx);}install(d,5,(P)create_tex,"Device.CreateTexture2D");install(d,7,(P)create_srv,"Device.CreateShaderResourceView");install(d,9,(P)create_rtv,"Device.CreateRenderTargetView");install(d,10,(P)create_dsv,"Device.CreateDepthStencilView");if(af_level)install(d,23,(P)create_sampler,"Device.CreateSamplerState AF");if(trace_frames&&trace_bind){install(d,15,(P)create_ps,"Device.CreatePixelShader");install(d,27,(P)create_deferred,"Device.CreateDeferredContext");install(d,40,(P)get_immediate,"Device.GetImmediateContext");}}context_hooks(ctx);if(sw&&ctx&&ctx==main_ctx&&sw==main_swap&&d)shadow_try_install(d);if(sw){install(sw,9,(P)buffer,"SwapChain.GetBuffer");install(sw,13,(P)resize,"SwapChain.ResizeBuffers");if(trace_frames&&trace_bind)install(sw,8,(P)present,"SwapChain.Present");}}

typedef H(API*CreateSwap)(P,U,P,U,const U*,U,U,const Swap*,P*,P*,U*,P*);
typedef H(API*CreateDev)(P,U,P,U,const U*,U,U,P*,U*,P*);
__declspec(dllexport) H API D3D11CreateDeviceAndSwapChain(P a,U t,P m,U flags,const U*levels,U nl,U sdk,const Swap*sd,P*sw,P*d,U*fl,P*ctx){CreateSwap f=(CreateSwap)real_proc("D3D11CreateDeviceAndSwapChain");if(!f)return FAIL;if(enabled)swaplog(sd,"SWAP_REQUEST");H hr=f(a,t,m,flags,levels,nl,sdk,sd,sw,d,fl,ctx);if(enabled){Line l;start(&l,"CREATE_DEVICE_AND_SWAP");hx(&l," hr=",(U)hr);if(OK(hr)&&fl)hx(&l," feature=",*fl);write_line(&l);if(OK(hr)){P sc=sw?*sw:0;if(sc){typedef H(API*GetDesc)(P,Swap*);Swap actual;H x=((GetDesc)(*(P**)sc)[12])(sc,&actual);if(OK(x))swaplog(&actual,"SWAP_ACTUAL");}device_hooks(d?*d:0,ctx?*ctx:0,sc);}}return hr;}
__declspec(dllexport) H API D3D11CreateDevice(P a,U t,P m,U flags,const U*levels,U nl,U sdk,P*d,U*fl,P*ctx){CreateDev f=(CreateDev)real_proc("D3D11CreateDevice");if(!f)return FAIL;H hr=f(a,t,m,flags,levels,nl,sdk,d,fl,ctx);if(enabled){Line l;start(&l,"CREATE_DEVICE");hx(&l," hr=",(U)hr);if(OK(hr)&&fl)hx(&l," feature=",*fl);write_line(&l);if(OK(hr))device_hooks(d?*d:0,ctx?*ctx:0,0);}return hr;}
int API DllMain(P mod,U reason,P reserved){(void)reserved;if(reason==1){self=mod;DisableThreadLibraryCalls(mod);}return 1;}
