"""Blender -b --python blender/guide_target.py : plate guide = the anatomical target skin (out/blender/target_head.ply,
the face the v4 skeleton was fitted under), cropped to the face, outer skin only, lightly smoothed -> out/blender/face_guide.ply.
Prints every face node in plate-layout coords (az deg about x=0,y=CY; z) with its depth under the guide."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
CY = -40.0
reset()
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); o = bpy.context.selected_objects[0]
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); kill = []
for f in bm.faces:
    c = f.calc_center_median(); d = Vector((c.x, c.y - CY, 0))
    if d.length < 1e-6: kill.append(f); continue
    d.normalize(); hit = bvh.ray_cast(c + d * 150, -d, 250)
    if c.y < -45 or c.z < -185 or c.z > 110 or (hit[0] is not None and (hit[0] - c).length > 0.6): kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
bpy.ops.wm.ply_export(filepath=os.path.join(OUT, 'face_guide.ply'), export_normals=False, export_uv=False, export_colors='NONE')
g = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
for n in nodes():
    p = Vector(n['front_centre']); nv = Vector(n['normal']).normalized(); h = g.ray_cast(p + nv * 60, -nv, 120)
    dep = (h[0] - p).dot(nv) if h[0] else float('nan')
    print('NODE %-14s az %6.1f z %7.1f  depth %5.1f' % (n['part'], math.degrees(math.atan2(p.x, p.y - CY)), p.z, dep))
print('GUIDE verts', len(o.data.vertices))
