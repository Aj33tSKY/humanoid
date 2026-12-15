"""Blender -b --python blender/fit_view.py : rest skeleton inside the target skin, each part coloured by how far it
sticks out (red: proud of the skin, orange: under 4 mm, grey: fits). -> out/blender/fit_{front,side,three_q,top}.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
import rig_mesh; rig = rig_mesh.rig
RC = np.array([0.0, -40.0, -20.0])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); H = bpy.context.selected_objects[0]
bvh = BVHTree.FromObject(H, bpy.context.evaluated_depsgraph_get())
def depth(P):
    d = P - RC; r = np.linalg.norm(d, axis=1); d = d / r[:, None]; out = np.full(len(P), np.inf)
    for i, u in enumerate(d):
        h = bvh.ray_cast(Vector(RC + u * 400), Vector(-u), 800)
        if h[0] is not None: out[i] = np.linalg.norm(np.array(h[0]) - RC) - r[i]
    return out
H.color = (1, 1, 1, 0.25)
for n, o in rig_mesh.build().items():
    V = np.array([v.co[:] for v in o.data.vertices]); V = V[V[:, 1] > -60]
    d = depth(V).min() if len(V) and not n.startswith(('Eye_', 'EyeCap_')) else 99
    o.color = (0.9, 0.1, 0.1, 1) if d < 0 else (1.0, 0.55, 0.1, 1) if d < 4 else (0.55, 0.55, 0.58, 1)
render_setup(); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_xray = True; sh.xray_alpha = 0.75
cams = dict(front=(0, 620, -30), side=(620, -40, -30), three_q=(430, 440, -10), top=(0, 60, 650))
for k, loc in cams.items(): render(camera('f_' + k, loc, target=(0, -40, -30), lens=50), os.path.join(OUT, f'fit_{k}.png'))
