"""render the target head (out/blender/target_head.ply) alone and with the rest skeleton (preview) -> out/blender/target_*.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from common import *
import rig_mesh
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); h = bpy.context.selected_objects[0]; h.data.materials.append(mat('skin', (0.8, 0.78, 0.75), 0.6))
render_setup(); sh = bpy.context.scene.display.shading; sh.light = 'MATCAP'
cams = dict(front=(0, 620, -40), side=(620, -40, -40), three_q=(430, 440, -10))
for k, loc in cams.items(): render(camera('t_' + k, loc, target=(0, -40, -40), lens=50), os.path.join(OUT, f'target_{k}.png'))
sk = rig_mesh.build(); m = mat('skeleton', (0.05, 0.05, 0.055), 0.5)
for o in sk.values(): o.data.materials.append(m)
h.display_type = 'WIRE' if os.environ.get('WIRE') else 'SOLID'; h.color = (1, 1, 1, 0.35)
bpy.context.scene.display.shading.show_xray = True; bpy.context.scene.display.shading.xray_alpha = 0.6
for k in ('front', 'side'): render(bpy.data.objects['t_' + k], os.path.join(OUT, f'target_skel_{k}.png'))
