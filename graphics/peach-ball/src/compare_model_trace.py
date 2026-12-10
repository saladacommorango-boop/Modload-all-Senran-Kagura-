"""Compare two V026 captures in ONE original GkarielGraphics.log (same launch).
Read-only analysis. Groups are clues; no object IDs, positions, or mesh contents.
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re


def parse_log(path):
    frames, summaries = defaultdict(list), {}
    headers = 0
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        if ' GKARIEL GRAPHICS ' in line:
            headers += 1
        fields = dict(re.findall(r'(\w+)=([^\s]+)', line))
        if ' MODEL_DRAW ' in line:
            required = ('capture', 'frame', 'range', 'binding', 'kind', 'count',
                        'instances', 'topology', 'caller', 'callerRva', 'layout', 'vs', 'ps')
            if any(k not in fields for k in required):
                raise ValueError('Incomplete MODEL_DRAW row')
            frames[(int(fields['capture']), int(fields['frame']))].append(fields)
        elif ' MODEL_TRACE_FRAME ' in line:
            key = int(fields['capture']), int(fields['frame'])
            if key in summaries:
                raise ValueError('Duplicate frame summaries; do not concatenate logs')
            summaries[key] = fields
    if headers != 1:
        raise ValueError('Provide one complete log from one launch, with its header')
    return frames, summaries


def group_key(r):
    # Use only observed identity/dispatch context. Same group can contain many models.
    return tuple(r.get(k, '') for k in ('caller', 'layout', 'vs', 'ps', 'topology',
                                          'kind', 'stride', 'indexFmt', 'vertexMask'))


def inspect(frames, summaries, a, b):
    result = []
    data = []
    for cap in (a, b):
        keys = sorted(k for k in set(frames) | set(summaries) if k[0] == cap)
        if not keys:
            raise ValueError(f'Capture {cap} not found; set ModelTrace=1 and use F8')
        rows = []
        result.append(f'CAPTURE {cap}')
        for key in keys:
            rs = frames.get(key, [])
            su = summaries.get(key, {})
            counts = Counter(int(r['kind']) for r in rs)
            valid = [r for r in rs if int(r['kind']) & 1 and r.get('indexRangeValid') == '1']
            indices = sum(int(r['count']) * int(r['instances']) for r in valid)
            result.append(f'  frame {key[1]}: {len(rs)} recorded draws; '
                          f'indexed={counts[1]}, indexed instanced={counts[3]}; '
                          f'valid index submissions={indices}')
            if (not su or int(su.get('records', -1)) != len(rs) or
                    any(int(su.get(k, -1)) != 0 for k in ('dropped', 'opaque', 'unavailable'))):
                result.append('  WARNING: incomplete observation (cap / opaque draws / missing data / truncated frame).')
                if su:
                    result.append('  coverage: ' + ' '.join(f'{k}={su.get(k,"?")}' for k in ('records','dropped','opaque','unavailable')))
            rows.extend(rs)
        if not rows:
            raise ValueError(f'Capture {cap} has no geometry records')
        data.append(rows)
    sets = [set(r['range'] for r in rows) for rows in data]
    result += ['', f'Observed range identities: A={len(sets[0])}, B={len(sets[1])}, '
                   f'shared={len(sets[0] & sets[1])}, A-only={len(sets[0] - sets[1])}, B-only={len(sets[1] - sets[0])}.',
               'Identity hashes contain process-local pointer values; compare only within this launch.',
               'Index submissions include repeated passes and instances; NOT unique triangles or model complexity.']
    groups = []
    for rows in data:
        g = defaultdict(lambda: defaultdict(set))
        for r in rows:
            if r.get('indexRangeValid') == '1' and int(r['topology']) in (4, 5):
                g[group_key(r)][r['binding']].add(int(r['count']))
        groups.append(g)
    candidates = []
    for key in groups[0].keys() & groups[1].keys():
        ga, gb = groups[0][key], groups[1][key]
        for binding in ga.keys() & gb.keys():
            ca, cb = ga[binding], gb[binding]
            if ca != cb:
                candidates.append((len(ca ^ cb), key, binding, sorted(ca), sorted(cb)))
    result += ['', f'Candidate groups with same observed binding/dispatch and changed index-count sets: {len(candidates)}',
               'Possible causes: different draws in the same shared buffer, visibility, animation, effects, or LOD. No automatic patch.']
    for _, key, binding, ca, cb in sorted(candidates, key=lambda x: (-x[0],x[1],x[2]))[:20]:
        result.append(f'  caller={key[0]} layout={key[1]} binding={binding} countA={ca} countB={cb}')
    # A native LOD implementation may select a completely different buffer.
    # These groups are weaker: unrelated objects often use the same draw site.
    alternatives = []
    for key in groups[0].keys() & groups[1].keys():
        ga, gb = groups[0][key], groups[1][key]
        ca = sorted(set().union(*ga.values()))
        cb = sorted(set().union(*gb.values()))
        if not (ga.keys() & gb.keys()) and ca != cb:
            alternatives.append((key, ca, cb, len(ga), len(gb)))
    result += ['', f'Weaker candidates: shared dispatch group but entirely different bindings/count sets: {len(alternatives)}',
               'These can be unrelated objects using the same shader; never infer high/low mesh correspondence from this alone.']
    for key, ca, cb, na, nb in sorted(alternatives, key=lambda x: x[0])[:20]:
        result.append(f'  caller={key[0]} layout={key[1]} bindingCountA={na} bindingCountB={nb} countA={ca[:20]} countB={cb[:20]}')
    result.append('No proof of LOD from this report alone; model/camera linkage and native selection routine still required.')
    return '\n'.join(result)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('log')
    ap.add_argument('capture_a', type=int)
    ap.add_argument('capture_b', type=int)
    args = ap.parse_args()
    if args.capture_a == args.capture_b:
        ap.error('choose two different captures')
    try:
        print(inspect(*parse_log(args.log), args.capture_a, args.capture_b))
    except (OSError, ValueError, KeyError) as exc:
        ap.error(str(exc))

if __name__ == '__main__':
    main()
