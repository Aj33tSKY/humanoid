"""fit the CC0 head to the skeleton: per-axis affine from landmarks -> report node standoffs"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import *

def load_base(tag='anim'):
    A = os.path.join(HERE, 'blender', 'assets'); info = json.load(open(os.path.join(A, 'base_head.json')))[tag]
    bpy.ops.wm.ply_import(filepath=os.path.join(A, f'base_head_{tag}.ply')); o = bpy.context.selected_objects[0]; o.name = 'BaseHead'
    eL, eR = Vector(info['eyes']['L']), Vector(info['eyes']['R']); mid = (eL + eR) / 2
    # metres -> mm, eye midpoint -> origin, -Y forward -> +Y forward
    M = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(1000, 4) @ Matrix.Translation(-mid)
    o.data.transform(M); o.matrix_world = Matrix.Identity(4)
    return o, abs(eL.x - eR.x) * 1000 / 2

def profile(o, x_tol=1.5):
    """midline (x~0) front profile: list of (z, max y)"""
    pts = {}
    for v in o.data.vertices:
        if abs(v.co.x) < x_tol:
            k = round(v.co.z); pts[k] = max(pts.get(k, -1e9), v.co.y)
    return sorted(pts.items())

def landmarks(o):
    P = profile(o)
    nose = max(((z, y) for z, y in P if -70 < z < -10), key=lambda t: t[1])
    # chin (pogonion): most forward point below the mouth; mouth = most recessed point between nose and chin
    below = [(z, y) for z, y in P if z < nose[0] - 25 and z > nose[0] - 95]
    chin = max(below, key=lambda t: t[1])
    menton = min(((z, y) for z, y in P if y > chin[1] - 25 and z < chin[0]), key=lambda t: t[0])
    return dict(nose=nose, chin=chin, menton=menton)

if __name__ == '__main__':
    reset(); o, ex0 = load_base()
    L0 = landmarks(o); print('BASE half-IPD', round(ex0, 1), 'landmarks (z,y):', {k: tuple(round(a, 1) for a in v) for k, v in L0.items()})
    NN = {n['part'] + ('' if n['part'] not in ('Jaw', 'LipUpLever', 'LipCLever', 'BrowCSlider') else '@%.0f,%.0f' % (n['front_centre'][0], n['front_centre'][2])): n for n in nodes()}
    for k, n in NN.items(): pass
    print('targets: eye x 44.95 | nose tip (z,y) (-57,66.7) | chin node (z,y) (-140.2,50.4)')

# ---------------------------------------------------------------- warp
import numpy as np
STANDOFF = 4.5          # node front face -> outer skin (boss 0.8 + post ~1.2 + plate 2.5)

def pchip(xk, yk):
    xk, yk = np.asarray(xk, float), np.asarray(yk, float); h = np.diff(xk); d = np.diff(yk) / h
    m = np.zeros_like(xk); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xk) - 1):
        m[i] = 0 if d[i - 1] * d[i] <= 0 else (3 * (h[i - 1] + h[i])) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    def f(x):
        x = np.asarray(x, float); i = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2); t = (x - xk[i]) / h[i]
        h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
        y = h00 * yk[i] + h10 * h[i] * m[i] + h01 * yk[i + 1] + h11 * h[i] * m[i + 1]
        lo, hi = x < xk[0], x > xk[-1]; y[lo] = yk[0] + (x[lo] - xk[0]) * m[0]; y[hi] = yk[-1] + (x[hi] - xk[-1]) * m[-1]; return y
    return f

# base landmark z (mm, eye centre = 0)  ->  our z (real mm)
ZK = [(-260, -300), (-115, -153), (-97, -135), (-80, -103), (-75, -93), (-66, -84), (-51, -72), (-33, -60), (0, 0), (21, 50), (60, 98), (114, 140)]
SX = 44.95 / 32.3

def y_scale(z):            # depth scale varies with height: big brows, forward chin
    return pchip([-160, -135, -100, -60, 0, 50, 100, 160], [1.7, 2.35, 1.6, 1.6, 1.85, 2.05, 1.6, 1.4])(z)

def affine(V):
    W = V.copy(); W[:, 2] = pchip(*zip(*ZK))(V[:, 2]); W[:, 0] = V[:, 0] * SX; W[:, 1] = V[:, 1] * y_scale(W[:, 2]); return W

def rbf_warp(V, C, D, sigma=22.0, lam=1e-3):
    """gaussian RBF displacement: control points C (k,3) get displacement D (k,3); decays to 0 far away"""
    K = np.exp(-((C[:, None, :] - C[None, :, :]) ** 2).sum(-1) / (2 * sigma ** 2)); w = np.linalg.solve(K + lam * np.eye(len(C)), D)
    out = V.copy()
    for s in range(0, len(V), 4000):
        P = V[s:s + 4000]; out[s:s + 4000] += np.exp(-((P[:, None, :] - C[None, :, :]) ** 2).sum(-1) / (2 * sigma ** 2)) @ w
    return out

def skin_targets():
    """node constraints: the skin passes STANDOFF in front of every outward node (gum nodes face inward: not skin)"""
    T = []
    for n in nodes():
        if n['part'].startswith('Gum_'): continue
        p, nv = np.array(n['front_centre']), np.array(n['normal']); T.append((n['part'], p, nv / np.linalg.norm(nv)))
    return T

def ray_hit(bvh, p, n):
    for d in (n, -n):
        h = bvh.ray_cast(Vector(p - d * 0.01 * 0), Vector(d), 80)
        if h[0] is not None: return np.array(h[0]), (1 if d is n else -1) * h[3]
    return None, None

def mesh_set(o, V):
    o.data.vertices.foreach_set('co', V.ravel()); o.data.update()

def fit(o, iters=4, report=True):
    V0 = np.array([v.co[:] for v in o.data.vertices]); V = affine(V0); mesh_set(o, V)
    T = skin_targets()
    for it in range(iters):
        bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
        C, D, rep = [], [], []
        for name, p, n in T:
            # signed skin distance along the node normal (front face -> skin)
            hit = bvh.ray_cast(Vector(p + n * 80), Vector(-n), 200)
            if hit[0] is None: rep.append((name, None)); continue
            q = np.array(hit[0]); s = float(np.dot(q - p, n)); rep.append((name, round(s, 1)))
            C.append(q); D.append(n * (STANDOFF - s))
        if report: print('ITER', it, rep)
        V = rbf_warp(V, np.array(C), np.array(D)); mesh_set(o, V)
    return o

# ---------------------------------------------------------------- keep-out (skin must clear the skeleton)
CLEAR = 4.5                                     # skeleton point -> outer skin  (plate 2.5 + 2.0 air)
EYE_OPEN = (29.0, 27.0)                         # eye-opening ellipse semi-axes (x, z) around each eye centre: lids live here
EYE_PARTS = ('Eye_', 'EyeCap_', 'LidUp_', 'LidLow_')

def in_eye_open(P):
    ex = 44.95; return ((((np.abs(P[:, 0]) - ex) / EYE_OPEN[0]) ** 2 + (P[:, 2] / EYE_OPEN[1]) ** 2) < 1.0) & (P[:, 1] > -5)

CRANIUM = ('Forehead', 'Cortex', 'Core', 'EyeFrame_', 'TieBar', 'PanArm', 'Yoke_', 'Tilt')   # skull structure: covered later by a dome, not face plates
FACE_ZONE = dict(y=-10.0, z=(-160.0, 80.0), x=80.0)

def skeleton_points(objs, voxel=1.5):
    pts = []
    for n, ob in objs.items():
        if n.startswith('_') or n.startswith(CRANIUM): continue
        V = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        if n.startswith(EYE_PARTS): V = V[~in_eye_open(V)]
        V = V[(V[:, 1] > FACE_ZONE['y']) & (V[:, 2] > FACE_ZONE['z'][0]) & (V[:, 2] < FACE_ZONE['z'][1]) & (np.abs(V[:, 0]) < FACE_ZONE['x'])]
        pts.append(V)
    P = np.vstack(pts); _, i = np.unique(np.floor(P / voxel).astype(np.int64), axis=0, return_index=True); return P[i]

def vnormals(o):
    o.data.update(); N = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('normal', N); return N.reshape(-1, 3)

def keepout(o, P, sigma=8.0, report=True):
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); S, Vv = [], []
    for q in P:
        loc, nrm, idx, dist = bvh.find_nearest(Vector(q), 60)
        if loc is None: continue
        d = float(np.dot(np.array(q) - np.array(loc), np.array(nrm)))
        if d > -CLEAR: S.append(loc[:]); Vv.append(d + CLEAR)
    if report: print('KEEPOUT violations', len(S), 'max', round(max(Vv), 1) if Vv else 0)
    if not S: return 0
    S, Vv = np.array(S), np.array(Vv)
    _, k = np.unique(np.floor(S / 3.0).astype(np.int64), axis=0, return_inverse=True)   # keep the worst per 3 mm cell
    best = {}
    for j, c in enumerate(k.ravel()):
        if c not in best or Vv[j] > Vv[best[c]]: best[c] = j
    sel = np.array(list(best.values())); S, Vv = S[sel], Vv[sel] + 0.3
    V = np.array([v.co[:] for v in o.data.vertices]); Nv = vnormals(o); push = np.zeros(len(V))
    for s0 in range(0, len(S), 300):
        d2 = ((V[:, None, :] - S[None, s0:s0 + 300, :]) ** 2).sum(-1); push = np.maximum(push, (Vv[None, s0:s0 + 300] * np.exp(-d2 / (2 * sigma ** 2))).max(1))
    mesh_set(o, V + Nv * push[:, None]); return len(S)

def node_fix(o, report=False):
    T = skin_targets(); bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); C, D, rep = [], [], []
    for name, p, n in T:
        hit = bvh.ray_cast(Vector(p + n * 80), Vector(-n), 200)
        if hit[0] is None: continue
        q = np.array(hit[0]); s = float(np.dot(q - p, n)); rep.append((name, round(s, 1))); C.append(q); D.append(n * (STANDOFF - s))
    if report: print('NODES', rep)
    V = np.array([v.co[:] for v in o.data.vertices]); mesh_set(o, rbf_warp(V, np.array(C), np.array(D), sigma=12.0)); return rep

# ---------------------------------------------------------------- radial keep-out (robust): skin radius >= skeleton envelope + CLEAR
RC = np.array([0.0, -40.0, -20.0])           # centre of the radial parametrisation (inside the head)
RES = 0.5                                     # grid resolution, degrees
FACE_Y = (-30.0, -10.0)                       # skeleton points with y > FACE_Y[0] count; skin blends in from FACE_Y[0]..FACE_Y[1]

def to_sph(P):
    d = P - RC; r = np.linalg.norm(d, axis=1); az = np.degrees(np.arctan2(d[:, 0], d[:, 1])); el = np.degrees(np.arcsin(np.clip(d[:, 2] / r, -1, 1))); return az, el, r

def grid_idx(az, el):
    return np.clip(((az + 180) / RES).astype(int), 0, int(360 / RES) - 1), np.clip(((el + 90) / RES).astype(int), 0, int(180 / RES) - 1)

def envelope(P):
    """required skin radius per direction: every skeleton point q demands r >= r_q cos(a) + sqrt(CLEAR^2 - (r_q sin a)^2) within angle a"""
    az, el, r = to_sph(P); ia, ie = grid_idx(az, el); H = np.full((int(360 / RES), int(180 / RES)), -1.0)
    np.maximum.at(H, (ia, ie), r)
    R = H.copy(); rmax = 160.0; amax = np.degrees(np.arcsin(CLEAR / 60.0)); n = int(amax / RES) + 1
    for di in range(-n, n + 1):
        for dj in range(-n, n + 1):
            a = np.radians(np.hypot(di, dj) * RES)
            S = np.roll(np.roll(H, di, 0), dj, 1); ok = S > 0
            disc = CLEAR ** 2 - (S * np.sin(a)) ** 2; val = np.where(ok & (disc > 0), S * np.cos(a) + np.sqrt(np.maximum(disc, 0)), -1)
            R = np.maximum(R, val)
    return R

def smooth_max(F, mask, it=12):
    """smooth a push field while never going below it"""
    G = F.copy()
    for _ in range(it):
        B = (G + np.roll(G, 1, 0) + np.roll(G, -1, 0) + np.roll(G, 1, 1) + np.roll(G, -1, 1)) / 5.0
        G = np.maximum(F, B)
    return G

def sample(F, az, el):
    x = (az + 180) / RES - 0.5; y = (el + 90) / RES - 0.5; x0 = np.clip(np.floor(x).astype(int), 0, F.shape[0] - 2); y0 = np.clip(np.floor(y).astype(int), 0, F.shape[1] - 2)
    fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
    return F[x0, y0] * (1 - fx) * (1 - fy) + F[x0 + 1, y0] * fx * (1 - fy) + F[x0, y0 + 1] * (1 - fx) * fy + F[x0 + 1, y0 + 1] * fx * fy

def fill_holes(Sk, it=6):
    S = Sk.copy()
    for _ in range(it):
        m = S <= 0
        if not m.any(): break
        N = np.stack([np.roll(S, 1, 0), np.roll(S, -1, 0), np.roll(S, 1, 1), np.roll(S, -1, 1)]); N = np.where(N > 0, N, np.nan)
        with np.errstate(all='ignore'): f = np.nanmax(N, 0)
        S = np.where(m & ~np.isnan(f), f, S)
    return S

def keepout_radial(o, P, report=True):
    P = P[P[:, 1] > FACE_Y[0]]
    Req = envelope(P)
    V = np.array([v.co[:] for v in o.data.vertices]); az, el, r = to_sph(V)
    # skin radius map (max over skin verts per cell) to know where to push
    ia, ie = grid_idx(az, el); Sk = np.full(Req.shape, -1.0); np.maximum.at(Sk, (ia, ie), r)   # OUTERMOST skin per direction
    Sk = fill_holes(Sk)
    push = np.where((Req > 0) & (Sk > 0), np.maximum(Req - Sk, 0), 0.0)
    if report:
        k = np.unravel_index(np.argsort(push, axis=None)[-5:], push.shape); print('TOP push (az,el,mm)', [(round(a * RES - 180), round(b * RES - 90), round(float(push[a, b]), 1)) for a, b in zip(*k)])
    push = smooth_max(push, None, 16)
    p = sample(push, az, el); w = np.clip((V[:, 1] - FACE_Y[0]) / (FACE_Y[1] - FACE_Y[0]), 0, 1); p *= w
    d = (V - RC) / r[:, None]; mesh_set(o, V + d * p[:, None])
    if report: print('KEEPOUT pushed verts', int((p > 0.05).sum()), 'max push', round(float(p.max()), 1))
    return p

def check_clear(o, P):
    P = P[P[:, 1] > FACE_Y[0]]; V = np.array([v.co[:] for v in o.data.vertices]); az, el, r = to_sph(V); ia, ie = grid_idx(az, el)
    Sk = np.full((int(360 / RES), int(180 / RES)), -1.0); np.maximum.at(Sk, (ia, ie), r); Sk = fill_holes(Sk)
    qa, qe, qr = to_sph(P); m = sample(Sk, qa, qe) - qr; bad = m < CLEAR - 0.3
    order = np.argsort(m[bad])[:8]; print('CLEAR check (radial): violations', int(bad.sum()), 'worst', [(round(float(x), 1), tuple(np.round(q).astype(int))) for x, q in zip(m[bad][order], P[bad][order])])
