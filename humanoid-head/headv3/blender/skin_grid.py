"""bake the target skin to grids rig.py can read (model units = real / 1.2) -> skin_grid.json
front: y of the outermost skin seen from the front at (x, z); side: half-width x seen from the side at (y, z); top: z from above at (x, y)"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); H = bpy.context.selected_objects[0]
b = BVHTree.FromObject(H, bpy.context.evaluated_depsgraph_get()); S = 1.2
def hit(o, d, k):
    h = b.ray_cast(Vector(o), Vector(d), 2000); return None if h[0] is None else round(h[0][k] / S, 2)
X = list(range(0, 101, 2)); Z = list(range(-160, 141, 2)); Y = list(range(60, -181, -2))
G = dict(step=2, X=X, Z=Z, Y=Y,
         front=[[hit((x * S, 600, z * S), (0, -1, 0), 1) for x in X] for z in Z],
         side=[[hit((600, y * S, z * S), (-1, 0, 0), 0) for y in Y] for z in Z],
         top=[[hit((x * S, y * S, 600), (0, 0, -1), 2) for x in X] for y in Y])
json.dump(G, open(os.path.join(os.path.dirname(OUT), '..', 'skin_grid.json'), 'w'))
print('skin grid written')
