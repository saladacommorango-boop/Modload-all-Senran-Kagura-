/* V010: isolated replay; F9 preview checks the real MSAA color before committing.
   F8 diagnostics remain read-only. No game depth or auxiliary MRT is written. */
typedef struct { P view; float color[4]; float depth; U flags; unsigned char stencil; int dirty; } SceneClear;
static SceneClear scene_clears[32];static U scene_clear_n,scene_attempt_frame;
typedef struct {P rt[4],ds,source,ms[5],mv[5],resolved,stage[2]; U w,h,rw,rh,scale,draws,n,formats[4]; int active,failed,seeded,preview,precommit_skip;P owner;} Scene;
static Scene scene;
typedef struct {P owner,ms[5],mv[5],vs,ps,raster,guard_ps,guard_tex[2],guard_srv[2],guard_dc;U w,h,rw,rh,scale,samples,n;} PreviewCache;
static PreviewCache preview_cache;
static void preview_cache_clear(void){for(U i=0;i<5;i++){release_ref(preview_cache.mv[i]);release_ref(preview_cache.ms[i]);}release_ref(preview_cache.vs);release_ref(preview_cache.ps);release_ref(preview_cache.raster);release_ref(preview_cache.guard_ps);release_ref(preview_cache.guard_dc);for(U i=0;i<2;i++){release_ref(preview_cache.guard_srv[i]);release_ref(preview_cache.guard_tex[i]);}preview_cache=(PreviewCache){0};}
static void preview_cache_retain(void){for(U i=0;i<5;i++){preview_cache.ms[i]=scene.ms[i];preview_cache.mv[i]=scene.mv[i];scene.ms[i]=scene.mv[i]=0;}preview_cache.owner=scene.owner;preview_cache.w=scene.w;preview_cache.h=scene.h;preview_cache.rw=scene.rw;preview_cache.rh=scene.rh;preview_cache.scale=scene.scale;preview_cache.samples=scene_samples;preview_cache.n=scene.n;}
static void scene_release(void);
static void scene_preview_stop(const char*reason){preview_left=0;if(scene.active&&scene.preview)scene_release();preview_cache_clear();coverage_clear();shadow_filter_clear();Line l;start(&l,"PREVIEW_END");add(&l," reason=");add(&l,reason);num(&l," appliedFrames=",preview_applied);num(&l," replayedDraws=",preview_draws);num(&l," replayOnlyFrames=",preview_replay_only_frames);num(&l," framesSeen=",preview_frames_seen);write_line(&l);}
static SceneClear*scene_clear_find(P v,int create){for(U i=0;i<scene_clear_n;i++)if(scene_clears[i].view==v)return &scene_clears[i];if(!create||!v||scene_clear_n>=ARR(scene_clears))return 0;SceneClear*c=&scene_clears[scene_clear_n++];*c=(SceneClear){0};c->view=v;return c;}
static void scene_reset_frame(void){scene_clear_n=0;}
static int scene_wanted(P s){return scene_samples&&s==main_ctx&&((frames_left&&!scene_exported)||preview_left);}
static void scene_clear_color(P s,P v,const float*c){if(!scene_wanted(s)||!c)return;if(scene.active){scene.failed=1;return;}SceneClear*r=scene_clear_find(v,1);if(r){for(U i=0;i<4;i++)r->color[i]=c[i];r->flags=0x100;r->dirty=0;}}
static void scene_clear_depth(P s,P v,U flags,float depth,unsigned char stencil){if(!scene_wanted(s))return;if(scene.active){scene.failed=1;return;}SceneClear*r=scene_clear_find(v,1);if(r){r->flags=flags;r->depth=depth;r->stencil=stencil;r->dirty=0;}}
static void scene_mark_draw(P s,int indexed){if(!scene_wanted(s))return;if(scene.active){if(!indexed)scene.failed=1;return;}for(U i=0;i<last_rt_count&&i<8;i++){SceneClear*r=scene_clear_find(last_rts[i],0);if(r)r->dirty=1;}SceneClear*d=scene_clear_find(last_ds,0);if(d)d->dirty=1;}
static void scene_release(void){for(U i=0;i<5;i++){release_ref(scene.mv[i]);release_ref(scene.ms[i]);}release_ref(scene.source);release_ref(scene.resolved);release_ref(scene.stage[0]);release_ref(scene.stage[1]);scene=(Scene){0};}
static void scene_resize_reset(void){scene_release();preview_cache_clear();scene_reset_frame();scene_attempt_frame=~0u;render_scale_fault=0;}
static int scene_same(U n,P const*rt,P ds){if(n!=scene.n||!rt||ds!=scene.ds)return 0;for(U i=0;i<scene.n;i++)if(rt[i]!=scene.rt[i])return 0;return 1;}
typedef void(API*GetDeviceFn)(P,P*);
typedef void(API*GetOMFn)(P,U,P*,P*);
typedef void(API*GetOMUAVFn)(P,U,P*,P*,U,U,P*);
typedef void(API*GetSOFn)(P,U,P*);
typedef void(API*GetPredFn)(P,P*,int*);
typedef void(API*GetTopoFn)(P,U*);
static int scene_safe(P c){P*vt=*(P**)c;P rt[8]={0},ds=0,uav[8]={0},so[4]={0},pred=0;int predval=0,ok=1;U topo=0;U check=scene.n!=4?8:4;
 ((GetOMFn)vt[89])(c,check,rt,&ds);((GetOMUAVFn)vt[90])(c,0,0,0,scene.n,8-scene.n,uav);((GetSOFn)vt[93])(c,4,so);((GetPredFn)vt[86])(c,&pred,&predval);((GetTopoFn)vt[83])(c,&topo);
 if(ds!=scene.ds||pred||!(topo==4||topo==5))ok=0;
 for(U i=0;i<check;i++){if(rt[i]!=(i<scene.n?scene.rt[i]:0))ok=0;release_ref(rt[i]);}for(U i=0;i<8-scene.n;i++){if(uav[i])ok=0;release_ref(uav[i]);}for(U i=0;i<4;i++){if(so[i])ok=0;release_ref(so[i]);}release_ref(ds);release_ref(pred);return ok;}
/* Initialize every private MRT from the original single-sampled content.
   The deferred list has its own state; execution restores immediate state. */
static const char scene_seed_ps[]="Texture2D<float4> a:register(t0);Texture2D<float4> b:register(t1);Texture2D<float4> c:register(t2);Texture2D<float4> d:register(t3);struct O{float4 a:SV_Target0;float4 b:SV_Target1;float4 c:SV_Target2;float4 d:SV_Target3;};O main(float4 p:SV_Position){O o;int3 q=int3(int2(p.xy),0);o.a=a.Load(q);o.b=b.Load(q);o.c=c.Load(q);o.d=d.Load(q);return o;}";
static const char scene_seed_ps1[]="Texture2D<float4> a:register(t0);float4 main(float4 p:SV_Position):SV_Target0{return a.Load(int3(int2(p.xy),0));}";
static const char scene_seed_ps2[]="Texture2D<float4> a:register(t0);Texture2D<float4> b:register(t1);struct O{float4 a:SV_Target0;float4 b:SV_Target1;};O main(float4 p:SV_Position){O o;int3 q=int3(int2(p.xy),0);o.a=a.Load(q);o.b=b.Load(q);return o;}";
static H scene_seed_record(P d,P immediate,P vs,P ps,P raster){
 P src[4]={0},srv[4]={0},dc=0,cmd=0;H hr=FAIL;
 for(U i=0;i<scene.n;i++){((GetResourceFn)(*(P**)scene.rt[i])[7])(scene.rt[i],&src[i]);if(!src[i]){hr=FAIL;goto done;}U vd[8]={scene.formats[i],4,0,1,0,0,0,0};P f=original(d,7);if(!f)f=(*(P**)d)[7];hr=((ViewFn)f)(d,src[i],(const View*)vd,&srv[i]);if(!OK(hr)||!srv[i]){if(OK(hr))hr=FAIL;goto done;}}
 {P f=original(d,27);if(!f)f=(*(P**)d)[27];if(!f){hr=FAIL;goto done;}hr=((DeferredFn)f)(d,0,&dc);if(!OK(hr)||!dc){if(OK(hr))hr=FAIL;goto done;}}
 {P*vt=*(P**)dc;float vp[6]={0,0,(float)(scene.rw?scene.rw:scene.w),(float)(scene.rh?scene.rh:scene.h),0,1};P empty[4]={0};
 ((OMFn)vt[33])(dc,scene.n,scene.mv,0);((RasterFn)vt[43])(dc,raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);
 ((ShaderSet)vt[11])(dc,vs,0,0);((ShaderSet)vt[9])(dc,ps,0,0);((SetSRVFn)vt[8])(dc,0,scene.n,srv);((DrawFn)vt[13])(dc,3,0);
 ((SetSRVFn)vt[8])(dc,0,scene.n,empty);((OMFn)vt[33])(dc,0,0,0);hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){if(OK(hr))hr=FAIL;goto done;}}
 {P f=original(immediate,58);if(!f)f=(*(P**)immediate)[58];if(!f){hr=FAIL;goto done;}((ExecuteFn)f)(immediate,cmd,1);hr=0;}
 done:release_ref(cmd);release_ref(dc);for(U i=0;i<4;i++){release_ref(srv[i]);release_ref(src[i]);}return hr;
}
static CompileFn scene_compiler(void){static W path[1024],full[1024];static CompileFn compiler;
 if(!compiler){U n=GetSystemDirectoryW(path,ARR(path));if(!n||n>=ARR(path)||!join(full,path,n,L"\\d3dcompiler_47.dll"))return 0;P dll=LoadLibraryW(full);if(!dll)return 0;compiler=(CompileFn)GetProcAddress(dll,"D3DCompile");}return compiler;
}
static H scene_seed(P d,P c){H hr=FAIL;P vs=0,ps=0,raster=0;Raster desc={3,1,0,0,0,0,1,0,1,0};
 if(scene.preview&&preview_cache.vs&&preview_cache.ps&&preview_cache.raster)return scene_seed_record(d,c,preview_cache.vs,preview_cache.ps,preview_cache.raster);
 CompileFn compiler=scene_compiler();if(!compiler)return FAIL;
 if(!OK(compile_shader(d,compiler,probe_full_vs,"vs_5_0",12,&vs))||!vs)goto done;
 if(!OK(compile_shader(d,compiler,scene.scale>100?scale_seed_source(scene.n,scene.scale):scene.n==1?scene_seed_ps1:scene.n==2?scene_seed_ps2:scene_seed_ps,"ps_5_0",15,&ps))||!ps)goto done;
 if(!OK(((StateFn)(*(P**)d)[22])(d,&desc,&raster))||!raster)goto done;
 hr=scene_seed_record(d,c,vs,ps,raster);
 if(OK(hr)&&scene.preview){preview_cache.owner=d;preview_cache.vs=vs;preview_cache.ps=ps;preview_cache.raster=raster;vs=ps=raster=0;}
 done:release_ref(raster);release_ref(ps);release_ref(vs);return hr;
}
static void scene_begin(P c,U n,P const*rt,P ds){if(!scene_wanted(c)||scene.active||!scene_profile_matches(n)||!rt||!ds||scene_attempt_frame==frame_id||(preview_left&&!scene_seed_color))return;
 U formats[4]={28,n==2?28:10,28,28};Tex td[5];U fmt,dim;P r;
 for(U j=0;j<=n;j++){U i=j==n?4:j;P v=i==4?ds:rt[i];if(!view_desc(v,&td[i],&r,&fmt,&dim))return;if(td[i].SampleDesc.Count!=1||td[i].MipLevels!=1||td[i].ArraySize!=1||td[i].Usage||td[i].MiscFlags||td[i].CPUAccessFlags||td[i].Width<320||td[i].Height<200||td[i].Width>4096||td[i].Height>4096||td[i].Width!=td[0].Width||td[i].Height!=td[0].Height)return;if(i==4){if(td[i].Format!=44||fmt!=45||dim!=3||td[i].BindFlags!=0x48)return;}else if(td[i].Format!=formats[i]||fmt!=formats[i]||dim!=4||td[i].BindFlags!=0x28)return;}
 if(n!=4){typedef H(API*GetSwapDescFn)(P,Swap*);Swap sd={0};if(!main_swap||!OK(((GetSwapDescFn)(*(P**)main_swap)[12])(main_swap,&sd))||td[0].Width!=sd.BufferDesc.Width||td[0].Height!=sd.BufferDesc.Height)return;}
 scene_attempt_frame=frame_id;
 SceneClear*clr=scene_clear_find(rt[0],0),*depth=scene_clear_find(ds,0);if(!clr||!depth||depth->dirty||clr->flags!=0x100||(depth->flags&3)!=3){message("SCENE_SKIP original color/depth unavailable or depth not freshly cleared");return;}if(clr->dirty&&!scene_seed_color){message("SCENE_SKIP dirty color and seeding disabled");return;}
 if(n!=4){if(clr->dirty||!scene_seed_color){message("SCENE_SKIP PB requires fresh color and depth");return;}for(U i=1;i<n;i++){SceneClear*aux=scene_clear_find(rt[i],0);if(!aux||aux->dirty||aux->flags!=0x100){message("SCENE_SKIP PB requires all colors freshly cleared");return;}}}
 P d=0;((GetDeviceFn)(*(P**)c)[3])(c,&d);if(!d){message("SCENE_SKIP no device");return;}
 P*dv=*(P**)d;H h=FAIL;const char*step="targets";scene.w=td[0].Width;scene.h=td[0].Height;scene.preview=preview_left!=0;scene.owner=d;scene.n=n;for(U i=0;i<n;i++){scene.rt[i]=rt[i];scene.formats[i]=formats[i];}scene.ds=ds;
 scene.scale=(scene.preview&&n!=4&&!render_scale_fault)?render_scale:100;
 if(!scale_dimensions(scene.w,scene.h,n,scene_samples,scene.scale,&scene.rw,&scene.rh)){scale_fallback("size_or_budget");scene.scale=100;}
 if(n!=4&&!scene_safe(c)){step="PB original state";goto fail;}
 if(scene.preview&&(preview_cache.owner!=d||preview_cache.w!=scene.w||preview_cache.h!=scene.h||preview_cache.samples!=scene_samples||preview_cache.n!=n||preview_cache.scale!=scene.scale||preview_cache.rw!=scene.rw||preview_cache.rh!=scene.rh)){preview_cache_clear();preview_cache.owner=d;preview_cache.w=scene.w;preview_cache.h=scene.h;preview_cache.rw=scene.rw;preview_cache.rh=scene.rh;preview_cache.scale=scene.scale;preview_cache.samples=scene_samples;preview_cache.n=n;}
 ((GetResourceFn)(*(P**)rt[0])[7])(rt[0],&scene.source);if(!scene.source)goto fail;
 if(scene.preview&&preview_cache.ms[0]){for(U i=0;i<5;i++){scene.ms[i]=preview_cache.ms[i];scene.mv[i]=preview_cache.mv[i];preview_cache.ms[i]=preview_cache.mv[i]=0;}}
 else for(U j=0;j<=n;j++){U i=j==n?4:j;Tex t=td[i];t.Width=scene.rw;t.Height=scene.rh;t.SampleDesc.Count=scene_samples;t.SampleDesc.Quality=0;t.BindFlags=i==4?0x40:0x20;h=((TexFn)dv[5])(d,&t,0,&scene.ms[i]);if(!OK(h)||!scene.ms[i])goto fail;h=make_view(d,scene.ms[i],i==4?45:formats[i],i==4?5:6,i==4?10:9,&scene.mv[i]);if(!OK(h)||!scene.mv[i])goto fail;}
 if(!scene.preview){Tex t=td[0];t.BindFlags=0;step="resolve texture";h=((TexFn)dv[5])(d,&t,0,&scene.resolved);if(!OK(h)||!scene.resolved)goto fail;t.Usage=3;t.CPUAccessFlags=0x20000;step="readback textures";for(U i=0;i<2;i++){h=((TexFn)dv[5])(d,&t,0,&scene.stage[i]);if(!OK(h)||!scene.stage[i])goto fail;}}
 {ClearRTFn cr=(ClearRTFn)original(c,50);ClearDSFn cd=(ClearDSFn)original(c,53);step="clear functions";if(!cr||!cd)goto fail;float zero[4]={0,0,0,0};for(U i=0;i<n;i++)cr(c,scene.mv[i],i?zero:clr->color);cd(c,scene.mv[4],depth->flags,depth->depth,depth->stencil);}
 if(scene_seed_color){step="seed color MRTs";h=scene_seed(d,c);if(!OK(h))goto fail;scene.seeded=1;refresh_context(c);if(!scene.preview)message(n==1?"SCENE_SEED_OK single color target initialized from original":n==2?"SCENE_SEED_OK both color targets initialized from originals":"SCENE_SEED_OK all four color targets initialized from originals");}
 scene.active=1;if(!scene.preview){Line l;start(&l,"SCENE_BEGIN");num(&l," frame=",frame_id);num(&l," samples=",scene_samples);num(&l," targets=",scene.n);num(&l," w=",scene.w);num(&l," h=",scene.h);num(&l," seeded=",scene.seeded);write_line(&l);}release_ref(d);return;
 fail:if(scene.scale>100){scale_fallback("private_setup");preview_cache_clear();}{Line l;start(&l,"SCENE_SKIP");add(&l," stage=");add(&l,step);hx(&l," hr=",(U)h);write_line(&l);}release_ref(d);scene_release();}
/* PB: validate the actual 1/2-target geometry pass after fresh clears. */
static void scene_begin_pb_draw(P c){
 U n=last_rt_count;
 if(!scene_wanted(c)||scene.active||scene_target_count==4||scene_attempt_frame==frame_id||!(n==1||n==2)||!scene_profile_matches(n)||!last_ds||!om_seen)return;
 SceneClear*d=scene_clear_find(last_ds,0);if(!d||d->dirty||(d->flags&3)!=3)return;
 for(U i=0;i<n;i++){SceneClear*a=scene_clear_find(last_rts[i],0);if(!a||a->dirty||a->flags!=0x100)return;}
 P rt[8]={0},ds=0;((GetOMFn)(*(P**)c)[89])(c,8,rt,&ds);int match=ds==last_ds;
 for(U i=0;i<n;i++)if(!rt[i]||rt[i]!=last_rts[i])match=0;for(U i=n;i<8;i++)if(rt[i])match=0;
 if(match)scene_begin(c,n,rt,ds);for(U i=0;i<8;i++)release_ref(rt[i]);release_ref(ds);
}
static void scene_replay(P c,U count,U first,int base){if(!scene.active||scene.failed||c!=main_ctx)return;if(!scene_safe(c)){scene.failed=1;message("SCENE_ABORT unexpected topology, targets, predication, SO or UAV");return;}
 ScaleSaved scale={0};if(scene.scale>100&&!scale_state_prepare(c,scene.w,scene.h,scene.rw,scene.rh,&scale)){scene.failed=1;scale_fallback("shader_or_raster_state");return;}
 OMFn set=(OMFn)original(c,33);if(!set){scene.failed=1;return;}set(c,scene.n,scene.mv,scene.mv[4]);if(scene.scale>100)scale_state_set(c,&scale,1);
 CutSaved cut={0};coverage_begin(c,&cut);P drawfn=(*(P**)c)[12];if(drawfn==(P)draw_indexed)drawfn=original(c,12);if(drawfn){((DrawIndexedFn)drawfn)(c,count,first,base);++scene.draws;}else scene.failed=1;coverage_end(c,&cut,drawfn!=0);
 if(scene.scale>100)scale_state_set(c,&scale,0);set(c,scene.n,scene.rt,scene.ds);refresh_context(c);
}
static void put32(unsigned char*p,U n){for(U i=0;i<4;i++)p[i]=(unsigned char)(n>>(8*i));}
static int scene_write(P f,const void*p,U n){U wrote=0;return WriteFile(f,p,n,&wrote,0)&&wrote==n;}
static int scene_bmp(const W*name,const Mapped*m,U w,U h){if(!m->data||m->row<w*4||w>4096)return 0;W path[1024];U n=0;while(inipath[n])++n;while(n&&inipath[n-1]!='\\'&&inipath[n-1]!='/')--n;if(!n||!join(path,inipath,n,name))return 0;P f=CreateFileW(path,0x40000000,3,0,2,0x80,0);if(f==(P)(U64)-1)return 0;unsigned char hdr[54]={0};hdr[0]='B';hdr[1]='M';put32(hdr+2,54+w*h*4);put32(hdr+10,54);put32(hdr+14,40);put32(hdr+18,w);put32(hdr+22,0u-h);hdr[26]=1;hdr[28]=32;put32(hdr+34,w*h*4);int ok=scene_write(f,hdr,54);static unsigned char row[4096*4];for(U y=0;y<h&&ok;y++){const unsigned char*p=(const unsigned char*)m->data+(SZ)y*m->row;for(U x=0;x<w;x++){row[x*4]=p[x*4+2];row[x*4+1]=p[x*4+1];row[x*4+2]=p[x*4];row[x*4+3]=255;}ok=scene_write(f,row,w*4);}CloseHandle(f);return ok;}
/* Half float to a clamped [0,1] preview. Raw differences are measured separately. */
static U scene_half_u8(const unsigned char*p){U h=(U)p[0]|((U)p[1]<<8),e=(h>>10)&31,m=h&1023;if(h&0x8000)return 0;if(e==31)return m?0:255;if(e>=15)return 255;if(!e)return 0;return ((1024+m)*255u+(1u<<(24-e)))>>(25-e);}
static int scene_bmp_half(const W*name,const Mapped*m,U w,U h){if(!m->data||m->row<w*8||w>4096)return 0;W path[1024];U n=0;while(inipath[n])++n;while(n&&inipath[n-1]!='\\'&&inipath[n-1]!='/')--n;if(!n||!join(path,inipath,n,name))return 0;P f=CreateFileW(path,0x40000000,3,0,2,0x80,0);if(f==(P)(U64)-1)return 0;unsigned char hdr[54]={0};hdr[0]='B';hdr[1]='M';put32(hdr+2,54+w*h*4);put32(hdr+10,54);put32(hdr+14,40);put32(hdr+18,w);put32(hdr+22,0u-h);hdr[26]=1;hdr[28]=32;put32(hdr+34,w*h*4);int ok=scene_write(f,hdr,54);static unsigned char row[4096*4];for(U y=0;y<h&&ok;y++){const unsigned char*p=(const unsigned char*)m->data+(SZ)y*m->row;for(U x=0;x<w;x++){row[x*4]=scene_half_u8(p+x*8+4);row[x*4+1]=scene_half_u8(p+x*8+2);row[x*4+2]=scene_half_u8(p+x*8);row[x*4+3]=255;}ok=scene_write(f,row,w*4);}CloseHandle(f);return ok;}
static void scene_dump_extra(P c,U slot){
 static const W*names[3][2]={{L"GkarielMRT1_Original.bmp",L"GkarielMRT1_MSAA.bmp"},{L"GkarielMRT2_Original.bmp",L"GkarielMRT2_MSAA.bmp"},{L"GkarielMRT3_Original.bmp",L"GkarielMRT3_MSAA.bmp"}};
 P d=0,src=0,rs=0,st[2]={0};Mapped m[2]={{0},{0}};int mapped[2]={0},saved=0;U changed=0,fmt=scene.formats[slot],bpp=fmt==10?8:4;H hr=FAIL;
 ((GetDeviceFn)(*(P**)c)[3])(c,&d);if(!d)goto done;((GetResourceFn)(*(P**)scene.rt[slot])[7])(scene.rt[slot],&src);if(!src)goto done;
 {Tex t;if(!resource_desc(src,&t))goto done;t.BindFlags=0;TexFn tex=(TexFn)(*(P**)d)[5];hr=tex(d,&t,0,&rs);if(!OK(hr)||!rs)goto done;t.Usage=3;t.CPUAccessFlags=0x20000;for(U i=0;i<2;i++){hr=tex(d,&t,0,&st[i]);if(!OK(hr)||!st[i])goto done;}}
 {P*vt=*(P**)c;ResolveFn res=(ResolveFn)original(c,57);if(!res){hr=FAIL;goto done;}res(c,rs,0,scene.ms[slot],0,fmt);((CopyFn)vt[47])(c,st[0],src);((CopyFn)vt[47])(c,st[1],rs);
 for(U i=0;i<2;i++){hr=((MapFn)vt[14])(c,st[i],0,1,0,&m[i]);if(!OK(hr))goto done;mapped[i]=1;if(!m[i].data||m[i].row<scene.w*bpp){hr=FAIL;goto done;}}
 for(U y=0;y<scene.h;y++){const unsigned char*a=(const unsigned char*)m[0].data+(SZ)y*m[0].row,*b=(const unsigned char*)m[1].data+(SZ)y*m[1].row;for(U x=0;x<scene.w;x++){for(U k=0;k<bpp;k++)if(a[x*bpp+k]!=b[x*bpp+k]){++changed;break;}}}
 for(U i=0;i<2;i++){int ok=fmt==10?scene_bmp_half(names[slot-1][i],&m[i],scene.w,scene.h):scene_bmp(names[slot-1][i],&m[i],scene.w,scene.h);if(!ok){hr=FAIL;goto done;}}saved=1;}
 done:for(U i=0;i<2;i++){if(mapped[i])((UnmapFn)(*(P**)c)[15])(c,st[i],0);release_ref(st[i]);}release_ref(rs);release_ref(src);release_ref(d);
 {Line l;start(&l,"SCENE_TARGET_RESULT");num(&l," slot=",slot);num(&l," format=",fmt);num(&l," changedRawPixels=",changed);num(&l," totalPixels=",(U64)scene.w*scene.h);num(&l," saved=",saved);hx(&l," hr=",(U)hr);write_line(&l);}
}
static int preview_hooks_ready(P c){
 static const U slots[]={12,13,20,21,38,39,40,50,53,58,33};P*vt=*(P**)c;int ok=1;AcquireSRWLockShared(&hook_lock);
 for(U k=0;k<ARR(slots);k++){int found=0;for(U i=0;i<hook_count;i++){Hook*h=&hooks[i];if(h->table==vt&&h->slot==slots[k]&&vt[slots[k]]==h->replacement){found=1;break;}}if(!found){ok=0;break;}}
 ReleaseSRWLockShared(&hook_lock);return ok;
}
/* Accept only MSAA colors consistent with a local edge in the unmodified
   scene. No neighbor averaging is performed; retain original alpha always.
   Restrict movement to at most 60% toward an adjacent original color. */
static const char guard_ps_source[]=
 "Texture2D<float4> orig:register(t0);Texture2D<float4> resolved:register(t1);"
 "float4 main(float4 pos:SV_Position):SV_Target{"
 "uint w,h;orig.GetDimensions(w,h);int2 p=int2(pos.xy);"
 "float4 a=orig.Load(int3(p,0));float3 b=resolved.Load(int3(p,0)).rgb;"
 "float3 delta=b-a.rgb;if(dot(delta,delta)<0.000015)return a;"
 "[loop]for(int y=-1;y<=1;y++){[loop]for(int x=-1;x<=1;x++){if(x==0&&y==0)continue;"
 "int2 q=clamp(p+int2(x,y),int2(0,0),int2(w-1,h-1));"
 "float3 edge=orig.Load(int3(q,0)).rgb-a.rgb;float e=dot(edge,edge);"
 "if(e<0.0016)continue;float t=dot(delta,edge)/e;"
 "if(t<0.02||t>0.60)continue;float3 err=abs(delta-t*edge);"
 "if(max(err.x,max(err.y,err.z))<=0.024)return float4(b,a.a);}}return a;}";
static int guard_prepare(P d){
 PreviewCache *g=&preview_cache;if(g->guard_ps&&g->guard_dc&&g->guard_srv[0]&&g->guard_srv[1])return 1;
 CompileFn compiler=scene_compiler();if(!compiler||!g->vs||!g->raster)return 0;
 if(!OK(compile_shader(d,compiler,scene.scale>100?scale_guard_source:guard_ps_source,"ps_5_0",15,&g->guard_ps))||!g->guard_ps)goto fail;
 for(U i=0;i<2;i++){Tex t={i&&scene.rw?scene.rw:scene.w,i&&scene.rh?scene.rh:scene.h,1,1,28,{1,0},0,8,0,0};if(!OK(((TexFn)(*(P**)d)[5])(d,&t,0,&g->guard_tex[i]))||!g->guard_tex[i])goto fail;
 U vd[8]={28,4,0,1,0,0,0,0};if(!OK(((ViewFn)(*(P**)d)[7])(d,g->guard_tex[i],(View*)vd,&g->guard_srv[i]))||!g->guard_srv[i])goto fail;}
 {P f=original(d,27);if(!f)f=(*(P**)d)[27];if(!f||!OK(((DeferredFn)f)(d,0,&g->guard_dc))||!g->guard_dc)goto fail;}
 message("PREVIEW_GUARD_READY preserveAlpha=1 edgeGate=1");return 1;
 fail:release_ref(g->guard_ps);g->guard_ps=0;release_ref(g->guard_dc);g->guard_dc=0;for(U i=0;i<2;i++){release_ref(g->guard_srv[i]);release_ref(g->guard_tex[i]);g->guard_srv[i]=g->guard_tex[i]=0;}return 0;
}
/* The two input textures are separate from the output. All commands use a
   deferred context, with restoration of the game's immediate context state. */
static int guard_record(P c){PreviewCache*g=&preview_cache;P dc=g->guard_dc,cmd=0;P*vt=*(P**)dc;
 P exec=original(c,58);if(!exec)exec=(*(P**)c)[58];if(!exec)return 0;
 float vp[6]={0,0,(float)scene.w,(float)scene.h,0,1};P empty[2]={0};
 ((CopyFn)vt[47])(dc,g->guard_tex[0],scene.source);((ResolveFn)vt[57])(dc,g->guard_tex[1],0,scene.ms[0],0,28);
 ((OMFn)vt[33])(dc,1,scene.rt,0);((RasterFn)vt[43])(dc,g->raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);
 ((ShaderSet)vt[11])(dc,g->vs,0,0);((ShaderSet)vt[9])(dc,g->guard_ps,0,0);((SetSRVFn)vt[8])(dc,0,2,g->guard_srv);((DrawFn)vt[13])(dc,3,0);
 ((SetSRVFn)vt[8])(dc,0,2,empty);((OMFn)vt[33])(dc,0,0,0);
 H hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){release_ref(cmd);release_ref(g->guard_dc);g->guard_dc=0;return 0;}
 ((ExecuteFn)exec)(c,cmd,1);release_ref(cmd);refresh_context(c);return 1;
}
static int scene_preview_commit(P c){
 if(!scene.preview||!preview_left||scene.failed||!scene.draws||!scene.seeded||!scene.source||!scene.ms[0]||!preview_hooks_ready(c)||!scene_safe(c)){scene.precommit_skip=1;return 0;}
 if(!preview_commit_enabled){++preview_replay_only_frames;preview_draws+=scene.draws;if(preview_replay_only_frames==1||preview_replay_only_frames%60==0){Line l;start(&l,"PREVIEW_REPLAY_ONLY");num(&l," frame=",frame_id);num(&l," frames=",preview_replay_only_frames);num(&l," replayedDraws=",scene.draws);write_line(&l);}return 1;}
 if(!guard_prepare(scene.owner)||!guard_record(c)){if(scene.scale>100)scale_fallback("resolve_or_guard");return 0;}
 ++preview_applied;preview_draws+=scene.draws;preview_last_applied_frame=frame_id;
 if(render_scale>100&&render_scale_reported!=scene.scale){render_scale_reported=scene.scale;Line l;start(&l,"RENDER_SCALE_COMMIT");num(&l," scale=",scene.scale);num(&l," w=",scene.rw);num(&l," h=",scene.rh);num(&l," samples=",scene_samples);add(&l," privateGeometry=1 guarded=1");write_line(&l);}
 if(preview_applied==1||preview_applied%60==0){Line l;start(&l,"PREVIEW_RESOLVE_ISSUED");num(&l," frame=",frame_id);num(&l," samples=",scene_samples);num(&l," replayedDraws=",scene.draws);num(&l," appliedFrames=",preview_applied);num(&l," targets=",scene.n);num(&l," renderScale=",scene.scale?scene.scale:100);num(&l," renderW=",scene.rw?scene.rw:scene.w);num(&l," renderH=",scene.rh?scene.rh:scene.h);add(&l," colorOnly=1 guarded=1 preserveAlpha=1");write_line(&l);}return 1;
}
/* A skipped replay can reuse private buffers after a full clear/seed on the next frame.
   Never keep resources after a guard recording/allocation failure. */
static int preview_reusable(void){if((scene.scale>100&&render_scale_fault)||!preview_keep_cache||!scene.preview||!preview_left||!scene.seeded||!scene.owner||!preview_cache.vs||!preview_cache.ps||!preview_cache.raster||preview_cache.owner!=scene.owner||preview_cache.w!=scene.w||preview_cache.h!=scene.h||preview_cache.n!=scene.n||preview_cache.scale!=scene.scale||preview_cache.rw!=scene.rw||preview_cache.rh!=scene.rh||preview_cache.samples!=scene_samples||preview_cache.ms[0])return 0;
 if(!scene.ms[4]||!scene.mv[4])return 0;for(U i=0;i<scene.n;i++)if(!scene.ms[i]||!scene.mv[i])return 0;return 1;}
static void scene_finish(P c){if(!scene.active)return;
 if(scene.preview){if(scene_preview_commit(c))preview_cache_retain();else if(scene.precommit_skip&&preview_reusable()){message("PREVIEW_SKIP unsafe or incomplete replay; private cache retained, no commit");preview_cache_retain();}else{message("PREVIEW_SKIP unsafe, incomplete replay or guard failure; cache released");preview_cache_clear();}scene_release();return;}U changed=0;int saved=0;H hr=FAIL;Mapped a={0},b={0};int mappedA=0,mappedB=0;
 if(scene.failed||!scene.draws){message("SCENE_SKIP replay incomplete");goto done;}
 {P*vt=*(P**)c;OMFn set=(OMFn)original(c,33);ResolveFn res=(ResolveFn)original(c,57);if(!set||!res)goto done;set(c,0,0,0);res(c,scene.resolved,0,scene.ms[0],0,28);((CopyFn)vt[47])(c,scene.stage[0],scene.source);((CopyFn)vt[47])(c,scene.stage[1],scene.resolved);
 hr=((MapFn)vt[14])(c,scene.stage[0],0,1,0,&a);if(!OK(hr))goto done;mappedA=1;hr=((MapFn)vt[14])(c,scene.stage[1],0,1,0,&b);if(!OK(hr))goto done;mappedB=1;
 if(!a.data||!b.data||a.row<scene.w*4||b.row<scene.w*4)goto done;
 for(U y=0;y<scene.h;y++){const unsigned char*pa=(const unsigned char*)a.data+(SZ)y*a.row,*pb=(const unsigned char*)b.data+(SZ)y*b.row;for(U x=0;x<scene.w;x++){U i=x*4;if(pa[i]!=pb[i]||pa[i+1]!=pb[i+1]||pa[i+2]!=pb[i+2])++changed;}}
 saved=scene_bmp(L"GkarielScene_Original.bmp",&a,scene.w,scene.h)&&scene_bmp(L"GkarielScene_MSAA.bmp",&b,scene.w,scene.h);if(saved)scene_exported=1;
 }
 done:if(mappedB)((UnmapFn)(*(P**)c)[15])(c,scene.stage[1],0);if(mappedA)((UnmapFn)(*(P**)c)[15])(c,scene.stage[0],0);
 {Line l;start(&l,"SCENE_RESULT");num(&l," frame=",frame_id);num(&l," samples=",scene_samples);num(&l," replayedDraws=",scene.draws);num(&l," changedRGBPixels=",changed);num(&l," totalPixels=",(U64)scene.w*scene.h);num(&l," saved=",saved);num(&l," incomplete=",scene.failed);num(&l," seeded=",scene.seeded);num(&l," targets=",scene.n);hx(&l," hr=",(U)hr);add(&l," originalTargetsUnmodified=1");write_line(&l);}if(saved&&scene_extra_targets){for(U i=1;i<scene.n;i++)scene_dump_extra(c,i);}scene_release();}
static void scene_before_om(P c,U n,P const*rt,P ds){if(c==main_ctx&&scene.active&&!scene_same(n,rt,ds))scene_finish(c);}
static void scene_end_frame(P c){if(c==main_ctx&&scene.active){message("SCENE_ABORT no pass boundary");if(preview_reusable())preview_cache_retain();scene_release();}scene_reset_frame();if(c==main_ctx&&preview_left){++preview_frames_seen;if(scene_target_count!=4&&(preview_frames_seen==1||preview_frames_seen%120==0)){Line l;start(&l,"PREVIEW_STATUS");num(&l," framesSeen=",preview_frames_seen);num(&l," appliedFrames=",preview_applied);num(&l," replayOnlyFrames=",preview_replay_only_frames);num(&l," lastFrameApplied=",preview_last_applied_frame==frame_id);write_line(&l);}}}
