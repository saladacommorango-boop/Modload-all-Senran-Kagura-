/* Shinovi ModLoad - experimental local resource redirector.
 * Hooks only the main executable's import table, and only read operations
 * under validated Shinovi resource paths in the game root. Original system dinput8 remains in System32.
 * No process injection, remote access, executable patches on disk or DRM hooks.
 * Build with clang-cl/lld-link, no CRT required. */
#include <stdint.h>
#include <stddef.h>
typedef void *HANDLE; typedef void *HMODULE; typedef void *FARPROC;
typedef unsigned long DWORD; typedef int BOOL; typedef unsigned int UINT;
typedef unsigned short WCHAR; typedef long HRESULT; typedef const WCHAR *LPCWSTR;
#define WIN __stdcall
#define API __declspec(dllimport)
#define MAXP 2048
#define BAD_ATTR 0xffffffffUL
#define DIR_ATTR 0x10UL
#define READONLY_ACCESS 0x80000000UL
#define OPEN_EXISTING 3
#define CP_ACP 0
#define WC_NO_BEST_FIT_CHARS 0x400
#define TRUE 1
#define FALSE 0
#define DLL_PROCESS_ATTACH 1
API HMODULE WIN GetModuleHandleW(LPCWSTR);
API DWORD WIN GetModuleFileNameW(HMODULE,WCHAR*,DWORD);
API DWORD WIN GetSystemDirectoryW(WCHAR*,UINT);
API HMODULE WIN LoadLibraryW(LPCWSTR);
API FARPROC WIN GetProcAddress(HMODULE,const char*);
API BOOL WIN VirtualProtect(void*,size_t,DWORD,DWORD*);
API DWORD WIN GetFullPathNameW(LPCWSTR,DWORD,WCHAR*,WCHAR**);
API int WIN CompareStringOrdinal(LPCWSTR,int,LPCWSTR,int,BOOL);
API int WIN MultiByteToWideChar(UINT,DWORD,const char*,int,WCHAR*,int);
API UINT WIN GetACP(void);
API int WIN WideCharToMultiByte(UINT,DWORD,LPCWSTR,int,char*,int,const char*,BOOL*);
API DWORD WIN GetFileAttributesW(LPCWSTR);
API DWORD WIN GetFileAttributesA(const char*);
API HANDLE WIN CreateFileW(LPCWSTR,DWORD,DWORD,void*,DWORD,DWORD,HANDLE);
API HANDLE WIN CreateFileA(const char*,DWORD,DWORD,void*,DWORD,DWORD,HANDLE);
API BOOL WIN WriteFile(HANDLE,const void*,DWORD,DWORD*,void*);
API BOOL WIN CloseHandle(HANDLE);
API void WIN OutputDebugStringA(const char*);
API DWORD WIN GetLastError(void);
API void WIN SetLastError(DWORD);
API BOOL WIN DisableThreadLibraryCalls(HMODULE);
API BOOL WIN InitOnceExecuteOnce(void*,BOOL (WIN *)(void*,void*,void**),void*,void**);
typedef struct {DWORD cb; WCHAR *reserved,*desktop,*title; DWORD x,y,xsize,ysize,xchars,ychars,fill,flags; unsigned short show,reserved2; unsigned char *reservedptr; HANDLE in,out,err;} STARTUPINFOW;
typedef struct {HANDLE process,thread; DWORD pid,tid;} PROCESS_INFORMATION;
API BOOL WIN CreateProcessW(LPCWSTR,WCHAR*,void*,void*,BOOL,DWORD,void*,LPCWSTR,STARTUPINFOW*,PROCESS_INFORMATION*);
API DWORD WIN WaitForSingleObject(HANDLE,DWORD);
API BOOL WIN GetExitCodeProcess(HANDLE,DWORD*);
static WCHAR root[MAXP], cache[MAXP], marker[MAXP], logpath[MAXP];
static int rootn, cachen, active;

static void* volatile reloc_anchor = root;
static void* once;
static void* cache_once;
static int cache_ok;
static void patch_save_labels(void);
static HMODULE real;
static HANDLE (WIN *oldCW)(LPCWSTR,DWORD,DWORD,void*,DWORD,DWORD,HANDLE);
static HANDLE (WIN *oldCA)(const char*,DWORD,DWORD,void*,DWORD,DWORD,HANDLE);
static DWORD (WIN *oldAW)(LPCWSTR);
static DWORD (WIN *oldAA)(const char*);
static unsigned int nchar(const char*s){unsigned int n=0;while(s&&s[n])n++;return n;}
static int nw(const WCHAR*s){int n=0;while(s&&s[n])n++;return n;}
static int eq(const char*a,const char*b){while(*a&&*a==*b){a++;b++;}return *a==*b;}
static int add(WCHAR*d,int pos,const WCHAR*s){int i=0;while(s[i]&&pos<MAXP-1)d[pos++]=s[i++];d[pos]=0;return s[i]?0:pos;}
static void logmsg(const char*s){DWORD n=0;OutputDebugStringA(s);if(!logpath[0])return;HANDLE h=CreateFileW(logpath,4,7,0,4,0,0);if(h!=(HANDLE)(intptr_t)-1){WriteFile(h,s,nchar(s),&n,0);CloseHandle(h);}}
static void hit(LPCWSTR p){char buf[MAXP*3];int n=WideCharToMultiByte(65001,0,p,-1,buf,sizeof(buf)-3,0,0);if(n>0){buf[n-1]='\r';buf[n]='\n';buf[n+1]=0;logmsg(buf);}}
/* Rebuild automatically once per process, outside DllMain. No shell or Python. */
static BOOL WIN prepare_once(void*a,void*b,void**c){
 (void)a;(void)b;(void)c; WCHAR helper[MAXP],cmd[MAXP*2];
 for(int i=0;i<rootn;i++)helper[i]=root[i];
 if(!add(helper,rootn,L"modload\\shinovi_prepare.exe")){logmsg("[SV] helper path too long.\r\n");return TRUE;}
 int k=0;cmd[k++]='"';for(int i=0;helper[i];i++)cmd[k++]=helper[i];cmd[k++]='"';cmd[k++]=' ';cmd[k++]='"';
 for(int i=0;i<rootn-1;i++)cmd[k++]=root[i];cmd[k++]='"';cmd[k]=0;
 STARTUPINFOW si;PROCESS_INFORMATION pi; unsigned char*ptr=(unsigned char*)&si;for(unsigned int i=0;i<sizeof(si);i++)ptr[i]=0;ptr=(unsigned char*)&pi;for(unsigned int i=0;i<sizeof(pi);i++)ptr[i]=0;si.cb=sizeof(si);
 logmsg("[SV] preparing mods automatically.\r\n");
 if(!CreateProcessW(helper,cmd,0,0,FALSE,0x08000000UL,0,root,&si,&pi)){logmsg("[SV] helper launch failed; originals only.\r\n");return TRUE;}
 CloseHandle(pi.thread);DWORD wait=WaitForSingleObject(pi.process,0xffffffffUL),exit=1;BOOL ok=GetExitCodeProcess(pi.process,&exit);CloseHandle(pi.process);
 DWORD attrs=GetFileAttributesW(marker);if(wait==0&&ok&&exit==0&&attrs!=BAD_ATTR&&!(attrs&DIR_ATTR)){cache_ok=1;logmsg("[SV] cache ready.\r\n");patch_save_labels();}else logmsg("[SV] preparation failed; originals only. See preparacao_sv_v001.log.\r\n");
 return TRUE;
}
/* Exact game-root relative paths. Never hook executables, DLLs, saves, or Steam. */
static int prefix(const WCHAR *p,const WCHAR *q){int n=nw(q);return nw(p)>n&&CompareStringOrdinal(p,n,q,n,TRUE)==2;}
static int resource_rel(const WCHAR *p){
 const WCHAR *blocked[]={L"modload\\",L"cache\\",L"logs\\",L"save\\",L"saves\\",L"savedata\\",L"save_data\\",L"userdata\\",L"steam\\",L"steamapps\\",L"steamworks\\",L"system\\",L"config\\",L"configs\\",L"settings\\",L"backup\\",L"backups\\",L"mods\\",L"plugins\\",L"tools\\",L"_commonredist\\",L".git\\"};
 const WCHAR *exts[]={L".cat",L".gxt",L".dds",L".bin",L".cuf",L".lds",L".dat",L".txt",L".csv",L".acb",L".awb",L".acf",L".out",L".cpk",L".wav",L".ogg",L".adx",L".hca",L".usm",L".mp4",L".png",L".tga",L".jpg",L".jpeg",L".bmp",L".xml",L".json",L".fnt",L".fx",L".hlsl",L".mdl",L".anm",L".mot",L".mesh"};
 int slash=0;for(unsigned i=0;i<sizeof(blocked)/sizeof(blocked[0]);i++)if(prefix(p,blocked[i]))return 0;
 if(prefix(p,L"font_unicode2\\")&&!prefix(p,L"font_unicode2\\en\\")&&!prefix(p,L"font_unicode2\\jp\\"))return 0;
 const WCHAR *dot=0;for(const WCHAR *q=p;*q;q++){if(*q=='.')dot=q;else if(*q=='\\'){dot=0;slash=1;}else if(*q==':'||*q=='*'||*q=='?')return 0;}
 if(!dot)return 0;int cpk=CompareStringOrdinal(dot,-1,L".cpk",-1,TRUE)==2;
 if(!slash&&!cpk)return 0;if(prefix(p,L"cpk\\")&&!cpk)return 0;
 for(unsigned i=0;i<sizeof(exts)/sizeof(exts[0]);i++)if(CompareStringOrdinal(dot,-1,exts[i],-1,TRUE)==2)return 1;return 0;
}
static int redirect(LPCWSTR p,WCHAR*out){
 if(!active||!p||!p[0])return 0;
 WCHAR full[MAXP];DWORD n=GetFullPathNameW(p,MAXP,full,0);if(!n||n>=MAXP||n<=(DWORD)rootn)return 0;
 for(DWORD i=0;i<n;i++)if(full[i]=='/')full[i]='\\';
 if(CompareStringOrdinal(full,rootn,root,rootn,TRUE)!=2)return 0;
 const WCHAR *rel=full+rootn;
 if(!resource_rel(rel))return 0;
 logmsg("[SV] REQUEST: ");hit(full);
 if(!InitOnceExecuteOnce(&cache_once,prepare_once,0,0)||!cache_ok)return 0;
 for(int i=0;i<cachen;i++)out[i]=cache[i];if(!add(out,cachen,rel))return 0;
 DWORD a=GetFileAttributesW(out);if(a==BAD_ATTR||(a&DIR_ATTR))return 0;
 return 1;
}
static int redirectA(const char*p,char*out,WCHAR*wout){
 (void)out; WCHAR w[MAXP]; if(!p||!MultiByteToWideChar(CP_ACP,0,p,-1,w,MAXP))return 0;
 return redirect(w,wout);
}
static int read_access(DWORD access,DWORD disp,DWORD flags){return !(access&~(READONLY_ACCESS|0x20000000UL|0x00100000UL|0x00020000UL|0x00000089UL))&&disp==OPEN_EXISTING&&!(flags&0x04000000UL);}
static HANDLE WIN hookCW(LPCWSTR p,DWORD a,DWORD s,void*sa,DWORD d,DWORD f,HANDLE t){WCHAR w[MAXP];DWORD e=GetLastError();if(read_access(a,d,f)&&redirect(p,w)){logmsg("[SV] REDIRECT W: ");hit(w);SetLastError(e);HANDLE h=oldCW(w,a,s,sa,d,f,t);if(h!=(HANDLE)(intptr_t)-1)return h;logmsg("[SV] cache open failed; original fallback.\r\n");SetLastError(e);return oldCW(p,a,s,sa,d,f,t);}SetLastError(e);return oldCW(p,a,s,sa,d,f,t);}
static HANDLE WIN hookCA(const char*p,DWORD a,DWORD s,void*sa,DWORD d,DWORD f,HANDLE t){WCHAR w[MAXP];char b[MAXP*3];DWORD e=GetLastError();if(read_access(a,d,f)&&redirectA(p,b,w)){logmsg("[SV] REDIRECT A: ");hit(w);SetLastError(e);HANDLE h=CreateFileW(w,a,s,sa,d,f,t);if(h!=(HANDLE)(intptr_t)-1)return h;logmsg("[SV] cache open failed; original fallback.\r\n");SetLastError(e);return oldCA(p,a,s,sa,d,f,t);}SetLastError(e);return oldCA(p,a,s,sa,d,f,t);}
static DWORD WIN hookAW(LPCWSTR p){WCHAR w[MAXP];DWORD e=GetLastError();if(redirect(p,w)){SetLastError(e);return oldAW(w);}SetLastError(e);return oldAW(p);}
static DWORD WIN hookAA(const char*p){WCHAR w[MAXP];char b[MAXP*3];DWORD e=GetLastError();if(redirectA(p,b,w)){SetLastError(e);return GetFileAttributesW(w);}SetLastError(e);return oldAA(p);}
static int install_hook(void**slot,void*hook,void**orig){DWORD prot,tmp;if(*orig&&*orig!=*slot)return 0;if(*slot==hook)return 0;if(!VirtualProtect(slot,sizeof(void*),4,&prot))return 0;*orig=*slot;*slot=hook;VirtualProtect(slot,sizeof(void*),prot,&tmp);return 1;}
static unsigned int u32(const unsigned char*p){return *(const uint32_t*)p;}
static unsigned short u16(const unsigned char*p){return *(const uint16_t*)p;}
/* V002: edit only fixed, verified display literals in the running game's .rdata.
 * No changes to instructions, imports beyond existing V001 resource hooks, or on-disk EXE.
 * The NONE candidate is optional because its save-screen use is not yet confirmed.
 */
static int bytes_equal(const unsigned char*p,const unsigned char*q,unsigned int n){for(unsigned int i=0;i<n;i++)if(p[i]!=q[i])return 0;return 1;}
static int patch_literal(unsigned char*base,unsigned int rva,const unsigned char*old,const unsigned char*replacement,unsigned int n){
 unsigned char*p=base+rva;DWORD prot,tmp;
 if(bytes_equal(p,replacement,n))return 1;
 if(!bytes_equal(p,old,n))return 0;
 if(!VirtualProtect(p,n,4,&prot))return 0;
 for(unsigned int i=0;i<n;i++)p[i]=replacement[i];
 if(!VirtualProtect(p,n,prot,&tmp)){logmsg("[SV] WARNING: could not restore page protection.\r\n");return 0;}
 return bytes_equal(p,replacement,n);
}
static void patch_save_labels(void){
 WCHAR p[MAXP];for(int i=0;i<cachen;i++)p[i]=cache[i];
 if(!add(p,cachen,L"script\\cmn\\tutorial.cat")||GetFileAttributesW(p)==BAD_ATTR)return;
 unsigned char*b=(unsigned char*)GetModuleHandleW(0);if(!b||u16(b)!=0x5a4d)return;
 unsigned int pe=u32(b+0x3c);if(pe>0x1000||u32(b+pe)!=0x4550||u16(b+pe+4)!=0x14c)return;
 unsigned char*opt=b+pe+24;
 /* Retail PE32 original examined: require the exact PE metadata and local contexts. */
 if(u32(b+pe+8)!=0x62f1e22eU||u16(opt)!=0x10b||u32(opt+56)!=0x00e63000U){logmsg("[SV] save labels skipped: unsupported EXE metadata.\r\n");return;}
 const unsigned int file_rva=0x398390U,none_rva=0x395e18U;
 const unsigned char prev_file[]={ 'f','o','n','t','0','0',0,0 };
 const unsigned char next_file[]={ 'f','o','n','t','_','%','0','2','d',0,0,0 };
 const unsigned char old_file[]={ 'F','I','L','E',' ','%','0','2','d',0,0,0 };
 const unsigned char new_file[]={ 'A','R','Q','.',' ','%','0','2','d',0,0,0 };
 if(bytes_equal(b+file_rva-8,prev_file,sizeof(prev_file))&&bytes_equal(b+file_rva+12,next_file,sizeof(next_file))&&patch_literal(b,file_rva,old_file,new_file,sizeof(old_file)))logmsg("[SV] label FILE -> ARQ. applied in memory.\r\n");
 else logmsg("[SV] label FILE skipped: signature/protection mismatch.\r\n");
 for(int i=0;i<rootn;i++)p[i]=root[i];
 if(!add(p,rootn,L"modload\\TESTAR_NONE_SV.txt")||GetFileAttributesW(p)==BAD_ATTR){logmsg("[SV] experimental NONE label disabled.\r\n");return;}
 const unsigned char prev_none[]={ 'c','f','u','i','_','s','l','_','o','n',0,0 };
 const unsigned char next_none[]={ 'c','f','u','i','_','s','l','_','e','n','g','l','i','s','h',0 };
 const unsigned char old_none[]={ 'N',0,'O',0,'N',0,'E',0,0,0,0,0 };
 const unsigned char new_none[]={ 'V',0,'A',0,'Z',0,'I',0,'O',0,0,0 };
 if(bytes_equal(b+none_rva-12,prev_none,sizeof(prev_none))&&bytes_equal(b+none_rva+12,next_none,sizeof(next_none))&&patch_literal(b,none_rva,old_none,new_none,sizeof(old_none)))logmsg("[SV] candidate NONE -> VAZIO applied in memory (screen not verified).\r\n");
 else logmsg("[SV] candidate NONE skipped: signature/protection mismatch.\r\n");
}
static int hook_main(void){
 unsigned char*b=(unsigned char*)GetModuleHandleW(0);if(!b||u16(b)!=0x5a4d)return 0;unsigned int pe=u32(b+0x3c);if(u32(b+pe)!=0x4550)return 0;unsigned char*opt=b+pe+24;
#if UINTPTR_MAX == UINT64_MAX
 if(u16(opt)!=0x20b)return 0;
 const unsigned int imoff=120;
#else
 if(u16(opt)!=0x10b)return 0;
 const unsigned int imoff=104;
#endif
 unsigned int im=u32(opt+imoff),sz=u32(opt+imoff+4),image=u32(opt+56);if(!im||im>=image||sz>image-im)return 0;
 int count=0;for(unsigned int pos=im;pos+20<=im+sz;pos+=20){unsigned char*d=b+pos;unsigned int names=u32(d),slots=u32(d+16);if(!u32(d+12))break;if(!names||!slots||names>=image||slots>=image)continue; unsigned int dll=u32(d+12); if(dll>image-13 || !(eq((const char*)b+dll,"KERNEL32.dll")||eq((const char*)b+dll,"kernel32.dll")))continue;
 for(unsigned int i=0;names+(uint64_t)i*sizeof(uintptr_t)+sizeof(uintptr_t)<=image&&slots+(uint64_t)i*sizeof(uintptr_t)+sizeof(uintptr_t)<=image;i++){uintptr_t val=*(uintptr_t*)(b+names+(size_t)i*sizeof(uintptr_t));if(!val)break;if(val>>(sizeof(uintptr_t)*8-1)||val>=image-32)continue;const char*n=(const char*)b+val+2;void**slot=(void**)(b+slots+(size_t)i*sizeof(uintptr_t));
 #define H(N,F,O) if(eq(n,N)){if(install_hook(slot,(void*)F,(void**)&O)){count++;logmsg("[SV] hook " N " OK.\r\n");}}
 H("CreateFileW",hookCW,oldCW )else H("CreateFileA",hookCA,oldCA )else H("GetFileAttributesW",hookAW,oldAW )else H("GetFileAttributesA",hookAA,oldAA );
 #undef H
 }}return count;
}
static int game_ok(const WCHAR*exe){return CompareStringOrdinal(exe,-1,L"SKShinoviVersus.exe",-1,TRUE)==2;}
BOOL WIN DllMain(HMODULE self,DWORD reason,void*reserved){
 (void)reserved;if(reason!=DLL_PROCESS_ATTACH||!reloc_anchor)return TRUE;DisableThreadLibraryCalls(self);
 DWORD n=GetModuleFileNameW(0,root,MAXP);if(!n||n>=MAXP)return TRUE;int last=(int)n-1;while(last>=0&&root[last]!='\\'&&root[last]!='/')last--;if(last<0||!game_ok(root+last+1))return TRUE;
 rootn=last+1;root[rootn]=0;for(int i=0;i<rootn;i++)cache[i]=marker[i]=logpath[i]=root[i];
 cachen=add(cache,rootn,L"modload\\cache_sv_v001\\");if(!cachen||!add(marker,rootn,L"modload\\cache_sv_v001\\READY")||!add(logpath,rootn,L"modload\\runtime_sv_v002.log"))return TRUE;
  logmsg("\r\n[SV] ===== Shinovi V1.3 NEW SESSION =====\r\n");hit(root);active=1;int count=hook_main();if(count)logmsg("[SV] Shinovi V1.3 hooks active; automatic cache on first resource read.\r\n");else{active=0;logmsg("[SV] no supported imports hooked.\r\n");}return TRUE;
}
static BOOL WIN init_real(void*a,void*b,void**c){(void)a;(void)b;(void)c;WCHAR w[MAXP];DWORD n=GetSystemDirectoryW(w,MAXP);if(!n||n>=MAXP||!add(w,(int)n,L"\\dinput8.dll"))return FALSE;real=LoadLibraryW(w);return real!=0;}
HRESULT WIN DirectInput8Create(HMODULE h,DWORD v,const void*riid,void**out,void*outer){logmsg("[SV] DirectInput8Create forwarded.\r\n");if(!InitOnceExecuteOnce(&once,init_real,0,0)||!real)return (HRESULT)0x80004005UL;HRESULT(WIN *fn)(HMODULE,DWORD,const void*,void**,void*)=(void*)GetProcAddress(real,"DirectInput8Create");if(!fn)return (HRESULT)0x80004005UL;return fn(h,v,riid,out,outer);}
