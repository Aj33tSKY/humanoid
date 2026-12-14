"""Blender -b out/blender/plates.blend --python blender/liftmap.py -- az0 az1 z0 z1 host : minimum lift map for a plate riding `host`.
Each (az, z) cell: guide point + lift (0..7), plate material 0..T deep with 1 mm clearance, moved by the host's transform
in every frame and tested against every other skeleton part (thin shells: ray-parity inside test).
Prints the smallest clear lift per cell (digit), '#' if none <= 7.  '.' = clear at lift 0."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
a = sys.argv[sys.argv.index('--') + 1:]; AZ0, AZ1, Z0, Z1 = map(float, a[:4]); HOST = a[4]
CY, T, CLR, STEP = -40.0, 3.0, 1.0, 2.0; LIFTS = range(int(os.environ.get('L0', 0)), int(os.environ.get('L1', 8)))
g = bpy.data.objects['Guide']; gb = BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())
fr = anim(); skel = [o for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_') and o.name != HOST and not o.name.startswith('HW_Pins_' + HOST)]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
SK = {o.name: (bvh(o), *(lambda V: (V.min(0), V.max(0)))(np.array([v.co[:] for v in o.data.vertices]))) for o in skel}
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
def inside(b, q, D=Vector((0.5773, 0.5774, 0.5773))):
    o, n = Vector(q), 0
    while n < 50:
        h = b.ray_cast(o, D, 500.0)
        if h[0] is None: break
        n += 1; o = h[0] + D * 1e-3
    return n % 2 == 1
keys, PTS = [], []
for z in np.arange(Z0, Z1 + 0.1, STEP):
    for az in np.arange(AZ0, AZ1 + 0.1, STEP):
        d = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), 0)); h = gb.ray_cast(Vector((0, CY, z)) + d * 200, -d, 260)
        if h[0] is None: continue
        for L in LIFTS:
            keys.append((az, z, L)); PTS.append([(h[0] + d * (L - t))[:] for t in (-CLR, 0.0, 1.5, 3.0, 3.0 + CLR)])
PTS = np.array(PTS); bad = np.zeros(len(keys), bool); who = {}
for f in fr:
    H = M(f, HOST); W = PTS.reshape(-1, 3) @ H[:3, :3].T + H[:3, 3]
    for s, (b, lo, hi) in SK.items():
        Ti = np.linalg.inv(M(f, s)); Q = (W @ Ti[:3, :3].T + Ti[:3, 3]).reshape(PTS.shape)
        near = ((Q > lo - 2).all(2) & (Q < hi + 2).all(2)).any(1) & ~bad
        for i in np.nonzero(near)[0]:
            for q in Q[i]:
                r = b.find_nearest(Vector(q), CLR)
                if r[0] is not None or inside(b, q):
                    bad[i] = True; who.setdefault(s, 0); who[s] += 1; break
best = {}
for (az, z, L), b_ in zip(keys, bad):
    if not b_ and (az, z) not in best: best[(az, z)] = L
print('LIFTMAP host', HOST, 'az', AZ0, '..', AZ1, 'step', STEP)
for z in np.arange(Z1, Z0 - 0.1, -STEP):
    row = ''
    for az in np.arange(AZ0, AZ1 + 0.1, STEP):
        if not any(k[0] == az and k[1] == z for k in keys[:: len(LIFTS)]): row += ' '; continue
        L = best.get((az, z)); row += '#' if L is None else ('.' if L == 0 else '0123456789ABCDEFGHIJ'[L] if L >= 0 else 'abcdef'[-L - 1])
    print('%6.0f ' % z + row)
print('BLOCKERS', who)
