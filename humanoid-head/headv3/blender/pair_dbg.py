"""PAIR=A,B STATE=name blender -b --python blender/pair_dbg.py : where do two preview parts interpenetrate (vertices of each inside the other)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rig_mesh, export_anim; rig = rig_mesh.rig
A, B = os.environ['PAIR'].split(','); import json; st = json.loads(os.environ['STATEJSON']) if os.environ.get('STATEJSON') else dict(export_anim.states())[os.environ.get('STATE', 'rest')]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
ob = rig_mesh.build([A, B]); T = rig.poses(st); W = {}
for n, o in ob.items():
    M = np.array(T.get(n, np.eye(4))); V = np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
    W[n] = (V, BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]))
def inside(b, q):
    n = 0; o = Vector(q); d = Vector((0.577, 0.577, 0.577))
    while True:
        h = b.ray_cast(o, d, 1e4)
        if h[0] is None: return n % 2 == 1
        n += 1; o = h[0] + d * 1e-4
for x, y in ((A, B), (B, A)):
    P = [v for v in W[x][0] if inside(W[y][1], v)]
    print(f'{x} verts inside {y}: {len(P)}', np.round(np.array(P)[:8], 1).tolist() if P else '')
