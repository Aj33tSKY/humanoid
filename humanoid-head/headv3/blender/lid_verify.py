"""Blender -b --python blender/lid_verify.py -- [n]        (exact mesh check of the first n layouts in out/gen/lid_fast.json, ~20 s)
Independent of the grids in lid_fast.py: every member is a box tested against the real part meshes at the pan/tilt extremes."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
objs = rig_mesh.build(); SC = rig.SC; EX = rig.EX; N = 8
OLD = ('Servo_lid', 'LidLowArm', 'LidLowRod', 'LidUpArm', 'LidUpRod', 'LidUp_', 'LidLow_', 'HW_')
LOC = {n: (np.array([v.co[:] for v in o.data.vertices]), [p.vertices[:] for p in o.data.polygons]) for n, o in objs.items() if not n.startswith(OLD) and not n.endswith('_R')}
ALL = []
for d in (dict(), dict(pan=-25), dict(pan=25), dict(tilt=-20), dict(tilt=20), dict(pan=25, tilt=20), dict(pan=-25, tilt=-20), dict(pan=25, tilt=-20), dict(pan=-25, tilt=20)):
    T = rig.poses(dict(rig.REST, **d)); B = {}
    for n, (V, F) in LOC.items():
        M = np.array(T.get(n, np.eye(4))); W = V @ M[:3, :3].T + M[:3, 3]; B[n] = (BVHTree.FromPolygons([tuple(v) for v in W], F), W.min(0), W.max(0))
    ALL.append(B)
def slab(a, b, d0, d1, r):
    a = np.array(a, float); b = np.array(b, float)
    if np.linalg.norm(b - a) < 1e-6: b = a + np.array([1e-3, 0])
    u = (b - a) / np.linalg.norm(b - a); l = np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); P = []
    for x in (EX - d1, EX - d0):
        for s_, w in ((-r, -r), (l + r, -r), (l + r, r), (-r, r)):
            q = a + u * s_ + n * w; P.append((x * SC, q[0] * SC, q[1] * SC))
    return P, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
def clash(P, F, skip=()):
    bv = BVHTree.FromPolygons(P, F); lo = np.array(P).min(0); hi = np.array(P).max(0); h = set()
    for B in ALL:
        for n, (b, l2, h2) in B.items():
            if n.startswith(skip) or (lo > h2).any() or (l2 > hi).any(): continue
            if b.overlap(bv): h.add(n)
    return h
def e(a): return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
def trace(O, stroke, R, a0, lobe, r, L, close):
    P0 = R * e(a0); out = []; sg = None
    for k in range(N + 1):
        T = O + r * e(lobe + stroke * k / N); D = np.linalg.norm(T); u = T / D; a = (R * R - L * L + D * D) / (2 * D); h = math.sqrt(max(R * R - a * a, 0)); pr = np.array([-u[1], u[0]])
        if sg is None: sg = 1 if u[0] * P0[1] - u[1] * P0[0] > 0 else -1
        out.append((a * u + sg * h * pr, T))
    return out
C = json.load(open(os.path.join(rig_mesh.HERE, 'out', 'gen', 'lid_fast.json'))); n = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 3; k_ = rig.MICRO
for c in C[:n]:
    O = np.array(c['O']); lay = c['lay']; hits = {}; sd = lay['arm'][0] - rig.HORN_T; EARX = {'U': rig.X_UL_EAR, 'L': rig.X_LL_EAR}
    for w, close in (('U', rig.UL_CLOSE), ('L', rig.LL_CLOSE)):
        m = c[w]; rd = lay[w]; ld = EARX[w]
        for P, T in trace(O, c['stroke'], m['R'], m['lever'], m['lobe'], m['arm'], m['rod'], close):
            for lab, a, b, d0, d1, r, skip in (('rod', P, T, rd[0], rd[1], 2.1, ()), ('lobe', O, T, lay['arm'][0], lay['arm'][1], 3.0, ('EyeFrame',)), ('lever', P * 6.5 / m['R'], P, ld[0], ld[1], 3.0, ()),
                                               ('lever pin', P, P, min(rd[0], ld[0]), max(rd[1], ld[1]), 1.7, ()), ('horn pin', T, T, lay['arm'][1], rd[0], 1.7, ())):
                h = clash(*slab(a, b, d0, d1, r), skip)
                if h: hits.setdefault(w + ' ' + lab, set()).update(h)
    ax, pr = e(c['body']), e(c['body'] + 90); a0, a1, hw = -k_['shaft_off'] - 0.3, k_['L'] - k_['shaft_off'] + 0.3, k_['W'] / 2 + 0.2
    P = [((EX - d) * SC,) + tuple((O + a * ax + w_ * pr) * SC) for d in (sd - 23.6, sd - 1.0) for a in (a0, a1) for w_ in (-hw, hw)]
    hb = clash(P, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    print('LIDVERIFY', c['layout'], 'servo', c['O'], 'body', c['body'], '| member hits', {k: sorted(v) for k, v in hits.items()} or 'none', '| body touches', sorted(hb) or 'nothing')
