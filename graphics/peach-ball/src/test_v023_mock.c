/* V023: CPU-only A/B tests. No HLSL or Windows execution. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static int click_compare(int busy){post_pressed=0;compare_poll_key(0);post_pressed=1;return compare_poll_key(busy);}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"live";setup_post();frames_left=0;U initial=live;
 preview_enabled=scene_seed_color=recover_hooks=trace_frames=trace_bind=1;preview_frames=0;scene_samples=8;
 compare_hotkey=mock_post_vk=0x73;msaa_hotkey=0x74;hud_enabled=1;post_mode=4;sharp_active=1;sharp_strength=15;
 assert(valid_compare_hotkey(0x73)==0x73&&!valid_compare_hotkey(0x74)&&!valid_compare_hotkey(0x75)&&!valid_compare_hotkey(0x76)&&!valid_compare_hotkey(0x77)&&!valid_compare_hotkey(0x78)&&!valid_compare_hotkey(0));
 if(!strcmp(arg,"live")){assert(preview_start("test"));preview_cache.ms[0]=new_s(simple,4);aa.history_valid=1;perf.valid=1;
  assert(click_compare(0)&&compare_active&&compare_resume_msaa&&!preview_left&&!preview_cache.ms[0]&&!aa.history_valid&&!perf.valid&&!strcmp(hud_text(),"ORIGINAL IMAGE"));
  assert(post_mode==4&&sharp_active&&scene_samples==8);assert(compare_poll_key(0)&&compare_active);assert(!preview_start("forbidden"));
  assert(click_compare(0)&&!compare_active&&!compare_resume_msaa&&preview_left==PREVIEW_UNLIMITED&&post_mode==4&&sharp_active&&!strcmp(hud_text(),"MOD RESTORED"));scene_preview_stop("test");}
 else if(!strcmp(arg,"off")){assert(click_compare(0)&&compare_active&&!compare_resume_msaa&&!preview_left);assert(click_compare(0)&&!compare_active&&!preview_left&&post_mode==4&&sharp_active);}
 else if(!strcmp(arg,"filters")){compare_active=1;post_process(&sw,&ctx);sharp_process(&sw,&ctx);assert(!executions&&!compiles&&!aa.dc&&!sharp.dc&&!post_fault&&!sharp_fault);}
 else if(!strcmp(arg,"busy")){frames_left=2;assert(!click_compare(0)&&!compare_active);frames_left=0;preview_queued=3;assert(!click_compare(0)&&!compare_active);preview_queued=0;preview_resize_pending=1;assert(!click_compare(0)&&!compare_active);preview_resize_pending=0;pending_auto=1;assert(!click_compare(0)&&!compare_active);pending_auto=0;preview_auto_start=1;assert(!click_compare(0)&&!compare_active);preview_auto_done=1;assert(!click_compare(1)&&!compare_active);assert(click_compare(0)&&compare_active);assert(click_compare(1)&&compare_active);assert(click_compare(0)&&!compare_active);}
 else if(!strcmp(arg,"bounded")){preview_frames=20;assert(preview_start("test"));assert(!click_compare(0)&&!compare_active&&preview_left==20);scene_preview_stop("test");}
 else if(!strcmp(arg,"globalaf")){af_level=16;assert(preview_start("test"));assert(!click_compare(0)&&!compare_active&&preview_left==PREVIEW_UNLIMITED&&!strcmp(hud_text(),"COMPARE REQUIRES AF OFF"));scene_preview_stop("test");}
 else if(!strcmp(arg,"disabled")){compare_hotkey=0;U polls=mock_post_polls;assert(!click_compare(0)&&!compare_active&&mock_post_polls==polls);}
 else if(!strcmp(arg,"latch")){assert(click_compare(0)&&compare_active);mock_post_vk=0x76;compare_latch_keys();assert(post_key_down&&!sharp_key_down&&!msaa_key_down);mock_post_vk=0x75;compare_latch_keys();assert(!post_key_down&&sharp_key_down&&!msaa_key_down);mock_post_vk=0x74;compare_latch_keys();assert(!post_key_down&&!sharp_key_down&&msaa_key_down);post_pressed=0;compare_latch_keys();assert(!post_key_down&&!sharp_key_down&&!msaa_key_down);}
 else if(!strcmp(arg,"perf")){perf_trace=1;assert(click_compare(0));for(U i=0;i<=310;i++)perf_present(i*17);assert(perf.valid&&perf.mode==0&&!perf.sharp&&!perf.msaa);assert(click_compare(0));assert(!perf.valid);perf_present(6000);assert(perf.mode==4&&perf.sharp);}
 else assert(0);
 post_clear();sharp_clear();assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V023 A/B and prior state preservation (simulated)");return 0;}
