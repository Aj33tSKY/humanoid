"""Blender -b --python blender/void_check.py : every space that was CUT must still be empty in the exported STL (out/print/skeleton).
A solid added in the same build can run straight through a socket, bore or pocket ("just joined together") and no collision check sees
it, because it is all one part. For every cut of every part (cavities, pockets, slots, bores) points inside the cut are tested against
the final printed shape. Ball sockets also get their ENTRY tested: the ball's way in through the mouth and the neck's swing cone.
A cut listed before a later solid can be refilled on purpose (a boss inside a cavity): those are listed as 'by order', the rest as REFILLED."""
import sys, os, json, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig; HERE = rig_mesh.HERE; D = os.path.join(HERE, 'out', 'print', 'skeleton'); SC = rig.SC; rnd = random.Random(3)
def tree(o): return BVHTree.FromPolygons([(o.matrix_world @ v.co)[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def inside(tr, q):
    for dv in (Vector((0.5377, 0.6917, 0.4821)), Vector((-0.3015, 0.3015, -0.9045))):
        n = 0; o = Vector(q)
        while n < 200:
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            n += 1; o = h[0] + dv * 1e-4
        if n % 2 == 0: return False
    return True
def pts_in(op, n=300, skin=0.3):
    """points inside a cut, at least skin mm from its own surface"""
    if op['op'] == 'holes':
        o, u, v = (np.array(op[k]) for k in 'ouv'); w = np.cross(u, v); P = []
        for a, b, d in op['pts']:
            r = d / 2 - skin
            if r <= 0.1: continue
            for _ in range(40):
                t = rnd.uniform(op['t'][0] + skin, op['t'][1] - skin); ph = rnd.uniform(0, 6.283); rr = r * math.sqrt(rnd.random())
                P.append(o + u * (a + rr * math.cos(ph)) + v * (b + rr * math.sin(ph)) + w * t)
        return P
    ob = rig_mesh.solid('_cut', dict(op, cut=False))
    if ob is None: return []
    tr = tree(ob); V = np.array([(ob.matrix_world @ v.co)[:] for v in ob.data.vertices]); lo, hi = V.min(0), V.max(0); P = []
    for _ in range(n * 12):
        q = lo + (hi - lo) * np.array([rnd.random() for _ in range(3)])
        if inside(tr, q) and tr.find_nearest(tuple(q), skin)[0] is None: P.append(q)
        if len(P) >= n: break
    bpy.data.objects.remove(ob); return P
rep = []; socks = []; acc = []
import glob
ALL = {}                                                          # every printed part at rest: what else stands in front of a bore
for f_ in sorted(glob.glob(os.path.join(D, '*.stl'))):
    k_ = os.path.basename(f_)[:-4]
    if k_.startswith(('HW_', 'Servo_', 'GuideRods', 'GX_', 'MG996R')): continue
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.wm.stl_import(filepath=f_); ob_ = bpy.context.selected_objects[0]; V_ = np.array([v.co[:] for v in ob_.data.vertices])
    ALL[k_] = (tree(ob_), V_.min(0) - 0.1, V_.max(0) + 0.1)
def blockers(L):
    """share of the points inside any printed part, and which parts"""
    n = 0; who = {}
    for q in L:
        for k_, (t_, lo_, hi_) in ALL.items():
            if (q >= lo_).all() and (q <= hi_).all() and inside(t_, q): n += 1; who[k_] = who.get(k_, 0) + 1; break
    return n / len(L), sorted(who, key=who.get, reverse=True)
for p in rig.parts():
    nm = p['name']
    if nm.startswith(('HW_', 'Servo_', 'GuideRods', 'GX_')): continue
    f = os.path.join(D, nm + ('_L' if p['side'] != 'C' else '') + '.stl')
    if not os.path.exists(f): continue
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.wm.stl_import(filepath=f); stl = tree(bpy.context.selected_objects[0]); ops = p['ops']
    for i, op in enumerate(ops):
        if not rig_mesh.is_cut(op): continue
        P = pts_in(op)
        if len(P) < 5: continue
        bad = [q for q in P if inside(stl, q)]
        if len(bad) >= 3 and len(bad) > 0.01 * len(P):
            later = [rig_mesh.solid('_a', a) for a in ops[i + 1:] if not rig_mesh.is_cut(a)] if not op.get('late') else []
            lt = [tree(a) for a in later if a]; byorder = sum(1 for q in bad if any(inside(t, q) for t in lt)); c = np.mean(bad, 0)
            rep.append(dict(part=nm, op=i, kind=op['op'], late=bool(op.get('late')), filled=round(len(bad) / len(P), 2), by_order=round(byorder / len(bad), 2), at=[round(float(x), 1) for x in c]))
        if op['op'] == 'cavity' and op.get('late'):               # ball socket: its housing is the cylinder whose axis holds the centre, SOCK_CAP from its closed end
            c = np.array(op['c']); ax = None
            for h in ops:
                if h['op'] != 'cyl': continue
                P_, Q_ = np.array(h['p']), np.array(h['q']); a_ = (Q_ - P_) / np.linalg.norm(Q_ - P_); t_ = (c - P_) @ a_
                if np.linalg.norm(c - P_ - a_ * t_) < 0.02 and abs(t_ - rig.SOCK_CAP * SC) < 0.05: ax = a_
            if ax is None: continue
            e1 = np.cross(ax, [0.3, 0.5, 0.8]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); R = rig.BALL_R * SC; F = rig.SOCK_FACE * SC
            ball = [c + np.array(v) * R * 0.97 for v in [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(3000)] if np.linalg.norm(v) <= 1.0][:800]
            ent = [(rnd.uniform(F + 0.3, F + 2 * R + 1.0), rnd.uniform(0, 6.283), R * math.sqrt(rnd.random())) for _ in range(2500)]     # the ball's way in: a cylinder of its own radius above the open face
            hit = [(h_, r_) for h_, a_, r_ in ent if inside(stl, c + ax * h_ + (e1 * math.cos(a_) + e2 * math.sin(a_)) * r_)]
            cone = []                                             # where the neck (r 1.5) can be within the swing limit, beyond the entry cylinder
            for _ in range(1500):
                th = math.radians(rig.BALL_SWING_MAX) * math.sqrt(rnd.random()); ph = rnd.uniform(0, 6.283); dr = ax * math.cos(th) + (e1 * math.cos(ph) + e2 * math.sin(ph)) * math.sin(th)
                cone.append(c + dr * rnd.uniform(1.25 * R, 3.0 * R))
            fr = lambda L: round(sum(1 for q in L if inside(stl, q)) / len(L), 3)
            socks.append(dict(part=nm, op=i, at=[round(float(x), 1) for x in c], ball_space_filled=fr(ball), entry_blocked=round(len(hit) / len(ent), 3),
                              entry_intrudes_mm=round(max((R - r_ for h_, r_ in hit), default=0.0), 2), entry_height_mm=round(max((h_ - F for h_, r_ in hit), default=0.0), 2), swing_cone_blocked=fr(cone)))
        if op['op'] == 'holes':                                   # a bore must be reachable from at least one end: screw + head (M3 clearance), pin or insert (own diameter)
            o_, u_, v_ = (np.array(op[k]) for k in 'ouv'); w_ = np.cross(u_, v_)
            for a_, b_, d_ in op['pts']:
                scr = abs(d_ - rig.HW.M3_CLR * SC) < 0.02 or abs(d_ - rig.HW.M3_CB_D * SC) < 0.02      # a screw passes here: its head (5.5) + 0.25 must reach one end past every printed part
                rr = 3.0 if scr else d_ / 2 - 0.15; res = []
                for sg, t0 in ((-1, op['t'][0] - 0.3), (1, op['t'][1] + 0.3)):
                    L = [o_ + u_ * (a_ + r_ * math.cos(g_)) + v_ * (b_ + r_ * math.sin(g_)) + w_ * (t0 + sg * h_) for h_, g_, r_ in
                         [(rnd.uniform(0, 6.0), rnd.uniform(0, 6.283), rr * math.sqrt(rnd.random())) for _ in range(40)] + [(rnd.uniform(0, 6.0), rnd.uniform(0, 6.283), rr) for _ in range(60)]]
                    res.append(blockers(L) if scr else (sum(1 for q in L if inside(stl, q)) / len(L), [nm]))
                if min(x[0] for x in res) > (0.0 if scr else 0.05): acc.append(dict(part=nm, op=i, dia=round(d_, 2), screw=scr, blocked=[round(x[0], 2) for x in res], by=[x[1][:2] for x in res], at=[round(float(x), 1) for x in o_ + u_ * a_ + v_ * b_ + w_ * (sum(op['t']) / 2)]))
print(f'VOID parts with STL checked; sockets {len(socks)}; cuts with material in them {len(rep)}')
for s in socks: print('VOID socket', s)
for r in sorted(rep, key=lambda r: (r['by_order'] > 0.9, -r['filled'])): print('VOID', 'by order ' if r['by_order'] > 0.9 else 'REFILLED ', r)
print(f'VOID bores with no free end: {len(acc)}')
for r in sorted(acc, key=lambda r: -min(r['blocked'])): print('VOID no access', r)
json.dump(dict(sockets=socks, cuts=rep, access=acc), open(os.path.join(HERE, 'out', 'void_check.json'), 'w'), indent=1)
