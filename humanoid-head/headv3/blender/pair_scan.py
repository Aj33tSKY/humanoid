"""Blender -b out/gen/head_anim.blend --python blender/pair_scan.py -- A B axis1 axis2 [n] [other=value ...] [+Name ...]
Gap (mm, negative = inside) between two parts over an n x n grid of two axes: shows WHERE in the range a pair gets close."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def inside(tr, q):
    """q inside the closed mesh of tree tr: an odd number of crossings along two different rays (the nearest face's normal alone
    is wrong beside an edge)"""
    for dv in (Vector((0.5377, 0.6917, 0.4821)), Vector((-0.3015, 0.3015, -0.9045))):
        n = 0; o = Vector(q)
        while n < 64:
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            n += 1; o = h[0] + dv * 1e-4
        if n % 2 == 0: return False
    return True
import rig_mesh; rig = rig_mesh.rig
a = sys.argv[sys.argv.index('--') + 1:]; A, B, k1, k2 = a[:4]; n = int(a[4]) if len(a) > 4 and a[4].isdigit() else 7
fix = {}; sc = bpy.context.scene
sc.frame_set(next(m.frame for m in sc.timeline_markers if m.name == 'rest'))
REB = [x[1:] for x in a if x.startswith('+')]            # +Name: rebuild that skeleton part from rig.py (try a change without the whole pipeline)
def get(nm):
    o = bpy.data.objects[nm]
    if nm in REB: car = nm; o = rig_mesh.build([nm])[nm]; V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); return V, BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), car
    o = bpy.data.objects[nm]; V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); car = o.parent.name if o.parent and o.parent.type == 'MESH' else nm
    return V, BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), car
LIFT = {x[1:].split('=')[0]: float(x.split('=')[1]) for x in a if x.startswith('^')}      # ^GP_Name=mm: try a plate standing that much prouder (along its own face normal)
ROT = {x[1:].split('=')[0]: tuple(float(v) for v in x.split('=')[1].split(',')) for x in a if x.startswith('%')}
fix = {x.split('=')[0]: float(x.split('=')[1]) for x in a if '=' in x and x[0] not in '^%'}
def get2(nm):
    V, T, car = get(nm)
    if nm in LIFT:
        o = bpy.data.objects[nm]; W = o.matrix_world.to_3x3(); from mathutils import Vector
        nrm = sum((W @ v.normal for v in o.data.vertices if (W @ v.normal).dot(((o.matrix_world @ v.co) - Vector((0, -60, -20))).normalized()) > 0.5), Vector()).normalized()
        V = V + np.array(nrm) * LIFT[nm]; T = BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons])
    if nm in ROT:                                              # %GP_Name=deg,px,pz: front-view turn about a pivot (as widen json 'rot'; + lifts the outer end)
        import math
        a_, px_, pz_ = ROT[nm]; sg_ = -1.0 if nm.endswith('_R') else 1.0; ca_, sa_ = math.cos(math.radians(a_)), math.sin(math.radians(a_)); ux_, uz_ = sg_ * V[:, 0] - px_, V[:, 2] - pz_
        V = V.copy(); V[:, 0] = sg_ * (px_ + ux_ * ca_ - uz_ * sa_); V[:, 2] = pz_ + ux_ * sa_ + uz_ * ca_; T = BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in bpy.data.objects[nm].data.polygons])
        print('SCAN box', nm, V.min(0).round(1), V.max(0).round(1))
    return V, T, car
(VA, TA, CA), (VB, TB, CB) = get2(A), get2(B); I = np.eye(4); R = rig.RANGE
def gap(st):
    T = rig.poses(st); Ma = np.array(T.get(CA, I)); Mb = np.array(T.get(CB, I)); best = 9.0
    for V, tr, Mx in ((VA, TB, np.linalg.inv(Mb) @ Ma), (VB, TA, np.linalg.inv(Ma) @ Mb)):
        Q = V @ Mx[:3, :3].T + Mx[:3, 3]
        for q in Q:
            h = tr.find_nearest(tuple(q), max(best, 0.05) if best > 0 else 3.0)
            if h[0] is None: continue
            d = -h[3] if ((q - np.array(h[0])) @ np.array(h[1]) < -1e-6 and inside(tr, q)) else h[3]
            if d < best: best = d
    return best
v1 = np.linspace(R[k1][0], R[k1][1], n); v2 = np.linspace(R[k2][0], R[k2][1], n)
print('SCAN', A, B, 'rows', k1, 'cols', k2, fix); print('SCAN        ' + ' '.join(f'{x:6.1f}' for x in v2))
for x in v1: print(f'SCAN {x:6.1f} ' + ' '.join(f'{gap(dict(fix, **{k1: x, k2: y})):6.2f}' for y in v2))
