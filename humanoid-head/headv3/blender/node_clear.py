"""blender -b --python blender/node_clear.py : every face-plate hex node must have a clear landing zone in front of it
(the plate's pocket boss + the plate itself) in every key pose. Zone: inside the node hex (r <= 5.5 mm), from 1 mm into the
pocket to DEPTH mm in front of the front face. Reports, per node, the parts that intrude and the worst state."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rig_mesh, export_anim; rig = rig_mesh.rig
DEPTH = float(os.environ.get('DEPTH', 4.0))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
var = dict(rig_mesh.variants()); names = list(var)
ob = rig_mesh.build(names)
LOC = {n: (np.array([v.co[:] for v in o.data.vertices]), [p.vertices[:] for p in o.data.polygons]) for n, o in ob.items()}
def cross(a, b): return np.cross(a, b)
nodes = []                                                      # (part, centre_front local, normal local, u local)
for n, ops in var.items():
    for o in ops:
        if not o.get('node') or o['op'] != 'plate' or o.get('cut'): continue
        u, v = np.array(o['u']), np.array(o['v']); w = cross(u, v); c = np.array(o['o']) + w * o['t'][1]
        nodes.append((n, c, w, u, v))
samp = []
for d in (-0.8, 0.4, 1.5, 2.7, DEPTH):
    samp.append((0.0, 0.0, d))
    for r, k in ((2.6, 6), (5.0, 12)):
        samp += [(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), d) for i in range(k)]
def inside(b, q):
    cnt = 0; o = Vector(q); d = Vector((0.577, 0.577, 0.577))
    for _ in range(50):
        h = b.ray_cast(o, d, 1e4)
        if h[0] is None: return cnt % 2 == 1
        cnt += 1; o = h[0] + d * 1e-4
    return False
res = {}
states = export_anim.states()
for sname, st in states:
    T = rig.poses(st); B, BB = {}, {}
    for n, (V, F) in LOC.items():
        M = np.array(T.get(n, np.eye(4))); W = V @ M[:3, :3].T + M[:3, 3]
        B[n] = BVHTree.FromPolygons([tuple(x) for x in W], F); BB[n] = (W.min(0), W.max(0))
    for (pn, c, w, u, v) in nodes:
        M = np.array(T.get(pn, np.eye(4)))
        P = np.array([c + u * a + v * b + w * d for a, b, d in samp]) @ M[:3, :3].T + M[:3, 3]
        lo, hi = P.min(0), P.max(0); key = (pn, tuple(np.round(c, 1)))
        for qn in names:
            ql, qh = BB[qn]
            if (ql > hi).any() or (lo > qh).any(): continue
            hit = [i for i, p in enumerate(P) if inside(B[qn], p)]
            if pn == qn: hit = [i for i in hit if samp[i][2] > 0.2]       # own part: only material in FRONT of the face counts
            if hit:
                r = res.setdefault(key, {}); dmin = min(samp[i][2] for i in hit)
                if qn not in r or len(hit) > r[qn][0]: r[qn] = (len(hit), sname, round(dmin, 1))
print('NODES', len(nodes), 'states', len(states))
for (pn, c), r in sorted(res.items()):
    print('BLOCKED', pn, list(c), {k: v for k, v in r.items()})
