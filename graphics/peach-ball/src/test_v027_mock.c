/* CPU-only; no real Direct3D shader execution. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static P game_shader,field_view,other_view,current_view,shader_vt[6];
static U tag=15, filter_draws,filter_execs,filter_finishes,sets,rt_sets,registered;
static int reject_bind,fail_filter_finish;
static P record_rt,record_src,record_cmd;
static H API sf_tag_get(P p,const Guid*g,U*n,void*v){assert(p==game_shader&&g==&sf_guid&&*n==sizeof(U));if(!tag)return FAIL;*(U*)v=tag;return 0;}
static H API sf_tag_set(P p,const Guid*g,U n,const void*v){assert(p==game_shader&&g==&sf_guid&&n==sizeof(U)&&*(const U*)v==15);++registered;return 0;}
static void API sf_psget(P p,P*out,P*cl,U*n){assert(p==&ctx&&!cl&&!n);*out=game_shader;s_add(*out);}
static void API sf_srvget(P p,U i,U n,P*out){assert(p==&ctx&&i==15&&n==1);*out=current_view;if(*out)s_add(*out);}
static void API sf_srvset(P p,U i,U n,P const*in){assert(p==&ctx&&i==15&&n==1);++sets;if(reject_bind&&in[0]==vsm_field_cache.srv)current_view=0;else current_view=in[0];}
static void API sf_viewdesc(P p,U*out){s_viewdesc(p,out);out[2]=0;out[3]=1;}
static void API sf_om_mock(P p,U n,P const*r,P ds){assert(p==vsm_field_cache.dc&&n<=1&&!ds&&!record_src);record_rt=n?r[0]:0;if(n)assert(record_rt==vsm_field_cache.rtv);++rt_sets;}
static void API sf_vp_mock(P p,U n,const void*in){const float*f=in;assert(p==vsm_field_cache.dc&&n==1&&f[0]==0&&f[1]==0&&f[2]==4096&&f[3]==4096&&f[4]==0&&f[5]==1);}
static void API sf_raster_mock(P p,P r){assert(p==vsm_field_cache.dc&&r==vsm_field_cache.raster);}
static void API sf_top_mock(P p,U n){assert(p==vsm_field_cache.dc&&n==4);}
static void API sf_sh_mock(P p,P sh,P const*cl,U n){assert(p==vsm_field_cache.dc&&!cl&&!n&&(sh==vsm_field_cache.ps||sh==vsm_field_cache.vs));}
static void API sf_sr_mock(P p,U i,U n,P const*in){assert(p==vsm_field_cache.dc&&!i&&n==1);record_src=in[0];if(record_src)assert(record_src==field_view&&record_rt==vsm_field_cache.rtv&&((SObj*)record_src)->res!=vsm_field_cache.tex);}
static void API sf_draw_mock(P p,U n,U first){assert(p==vsm_field_cache.dc&&n==3&&!first&&record_src==field_view&&record_rt==vsm_field_cache.rtv);++filter_draws;}
static H API sf_finish_mock(P p,int restore,P*out){assert(p==vsm_field_cache.dc&&!restore&&!record_src&&!record_rt);++filter_finishes;*out=0;if(fail_filter_finish)return FAIL;*out=record_cmd=new_s(simple,4);return *out?0:FAIL;}
static void API sf_execute_mock(P p,P cmd,int restore){assert(p==&ctx&&cmd==record_cmd&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds&&current_view==field_view);++filter_execs;}
static H API sf_compile_mock(const void*src,SZ n,const char*label,const void*m,P inc,const char*entry,const char*profile,U a,U b,P*out,P*err){assert(src==probe_full_vs||src==(vsm_filter==1?sf_mild_source:sf_soft_source));return pp_compile(src,n,label,m,inc,entry,profile,a,b,out,err);}
static P sf_proc(const char*n){return !strcmp(n,"D3DCompile")?(P)sf_compile_mock:0;}
static P make_map(U fmt,U size){Tex t={size,size,1,1,fmt,{1,0},0,fmt==44?0x48:0x28,0,0};U vd[8]={fmt==44?46:16,4,0,1};P r=0,v=0;assert(!s_tex(&dev,&t,0,&r)&&!s_view(&dev,r,(View*)vd,&v));release_ref(r);return v;}
static void sf_setup(void){setup_post();frames_left=0;preview_left=PREVIEW_UNLIMITED;scene_target_count=0;vsm_filter=1;scene.active=1;scene.preview=1;scene.owner=&dev;scene.n=2;scene.rt[0]=game_rt[0];scene.rt[1]=game_rt[1];scene.ds=game_ds;s_om(&ctx,2,game_rt,game_ds);
 shader_vt[1]=(P)s_add;shader_vt[2]=(P)s_release;shader_vt[4]=(P)sf_tag_get;shader_vt[5]=(P)sf_tag_set;game_shader=new_s(shader_vt,4);field_view=make_map(15,4096);current_view=field_view;vv[8]=(P)sf_viewdesc;ct[74]=(P)sf_psget;ct[73]=(P)sf_srvget;ct[8]=(P)sf_srvset;ct[58]=(P)sf_execute_mock;
 pv[33]=(P)sf_om_mock;pv[43]=(P)sf_raster_mock;pv[44]=(P)sf_vp_mock;pv[24]=(P)sf_top_mock;pv[9]=pv[11]=(P)sf_sh_mock;pv[8]=(P)sf_sr_mock;pv[13]=(P)sf_draw_mock;pv[114]=(P)sf_finish_mock;mock_extra_proc=sf_proc;
}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";
 if(!strcmp(arg,"hashes")){assert(ARR(sf_known)==10);assert(valid_vsm_filter(0)==0&&valid_vsm_filter(1)==1&&valid_vsm_filter(2)==2&&!valid_vsm_filter(3)&&!valid_vsm_filter(~0u));for(U i=0;i<ARR(sf_known);i++){assert(sf_known_shader(sf_known[i].bytes,sf_known[i].hash));assert(!sf_known_shader(sf_known[i].bytes+1,sf_known[i].hash)&&!sf_known_shader(sf_known[i].bytes,sf_known[i].hash^1));}puts("PASS V027 exact whitelist and limits (simulated)");return 0;}
 sf_setup();U initial=live;int ok=1;
 if(!strcmp(arg,"disabled")){vsm_filter=0;ok=0;}else if(!strcmp(arg,"tag")){tag=14;ok=0;}else if(!strcmp(arg,"unrecognized")){tag=0;ok=0;static unsigned char b[10300];shadow_filter_register(game_shader,b,sizeof(b));assert(!registered);}
 else if(!strcmp(arg,"depth")){other_view=make_map(44,4096);current_view=other_view;ok=0;}
 else if(!strcmp(arg,"size")){other_view=make_map(15,5120);current_view=other_view;ok=0;}
 else if(!strcmp(arg,"native")){native_shadow_size=5120;ok=0;}
 else if(!strcmp(arg,"compare")){compare_active=1;ok=0;}
 else if(!strcmp(arg,"capture")){frames_left=1;ok=0;}
 else if(!strcmp(arg,"unsafe")){unsafe_state=1;ok=0;}
 else if(!strcmp(arg,"no_scene")){scene.active=0;ok=0;}
 else if(!strcmp(arg,"allocfail")){fail_at=1;ok=0;}
 else if(!strcmp(arg,"compilefail")){fail_compile=1;ok=0;}
 else if(!strcmp(arg,"finishfail")){fail_filter_finish=1;ok=0;}
 else if(!strcmp(arg,"bindfail")){reject_bind=1;ok=0;}
 else if(!strcmp(arg,"soft"))vsm_filter=2;
 P orig=current_view;P save=shadow_filter_begin(&ctx);assert((save!=0)==ok);
 if(ok){assert(save==field_view&&current_view==vsm_field_cache.srv&&vsm_field_cache.source==field_view&&filter_draws==1&&filter_execs==1&&filter_finishes==1&&sets==1&&compiles==2&&vsm_field_cache.tex&&((SObj*)vsm_field_cache.tex)->t.Format==16&&((SObj*)vsm_field_cache.tex)->t.Width==4096);
  shadow_filter_end(&ctx,save);assert(current_view==field_view&&sets==2);
  save=shadow_filter_begin(&ctx);assert(save==field_view&&current_view==vsm_field_cache.srv&&filter_draws==1&&filter_execs==1&&compiles==2);shadow_filter_end(&ctx,save);assert(current_view==field_view&&sets==4);
  if(!strcmp(arg,"different")){other_view=make_map(15,4096);current_view=other_view;assert(!shadow_filter_begin(&ctx)&&current_view==other_view&&filter_execs==1);current_view=field_view;}
  P tex=vsm_field_cache.tex;shadow_filter_frame_end();assert(!vsm_field_cache.source&&!vsm_field_cache.attempted&&vsm_field_cache.tex==tex&&((SObj*)field_view)->refs==1);++frame_id;
  save=shadow_filter_begin(&ctx);assert(save==field_view&&vsm_field_cache.tex==tex&&filter_draws==2&&filter_execs==2&&compiles==2);shadow_filter_end(&ctx,save);
 }else{assert(current_view==orig);if(reject_bind){assert(sets==2&&filter_execs==1&&vsm_field_cache.source==field_view);}else{assert(!sets&&!filter_execs);if(fail_at||fail_compile||fail_filter_finish){assert(vsm_field_cache.fault&&!vsm_field_cache.tex);assert(!shadow_filter_begin(&ctx));}else assert(!vsm_field_cache.tex&&!filter_draws);}}
 shadow_filter_clear();assert(!vsm_field_cache.tex&&!vsm_field_cache.dc&&!vsm_field_cache.source&&!vsm_field_cache.attempted&&!vsm_field_cache.fault&&((SObj*)field_view)->refs==1);release_ref(other_view);assert(live==initial);release_ref(game_shader);release_ref(field_view);for(U i=0;i<4;i++)release_ref(game_rt[i]);release_ref(game_ds);assert(!live&&dev.refs==1);puts("PASS V027 private VSM filter, cache and restoration (simulated)");return 0;
}
