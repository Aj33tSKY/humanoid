"""Blender -b [out/gen/head_anim.blend] --python blender/clear_check.py : REAL-WORLD clearance of every pair of parts and plates,
static and moving, over the FULL range of motion. Without a blend file: skeleton only, built from rig.py (for iterating on the rig).
Poses (rig.range_states): every axis at both ends, corner poses covering every combination of three axes' ends, Latin-hypercube
samples of all axes together, and the animation's key poses. Rule (rig.clear_need):
    moving pair: 0.4 mm (two printed faces + pin play) + what the gap loses when every servo sits 5 % of its stroke off (about
                 1.5 deg on a 30 deg stroke: backlash, horn spline, calibration), at most 1.5 mm in all
    static pair: touching by design (bolted faces) or a fit gap of at least 0.2 mm: nothing in between, no overlap
Negative gap = one part inside the other. Fits that slide or turn on each other by design (pinned neighbours, arms on horns, sliders
on rods: out/skel_allowed.json + drc pins) are skipped; ball joints are measured in joined_check.py; a fixed plate beside fixed parts
is static_hits' and the mounts' business. Every mesh gets ONE search tree in its rest frame, a pose only transforms the query
points, and the pairs are shared between NP processes.  -> out/clear_check.json   env ONLY=name,name limits the pairs."""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def inside(tr, q):
    """q inside the closed mesh of tree tr: an odd number of crossings along two different rays (the nearest face's normal alone
    is wrong beside an edge)"""
    for dv in (Vector((0.5377, 0.6917, 0.4821)), Vector((-0.3015, 0.3015, -0.9045))):
        n = 0; o = Vector(q)
        while n < 64:
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            n += 1; o = h[0] + dv * 1e-4
        if n % 2 == 0: return False
    return True
import rig_mesh; rig = rig_mesh.rig; HERE = rig_mesh.HERE
import export_anim
t0 = time.time(); NP = int(os.environ.get('NP', 2)); PART = os.environ.get('PART'); OUT = os.path.join(HERE, 'out', 'clear_check.json')
if PART is None:                                                  # driver: NP copies of this script, each takes every NP-th pair
    import subprocess
    cmd = [bpy.app.binary_path, '-b'] + ([bpy.data.filepath] if bpy.data.filepath else []) + ['--python', os.path.abspath(__file__)]
    ps = [subprocess.Popen(cmd, env=dict(os.environ, PART=str(i)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(NP)]
    txt = [p.communicate()[0] for p in ps]; out = []; head = ''
    for i, t in enumerate(txt):
        if 'CLEARPART' not in t: print('CLEAR Error in part', i, t[-1500:]); continue
        d = json.load(open(OUT + f'.{i}')); out += d['out']; head = d['head']; os.remove(OUT + f'.{i}')
    out.sort(key=lambda r: r['gap'] - r['need']); Ls = [r for r in out if not r['a'].endswith('_R') and not (r['b'].endswith('_R') and r['a'].endswith('_L'))]
    print(f"CLEAR {head}; under the need: {len(out)} ({len(Ls)} listed: left / centre)  {time.time() - t0:.0f} s")
    for r in Ls: print(f"CLEAR   {r['kind']:6s} {r['a']:16s} {r['b']:16s} gap {r['gap']:5.2f} need {r['need']:4.2f} (drift loss {r['drift']:4.2f}) {r['where']}")
    json.dump(out, open(OUT, 'w'), indent=1); sys.exit(0)
PART = int(PART); sc = bpy.context.scene; RNG = 1.6; STATIC_MIN, TOUCH = 0.2, 0.02
if bpy.data.filepath:                                             # head_anim.blend: skeleton + plates
    sc.frame_set(next(m.frame for m in sc.timeline_markers if m.name == 'rest'))
    objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) and not o.name.startswith(('_', 'HW_', 'GX_', 'Rivet', 'rivet'))}
else:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    objs = {n: o for n, o in rig_mesh.build().items() if not n.startswith(('HW_', 'GX_'))}
base = lambda n: (n[:-2] if n[-2:] in ('_L', '_R') else n)
V = {n: np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for n, o in objs.items()}          # rest pose, world mm
WJ = {}
def samples(o, Vw, step=3.0):
    """query points of a mesh: its vertices + points spread over every large face (two big flat faces can lie 0.1 mm apart with no
    vertex of either anywhere near)"""
    o.data.calc_loop_triangles(); n = len(o.data.loop_triangles); T = np.empty(n * 3, np.int32); o.data.loop_triangles.foreach_get('vertices', T)
    A, B, C = (Vw[T[k::3]] for k in range(3)); m = np.maximum(np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - B, axis=1)), np.linalg.norm(A - C, axis=1)); out = [Vw]
    for k in np.nonzero(m > step)[0]:
        n = min(int(np.ceil(m[k] / step)), 60); w = WJ.get(n)
        if w is None: w = WJ[n] = np.array([(i, j) for i in range(n + 1) for j in range(n + 1 - i) if not (i + j == 0 or (i == n) or (j == n))]) / n
        out.append(A[k] + w[:, :1] * (B[k] - A[k]) + w[:, 1:] * (C[k] - A[k]))
    return np.vstack(out)
SP = {n: samples(o, V[n], 5.0) for n, o in objs.items()}
CELL = 2.0; OCC = {}
def occ(n):
    """coarse map of where mesh n's surface is (2 mm cells, grown by 4 mm): a numpy lookup throws out almost every query point
    before the exact nearest-surface search"""
    if n not in OCC:
        P = samples(objs[n], V[n], CELL); o0 = P.min(0) - 3 * CELL; I = np.floor((P - o0) / CELL).astype(int); G = np.zeros(tuple(I.max(0) + 4), bool)
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                for dz in (-2, -1, 0, 1, 2): G[I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz] = True
        OCC[n] = (o0, G)
    return OCC[n]
def near(n, Q):
    o0, G = occ(n); I = np.floor((Q - o0) / CELL).astype(int); ok = ((I >= 0) & (I < np.array(G.shape))).all(1); r = np.zeros(len(Q), bool)
    r[ok] = G[I[ok, 0], I[ok, 1], I[ok, 2]]; return np.nonzero(r)[0]
BV = {n: BVHTree.FromPolygons([tuple(v) for v in V[n]], [p.vertices[:] for p in o.data.polygons]) for n, o in objs.items()}
CAR = {n: (o.parent.name if o.parent and o.parent.name in objs else n) for n, o in objs.items()}            # a plate rides on its carrier
BB = {n: (V[n].min(0), V[n].max(0)) for n in objs}; ns = sorted(objs)
S = rig.range_states() + [s for _, s in export_anim.states()]
POSE = []; ST = []; PI = []
for si, s in enumerate(S):
    try: T = rig.poses(s)
    except Exception: continue
    POSE.append({n: np.array(T[CAR[n]]) if CAR[n] in T else None for n in ns}); PI.append(si); ST.append({k: round(v, 1) for k, v in s.items() if abs(v - rig.REST.get(k, 0)) > 1e-6})
I4 = np.eye(4); M = lambda P, n: I4 if P[n] is None else P[n]
PINV = [{n: np.linalg.inv(m) for n, m in P.items() if m is not None} for P in POSE]
PIN = {frozenset(base(x) for x in j['parts']) for j in json.load(open(os.path.join(HERE, 'out', 'drc.json')))['pins']}
FIT = {frozenset((a, b)) for a, b, _ in json.load(open(os.path.join(HERE, 'out', 'skel_allowed.json')))}
def fit(a, b): return frozenset((base(a), base(b))) in PIN or frozenset((a, b)) in FIT or 'GuideRods' in (a, b) or frozenset((base(a), base(b))) in rig.JOINED
REL = {}
def rels(a, b):                                                   # a's rest points -> b's rest frame, one 4x4 per pose; None if they never move apart
    if (a, b) not in REL:
        if all(P[a] is None and P[b] is None for P in POSE[:3]) and all(P[a] is None and P[b] is None for P in POSE): REL[(a, b)] = None
        else:
            L = [(I4 if P[b] is None else PINV[i][b]) @ M(P, a) for i, P in enumerate(POSE)]; REL[(a, b)] = L if max(np.abs(x - L[0]).max() for x in L) > 1e-5 else None
    return REL[(a, b)]
RI = {}
def rinv(a, b):                                                   # the same list, inverted (b -> a), kept
    if (a, b) not in RI: RI[(a, b)] = [np.linalg.inv(x) for x in (rels(a, b) or [I4])]
    return RI[(a, b)]
corner = lambda n: np.array([[BB[n][i][0], BB[n][j][1], BB[n][k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
SUB = {}
def subset(s, t, L):
    """the points of s that can come near t at all: inside the box that t sweeps in s's frame over every pose (+ margin), found once.
    L: t -> s, one per pose"""
    if (s, t) not in SUB:
        C = np.vstack([corner(t) @ Mx[:3, :3].T + Mx[:3, 3] for Mx in L]); lo, hi = C.min(0) - RNG - 3.0, C.max(0) + RNG + 3.0
        SUB[(s, t)] = np.nonzero(((SP[s] > lo) & (SP[s] < hi)).all(1))[0]
    return SUB[(s, t)]
def pair_gap(a, b, Mab, cur):
    """smallest gap between a and b when a sits at Mab in b's rest frame, if under cur: (gap, point, vector to the other part, from, to).
    Both ways: a face can pass a corner that has no vertex of its own nearby."""
    r = None; La = rels(a, b) or [I4]
    for s, t, Mx in ((a, b, Mab), (b, a, np.linalg.inv(Mab))):
        sub = subset(s, t, rinv(a, b) if s == a else La)
        if not len(sub): continue
        Q = SP[s][sub] @ Mx[:3, :3].T + Mx[:3, 3]; ix = near(t, Q); NQ[0] += len(ix)
        for k in ix:
            h = BV[t].find_nearest(tuple(Q[k]), max(cur, 0.05) if cur > 0 else 3.0)
            if h[0] is None: continue
            dd = -h[3] if ((Q[k] - np.array(h[0])) @ np.array(h[1]) < -1e-6 and inside(BV[t], Q[k])) else h[3]          # inside the other part: negative
            if dd < cur: cur = dd; r = (dd, int(sub[k]), np.array(h[0]) - Q[k], s, t)
    return r
def mrel(st, a, b):
    T = rig.poses(st); f = lambda n: np.array(T[CAR[n]]) if CAR[n] in T else I4
    return np.linalg.inv(f(b)) @ f(a)
DRIFT = 0.05; HARD = dict(jaw=0.0)                                # every servo may sit 5 % of its stroke off (about 1.5 deg on 30); the jaw closes onto its rest pads
TM = {'setup': time.time() - t0}; t1 = time.time(); NQ = [0]
best = {}; ip = -1; ONLY = [k for k in os.environ.get('ONLY', '').split(',') if k]
for i, a in enumerate(ns):
    for b in ns[i + 1:]:
        if CAR[a] == b or CAR[b] == a or fit(a, b): continue                      # a plate on its own carrier: the mounts' business
        if ONLY and not any(k in a or k in b for k in ONLY): continue
        if (BB[a][0] > BB[b][1] + 60).any() or (BB[b][0] > BB[a][1] + 60).any(): continue      # never within reach of each other
        L = rels(a, b)
        if (a.startswith('GP_') or b.startswith('GP_')) and L is None: continue     # a fixed plate beside fixed parts / plates
        ip += 1
        if ip % NP != PART: continue
        seen = set()
        for pi, Mx in enumerate(L if L else [I4]):
            kx = np.round(Mx, 5).tobytes()
            if kx in seen: continue                                   # same relative position as an earlier pose
            seen.add(kx)
            r = pair_gap(a, b, Mx, best[(a, b)][0] if (a, b) in best else RNG)
            if r: best[(a, b)] = r + (pi,)
TM['pairs'] = time.time() - t1; t1 = time.time()
out = []
for (a, b), (d, vi, nv, s, t, pi) in best.items():
    if rels(a, b) is None:
        if d < -TOUCH or TOUCH < d < STATIC_MIN: out.append(dict(a=s, b=t, kind='static', gap=round(d, 2), need=STATIC_MIN, drift=0.0, where=[round(float(x), 1) for x in SP[s][vi]]))
        continue
    # drift: how much of this gap is lost when each servo sits DRIFT of its stroke off, either way (a ball turning in place or a lid
    # gliding over the eye loses nothing; a link that stops just short of a plate loses its overshoot)
    loss = 0.0; M0 = rels(a, b)[pi]
    if d < 1.5:
        for k, (lo_, hi_) in rig.RANGE.items():
            g = d
            for sg in (-1, 1):
                st = dict(S[PI[pi]]); st[k] = st.get(k, rig.REST[k]) + sg * DRIFT * (hi_ - lo_)
                if k in HARD and st[k] < HARD[k]: continue
                try: Mx = mrel(st, a, b)
                except Exception: continue
                if np.abs(Mx - M0).max() < 1e-7: break                # this axis does not move the pair
                r = pair_gap(a, b, Mx, g)
                if r: g = r[0]
            loss += d - g
    need = rig.clear_need(loss)
    if d < need - 0.005:
        Mw = M(POSE[pi], s); dr = M(POSE[pi], t)[:3, :3] @ (nv / max(np.linalg.norm(nv), 1e-9))
        out.append(dict(a=s, b=t, kind='moving', gap=round(d, 2), need=round(need, 2), drift=round(loss, 2), pose=ST[pi], dir=[round(float(x), 2) for x in dr],
                        where=[round(float(x), 1) for x in Mw[:3, :3] @ SP[s][vi] + Mw[:3, 3]]))
json.dump(dict(out=out, head=f'{len(ns)} meshes, {len(POSE)} poses ({len(S) - len(POSE)} unsolved), near pairs {len(best)}x{NP}'), open(OUT + f'.{PART}', 'w')); TM['drift'] = time.time() - t1; print('CLEARPART', PART, len(best), {k: round(v, 1) for k, v in TM.items()}, NQ)
