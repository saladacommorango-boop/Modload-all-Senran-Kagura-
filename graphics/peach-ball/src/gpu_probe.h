/* Isolated D3D11 rendering proof. All pipeline work is recorded on a deferred
   context and executed with RestoreContextState=TRUE before game initialization.
   No game resource is touched. */
typedef H(API*CompileFn)(const void*,SZ,const char*,const void*,P,const char*,const char*,U,U,P*,P*);
typedef P(API*BlobPtr)(P);
typedef SZ(API*BlobSize)(P);
typedef H(API*DeferredFn)(P,U,P*);
typedef H(API*ShaderFn)(P,const void*,SZ,P,P*);
typedef H(API*StateFn)(P,const void*,P*);
typedef void(API*ShaderSet)(P,P,P const*,U);
typedef void(API*TopologyFn)(P,U);
typedef void(API*ViewportsFn)(P,U,const void*);
typedef void(API*RasterFn)(P,P);
typedef void(API*CopyFn)(P,P,P);
typedef H(API*FinishFn)(P,int,P*);
typedef void(API*ExecuteFn)(P,P,int);
typedef struct { P data; U row,depth; } Mapped;
typedef H(API*MapFn)(P,P,U,U,U,Mapped*);
typedef void(API*UnmapFn)(P,P,U);
typedef struct { U fill,cull; int frontCCW,bias; float clamp,slope; int depthclip,scissor,multisample,aaline; } Raster;
_Static_assert(sizeof(Raster)==40,"D3D11_RASTERIZER_DESC");
static int gpu_probed;
static U cstrlen(const char*s){U n=0;while(s[n])++n;return n;}
static H compile_shader(P device,CompileFn c,const char*src,const char*target,U slot,P*out){
 P blob=0,err=0;H h=c(src,cstrlen(src),"Gkariel isolated GPU probe",0,0,"main",target,0,0,&blob,&err);
 if(OK(h)&&blob){P b=((BlobPtr)(*(P**)blob)[3])(blob);SZ size=((BlobSize)(*(P**)blob)[4])(blob);h=((ShaderFn)(*(P**)device)[slot])(device,b,size,0,out);}else if(OK(h))h=FAIL;
 if(!OK(h)){Line l;start(&l,"GPU_SHADER_FAILED");add(&l," target=");add(&l,target);hx(&l," hr=",(U)h);write_line(&l);}release_ref(err);release_ref(blob);return h;
}
static H make_texture(P d,U fmt,U samples,U bind,U staging,P*out){Tex td={32,32,1,1,fmt,{samples,0},staging?3u:0u,bind,staging?0x20000u:0u,0};return ((TexFn)(*(P**)d)[5])(d,&td,0,out);}
static H make_view(P d,P res,U fmt,U dim,U slot,P*out){U vd[8]={fmt,dim,0,0,0,0,0,0};return ((ViewFn)(*(P**)d)[slot])(d,res,(const View*)vd,out);}
static const char probe_vs[]="float4 main(uint id:SV_VertexID):SV_Position{float2 p[3]={float2(-0.83,-0.79),float2(0.87,-0.33),float2(-0.21,0.91)};return float4(p[id],0.25,1);}";
/* Separate shader: never depend on Draw's start vertex to select geometry. */
static const char probe_full_vs[]="float4 main(uint id:SV_VertexID):SV_Position{float2 q[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};return float4(q[id],0,1);}";
static const char probe_ps[]="float4 main():SV_Target{return float4(1,1,1,1);}";
static const char probe_depth_ps[]="Texture2DMS<float> depthTex:register(t0);float4 main(float4 p:SV_Position):SV_Target{uint w,h,n;depthTex.GetDimensions(w,h,n);float lo=1,hi=0;[loop]for(uint i=0;i<n;i++){float z=depthTex.Load(int2(p.xy),i);lo=min(lo,z);hi=max(hi,z);}return float4(lo,hi,depthTex.Load(int2(p.xy),0),float(n));}";
/* For testing with the real device, not game render targets. */
static void gpu_sample(P d,P immediate,P vs,P full_vs,P ps,P depth_ps,P raster,U samples){
 enum{MS_COLOR,MS_DEPTH,RES_COLOR,STAGE_COLOR,DEPTH_OUTPUT,STAGE_DEPTH,RTV,DSV,DEPTH_SRV,DEPTH_RTV,DEFERRED,CMD,NOBJ};P o[NOBJ]={0};H hr=FAIL;const char*step="deferred";U black=0,white=0,partial=0,mixed=0,near=0,far=0,bad=0,unwritten=0,mismatch=0,sampleMismatch=0;unsigned char coverage[1024];for(U i=0;i<1024;i++)coverage[i]=255;Mapped m={0};
 #define REQUIRE(label,expr) do{step=label;hr=(expr);if(!OK(hr))goto done;}while(0)
 REQUIRE("deferred",((DeferredFn)(*(P**)d)[27])(d,0,&o[DEFERRED]));if(!o[DEFERRED]){hr=FAIL;goto done;}
 REQUIRE("ms-color",make_texture(d,28,samples,0x20,0,&o[MS_COLOR]));
 REQUIRE("ms-depth",make_texture(d,44,samples,0x48,0,&o[MS_DEPTH]));
 REQUIRE("resolved-color",make_texture(d,28,1,0,0,&o[RES_COLOR]));
 REQUIRE("staging-color",make_texture(d,28,1,0,1,&o[STAGE_COLOR]));
 REQUIRE("depth-output",make_texture(d,2,1,0x20,0,&o[DEPTH_OUTPUT]));
 REQUIRE("staging-depth",make_texture(d,2,1,0,1,&o[STAGE_DEPTH]));
 REQUIRE("ms-rtv",make_view(d,o[MS_COLOR],28,6,9,&o[RTV]));
 REQUIRE("ms-dsv",make_view(d,o[MS_DEPTH],45,5,10,&o[DSV]));
 REQUIRE("ms-depth-srv",make_view(d,o[MS_DEPTH],46,6,7,&o[DEPTH_SRV]));
 REQUIRE("depth-rtv",make_view(d,o[DEPTH_OUTPUT],2,4,9,&o[DEPTH_RTV]));
 {P c=o[DEFERRED];P*vt=*(P**)c;float color[4]={0,0,0,1},vp[6]={0,0,32,32,0,1};
 ((OMFn)vt[33])(c,1,&o[RTV],o[DSV]);((ClearRTFn)vt[50])(c,o[RTV],color);((ClearDSFn)vt[53])(c,o[DSV],3,1,0);
 ((RasterFn)vt[43])(c,raster);((ViewportsFn)vt[44])(c,1,vp);((TopologyFn)vt[24])(c,4);
 ((ShaderSet)vt[11])(c,vs,0,0);((ShaderSet)vt[9])(c,ps,0,0);((DrawFn)vt[13])(c,3,0);
 ((OMFn)vt[33])(c,0,0,0);((ResolveFn)vt[57])(c,o[RES_COLOR],0,o[MS_COLOR],0,28);
 ((OMFn)vt[33])(c,1,&o[DEPTH_RTV],0);float sentinel[4]={-1,-1,-1,-1};((ClearRTFn)vt[50])(c,o[DEPTH_RTV],sentinel);((SetSRVFn)vt[8])(c,0,1,&o[DEPTH_SRV]);((ShaderSet)vt[11])(c,full_vs,0,0);((ShaderSet)vt[9])(c,depth_ps,0,0);((DrawFn)vt[13])(c,3,0);
 P empty=0;((SetSRVFn)vt[8])(c,0,1,&empty);((OMFn)vt[33])(c,0,0,0);((CopyFn)vt[47])(c,o[STAGE_COLOR],o[RES_COLOR]);((CopyFn)vt[47])(c,o[STAGE_DEPTH],o[DEPTH_OUTPUT]);
 REQUIRE("finish",((FinishFn)vt[114])(c,0,&o[CMD]));if(!o[CMD]){hr=FAIL;goto done;}}
 {P*vt=*(P**)immediate;((ExecuteFn)vt[58])(immediate,o[CMD],1);
 REQUIRE("map-color",((MapFn)vt[14])(immediate,o[STAGE_COLOR],0,1,0,&m));
 if(m.data&&m.row>=128){for(U y=0;y<32;y++){const unsigned char*b=(const unsigned char*)m.data+y*m.row;for(U x=0;x<32;x++){U r=b[x*4],g=b[x*4+1],bl=b[x*4+2];if(r!=g||r!=bl)++bad;else if(r==0){++black;coverage[y*32+x]=0;}else if(r==255){++white;coverage[y*32+x]=1;}else{++partial;coverage[y*32+x]=2;}}}}else ++bad;
 ((UnmapFn)vt[15])(immediate,o[STAGE_COLOR],0);m.data=0;
 REQUIRE("map-depth",((MapFn)vt[14])(immediate,o[STAGE_DEPTH],0,1,0,&m));
 if(m.data&&m.row>=512){for(U y=0;y<32;y++){const float*b=(const float*)((const unsigned char*)m.data+y*m.row);for(U x=0;x<32;x++){float lo=b[4*x],hi=b[4*x+1],z0=b[4*x+2],n=b[4*x+3];U type=255;int znear=z0>0.24f&&z0<0.26f,zfar=z0>0.99f&&z0<=1.001f;
 if(n==-1){++unwritten;}else if(n!=(float)samples){++sampleMismatch;}
 else if(lo>0.24f&&lo<0.26f&&hi>0.99f&&hi<=1.001f&&(znear||zfar)){++mixed;type=2;}
 else if(lo>0.24f&&lo<0.26f&&hi>0.24f&&hi<0.26f&&znear){++near;type=1;}
 else if(lo>0.99f&&lo<=1.001f&&hi>0.99f&&hi<=1.001f&&zfar){++far;type=0;}
 if(type==255)++bad;else if(coverage[y*32+x]!=type)++mismatch;}}}else ++bad;
 ((UnmapFn)vt[15])(immediate,o[STAGE_DEPTH],0);m.data=0;}
 step="complete";
 done: {Line l;start(&l,"GPU_RENDER_PROBE");num(&l," samples=",samples);add(&l," stage=");add(&l,step);hx(&l," hr=",(U)hr);num(&l," black=",black);num(&l," white=",white);num(&l," partial=",partial);num(&l," depthMixed=",mixed);num(&l," depthNear=",near);num(&l," depthFar=",far);num(&l," bad=",bad);num(&l," unwritten=",unwritten);num(&l," sampleMismatch=",sampleMismatch);num(&l," coverageMismatch=",mismatch);num(&l," passed=",OK(hr)&&black&&white&&partial&&mixed&&near&&far&&partial==mixed&&bad==0&&mismatch==0&&black+white+partial==1024&&near+far+mixed==1024);write_line(&l);}
 for(U i=NOBJ;i>0;i--)release_ref(o[i-1]);
 #undef REQUIRE
}
static void gpu_probe(P d,P ctx){if(!gpu_probe_enabled||gpu_probed||!d||!ctx)return;gpu_probed=1;
 static W path[1024],full[1024];U n=GetSystemDirectoryW(path,ARR(path));if(!n||n>=ARR(path)||!join(full,path,n,L"\\d3dcompiler_47.dll")){message("GPU_PROBE_SKIP compiler path unavailable");return;}P dll=LoadLibraryW(full);if(!dll){message("GPU_PROBE_SKIP d3dcompiler_47.dll unavailable");return;}CompileFn c=(CompileFn)GetProcAddress(dll,"D3DCompile");if(!c){message("GPU_PROBE_SKIP D3DCompile unavailable");return;}
 P vs=0,full_vs=0,ps=0,dp=0,raster=0;Raster desc={3,1,0,0,0,0,1,0,1,0};
 if(OK(compile_shader(d,c,probe_vs,"vs_5_0",12,&vs))&&OK(compile_shader(d,c,probe_full_vs,"vs_5_0",12,&full_vs))&&OK(compile_shader(d,c,probe_ps,"ps_5_0",15,&ps))&&OK(compile_shader(d,c,probe_depth_ps,"ps_5_0",15,&dp))&&OK(((StateFn)(*(P**)d)[22])(d,&desc,&raster))){for(U samples=2;samples<=8;samples*=2)gpu_sample(d,ctx,vs,full_vs,ps,dp,raster,samples);}else message("GPU_PROBE_SKIP shader or rasterizer creation failed");
 release_ref(raster);release_ref(dp);release_ref(ps);release_ref(full_vs);release_ref(vs);
}
