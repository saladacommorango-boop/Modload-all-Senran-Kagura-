/* V014: conservative anisotropic upgrade at sampler creation. */
typedef H(API*SamplerFn)(P,const AASamplerDesc*,P*);
static U af_upgraded,af_fallback,af_logs,af_calls_seen,af_desc_logs,af_bound_logs,af_kept;
static U64 af_bound_keys[96];static U af_bound_key_count;
static int af_bound_unique(U64 key){for(U i=0;i<af_bound_key_count;i++)if(af_bound_keys[i]==key)return 0;if(af_bound_key_count>=ARR(af_bound_keys))return 0;af_bound_keys[af_bound_key_count++]=key;return 1;}
static U af_float_bits(float v){union {float f;U u;} x={.f=v};return x.u;}
static void af_log_desc(Line*l,const AASamplerDesc*s){hx(l," filter=",s->filter);num(l," u=",s->u);num(l," v=",s->v);num(l," w=",s->w);num(l," maxAF=",s->aniso);num(l," compare=",s->compare);hx(l," minLOD_bits=",af_float_bits(s->minlod));hx(l," maxLOD_bits=",af_float_bits(s->maxlod));hx(l," bias_bits=",af_float_bits(s->bias));}
/* Read-only inspection, only on F8 pass first-draw. Does not touch bindings. */
static void af_capture_bound(P c){if((!af_level&&!mip_trace)||!c||!(*(P**)c)[75])return;
 typedef void(API*GetSamplersFn)(P,U,U,P*);typedef void(API*GetSamplerDescFn)(P,AASamplerDesc*);P sam[16]={0};((GetSamplersFn)(*(P**)c)[75])(c,0,16,sam);
 for(U i=0;i<16;i++)if(sam[i]){if((*(P**)sam[i])[7]&&af_bound_unique(mix((U64)sam[i],i))&&limit(&af_bound_logs,96)){AASamplerDesc d={0};((GetSamplerDescFn)(*(P**)sam[i])[7])(sam[i],&d);Line l;start(&l,"AF_BOUND");num(&l," frame=",frame_id);num(&l," pass=",pass_id);num(&l," slot=",i);ptr(&l," sampler=",sam[i]);af_log_desc(&l,&d);write_line(&l);}release_ref(sam[i]);}
}
static void af_status(void){static U logged,lastCalls,lastUp,lastFallback;if(!af_level)return;U calls=__atomic_load_n(&af_calls_seen,__ATOMIC_RELAXED),up=__atomic_load_n(&af_upgraded,__ATOMIC_RELAXED),fallback=__atomic_load_n(&af_fallback,__ATOMIC_RELAXED);if(logged&&frame_id%600!=0)return;if(logged&&calls==lastCalls&&up==lastUp&&fallback==lastFallback)return;logged=1;lastCalls=calls;lastUp=up;lastFallback=fallback;Line l;start(&l,"AF_STATUS");num(&l," requested=",af_level);num(&l," createCalls=",calls);num(&l," upgraded=",up);num(&l," fallback=",fallback);num(&l," kept=",__atomic_load_n(&af_kept,__ATOMIC_RELAXED));write_line(&l);}

static int af_repeat(U address){return address==1||address==2;}
static int af_candidate(const AASamplerDesc*s){
 if(!af_level||!s)return 0;
 /* Only ordinary trilinear or already-anisotropic wrapping samplers.
    Keep comparison, point, clamp/border and LOD-locked samplers intact. */
 return (s->filter==0x15||s->filter==0x55)&&af_repeat(s->u)&&af_repeat(s->v)&&s->maxlod>s->minlod&&s->maxlod>0.0f&&!(s->filter==0x55&&s->aniso>=af_level);
}
static H API create_sampler(P d,const AASamplerDesc*s,P*out){SamplerFn f=(SamplerFn)original(d,23);if(!f)return FAIL;
 int eligible=out&&af_candidate(s);
 __atomic_fetch_add(&af_calls_seen,1,__ATOMIC_RELAXED);
 if(s&&limit(&af_desc_logs,96)){Line l;start(&l,"AF_SAMPLER");num(&l," eligible=",eligible);af_log_desc(&l,s);write_line(&l);}
 if(!eligible){__atomic_fetch_add(&af_kept,1,__ATOMIC_RELAXED);return f(d,s,out);}
 AASamplerDesc desc=*s;desc.filter=0x55;desc.aniso=af_level;
 P upgraded=0;H hr=f(d,&desc,&upgraded);if(OK(hr)&&upgraded){*out=upgraded;__atomic_fetch_add(&af_upgraded,1,__ATOMIC_RELAXED);if(limit(&af_logs,48)){Line l;start(&l,"AF_UPGRADED");hx(&l," oldFilter=",s->filter);num(&l," oldAF=",s->aniso);num(&l," newAF=",desc.aniso);write_line(&l);}return hr;}
 release_ref(upgraded);__atomic_fetch_add(&af_fallback,1,__ATOMIC_RELAXED);if(limit(&af_logs,48)){Line l;start(&l,"AF_FALLBACK");hx(&l," hr=",(U)hr);write_line(&l);}return f(d,s,out);
}
