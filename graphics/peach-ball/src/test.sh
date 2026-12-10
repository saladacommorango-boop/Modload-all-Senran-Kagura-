#!/bin/sh
set -eu
cd "$(dirname "$0")"
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_mock.c -o mock_test
for arg in normal disabled loadfail protectfail createfail probefail; do
  ./mock_test "$arg" > "$arg.log"
  tail -1 "$arg.log"
done
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_gpu_mock.c -o gpu_mock_test
for arg in normal badpixels unwritten mismatch samplecount failcreate failfinish; do
  ./gpu_mock_test "$arg" > "gpu_$arg.log"
  tail -1 "gpu_$arg.log"
done
grep -q 'passed=1' gpu_normal.log
for arg in badpixels unwritten mismatch samplecount failcreate failfinish; do grep -q 'passed=0' "gpu_$arg.log"; done
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_scene_mock.c -o scene_mock_test
for arg in normal noclear dirty depthdirty seedcompilerfail allocfail wrongfmt unsafe mapfail otherdraw extra; do
  ./scene_mock_test "$arg" > "scene_$arg.log"
  tail -1 "scene_$arg.log"
done
grep -aq 'changedRGBPixels=1 totalPixels=64000 saved=1' scene_normal.log
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_seed_mock.c -o seed_mock_test
for arg in normal srvfail deferredfail finishfail; do
  ./seed_mock_test "$arg" > "seed_$arg.log"
  tail -1 "seed_$arg.log"
done
grep -aq 'SCENE_TARGET_RESULT slot=1 format=10 changedRawPixels=1 totalPixels=64000 saved=1' scene_extra.log
grep -aq 'SCENE_TARGET_RESULT slot=3 format=28 changedRawPixels=1 totalPixels=64000 saved=1' scene_extra.log
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_preview_mock.c -o preview_mock_test
for arg in normal unsafe unseeded nodraw drift failed off compilerfail finishfail replayonly; do
  ./preview_mock_test "$arg" > "preview_$arg.log"
  tail -1 "preview_$arg.log"
done
grep -aq 'PREVIEW_RESOLVE_ISSUED.*colorOnly=1' preview_normal.log
for arg in unsafe unseeded nodraw drift failed off compilerfail finishfail replayonly; do ! grep -aq 'PREVIEW_RESOLVE_ISSUED' "preview_$arg.log"; done
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_preview_cache_mock.c -o preview_cache_mock_test
./preview_cache_mock_test > preview_cache.log
tail -1 preview_cache.log
grep -aq 'appliedFrames=2 replayedDraws=2' preview_cache.log

grep -aq "PREVIEW_REPLAY_ONLY" preview_replayonly.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_post_aa_mock.c -o post_aa_mock_test
for arg in fxaa smaa ultra temporal missing shortlut compilerfail finishfail allocfail toggle hotkey; do
  ./post_aa_mock_test "$arg" > "post_$arg.log"
  tail -1 "post_$arg.log"
done
grep -q 'POSTAA_APPLIED mode=1' post_fxaa.log
grep -q 'POSTAA_APPLIED mode=2' post_smaa.log
grep -q 'POSTAA_APPLIED mode=3' post_temporal.log
grep -q 'POSTAA_SMAA_MISSING' post_missing.log
grep -q 'POSTAA_SKIPPED.*stage=record' post_finishfail.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_pb02_mock.c -o pb02_mock_test
for arg in capture2 capture4 capture8 live2 live4 live8 missingclear dirtydepth wrongfmt wrongsize unsafe uav extrart allocfail compilerfail seedfail incomplete midclear guardfail replayonly; do
  ./pb02_mock_test "$arg" > "pb02_$arg.log"
  tail -1 "pb02_$arg.log"
done
for s in 2 4 8; do
  grep -aq "SCENE_RESULT.*samples=$s .*saved=1.*targets=2" "pb02_capture$s.log"
  grep -aq 'SCENE_TARGET_RESULT slot=1 format=28.*saved=1' "pb02_capture$s.log"
  grep -aq "PREVIEW_RESOLVE_ISSUED.*samples=$s .*targets=2.*guarded=1" "pb02_live$s.log"
  grep -aq 'PREVIEW_STATUS framesSeen=1 appliedFrames=1' "pb02_live$s.log"
  ! grep -aq 'SCENE_TARGET_RESULT slot=[23]' "pb02_capture$s.log"
done
for arg in missingclear dirtydepth wrongfmt wrongsize unsafe uav extrart allocfail compilerfail seedfail incomplete midclear guardfail replayonly; do
  ! grep -aq 'PREVIEW_RESOLVE_ISSUED\|SCENE_RESULT.*saved=1' "pb02_$arg.log"
done

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_hud_af_mock.c -o hud_af_mock_test
for arg in hud hud_fail hud_alloc hud_compile hud_off af af_disabled af_clamp af_compare af_point af_lod af_native af_fail af_bound; do
  ./hud_af_mock_test "$arg" > "v014_$arg.log"
  tail -1 "v014_$arg.log"
done
grep -q 'AF_UPGRADED.*newAF=8' v014_af.log
grep -q 'AF_FALLBACK' v014_af_fail.log
grep -q 'HUD_SHOWN text=FXAA ON' v014_hud.log
grep -q 'HUD_SKIPPED' v014_hud_fail.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_pb05_mock.c -o pb05_mock_test
for arg in live1 capture1 switch fixed1 fixed2 missingclear dirty wrongsize unsafe uav extrart wrongfmt; do
  ./pb05_mock_test "$arg" > "pb05_$arg.log"
  tail -1 "pb05_$arg.log"
done
grep -aq 'SCENE_RESULT.*targets=1.*originalTargetsUnmodified=1' pb05_capture1.log
grep -aq 'PREVIEW_RESOLVE_ISSUED.*targets=1.*guarded=1' pb05_live1.log
grep -aq 'AF_STATUS requested=8 createCalls=1 upgraded=1' v014_af.log
grep -aq 'AF_STATUS requested=8 createCalls=1 upgraded=0.*kept=1' v014_af_clamp.log

grep -aq "AF_BOUND.*slot=3.*filter=0x14" v014_af_bound.log
grep -aq "AF_STATUS requested=16 createCalls=0 upgraded=0" v014_af_bound.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v016_mock.c -o v016_mock_test
for arg in normal off compilefail allocfail finishfail rtvfail unsupported reconfigure hotkey mips; do
  ./v016_mock_test "$arg" > "v016_$arg.log"
  tail -1 "v016_$arg.log"
done
grep -q 'SHARP_APPLIED strength=15 frames=1' v016_normal.log
grep -q 'SHARP_SKIPPED stage=record' v016_finishfail.log
grep -q 'TEXTURE_MIP.*resourceMips=8 firstMip=1 viewMips=7' v016_mips.log
grep -q 'PREVIEW_START trigger=AUTO_START' normal.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v017_mock.c -o v017_mock_test
for arg in skip unsafe no_boundary guardfail legacy perf dump; do
  ./v017_mock_test "$arg" > "v017_$arg.log"
  tail -1 "v017_$arg.log"
done
grep -aq 'PREVIEW_SKIP.*private cache retained' v017_skip.log
grep -aq 'PREVIEW_SKIP.*cache released' v017_guardfail.log
grep -aq 'PREVIEW_START trigger=RESIZE_RESUME' normal.log
grep -aq 'PREVIEW_START trigger=F8_RESUME' normal.log
grep -aq 'PERF_PRESENT.*fpsX100=' v017_perf.log
grep -aq 'PS_DUMP.*saved=1' v017_dump.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v018_mock.c -o v018_mock_test
for arg in parser material target single depth clamp locked fail already; do
  ./v018_mock_test "$arg" > "v018_$arg.log"
  tail -1 "v018_$arg.log"
done
grep -q 'MATERIAL_AF_APPLIED.*AF=16.*unlocked=1' v018_material.log

clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v019_mock.c -o v019_mock_test
for arg in parser normal nullblend disabled capture replayonly blended logic native partial mrtmask samplemask fail wrongtargets; do
  ./v019_mock_test "$arg" > "v019_$arg.log"
  tail -1 "v019_$arg.log"
done
grep -aq "CUTOUT_A2C_REPLAY.*samples=8.*targets=2.*replayOnly=1" v019_normal.log

# V020: selective material detail through real mock binding/restore.
for arg in detail detail_native detail_locked detail_target detail_fail; do
  ./v018_mock_test "$arg" > "v020_$arg.log"
  tail -1 "v020_$arg.log"
done
grep -aq 'MATERIAL_AF_APPLIED.*detail=25.*newBias_bits=0xBE800000' v020_detail.log
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v020_mock.c -o v020_mock_test
./v020_mock_test

# V021: SMAA + adaptive temporal, including stale-history rejection and failures.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v021_mock.c -o v021_mock_test
for arg in normal gap msaa capture missing compilefail allocfail finishfail; do
  ./v021_mock_test "$arg" > "v021_$arg.log"
  tail -1 "v021_$arg.log"
done
grep -aq 'POSTAA_READY mode=4.*smaaQuality=3.*adaptiveHistory=1' v021_normal.log
grep -aq 'POSTAA_HISTORY_RESET reason=gap' v021_gap.log
grep -aq 'POSTAA_HISTORY_RESET reason=msaa_change' v021_msaa.log
grep -aq 'POSTAA_HISTORY_RESET reason=capture' v021_capture.log

# V022: quality hotkey, hardware mask and bounded shader cache.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v022_mock.c -o v022_mock_test
for arg in cache cache_quality cache_off cache_device cache_missing cache_fail cache_recordfail quality_live quality_off quality_unsupported quality_busy quality_disabled caps; do
  ./v022_mock_test "$arg" > "v022_$arg.log"
  tail -1 "v022_$arg.log"
done
grep -aq 'POSTAA_SHADER_CACHE_HIT shader=smaa_edges' v022_cache.log
grep -aq 'MSAA_QUALITY old=4 new=8 active=1' v022_quality_live.log

# V023: A/B boundaries, previous state, blocking and presentation diagnostics.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v023_mock.c -o v023_mock_test
for arg in live off filters busy bounded globalaf disabled latch perf; do
  ./v023_mock_test "$arg" > "v023_$arg.log"
  tail -1 "v023_$arg.log"
done
grep -aq 'COMPARE_ORIGINAL runtime effects suspended' normal.log
grep -aq 'PREVIEW_START trigger=COMPARE_RESUME' normal.log
grep -aq 'PERF_PRESENT.*postMode=0 sharp=0 compareOriginal=1' v023_perf.log

# V024: exact native VSM size dispatch, preflight and compare guard.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v024_mock.c -o v024_mock_test
for arg in normal medium large disabled foreign protect alloc_ok alloc_color alloc_depth wrong_site wrong_dimensions wrapper compare; do
  ./v024_mock_test "$arg" > "v024_$arg.log"
  tail -1 "v024_$arg.log"
done
grep -aq 'SHADOW_VSM_REQUEST.*requested=5120' v024_normal.log
grep -aq 'SHADOW_PREFLIGHT.*passed=1' v024_alloc_ok.log
grep -aq 'SHADOW_PREFLIGHT.*passed=0' v024_alloc_depth.log
! grep -aq 'SHADOW_VSM_REQUEST' v024_wrong_site.log
! grep -aq 'SHADOW_VSM_REQUEST' v024_wrong_dimensions.log

# V025: private geometry supersampling and guarded native output.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v025_mock.c -o v025_mock_test
for arg in parser limits live125 live150 live200 single scissor off capture shader viewport geometry rect allocfail guardfail; do
  ./v025_mock_test "$arg" > "v025_$arg.log"
  tail -1 "v025_$arg.log"
done
grep -aq 'RENDER_SCALE_COMMIT scale=150 w=480 h=300 samples=2' v025_live150.log
grep -aq 'RENDER_SCALE_FALLBACK reason=shader_or_raster_state' v025_shader.log
grep -aq 'RENDER_SCALE_COMMIT scale=100 w=320 h=200' v025_shader.log
! grep -aq 'RENDER_SCALE_COMMIT' v025_capture.log

# V026: bounded, read-only mesh trace, original draw passthrough, COM references.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v026_mock.c -o v026_mock_test
for arg in indexed disabled outside other missing limit opaque nonindexed empty bad_range fmt32 wrappers; do
  ./v026_mock_test "$arg" > "v026_$arg.log"
  tail -1 "v026_$arg.log"
done
grep -aq 'MODEL_DRAW.*kind=1.*count=120.*baseVertex=-2.*indexRangeValid=1.*vertexMask=0x80000001' v026_indexed.log
grep -aq 'MODEL_DRAW.*baseVertex=-2147483648.*indexRangeValid=0' v026_bad_range.log
grep -aq 'MODEL_TRACE_FRAME.*records=1024 dropped=1' v026_limit.log
grep -aq 'MODEL_TRACE_FRAME.*records=4 dropped=0' v026_wrappers.log
! grep -aq 'MODEL_DRAW' v026_disabled.log
! grep -aq 'MODEL_DRAW' v026_outside.log
! grep -aq 'MODEL_DRAW' v026_other.log
python test_model_trace_report.py

# V027: private field-shadow convolution, exact shader tagging/binding gates.
clang -std=c11 -fshort-wchar -fdeclspec -fms-extensions -Wno-ignored-attributes -O0 -g -fsanitize=address,undefined test_v027_mock.c -o v027_mock_test
for arg in hashes normal soft different disabled tag unrecognized depth size native compare capture unsafe no_scene allocfail compilefail finishfail bindfail; do
  ./v027_mock_test "$arg" > "v027_$arg.log"
  tail -1 "v027_$arg.log"
done
grep -aq 'VSM_FILTER_BOUND.*mode=1.*slot=15' v027_normal.log
grep -aq 'VSM_FILTER_BOUND.*mode=2.*slot=15' v027_soft.log
! grep -aq 'VSM_FILTER_BOUND' v027_bindfail.log
! grep -aq 'VSM_FILTER_ISSUED' v027_depth.log
! grep -aq 'VSM_FILTER_ISSUED' v027_native.log
! grep -aq 'VSM_FILTER_ISSUED' v027_capture.log
