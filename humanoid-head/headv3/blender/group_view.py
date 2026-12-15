"""GROUP=brow|smile [STATE=name] [SKIN=1]: close-up renders of one mechanism group (current rig.py preview meshes)
-> out/blender/grp_{group}_{view}.png. Parts coloured per name; optional translucent target skin."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Matrix, Vector
from common import *
import rig_mesh; rig = rig_mesh.rig
import export_anim
G = os.environ.get('GROUP', 'brow')
SETS = dict(brow=(('Eyebrow', 'BrowSlider', 'BrowCSlider', 'BrowArm', 'BrowLink', 'BrowCArm', 'BrowCLink', 'GuideRods', 'Forehead', 'Eye_', 'EyeCap', 'LidUp_'),
                  (0, 0, 30), dict(front=(0, 330, 45), three_q=(250, 250, 70), side=(330, 0, 40), top=(0, 60, 360))),
            smile=(('Smile', 'Gum', 'NoseSlider', 'NoseTip', 'NoseBridge', 'Cheek', 'LipUp', 'LipC', 'Jaw', 'Servo_smile', 'Servo_gum'),
                   (0, 0, -95), dict(front=(0, 360, -95), three_q=(260, 260, -60), side=(360, 0, -95), low=(150, 250, -330))))
keys, tgt, cams = SETS[G]
reset()
st = dict(export_anim.states())[os.environ.get('STATE', 'rest')]
T = rig.poses(st)
names = [n for n, _ in rig_mesh.variants() if any(n.startswith(k) for k in keys)]
objs = rig_mesh.build(names)
pal = [(0.85, 0.35, 0.1), (0.2, 0.5, 0.85), (0.3, 0.7, 0.3), (0.8, 0.75, 0.2), (0.6, 0.3, 0.7), (0.15, 0.7, 0.7), (0.7, 0.7, 0.7), (0.9, 0.5, 0.6)]
base = sorted({n[:-2] if n[-2:] in ('_L', '_R') else n for n in objs})
for n, o in objs.items():
    b = n[:-2] if n[-2:] in ('_L', '_R') else n
    o.data.materials.append(mat('m_' + b, pal[base.index(b) % len(pal)], 0.5))
    o.matrix_world = Matrix(T[n]) if n in T else Matrix.Identity(4)
if os.environ.get('SKIN'):
    bpy.ops.wm.ply_import(filepath=os.path.join(HERE, 'out', 'blender', 'target_head.ply'))
    sk = bpy.context.selected_objects[0]; m = mat('skin', (0.8, 0.8, 0.8), 0.5); m.diffuse_color = (0.8, 0.8, 0.8, 0.25); sk.data.materials.append(m)
render_setup(900, 900)
bpy.context.scene.display.shading.show_xray = bool(os.environ.get('SKIN')); bpy.context.scene.display.shading.xray_alpha = 0.7
for k, loc in cams.items():
    cam = camera(k, loc, target=tgt, lens=70)
    render(cam, os.path.join(HERE, 'out', 'blender', f'grp_{G}_{k}.png'))
print('legend', base)
