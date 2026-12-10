/* Portable simulated COM calls. This does not run DirectX or a Windows DLL. */
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "graphics.c"
static P dv[43],cv[115],sv[18],deferred_vt[115];
static P *deferred_obj=deferred_vt;
static U deferred_calls,immediate_calls,finish_calls,execute_calls,indirect_calls;
static P *dobj=dv,*cobj=cv,*sobj=sv;
static int disable_config,fail_load,fail_protect,fail_create,fail_resize;
static U capcalls,createcalls,texcalls,viewcalls,omcalls,resolvecalls,bufcalls,resizecalls;
static Tex td={1360,768,1,1,28,{1,0},0,0x28,0,0};
static Swap sd={{1360,768,60,1,28,0,0},{1,0},0x20,1,(P)0x123,1,0,0};
static P rvtab[9],rtab[11],pstab[3];
static P *robj=rtab,*rvobj=rvtab,*psobj=pstab;
static P r=&robj,rv=&rvobj,ps=&psobj;
static int refs,key_pressed,preview_pressed,post_pressed,fail_probe;
static U presentcalls,drawcalls,pscalls,srvcalls,clearcalls,probe_texcalls,probe_viewcalls;
static U API fake_release(P p){assert(p==r||p==rv||p==ps);assert(refs>0);return --refs;}
static H API fake_qi(P p,const Guid*i,P*out){assert(p==r&&i->a==texture2d_iid.a);++refs;*out=r;return 0;}
static void API fake_gettex(P p,Tex*d){assert(p==r);*d=td;}
static void API fake_getres(P p,P*out){assert(p==rv);++refs;*out=r;}
static void API fake_getview(P p,U*out){assert(p==rv);out[0]=28;out[1]=4;}
static void API fake_getsrv(P p,U start,U n,P*out){assert(p==&cobj&&n==16);for(U i=0;i<n;i++)out[i]=0;if(start==0){out[0]=rv;++refs;}}
static void API fake_getps(P p,P*out,P*c,U*n){assert(p==&cobj&&!c&&!n);*out=ps;++refs;}
static H API fake_present(P p,U sync,U flags){assert(p==&sobj&&sync==1&&flags==0);++presentcalls;return 0;}
static void API fake_setps(P p,P shader,P const*c,U n){assert(p==&cobj&&shader==ps&&!c&&!n);++pscalls;}
static void API fake_setsrv(P p,U start,U n,P const*v){assert(p==&cobj&&start==0&&n==1&&v[0]==rv);++srvcalls;}
static void API fake_draw(P p,U a,U b){assert((p==&cobj||p==&deferred_obj)&&a==3&&b==0);++drawcalls;}
static void API fake_new_draw(P p,U a,U b){assert(p==&cobj&&a==7&&b==2);++drawcalls;}
static void API fake_drawindexed(P p,U a,U b,int c){assert(p==&cobj&&a==3&&b==0&&c==0);++drawcalls;}
static void API fake_di(P p,U a,U b,U c,U d){assert(p==&cobj&&a==3&&b==1&&c==0&&d==0);++drawcalls;}
static void API fake_dii(P p,U a,U b,U c,int d,U e){assert(p==&cobj&&a==3&&b==1&&c==0&&d==0&&e==0);++drawcalls;}
static void API fake_crt(P p,P v,const float*c){assert(p==&cobj&&v==rv&&c[0]==1.0f);++clearcalls;}
static void API fake_cds(P p,P v,U flags,float depth,unsigned char stencil){assert(p==&cobj&&v==rv&&flags==3&&depth==1.0f&&stencil==0);++clearcalls;}
static H API fake_ps(P p,const void*c,SZ n,P link,P*out){assert(p==&dobj&&c&&n==4&&!link);*out=ps;return 0;}
static int mock_post_vk=0x76;
static U mock_post_polls;
short API GetAsyncKeyState(int key){assert(key>=0x70&&key<=0x7b);if(key!=0x77&&key!=0x78)++mock_post_polls;return (key==0x77?key_pressed:key==0x78?preview_pressed:(key==mock_post_vk&&post_pressed))?(short)0x8000:0;}
static H API fake_check(P s,U fmt,U count,U*q){assert(s==&dobj);assert(fmt&&count);*q=count==8?0:1;++capcalls;return 0;}
static H API fake_getdesc(P s,Swap*o){assert(s==&sobj);*o=sd;return 0;}
static H API fake_create(P a,U t,P m,U flags,const U*levels,U nl,U sdk,const Swap*desc,P*sw,P*d,U*fl,P*ctx){assert(a==0&&t==1&&m==0&&flags==0&&levels==0&&nl==0&&sdk==7&&desc==&sd);assert(desc->SampleDesc.Count==1);++createcalls;if(fail_create)return FAIL;*sw=&sobj;*d=&dobj;*fl=0xb000;*ctx=&cobj;return 0;}
static H API fake_dev(P a,U t,P m,U flags,const U*levels,U nl,U sdk,P*d,U*fl,P*ctx){P sw;return fake_create(a,t,m,flags,levels,nl,sdk,&sd,&sw,d,fl,ctx);}
static H API fake_tex(P s,const Tex*desc,const void*data,P*out){assert(s==&dobj&&data==0);if(desc!=&td){assert(desc->Width==16&&desc->Height==16&&desc->SampleDesc.Count>=2&&desc->MipLevels==1);++probe_texcalls;if(fail_probe&&probe_texcalls==1){*out=0;return FAIL;}++refs;*out=r;return 0;}assert(desc->SampleDesc.Count==1);++texcalls;*out=r;return 0;}
static H API fake_view(P s,P res,const View*desc,P*out){assert(s==&dobj&&res==r);if(desc){assert(desc->ViewDimension==5||desc->ViewDimension==6);++probe_viewcalls;if(fail_probe&&probe_viewcalls==1){*out=0;return FAIL;}++refs;*out=rv;return 0;}++viewcalls;*out=rv;return 0;}
static void API fake_om(P s,U n,P const*rt,P ds){assert(s==&cobj&&(n==1||n==4)&&rt[0]==rv&&ds==0);++omcalls;}
static void API fake_resolve(P s,P dst,U di,P src,U si,U fmt){assert(s==&cobj&&dst==r&&di==0&&src==r&&si==0&&fmt==28);++resolvecalls;}
static H API fake_buffer(P s,U idx,const void*iid,P*out){assert(s==&sobj&&idx==0&&iid==0);++bufcalls;*out=r;return 0;}
static H API fake_resize(P s,U n,U w,U h,U fmt,U flags){assert(s==&sobj&&n==1&&w==1360&&h==768&&fmt==28&&flags==0);++resizecalls;return fail_resize?FAIL:0;}
static H API fake_deferred(P p,U flags,P*out){assert(p==&dobj&&flags==0);++deferred_calls;*out=&deferred_obj;return 0;}
static void API fake_immediate(P p,P*out){assert(p==&dobj);++immediate_calls;*out=&cobj;}
static H API fake_finish(P p,int restore,P*out){assert(p==&deferred_obj&&restore==0);++finish_calls;*out=(P)0x505;return 0;}
static void API fake_execute(P p,P cmd,int restore){assert(p==&cobj&&cmd==(P)0x505&&restore==1);++execute_calls;}
static void API fake_auto(P p){assert(p==&cobj);++indirect_calls;}
static void API fake_indirect(P p,P b,U off){assert(p==&cobj&&b==(P)0x506&&off==4);++indirect_calls;}
static U copyw(W*d,const W*s,U n){U i=0;for(;s[i]&&i+1<n;i++)d[i]=s[i];d[i]=0;return i;}
U API GetSystemDirectoryW(W*d,U n){return copyw(d,L"C:\\Windows\\System32",n);}
U API GetModuleFileNameW(P p,W*d,U n){(void)p;return copyw(d,L"C:\\Games\\SK.exe",n);}
P API LoadLibraryW(const W*p){assert(p[0]=='C');return fail_load?0:(P)0x100;}
static P (*mock_extra_proc)(const char*);
P API GetProcAddress(P p,const char*n){assert(p==(P)0x100);if(!strcmp(n,"D3D11CreateDeviceAndSwapChain"))return (P)fake_create;if(!strcmp(n,"D3D11CreateDevice"))return(P)fake_dev;return mock_extra_proc?mock_extra_proc(n):0;}
int API DisableThreadLibraryCalls(P p){(void)p;return 1;}
int API InitOnceExecuteOnce(P*a,int(API*f)(P*,P,P*),P p,P*c){if(!*a){int x=f(a,p,c);if(x)*a=(P)1;return x;}return 1;}
void API AcquireSRWLockExclusive(P*p){(void)p;}void API ReleaseSRWLockExclusive(P*p){(void)p;}void API AcquireSRWLockShared(P*p){(void)p;}void API ReleaseSRWLockShared(P*p){(void)p;}
int API VirtualProtect(P p,SZ n,U prot,U*old){assert(p&&n==sizeof(P));*old=prot==0x40?2:0x40;return !fail_protect;}
P API CreateFileW(const W*p,U a,U b,P c,U d,U e,P f){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;assert(p[0]=='C');return(P)0x999;}
int API WriteFile(P p,const void*b,U n,U*out,P o){assert(p==(P)0x999&&!o);*out=(U)fwrite(b,1,n,stdout);return 1;}
int API CloseHandle(P p){assert(p==(P)0x999);return 1;}
U API GetCurrentProcessId(void){return 42;}static U mock_ticks=123;U API GetTickCount(void){return mock_ticks;}
U API GetPrivateProfileIntW(const W*a,const W*b,int d,const W*f){(void)a;(void)f;return (disable_config&&b[0]=='E')?0:d;}
int API GetModuleHandleExW(U flags,const W*addr,P*p){assert((flags==5||flags==6)&&addr);*p=flags==5?self:((P)addr==(P)fake_auto?(P)0x777:real);return 1;}
int main(int argc,char**argv){if(argc>1){disable_config=!strcmp(argv[1],"disabled");fail_load=!strcmp(argv[1],"loadfail");fail_protect=!strcmp(argv[1],"protectfail");fail_create=!strcmp(argv[1],"createfail");fail_probe=!strcmp(argv[1],"probefail");}
 rtab[0]=(P)fake_qi;rtab[2]=(P)fake_release;rtab[10]=(P)fake_gettex;rvtab[2]=(P)fake_release;rvtab[7]=(P)fake_getres;rvtab[8]=(P)fake_getview;pstab[2]=(P)fake_release;
 dv[15]=(P)fake_ps;cv[8]=(P)fake_setsrv;cv[9]=(P)fake_setps;cv[12]=(P)fake_drawindexed;cv[13]=(P)fake_draw;cv[20]=(P)fake_dii;cv[21]=(P)fake_di;cv[50]=(P)fake_crt;cv[53]=(P)fake_cds;cv[73]=(P)fake_getsrv;cv[74]=(P)fake_getps;sv[8]=(P)fake_present;
 dv[27]=(P)fake_deferred;dv[40]=(P)fake_immediate;cv[38]=(P)fake_auto;cv[39]=cv[40]=(P)fake_indirect;cv[58]=(P)fake_execute;cv[114]=(P)fake_finish;dv[5]=(P)fake_tex;dv[7]=dv[9]=dv[10]=(P)fake_view;dv[30]=(P)fake_check;cv[33]=(P)fake_om;cv[57]=(P)fake_resolve;sv[9]=(P)fake_buffer;sv[12]=(P)fake_getdesc;sv[13]=(P)fake_resize;
 memcpy(deferred_vt,cv,sizeof(cv));DllMain((P)0x200,1,0);P sw=0,d=0,ctx=0;U fl=0;H hr=D3D11CreateDeviceAndSwapChain(0,1,0,0,0,0,7,&sd,&sw,&d,&fl,&ctx);
 if(fail_load||fail_create){assert(hr==FAIL&&hook_count==0&&createcalls==(U)fail_create);puts("PASS failure path");return 0;}
 assert(hr==0&&sw==&sobj&&d==&dobj&&ctx==&cobj&&fl==0xb000&&createcalls==1);
 if(disable_config||fail_protect){assert(hook_count==0&&dv[5]==(P)fake_tex);assert(capcalls==(disable_config?0:63));puts("PASS disabled or protection failure");return 0;}
 assert(hook_count==25&&capcalls==63&&probe_texcalls==24&&probe_viewcalls==(fail_probe?46:48)&&refs==0);
 P tex=0,view=0,out=0;assert(((TexFn)dv[5])(d,&td,0,&tex)==0&&tex==r);assert(((ViewFn)dv[9])(d,tex,0,&view)==0&&view==rv);assert(((ViewFn)dv[7])(d,tex,0,&out)==0&&out==rv);assert(((ViewFn)dv[10])(d,tex,0,&out)==0);
 ((OMFn)cv[33])(ctx,1,&view,0);((OMFn)cv[33])(ctx,1,&view,0);((ResolveFn)cv[57])(ctx,r,0,r,0,28);assert(((BufferFn)sv[9])(sw,0,0,&out)==0&&out==r);assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0);
 assert(texcalls==1&&viewcalls==3&&omcalls==2&&resolvecalls==1&&bufcalls==1&&resizecalls==1&&seen_count==2);
 assert(D3D11CreateDevice(0,1,0,0,0,0,7,&d,&fl,&ctx)==0&&hook_count==25&&createcalls==2&&capcalls==126);
 assert(((TexFn)dv[5])(d,&td,0,&tex)==0&&texcalls==2);
 P shader=0;assert(((CreatePSFn)dv[15])(d,"DXBC",4,0,&shader)==0&&shader==ps);
 P rt4[]={rv,rv,rv,rv};((OMFn)cv[33])(ctx,4,rt4,0);assert(!pending_auto&&frames_left==0);auto_capture=1;((OMFn)cv[33])(ctx,4,rt4,0);assert(pending_auto&&frames_left==0);
 assert(((PresentFn)sv[8])(sw,1,0)==0&&frames_left==2&&captures==1);
 for(int k=0;k<2;k++){((OMFn)cv[33])(ctx,4,rt4,0);((SetPSFn)cv[9])(ctx,ps,0,0);((SetSRVFn)cv[8])(ctx,0,1,&view);float col[]={1,0,0,1};((ClearRTFn)cv[50])(ctx,rv,col);((ClearDSFn)cv[53])(ctx,rv,3,1.0f,0);((DrawFn)cv[13])(ctx,3,0);((DrawIndexedFn)cv[12])(ctx,3,0,0);((DrawInstancedFn)cv[21])(ctx,3,1,0,0);((DrawIndexedInstancedFn)cv[20])(ctx,3,1,0,0,0);assert(refs==0);assert(((PresentFn)sv[8])(sw,1,0)==0);}
 assert(frames_left==0&&captures==1&&presentcalls==3&&drawcalls==8&&pscalls==2&&srvcalls==2&&clearcalls==4);
 key_pressed=1;assert(((PresentFn)sv[8])(sw,1,0)==0&&captures==2&&frames_left==2);assert(((PresentFn)sv[8])(sw,1,0)==0);assert(((PresentFn)sv[8])(sw,1,0)==0);assert(frames_left==0&&captures==2);assert(((PresentFn)sv[8])(sw,1,0)==0&&captures==2);
 assert(refs==0);
 P imm=0,def=0,cmd=0;((ImmediateFn)dv[40])(d,&imm);assert(imm==ctx&&immediate_calls==1&&hook_count==25);
 assert(((DeferredFn)dv[27])(d,0,&def)==0&&def==&deferred_obj&&deferred_calls==1&&hook_count==40);
 assert(((DrawFn)deferred_vt[13])==draw);((DrawFn)deferred_vt[13])(def,3,0);assert(context_counts[1][C_DRAW]>0);
 assert(((FinishFn)deferred_vt[114])(def,0,&cmd)==0&&cmd==(P)0x505&&finish_calls==1);
 ((ExecuteFn)cv[58])(ctx,cmd,1);assert(execute_calls==1);
 ((DrawAutoFn)cv[38])(ctx);((IndirectFn)cv[39])(ctx,(P)0x506,4);((IndirectFn)cv[40])(ctx,(P)0x506,4);assert(indirect_calls==3);
 assert(context_counts[1][C_FINISH]==1&&context_counts[0][C_EXEC]==1);
 cv[13]=(P)fake_new_draw;cv[38]=(P)fake_auto;((OMFn)cv[33])(ctx,1,&view,0);
 assert(cv[13]==(P)draw&&original(ctx,13)==(P)fake_new_draw&&cv[38]==(P)fake_auto);
 ((DrawFn)cv[13])(ctx,7,2);assert(drawcalls==10);
 cv[13]=(P)fake_draw;((SetPSFn)cv[9])(ctx,ps,0,0);assert(cv[13]==(P)draw&&original(ctx,13)==(P)fake_draw);
 fail_protect=1;cv[13]=(P)fake_new_draw;((OMFn)cv[33])(ctx,1,&view,0);assert(cv[13]==(P)fake_new_draw&&original(ctx,13)==(P)fake_draw);fail_protect=0;
 recover_hooks=0;cv[13]=(P)fake_new_draw;((OMFn)cv[33])(ctx,1,&view,0);assert(cv[13]==(P)fake_new_draw);
 recover_hooks=1;recovery_capture_only=1;assert(frames_left==0);cv[13]=(P)fake_new_draw;((OMFn)cv[33])(ctx,1,&view,0);assert(cv[13]==(P)fake_new_draw);frames_left=1;refresh_context(ctx);assert(cv[13]==(P)draw&&original(ctx,13)==(P)fake_new_draw);frames_left=0;
 key_pressed=0;preview_enabled=1;preview_frames=3;scene_samples=2;preview_pressed=1;assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==3);assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==2);preview_pressed=0;assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==1);assert(((PresentFn)sv[8])(sw,1,0)==0&&!preview_left);
 preview_pressed=1;assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==3);preview_pressed=0;assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==2);preview_pressed=1;assert(((PresentFn)sv[8])(sw,1,0)==0&&!preview_left);preview_pressed=0;assert(((PresentFn)sv[8])(sw,1,0)==0);preview_pressed=1;assert(((PresentFn)sv[8])(sw,1,0)==0&&preview_left==3);assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_left);
 /* V008: test the real Present state machine, without pretending that the mock renders. */
 preview_pressed=0;key_pressed=0;((PresentFn)sv[8])(sw,1,0);preview_after_capture=1;captures=0;scene_exported=0;
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==2&&preview_queued==1&&!preview_left);
 key_pressed=0;scene_exported=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==1&&!preview_left);
 ((PresentFn)sv[8])(sw,1,0);assert(!frames_left&&preview_left==3&&!preview_queued);
 scene_preview_stop("mock F8 success");
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==2&&preview_queued==1&&!scene_exported);
 key_pressed=0;((PresentFn)sv[8])(sw,1,0);((PresentFn)sv[8])(sw,1,0);assert(!frames_left&&!preview_left&&!preview_queued);
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==2&&preview_queued==1);key_pressed=0;preview_pressed=1;
 ((PresentFn)sv[8])(sw,1,0);assert(frames_left==1&&!preview_queued);scene_exported=1;preview_pressed=0;
 ((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&!frames_left);
 preview_after_capture=0;key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==2&&!preview_queued);
 key_pressed=0;preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==1&&preview_queued==2);
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(!frames_left&&preview_left==3&&!preview_queued);scene_preview_stop("mock queued F9");
 assert(captures==4);preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(preview_left==3);scene_preview_stop("mock F9 after limit");
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);preview_enabled=0;preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 /* V009: verify 0 is unlimited, not a finite countdown. Test actual
    Present path, the F8 cap, F9 cancellation, resize and finite fallback. */
 preview_enabled=1;preview_frames=0;preview_pressed=0;key_pressed=0;((PresentFn)sv[8])(sw,1,0);
 preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(preview_left==PREVIEW_UNLIMITED);
 preview_pressed=0;for(U i=0;i<2500;i++){assert(((PresentFn)sv[8])(sw,1,0)==0);assert(preview_left==PREVIEW_UNLIMITED);}
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(captures==4&&preview_left==PREVIEW_UNLIMITED);
 key_pressed=0;preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(preview_left==PREVIEW_UNLIMITED);
 assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_left);
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);captures=0;preview_after_capture=1;
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(frames_left==2&&preview_queued==1&&!preview_left);
 key_pressed=0;scene_exported=1;((PresentFn)sv[8])(sw,1,0);((PresentFn)sv[8])(sw,1,0);assert(!frames_left&&preview_left==PREVIEW_UNLIMITED);
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&frames_left==2&&preview_queued==1);key_pressed=0;
 ((PresentFn)sv[8])(sw,1,0);((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&!frames_left&&!preview_queued);
 /* V016 one-shot automatic MSAA start; manual F9-off and resize win. */
 preview_auto_start=1;preview_auto_done=0;preview_pressed=0;key_pressed=0;preview_after_capture=0;
 ((PresentFn)sv[8])(sw,1,0);assert(preview_auto_done&&preview_left==PREVIEW_UNLIMITED);
 preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0);((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 /* V017 resume only an already enabled unlimited preview. */
 preview_resume_resize=preview_resume_capture=1;captures=0;preview_pressed=0;key_pressed=0;preview_after_capture=0;
 assert(preview_start("test resume"));assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_left&&preview_resize_pending);
 ((PresentFn)sv[8])(sw,1,0);assert(preview_left==PREVIEW_UNLIMITED&&!preview_resize_pending);
 key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&frames_left==2&&preview_queued==3);key_pressed=0;
 ((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&frames_left==1);((PresentFn)sv[8])(sw,1,0);assert(preview_left==PREVIEW_UNLIMITED&&!preview_queued&&!frames_left);
 assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&preview_resize_pending);preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&!preview_resize_pending);
 preview_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_resize_pending);((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 assert(preview_start("test failed resize"));fail_resize=1;assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==FAIL&&!preview_left&&!preview_resize_pending);fail_resize=0;((PresentFn)sv[8])(sw,1,0);assert(!preview_left);
 assert(preview_start("test capture cancel"));key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(preview_queued==3&&frames_left==2);key_pressed=0;preview_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!preview_queued&&frames_left==1);preview_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(!preview_left&&!frames_left);
 preview_frames=3;assert(preview_start("test bounded resize"));assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_left&&!preview_resize_pending);
 /* V023 real Present/Resize hook path, mocked COM. Other controls locked during A/B. */
 preview_frames=0;compare_hotkey=mock_post_vk=0x73;post_pressed=0;assert(preview_start("test compare"));
 post_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(compare_active&&!preview_left&&compare_resume_msaa);
 post_pressed=0;preview_pressed=1;key_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(compare_active&&!preview_left&&!frames_left);
 assert(((ResizeFn)sv[13])(sw,1,1360,768,28,0)==0&&!preview_resize_pending&&compare_active);
 preview_pressed=key_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(compare_active&&!preview_left);
 post_pressed=1;((PresentFn)sv[8])(sw,1,0);assert(!compare_active&&preview_left==PREVIEW_UNLIMITED);
 post_pressed=0;((PresentFn)sv[8])(sw,1,0);assert(preview_left==PREVIEW_UNLIMITED);scene_preview_stop("test");
 puts("PASS V009 unlimited 2500 presents, F9 toggle, resize, F8 after limit, F8 auto start and failed capture; prior bounded tests (simulated)");return 0;}
