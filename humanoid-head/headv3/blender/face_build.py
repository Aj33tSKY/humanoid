"""Blender -b --python blender/face_build.py : fit the CC0 head to the skeleton, render overlay"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_fit import *
reset(); o, _ = load_base(); fit(o, report=False)
sk = import_skeleton(); P = skeleton_points(sk); print('skeleton pts', len(P))
for it in range(3):
    keepout_radial(o, P); rep = node_fix(o)
keepout_radial(o, P); node_fix(o, report=True); keepout_radial(o, P); check_clear(o, P)
o.data.materials.append(mat('skin', (0.85, 0.85, 0.83), 0.7))
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth()
render_setup(); sh = bpy.context.scene.display.shading; sh.light = 'MATCAP'
for k, loc in CAMS.items(): render(camera(k, loc), os.path.join(OUT, f'face_{k}.png'))
o.hide_render = False
# x-ray style: face semi-transparent over skeleton
sh.show_xray = True; sh.xray_alpha = 0.55
render(bpy.data.objects['three_q'], os.path.join(OUT, 'face_xray_three_q.png')); render(bpy.data.objects['side'], os.path.join(OUT, 'face_xray_side.png'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'face_fit.blend')); print('DONE')
