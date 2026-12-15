"""Blender -b out/gen/plates_tripo_rig.blend --python blender/sweep_mask.py -- JawFront[,Plate2] : swept-clearance outline, computed in one pass.
Every vertex of the (untrimmed) plate rides its carrier through all key poses; a vertex that comes within CLR of any other skeleton part, or within
CLR_PP of / inside a plate on another carrier, is marked. The marked points, in the plate's own view coordinates (attributes pu, pv written by
gen_plates), go to out/gen/sweep_<Plate>_L.npz; plates_fit removes that region from the outline (spec 'sweep'). Seconds, no iteration."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import HERE, anim
CLR, CLR_PP = 1.2, 1.0
t0 = time.time(); fr = anim(); ob = bpy.data.objects; GEN = os.path.join(HERE, 'out', 'gen')
def co(o): V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); return V.reshape(-1, 3)
def bvh(o, V=None): V = co(o) if V is None else V; return BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), V.min(0), V.max(0)
def M(f, p): return np.array(f['M'][p]) if p in f['M'] else np.eye(4)
def inside(b, q):
    o, d, n = Vector(q), Vector((0.5773, 0.5774, 0.5773)), 0
    while n < 50:
        h = b.ray_cast(o, d, 500.0)
        if h[0] is None: break
        n += 1; o = h[0] + d * 1e-3
    return n % 2 == 1
if '--clr' in sys.argv: CLR_PP = float(sys.argv[sys.argv.index('--clr') + 1])      # wider plate-plate margin for this run
OBS = [(o.name, o.name, CLR) + bvh(o) for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_')]
OBS += [(o.name, o['part'], CLR_PP) + bvh(o) for o in ob if o.name.startswith('GP_')]
if '--vs' in sys.argv: _vs = sys.argv[sys.argv.index('--vs') + 1].split(','); OBS = [q for q in OBS if any((k[1:] == q[0]) if k.startswith('=') else (k in q[0]) for k in _vs)]      # only these obstacles make the plate yield
for nm in sys.argv[sys.argv.index('--') + 1].split(','):
    o = ob['GP_' + nm + '_L']; car = o['part']; V = co(o); a = o.data.attributes
    pu = np.empty(len(V)); pv = np.empty(len(V)); a['pu'].data.foreach_get('value', pu); a['pv'].data.foreach_get('value', pv)
    if '--dx' in sys.argv:                                     # offset search: marked points per outward offset (x), one line each, nothing written
        V0 = V.copy()
        for dx in [float(x) for x in sys.argv[sys.argv.index('--dx') + 1].split(',')]:
            V = V0 + (np.array(sum((v.normal for v in o.data.vertices if v.normal.dot((v.co - Vector((0, -60, -20))).normalized()) > 0.5), Vector()).normalized()) * dx if '--normal' in sys.argv else np.array((dx, 0.0, 0.0))); bad = np.zeros(len(V), bool); who = {}
            for f in fr:
                Tc = M(f, car); W = V @ Tc[:3, :3].T + Tc[:3, 3]; lo, hi = W.min(0), W.max(0)
                for name, part, clr, b, blo, bhi in OBS:
                    if part == car or name == o.name: continue
                    Tp = M(f, part); Ti = np.linalg.inv(Tp); Q = W @ Ti[:3, :3].T + Ti[:3, 3]
                    m = ((Q > blo - clr) & (Q < bhi + clr)).all(1) & ~bad
                    for i in np.nonzero(m)[0]:
                        if b.find_nearest(Vector(Q[i]), clr)[0] is not None or inside(b, Q[i]): bad[i] = True; who[name] = who.get(name, 0) + 1
            print('SWEEP', nm, 'dx', dx, 'marked', int(bad.sum()), 'of', len(V), dict(sorted(who.items(), key=lambda kv: -kv[1])[:6]))
        continue
    bad = np.zeros(len(V), bool); who = {}; src = np.zeros(len(V), int); NAMES = [q[0] for q in OBS]
    for f in fr:
        Tc = M(f, car); W = V @ Tc[:3, :3].T + Tc[:3, 3]; lo, hi = W.min(0), W.max(0)
        for name, part, clr, b, blo, bhi in OBS:
            if part == car or name == o.name: continue
            Tp = M(f, part); C = np.array([[x, y, z] for x in (blo[0], bhi[0]) for y in (blo[1], bhi[1]) for z in (blo[2], bhi[2])]) @ Tp[:3, :3].T + Tp[:3, 3]
            if (C.min(0) > hi + clr).any() or (C.max(0) < lo - clr).any(): continue
            Ti = np.linalg.inv(Tp); Q = W @ Ti[:3, :3].T + Ti[:3, 3]
            m = ((Q > blo - clr) & (Q < bhi + clr)).all(1) & ~bad
            for i in np.nonzero(m)[0]:
                if b.find_nearest(Vector(Q[i]), clr)[0] is not None or inside(b, Q[i]): bad[i] = True; src[i] = NAMES.index(name); who[name] = who.get(name, 0) + 1
    Wb = V[bad]; print('SWEEP box of marked', Wb.min(0).round(0), Wb.max(0).round(0)) if bad.any() else None
    if '--dry' in sys.argv: print('SWEEP', nm, 'marked', int(bad.sum()), who); continue
    np.savez(os.path.join(GEN, f'sweep_{nm}_L.npz'), uv=np.c_[pu[bad], pv[bad]], src=src[bad], all=np.c_[pu, pv])      # src: which neighbour marked each point (one straight cut per neighbour)
    print('SWEEP', nm, 'verts', len(V), 'marked', int(bad.sum()), dict(sorted(who.items(), key=lambda kv: -kv[1])[:8]), 'in', round(time.time() - t0, 1), 's')
