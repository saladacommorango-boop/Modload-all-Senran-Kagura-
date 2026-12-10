/* V011: CPU-only tests of COM command recording, failure and cache lifetimes.
   Shader compiler and LUT bytes are simulated, NOT GPU shader validation. */
#define AA_TEST_FILES 1
#define SCENE_TEST_MAIN old_scene_main
#include "test_scene_mock.c"
static P pv[115],simple[5],svt[18];static SObj sw={svt,1,9,{0},0,0,0};
static U draws,clears,copies,finishes,executions,recorded_writes,submitted_writes,compiles,expected_draws,expected_copies,expected_clears;
static int fail_compile,fail_finish,missing,shortlut;
static P out_rt,inputs[3],active_ps,active_cmd;
static U aa_read(const W*name,void*dst,U capacity){if(missing)return 0;U n=0;if(name[11]=='.'){n=1200;assert(n<capacity);memset(dst,' ',n);}else if(name[12]=='A'){n=160*560*2;if(shortlut)n--;assert(n<capacity);memset(dst,1,n);}else{n=64*16;assert(n<capacity);memset(dst,1,n);}return n;}
static P API pp_blobptr(P p){(void)p;return (P)"DXBC";}
static SZ API pp_blobsize(P p){(void)p;return 4;}
static H API pp_compile(const void*src,SZ n,const char*label,const void*m,P inc,const char*entry,const char*profile,U a,U b,P*out,P*err){(void)label;assert(src&&n>0&&!m&&!inc&&!a&&!b&&!strcmp(entry,"main")&&(!strcmp(profile,"vs_5_0")||!strcmp(profile,"ps_5_0")));*err=0;++compiles;if(strstr(label,"smaa_")){static const char* const presets[]={"SMAA_PRESET_LOW","SMAA_PRESET_MEDIUM","SMAA_PRESET_HIGH","SMAA_PRESET_ULTRA"};assert(strstr(src,presets[smaa_quality]));}if(fail_compile){*out=0;return FAIL;}*out=new_s(simple,4);return *out?0:FAIL;}
static H API pp_shader(P p,const void*src,SZ n,P link,P*out){assert(p==&dev&&src&&n==4&&!link);*out=new_s(simple,4);return *out?0:FAIL;}
static H API pp_def(P p,U flags,P*out){assert(p==&dev&&!flags);*out=new_s(pv,3);return *out?0:FAIL;}
static H API pp_state(P p,const void*desc,P*out){assert(p==&dev&&desc);*out=new_s(simple,4);return *out?0:FAIL;}
static H API pp_tex(P p,const Tex*t,const void*data,P*out){assert(p==&dev&&t->SampleDesc.Count==1&&t->MipLevels==1);if(data){const AAData*init=data;assert((t->Format==49&&t->Width==160&&t->Height==560&&init->pitch==320)||(t->Format==61&&t->Width==64&&t->Height==16&&init->pitch==64));assert(t->Usage==1&&t->BindFlags==8&&init->data);}else assert(t->Usage==0);SObj*o=new_s(tv,1);*out=o;if(!o)return FAIL;o->t=*t;return 0;}
static H API pp_cb(P p,const AABufferDesc*d,const AAData*data,P*out){assert(p==&dev&&d->bytes==16&&d->bind==4&&d->usage==1&&data->data);const float*f=data->data;assert(f[2]==320&&f[3]==200);*out=new_s(simple,4);return *out?0:FAIL;}
static void API pp_om(P p,U n,P const*rt,P ds){assert(p==aa.dc&&n<=1&&!ds&&!inputs[0]&&!inputs[1]&&!inputs[2]);out_rt=n?rt[0]:0;if(n)assert(((SObj*)out_rt)->res!=game_res);}
static void API pp_clear(P p,P rt,const float*f){assert(p==aa.dc&&out_rt==rt&&f[0]==0&&f[3]==0);++clears;}
static void API pp_raster(P p,P r){assert(p==aa.dc&&r==aa.raster);}
static void API pp_vp(P p,U n,const void*data){const float*f=data;assert(p==aa.dc&&n==1&&f[2]==320&&f[3]==200);}
static void API pp_top(P p,U t){assert(p==aa.dc&&t==4);}
static void API pp_shader_set(P p,P sh,P const*classes,U n){assert(p==aa.dc&&!classes&&!n&&sh);if(sh!=aa.vs)active_ps=sh;}
static void API pp_sampler(P p,U start,U n,P const*states){assert(p==aa.dc&&!start&&n==(aa_is_smaa(aa.mode)?2:1)&&states[0]==aa.sampler[0]);if(n==2)assert(states[1]==aa.sampler[1]);}
static void API pp_constants(P p,U start,U n,P const*states){assert(p==aa.dc&&!start&&n==1&&aa_is_smaa(aa.mode)&&states[0]==aa.metrics);}
static void API pp_srv(P p,U start,U n,P const*v){assert(p==aa.dc&&!start&&n==3);for(U i=0;i<n;i++){inputs[i]=v[i];if(v[i]&&out_rt)assert(((SObj*)v[i])->res!=((SObj*)out_rt)->res);}}
static void API pp_draw(P p,U n,U first){assert(p==aa.dc&&n==3&&!first&&out_rt&&inputs[0]&&active_ps);++draws;}
static void API pp_copy(P p,P dst,P src){assert(p==aa.dc&&dst!=src&&!out_rt&&!inputs[0]&&!inputs[1]&&!inputs[2]);if(!copies)assert(dst==aa.src.tex&&src==game_res);if(dst==game_res){assert(src==aa.out.tex&&copies+1==expected_copies&&draws==expected_draws);++recorded_writes;}else if(copies)assert(aa_is_temporal(aa.mode)&&dst==aa.history.tex&&src==aa.out.tex);++copies;}
static H API pp_finish(P p,int restore,P*out){assert(p==aa.dc&&!restore&&!out_rt&&!inputs[0]&&!inputs[1]&&!inputs[2]&&copies==expected_copies&&draws==expected_draws&&clears==expected_clears&&recorded_writes==1);++finishes;if(fail_finish){*out=0;return FAIL;}*out=active_cmd=new_s(simple,4);return *out?0:FAIL;}
static void API pp_exec(P p,P cmd,int restore){assert(p==&ctx&&cmd==active_cmd&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds);++executions;submitted_writes+=recorded_writes;}
static H API pp_getbuffer(P p,U idx,const void*iid,P*out){assert(p==&sw&&!idx&&iid==&texture2d_iid);*out=game_res;s_add(game_res);return 0;}
static void setup_post(void){setup();simple[2]=pv[2]=(P)s_release;simple[3]=(P)pp_blobptr;simple[4]=(P)pp_blobsize;dt[27]=(P)pp_def;dt[3]=(P)pp_cb;dt[5]=(P)pp_tex;dt[7]=(P)s_view;dt[12]=dt[15]=(P)pp_shader;dt[22]=dt[23]=(P)pp_state;pv[33]=(P)pp_om;pv[50]=(P)pp_clear;pv[43]=(P)pp_raster;pv[44]=(P)pp_vp;pv[24]=(P)pp_top;pv[9]=pv[11]=(P)pp_shader_set;pv[10]=(P)pp_sampler;pv[16]=(P)pp_constants;pv[8]=(P)pp_srv;pv[13]=(P)pp_draw;pv[47]=(P)pp_copy;pv[114]=(P)pp_finish;ct[58]=(P)pp_exec;svt[9]=(P)pp_getbuffer;install(&sw,9,(P)buffer,"mock buffer");post_enabled=1;}
static void prep_frame(U d,U c,U cl){draws=copies=clears=recorded_writes=0;expected_draws=d;expected_copies=c;expected_clears=cl;}

#ifndef POST_TEST_MAIN
#define POST_TEST_MAIN main
#endif
int POST_TEST_MAIN(int argc,char**argv){const char*arg=argc>1?argv[1]:"fxaa";setup_post();frames_left=0;U initial=live;
 if(!strcmp(arg,"hotkey")){
   assert(post_hotkey==0x76);assert(valid_post_hotkey(0)==0&&valid_post_hotkey(0x77)==0&&valid_post_hotkey(0x78)==0&&valid_post_hotkey(0xffffffffu)==0&&valid_post_hotkey(0x41)==0);
   assert(valid_post_hotkey(0x70)==0x70&&valid_post_hotkey(0x7b)==0x7b&&valid_post_hotkey(0x79)==0x79);
   mock_post_vk=0x79;post_pressed=1;post_poll_key();assert(post_mode==0); /* F10 ignored by default */
   mock_post_vk=0x76;post_poll_key();assert(post_mode==1);post_poll_key();assert(post_mode==1);post_pressed=0;post_poll_key();
   post_hotkey=0x75;mock_post_vk=0x76;post_pressed=1;post_poll_key();assert(post_mode==1);
   mock_post_vk=0x75;post_poll_key();assert(post_mode==2);post_pressed=0;post_poll_key();
   post_hotkey=0;U polls=mock_post_polls;post_pressed=1;post_poll_key();assert(post_mode==2&&mock_post_polls==polls);
   post_hotkey=0x79;mock_post_vk=0x79;post_poll_key();assert(post_mode==3);post_pressed=0;post_poll_key();
   post_enabled=0;post_pressed=1;polls=mock_post_polls;post_poll_key();assert(post_mode==3&&mock_post_polls==polls);goto end;
 }if(!strcmp(arg,"toggle")){preview_left=PREVIEW_UNLIMITED;for(U i=1;i<=5;i++){post_pressed=1;post_poll_key();assert(post_mode==i%5&&preview_left==PREVIEW_UNLIMITED);post_poll_key();assert(post_mode==i%5);post_pressed=0;post_poll_key();}goto end;}Tex td=((SObj*)game_res)->t;assert(aa_supported(&td));Tex bad=td;bad.SampleDesc.Count=2;assert(!aa_supported(&bad));bad=td;bad.Format=10;assert(!aa_supported(&bad));if(!strcmp(arg,"ultra"))smaa_quality=3;U mode=!strcmp(arg,"ultra")||!strcmp(arg,"smaa")||!strcmp(arg,"missing")||!strcmp(arg,"shortlut")?2:!strcmp(arg,"temporal")?3:1;post_mode=mode;missing=!strcmp(arg,"missing");shortlut=!strcmp(arg,"shortlut");fail_compile=!strcmp(arg,"compilerfail");fail_finish=!strcmp(arg,"finishfail");if(!strcmp(arg,"allocfail"))fail_at=7;
 int ok=aa_prepare(&dev,&td,mode,pp_compile);if(missing||shortlut||fail_compile||fail_at){assert(!ok&&!aa.dc&&live==initial&&!submitted_writes);goto end;}assert(ok&&aa.dc&&aa.mode==mode&&!aa.history_valid);U n=live,compiled=compiles;assert(aa_prepare(&dev,&td,mode,pp_compile)&&live==n&&compiles==compiled);
 prep_frame(mode==2?3:1,mode==3?3:2,mode==2?2:0);if(fail_finish){post_process(&sw,&ctx);assert(post_fault&&!aa.dc&&!executions&&!submitted_writes&&live==initial);post_process(&sw,&ctx);assert(finishes==1);goto end;}
 post_process(&sw,&ctx);assert(!post_fault&&executions==1&&submitted_writes==1&&post_frames==1&&live==n);if(mode==3){assert(aa.history_valid);prep_frame(2,3,0);post_process(&sw,&ctx);assert(executions==2&&aa.history_valid&&live==n);post_reset_history();prep_frame(1,3,0);post_process(&sw,&ctx);assert(executions==3&&aa.history_valid);preview_left=1;prep_frame(1,3,0);post_process(&sw,&ctx);assert(executions==4&&aa.history_valid);}
 post_set_mode(0);assert(!aa.dc&&live==initial&&post_mode==0);post_process(&sw,&ctx);assert(!aa.dc&&post_frames==0);
 end:post_clear();assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V011 post-AA command and lifetime test (simulated)");return 0;}
