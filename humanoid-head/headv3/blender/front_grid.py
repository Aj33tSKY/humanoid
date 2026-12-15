"""Blender -b --python blender/front_grid.py [-- side] : orthographic design view (front or side) of the target face + eyes +
skeleton + face nodes with a 10 mm grid (labels every 20) -> out/blender/design_front.png / design_side.png
Used to draw the mechanical plate outlines (blender/mech_plates.py) in front-view (x, z) / side-view (y, z) mm."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
from common import *
SIDE = '--' in sys.argv and 'side' in sys.argv[sys.argv.index('--') + 1:]
reset()
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); H = bpy.context.selected_objects[0]
H.data.materials.append(mat('skin', (0.85, 0.72, 0.62), 0.8))
sk = import_skeleton()
for n, o in sk.items():
    if not n.startswith(('Eye_', 'EyeCap_', 'LidUp_', 'LidLow_')): o.hide_render = True
    else: o.data.materials.clear(); o.data.materials.append(mat('eye', (0.95, 0.95, 0.97), 0.3))
nm = mat('node', (1.0, 0.35, 0.0), 0.4)
for nd in nodes():
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=5.2, depth=1.0, location=nd['front_centre'])
    o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(nd['normal']))
    o.location = Vector(nd['front_centre']) + Vector(nd['normal']) * 6; o.data.materials.append(nm)
gm, gm2 = mat('grid', (0.25, 0.25, 0.3), 1.0), mat('grid2', (0.0, 0.0, 0.0), 1.0)
D = 120.0
for v in range(-200, 141, 10):                      # horizontal lines (z)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D, v) if not SIDE else (D, -30, v))
    o = bpy.context.object; o.scale = ((300, 0.1, 0.25 if v % 50 else 0.6) if not SIDE else (0.1, 300, 0.25 if v % 50 else 0.6)); o.data.materials.append(gm2 if v == 0 else gm)
for u in range(-120, 121, 10):                      # vertical lines (x or y)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(u, D, -30) if not SIDE else (D, u, -30))
    o = bpy.context.object; o.scale = ((0.25 if u % 50 else 0.6, 0.1, 400) if not SIDE else (0.1, 0.25 if u % 50 else 0.6, 400)); o.data.materials.append(gm2 if u == 0 else gm)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 300; c = bpy.data.objects.new('c', cam); bpy.context.scene.collection.objects.link(c)
if SIDE: c.location = (400, -30, -30); c.rotation_euler = (math.radians(90), 0, math.radians(90))
else: c.location = (0, 400, -30); c.rotation_euler = (math.radians(90), 0, math.radians(180))
render_setup(1200, 1200); bpy.context.scene.display.shading.show_shadows = False
render(c, os.path.join(OUT, 'design_side.png' if SIDE else 'design_front.png'))
print('px per mm', 1200 / 300.0)
