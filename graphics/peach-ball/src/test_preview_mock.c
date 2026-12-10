/* V010: check guard commit, state restoration and failure paths. */
#define SCENE_TEST_MAIN old_scene_main
#include "test_scene_mock.c"
#include "test_guard_common.h"
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";setup();U initial=live;float black[4]={0,0,0,1};scene_clear_color(&ctx,game_rt[0],black);scene_clear_depth(&ctx,game_ds,3,1,0);scene_begin(&ctx,4,game_rt,game_ds);assert(scene.active);scene_replay(&ctx,3,0,0);assert(scene.draws==1);
 frames_left=0;scene.preview=1;scene.seeded=1;preview_left=2;ct[58]=(P)gd_exec;guard_hooks();
 if(strcmp(arg,"compilerfail")&&strcmp(arg,"replayonly"))guard_mock_prepare();
 if(!strcmp(arg,"replayonly"))preview_commit_enabled=0;
 if(!strcmp(arg,"unsafe"))unsafe_state=1;
 if(!strcmp(arg,"unseeded"))scene.seeded=0;
 if(!strcmp(arg,"nodraw"))scene.draws=0;
 if(!strcmp(arg,"drift"))ct[12]=(P)s_draw;
 if(!strcmp(arg,"failed"))scene.failed=1;
 if(!strcmp(arg,"off"))preview_left=0;
 if(!strcmp(arg,"finishfail"))guard_fail=1;
 scene_before_om(&ctx,0,0,0);assert(!scene.active&&!map_count&&!copy_count&&!resolve_count&&bound[0]==game_rt[0]&&bound_ds==game_ds);
 if(!strcmp(arg,"normal")){assert(guard_execs==1&&guard_copies==1&&guard_resolves==1&&guard_draws==1&&preview_applied==1&&preview_draws==1&&live==initial+18&&preview_cache.ms[0]);}
 else if(!strcmp(arg,"replayonly")){assert(!guard_execs&&!preview_applied&&preview_replay_only_frames==1&&preview_draws==1&&live==initial+10);}
 else{assert(!guard_execs&&!preview_applied&&live==initial);if(guard_fail)assert(guard_finishes==1&&guard_draws==1);else assert(!guard_draws);}
 scene_preview_stop("mock stop");assert(live==initial&&!preview_left&&!preview_cache.ms[0]);
 for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(live==0&&dev.refs==1);puts("PASS V010 guarded commit or safe rejection and release (simulated)");return 0;}
