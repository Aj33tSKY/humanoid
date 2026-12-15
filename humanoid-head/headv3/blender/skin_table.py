"""skin front y (model units = real/1.2) on a grid of (x, z) model, plus lateral half-width at (y, z) -> stdout"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); H = bpy.context.selected_objects[0]
b = BVHTree.FromObject(H, bpy.context.evaluated_depsgraph_get()); S = 1.2
def hit(o, d):
    h = b.ray_cast(Vector(o), Vector(d), 2000); return None if h[0] is None else np.array(h[0]) / S
xs = list(range(0, 81, 8)); print('FRONT skin y(model) rows z, cols x', xs)
for z in range(110, -141, -10):
    r = [hit((x * S, 600, z * S), (0, -1, 0)) for x in xs]; print(f'z{z:5d}', ' '.join(f'{p[1]:6.1f}' if p is not None else '   -  ' for p in r))
ys = list(range(40, -121, -10)); print('SIDE skin half-width x(model) rows z, cols y', ys)
for z in range(110, -141, -10):
    r = [hit((600, y * S, z * S), (-1, 0, 0)) for y in ys]; print(f'z{z:5d}', ' '.join(f'{p[0]:6.1f}' if p is not None else '   -  ' for p in r))
print('TOP skin z(model) rows y, cols x', xs)
for y in range(40, -151, -10):
    r = [hit((x * S, y * S, 600), (0, 0, -1)) for x in xs]; print(f'y{y:5d}', ' '.join(f'{p[2]:6.1f}' if p is not None else '   -  ' for p in r))
