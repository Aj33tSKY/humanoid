"""Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_relief.py
Back relief: where the skeleton (or a plate lying behind) comes within clearance of a plate's hidden back face in any key pose, the back
vertices are pushed toward the front (never the visible face, never the rim), at most CAP so >= T - CAP of skin stays. Saves in place,
report -> out/gen/relief.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
GEN = os.path.dirname(bpy.data.filepath); CLR_ST, MARGIN, CAP = 0.8, 0.15, 2.5; HC = Vector((0, -60, -20))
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
def corners(b): return np.array([[x, y, z] for x in b[:, 0] for y in b[:, 1] for z in b[:, 2]])
# poses: the animation's key poses + the full-range sample (rig.range_states); a pair that never moves is looked at once
import rig_mesh, export_anim; rig = rig_mesh.rig
ST = rig.range_states() + [s_ for _, s_ in export_anim.states()]; PM = []
for s_ in ST:
    try: PM.append({k: np.array(v) for k, v in rig.poses(s_).items()})
    except Exception: pass
I4 = np.eye(4)
def M(f, part): return f.get(part, I4)
REL = {}
def rels(a, b):                                                    # a's points -> b's frame, per pose (one entry if they never move apart)
    if (a, b) not in REL:
        L = [np.linalg.inv(M(f, b)) @ M(f, a) for f in PM]; REL[(a, b)] = L if max(np.abs(x - L[0]).max() for x in L) > 1e-5 else L[:1]
    return REL[(a, b)]
rep = {}; RNG = 1.6
for p in plates:
    me = p.data; part = p['part']; idx = [v.index for v in me.vertices if v.normal.dot((v.co - HC).normalized()) < -0.75]
    if not idx: continue
    P = np.array([me.vertices[i].co[:] for i in idx]); Nf = -np.array([me.vertices[i].normal[:] for i in idx]); push = np.zeros(len(idx)); pb = corners(np.array([P.min(0), P.max(0)]))
    own = [d for n, d in OB.items() if d['part'] == part and not d['pp']]       # the plate's own carrier: where its back meets a node is the screw seat
    seatv = [k for k in range(len(idx)) if any(d['bvh'].find_nearest(Vector(P[k]), 1.2)[0] is not None for d in own)]
    keep = np.zeros(len(idx), bool)
    if seatv: keep = (np.linalg.norm(P[:, None, :] - P[seatv][None, :, :], axis=2).min(1) < 8.0)      # never dig within 8 mm of a seat (the mount needs the skin)
    for n, d in OB.items():
        if d['part'] == part or n == p.name: continue
        L = rels(part, d['part']); lo, hi = d['box'][0] - RNG, d['box'][1] + RNG; sgm = np.full(len(idx), 9.0); dirm = np.zeros((len(idx), 3)); seat = None
        for Mx in L:
            C = pb @ Mx[:3, :3].T + Mx[:3, 3]
            if (C.min(0) > hi).any() or (C.max(0) < lo).any(): continue
            Q = P @ Mx[:3, :3].T + Mx[:3, 3]; Qn = Nf @ Mx[:3, :3].T
            if seat is None: seat = not_seat(p.name, n, P)
            for k in np.nonzero(((Q > lo) & (Q < hi)).all(1) & seat)[0]:
                q = Vector(Q[k]); h = d['bvh'].find_nearest(q, 6.0)                 # far enough to see a plate back that sits deep inside a part
                if h[0] is None: continue
                away = (h[0] - q); nf = Vector(Qn[k]); inside = (q - h[0]).dot(h[1]) < 0
                if not inside and away.length > 1e-6 and away.normalized().dot(nf) > 0.2: continue      # obstacle is in front of the back face: not ours to relieve
                sg = -h[3] if inside else h[3]
                if sg < sgm[k]: sgm[k] = sg; dirm[k] = np.array(h[1]) if h[3] < 1e-6 else np.array(away) / h[3] * (-1 if inside else 1)
        ks = np.nonzero(sgm < RNG)[0]
        if not len(ks): continue
        if len(L) == 1: need = np.full(len(ks), CLR_ST)
        else:                                                      # rig.clear_need: 0.4 + 6 % of the approach at that spot
            A = np.array([(P[ks] @ Mx[:3, :3].T + Mx[:3, 3]) for Mx in L]); a_ = np.einsum('pkj,kj->pk', A, dirm[ks]); ap = a_.max(0) - a_.min(0)
            need = np.minimum(1.5, 0.4 + 0.06 * ap)
        push[ks] = np.maximum(push[ks], need + MARGIN - sgm[ks])
    push = np.maximum(push, 0.0); push[keep] = 0.0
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
# EDGE TRIM: a plate's hidden rim (neither the visible face nor the back) that comes within the clearance rule of a SKELETON part
# in some pose is eased away from it, at most TRIM mm: the plate keeps its look, its edge clears (user: "trim the plate a little")
TRIM = 1.2
for p in plates:
    me = p.data; part = p['part']; idx = [v.index for v in me.vertices if -0.75 <= v.normal.dot((v.co - HC).normalized()) < 0.3]
    if not idx: continue
    P = np.array([me.vertices[i].co[:] for i in idx]); mv = np.zeros((len(idx), 3)); pb = corners(np.array([P.min(0), P.max(0)]))
    for n, d in OB.items():
        if d['pp'] or d['part'] == part: continue
        L = rels(part, d['part'])
        if len(L) == 1: continue                                   # fixed beside each other: the mounts / static_hits
        lo, hi = d['box'][0] - RNG, d['box'][1] + RNG; sgm = np.full(len(idx), 9.0); dirm = np.zeros((len(idx), 3))
        for Mx in L:
            C = pb @ Mx[:3, :3].T + Mx[:3, 3]
            if (C.min(0) > hi).any() or (C.max(0) < lo).any(): continue
            Q = P @ Mx[:3, :3].T + Mx[:3, 3]
            for k in np.nonzero(((Q > lo) & (Q < hi)).all(1))[0]:
                q = Vector(Q[k]); h = d['bvh'].find_nearest(q, RNG)
                if h[0] is None or h[3] >= sgm[k] or h[3] < 1e-6: continue
                sgm[k] = h[3]; dirm[k] = Mx[:3, :3].T @ (np.array(q - h[0]) / h[3])      # away from the part, back in the plate's own frame
        ks = np.nonzero(sgm < 1.0)[0]
        for k in ks:
            a_ = min(TRIM, 1.0 + MARGIN - sgm[k])
            if a_ > np.linalg.norm(mv[k]): mv[k] = dirm[k] * a_
    if not np.abs(mv).max() > 0: continue
    for k, i in enumerate(idx): me.vertices[i].co = me.vertices[i].co + Vector(mv[k])
    me.update(); rep.setdefault(p.name, {})['trim'] = dict(max=round(float(np.linalg.norm(mv, axis=1).max()), 2), verts=int((np.linalg.norm(mv, axis=1) > 0).sum())); print('TRIM', p.name, rep[p.name]['trim'])
json.dump(rep, open(os.path.join(GEN, 'relief.json'), 'w'), indent=1); bpy.ops.wm.save_mainfile()
