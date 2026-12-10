/* Simulated deferred guard commands. Assert that the original color is not
   resolved into directly and that immediate pipeline state is preserved. */
static P guardvt[115],guardobjvt[3];
static U guard_copies,guard_resolves,guard_draws,guard_execs,guard_finishes,guard_fail;
static P guard_bound,guard_input[2],guard_cmd;
static void API gd_copy(P p,P dst,P src){assert(p==preview_cache.guard_dc&&dst==preview_cache.guard_tex[0]&&src==game_res&&dst!=src);++guard_copies;}
static void API gd_resolve(P p,P dst,U a,P src,U b,U fmt){assert(p==preview_cache.guard_dc&&dst==preview_cache.guard_tex[1]&&src==scene.ms[0]&&!a&&!b&&fmt==28&&dst!=game_res);++guard_resolves;}
static void API gd_om(P p,U n,P const*rt,P ds){assert(p==preview_cache.guard_dc&&!ds&&(n==0||n==1));guard_bound=n?rt[0]:0;if(n)assert(guard_bound==game_rt[0]);}
static void API gd_raster(P p,P r){assert(p==preview_cache.guard_dc&&r==preview_cache.raster);}
static void API gd_vp(P p,U n,const void*v){const float*f=v;assert(p==preview_cache.guard_dc&&n==1&&f[2]==320&&f[3]==200);}
static void API gd_top(P p,U t){assert(p==preview_cache.guard_dc&&t==4);}
static void API gd_shader(P p,P s,P const*cls,U n){assert(p==preview_cache.guard_dc&&(s==preview_cache.vs||s==preview_cache.guard_ps)&&!cls&&!n);}
static void API gd_srv(P p,U start,U n,P const*views){assert(p==preview_cache.guard_dc&&!start&&n==2);for(U i=0;i<2;i++){guard_input[i]=views[i];if(views[i])assert(views[i]==preview_cache.guard_srv[i]&&((SObj*)views[i])->res==preview_cache.guard_tex[i]);}}
static void API gd_draw(P p,U n,U first){assert(p==preview_cache.guard_dc&&n==3&&!first&&guard_bound==game_rt[0]&&guard_input[0]&&guard_input[1]&&guard_copies==guard_draws+1&&guard_resolves==guard_draws+1);++guard_draws;}
static H API gd_finish(P p,int restore,P*out){assert(p==preview_cache.guard_dc&&!restore&&!guard_bound&&!guard_input[0]&&!guard_input[1]);++guard_finishes;if(guard_fail){*out=0;return FAIL;}guard_cmd=new_s(guardobjvt,4);*out=guard_cmd;return 0;}
static void API gd_exec(P p,P cmd,int restore){assert(p==&ctx&&cmd==guard_cmd&&restore==1&&bound[0]==game_rt[0]&&bound_ds==game_ds);++guard_execs;}
static void guard_mock_prepare(void){
 guardvt[2]=guardobjvt[2]=(P)s_release;guardvt[47]=(P)gd_copy;guardvt[57]=(P)gd_resolve;guardvt[33]=(P)gd_om;guardvt[43]=(P)gd_raster;guardvt[44]=(P)gd_vp;guardvt[24]=(P)gd_top;guardvt[9]=guardvt[11]=(P)gd_shader;guardvt[8]=(P)gd_srv;guardvt[13]=(P)gd_draw;guardvt[114]=(P)gd_finish;
 if(!preview_cache.vs)preview_cache.vs=new_s(guardobjvt,4);if(!preview_cache.raster)preview_cache.raster=new_s(guardobjvt,4);
 preview_cache.guard_ps=new_s(guardobjvt,4);preview_cache.guard_dc=new_s(guardvt,3);
 for(U i=0;i<2;i++){Tex t={320,200,1,1,28,{1,0},0,8,0,0};U vd[8]={28,4,0,1,0,0,0,0};assert(OK(s_tex(&dev,&t,0,&preview_cache.guard_tex[i])));assert(OK(s_view(&dev,preview_cache.guard_tex[i],(View*)vd,&preview_cache.guard_srv[i])));}
}
static void API unused_guard(P p){(void)p;}
static void guard_hooks(void){static const U slots[]={12,13,20,21,38,39,40,58};for(U i=0;i<ARR(slots);i++){U slot=slots[i];if(!ct[slot])ct[slot]=(P)unused_guard;install(&ctx,slot,slot==12?(P)draw_indexed:(P)draw,"mock preview hook");}}
