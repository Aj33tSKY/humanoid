"""Blender -b out/blender/plates.blend --python blender/check_plates.py : motion proof for the face plates.
Every plate rides its part through all frames of blender_anim.json; reports min distance plate<->plate (different parts)
and plate<->skeleton (other parts) under LIMIT mm.  -> out/blender/plate_clearance.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from common import HERE, OUT, anim
LIMIT = 1.0          # plate <-> skeleton
LIMIT_PP = 0.8       # plate <-> plate (2 mm plates, 0.8 mm air)
fr = anim()
plates = [o for o in bpy.data.collections['Plates'].objects]
skel = [o for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_')]
def local_pts(o, voxel=1.5):
    V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    _, i = np.unique(np.floor(V / voxel).astype(np.int64), axis=0, return_index=True); return V[i]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def inside(b, q, D=(0.5773, 0.5774, 0.5773)):
    o, d, n = Vector(q), Vector(D), 0
    while n < 50:
        h = b.ray_cast(o, d, 500.0)
        if h[0] is None: break
        n += 1; o = h[0] + d * 1e-3
    return n % 2 == 1
def aabb(P): return P.min(0), P.max(0)
PL = {p.name: dict(part=p['part'], pts=local_pts(p), bvh=bvh(p)) for p in plates}
for k in PL: PL[k]['box'] = (PL[k]['pts'].min(0) - 1.5, PL[k]['pts'].max(0) + 1.5)
SK = {o.name: dict(bvh=bvh(o), box=np.array([v.co[:] for v in o.data.vertices])) for o in skel}
for k in SK: B = SK[k]['box']; SK[k]['box'] = np.array([[B[:, 0].min(), B[:, 1].min(), B[:, 2].min()], [B[:, 0].max(), B[:, 1].max(), B[:, 2].max()]])
LIPS = ('LipUp', 'LipUpC', 'LipLow', 'LipLowC', 'LipUpLever', 'LipCLever')
def lipish(n):
    n = n[3:] if n.startswith(('FP_', 'GP_')) else n; n = n[:-2] if n.endswith(('_L', '_R')) else n; return n in LIPS
def _rest_c(p):
    V = np.empty(len(p.data.vertices) * 3); p.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    az = np.degrees(np.arctan2(np.abs(V[:, 0]), V[:, 1] + 40.0)); return [float(az.mean()), float(V[:, 2].mean())]
json.dump({p.name: dict(part=p['part'], c=_rest_c(p)) for p in plates}, open(os.path.join(OUT, 'plate_parts.json'), 'w'))
try: _SN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'gen', 'static_nodes.json')))
except Exception: _SN = []
SNODE = {}
for _m in _SN: SNODE.setdefault(('GP_' + _m['plate'], _m.get('obj', _m['part'])), []).append(_m['new'])
def not_seat(plate, part, W):
    """mask of world points that are NOT at one of this static plate's own screw seats on that fixed part"""
    k = SNODE.get((plate, part)); m = np.ones(len(W), bool)
    if k:
        for c in k: m &= np.linalg.norm(W - np.array(c), axis=1) > 11.0
    return m
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
def xf(T, P): return P @ T[:3, :3].T + T[:3, 3]
def corners(b): return np.array([[x, y, z] for x in b[:, 0] for y in b[:, 1] for z in b[:, 2]])
res = {}
import math
def note(key, d, frame, w):
    if d < res.get(key, (9e9,))[0]:
        res[key] = (round(d, 2), frame, [round(math.degrees(math.atan2(w[0], w[1] + 40.0)), 1), round(float(w[2]), 1), round(float(w[0]), 1), round(float(w[1]), 1)])
for f in fr:
    W = {n: xf(M(f, d['part']), d['pts']) for n, d in PL.items()}
    for n, d in PL.items():
        if n.endswith('_R'): continue                                   # mirror symmetric: the _L and centre plates cover every pair
        P = W[n]; lo, hi = aabb(P); lo, hi = lo - LIMIT, hi + LIMIT
        # plate vs skeleton
        for s, sd in SK.items():
            if s == d['part']: continue
            T = M(f, s); C = xf(T, corners(sd['box'])); clo, chi = C.min(0), C.max(0)
            if (clo > hi).any() or (chi < lo).any(): continue
            Ti = np.linalg.inv(T); Q = xf(Ti, P); mk = ((Q > sd['box'][0] - LIMIT) & (Q < sd['box'][1] + LIMIT)).all(1) & not_seat(n, s, P)      # only points inside the part's own box (+limit) can be near it
            for q, w in zip(Q[mk], P[mk]):
                h = sd['bvh'].find_nearest(Vector(q), LIMIT + 8.0)
                if h[0] is None: continue
                sg = h[3] if (Vector(q) - h[0]).dot(h[1]) >= 0 or not inside(sd['bvh'], q) else -h[3]   # < 0: inside (normal sign confirmed by ray parity: thin shells)
                if sg < LIMIT and not (f['name'] == 'grid1' and lipish(n) and lipish(s)): note((n, s), sg, f['name'], w)   # grid1 lips: software interlock
        # plate vs plate (other parts), each pair once
        for m, e in PL.items():
            if m == n or e['part'] == d['part'] or (not m.endswith('_R') and m < n) or (m.endswith('_R') and not n.endswith('_L')): continue
            lo2, hi2 = aabb(W[m])
            if (lo2 > hi).any() or (hi2 < lo).any(): continue
            Ti = np.linalg.inv(M(f, e['part'])); Q = xf(Ti, P); mk = ((Q > e['box'][0] - LIMIT_PP) & (Q < e['box'][1] + LIMIT_PP)).all(1)
            for q, w in zip(Q[mk], P[mk]):
                h = e['bvh'].find_nearest(Vector(q), LIMIT_PP)
                if h[0] is not None and not (f['name'] == 'grid1' and lipish(n) and lipish(m)): note((n, m), h[3], f['name'], w)
out = sorted(([a, b, d, fn, w] for (a, b), (d, fn, w) in res.items()), key=lambda r: (r[0], r[2]))
json.dump(out, open(os.path.join(OUT, 'plate_clearance.json'), 'w'), indent=0)
print('CLEARANCE pairs under', LIMIT, 'mm:', len(out))
for r in out: print('  ', r)
