/* V019 opt-in alpha-to-coverage only during isolated live MSAA replay.
   Original draw, depth and blend state remain untouched. */
#include "cutout_map.h"
static const Guid cut_guid={0x122ed749,0xf13a,0x431e,{0x96,0x22,0x75,0x6c,0xd0,0xaa,0xf4,0xe5}};
static const Guid blend1_iid={0xcc86fabe,0xda55,0x401d,{0x85,0xe7,0xe3,0xc9,0xde,0x28,0x77,0xe9}};
typedef struct {int enable;U src,dst,op,srca,dsta,opa;unsigned char write_mask,pad[3];} CutRTBlend;
typedef struct {int coverage,independent;CutRTBlend rt[8];} CutBlend;
typedef struct {int enable,logic;U src,dst,op,srca,dsta,opa,logic_op;unsigned char write_mask,pad[3];} CutRTBlend1;
typedef struct {int coverage,independent;CutRTBlend1 rt[8];} CutBlend1;
_Static_assert(sizeof(CutBlend)==264,"D3D11_BLEND_DESC");
_Static_assert(sizeof(CutBlend1)==328,"D3D11_BLEND_DESC1");
typedef void(API*CutGetBlend)(P,P*,float*,U*);
typedef void(API*CutSetBlend)(P,P,const float*,U);
typedef void(API*CutDesc)(P,CutBlend*);
typedef void(API*CutDesc1)(P,CutBlend1*);
static P cut_state,cut_device;static U cut_tagged,cut_replays,cut_logged;
static void coverage_clear(void){release_ref(cut_state);cut_state=cut_device=0;}
static void coverage_register(P ps,const void*code,SZ size){if(!cutout_enabled||!ps)return;U n=cutout_targets(code,size);P f=(*(P**)ps)[5];if(n&&f&&OK(((MatSetData)f)(ps,&cut_guid,sizeof(n),&n)))__atomic_fetch_add(&cut_tagged,1,__ATOMIC_RELAXED);}
static int coverage_blend_ok(P b,U n){if(!b)return 1;P*vt=*(P**)b;if(!vt[7]||!vt[0])return 0;CutBlend desc;((CutDesc)vt[7])(b,&desc);if(desc.coverage)return 0;for(U i=0;i<n;i++){CutRTBlend*r=&desc.rt[desc.independent?i:0];if(r->enable||r->write_mask!=15)return 0;}
 P b1=0;H hr=((QIFn)vt[0])(b,&blend1_iid,&b1);if(!OK(hr)){release_ref(b1);return hr==(H)0x80004002u;}if(!b1)return 0;CutBlend1 desc1;P f=(*(P**)b1)[8];if(!f){release_ref(b1);return 0;}((CutDesc1)f)(b1,&desc1);release_ref(b1);if(desc1.coverage)return 0;for(U i=0;i<n;i++){CutRTBlend1*r=&desc1.rt[desc1.independent?i:0];if(r->enable||r->logic||r->write_mask!=15)return 0;}return 1;}
static int coverage_begin(P c,CutSaved*save){if(!cutout_enabled||c!=main_ctx||!scene.active||scene.failed||!scene.preview||!scene.seeded||!preview_commit_enabled||!preview_left||frames_left||!scene.owner||scene_samples<2)return 0;
 P*vt=*(P**)c;if(!vt[74]||!vt[91]||!vt[35])return 0;P ps=0;((GetPSFn)vt[74])(c,&ps,0,0);if(!ps)return 0;U n=0,sz=sizeof(n);P get=(*(P**)ps)[4];int ok=get&&OK(((MatGetData)get)(ps,&cut_guid,&sz,&n))&&sz==sizeof(n)&&n==scene.n;release_ref(ps);if(!ok)return 0;
 ((CutGetBlend)vt[91])(c,&save->state,save->factor,&save->mask);if((save->mask&((1u<<scene_samples)-1))!=((1u<<scene_samples)-1)||!coverage_blend_ok(save->state,n))goto fail;
 if(cut_device!=scene.owner){coverage_clear();cut_device=scene.owner;}if(!cut_state){CutBlend d={0};d.coverage=1;for(U i=0;i<8;i++)d.rt[i]=(CutRTBlend){0,2,1,1,2,1,1,15,{0}};P f=(*(P**)scene.owner)[20];if(!f||!OK(((StateFn)f)(scene.owner,&d,&cut_state))||!cut_state){coverage_clear();goto fail;}}
 ((CutSetBlend)vt[35])(c,cut_state,save->factor,save->mask);save->active=1;return 1;
 fail:release_ref(save->state);save->state=0;return 0;
}
static void coverage_end(P c,CutSaved*save,int drew){if(!save->active)return;((CutSetBlend)(*(P**)c)[35])(c,save->state,save->factor,save->mask);release_ref(save->state);save->state=0;save->active=0;if(drew){++cut_replays;if(cut_logged<16){++cut_logged;Line l;start(&l,"CUTOUT_A2C_REPLAY");num(&l," frame=",frame_id);num(&l," samples=",scene_samples);num(&l," targets=",scene.n);num(&l," replayOnly=",1);write_line(&l);}}}
