/* V016: optional 5-tap clarity, independent of AA. No game shader replacement.
   One private source copy; one fullscreen draw; no CPU readback. */
static struct {P device,dc,vs,ps,raster;AATarget src;U w,h,fmt,strength;} sharp;
static const char sharp_body[]=
 "Texture2D<float4> image:register(t0);"
 "float luma(float3 c){return dot(c,float3(0.2126,0.7152,0.0722));}"
 "float4 main(float4 pos:SV_Position):SV_Target{uint w,h;image.GetDimensions(w,h);"
 "int2 p=int2(pos.xy),hi=int2(w-1,h-1);float4 c=image.Load(int3(p,0));float y=luma(c.rgb);"
 "float a=luma(image.Load(int3(clamp(p+int2(-1,0),int2(0,0),hi),0)).rgb);"
 "float b=luma(image.Load(int3(clamp(p+int2(1,0),int2(0,0),hi),0)).rgb);"
 "float d=luma(image.Load(int3(clamp(p+int2(0,-1),int2(0,0),hi),0)).rgb);"
 "float e=luma(image.Load(int3(clamp(p+int2(0,1),int2(0,0),hi),0)).rgb);"
 "float range=max(y,max(max(a,b),max(d,e)))-min(y,min(min(a,b),min(d,e)));"
 "float gate=saturate((range-0.004)/0.016)*saturate((0.30-range)/0.22);"
 "float delta=clamp((y-(a+b+d+e)*0.25)*STRENGTH*gate,-0.025,0.025);"
 "delta=clamp(delta,-min(c.r,min(c.g,c.b)),1-max(c.r,max(c.g,c.b)));"
 "return float4(c.rgb+delta,c.a);}";
static void sharp_clear(void){aa_drop_target(&sharp.src);release_ref(sharp.dc);release_ref(sharp.vs);release_ref(sharp.ps);release_ref(sharp.raster);sharp.device=sharp.dc=sharp.vs=sharp.ps=sharp.raster=0;sharp.w=sharp.h=sharp.fmt=sharp.strength=0;}
static int sharp_prepare(P d,const Tex*t,CompileFn compiler){
 if(sharp.dc&&sharp.device==d&&sharp.w==t->Width&&sharp.h==t->Height&&sharp.fmt==t->Format&&sharp.strength==sharp_strength)return 1;
 sharp_clear();if(!compiler||!sharp_strength||!aa_supported(t))return 0;
 sharp.device=d;sharp.w=t->Width;sharp.h=t->Height;sharp.fmt=t->Format;sharp.strength=sharp_strength;P*vt=*(P**)d;
 P create=original(d,27);if(!create)create=vt[27];Raster raster={3,1,0,0,0,0,1,0,0,0};
 static char src[sizeof(sharp_body)+64];U n=aa_text_copy(src,"#define STRENGTH 0.");src[n++]=(char)('0'+sharp_strength/10);src[n++]=(char)('0'+sharp_strength%10);src[n++]='\n';U end=n+aa_text_copy(src+n,sharp_body);src[end]=0;
 if(!create||!OK(((DeferredFn)create)(d,0,&sharp.dc))||!sharp.dc||!aa_compile(d,compiler,probe_full_vs,"clarity_vs",12,&sharp.vs)||!aa_compile(d,compiler,src,"clarity_ps",15,&sharp.ps)||!OK(((StateFn)vt[22])(d,&raster,&sharp.raster))||!sharp.raster||!aa_target(d,&sharp.src,sharp.w,sharp.h,sharp.fmt,8,0)){sharp_clear();return 0;}
 Line l;start(&l,"SHARP_READY");num(&l," strength=",sharp.strength);num(&l," w=",sharp.w);num(&l," h=",sharp.h);write_line(&l);return 1;
}
static int sharp_record(P immediate,P back,P rt){P exec=original(immediate,58);if(!exec)exec=(*(P**)immediate)[58];if(!exec)return 0;P dc=sharp.dc,cmd=0;P*vt=*(P**)dc;P empty=0;float vp[6]={0,0,(float)sharp.w,(float)sharp.h,0,1};
 ((CopyFn)vt[47])(dc,sharp.src.tex,back);((RasterFn)vt[43])(dc,sharp.raster);((ViewportsFn)vt[44])(dc,1,vp);((TopologyFn)vt[24])(dc,4);((ShaderSet)vt[11])(dc,sharp.vs,0,0);((ShaderSet)vt[9])(dc,sharp.ps,0,0);((OMFn)vt[33])(dc,1,&rt,0);((SetSRVFn)vt[8])(dc,0,1,&sharp.src.srv);((DrawFn)vt[13])(dc,3,0);((SetSRVFn)vt[8])(dc,0,1,&empty);((OMFn)vt[33])(dc,0,0,0);
 H hr=((FinishFn)vt[114])(dc,0,&cmd);if(!OK(hr)||!cmd){release_ref(cmd);return 0;}((ExecuteFn)exec)(immediate,cmd,1);release_ref(cmd);return 1;
}
static void sharp_process(P swap,P ctx){if(compare_active||!sharp_active||!sharp_strength||sharp_fault||!ctx||!swap)return;P back=0,d=0,rt=0;Tex td={0};BufferFn get=(BufferFn)original(swap,9);const char*step="buffer";
 if(!get||!OK(get(swap,0,&texture2d_iid,&back))||!back||!resource_desc(back,&td)||!aa_supported(&td)||!(td.BindFlags&0x20))goto fail;
 step="device";((GetDeviceFn)(*(P**)ctx)[3])(ctx,&d);if(!d)goto fail;
 step="prepare";if(!sharp_prepare(d,&td,scene_compiler()))goto fail;
 step="rtv";P create=original(d,9);if(!create)create=(*(P**)d)[9];U vd[8]={td.Format,4,0};if(!create||!OK(((ViewFn)create)(d,back,(View*)vd,&rt))||!rt)goto fail;
 step="record";if(!sharp_record(ctx,back,rt))goto fail;
 ++sharp_frames;if(sharp_frames==1||sharp_frames%600==0){Line l;start(&l,"SHARP_APPLIED");num(&l," strength=",sharp_strength);num(&l," frames=",sharp_frames);add(&l," preserveAlpha=1");write_line(&l);}goto done;
 fail:sharp_clear();sharp_fault=1;{Line l;start(&l,"SHARP_SKIPPED");add(&l," stage=");add(&l,step);add(&l," disabledUntilToggle=1");write_line(&l);}
 done:release_ref(rt);release_ref(d);release_ref(back);}
static void sharp_poll_key(void){if(!sharp_strength||!sharp_hotkey||sharp_hotkey==post_hotkey){sharp_key_down=0;return;}int down=(GetAsyncKeyState((int)sharp_hotkey)&0x8000)!=0;if(down&&!sharp_key_down){sharp_active=!sharp_active;sharp_fault=0;sharp_frames=0;if(!sharp_active)sharp_clear();Line l;start(&l,"SHARP_TOGGLE");num(&l," enabled=",sharp_active);num(&l," strength=",sharp_strength);write_line(&l);hud_note(6);}sharp_key_down=down;}
