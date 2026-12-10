#define PB_TEST_MAIN previous_pb_main
#include "test_pb02_mock.c"
static P ps_vt[6],rs_vt[8],shader,rstate;static U tag,viewport_count=1,vp_sets,sc_sets;static int bad_gs,clip_on,bad_rect;static float curvp[6]={0,0,320,200,0,1};static ScaleRect rect={4,8,300,180};
static unsigned char dxbc[128];
static U make_shader(U sys,U mask){memset(dxbc,0,sizeof(dxbc));U n=104;put32(dxbc,0x43425844);put32(dxbc+20,1);put32(dxbc+24,n);put32(dxbc+28,2);put32(dxbc+32,40);put32(dxbc+36,60);put32(dxbc+40,0x52444853);put32(dxbc+44,12);put32(dxbc+48,0x40);put32(dxbc+52,3);put32(dxbc+56,0x0100003e);put32(dxbc+60,0x4e475349);put32(dxbc+64,36);put32(dxbc+68,1);put32(dxbc+72,8);put32(dxbc+76,32);put32(dxbc+84,sys);put32(dxbc+88,3);dxbc[96]=15;dxbc[97]=(unsigned char)mask;memcpy(dxbc+100,"POS",4);return n;}
static H API settag(P p,const Guid*g,U n,const void*v){assert(p==shader&&g==&scale_guid&&n==4);tag=*(const U*)v;return 0;}
static H API gettag(P p,const Guid*g,U*n,void*v){assert(p==shader&&g==&scale_guid&&*n==4);if(!tag)return FAIL;*(U*)v=tag;return 0;}
static void API psget(P p,P*out,P*cl,U*n){assert(p==&ctx&&!cl&&!n);*out=shader;s_add(shader);}
static void API gsget(P p,P*out,P*cl,U*n){assert(p==&ctx&&!cl&&!n);*out=bad_gs?shader:0;if(*out)s_add(*out);}
static void API rsget(P p,P*out){assert(p==&ctx);*out=rstate;s_add(rstate);}
static void API rsdesc(P p,Raster*out){assert(p==rstate);*out=(Raster){0};out->scissor=clip_on;}
static void API vpget(P p,U*n,void*out){assert(p==&ctx&&*n==16);*n=viewport_count;memcpy(out,curvp,sizeof(curvp));}
static void API vpset(P p,U n,const void*in){assert(p==&ctx&&n==1);memcpy(curvp,in,sizeof(curvp));++vp_sets;}
static void API scget(P p,U*n,void*out){assert(p==&ctx&&*n==16);*n=1;ScaleRect r=rect;if(bad_rect)r.r=321;memcpy(out,&r,sizeof(r));}
static void API scset(P p,U n,const void*in){assert(p==&ctx&&n==1);memcpy(&rect,in,sizeof(rect));++sc_sets;}
static H API scale_compile_mock(const void*src,SZ n,const char*label,const void*m,P inc,const char*entry,const char*profile,U a,U b,P*out,P*err){
 if(src==probe_full_vs||src==scene_seed_ps1||src==scene_seed_ps2||src==guard_ps_source)return pb_compile(src,n,label,m,inc,entry,profile,a,b,out,err);
 assert(src==scale_guard_source||strstr(src,"uint2 d="));assert(!strcmp(profile,"ps_5_0"));++shader_compiles;*err=0;*out=0;if(compiler_bad)return FAIL;compiled_source=src;*out=new_s(blobvt,4);return *out?0:FAIL;}
static P scale_proc(const char*n){return !strcmp(n,"D3DCompile")?(P)scale_compile_mock:0;}
static H API scale_shader_mock(P p,const void*src,SZ n,P link,P*out){if(src==probe_full_vs||src==scene_seed_ps1||src==scene_seed_ps2||src==guard_ps_source)return pb_shader(p,src,n,link,out);assert(p==&dev&&n==4&&!link&&src==compiled_source);*out=new_s(simplevt,4);if(src!=scale_guard_source)mock_ps=*out;return *out?0:FAIL;}
static void API seed_scaled_vp(P p,U n,const void*v){const float*f=v;assert(p==defer&&n==1&&f[2]==scene.rw&&f[3]==scene.rh);}
static void API resolve_scaled(P p,P dst,U a,P src,U b,U fmt){gd_resolve(p,dst,a,src,b,fmt);Tex x=((SObj*)src)->t,y=((SObj*)dst)->t;assert(x.Width==y.Width&&x.Height==y.Height&&x.Width==scene.rw&&x.Height==scene.rh&&y.SampleDesc.Count==1);}
static void API draw_scaled(P p,U n,U first,int base){if(bound[0]==game_rt[0]){assert(curvp[2]==320&&curvp[3]==200);if(clip_on)assert(rect.r==300);}
 else{assert(curvp[2]==scene.rw&&curvp[3]==scene.rh);if(clip_on)assert(rect.r==(int)((300*scene.rw+160)/320));}pb_draw(p,n,first,base);}
static void next_frame(void){scene_end_frame(&ctx);++frame_id;om_seen=0;last_rt_count=0;last_ds=0;seed_draw=seed_exec=seed_finish=0;}
static void bind_n(U n){float a[4]={0.1f,0.2f,0.3f,1};om(&ctx,n,game_rt,game_ds);for(U i=0;i<n;i++)clear_rt(&ctx,game_rt[i],a);clear_ds(&ctx,game_ds,3,1,0);}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"live150";U w,h,n=make_shader(1,0);
 if(!strcmp(arg,"parser")){assert(scale_shader_ok(dxbc,n));n=make_shader(1,1);assert(!scale_shader_ok(dxbc,n));n=make_shader(0,15);assert(scale_shader_ok(dxbc,n));n=make_shader(9,1);assert(scale_shader_ok(dxbc,n));n=make_shader(10,0);assert(!scale_shader_ok(dxbc,n));n=make_shader(1,0);assert(!scale_shader_ok(dxbc,n-1));put32(dxbc+76,999);assert(!scale_shader_ok(dxbc,n));n=make_shader(1,0);put32(dxbc+48,0x50);assert(!scale_shader_ok(dxbc,n));puts("PASS V025 DXBC signature validation");return 0;}
 if(!strcmp(arg,"limits")){assert(valid_render_scale(0)==100&&valid_render_scale(151)==100&&valid_render_scale(200)==200);assert(scale_dimensions(1440,900,2,8,150,&w,&h)&&w==2160&&h==1350);assert(!scale_dimensions(1440,900,2,8,200,&w,&h)&&w==1440&&h==900);assert(scale_dimensions(1440,900,2,4,200,&w,&h)&&w==2880&&h==1800);assert(!scale_dimensions(2560,1440,2,2,200,&w,&h));assert(scale_dimensions(1366,769,2,2,125,&w,&h)&&w==1708&&h==961);assert(scale_dimensions(3840,2160,4,8,100,&w,&h)&&w==3840);puts("PASS V025 bounds and memory budget");return 0;}
 pb_setup();U initial=live;frames_left=0;preview_left=PREVIEW_UNLIMITED;preview_keep_cache=1;scene_samples=2;scene_target_count=0;render_scale=150;
 if(!strcmp(arg,"live125"))render_scale=125;if(!strcmp(arg,"live200"))render_scale=200;
 if(!strcmp(arg,"off"))render_scale=100;
 if(!strcmp(arg,"capture")){frames_left=2;preview_left=0;}
 U targets=!strcmp(arg,"single")?1:2;
 shader=new_s(ps_vt,4);rstate=new_s(rs_vt,4);ps_vt[2]=rs_vt[2]=(P)s_release;ps_vt[4]=(P)gettag;ps_vt[5]=(P)settag;rs_vt[7]=(P)rsdesc;
 ct[74]=(P)psget;ct[82]=(P)gsget;ct[94]=(P)rsget;ct[95]=(P)vpget;ct[44]=(P)vpset;ct[96]=(P)scget;ct[45]=(P)scset;for(U i=0;i<hook_count;i++)if(hooks[i].slot==12)hooks[i].original=(P)draw_scaled;
 mock_extra_proc=scale_proc;dt[12]=dt[15]=(P)scale_shader_mock;seedvt[44]=(P)seed_scaled_vp;guardvt[57]=(P)resolve_scaled;
 scale_register(shader,dxbc,n);assert(tag==(render_scale>100));
 int reject=!strcmp(arg,"shader")||!strcmp(arg,"viewport")||!strcmp(arg,"geometry")||!strcmp(arg,"rect");if(!strcmp(arg,"shader"))tag=0;if(!strcmp(arg,"viewport"))viewport_count=2;if(!strcmp(arg,"geometry"))bad_gs=1;if(!strcmp(arg,"rect"))clip_on=bad_rect=1;if(!strcmp(arg,"scissor"))clip_on=1;
 int allocfail=!strcmp(arg,"allocfail");if(allocfail)fail_at=1;
 bind_n(targets);draw_indexed(&ctx,3,0,0);assert(original_draws==1&&curvp[2]==320&&curvp[3]==200&&rect.r==300);
 if(allocfail){assert(!scene.active&&render_scale_fault&&!preview_applied);fail_at=0;}
 else {assert(scene.active);U expected=frames_left?100:render_scale;assert(scene.scale==expected&&scene.rw==320*expected/100&&scene.rh==200*expected/100);for(U i=0;i<targets;i++){Tex t=((SObj*)scene.ms[i])->t;assert(t.Width==scene.rw&&t.Height==scene.rh&&t.SampleDesc.Count==2);}assert(((SObj*)scene.ms[4])->t.Width==scene.rw);assert(scene.failed==reject);assert(scene.draws==(U)!reject);assert(vp_sets==(!reject&&expected>100?2u:0u));assert(sc_sets==(!reject&&clip_on?2u:0u));
 if(!strcmp(arg,"guardfail"))guard_fail=1;om(&ctx,1,&game_rt[2],0);assert(!scene.active);
 if(frames_left){assert(scene_exported&&resolve_count==2&&!preview_applied&&!render_scale_fault);goto done;}
 assert(preview_applied==(U)(!reject&&!guard_fail));if(!reject&&!guard_fail){assert(guard_execs==1&&preview_cache.scale==expected);assert(((SObj*)preview_cache.guard_tex[0])->t.Width==320);assert(((SObj*)preview_cache.guard_tex[1])->t.Width==320*expected/100);}
 }
 if(reject||allocfail||guard_fail){assert(render_scale_fault);guard_fail=0;viewport_count=1;bad_gs=bad_rect=0;tag=1;next_frame();bind_n(targets);draw_indexed(&ctx,3,0,0);assert(scene.active&&scene.scale==100&&scene.draws==1);om(&ctx,1,&game_rt[2],0);assert(preview_applied==1&&preview_cache.scale==100);}
 else {P saved=preview_cache.ms[0];U compiled=shader_compiles;next_frame();bind_n(targets);draw_indexed(&ctx,3,0,0);assert(scene.active&&scene.ms[0]==saved&&compiled==shader_compiles);om(&ctx,1,&game_rt[2],0);assert(preview_applied==2);}
 done:scene_preview_stop("V025 test");release_ref(shader);release_ref(rstate);assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V025 scaled geometry / state restoration / fallback (simulated)");return 0;}
