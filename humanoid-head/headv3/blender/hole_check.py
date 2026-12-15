"""Blender -b out/gen/plates_tripo_rig.blend --python blender/hole_check.py
Every screw point in mounts.json must be a real through hole: a ray from the node's front centre out along the node axis must leave its plate untouched
(the plate's hole is around it). Also reports how far the plate's back face is from the node (contact)."""
import bpy, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); dg = bpy.context.evaluated_depsgraph_get()
ND = json.load(open(os.path.join(H, 'out', 'face_nodes.json')))['nodes']; bad = 0
for r in json.load(open(os.path.join(H, 'out', 'gen', 'mounts.json'))):
    if not r['plate']: continue
    o = bpy.data.objects['GP_' + r['plate']]; me = o.evaluated_get(dg).to_mesh(); W = o.matrix_world
    bv = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    n = ND[r['node']]; c = Vector(n['front_centre']); a = Vector(n['normal']).normalized()
    h = bv.ray_cast(c - a * 2.0, a, 25.0); near = bv.find_nearest(c, 30.0)
    ok = h[0] is None; bad += not ok
    if not ok or near[3] > 3.0: print('HOLE', r['plate'], 'node', r['node'], r['part'], 'OK' if ok else 'NO HOLE (plate hit %.1f mm out)' % (h[3] - 2.0), 'plate-to-node %.1f mm' % near[3])
print('HOLE checked', sum(1 for r in json.load(open(os.path.join(H, 'out', 'gen', 'mounts.json'))) if r['plate']), 'missing', bad)
