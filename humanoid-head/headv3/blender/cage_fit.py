"""Blender -b out/gen/plates_tripo_rig.blend --python blender/cage_fit.py
Cage (Cortex) hubs vs the mask: depth of every hub centre below the visible surface; hubs shallower than NEED are moved toward the cage centre.
Prints a CAGE_N table (model units) for rig.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import HERE; sys.path.insert(0, HERE); import rig
SC = rig.SC; NEED = 4.0 + 1.5 + rig.HUB_T * SC / 2 + 1.0; HC = Vector((0, -60, -20)); CTR = Vector(rig.CAGE_CTR) * SC; vs, fs = [], []
for o in bpy.data.collections['Plates'].objects:
    b = len(vs); vs += [v.co[:] for v in o.data.vertices]
    fs += [[b + i for i in p.vertices] for p in o.data.polygons if p.normal.dot((p.center - HC).normalized()) > 0.2]
bv = BVHTree.FromPolygons(vs, fs); out = {}
def depth(p):
    h = bv.find_nearest(p, 80.0)
    if h[0] is None: return None
    return (h[0] - p).length * (1 if (p - h[0]).dot(h[1]) < 0 else -1)
for k, m in rig.CAGE_N.items():
    p = Vector(m) * SC; d0 = depth(p); t = 0.0; ax = (CTR - p).normalized()
    while d0 is not None and depth(p + ax * t) is not None and depth(p + ax * t) < NEED and t < 30: t += 0.5
    q = (p + ax * t) / SC; out[k] = tuple(round(v, 1) for v in q)
    print('CAGE', k, 'depth', None if d0 is None else round(d0, 1), 'need', round(NEED, 1), 'move in', t, '->', out[k])
print('CAGE_N = dict(' + ', '.join('%s=%r' % kv for kv in out.items()) + ')')
