"""Blender -b --factory-startup --python blender/gen_inspect.py : import the generated reference head, report, render clay views"""
import bpy, os, math, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'gen'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'reference_material', 'gen', 'head_gen.glb'))
ms = [o for o in bpy.data.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3); nv = nf = 0
for o in ms:
    nv += len(o.data.vertices); nf += len(o.data.polygons)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
print('GEN objects', len(ms), 'verts', nv, 'faces', nf, 'bbox', [round(v, 3) for v in lo], [round(v, 3) for v in hi], 'mats', len(bpy.data.materials), 'images', len(bpy.data.images))
for o in ms[:12]: print('  ', o.name, len(o.data.vertices))
ctr = (lo + hi) / 2; size = max(hi - lo)
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.78)
sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; s.render.resolution_x = s.render.resolution_y = 1100
w = bpy.data.worlds.new('w'); s.world = w; w.color = (0.75, 0.77, 0.8)
def shot(name, d):
    cam = bpy.data.cameras.new(name); cam.type = 'ORTHO'; cam.ortho_scale = size * 1.15; o = bpy.data.objects.new(name, cam); s.collection.objects.link(o)
    o.location = ctr + Vector(d) * size * 3; o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Z' if abs(d[2]) < 0.9 else 'Y').to_euler(); cam.clip_end = size * 10
    s.camera = o; s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
def shot(name, d, sc=0.75):
    cam = bpy.data.cameras.new(name); cam.type = 'ORTHO'; cam.ortho_scale = size * sc; o = bpy.data.objects.new(name, cam); s.collection.objects.link(o)
    tgt = ctr + Vector((0, 0, -0.02 * size)); o.location = tgt + Vector(d).normalized() * size * 3; o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = size * 10
    s.camera = o; s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
s.render.resolution_x, s.render.resolution_y = 1000, 1400
for n, d in dict(front=(0, -1, 0), q_r=(-0.64, -0.77, 0.1), q_l=(0.64, -0.77, 0.1), side_r=(-1, -0.05, 0), low=(-0.3, -0.85, -0.45)).items(): shot('g_' + n, d)
