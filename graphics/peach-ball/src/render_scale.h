/* V025: conservative supersampling of the private PB geometry pass.
   Never resize the game's swap chain or replace game-owned resources. */
static const Guid scale_guid={0x53d077c0,0x18a1,0x49fb,{0xa2,0x76,0xbe,0x9b,0x28,0x4f,0xd2,0x55}};
typedef H(API*ScaleSetData)(P,const Guid*,U,const void*);
typedef H(API*ScaleGetData)(P,const Guid*,U*,void*);
typedef void(API*ScaleGetRects)(P,U*,void*);
typedef void(API*ScaleGetRaster)(P,P*);
typedef void(API*ScaleRasterDesc)(P,Raster*);
typedef struct {int l,t,r,b;} ScaleRect;
typedef struct {float vp[6],scaled[6];ScaleRect rect,scaled_rect;int scissor;} ScaleSaved;
static U scale_word(const unsigned char*p){return (U)p[0]|((U)p[1]<<8)|((U)p[2]<<16)|((U)p[3]<<24);}
/* Restrict to SM4.0 pixel shaders with known input signatures. A read of
   SV_Position or any unknown system-value input makes scaling ambiguous. */
static int scale_shader_ok(const void*data,SZ size){
 if(!data||size<36||size>1048576)return 0;const unsigned char*b=data;U total=scale_word(b+24),n=scale_word(b+28);
 if(scale_word(b)!=0x43425844||scale_word(b+20)!=1||total!=size||!n||n>32||32+4*n>total)return 0;
 const unsigned char*sig=0;U sl=0;int code=0;
 for(U i=0;i<n;i++){U p=scale_word(b+32+i*4);if(p<32+4*n||p>total-8)return 0;U tag=scale_word(b+p),len=scale_word(b+p+4);if(len>total-p-8)return 0;
  if(tag==0x4e475349){if(sig||len<8)return 0;sig=b+p+8;sl=len;}
  if(tag==0x52444853||tag==0x58454853){if(code||len<8||len%4||scale_word(b+p+8)!=0x40||scale_word(b+p+12)!=len/4)return 0;code=1;}}
 if(!code||!sig)return 0;U count=scale_word(sig);if(count>32||8+count*24>sl)return 0;
 for(U i=0;i<count;i++){const unsigned char*p=sig+8+i*24;U name=scale_word(p),sys=scale_word(p+8),mask=p[21];if(name<8+count*24||name>=sl||mask>15)return 0;U j=name;while(j<sl&&sig[j])++j;if(j==sl)return 0;
  if(sys==1){if(mask)return 0;}else if(sys!=0&&sys!=9)return 0;
 }return 1;
}
static void scale_register(P ps,const void*data,SZ size){if(render_scale==100||!ps||!scale_shader_ok(data,size))return;U yes=1;P f=(*(P**)ps)[5];if(f) ((ScaleSetData)f)(ps,&scale_guid,sizeof(yes),&yes);}
static void scale_fallback(const char*reason){if(!render_scale_fault){Line l;start(&l,"RENDER_SCALE_FALLBACK reason=");add(&l,reason);num(&l," requested=",render_scale);add(&l," nextPass=100");write_line(&l);}render_scale_fault=1;}
static int scale_dimensions(U w,U h,U n,U samples,U percent,U*rw,U*rh){
 *rw=w;*rh=h;if(percent==100)return 1;
 if((percent!=125&&percent!=150&&percent!=200)||w<320||h<200||w>4096||h>4096||n<1||n>2||(samples!=2&&samples!=4&&samples!=8))return 0;
 U x=(w*percent+50)/100,y=(h*percent+50)/100;
 /* Color + depth multisample surfaces, high-res resolve and native copy. */
 U64 bytes=(U64)x*y*4*((n+1)*samples+1)+(U64)w*h*4;
 if(x>4096||y>4096||bytes>384ull*1024*1024)return 0;*rw=x;*rh=y;return 1;
}
static int scale_state_prepare(P c,U w,U h,U rw,U rh,ScaleSaved*s){P*vt=*(P**)c;P ps=0,gs=0,raster=0;U yes=0,sz=sizeof(yes);int ok=0;
 if(!vt[74]||!vt[82]||!vt[94]||!vt[95]||!vt[44])return 0;
 ((GetPSFn)vt[74])(c,&ps,0,0);if(!ps)goto done;P f=(*(P**)ps)[4];if(!f||!OK(((ScaleGetData)f)(ps,&scale_guid,&sz,&yes))||sz!=sizeof(yes)||yes!=1)goto done;
 ((GetPSFn)vt[82])(c,&gs,0,0);if(gs)goto done;
 U n=16;float vps[16*6];((ScaleGetRects)vt[95])(c,&n,vps);if(n!=1)goto done;
 for(U i=0;i<6;i++)s->vp[i]=s->scaled[i]=vps[i];
 float*x=s->vp;if(!(x[0]>=0&&x[1]>=0&&x[2]>0&&x[3]>0&&x[0]+x[2]<=w&&x[1]+x[3]<=h&&x[4]>=0&&x[5]<=1&&x[4]<=x[5]))goto done;
 for(U i=0;i<4;i++)s->scaled[i]*=(i%2?(float)rh/h:(float)rw/w);
 ((ScaleGetRaster)vt[94])(c,&raster);if(raster){Raster d;P get=(*(P**)raster)[7];if(!get)goto done;((ScaleRasterDesc)get)(raster,&d);s->scissor=d.scissor!=0;}
 if(s->scissor){if(!vt[96]||!vt[45])goto done;ScaleRect rects[16];n=16;((ScaleGetRects)vt[96])(c,&n,rects);if(n!=1)goto done;s->rect=rects[0];ScaleRect r=s->rect;if(r.l<0||r.t<0||r.r<r.l||r.b<r.t||r.r>(int)w||r.b>(int)h)goto done;
  s->scaled_rect=(ScaleRect){(r.l*(int)rw+(int)w/2)/(int)w,(r.t*(int)rh+(int)h/2)/(int)h,(r.r*(int)rw+(int)w/2)/(int)w,(r.b*(int)rh+(int)h/2)/(int)h};}
 ok=1;
 done:release_ref(raster);release_ref(gs);release_ref(ps);return ok;
}
static void scale_state_set(P c,ScaleSaved*s,int high){P*vt=*(P**)c;((ViewportsFn)vt[44])(c,1,high?s->scaled:s->vp);if(s->scissor)((ViewportsFn)vt[45])(c,1,high?&s->scaled_rect:&s->rect);}
/* The source is freshly cleared. Replicate original color at the scaled size. */
#define SCALE_SEED_Q(K) "uint w,h;a.GetDimensions(w,h);uint2 d=(uint2(w,h)*" #K "+50)/100;int3 q=int3(int2((uint2(p.xy)*2+1)*uint2(w,h)/(2*d)),0);"
#define SCALE_SEED1(K) "Texture2D<float4> a:register(t0);float4 main(float4 p:SV_Position):SV_Target0{" SCALE_SEED_Q(K) "return a.Load(q);}"
#define SCALE_SEED2(K) "Texture2D<float4> a:register(t0);Texture2D<float4> b:register(t1);struct O{float4 a:SV_Target0;float4 b:SV_Target1;};O main(float4 p:SV_Position){O o;" SCALE_SEED_Q(K) "o.a=a.Load(q);o.b=b.Load(q);return o;}"
static const char*scale_seed_source(U n,U s){if(n==1)return s==125?SCALE_SEED1(125):s==150?SCALE_SEED1(150):SCALE_SEED1(200);return s==125?SCALE_SEED2(125):s==150?SCALE_SEED2(150):SCALE_SEED2(200);}
/* Exact area-weighted downsample, including fractional render scales.
   Guard remains deliberately conservative and preserves original alpha. */
static const char scale_guard_source[]=
 "Texture2D<float4> orig:register(t0);Texture2D<float4> resolved:register(t1);"
 "float4 main(float4 pos:SV_Position):SV_Target{uint w,h,sw,sh;orig.GetDimensions(w,h);resolved.GetDimensions(sw,sh);"
 "int2 p=int2(pos.xy),d=int2(w,h),s=int2(sw,sh),lo=p*s,hi=(p+1)*s,first=lo/d,last=(hi+d-1)/d;"
 "float3 sum=0;[loop]for(int y=first.y;y<last.y;y++){[loop]for(int x=first.x;x<last.x;x++){"
 "int wx=min(hi.x,(x+1)*d.x)-max(lo.x,x*d.x),wy=min(hi.y,(y+1)*d.y)-max(lo.y,y*d.y);"
 "sum+=resolved.Load(int3(x,y,0)).rgb*(float(wx)*float(wy));}}"
 "float4 a=orig.Load(int3(p,0));float3 b=sum/(float(sw)*float(sh));"
 "float3 delta=b-a.rgb;if(dot(delta,delta)<0.000015)return a;"
 "[loop]for(int j=-1;j<=1;j++){[loop]for(int i=-1;i<=1;i++){if(i==0&&j==0)continue;"
 "int2 q=clamp(p+int2(i,j),int2(0,0),int2(w-1,h-1));"
 "float3 edge=orig.Load(int3(q,0)).rgb-a.rgb;float e=dot(edge,edge);if(e<0.0016)continue;"
 "float t=dot(delta,edge)/e;if(t<0.02||t>0.60)continue;float3 err=abs(delta-t*edge);"
 "if(max(err.x,max(err.y,err.z))<=0.024)return float4(b,a.a);}}return a;}";
