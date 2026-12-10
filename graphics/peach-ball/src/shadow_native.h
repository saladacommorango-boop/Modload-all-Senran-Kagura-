/* V024: opt-in, exact-build CVariantShadowRender -> CShadowVsm resolution.
   No disk patch, no global texture/viewport override. The engine owns dimensions.
   This is an experimental native size request, NOT a new filtering algorithm. */
typedef void(API*ShadowSizeFn)(P,U,U);
static ShadowSizeFn shadow_original;
static P shadow_return_address;
static U shadow_requested;
static int shadow_installed;
static U valid_shadow_size(U v){return v==5120||v==6144||v==8192?v:0;}
static U shadow_size_for(P caller,U w,U h){return shadow_installed&&shadow_requested&&caller==shadow_return_address&&w==4096&&h==4096?shadow_requested:0;}
static void shadow_forward(P obj,U w,U h,P caller){
 U size=shadow_size_for(caller,w,h);
 if(size){Line l;start(&l,"SHADOW_VSM_REQUEST");num(&l," original=",w);num(&l," requested=",size);add(&l," path=CVariantShadowRender/CShadowVsm");write_line(&l);w=h=size;}
 if(shadow_original)shadow_original(obj,w,h);
}
static void API shadow_hook(P obj,U w,U h){shadow_forward(obj,w,h,__builtin_return_address(0));}
/* Called before publishing our pointer. Never replace an unexpected hook. */
static int shadow_install_slot(P*slot,P expected,P caller,U requested){
 if(!slot||!expected||!caller||!valid_shadow_size(requested)||shadow_installed||__atomic_load_n(slot,__ATOMIC_ACQUIRE)!=expected)return 0;
 U old=0;if(!VirtualProtect(slot,sizeof(P),4,&old))return 0;
 shadow_original=(ShadowSizeFn)expected;shadow_return_address=caller;shadow_requested=requested;shadow_installed=1;
 P compare=expected;int ok=__atomic_compare_exchange_n(slot,&compare,(P)shadow_hook,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
 if(!ok){shadow_installed=0;shadow_original=0;shadow_return_address=0;shadow_requested=0;}
 U unused=0;if(!VirtualProtect(slot,sizeof(P),old,&unused))message("SHADOW_WARNING page protection restore failed");
 return ok;
}
/* Test both observed VSM resource formats at the same time, then release.
   This tests allocation now, not available memory during the actual scene. */
static int shadow_preflight(P d,U size){
 if(!d||!valid_shadow_size(size))return 0;
 TexFn f=(TexFn)original(d,5);if(!f)f=(TexFn)(*(P**)d)[5];if(!f)return 0;
 Tex desc={size,size,1,1,15,{1,0},0,0x28,0,0};P color=0,depth=0;
 H a=f(d,&desc,0,&color),b=FAIL;
 if(OK(a)&&color){desc.Format=44;desc.BindFlags=0x48;b=f(d,&desc,0,&depth);}
 int ok=OK(a)&&color&&OK(b)&&depth;release_ref(depth);release_ref(color);
 Line l;start(&l,"SHADOW_PREFLIGHT");num(&l," size=",size);hx(&l," colorHR=",(U)a);hx(&l," depthHR=",(U)b);num(&l," passed=",ok);write_line(&l);return ok;
}
#ifdef _WIN32
/* Exact supplied PE file; FNV-1a 64 and length, plus mapped code signatures
   and original relocated vtable entry. This is build identification, not crypto. */
IMP P API GetModuleHandleW(const W*);
static int shadow_file_matches(void){
 W path[1024];U n=GetModuleFileNameW(0,path,ARR(path));if(!n||n>=ARR(path))return 0;
 P f=CreateFileW(path,0x80000000,1,0,3,0x80,0);if(f==(P)(U64)-1)return 0;
 static unsigned char buf[16384];U total=0,got=0;U64 h=0xcbf29ce484222325ULL;int ok=1;
 do{got=0;if(!ReadFile(f,buf,sizeof(buf),&got,0)||got>sizeof(buf)||got>5171200u-total){ok=0;break;}for(U i=0;i<got;i++)h=(h^buf[i])*0x100000001b3ULL;total+=got;}while(got);
 CloseHandle(f);return ok&&total==5171200u&&h==0xc4e4c172a1955b20ULL;
}
static int shadow_bytes(const unsigned char*p,const unsigned char*q,U n){for(U i=0;i<n;i++)if(p[i]!=q[i])return 0;return 1;}
static void shadow_try_install(P d){
 static int tried; if(!native_shadow_size||tried||!d)return;tried=1;
 if(!shadow_file_matches()){message("SHADOW_REFUSED unknown executable build");return;}
 unsigned char*base=(unsigned char*)GetModuleHandleW(0);if(!base){message("SHADOW_REFUSED missing module");return;}
 /* File exact-match above. The original image has e_lfanew=0x148 and
    SizeOfImage=0x12cc000. Reject mismatched loaded headers or other patches. */
 static const unsigned char sig[]={0x48,0x8b,0x07,0xba,0x00,0x10,0x00,0x00,0x44,0x8b,0xc2,0x48,0x8b,0xcf,0xff,0x50,0x08};
 static const unsigned char method[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x20,0x48,0x8b,0x41,0x08,0x48,0x8b,0xe9,0x48,0x83,0xc1,0x08,0x41,0x8b,0xd8,0x8b,0xfa,0xff,0x50,0x08,0x48};
 if(base[0]!='M'||base[1]!='Z'||*(const U*)(base+60)!=0x148||*(const U*)(base+0x148)!=0x4550||*(const U*)(base+0x148+24+56)!=0x12cc000||!shadow_bytes(base+0xebc85,sig,ARR(sig))||!shadow_bytes(base+0x2747a0,method,ARR(method))){message("SHADOW_REFUSED loaded image mismatch");return;}
 P*slot=(P*)(base+0x429a98);P expected=base+0x2747a0;
 if(__atomic_load_n(slot,__ATOMIC_ACQUIRE)!=expected){message("SHADOW_REFUSED native vtable already changed");return;}
 if(!shadow_preflight(d,native_shadow_size)){message("SHADOW_REFUSED preflight failed");return;}
 if(!shadow_install_slot(slot,expected,base+0xebc96,native_shadow_size)){message("SHADOW_REFUSED vtable installation failed");return;}
 message("SHADOW_VSM_HOOK_READY request only; verify TEX_TARGET in game");
}
#else
/* The portable mock suite tests dispatch, slot ownership and allocation,
   not loading a PE image into a Windows process. */
static void shadow_try_install(P d){(void)d;}
#endif
