/* CPU tests, not shader execution. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static U hud_draws,hud_execs,hud_masks,af_calls;static int hud_finish_fail,af_fail;
static P hud_rt,hud_input,hud_cmd;
static AASamplerDesc af_last;
static P af_test_vt[8],af_test_state;static U af_gets;
static void API af_getdesc(P p,AASamplerDesc*out){assert(p==af_test_state);*out=af_last;++af_gets;}
static void API af_getbound(P c,U first,U n,P*out){assert(c==&ctx&&!first&&n==16);for(U i=0;i<n;i++)out[i]=0;out[3]=af_test_state;s_add(af_test_state);}

static H API af_fake(P d,const AASamplerDesc*s,P*out){assert(d==&dev&&s);++af_calls;af_last=*s;if(af_fail&&s->filter==0x55){if(out)*out=0;return FAIL;}if(out)*out=new_s(simple,4);return 0;}
static H API hud_tex(P d,const Tex*t,const void*init,P*out){const AAData*a=init;assert(d==&dev&&t->Format==61&&t->Height==9&&t->Width<=HUD_WIDTH&&t->Usage==1&&t->BindFlags==8&&a&&a->pitch==t->Width);int green=0,black=0;const unsigned char *p=a->data;for(U i=0;i<t->Width*9;i++){green+=p[i]==255;black+=p[i]==128;assert(p[i]==0||p[i]==128||p[i]==255);}assert(green&&black);++hud_masks;SObj*o=new_s(tv,1);if(!o)return FAIL;o->t=*t;*out=o;return 0;}
static H API hud_view(P d,P r,const View*v,P*out){View desc={28,4};return s_view(d,r,v?v:&desc,out);}
static void API hud_rs(P dc,P r){assert(dc==hud.dc&&r==hud.raster);}
static void API hud_vp(P dc,U n,const void*vp){const float*f=vp;assert(dc==hud.dc&&n==1&&f[0]==12&&f[1]==12&&f[2]==hud.width*2&&f[3]==18);}
static void API hud_top(P dc,U t){assert(dc==hud.dc&&t==4);}
static void API hud_sh(P dc,P s,P const*cl,U n){assert(dc==hud.dc&&(s==hud.vs||s==hud.ps)&&!cl&&!n);}
static void API hud_om(P dc,U n,P const*rt,P ds){assert(dc==hud.dc&&n<=1&&!ds&&!hud_input);hud_rt=n?rt[0]:0;if(n)assert(((SObj*)hud_rt)->res==game_res);}
static void API hud_srv(P dc,U slot,U n,P const*v){assert(dc==hud.dc&&!slot&&n==1);hud_input=v[0];if(hud_input)assert(hud_input==hud.mask.srv);}
static void API hud_draw(P dc,U n,U first){assert(dc==hud.dc&&n==3&&!first&&hud_rt&&hud_input==hud.mask.srv);++hud_draws;}
static H API hud_finish(P dc,int restore,P*out){assert(dc==hud.dc&&!restore&&!hud_rt&&!hud_input);if(hud_finish_fail){*out=0;return FAIL;}*out=hud_cmd=new_s(simple,4);return *out?0:FAIL;}
static void API hud_exec(P c,P cmd,int restore){assert(c==&ctx&&cmd==hud_cmd&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds);++hud_execs;}
static void setup_hud(void){setup_post();dt[5]=(P)hud_tex;dt[9]=(P)hud_view;pv[33]=(P)hud_om;pv[43]=(P)hud_rs;pv[44]=(P)hud_vp;pv[24]=(P)hud_top;pv[9]=pv[11]=(P)hud_sh;pv[8]=(P)hud_srv;pv[13]=(P)hud_draw;pv[114]=(P)hud_finish;ct[58]=(P)hud_exec;hud_enabled=1;}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"hud";setup_hud();U initial=live;
 if(!strcmp(arg,"af_bound")){af_level=16;af_test_vt[2]=(P)s_release;af_test_vt[7]=(P)af_getdesc;af_test_state=new_s(af_test_vt,4);af_last=(AASamplerDesc){0x14,1,3,3,0,1,1,{0,0,0,0},0,100};ct[75]=(P)af_getbound;af_capture_bound(&ctx);af_capture_bound(&ctx);assert(af_gets==1&&((SObj*)af_test_state)->refs==1&&af_bound_logs==1&&af_calls_seen==0&&af_upgraded==0);af_status();s_release(af_test_state);assert(live==initial);
 }else if(!strncmp(arg,"af",2)){
  dt[23]=(P)af_fake;install(&dev,23,(P)create_sampler,"mock AF");AASamplerDesc s={0x15,1,2,3,0,1,1,{0,0,0,0},0,100};P out=0;af_level=valid_af(8);assert(valid_af(1)==0&&valid_af(3)==0&&valid_af(0)==0&&valid_af(2)==2&&valid_af(4)==4&&valid_af(16)==16);
  if(!strcmp(arg,"af_disabled"))af_level=0;else if(!strcmp(arg,"af_clamp"))s.v=3;else if(!strcmp(arg,"af_compare"))s.filter=0xd5;else if(!strcmp(arg,"af_point"))s.filter=0;else if(!strcmp(arg,"af_lod"))s.maxlod=0;else if(!strcmp(arg,"af_native")){s.filter=0x55;s.aniso=16;}else if(!strcmp(arg,"af_fail"))af_fail=1;
  int eligible=af_candidate(&s);AASamplerDesc before=s;assert(create_sampler(&dev,&s,&out)==0&&out&&!memcmp(&s,&before,sizeof(s)));if(eligible&&!af_fail){assert(af_calls==1&&af_last.filter==0x55&&af_last.aniso==8&&af_upgraded==1);}else{assert(!memcmp(&af_last,&s,sizeof(s))&&af_upgraded==0&&af_calls==(af_fail?2:1)&&af_fallback==(U)af_fail);}assert(af_calls_seen==1&&af_kept==(U)!eligible);af_status();s_release(out);assert(live==initial);
 }else{
  post_mode=1;post_frames=1;hud_note(2);assert(!strcmp(hud_text(),"FXAA ON"));post_fault=1;assert(!strcmp(hud_text(),"FILTER FAILED"));post_fault=0;post_mode=0;assert(!strcmp(hud_text(),"POST AA OFF"));post_mode=1;
  hud_note(1);preview_left=1;scene_samples=4;assert(!strcmp(hud_text(),"MSAA 4X WAIT"));preview_last_applied_frame=frame_id;assert(!strcmp(hud_text(),"MSAA 4X ON"));preview_left=0;assert(!strcmp(hud_text(),"MSAA OFF"));hud_note(2);
  if(!strcmp(arg,"hud_fail")){hud_finish_fail=1;}else if(!strcmp(arg,"hud_alloc")){fail_at=2;}else if(!strcmp(arg,"hud_off")){hud_enabled=0;}else if(!strcmp(arg,"hud_compile")){fail_compile=1;}
  if(!hud_enabled){hud_process(&sw,&ctx);assert(!hud_draws&&!hud_execs&&live==initial);}else if(fail_compile||fail_at){assert(!hud_prepare(&dev,"FXAA ON",pp_compile));hud_clear();assert(live==initial);}else{assert(hud_prepare(&dev,"FXAA ON",pp_compile));U prepared=live,compiled=compiles;hud_process(&sw,&ctx);if(hud_finish_fail){assert(hud_draws==1&&!hud_execs&&hud_fault&&live==initial);}else{assert(hud_draws==1&&hud_execs==1&&hud_shown&&hud_masks==1&&compiles==compiled&&live==prepared);mock_ticks+=999;hud_process(&sw,&ctx);assert(hud_execs==2&&hud_masks==1);mock_ticks++;hud_process(&sw,&ctx);assert(hud_execs==2&&!hud_kind);hud_note(2);post_mode=2;hud_process(&sw,&ctx);assert(hud_execs==3&&hud_masks==2&&!strcmp(hud.label,"SMAA ON"));}hud_clear();assert(live==initial);}
 }
 for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live&&dev.refs==1);puts("PASS V014 HUD/AF simulated");return 0;
}
