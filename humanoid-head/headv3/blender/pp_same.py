"""Blender -b out/gen/plates_tripo_rig.blend --python blender/pp_same.py : plates on the SAME carrier never move against each other, so the
motion check skips them: this is their rest check. Per pair: points of either plate inside the other (deliberate printed bridges excepted)."""
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P = [o for o in bpy.data.objects if o.name.startswith('GP_')]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def inside(b, q):
    n = 0; o = Vector(q); d = Vector((0.577, 0.577, 0.577))
    while True:
        h = b.ray_cast(o, d)
        if h[0] is None: break
        n += 1; o = h[0] + d * 1e-3
    return n % 2 == 1
D = {o.name: (bvh(o), np.array([v.co[:] for v in o.data.vertices])) for o in P}; bad = 0
ST = {'Forehead', 'Cortex', 'Base', 'Core', 'Cheek_L', 'Cheek_R'}
for i, a in enumerate(P):
    for b in P[i + 1:]:
        if not (a['part'] == b['part'] or (a['part'] in ST and b['part'] in ST)) or a.name.endswith('_R') and b.name.endswith('_R'): continue
        Va, Vb = D[a.name][1], D[b.name][1]
        if (Va.min(0) > Vb.max(0)).any() or (Vb.min(0) > Va.max(0)).any(): continue
        if a.get('joined_to') == b.name[3:] or b.get('joined_to') == a.name[3:]: continue
        n = sum(1 for q in Va[((Va > Vb.min(0)) & (Va < Vb.max(0))).all(1)] if inside(D[b.name][0], q)) + sum(1 for q in Vb[((Vb > Va.min(0)) & (Vb < Va.max(0))).all(1)] if inside(D[a.name][0], q))
        if n: bad += 1; print('SAME', a.name[3:], b.name[3:], 'points inside', n)
print('SAME pairs touching:', bad)
