/* CPU mock: V021 hybrid SMAA and adaptive history command flow. */
#define POST_TEST_MAIN previous_post_main
#include "test_post_aa_mock.c"
static int temporal_fail;
static H API hybrid_compile(const void*src,SZ n,const char*label,const void*m,P inc,const char*entry,const char*profile,U a,U b,P*out,P*err){
 if(!strcmp(label,"temporal_adaptive")){assert(strstr(src,"sigma")&&strstr(src,"confidence")&&strstr(src,"c.a"));if(temporal_fail){*out=*err=0;return FAIL;}}
 return pp_compile(src,n,label,m,inc,entry,profile,a,b,out,err);
}
static void API hybrid_draw(P p,U n,U first){
 if(draws==0)assert(active_ps==aa.ps[0]&&out_rt==aa.edge.rtv&&inputs[0]==aa.src.srv);
 else if(draws==1)assert(active_ps==aa.ps[1]&&out_rt==aa.weight.rtv&&inputs[0]==aa.edge.srv&&inputs[1]==aa.area.srv&&inputs[2]==aa.search.srv);
 else if(draws==2)assert(active_ps==aa.ps[2]&&out_rt==(expected_draws==4?aa.spatial.rtv:aa.out.rtv)&&inputs[0]==aa.src.srv&&inputs[1]==aa.weight.srv);
 else if(draws==3)assert(active_ps==aa.ps[3]&&out_rt==aa.out.rtv&&inputs[0]==aa.spatial.srv&&inputs[1]==aa.history.srv&&!inputs[2]);
 else assert(0);
 pp_draw(p,n,first);
}
static void frame(U d){U count=executions;prep_frame(d,3,2);post_process(&sw,&ctx);assert(!post_fault&&executions==count+1&&aa.history_valid&&draws==d);}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"normal";setup_post();frames_left=0;U initial=live;Tex td=((SObj*)game_res)->t;post_mode=4;smaa_quality=3;
 if(!strcmp(arg,"missing"))missing=1;
 if(!strcmp(arg,"compilefail"))temporal_fail=1;
 if(!strcmp(arg,"allocfail"))fail_at=23;
 int ok=aa_prepare(&dev,&td,4,hybrid_compile);
 if(missing||temporal_fail||fail_at){assert(!ok&&!aa.dc&&!aa.history_valid&&live==initial&&!executions);goto end;}
 assert(ok&&compiles==5&&aa.ps[3]&&aa.spatial.tex&&aa.history.tex);U n=live;pv[13]=(P)hybrid_draw;
 hud_kind=2;post_frames=1;assert(!strcmp(hud_text(),"SMAA TEMPORAL ON"));post_frames=0;
 if(!strcmp(arg,"finishfail")){fail_finish=1;prep_frame(3,3,2);post_process(&sw,&ctx);assert(post_fault&&!aa.dc&&!executions&&!submitted_writes&&live==initial);goto end;}
 mock_ticks=~0u-10;frame(3);mock_ticks+=17;frame(4);assert(live==n&&aa.history_resets==0);
 if(!strcmp(arg,"gap")){mock_ticks+=101;frame(3);assert(aa.history_resets==1);mock_ticks+=16;frame(4);}
 if(!strcmp(arg,"msaa")){preview_left=PREVIEW_UNLIMITED;mock_ticks+=16;frame(3);preview_last_applied_frame=frame_id;mock_ticks+=16;frame(3);assert(aa.history_resets==1);++frame_id;mock_ticks+=16;frame(3);assert(aa.history_resets==2);}
 if(!strcmp(arg,"capture")){frames_left=2;mock_ticks+=16;frame(3);assert(aa.history_resets==1);frames_left=0;mock_ticks+=16;frame(3);assert(aa.history_resets==2);}
 assert(live==n&&compiles==5);post_set_mode(0);assert(!aa.dc&&!aa.ps[3]&&!aa.history_valid&&live==initial);
 end:post_clear();assert(live==initial&&dev.refs==1);for(U i=0;i<4;i++)s_release(game_rt[i]);s_release(game_ds);assert(!live);puts("PASS V021 hybrid SMAA and adaptive history (simulated)");return 0;}
