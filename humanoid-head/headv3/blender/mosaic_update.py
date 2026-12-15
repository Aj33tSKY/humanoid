"""python3 blender/mosaic_update.py : plate<->plate contacts from check_plates -> widen the shared mosaic edge nearest the
contact (seam edge: wider seam; overlap edge: deeper step + wider band).  -> out/blender/mosaic_extra.json"""
import json, os, sys, math
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(H, 'out', 'blender'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location('mosaic_np', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mosaic.py'))
src = open(spec.origin).read().replace('import numpy as np', 'np = None')          # system python: no numpy needed here
M = {'__file__': spec.origin}; exec(compile(src, 'mosaic', 'exec'), M)
PL = M['plates'](); E = M['edges'](PL); vert = M['vert']
res = json.load(open(os.path.join(OUT, 'plate_clearance.json')))
XF = os.path.join(OUT, 'mosaic_extra.json'); X = json.load(open(XF)) if os.path.exists(XF) else {}
def key(e): return '-'.join(sorted(n.rstrip('~') for n in e))
def segd(p, a, b):
    ax, az_ = b[0] - a[0], b[1] - a[1]; l2 = ax * ax + az_ * az_ or 1e-9
    t = max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * az_) / l2)); return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * az_)
n = 0; miss = []
for a, b, d, fr, w in res:
    if not (a.startswith('FP_') and b.startswith('FP_')): continue
    A, B = a[3:], b[3:]; p = (w[0], w[1])
    cand = [e for e, u in E.items() if {k for k, _ in u} == {A, B}]
    if not cand:                                  # meet only at a corner: edges of either plate at a vertex they share
        sv = set(PL[A]['verts']) & set(PL[B]['verts'])
        cand = [e for e, u in E.items() if len(u) == 2 and e & sv and ({k for k, _ in u} & {A, B})]
    if not cand: miss.append((A, B)); continue
    e = min(cand, key=lambda e: segd(p, vert(sorted(e)[0]), vert(sorted(e)[1])))
    k = key(e); X[k] = round(X.get(k, 0.0) + max(0.6, 1.4 - d), 2); n += 1
json.dump(X, open(XF, 'w'), indent=0)
print('MOSAIC widened', n, 'edges; no shared edge:', sorted(set(miss)))
