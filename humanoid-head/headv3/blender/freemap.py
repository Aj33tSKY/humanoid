"""Blender -b out/blender/plates.blend --python blender/freemap.py -- az0 az1 z0 z1 [host] : where can a static plate go?
For each (az, z) cell: guide point + lift, plate material 0..T deep (+1 mm clearance); tested against every skeleton part
(except host) in every animation frame.  Prints an ASCII map: '.' free, else a letter for the blocking part."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import OUT, anim
a = sys.argv[sys.argv.index('--') + 1:]; AZ0, AZ1, Z0, Z1 = map(float, a[:4]); HOST = a[4] if len(a) > 4 else 'Cheek_L'
CY, T, CLR, LIFT, STEP = -40.0, 3.0, 1.0, 1.0, 2.0
g = bpy.data.objects['Guide']; gb = BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())
fr = anim(); skel = [o for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_') and o.name != HOST]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
SK = {}
for o in skel:
    V = np.array([v.co[:] for v in o.data.vertices]); SK[o.name] = (bvh(o), V.min(0), V.max(0))
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
cells = {}
for z in np.arange(Z0, Z1 + 0.1, STEP):
    for az in np.arange(AZ0, AZ1 + 0.1, STEP):
        d = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), 0)); org = Vector((0, CY, z))
        h = gb.ray_cast(org + d * 200, -d, 260)
        if h[0] is None: cells[(az, z)] = ' '; continue
        P = [h[0] + d * (LIFT - t) for t in (-CLR, 0.0, 1.5, 3.0, 3.0 + CLR)]
        cells[(az, z)] = (np.array([p[:] for p in P]))
hit = {k: '.' for k, v in cells.items() if not isinstance(v, str)}
keys = [k for k in hit]; PTS = np.array([cells[k] for k in keys])           # (n, 5, 3)
names = {}
for f in fr:
    for s, (b, lo, hi) in SK.items():
        T4 = M(f, s); Ti = np.linalg.inv(T4)
        Q = PTS.reshape(-1, 3) @ Ti[:3, :3].T + Ti[:3, 3]; Q = Q.reshape(PTS.shape)
        near = ((Q > lo - 2).all(2) & (Q < hi + 2).all(2)).any(1)
        for i in np.nonzero(near)[0]:
            k = keys[i]
            if hit[k] != '.': continue
            for q in Q[i]:
                r = b.find_nearest(Vector(q), 6.0)
                if r[0] is None: continue
                sg = r[3] if (Vector(q) - r[0]).dot(r[1]) >= 0 else -r[3]
                if sg < CLR:
                    if s not in names: names[s] = chr(65 + len(names)) if len(names) < 26 else '#'
                    hit[k] = names[s]; break
print('MAP host', HOST, 'az', AZ0, '..', AZ1, 'step', STEP, '(cols), z top->bottom')
for z in np.arange(Z1, Z0 - 0.1, -STEP):
    print('%6.0f ' % z + ''.join(hit.get((az, z), ' ') if not isinstance(cells.get((az, z)), str) else ' ' for az in np.arange(AZ0, AZ1 + 0.1, STEP)))
print('LEGEND', {v: k for k, v in names.items()})
