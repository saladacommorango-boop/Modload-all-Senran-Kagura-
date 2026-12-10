/* CPU-only COM and mip inventory tests. No HLSL execution. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static P rt,input,command;static U sh_draws,se,sc,sf,vd_first,vd_levels;
static void API md(P p,U*d){s_viewdesc(p,d);d[2]=vd_first;d[3]=vd_levels;}
static void API rs(P dc,P r){assert(dc==sharp.dc&&r==sharp.raster);}
static void API vp(P dc,U n,const void*data){const float*f=data;assert(dc==sharp.dc&&n==1&&!f[0]&&!f[1]&&f[2]==sharp.w&&f[3]==sharp.h);}
static void API top(P dc,U t){assert(dc==sharp.dc&&t==4);}
static void API sh(P dc,P s,P const*cl,U n){assert(dc==sharp.dc&&(s==sharp.vs||s==sharp.ps)&&!cl&&!n);}
static void API om_sh(P dc,U n,P const*v,P ds){assert(dc==sharp.dc&&n<=1&&!ds&&!input);rt=n?v[0]:0;if(n)assert(((SObj*)rt)->res==game_res);}
static void API srv_sh(P dc,U slot,U n,P const*v){assert(dc==sharp.dc&&!slot&&n==1);input=v[0];if(input)assert(input==sharp.src.srv&&((SObj*)input)->res!=game_res);}
static void API draw_sh(P dc,U n,U first){assert(dc==sharp.dc&&n==3&&!first&&rt&&input==sharp.src.srv&&sc==sh_draws+1);++sh_draws;}
static void API copy_sh(P dc,P dst,P src){assert(dc==sharp.dc&&dst==sharp.src.tex&&src==game_res&&!rt&&!input);++sc;}
static H API finish_sh(P dc,int restore,P*out){assert(dc==sharp.dc&&!restore&&!rt&&!input&&sh_draws==sc);++sf;if(fail_finish){*out=0;return FAIL;}*out=command=new_s(simple,4);return *out?0:FAIL;}
static void API exec_sh(P c,P cmd,int restore){assert(c==&ctx&&cmd==command&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds);++se;}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";setup_post();pv[33]=(P)om_sh;pv[43]=(P)rs;pv[44]=(P)vp;pv[24]=(P)top;pv[9]=pv[11]=(P)sh;pv[8]=(P)srv_sh;pv[13]=(P)draw_sh;pv[47]=(P)copy_sh;pv[114]=(P)finish_sh;ct[58]=(P)exec_sh;hud_enabled=1;sharp_active=1;sharp_strength=15;U initial=live;Tex td=((SObj*)game_res)->t;
 assert(valid_sharp(0)==0&&valid_sharp(15)==15&&valid_sharp(40)==40&&valid_sharp(41)==0&&valid_sharp(~0u)==0);
 assert(valid_sharp_hotkey(0x75)==0x75&&valid_sharp_hotkey(0x76)==0&&valid_sharp_hotkey(0x77)==0&&valid_sharp_hotkey(0x78)==0&&valid_sharp_hotkey(0)==0);
 if(!strcmp(arg,"mips")){P t=0,v=0;Tex d={512,256,8,1,28,{1,0},1,8,0,0};U desc[8]={28,4,0,8};assert(s_tex(&dev,&d,0,&t)==0&&s_view(&dev,t,(View*)desc,&v)==0);vv[8]=(P)md;vd_first=1;vd_levels=~0u;mip_trace=1;trace_view(v,"PASS_INPUT",3,1);assert(mip_key_count==1);trace_view(v,"PASS_INPUT",3,1);assert(mip_key_count==1);vd_first=0;vd_levels=1;trace_view(v,"PASS_INPUT",3,1);assert(mip_key_count==2);vd_levels=9;trace_view(v,"PASS_INPUT",3,1);assert(mip_key_count==2);mip_trace=0;vd_levels=8;trace_view(v,"PASS_INPUT",3,1);assert(mip_key_count==2);release_ref(v);release_ref(t);goto end;}
 if(!strcmp(arg,"hotkey")){mock_post_vk=0x75;post_pressed=1;sharp_poll_key();assert(!sharp_active&&hud_kind==6&&!strcmp(hud_text(),"SHARP OFF"));sharp_poll_key();assert(!sharp_active);post_pressed=0;sharp_poll_key();post_pressed=1;sharp_poll_key();assert(sharp_active&&!strcmp(hud_text(),"SHARP WAIT"));sharp_frames=1;assert(!strcmp(hud_text(),"SHARP ON"));sharp_fault=1;assert(!strcmp(hud_text(),"SHARP FAILED"));sharp_hotkey=0;U polls=mock_post_polls;sharp_poll_key();assert(polls==mock_post_polls);goto end;}
 if(!strcmp(arg,"off")){sharp_active=0;sharp_process(&sw,&ctx);assert(!sharp.dc&&!sh_draws&&!sharp_fault);goto end;}
 if(!strcmp(arg,"compilefail")){fail_compile=1;assert(!sharp_prepare(&dev,&td,pp_compile)&&live==initial);goto end;}
 if(!strcmp(arg,"allocfail")){fail_at=3;assert(!sharp_prepare(&dev,&td,pp_compile)&&live==initial);goto end;}
 assert(sharp_prepare(&dev,&td,pp_compile));U n=live,compiled=compiles;assert(sharp_prepare(&dev,&td,pp_compile)&&live==n&&compiled==compiles);
 if(!strcmp(arg,"finishfail"))fail_finish=1;
 if(!strcmp(arg,"rtvfail")){fail_at=1;alloc_count=0;}
 if(!strcmp(arg,"unsupported"))((SObj*)game_res)->t.Format=10;
 sharp_process(&sw,&ctx);
 if(fail_finish||fail_at||!strcmp(arg,"unsupported")){assert(sharp_fault&&!se&&!sharp.dc&&live==initial);U prev=sf;sharp_process(&sw,&ctx);assert(sf==prev);goto end;}
 assert(sh_draws==1&&se==1&&sharp_frames==1&&!sharp_fault&&live==n);sharp_process(&sw,&ctx);assert(sh_draws==2&&se==2&&sharp_frames==2&&compiles==compiled&&live==n);
 if(!strcmp(arg,"reconfigure")){sharp_strength=30;assert(sharp_prepare(&dev,&td,pp_compile)&&compiles==compiled+2&&sharp.strength==30&&live==n);}
 sharp_clear();assert(live==initial);
 end:sharp_clear();assert(live==initial);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live&&dev.refs==1);puts("PASS V016 clarity / mip inventory (simulated)");return 0;}
