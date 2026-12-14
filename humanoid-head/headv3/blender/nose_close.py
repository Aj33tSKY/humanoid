"""side + front close-ups of the nose at nose lo / rest / hi (opens out/blender/skeleton.blend)"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'blender')
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'skeleton.blend'))
C.render_setup(900, 900)
M = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
side = C.camera('cs', (330, 60, -15), target=(0, 40, -20), lens=85)
front = C.camera('cf', (0, 400, -30), target=(0, 40, -30), lens=90)
for k in ('nose_lo', 'rest', 'nose_hi'):
    C.render(side, os.path.join(OUT, f'nose_side_{k}.png'), M[k])
C.render(front, os.path.join(OUT, 'nose_front_rest.png'), M['rest'])
