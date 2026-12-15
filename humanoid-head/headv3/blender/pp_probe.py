"""Blender -b out/gen/plates_tripo_rig.blend --python blender/pp_probe.py : for every plate-plate pair under limit, how deep and in how many poses.
Per pair: frames with contact, worst count of points of either plate inside the other, worst inside depth, rest-pose gap."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import OUT, anim
R = [r for r in json.load(open(os.path.join(OUT, 'plate_clearance.json'))) if r[1].startswith('GP_')]
fr = anim(); ob = bpy.data.objects
def pts(o):
    V = np.array([v.co[:] for v in o.data.vertices]); _, i = np.unique(np.floor(V / 1.5).astype(np.int64), axis=0, return_index=True); return V[i]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def inside(b, q):
    o, d, n = Vector(q), Vector((0.5773, 0.5774, 0.5773)), 0
    while n < 50:
        h = b.ray_cast(o, d, 500.0)
        if h[0] is None: break
        n += 1; o = h[0] + d * 1e-3
    return n % 2 == 1
def M(f, p): return np.array(f['M'][p]) if p in f['M'] else np.eye(4)
def xf(T, P): return P @ T[:3, :3].T + T[:3, 3]
C = {}
def get(n):
    if n not in C: o = ob[n]; C[n] = (o['part'], pts(o), bvh(o))
    return C[n]
for a, b, d0, fn, w in R:
    pa, Pa, Ba = get(a); pb, Pb, Bb = get(b); nf = 0; worst = (0, 0.0, ''); rest = None; per = []
    for f in fr:
        Ta, Tb = M(f, pa), M(f, pb); k = 0; dep = 0.0; mn = 9.0
        for P, T, T2, B in ((Pa, Ta, Tb, Bb), (Pb, Tb, Ta, Ba)):
            Q = xf(np.linalg.inv(T2), xf(T, P))
            for q in Q:
                h = B.find_nearest(Vector(q), 3.0)
                if h[0] is None: continue
                mn = min(mn, h[3])
                if h[3] < 2.0 and inside(B, q): k += 1; dep = max(dep, h[3])
        if k: per.append((f['name'], k))
        if f['name'] == 'rest': rest = (round(mn, 2), k)
        if mn < 0.8: nf += 1
        if (k, dep) > worst[:2]: worst = (k, round(dep, 2), f['name'])
    print('PP', a[3:], b[3:], 'parts', pa, pb, '| frames<0.8', nf, '/', len(fr), '| worst inside pts', worst, '| rest gap,inside', rest)
    print('   PER', per)
if '--try' in sys.argv:                                        # smallest rigid lift (along the plate's mean outward normal, as gen_plates lifts) of either plate that clears the pair in every pose
    def nrm(n):
        o = ob[n]; return np.array(sum((v.normal for v in o.data.vertices if v.normal.dot((v.co - Vector((0, -60, -20))).normalized()) > 0.5), Vector()).normalized())
    def score(a, b, sa, sb):
        pa, Pa, Ba = get(a); pb, Pb, Bb = get(b); da, db = nrm(a) * sa, nrm(b) * sb; k = 0; mn = 9.0
        for f in fr:
            Ta, Tb = M(f, pa), M(f, pb)
            for P, d1, T, T2, B, d2 in ((Pa, da, Ta, Tb, Bb, db), (Pb, db, Tb, Ta, Ba, da)):
                Q = xf(np.linalg.inv(T2), xf(T, P + d1)) - d2
                for q in Q:
                    h = B.find_nearest(Vector(q), 1.5)
                    if h[0] is None: continue
                    mn = min(mn, h[3])
                    if inside(B, q): k += 1
        return k, round(mn, 2)
    for a, b, *_ in R:
        out = []
        for who in (0, 1):
            for s in (1, 2, 3, 4, 5, -1, -2, -3, -4):
                k, mn = score(a, b, s if who == 0 else 0, s if who == 1 else 0)
                if k == 0 and mn >= 0.6: out.append(((a, b)[who][3:], s, mn))
        print('TRY', a[3:], b[3:], out[:8])
