/* V006: validate seed command recording and cleanup, without a GPU. */
#define SCENE_TEST_MAIN old_scene_main
#include "test_scene_mock.c"
static P seedvt[115],simplevt[3];static P mock_vs=(P)1,mock_ps=(P)2,mock_raster=(P)3;static SObj *defer,*command;static P seedRT[4],seedSRV[4];static U seed_draw,seed_exec,seed_finish,seed_fail;
static H API sd_def(P p,U f,P*out){assert(p==&dev&&!f);if(seed_fail==2){*out=0;return FAIL;}defer=new_s(seedvt,3);*out=defer;return 0;}
static void API sd_om(P p,U n,P const*rt,P ds){assert(p==defer&&!ds&&(n==scene.n||n==0));for(U i=0;i<4;i++){seedRT[i]=i<n?rt[i]:0;if(i<n)assert(rt[i]==scene.mv[i]);}}
static void API sd_raster(P p,P r){assert(p==defer&&r==mock_raster);}
static void API sd_vp(P p,U n,const void*data){const float*v=data;assert(p==defer&&n==1&&v[2]==320&&v[3]==200);}
static void API sd_top(P p,U t){assert(p==defer&&t==4);}
static void API sd_shader(P p,P sh,P const*cls,U n){assert(p==defer&&(sh==mock_vs||sh==mock_ps)&&!cls&&!n);}
static void API sd_srv(P p,U slot,U n,P const*views){assert(p==defer&&slot==0&&n==scene.n);for(U i=0;i<n;i++){seedSRV[i]=views[i];if(views[i])assert(((SObj*)views[i])->res==((SObj*)game_rt[i])->res);}}
static void API sd_draw(P p,U n,U start){assert(p==defer&&n==3&&!start);for(U i=0;i<scene.n;i++)assert(seedRT[i]&&seedSRV[i]);for(U i=scene.n;i<4;i++)assert(!seedRT[i]&&!seedSRV[i]);++seed_draw;}
static H API sd_finish(P p,int restore,P*out){assert(p==defer&&!restore&&seed_draw==1);for(U i=0;i<4;i++)assert(!seedRT[i]&&!seedSRV[i]);++seed_finish;if(seed_fail==3){*out=0;return FAIL;}command=new_s(simplevt,4);*out=command;return 0;}
static void API sd_exec(P p,P cmd,int restore){assert(p==&ctx&&cmd==command&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds);++seed_exec;}

#ifndef SEED_TEST_MAIN
#define SEED_TEST_MAIN main
#endif
int SEED_TEST_MAIN(int argc,char**argv){setup();float black[4]={0,0,0,1};scene_clear_color(&ctx,game_rt[0],black);scene_clear_depth(&ctx,game_ds,3,1,0);scene_begin(&ctx,4,game_rt,game_ds);assert(scene.active);U initial=live;
 simplevt[2]=seedvt[2]=(P)s_release;seedvt[33]=(P)sd_om;seedvt[43]=(P)sd_raster;seedvt[44]=(P)sd_vp;seedvt[24]=(P)sd_top;seedvt[9]=seedvt[11]=(P)sd_shader;seedvt[8]=(P)sd_srv;seedvt[13]=(P)sd_draw;seedvt[114]=(P)sd_finish;dt[7]=(P)s_view;dt[27]=(P)sd_def;ct[58]=(P)sd_exec;
 if(argc>1){if(!strcmp(argv[1],"srvfail")){seed_fail=1;fail_at=2;}else if(!strcmp(argv[1],"deferredfail"))seed_fail=2;else if(!strcmp(argv[1],"finishfail"))seed_fail=3;}
 H hr=scene_seed_record(&dev,&ctx,(P)1,(P)2,(P)3);assert(live==initial&&bound[0]==game_rt[0]&&bound_ds==game_ds);if(seed_fail){assert(!OK(hr)&&!seed_exec);}else assert(OK(hr)&&seed_draw==1&&seed_finish==1&&seed_exec==1);
 scene_release();for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(live==0&&dev.refs==1);puts("PASS V006 seed MRT command recording and cleanup (simulated)");return 0;}
