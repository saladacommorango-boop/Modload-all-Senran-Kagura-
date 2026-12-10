/* CPU-only testing: engine dispatch and preflight. No Windows/game execution. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static U calls,w_seen,h_seen,tex_seen;
static P obj_seen;
static void API native_mock(P obj,U w,U h){++calls;obj_seen=obj;w_seen=w;h_seen=h;}
static H API native_tex(P d,const Tex*desc,const void*data,P*out){
 assert(d==&dev&&!data&&desc->Width==5120&&desc->Height==5120&&desc->SampleDesc.Count==1&&desc->MipLevels==1&&desc->ArraySize==1&&desc->Usage==0);
 ++tex_seen;if(tex_seen==1){assert(desc->Format==15&&desc->BindFlags==0x28);}else{assert(tex_seen==2&&desc->Format==44&&desc->BindFlags==0x48);}
 return pp_tex(d,desc,data,out);
}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";setup_post();U initial=live;frames_left=0;P slot=(P)native_mock;P site=(P)0x1234;
 assert(valid_shadow_size(0)==0&&valid_shadow_size(4096)==0&&valid_shadow_size(5120)==5120&&valid_shadow_size(6144)==6144&&valid_shadow_size(8192)==8192&&!valid_shadow_size(16384)&&!valid_shadow_size(~0u));
 if(!strcmp(arg,"disabled")){assert(!shadow_install_slot(&slot,(P)native_mock,site,0)&&slot==(P)native_mock&&!shadow_installed);}
 else if(!strcmp(arg,"foreign")){P another=(P)0x7654;assert(!shadow_install_slot(&another,(P)native_mock,site,5120)&&another==(P)0x7654&&!shadow_installed);}
 else if(!strcmp(arg,"protect")){fail_protect=1;assert(!shadow_install_slot(&slot,(P)native_mock,site,5120)&&slot==(P)native_mock&&!shadow_installed);}
 else if(!strncmp(arg,"alloc",5)){dt[5]=(P)native_tex;fail_at=!strcmp(arg,"alloc_color")?1:!strcmp(arg,"alloc_depth")?2:0;int ok=shadow_preflight(&dev,5120);assert(ok==!fail_at&&tex_seen==(fail_at==1?1:2)&&live==initial&&!shadow_installed);}
 else {U size=!strcmp(arg,"large")?8192:!strcmp(arg,"medium")?6144:5120;assert(shadow_install_slot(&slot,(P)native_mock,site,size)&&slot==(P)shadow_hook&&shadow_installed);assert(!shadow_install_slot(&slot,(P)native_mock,site,6144));
  if(!strcmp(arg,"wrong_site")){shadow_forward(&dev,4096,4096,(P)0x1235);assert(w_seen==4096&&h_seen==4096);}
  else if(!strcmp(arg,"wrong_dimensions")){shadow_forward(&dev,2048,4096,site);assert(w_seen==2048&&h_seen==4096);}
  else if(!strcmp(arg,"wrapper")){((ShadowSizeFn)slot)(&dev,4096,4096);assert(w_seen==4096&&h_seen==4096);}
  else if(!strcmp(arg,"compare")){compare_hotkey=mock_post_vk=0x73;hud_enabled=1;post_pressed=1;assert(!compare_poll_key(0)&&!compare_active&&!strcmp(hud_text(),"SHADOW RESTART REQUIRED"));assert(!calls);goto end;}
  else{shadow_forward(&dev,4096,4096,site);assert(w_seen==size&&h_seen==size);}
  assert(calls==1&&obj_seen==&dev);
 }
 end:assert(live==initial);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V024 native VSM dispatch/preflight (simulated)");return 0;
}
