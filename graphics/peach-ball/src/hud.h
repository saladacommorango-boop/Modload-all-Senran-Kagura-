/* V014: one-second GPU overlay, independent of post-AA and MSAA.
   The font is an original small 5x7 bitmap; no font or external DLL needed. */
static const unsigned char hud_font[36][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
 {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
 {7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
 {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
 {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
 {14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
 {14,17,17,15,1,1,14}};
#define HUD_CHARS 31u
#define HUD_WIDTH (HUD_CHARS*6+2)
static unsigned char hud_pixels[HUD_WIDTH*9];
static U hud_kind,hud_at;static int hud_shown,hud_msaa_confirmed,hud_fault;
static struct {P device,dc,vs,ps,raster;AATarget mask;U width;char label[HUD_CHARS+1];} hud;
static const char hud_shader[]="Texture2D<float> glyphs:register(t0);float4 main(float4 p:SV_Position):SV_Target{int2 q=(int2(p.xy)-int2(12,12))/2;float a=glyphs.Load(int3(q,0));if(a<0.1)discard;return a>0.8?float4(0.12,1,0.24,1):float4(0,0,0,1);}";
static U hud_make_mask(const char*s){U n=0;while(n<HUD_CHARS&&s[n])++n;U w=n*6+2;if(!n)return 0;for(U i=0;i<w*9;i++)hud_pixels[i]=0;
 for(U k=0;k<n;k++){int c=s[k],idx=c>='A'&&c<='Z'?c-'A':c>='0'&&c<='9'?c-'0'+26:-1;if(idx<0)continue;for(U y=0;y<7;y++)for(U x=0;x<5;x++)if(hud_font[idx][y]&(16u>>x)){
 U px=1+k*6+x,py=1+y;for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){U pos=(U)((int)py+dy)*w+(U)((int)px+dx);if(!hud_pixels[pos])hud_pixels[pos]=128;}hud_pixels[py*w+px]=255;}}
 return w;}
static int hud_equal(const char*a,const char*b){while(*a&&*a==*b){++a;++b;}return *a==*b;}
static void hud_clear(void){aa_drop_target(&hud.mask);release_ref(hud.dc);release_ref(hud.vs);release_ref(hud.ps);release_ref(hud.raster);hud.device=hud.dc=hud.vs=hud.ps=hud.raster=0;hud.width=0;hud.label[0]=0;hud_fault=0;}
static void hud_note(U kind){if(!hud_enabled)return;hud_kind=kind;hud_at=GetTickCount();hud_shown=0;hud_msaa_confirmed=0;}
static const char* hud_text(void){
 if(hud_kind==1){if(preview_queued)return "MSAA QUEUED";if(!preview_left)return "MSAA OFF";if(!preview_commit_enabled)return "MSAA REPLAY ONLY";if(preview_last_applied_frame==frame_id)hud_msaa_confirmed=1;if(hud_msaa_confirmed)return scene_samples==8?"MSAA 8X ON":scene_samples==4?"MSAA 4X ON":"MSAA 2X ON";return scene_samples==8?"MSAA 8X WAIT":scene_samples==4?"MSAA 4X WAIT":"MSAA 2X WAIT";}
 if(hud_kind==2){if(post_fault)return "FILTER FAILED";if(!post_mode)return "POST AA OFF";if(!post_frames)return "FILTER WAIT";return post_mode==1?"FXAA ON":post_mode==2?"SMAA ON":post_mode==4?"SMAA TEMPORAL ON":"TEMPORAL ON";}
 if(hud_kind==8)return compare_active?"ORIGINAL IMAGE":"MOD RESTORED";
 if(hud_kind==9)return "COMPARE REQUIRES AF OFF";
 if(hud_kind==10)return "SHADOW RESTART REQUIRED";
 if(hud_kind==7)return scene_samples==8?"MSAA 8X READY":scene_samples==4?"MSAA 4X READY":"MSAA 2X READY";
 if(hud_kind==6){if(sharp_fault)return "SHARP FAILED";if(!sharp_active)return "SHARP OFF";return sharp_frames?"SHARP ON":"SHARP WAIT";}
 if(hud_kind==3)return "CAPTURE";if(hud_kind==4)return "CAPTURE LIMIT";if(hud_kind==5)return "CAPTURE DONE";return "";
}
static int hud_prepare(P d,const char*label,CompileFn compiler){if(hud.device!=d)hud_clear();if(!hud.dc){if(!compiler)return 0;hud.device=d;P*vt=*(P**)d;P f=original(d,27);if(!f)f=vt[27];Raster raster={3,1,0,0,0,0,1,0,0,0};if(!f||!OK(((DeferredFn)f)(d,0,&hud.dc))||!hud.dc||!aa_compile(d,compiler,probe_full_vs,"hud_vs",12,&hud.vs)||!aa_compile(d,compiler,hud_shader,"hud_ps",15,&hud.ps)||!OK(((StateFn)vt[22])(d,&raster,&hud.raster))||!hud.raster)return 0;}
 if(hud.mask.srv&&hud_equal(hud.label,label))return 1;aa_drop_target(&hud.mask);hud.width=hud_make_mask(label);if(!hud.width)return 0;AAData data={hud_pixels,hud.width,0};if(!aa_target(d,&hud.mask,hud.width,9,61,8,&data))return 0;U i=0;while(label[i]&&i<HUD_CHARS){hud.label[i]=label[i];++i;}hud.label[i]=0;return 1;}
static int hud_record(P immediate,P rt){P exec=original(immediate,58);if(!exec)exec=(*(P**)immediate)[58];if(!exec)return 0;P dc=hud.dc,cmd=0;P*vt=*(P**)dc;P empty=0;float vp[6]={12,12,(float)(hud.width*2),18,0,1};
 ((RasterFn)vt[43])(dc,hud.raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);((ShaderSet)vt[11])(dc,hud.vs,0,0);((ShaderSet)vt[9])(dc,hud.ps,0,0);((OMFn)vt[33])(dc,1,&rt,0);((SetSRVFn)vt[8])(dc,0,1,&hud.mask.srv);((DrawFn)vt[13])(dc,3,0);((SetSRVFn)vt[8])(dc,0,1,&empty);((OMFn)vt[33])(dc,0,0,0);
 H hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){release_ref(cmd);return 0;}((ExecuteFn)exec)(immediate,cmd,1);release_ref(cmd);return 1;}
static void hud_process(P swap,P ctx){if(!hud_enabled||!hud_kind||hud_fault||!ctx||!swap)return;if((U)(GetTickCount()-hud_at)>=hud_duration){hud_kind=0;return;}const char*label=hud_text();P back=0,d=0,rt=0;Tex td={0};BufferFn get=(BufferFn)original(swap,9);if(!get||!OK(get(swap,0,&texture2d_iid,&back))||!back||!resource_desc(back,&td)||!aa_supported(&td))goto fail;
 ((GetDeviceFn)(*(P**)ctx)[3])(ctx,&d);if(!d||!hud_prepare(d,label,scene_compiler()))goto fail;if(td.Width<hud.width*2+12||td.Height<30)goto done;
 P create=original(d,9);if(!create)create=(*(P**)d)[9];if(!create||!OK(((ViewFn)create)(d,back,0,&rt))||!rt||!hud_record(ctx,rt))goto fail;
 if(!hud_shown){hud_shown=1;hud_at=GetTickCount();Line l;start(&l,"HUD_SHOWN");add(&l," text=");add(&l,label);write_line(&l);}goto done;
 fail:hud_clear();hud_fault=1;hud_kind=0;message("HUD_SKIPPED overlay unavailable; AA unchanged");
 done:release_ref(rt);release_ref(d);release_ref(back);}
