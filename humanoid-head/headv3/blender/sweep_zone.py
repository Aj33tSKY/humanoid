"""Blender -b out/gen/head_anim.blend --python blender/sweep_zone.py -- PLATE PART axis,axis,axis [n]
Where in PART's own frame does PLATE come within 0.8 mm (or inside) over a grid of the given axes: the zone to cut / trim."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, itertools, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig
a = sys.argv[sys.argv.index('--') + 1:]; A, B = a[:2]; axes = a[2].split(','); n = int(a[3]) if len(a) > 3 and a[3].isdigit() else 6; sc = bpy.context.scene
sc.frame_set(next(m.frame for m in sc.timeline_markers if m.name == 'rest'))
REB = [x[1:] for x in a if x.startswith('+')]
def get(nm):
    if nm in REB: o = rig_mesh.build([nm])[nm]; V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); return V, BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), nm
    o = bpy.data.objects[nm]; V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); car = o.parent.name if o.parent and o.parent.type == 'MESH' else nm
    return V, BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), car
(VA, TA, CA), (VB, TB, CB) = get(A), get(B); I = np.eye(4); R = rig.RANGE; NEED = 0.8
def inside(tr, q):
    for dv in (Vector((0.5377, 0.6917, 0.4821)), Vector((-0.3015, 0.3015, -0.9045))):
        k = 0; o = Vector(q)
        while k < 64:
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            k += 1; o = h[0] + dv * 1e-4
        if k % 2 == 0: return False
    return True
hitB = []; hitA = {}; worst = (9, None)
for vals in itertools.product(*[np.linspace(R[k][0], R[k][1], n) for k in axes]):
    st = dict(zip(axes, map(float, vals))); T = rig.poses(st); Mx = np.linalg.inv(np.array(T.get(CB, I))) @ np.array(T.get(CA, I)); Q = VA @ Mx[:3, :3].T + Mx[:3, 3]
    lo, hi = VB.min(0) - 2, VB.max(0) + 2
    for vi in np.nonzero(((Q > lo) & (Q < hi)).all(1))[0]:
        h = TB.find_nearest(tuple(Q[vi]), 4.0)
        if h[0] is None: continue
        ins = (Q[vi] - np.array(h[0])) @ np.array(h[1]) < -1e-6 and inside(TB, Q[vi]); d = -h[3] if ins else h[3]
        if d < NEED:
            hitB.append(tuple(h[0]) + (d,)); hitA[vi] = min(hitA.get(vi, 9), d)
            if d < worst[0]: worst = (d, {k: round(v, 1) for k, v in st.items()})
H = np.array(hitB) if hitB else np.zeros((0, 4)); print('ZONE', A, 'vs', B, 'poses', n ** len(axes), 'near/inside samples', len(H), 'worst', worst)
if len(H):
    print('ZONE on', B, '(rest frame, MODEL units) box', (H[:, :3].min(0) / 1.2).round(1), (H[:, :3].max(0) / 1.2).round(1))
    for z0 in np.arange(np.floor(H[:, 2].min() / 6) * 6, H[:, 2].max(), 6.0):
        S = H[(H[:, 2] >= z0) & (H[:, 2] < z0 + 6)]
        if len(S): print(f'ZONE   z {z0 / 1.2:7.1f}..{(z0 + 6) / 1.2:7.1f} model: x {S[:, 0].min() / 1.2:6.1f}..{S[:, 0].max() / 1.2:6.1f}  y {S[:, 1].min() / 1.2:6.1f}..{S[:, 1].max() / 1.2:6.1f}  deepest {S[:, 3].min():5.2f}  n {len(S)}')
    PA = VA[list(hitA)]; dA = np.array(list(hitA.values())); print('ZONE on', A, '(rest, mm) verts', len(PA), 'of', len(VA), 'box', PA.min(0).round(1), PA.max(0).round(1), 'plate box', VA.min(0).round(1), VA.max(0).round(1), 'verts inside at some pose', int((dA < 0).sum()))
    json.dump(dict(plate=[list(map(float, p)) + [float(d)] for p, d in zip(PA, dA)]), open(os.path.join(rig_mesh.HERE, 'out', 'sweep_zone.json'), 'w'))
