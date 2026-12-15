"""Blender -b out/gen/plates_tripo_rig.blend --python blender/notch_find.py -- Plate:Part[,Plate:Part...] : clearance windows.
For each pair, the plate points (L side, rest frame) that come within CLR of the moving part in any pose -> out/gen/notch_tripo.json
(gen_plates cuts the convex window of those points out of the plate). Only for a part that must pass THROUGH a plate's edge."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
CLR = 1.2; pairs = [p.split(':') for p in sys.argv[sys.argv.index('--') + 1].split(',')]; fr = anim(); GEN = os.path.dirname(bpy.data.filepath)
fp = os.path.join(GEN, 'notch_tripo.json'); J = json.load(open(fp)) if os.path.exists(fp) else {}
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
for pl, part in pairs:
    o = bpy.data.objects['GP_' + pl + '_L'] if 'GP_' + pl + '_L' in bpy.data.objects else bpy.data.objects['GP_' + pl]
    s = bpy.data.objects.get(part + '_L') or bpy.data.objects[part]; b = BVHTree.FromPolygons([v.co[:] for v in s.data.vertices], [p.vertices[:] for p in s.data.polygons])
    P = np.array([v.co[:] for v in o.data.vertices]); N = np.array([v.normal[:] for v in o.data.vertices]); hit = np.zeros(len(P), bool)
    for f in fr:
        T = np.linalg.inv(M(f, s.name)) @ M(f, o['part']); Q = P @ T[:3, :3].T + T[:3, 3]
        for i, q in enumerate(Q):
            if not hit[i] and b.find_nearest(Vector(q), CLR)[0] is not None: hit[i] = True
    key = pl + ':' + part
    if hit.sum() < 3: J.pop(key, None); print('NOTCH', key, 'none'); continue
    n = N[hit].mean(0); n /= np.linalg.norm(n); J[key] = dict(plate=pl, n=[round(float(x), 4) for x in n], pts=[[round(float(x), 2) for x in p] for p in P[hit][::3]])
    H = P[hit]; print('NOTCH', key, int(hit.sum()), 'pts, extent', (H.max(0) - H.min(0)).round(1), 'centre', H.mean(0).round(1))
json.dump(J, open(fp, 'w'))
