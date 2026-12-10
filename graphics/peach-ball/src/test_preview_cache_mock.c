/* V010: seeded preview and guard cache reuse for consecutive frames. */
#define SEED_TEST_MAIN old_seed_main
#include "test_seed_mock.c"
#include "test_guard_common.h"
static void API combined_exec(P p,P cmd,int restore){if(cmd==command)sd_exec(p,cmd,restore);else gd_exec(p,cmd,restore);}
int main(void){setup();U initial=live;frames_left=0;preview_left=2;scene_seed_color=1;
 simplevt[2]=seedvt[2]=(P)s_release;seedvt[33]=(P)sd_om;seedvt[43]=(P)sd_raster;seedvt[44]=(P)sd_vp;seedvt[24]=(P)sd_top;seedvt[9]=seedvt[11]=(P)sd_shader;seedvt[8]=(P)sd_srv;seedvt[13]=(P)sd_draw;seedvt[114]=(P)sd_finish;dt[7]=(P)s_view;dt[27]=(P)sd_def;ct[58]=(P)combined_exec;
 mock_vs=new_s(simplevt,4);mock_ps=new_s(simplevt,4);mock_raster=new_s(simplevt,4);preview_cache.owner=&dev;preview_cache.w=320;preview_cache.h=200;preview_cache.rw=320;preview_cache.rh=200;preview_cache.scale=100;preview_cache.samples=2;preview_cache.n=4;preview_cache.vs=mock_vs;preview_cache.ps=mock_ps;preview_cache.raster=mock_raster;
 guard_mock_prepare();guard_hooks();
 P saved[5]={0};P saved_guard=preview_cache.guard_tex[0];for(U f=0;f<2;f++){seed_draw=seed_exec=seed_finish=0;float black[4]={0,0,0,1};scene_clear_color(&ctx,game_rt[0],black);scene_clear_depth(&ctx,game_ds,3,1,0);scene_begin(&ctx,4,game_rt,game_ds);assert(scene.active&&scene.preview&&scene.seeded&&!scene.stage[0]&&!scene.resolved&&seed_draw==1&&seed_exec==1);
 for(U i=0;i<5;i++){if(f)assert(scene.ms[i]==saved[i]);else saved[i]=scene.ms[i];}
 scene_replay(&ctx,3,0,0);scene_before_om(&ctx,0,0,0);assert(!scene.active&&guard_execs==f+1&&live==initial+19&&preview_cache.ms[0]==saved[0]&&preview_cache.guard_tex[0]==saved_guard&&!map_count&&!copy_count);s_om(&ctx,4,game_rt,game_ds);scene_reset_frame();++frame_id;}
 scene_preview_stop("cache test");assert(live==initial&&preview_applied==2&&!preview_left);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(live==0&&dev.refs==1);puts("PASS V010 guarded preview reuses targets and guard cache (simulated)");return 0;}
