/* V017: reuse fully initialized private resources on a skipped replay,
   preserve the original frame; free cache after failed guard recording. */
#define PB_TEST_MAIN previous_pb_main
#include "test_pb02_mock.c"
static void next_frame_17(void){scene_end_frame(&ctx);++frame_id;om_seen=0;last_rt_count=0;last_ds=0;seed_draw=seed_exec=seed_finish=0;}
static void draw_scene(void){pb_bind_clear(0,0);draw_indexed(&ctx,3,0,0);assert(scene.active&&scene.seeded&&scene.draws==1&&seed_exec==1);}
static void finish_scene(void){om(&ctx,1,&game_rt[2],0);assert(!scene.active&&bound[0]==game_rt[2]&&!bound_ds);}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"skip";pb_setup();U initial=live;scene_samples=8;preview_keep_cache=1;frames_left=0;preview_left=PREVIEW_UNLIMITED;
 if(!strcmp(arg,"perf")){perf_trace=1;U now=~0u-50;perf_present(now);for(U i=0;i<300;i++){now+=17;perf_present(now);}assert(perf.frames<300&&perf.valid);post_mode=2;perf_present(now+30);assert(!perf.frames&&perf.mode==2);perf_present(now+200000);assert(!perf.valid);goto done;}
 if(!strcmp(arg,"dump")){unsigned char data[32]={'D','X','B','C'};dump_ps(data,sizeof(data),42);assert(!shader_dump_count);shader_dump=1;dump_ps(data,sizeof(data),42);assert(shader_dump_count==1);dump_ps(data,sizeof(data),42);assert(shader_dump_count==1);dump_ps(data,12,43);assert(shader_dump_count==1);data[0]='A';dump_ps(data,sizeof(data),43);assert(shader_dump_count==1);goto done;}
 draw_scene();finish_scene();assert(preview_applied==1&&guard_execs==1);P saved=preview_cache.ms[0],g=preview_cache.guard_ps;U compiled=shader_compiles;next_frame_17();
 draw_scene();assert(scene.ms[0]==saved&&shader_compiles==compiled);
 if(!strcmp(arg,"guardfail"))guard_fail=1;else if(!strcmp(arg,"no_boundary")){next_frame_17();assert(!scene.active&&preview_cache.ms[0]==saved&&preview_applied==1&&guard_execs==1);goto retry;}
 else if(!strcmp(arg,"legacy")){preview_keep_cache=0;scene.failed=1;}else if(!strcmp(arg,"unsafe")){unsafe_uav=1;}else scene_mark_draw(&ctx,0);
 finish_scene();assert(preview_applied==1&&guard_execs==1);
 if(guard_fail||!preview_keep_cache){assert(!preview_cache.ms[0]&&!preview_cache.guard_ps&&live==initial);goto done;}
 assert(preview_cache.ms[0]==saved&&preview_cache.guard_ps==g);unsafe_uav=0;next_frame_17();
 retry:draw_scene();assert(scene.ms[0]==saved&&shader_compiles==compiled);finish_scene();assert(preview_applied==2&&guard_execs==2&&preview_cache.ms[0]==saved&&preview_cache.guard_ps==g);
 done:scene_preview_stop("V017 test");assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V017 private cache / performance / shader inventory (simulated)");return 0;}
