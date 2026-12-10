/* CPU COM mock of the V005 private scene path. Does not execute DirectX. */
#define main previous_mock_main
#include "test_mock.c"
#undef main

typedef struct {P*vt; U refs,kind;Tex t;P res;U fmt,dim;} SObj;
static P tv[11],vv[9],ct[115],dt[43];
static SObj pool[256],dev={dt,1,9,{0},0,0,0},ctx={ct,1,9,{0},0,0,0};
static U used,live,alloc_count,fail_at,draw_count,clear_count,resolve_count,copy_count,map_count,unmap_count,bind_count;
static P game_rt[4],game_ds,bound[8],bound_ds,game_res;
static int unsafe_state,fail_map;
static unsigned char origpixels[320*200*8],mspixels[320*200*8];
static SObj*new_s(P*vt,U kind){if(fail_at&&++alloc_count==fail_at)return 0;assert(used<ARR(pool));SObj*o=&pool[used++];*o=(SObj){0};o->vt=vt;o->refs=1;o->kind=kind;++live;return o;}
static U API s_add(P p){SObj*o=p;assert(o&&o->refs);return ++o->refs;}
static U API s_release(P p){SObj*o=p;assert(o&&o->refs);if(--o->refs==0){assert(o!=&dev&&o!=&ctx);--live;if(o->res)s_release(o->res);}return o->refs;}
static H API s_qi(P p,const Guid*g,P*out){assert(g->a==texture2d_iid.a);s_add(p);*out=p;return 0;}
static void API s_texdesc(P p,Tex*d){*d=((SObj*)p)->t;}
static void API s_viewdesc(P p,U*d){SObj*o=p;d[0]=o->fmt;d[1]=o->dim;}
static void API s_getres(P p,P*out){*out=((SObj*)p)->res;s_add(*out);}
static H API s_tex(P p,const Tex*t,const void*data,P*out){assert(p==&dev&&!data);SObj*o=new_s(tv,1);*out=o;if(!o)return FAIL;o->t=*t;return 0;}
static H API s_view(P p,P r,const View*v,P*out){assert(p==&dev&&r&&v);SObj*o=new_s(vv,2);*out=o;if(!o)return FAIL;o->res=r;s_add(r);o->fmt=v->Format;o->dim=v->ViewDimension;return 0;}
static void API s_getdev(P p,P*out){assert(p==&ctx);s_add(&dev);*out=&dev;}
static void API s_om(P p,U n,P const*rt,P ds){assert(p==&ctx&&(scene_profile_matches(n)||n==1||n==0));for(U i=0;i<8;i++)bound[i]=i<n?rt[i]:0;bound_ds=ds;++bind_count;}
static void API s_getom(P p,U n,P*rt,P*ds){assert(p==&ctx&&(n==4||n==8));for(U i=0;i<n;i++){rt[i]=bound[i];if(rt[i])s_add(rt[i]);}*ds=bound_ds;if(*ds)s_add(*ds);}
static void API s_getuav(P p,U n,P*rt,P*ds,U start,U count,P*out){assert(p==&ctx&&n==0&&!rt&&!ds&&start==scene.n&&count==8-scene.n);for(U i=0;i<count;i++)out[i]=0;}
static void API s_getso(P p,U n,P*out){assert(p==&ctx&&n==4);for(U i=0;i<n;i++)out[i]=0;if(unsafe_state){out[0]=game_res;s_add(game_res);}}
static void API s_getpred(P p,P*out,int*v){assert(p==&ctx);*out=0;*v=0;}
static void API s_gettopo(P p,U*out){assert(p==&ctx);*out=4;}
static void API s_cr(P p,P v,const float*c){assert(p==&ctx&&v&&c);SObj*o=((SObj*)v)->res;assert(o->t.SampleDesc.Count==scene_samples);++clear_count;}
static void API s_cd(P p,P v,U flags,float d,unsigned char st){assert(p==&ctx&&v&&flags==3&&d==1&&st==0);SObj*o=((SObj*)v)->res;assert(o->t.SampleDesc.Count==scene_samples);++clear_count;}
static void API s_draw(P p,U n,U first,int base){assert(p==&ctx&&n==3&&first==0&&base==0&&bound[0]&&bound_ds);for(U i=0;i<scene.n;i++)assert(((SObj*)((SObj*)bound[i])->res)->t.SampleDesc.Count==scene_samples);for(U i=scene.n;i<8;i++)assert(!bound[i]);assert(((SObj*)((SObj*)bound_ds)->res)->t.SampleDesc.Count==scene_samples);++draw_count;}
static void API s_resolve(P p,P dst,U a,P src,U b,U fmt){assert(p==&ctx&&!bound[0]&&!bound_ds&&!a&&!b&&(fmt==28||fmt==10)&&dst!=game_res&&src!=game_res);assert(((SObj*)dst)->t.SampleDesc.Count==1&&((SObj*)src)->t.SampleDesc.Count==scene_samples);++resolve_count;}
static void API s_copy(P p,P dst,P src){assert(p==&ctx&&!bound[0]&&dst!=game_res&&src&&((SObj*)dst)->t.Usage==3);++copy_count;}
static H API s_map(P p,P r,U sub,U mode,U flags,Mapped*m){assert(p==&ctx&&r&&sub==0&&mode==1&&flags==0);++map_count;if(fail_map&&map_count==2)return FAIL;m->data=(map_count%2)==1?origpixels:mspixels;m->row=320*(((SObj*)r)->t.Format==10?8:4);return 0;}
static void API s_unmap(P p,P r,U sub){assert(p==&ctx&&r&&!sub);++unmap_count;}
static void setup(void){tv[0]=(P)s_qi;tv[1]=vv[1]=dt[1]=(P)s_add;tv[2]=vv[2]=dt[2]=(P)s_release;tv[10]=(P)s_texdesc;vv[7]=(P)s_getres;vv[8]=(P)s_viewdesc;dt[5]=(P)s_tex;dt[9]=dt[10]=(P)s_view;ct[3]=(P)s_getdev;ct[12]=(P)s_draw;ct[33]=(P)s_om;ct[50]=(P)s_cr;ct[53]=(P)s_cd;ct[57]=(P)s_resolve;ct[47]=(P)s_copy;ct[14]=(P)s_map;ct[15]=(P)s_unmap;ct[83]=(P)s_gettopo;ct[86]=(P)s_getpred;ct[89]=(P)s_getom;ct[90]=(P)s_getuav;ct[93]=(P)s_getso;
 main_ctx=&ctx;frame_id=12;frames_left=2;scene_samples=2;scene_extra_targets=0;scene_seed_color=0;recover_hooks=0;logpath[0]='C';copyw(inipath,L"C:\\Games\\GkarielGraphics.ini",1024);
 for(U i=0;i<5;i++){Tex t={320,200,1,1,i==4?44:i==1?10:28,{1,0},0,i==4?0x48:0x28,0,0};P r=0,v=0;assert(s_tex(&dev,&t,0,&r)==0);U vd[8]={i==4?45:t.Format,i==4?3:4,0,0,0,0,0,0};assert(s_view(&dev,r,(View*)vd,&v)==0);if(i==4)game_ds=v;else game_rt[i]=v;if(i==0)game_res=r;s_release(r);}
 install(&ctx,33,(P)om,"OM");install(&ctx,50,(P)clear_rt,"ClearRT");install(&ctx,53,(P)clear_ds,"ClearDS");install(&ctx,57,(P)resolve,"Resolve");
 s_om(&ctx,4,game_rt,game_ds);mspixels[0]=64;}
#ifndef SCENE_TEST_MAIN
#define SCENE_TEST_MAIN main
#endif
int SCENE_TEST_MAIN(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";setup();U initial=live;float black[4]={0,0,0,1};if(strcmp(arg,"noclear")){scene_clear_color(&ctx,game_rt[0],black);scene_clear_depth(&ctx,game_ds,3,1,0);}if(!strcmp(arg,"dirty"))scene_clear_find(game_rt[0],0)->dirty=1;if(!strcmp(arg,"depthdirty"))scene_clear_find(game_ds,0)->dirty=1;if(!strcmp(arg,"seedcompilerfail")){scene_seed_color=1;scene_clear_find(game_rt[0],0)->dirty=1;}if(!strcmp(arg,"extra"))scene_extra_targets=1;if(!strcmp(arg,"allocfail"))fail_at=4;if(!strcmp(arg,"wrongfmt"))((SObj*)game_rt[1])->fmt=28;
 scene_begin(&ctx,4,game_rt,game_ds);
 if(!strcmp(arg,"noclear")||!strcmp(arg,"dirty")||!strcmp(arg,"depthdirty")||!strcmp(arg,"seedcompilerfail")||!strcmp(arg,"allocfail")||!strcmp(arg,"wrongfmt")){assert(!scene.active&&live==initial&&draw_count==0);goto end;}
 assert(scene.active&&live==initial+13&&clear_count==5);assert(scene_same(4,game_rt,game_ds));if(!strcmp(arg,"unsafe"))unsafe_state=1;if(!strcmp(arg,"mapfail"))fail_map=1;if(!strcmp(arg,"otherdraw"))scene_mark_draw(&ctx,0);
 scene_replay(&ctx,3,0,0);assert(bound[0]==game_rt[0]&&bound_ds==game_ds);
 scene_before_om(&ctx,0,0,0);assert(!scene.active&&live==initial);s_om(&ctx,4,game_rt,game_ds);
 if(!strcmp(arg,"unsafe")||!strcmp(arg,"otherdraw"))assert(!draw_count&&!resolve_count&&!scene_exported);else if(fail_map)assert(draw_count==1&&resolve_count==1&&copy_count==2&&map_count==2&&unmap_count==1&&!scene_exported);else if(scene_extra_targets)assert(draw_count==1&&resolve_count==4&&copy_count==8&&map_count==8&&unmap_count==8&&scene_exported);else assert(draw_count==1&&resolve_count==1&&copy_count==2&&map_count==2&&unmap_count==2&&scene_exported);
 end:{unsigned char h[2]={0,0x38};assert(scene_half_u8(h)==128);h[1]=0x3c;assert(scene_half_u8(h)==255);h[1]=0xbc;assert(scene_half_u8(h)==0);}for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(live==0&&dev.refs==1);puts("PASS V006 private geometry capture and cleanup (simulated)");return 0;}
