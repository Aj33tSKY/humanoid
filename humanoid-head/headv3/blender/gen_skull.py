"""Blender -b out/gen/tripo_aligned.blend --python blender/gen_skull.py
Skull cap: outer hull of the reference head sampled radially, smooth robust fit r(dir) -> out/gen/skull_<tag>.json (centre, cut plane, coefficients)"""
import bpy, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = os.path.dirname(bpy.data.filepath); TAG = os.path.basename(bpy.data.filepath).split('_')[0]
o = bpy.data.objects['GenHead']; bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
C = np.array((0.0, -70.0, 40.0)); P0 = np.array((0.0, 5.0, 93.0)); n = np.array((0.0, -0.70, 0.71)); n /= np.linalg.norm(n); DEG = 4
def terms(d): return np.stack([d[:, 0] ** i * d[:, 1] ** j * d[:, 2] ** k for i in range(0, DEG + 1, 2) for j in range(DEG + 1 - i) for k in range(DEG + 1 - i - j)], 1)   # even in x: symmetric
D, R = [], []
for el in np.arange(-30, 90.1, 1.5):
    for az in np.arange(0, 360, 1.5 / max(0.15, math.cos(math.radians(el)))):
        d = np.array((math.cos(math.radians(el)) * math.sin(math.radians(az)), math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(el))))
        h = bvh.ray_cast(Vector(C + d * 450), Vector(-d), 450)
        if h[0] is None: continue
        p = np.array(h[0]); p[0] = abs(p[0])
        if n @ (p - P0) > -25 and (n @ (p - P0) > 2 or p[0] > 60) and p[0] >= 0: D.append(d); R.append(np.linalg.norm(p - C))
D, R = np.array(D), np.array(R); D[:, 0] = np.abs(D[:, 0]); A = terms(D); w = np.ones(len(R))
for it in range(8):
    co = np.linalg.lstsq(A * w[:, None], R * w, rcond=None)[0]; r = R - A @ co; s = 1.4826 * np.median(np.abs(r)) + 0.1; w = np.where(np.abs(r) > 2.5 * s, 0.02, 1.0)
print('SKULL pts', len(R), 'r range', R.min().round(1), R.max().round(1), 'rms', float(np.sqrt(np.mean(r[w > 0.5] ** 2))).__round__(2), 'kept', float((w > 0.5).mean()).__round__(2))
json.dump(dict(C=C.tolist(), P0=P0.tolist(), n=n.tolist(), deg=DEG, coef=co.tolist()), open(os.path.join(OUT, f'skull_{TAG}.json'), 'w'))
