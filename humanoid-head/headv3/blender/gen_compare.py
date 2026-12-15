"""Blender -b --factory-startup --python blender/gen_compare.py -- name  : clay front + 3/4 renders of reference_material/gen/<name>.glb"""
import bpy, os, sys, math
from mathutils import Vector
name = sys.argv[sys.argv.index('--') + 1]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'gen')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'reference_material', 'gen', name + '.glb'))
ms = [o for o in bpy.data.objects if o.type == 'MESH']; lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3); nv = 0
for o in ms:
    nv += len(o.data.vertices)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
print('CMP', name, 'objects', len(ms), 'verts', nv, 'bbox', [round(v, 2) for v in lo], [round(v, 2) for v in hi])
ctr = (lo + hi) / 2; size = max(hi - lo); s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading
sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.78); sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True
s.render.resolution_x, s.render.resolution_y = 900, 1200; w = bpy.data.worlds.new('w'); s.world = w; w.color = (0.75, 0.77, 0.8)
for n, d in dict(a=(0, -1, 0), b=(-0.64, -0.77, 0.1), c=(1, 0, 0), d=(0, 1, 0)).items():
    cam = bpy.data.cameras.new(n); cam.type = 'ORTHO'; cam.ortho_scale = size * 1.05; o = bpy.data.objects.new(n, cam); s.collection.objects.link(o)
    o.location = ctr + Vector(d).normalized() * size * 3; o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = size * 10
    s.camera = o; s.render.filepath = os.path.join(OUT, f'cmp_{name}_{n}.png'); bpy.ops.render.render(write_still=True)
