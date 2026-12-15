"""Blender -b out/gen/plates_tripo_rig.blend --python blender/pp_loc.py -- A:B[:pose] ... [--shift Plate:dx,dy,dz ...] : where two plates overlap
(world box of the points of either inside the other, per pose), optionally with rigid rest-frame shifts applied to named plates (mirrored for _R)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
arg = sys.argv[sys.argv.index('--') + 1:]; fr = anim(); ob = bpy.data.objects; SH = {}
PO = dict(x.split('=') for x in arg if '=' in x); arg = [x for x in arg if '=' not in x]          # Plate=Part : try another carrier
if '--shift' in arg:
    i = arg.index('--shift')
    for s in arg[i + 1:]: n, v = s.split(':'); SH[n] = np.array([float(x) for x in v.split(',')])
    arg = arg[:i]
def geo(n):
    o = ob['GP_' + n]; V = np.array([v.co[:] for v in o.data.vertices]) + SH.get(n, 0.0)
    _, i = np.unique(np.floor(V / 1.5).astype(np.int64), axis=0, return_index=True)
    return PO.get(n, o['part']), V[i], BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons])
def inside(b, q):
    o, d, n = Vector(q), Vector((0.5773, 0.5774, 0.5773)), 0
    while n < 50:
        h = b.ray_cast(o, d, 500.0)
        if h[0] is None: break
        n += 1; o = h[0] + d * 1e-3
    return n % 2 == 1
def M(f, p): return np.array(f['M'][p]) if p in f['M'] else np.eye(4)
def xf(T, P): return P @ T[:3, :3].T + T[:3, 3]
for s in arg:
    a, b, *ps = s.split(':'); pa, Pa, Ba = geo(a); pb, Pb, Bb = geo(b); tot = 0; mn = 9.0; out = []
    for f in fr:
        if ps and f['name'] not in ps: continue
        Ta, Tb = M(f, pa), M(f, pb); W = []
        for P, T, T2, B in ((Pa, Ta, Tb, Bb), (Pb, Tb, Ta, Ba)):
            Wp = xf(T, P); Q = xf(np.linalg.inv(T2), Wp)
            for q, w in zip(Q, Wp):
                h = B.find_nearest(Vector(q), 2.0)
                if h[0] is None: continue
                mn = min(mn, h[3])
                if inside(B, q): W.append(w)
        tot += len(W)
        if W and (ps or len(W) >= 5): W = np.array(W); out.append((f['name'], len(W), W.min(0).round(0).tolist(), W.max(0).round(0).tolist()))
    print('LOC', a, b, 'shift', {k: v.tolist() for k, v in SH.items() if k in (a, b)}, 'inside total', tot, 'min gap', round(mn, 2))
    seen = set()
    for o_ in sorted(out, key=lambda r: -r[1]):
        if (o_[1], str(o_[2])) not in seen: seen.add((o_[1], str(o_[2]))); print('    ', o_)
