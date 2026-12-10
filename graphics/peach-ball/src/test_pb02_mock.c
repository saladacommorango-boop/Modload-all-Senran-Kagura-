/* PB02: simulate the actual two-RT bind -> clear -> indexed draw -> next
   pass sequence from Peach Ball, not only isolated helper calls. */
#define SEED_TEST_MAIN old_seed_main
#include "test_seed_mock.c"
#include "test_guard_common.h"
static P blobvt[5],pbsvt[18];static SObj pbswap={pbsvt,1,9,{0},0,0,0};
static U original_draws,original_clears,shader_compiles,shader2_compiles,shader1_compiles;
static int compiler_bad,wrong_size,unsafe_uav;
static const void*compiled_source;
static H API pb_desc(P p,Swap*out){assert(p==&pbswap);*out=(Swap){0};out->BufferDesc.Width=wrong_size?640:320;out->BufferDesc.Height=200;return 0;}
static P API pb_blobptr(P p){assert(p);return (P)compiled_source;}
static SZ API pb_blobsize(P p){assert(p);return 4;}
static H API pb_compile(const void*src,SZ n,const char*label,const void*m,P inc,const char*entry,const char*profile,U a,U b,P*out,P*err){(void)label;assert(src&&n&&!m&&!inc&&!a&&!b&&!strcmp(entry,"main"));++shader_compiles;*err=0;*out=0;if(compiler_bad)return FAIL;
 if(!strcmp(profile,"vs_5_0"))assert(src==probe_full_vs);else{assert(!strcmp(profile,"ps_5_0"));if(src==scene_seed_ps1){assert(strstr(src,"SV_Target0")&&!strstr(src,"SV_Target1"));++shader1_compiles;}else if(src==scene_seed_ps2){assert(strstr(src,"SV_Target1")&&!strstr(src,"SV_Target2"));++shader2_compiles;}else assert(src==guard_ps_source);}
 compiled_source=src;*out=new_s(blobvt,4);return *out?0:FAIL;}
static P pb_proc(const char*n){return !strcmp(n,"D3DCompile")?(P)pb_compile:0;}
static H API pb_shader(P p,const void*src,SZ n,P link,P*out){assert(p==&dev&&n==4&&!link&&src==compiled_source);*out=new_s(simplevt,4);if(src==probe_full_vs)mock_vs=*out;else if(src==scene_seed_ps1||src==scene_seed_ps2)mock_ps=*out;else assert(src==guard_ps_source);return *out?0:FAIL;}
static H API pb_state(P p,const void*desc,P*out){assert(p==&dev&&desc);*out=mock_raster=new_s(simplevt,4);return *out?0:FAIL;}
static H API pb_def(P p,U flags,P*out){assert(p==&dev&&!flags);if(scene.active&&scene.preview){*out=new_s(guardvt,3);return *out?0:FAIL;}return sd_def(p,flags,out);}
static void API pb_exec(P p,P cmd,int restore){if(cmd==command)sd_exec(p,cmd,restore);else gd_exec(p,cmd,restore);}
static void API pb_draw(P p,U count,U first,int base){assert(p==&ctx&&count==3&&!first&&!base);if(bound[0]==game_rt[0]){assert((bound[1]==game_rt[1]||!bound[1])&&bound_ds==game_ds);if(scene.active)assert(bound[1]==(scene.n==2?game_rt[1]:0));++original_draws;}else s_draw(p,count,first,base);}
static void API pb_clear_rt(P p,P v,const float*c){if(v==game_rt[0]||v==game_rt[1]){assert(p==&ctx&&c);++original_clears;}else s_cr(p,v,c);}
static void API pb_clear_ds(P p,P v,U flags,float depth,unsigned char stencil){if(v==game_ds){assert(p==&ctx&&depth==1&&stencil==0);++original_clears;}else s_cd(p,v,flags,depth,stencil);}
static void API pb_ps(P p,P*out,P*cl,U*n){assert(p==&ctx&&!cl&&!n);*out=0;}
static void API pb_srv(P p,U start,U n,P*out){assert(p==&ctx&&start<128);for(U i=0;i<n;i++)out[i]=0;}
static void API pb_uav(P p,U n,P*rt,P*ds,U start,U count,P*out){s_getuav(p,n,rt,ds,start,count,out);if(unsafe_uav){out[0]=game_res;s_add(game_res);}}
static void pb_setup(void){setup();scene_target_count=2;scene_seed_color=1;scene_extra_targets=1;main_swap=&pbswap;pbsvt[12]=(P)pb_desc;
 ((SObj*)game_rt[1])->fmt=28;((SObj*)((SObj*)game_rt[1])->res)->t.Format=28;
 simplevt[2]=seedvt[2]=blobvt[2]=(P)s_release;blobvt[3]=(P)pb_blobptr;blobvt[4]=(P)pb_blobsize;mock_extra_proc=pb_proc;
 seedvt[33]=(P)sd_om;seedvt[43]=(P)sd_raster;seedvt[44]=(P)sd_vp;seedvt[24]=(P)sd_top;seedvt[9]=seedvt[11]=(P)sd_shader;seedvt[8]=(P)sd_srv;seedvt[13]=(P)sd_draw;seedvt[114]=(P)sd_finish;
 guardvt[2]=guardobjvt[2]=(P)s_release;guardvt[47]=(P)gd_copy;guardvt[57]=(P)gd_resolve;guardvt[33]=(P)gd_om;guardvt[43]=(P)gd_raster;guardvt[44]=(P)gd_vp;guardvt[24]=(P)gd_top;guardvt[9]=guardvt[11]=(P)gd_shader;guardvt[8]=(P)gd_srv;guardvt[13]=(P)gd_draw;guardvt[114]=(P)gd_finish;
 dt[7]=(P)s_view;dt[27]=(P)pb_def;dt[12]=dt[15]=(P)pb_shader;dt[22]=(P)pb_state;ct[58]=(P)pb_exec;ct[12]=(P)pb_draw;ct[73]=(P)pb_srv;ct[74]=(P)pb_ps;ct[90]=(P)pb_uav;
 for(U i=0;i<hook_count;i++){if(hooks[i].slot==50)hooks[i].original=(P)pb_clear_rt;if(hooks[i].slot==53)hooks[i].original=(P)pb_clear_ds;}
 guard_hooks();}
static void pb_bind_clear(int miss,int dirty){float a[4]={0.1f,0.2f,0.3f,1},b[4]={0,0,0,0};om(&ctx,2,game_rt,game_ds);assert(!scene.active);clear_rt(&ctx,game_rt[0],a);if(!miss)clear_rt(&ctx,game_rt[1],b);clear_ds(&ctx,game_ds,3,1,0);assert(!scene.active);if(dirty)scene_mark_draw(&ctx,0);}
#ifndef PB_TEST_MAIN
#define PB_TEST_MAIN main
#endif
int PB_TEST_MAIN(int argc,char**argv){const char*arg=argc>1?argv[1]:"capture2";pb_setup();U initial=live;int islive=!strncmp(arg,"live",4)||!strcmp(arg,"guardfail")||!strcmp(arg,"replayonly");if(!strcmp(arg,"capture4")||!strcmp(arg,"live4"))scene_samples=4;if(!strcmp(arg,"capture8")||!strcmp(arg,"live8"))scene_samples=8;
 if(islive){frames_left=0;preview_left=PREVIEW_UNLIMITED;}if(!strcmp(arg,"guardfail"))guard_fail=1;if(!strcmp(arg,"replayonly"))preview_commit_enabled=0;
 int reject=0;if(!strcmp(arg,"wrongfmt")){((SObj*)game_rt[1])->fmt=10;reject=1;}if(!strcmp(arg,"wrongsize")){wrong_size=1;reject=1;}if(!strcmp(arg,"unsafe")){unsafe_state=1;reject=1;}if(!strcmp(arg,"uav")){unsafe_uav=1;reject=1;}if(!strcmp(arg,"missingclear")||!strcmp(arg,"dirtydepth"))reject=1;if(!strcmp(arg,"allocfail")){fail_at=3;reject=1;}if(!strcmp(arg,"compilerfail")){compiler_bad=1;reject=1;}if(!strcmp(arg,"seedfail")){seed_fail=3;reject=1;}
 pb_bind_clear(!strcmp(arg,"missingclear"),!strcmp(arg,"dirtydepth"));if(!strcmp(arg,"extrart")){bound[4]=game_rt[2];reject=1;}
 draw_indexed(&ctx,3,0,0);assert(original_draws==1);if(reject){assert(!scene.active&&!draw_count&&live==initial&&!scene_exported&&!preview_applied);goto done;}
 assert(scene.active&&scene.n==2&&scene.seeded&&scene.draws==1&&seed_exec==1&&shader2_compiles==1&&clear_count==3&&scene.ms[0]&&scene.ms[1]&&scene.ms[4]&&!scene.ms[2]&&!scene.ms[3]);assert(bound[0]==game_rt[0]&&bound[1]==game_rt[1]&&bound_ds==game_ds);
 draw_indexed(&ctx,3,0,0);assert(scene.draws==2&&original_draws==2&&draw_count==2);
 if(!strcmp(arg,"incomplete"))scene_mark_draw(&ctx,0);
 if(!strcmp(arg,"midclear"))clear_rt(&ctx,game_rt[0],(float[]){0,0,0,1});
 P saved[3]={scene.ms[0],scene.ms[1],scene.ms[4]};
 om(&ctx,1,&game_rt[2],0);assert(!scene.active&&bound[0]==game_rt[2]&&!bound[1]&&!bound_ds);
 if(!strcmp(arg,"incomplete")||!strcmp(arg,"midclear")){assert(!scene_exported&&!resolve_count&&live==initial);goto done;}
 if(islive){if(guard_fail){assert(!guard_execs&&!preview_applied&&live==initial);goto done;}if(!preview_commit_enabled){assert(!guard_execs&&!preview_applied&&preview_replay_only_frames==1&&preview_draws==2);goto done;}
 assert(guard_execs==1&&preview_applied==1&&preview_draws==2&&!resolve_count&&!map_count&&preview_cache.n==2&&preview_cache.ms[0]==saved[0]&&preview_cache.ms[1]==saved[1]&&preview_cache.ms[4]==saved[2]&&!preview_cache.ms[2]&&!preview_cache.ms[3]);scene_end_frame(&ctx);assert(preview_last_applied_frame==frame_id&&preview_frames_seen==1);++frame_id;seed_draw=seed_exec=seed_finish=0;
 pb_bind_clear(0,0);draw_indexed(&ctx,3,0,0);assert(scene.active&&scene.ms[0]==saved[0]&&scene.ms[1]==saved[1]&&scene.ms[4]==saved[2]&&shader2_compiles==1);om(&ctx,1,&game_rt[2],0);assert(preview_applied==2&&preview_draws==3&&guard_execs==2&&preview_last_applied_frame==frame_id);scene_end_frame(&ctx);assert(preview_frames_seen==2&&preview_left==PREVIEW_UNLIMITED);
 }else{assert(scene_exported&&resolve_count==2&&copy_count==4&&map_count==4&&unmap_count==4&&live==initial);}
 done:scene_preview_stop("PB02 test");assert(live==initial&&dev.refs==1&&!scene.active);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS PB02 MRT2 bind-clear-draw sequence and state preservation (simulated)");return 0;}
