"""Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_relief.py
Back relief: where the skeleton (or a plate lying behind) comes within clearance of a plate's hidden back face in any key pose, the back
vertices are pushed toward the front (never the visible face, never the rim), at most CAP so >= T - CAP of skin stays. Saves in place,
report -> out/gen/relief.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
GEN = os.path.dirname(bpy.data.filepath); CLR, CLR_PP, CAP = 1.0, 0.8, 2.5; HC = Vector((0, -60, -20)); fr = anim()
plates = list(bpy.data.collections['Plates'].objects); skel = [o for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_')]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def box(o): V = np.array([v.co[:] for v in o.data.vertices]); return np.array([V.min(0), V.max(0)])
OB = {o.name: dict(part=o.name, bvh=bvh(o), box=box(o), pp=False) for o in skel if len(o.data.polygons)}
OB.update({o.name: dict(part=o['part'], bvh=bvh(o), box=box(o), pp=True) for o in plates})
try: _SN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'gen', 'static_nodes.json')))
except Exception: _SN = []
SNODE = {}
for _m in _SN: SNODE.setdefault(('GP_' + _m['plate'], _m.get('obj', _m['part'])), []).append(_m['new'])
def not_seat(plate, part, W):
    """mask of world points that are NOT at one of this static plate's own screw seats on that fixed part"""
    k = SNODE.get((plate, part)); m = np.ones(len(W), bool)
    if k:
        for c in k: m &= np.linalg.norm(W - np.array(c), axis=1) > 11.0
    return m
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
def corners(b): return np.array([[x, y, z] for x in b[:, 0] for y in b[:, 1] for z in b[:, 2]])
rep = {}
for p in plates:
    me = p.data; part = p['part']; idx = [v.index for v in me.vertices if v.normal.dot((v.co - HC).normalized()) < -0.75]
    if not idx: continue
    P = np.array([me.vertices[i].co[:] for i in idx]); Nf = -np.array([me.vertices[i].normal[:] for i in idx]); push = np.zeros(len(idx))
    for f in fr:
        Tp = M(f, part); W = P @ Tp[:3, :3].T + Tp[:3, 3]; Wn = Nf @ Tp[:3, :3].T; lo, hi = W.min(0) - 2, W.max(0) + 2
        for n, d in OB.items():
            if d['part'] == part or n == p.name: continue
            Ts = M(f, d['part']); C = corners(d['box']) @ Ts[:3, :3].T + Ts[:3, 3]
            if (C.min(0) > hi).any() or (C.max(0) < lo).any(): continue
            Ti = np.linalg.inv(Ts); Q = W @ Ti[:3, :3].T + Ti[:3, 3]; Qn = Wn @ Ti[:3, :3].T; clr = CLR_PP if d['pp'] else CLR
            for k in np.nonzero(((Q > d['box'][0] - clr - 4.0) & (Q < d['box'][1] + clr + 4.0)).all(1) & not_seat(p.name, n, W))[0]:
                q = Vector(Q[k]); h = d['bvh'].find_nearest(q, clr + 4.0)
                if h[0] is None: continue
                away = (h[0] - q); nf = Vector(Qn[k])
                inside = (q - h[0]).dot(h[1]) < 0
                if not inside and away.length > 1e-6 and away.normalized().dot(nf) > 0.2: continue      # obstacle is in front of the back face: not ours to relieve
                sg = -h[3] if inside else h[3]
                if sg < clr: push[k] = max(push[k], clr - sg)
    if push.max() <= 0: continue
    need = push.copy(); push = np.minimum(push, CAP)
    nb = {i: set() for i in idx}; pos = {i: k for k, i in enumerate(idx)}
    for e in me.edges:
        a, b = e.vertices
        if a in pos and b in pos: nb[a].add(b); nb[b].add(a)
    for it in range(3):                                         # spread the pocket a little, then soften its wall
        q = push.copy()
        for i in idx:
            if nb[i]: q[pos[i]] = max(push[pos[i]], 0.6 * max(push[pos[j]] for j in nb[i]))
        push = q
    for i in idx: me.vertices[i].co = me.vertices[i].co + Vector(Nf[pos[i]]) * float(push[pos[i]])
    me.update(); rep[p.name] = dict(max_need=round(float(need.max()), 2), relieved=round(float(push.max()), 2), verts=int((push > 0).sum()))
    print('RELIEF', p.name, rep[p.name])
json.dump(rep, open(os.path.join(GEN, 'relief.json'), 'w'), indent=1); bpy.ops.wm.save_mainfile()
