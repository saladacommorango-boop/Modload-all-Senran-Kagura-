/* CPU-only COM simulation of the isolated GPU proof; no graphics hardware. */
#define main previous_mock_main
#include "test_mock.c"
#undef main

typedef struct { P*vt; U kind,refs; Tex desc; P resource; } Obj;
static Obj objs[24];static U created,live,step_draws,step_resolves,step_copies,step_maps,step_clears,step_execs,step_finishes,fail_at,invalid_data,unwritten_data,mismatch_data,sample_data;
static P resource_vt[11],view_vt[9],gpu_cv[115],gpu_dv[43],simple_vt[3];
static Obj dev={gpu_dv,0,1,{0},0},imm={gpu_cv,0,1,{0},0},vs={simple_vt,0,1,{0},0},fullvs={simple_vt,0,1,{0},0},psh={simple_vt,0,1,{0},0},dps={simple_vt,0,1,{0},0},rst={simple_vt,0,1,{0},0};
static P boundRT,boundDS,boundSRV,boundVS;static unsigned char colorbuf[4096];static float depthbuf[4096];
static Obj*newobj(P*vt,U kind){if(fail_at&&created+1==fail_at)return 0;assert(created<ARR(objs));Obj*o=&objs[created++];o->vt=vt;o->kind=kind;o->refs=1;++live;return o;}
static U API gpu_release(P p){Obj*o=p;assert(o->refs==1);o->refs=0;--live;return 0;}
static H API gpu_def(P p,U flags,P*out){assert(p==&dev&&!flags);*out=newobj(gpu_cv,1);return *out?0:FAIL;}
static H API gpu_tex(P p,const Tex*t,const void*data,P*out){assert(p==&dev&&!data&&t->Width==32&&t->Height==32&&t->ArraySize==1);Obj*o=newobj(resource_vt,2);if(!o){*out=0;return FAIL;}o->desc=*t;*out=o;return 0;}
static H API gpu_view(P p,P r,const View*v,P*out){assert(p==&dev&&r&&v);Obj*res=r;assert((res->desc.SampleDesc.Count>1&&(v->ViewDimension==5||v->ViewDimension==6))||(res->desc.SampleDesc.Count==1&&v->ViewDimension==4));Obj*o=newobj(view_vt,3);if(!o){*out=0;return FAIL;}o->resource=r;*out=o;return 0;}
static void API gpu_om(P c,U n,P const*rt,P ds){assert(c!=&imm&&n<=1);boundRT=n?rt[0]:0;boundDS=ds;}
static void API gpu_clear_rt(P c,P v,const float*color){assert(c!=&imm&&v==boundRT&&((color[0]==0&&color[3]==1)||(color[0]==-1&&color[3]==-1)));++step_clears;}
static void API gpu_clear_ds(P c,P v,U flags,float depth,unsigned char stencil){assert(c!=&imm&&v==boundDS&&flags==3&&depth==1&&stencil==0);++step_clears;}
static void API gpu_raster(P c,P r){assert(c!=&imm&&r==&rst);}
static void API gpu_viewports(P c,U n,const void*v){const float*f=v;assert(c!=&imm&&n==1&&f[2]==32&&f[3]==32);}
static void API gpu_top(P c,U t){assert(c!=&imm&&t==4);}
static void API gpu_shader(P c,P shader,P const*classes,U n){assert(c!=&imm&&!classes&&!n&&(shader==&vs||shader==&fullvs||shader==&psh||shader==&dps));if(shader==&vs||shader==&fullvs)boundVS=shader;}
static void API gpu_draw(P c,U n,U first){assert(c!=&imm&&n==3&&boundRT);if(step_draws==0){assert(first==0&&boundDS&&!boundSRV&&boundVS==&vs);}else{assert(first==0&&!boundDS&&boundSRV&&boundVS==&fullvs);}++step_draws;}
static void API gpu_resolve(P c,P dst,U a,P src,U b,U fmt){assert(c!=&imm&&!boundRT&&!boundDS&&!a&&!b&&fmt==28&&((Obj*)dst)->desc.SampleDesc.Count==1&&((Obj*)src)->desc.SampleDesc.Count>1);++step_resolves;}
static void API gpu_srv(P c,U slot,U n,P const*v){assert(c!=&imm&&!slot&&n==1);boundSRV=v[0];}
static void API gpu_copy(P c,P dst,P src){assert(c!=&imm&&!boundRT&&!boundDS&&!boundSRV&&((Obj*)dst)->desc.Usage==3&&((Obj*)src)->desc.SampleDesc.Count==1);++step_copies;}
static H API gpu_finish(P c,int restore,P*out){assert(c!=&imm&&restore==0&&step_draws==2&&step_clears==3&&step_copies==2&&step_resolves==1);*out=newobj(simple_vt,4);if(!*out)return FAIL;++step_finishes;return 0;}
static void API gpu_execute(P c,P cmd,int restore){assert(c==&imm&&cmd&&restore==1);++step_execs;}
static H API gpu_map(P c,P r,U sub,U type,U flags,Mapped*m){assert(c==&imm&&step_execs==1&&!sub&&type==1&&!flags);Obj*o=r;assert(o->desc.Usage==3&&o->desc.CPUAccessFlags==0x20000);m->data=o->desc.Format==28?(P)colorbuf:(P)depthbuf;m->row=o->desc.Format==28?128:512;++step_maps;return 0;}
static void API gpu_unmap(P c,P r,U sub){assert(c==&imm&&r&&!sub);}
int main(int argc,char**argv){if(argc>1){if(!strcmp(argv[1],"badpixels"))invalid_data=1;else if(!strcmp(argv[1],"unwritten"))unwritten_data=1;else if(!strcmp(argv[1],"mismatch"))mismatch_data=1;else if(!strcmp(argv[1],"samplecount"))sample_data=1;else if(!strcmp(argv[1],"failcreate"))fail_at=6;else if(!strcmp(argv[1],"failfinish"))fail_at=12;}
 logpath[0]='C';gpu_dv[27]=(P)gpu_def;gpu_dv[5]=(P)gpu_tex;gpu_dv[7]=gpu_dv[9]=gpu_dv[10]=(P)gpu_view;resource_vt[2]=view_vt[2]=gpu_cv[2]=simple_vt[2]=(P)gpu_release;
 gpu_cv[33]=(P)gpu_om;gpu_cv[50]=(P)gpu_clear_rt;gpu_cv[53]=(P)gpu_clear_ds;gpu_cv[43]=(P)gpu_raster;gpu_cv[44]=(P)gpu_viewports;gpu_cv[24]=(P)gpu_top;gpu_cv[9]=gpu_cv[11]=(P)gpu_shader;gpu_cv[13]=(P)gpu_draw;gpu_cv[57]=(P)gpu_resolve;gpu_cv[8]=(P)gpu_srv;gpu_cv[47]=(P)gpu_copy;gpu_cv[114]=(P)gpu_finish;gpu_cv[58]=(P)gpu_execute;gpu_cv[14]=(P)gpu_map;gpu_cv[15]=(P)gpu_unmap;
 for(U i=0;i<1024;i++){unsigned char value=i<500?0:i<900?255:128;colorbuf[i*4]=colorbuf[i*4+1]=colorbuf[i*4+2]=value;colorbuf[i*4+3]=255;depthbuf[i*4]=i<500?1.0f:0.25f;depthbuf[i*4+1]=(i>=500&&i<900)?0.25f:1.0f;depthbuf[i*4+2]=depthbuf[i*4];depthbuf[i*4+3]=4.0f;}
 if(invalid_data)colorbuf[2]=17;
 if(unwritten_data)for(U k=0;k<4;k++)depthbuf[k]=-1.0f;
 if(sample_data)depthbuf[3]=2.0f;
 if(mismatch_data){for(U k=0;k<4;k++){float tmp=depthbuf[k];depthbuf[k]=depthbuf[500*4+k];depthbuf[500*4+k]=tmp;}}
 gpu_sample(&dev,&imm,&vs,&fullvs,&psh,&dps,&rst,4);
 assert(live==0);
 if(!fail_at){assert(step_draws==2&&step_clears==3&&step_resolves==1&&step_copies==2&&step_maps==2&&step_execs==1&&step_finishes==1);}else assert(step_execs==0&&step_maps==0);
 puts("PASS isolated GPU probe call sequence and COM cleanup (simulated)");return 0;
}
