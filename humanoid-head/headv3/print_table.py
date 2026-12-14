"""Print table for docs/ASSEMBLY.md: orientation = most pivot bores vertical (round holes), then least support.
Reads out/print_orient.json (audit_print, Fusion) + drc hole lists. Usage: python3 print_table.py > out/print_table.md"""
import json, collections
import drc, rig
O = json.load(open('out/print_orient.json'))
DIRS = {'-z': (0, 0, -1), '+z': (0, 0, 1), '-y': (0, -1, 0), '+y': (0, 1, 0), '-x': (-1, 0, 0), '+x': (1, 0, 0)}
MOD = dict((n, m) for m, ps in drc.MODULES for n in ps)
PROFILE = {'frame': 'B', 'lever': 'A', 'shell': 'C'}
FRAMES = ('Base', 'Core', 'EyeFrame', 'Forehead', 'Jaw', 'Cortex', 'Cheek', 'NoseSlider', 'BrowCSlider', 'BrowSlider', 'LipUpLever', 'LipCLever', 'GumUpper', 'SmileUp', 'SmileLow', 'TiltCrank')
SHELLS = ('Eye', 'EyeCap', 'LidUp', 'LidLow', 'Eyebrow', 'NoseTip', 'NoseBridge')
PETG = ('Base', 'Jaw', 'JawCrank', 'JawLink', 'JawCrank2', 'JawLink2')     # MG996R loads / warm servos
SOCK = ('TiltRod', 'SmileDrive')
# load-path / snap-feature overrides (review H1, H6): jaw floor down; Base on its bridge top; ball necks + socket axes in the layer plane
DOWN = {'Jaw': '-z', 'Base': '+z', 'TiltRod': '-y', 'SmileArm': '-z', 'SmileDrive': '-z'}
def prof(n):
    b = n[:-2] if n[-2:] in ('_L', '_R') else n
    if b in SHELLS: return 'C'
    if b in FRAMES: return 'B'
    return 'A'
rows = []
for n, p, ops in drc.variants():
    if n not in O: continue
    ax = [h['w'] for h in drc.hole_list(ops) if h['k'] in drc.PIVOT_K]
    r = O[n]; best = None
    maxbed = max(v[0] for v in r['others'].values())
    for d, (bed, over) in r['others'].items():
        if bed < max(20.0, 0.25 * maxbed): continue
        nv = sum(1 for w in ax if abs(rig.dot(w, DIRS[d])) > 0.95)
        key = (-nv, over)
        if best is None or key < best[0]: best = (key, d, bed, over, nv)
    if best is None: best = ((0, r['overhang_mm2']), r['down'], r['bed_mm2'], r['overhang_mm2'], 0)
    b = n[:-2] if n[-2:] in ('_L', '_R') else n
    if b in DOWN and DOWN[b] in r['others']:
        bd, ov = r['others'][DOWN[b]]; best = (None, DOWN[b], bd, ov, sum(1 for w in ax if abs(rig.dot(w, DIRS[DOWN[b]])) > 0.95))
    _, d, bed, over, nv = best
    mat = 'PETG' if b.startswith(PETG) else ('PLA Tough+/PETG if PLA cracks' if b in SOCK else 'PLA')
    sup = 'none' if over < 30 else ('a few' if over < 400 else 'tree')
    rows.append((MOD.get(b) or next((m for m, ps in drc.MODULES if any(b.startswith(x) for x in ps)), '?'), n, d, '%d/%d' % (nv, len(ax)), 'x'.join(str(int(v)) for v in r['size']), '%s (%d mm²)' % (sup, over), prof(n), mat))
order = [m for m, _ in drc.MODULES]
rows.sort(key=lambda x: (order.index(x[0]) if x[0] in order else 99, x[1]))
print('| module | part | down | pivot bores vertical | size mm | supports | profile | material |')
print('|---|---|---|---|---|---|---|---|')
for r in rows: print('| ' + ' | '.join(r) + ' |')
