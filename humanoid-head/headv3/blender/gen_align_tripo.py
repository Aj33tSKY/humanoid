"""Blender -b out/gen/raw_head_tripo.blend --python blender/gen_align_tripo.py
Tripo mesh (already turned to face +Y) -> rig frame (mm; eye centres (+-44.9, 0, 0); plated side at +x). Iris centres read off out/gen/probe_tripo.png."""
import bpy, os, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = os.path.dirname(bpy.data.filepath); o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; EXH, ER = 44.9, 16.8
IR = [(-0.035, 0.021), (0.229, 0.018)]                       # iris centres (x, z) raw units
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
def apex(x, z): return max(bvh.ray_cast(Vector((x + dx, 5, z + dz)), Vector((0, -1, 0)), 10)[0].y for dx in (-0.004, 0, 0.004) for dz in (-0.004, 0, 0.004))
s = 2 * EXH / (IR[1][0] - IR[0][0]); ya = [apex(*p) for p in IR]; print('TRIPO scale', round(s, 1), 'iris apex y (mm)', [round(v * s, 1) for v in ya])
yaw = math.atan2((ya[1] - ya[0]), (IR[1][0] - IR[0][0])); print('yaw from iris depths deg', round(math.degrees(yaw), 1))
mid = Vector(((IR[0][0] + IR[1][0]) / 2, (ya[0] + ya[1]) / 2 - ER / s, (IR[0][1] + IR[1][1]) / 2))
o.matrix_world = Matrix.Scale(s, 4) @ Matrix.Rotation(-yaw, 4, 'Z') @ Matrix.Translation(-mid)
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.name = 'GenHead'
V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); print('ALIGNED verts', len(V), 'bbox', np.round(V.min(0), 1), np.round(V.max(0), 1))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'tripo_aligned.blend'))
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.82, 0.82, 0.8)
sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sc.render.resolution_x = sc.render.resolution_y = 1200
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.75, 0.77, 0.8)
for name, yw in (('tr_front', 0), ('tr_yaw15', 15), ('tr_yaw45', 45), ('tr_side', 90)):
    cam = bpy.data.cameras.new(name); cam.type = 'ORTHO'; cam.ortho_scale = 300; c = bpy.data.objects.new(name, cam); sc.collection.objects.link(c)
    a = math.radians(yw); tgt = Vector((0, 0, -30)); c.location = tgt + Vector((math.sin(a), math.cos(a), 0)) * 600; c.rotation_euler = (tgt - c.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = 3000
    sc.camera = c; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
