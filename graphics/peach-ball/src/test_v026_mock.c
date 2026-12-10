/* CPU mock tests for read-only mesh capture. No Windows/GPU claims. */
#define main previous_main
#include "test_mock.c"
#undef main
#include <limits.h>
typedef struct {P*vt;U refs,size;} MeshObj;
static P mesh_vt[11];
static MeshObj v0={mesh_vt,1,4096},v31={mesh_vt,1,8192},idx={mesh_vt,1,4096},lay={mesh_vt,1,0},mvs={mesh_vt,1,0},mps={mesh_vt,1,0};
static U vb_calls,ib_calls,topo_calls,desc_calls,layout_calls,shader_calls,actual_draws;
static U test_fmt=57,test_topo=4,test_iboff=8;static int null_ib,empty_vb;
static void add_mesh(P*out,MeshObj*o){*out=o;++o->refs;}
static U API mesh_release(P p){MeshObj*o=p;assert(o->refs>1);return --o->refs;}
static void API mesh_desc(P p,ModelBufferDesc*d){MeshObj*o=p;*d=(ModelBufferDesc){o->size,0,0,0,0,0};++desc_calls;}
static void API mesh_vbs(P c,U first,U n,P*out,U*str,U*off){assert(c==&cobj&&first==0&&n==32);++vb_calls;for(U i=0;i<n;i++){out[i]=0;str[i]=off[i]=0;}if(!empty_vb){add_mesh(&out[0],&v0);str[0]=32;off[0]=16;add_mesh(&out[31],&v31);str[31]=16;off[31]=32;}}
static void API mesh_ib(P c,P*out,U*fmt,U*off){assert(c==&cobj);++ib_calls;*out=0;if(!null_ib)add_mesh(out,&idx);*fmt=test_fmt;*off=test_iboff;}
static void API mesh_topo(P c,U*out){assert(c==&cobj);++topo_calls;*out=test_topo;}
static void API mesh_layout(P c,P*out){assert(c==&cobj);++layout_calls;add_mesh(out,&lay);}
static void API mesh_vs(P c,P*out,P*cls,U*n){assert(c==&cobj&&!cls&&!n);++shader_calls;add_mesh(out,&mvs);}
static void API mesh_ps(P c,P*out,P*cls,U*n){assert(c==&cobj&&!cls&&!n);++shader_calls;add_mesh(out,&mps);}
static void API mesh_original(P c,U a,U b,int base){assert(c==&cobj&&a==120&&b==4&&base==-2);++actual_draws;}
static void API mesh_original_nonindex(P c,U a,U b){assert(c==&cobj&&a==30&&b==2);++actual_draws;}
static void API mesh_original_inst(P c,U a,U b,U d,U e){assert(c==&cobj&&a==60&&b==3&&d==2&&e==1);++actual_draws;}
static void API mesh_original_indexinst(P c,U a,U b,U d,int e,U f){assert(c==&cobj&&a==60&&b==3&&d==2&&e==-3&&f==1);++actual_draws;}
static void init_mesh(void){mesh_vt[2]=(P)mesh_release;mesh_vt[10]=(P)mesh_desc;cv[74]=(P)mesh_ps;cv[76]=(P)mesh_vs;cv[78]=(P)mesh_layout;cv[79]=(P)mesh_vbs;cv[80]=(P)mesh_ib;cv[83]=(P)mesh_topo;main_ctx=&cobj;model_trace=1;frames_left=2;captures=1;frame_id=5;pass_id=2;pass_has_draw=1;copyw(logpath,L"C:\\trace.log",1024);model_trace_reset();}
static void draw_test(void){model_trace_draw(&cobj,1,120,4,-2,1,0,(P)0x1234);}
static void check_refs(void){assert(v0.refs==1&&v31.refs==1&&idx.refs==1&&lay.refs==1&&mvs.refs==1&&mps.refs==1);}
int main(int argc,char**argv){const char*arg=argc>1?argv[1]:"indexed";init_mesh();
 if(!strcmp(arg,"disabled")){model_trace=0;draw_test();model_trace_opaque(&cobj);assert(!model_records&&!model_opaque&&!vb_calls);}
 else if(!strcmp(arg,"outside")){frames_left=0;draw_test();model_trace_opaque(&cobj);assert(!model_records&&!model_opaque&&!vb_calls);}
 else if(!strcmp(arg,"other")){model_trace_draw(&deferred_obj,1,10,0,0,1,0,0);model_trace_opaque(&deferred_obj);assert(!model_records&&!model_opaque&&!vb_calls);}
 else if(!strcmp(arg,"missing")){cv[79]=0;draw_test();assert(!model_records&&model_unavailable==1&&!vb_calls);}
 else if(!strcmp(arg,"limit")){model_records=MODEL_TRACE_LIMIT;draw_test();assert(model_dropped==1&&!vb_calls);model_trace_summary();model_trace_reset();assert(!model_records&&!model_dropped);draw_test();assert(model_records==1&&vb_calls==1);}
 else if(!strcmp(arg,"opaque")){model_trace_opaque(&cobj);model_trace_opaque(&cobj);assert(model_opaque==2&&!model_records&&!vb_calls);}
 else if(!strcmp(arg,"nonindexed")){model_trace_draw(&cobj,0,120,4,0,1,0,(P)0x1234);assert(model_records==1&&!ib_calls&&desc_calls==2);}
 else if(!strcmp(arg,"empty")){empty_vb=null_ib=1;draw_test();assert(model_records==1&&vb_calls==1&&ib_calls==1&&!desc_calls);}
 else if(!strcmp(arg,"bad_range")){model_trace_draw(&cobj,1,UINT_MAX,UINT_MAX,INT_MIN,1,0,0);assert(model_records==1&&ib_calls==1);}
 else if(!strcmp(arg,"fmt32")){test_fmt=42;draw_test();assert(model_records==1&&ib_calls==1);}
 else if(!strcmp(arg,"wrappers")){hook_count=4;hooks[0]=(Hook){cv,12,(P)mesh_original,(P)draw_indexed};hooks[1]=(Hook){cv,13,(P)mesh_original_nonindex,(P)draw};hooks[2]=(Hook){cv,21,(P)mesh_original_inst,(P)draw_instanced};hooks[3]=(Hook){cv,20,(P)mesh_original_indexinst,(P)draw_indexed_instanced};draw_indexed(&cobj,120,4,-2);draw(&cobj,30,2);draw_instanced(&cobj,60,3,2,1);draw_indexed_instanced(&cobj,60,3,2,-3,1);assert(actual_draws==4&&model_records==4&&vb_calls==4&&ib_calls==2);}
 else if(!strcmp(arg,"indexed")){draw_test();assert(model_records==1&&vb_calls==1&&ib_calls==1&&topo_calls==1&&layout_calls==1&&shader_calls==2&&desc_calls==3);}
 else assert(0);
 check_refs();model_trace_summary();puts("PASS V026 read-only model trace and reference release (simulated)");return 0;}
