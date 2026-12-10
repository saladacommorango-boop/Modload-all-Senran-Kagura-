/* V022: CPU mock for shader-object cache and safe live MSAA level selection. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static void click(int busy){post_pressed=0;msaa_poll_key(0);post_pressed=1;msaa_poll_key(busy);}
static U cached_count(void){U n=0;for(U i=0;i<POST_SHADER_SLOTS;i++)if(post_shader_cache[i].shader)++n;return n;}
static H API limited_caps(P d,U fmt,U count,U*q){assert(d==&dev);*q=!(count==8&&fmt==45)&&!(count==4&&fmt==10);return 0;}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"cache";setup_post();frames_left=0;U initial=live;simple[1]=(P)s_add;Tex td=((SObj*)game_res)->t;
 if(!strncmp(arg,"quality",7)||!strcmp(arg,"caps")){
  preview_enabled=1;scene_seed_color=1;recover_hooks=1;trace_bind=trace_frames=1;preview_frames=0;scene_samples=2;msaa_supported_mask=(1u<<2)|(1u<<4)|(1u<<8);msaa_hotkey=mock_post_vk=0x74;hud_enabled=1;
  assert(valid_msaa_hotkey(0x74)==0x74&&!valid_msaa_hotkey(0x75)&&!valid_msaa_hotkey(0x76)&&!valid_msaa_hotkey(0x77)&&!valid_msaa_hotkey(0x78)&&!valid_msaa_hotkey(0));
  if(!strcmp(arg,"caps")){dt[30]=(P)limited_caps;scene_target_count=0;caps(&dev,1);assert(msaa_supported_mask==((1u<<2)|(1u<<4)));scene_target_count=4;caps(&dev,0);assert(msaa_supported_mask==((1u<<2)|(1u<<4)));caps(&dev,1);assert(msaa_supported_mask==(1u<<2));goto end;}
  if(!strcmp(arg,"quality_live")){assert(preview_start("test"));preview_cache.owner=&dev;preview_cache.ms[0]=new_s(simple,4);aa.history_valid=1;perf.valid=1;click(0);assert(scene_samples==4&&preview_left==PREVIEW_UNLIMITED&&!preview_cache.ms[0]&&!aa.history_valid&&!perf.valid&&hud_kind==1);msaa_poll_key(0);assert(scene_samples==4);click(0);assert(scene_samples==8);click(0);assert(scene_samples==2);scene_preview_stop("test");}
  else if(!strcmp(arg,"quality_off")){click(0);assert(scene_samples==4&&!preview_left&&hud_kind==7&&!strcmp(hud_text(),"MSAA 4X READY"));}
  else if(!strcmp(arg,"quality_unsupported")){msaa_supported_mask=(1u<<2)|(1u<<8);click(0);assert(scene_samples==8);msaa_supported_mask=(1u<<8);click(0);assert(scene_samples==8);}
  else if(!strcmp(arg,"quality_busy")){frames_left=2;click(0);assert(scene_samples==2);frames_left=0;preview_queued=3;click(0);assert(scene_samples==2);preview_queued=0;preview_resize_pending=1;click(0);assert(scene_samples==2);preview_resize_pending=0;click(1);assert(scene_samples==2);msaa_poll_key(0);assert(scene_samples==2);click(0);assert(scene_samples==4);}
  else if(!strcmp(arg,"quality_disabled")){scene_samples=0;click(0);assert(!scene_samples&&!preview_left);scene_samples=2;preview_enabled=0;click(0);assert(scene_samples==2&&!preview_left);msaa_hotkey=0;U polls=mock_post_polls;msaa_poll_key(0);assert(mock_post_polls==polls);}
  else assert(0);goto end;
 }
 post_cache_shaders=1;assert(aa_prepare(&dev,&td,1,pp_compile)&&compiles==2&&cached_count()==2);P vs=aa.vs,fxaa=aa.ps[0];
 if(!strcmp(arg,"cache_off")){post_set_mode(0);assert(!aa.dc&&!aa.src.tex&&!aa.out.tex&&live==initial+2&&cached_count()==2);post_cache_shaders=0;assert(aa_prepare(&dev,&td,1,pp_compile)&&compiles==4);goto end;}
 if(!strcmp(arg,"cache_device")){post_set_mode(0);P shader=0;/* The next device identity invalidates old cache before compiling. */post_shader_device=(P)0x1234;assert(aa_compile_cached(&dev,pp_compile,aa_fxaa,"fxaa",15,1,&shader)&&compiles==3&&cached_count()==1);release_ref(shader);goto end;}
 if(!strcmp(arg,"cache_missing")){post_set_mode(2);missing=1;assert(!aa_prepare(&dev,&td,2,pp_compile)&&!aa.dc&&!cached_count()&&live==initial);goto end;}
 if(!strcmp(arg,"cache_fail")){post_set_mode(3);fail_compile=1;assert(!aa_prepare(&dev,&td,3,pp_compile)&&!aa.dc&&!cached_count()&&live==initial);goto end;}
 if(!strcmp(arg,"cache_recordfail")){post_mode=1;fail_finish=1;prep_frame(1,2,0);post_process(&sw,&ctx);assert(post_fault&&!cached_count()&&!aa.dc&&!executions&&live==initial);goto end;}
 post_set_mode(2);assert(aa_prepare(&dev,&td,2,pp_compile)&&aa.vs==vs&&compiles==5&&cached_count()==5);P edge=aa.ps[0];
 post_set_mode(4);assert(aa_prepare(&dev,&td,4,pp_compile)&&aa.ps[0]==edge&&compiles==6&&cached_count()==6&&!aa.history_valid);aa.history_valid=1;
 post_set_mode(3);assert(aa_prepare(&dev,&td,3,pp_compile)&&aa.vs==vs&&aa.ps[0]==fxaa&&compiles==6&&!aa.history_valid);
 if(!strcmp(arg,"cache_quality")){post_set_mode(2);smaa_quality=3;assert(aa_prepare(&dev,&td,2,pp_compile)&&compiles==9&&cached_count()==6);post_set_mode(4);assert(aa_prepare(&dev,&td,4,pp_compile)&&compiles==9);}
 else {post_set_mode(0);assert(live==initial+6&&!aa.src.tex&&!aa.history.tex);post_set_mode(2);assert(aa_prepare(&dev,&td,2,pp_compile)&&compiles==6&&aa.ps[0]==edge);}
 end:post_clear();post_shader_cache_clear();assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V022 live quality and exact-source shader cache (simulated)");return 0;}
