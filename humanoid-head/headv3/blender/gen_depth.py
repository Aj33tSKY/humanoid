"""Blender -b out/gen/gen_aligned.blend --python blender/gen_depth.py -- yaw [pitch]
Orthographic depth + normal map of the aligned generated head, 0.5 mm/px -> out/gen/depth_<yaw>.npz
view axes: u = image right (toward -x at yaw 0), v = up, w = toward camera; world = c + u*U + v*Vv + w*Wv"""
import bpy, os, sys, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; yaw = float(a[0]); pitch = float(a[1]) if len(a) > 1 else 0.0
OUT = os.path.dirname(bpy.data.filepath); o = bpy.data.objects['GenHead']; bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
y, p = math.radians(yaw), math.radians(pitch)
W = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); U = Vector((-math.cos(y), math.sin(y), 0.0)); Vv = W.cross(U)
S = 0.5; us = np.arange(-150, 150, S); vs = np.arange(175, -185, -S); D = np.full((len(vs), len(us)), np.nan, np.float32); N = np.zeros((len(vs), len(us), 3), np.float32)
for i, v in enumerate(vs):
    for j, u in enumerate(us):
        h = bvh.ray_cast(U * u + Vv * v + W * 500, -W, 1000)
        if h[0] is not None: D[i, j] = (h[0]).dot(W); N[i, j] = (h[1].dot(U), h[1].dot(Vv), h[1].dot(W))
TAG = os.path.basename(bpy.data.filepath).split('_')[0]
np.savez_compressed(os.path.join(OUT, 'depth_%s_%g.npz' % (TAG, yaw)), D=D, N=N, us=us, vs=vs, U=np.array(U), V=np.array(Vv), W=np.array(W))
print('DEPTH', yaw, np.nanmin(D), np.nanmax(D))
