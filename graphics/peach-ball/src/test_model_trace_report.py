"""Synthetic logs only. Tests report logic, not Peach Ball geometry."""
import tempfile
from pathlib import Path
from compare_model_trace import inspect, parse_log

HEADER = 't=1 GKARIEL GRAPHICS V026 PB16 MODEL LOD INVESTIGATION pid=1\n'

def draw(cap, frame, count, binding='0x1', rng='0x1', kind=1):
    return (f't=1 MODEL_DRAW capture={cap} frame={frame} pass=1 ordinal=1 kind={kind} '
            f'topology=4 count={count} instances=1 range={rng} binding={binding} '
            'caller=0x2 callerRva=0x3 layout=0x4 vs=0x5 ps=0x6 '
            'stride=32 vertexMask=0x1 indexFmt=57 indexRangeValid=1\n')

def summary(cap, frame, dropped=0, records=1, opaque=0):
    return f't=1 MODEL_TRACE_FRAME capture={cap} frame={frame} records={records} dropped={dropped} opaque={opaque} unavailable=0\n'

def report(txt, a=1, b=2):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'GkarielGraphics.log'
        f.write_text(txt, encoding='utf-8')
        return inspect(*parse_log(f), a, b)

first = HEADER + draw(1,10,120) + summary(1,10)
second = draw(2,20,60,rng='0x2') + summary(2,20)
r = report(first + second)
assert 'shared=0, A-only=1, B-only=1' in r and 'countA=[120] countB=[60]' in r and 'WARNING' not in r
print('PASS V026 report changed count with same binding')
r = report(first + draw(2,20,60,'0x2','0x2') + summary(2,20))
assert 'entirely different bindings/count sets: 1' in r
print('PASS V026 report alternative binding group')
r = report(first + draw(2,20,120) + summary(2,20))
assert 'shared=1' in r and 'changed index-count sets: 0' in r
print('PASS V026 report unchanged range')
r = report(first + draw(2,20,60) + summary(2,20,opaque=1))
assert 'WARNING: incomplete observation' in r
print('PASS V026 report incomplete capture warning')
for txt in (first, first + HEADER + second, first + second + summary(2,20)):
    try:
        report(txt)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid capture accepted')
print('PASS V026 report rejects missing capture, combined logs and duplicate summaries')
