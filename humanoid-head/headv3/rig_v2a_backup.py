"""Head v3 rig: every mechanism's geometry (as primitive ops), kinematics and poses. Pure python (also runs inside Fusion).

Frame: origin between the eye centres, x = head's left, y = forward, z = up, mm. Left-side parts are defined; right-side
parts are x-mirrors posed by the mirrored transform M T M (eyes pan the same way: handled explicitly).
Primitive ops (consumed by fusion_head.py):
  plate  : o,u,v frame, t=(t0,t1) along w=u x v, outline = segments in (a,b): ('L',p,q) ('A',p,m,q) ('C',c,r); cut=True cuts
  holes  : o,u,v, t=(t0,t1), pts=[(a,b,d)]   (cut)
  sphere : c, r   cavity : c, r (cut)   cyl : p, q, r   cone : c (apex), d (unit), h, half (deg) (cut)
  band   : c, r0, r1, th0, th1  (spherical shell band about the x axis through c, th from +y toward +z, deg)
"""
import math, importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
_spec = importlib.util.spec_from_file_location('layout', os.path.join(_HERE, 'layout.py'))
L = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(L)

BUSH, TAP = L.BUSHING_D, L.HOLE_D
EX = L.EYE_SPACING / 2                         # 37.455
E = (EX, 0.0, 0.0)                             # left eye centre


# ================================================================ vector / 2D helpers
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): return math.sqrt(dot(a, a))
def unit(a): n = norm(a); return tuple(x / n for x in a)
def mir(p): return (-p[0], p[1], p[2])
def rot2(p, a, c=(0.0, 0.0)):
    cs, sn = math.cos(a), math.sin(a); dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + cs * dx - sn * dy, c[1] + sn * dx + cs * dy)
def pol(c, r, a_deg): return (c[0] + r * math.cos(math.radians(a_deg)), c[1] + r * math.sin(math.radians(a_deg)))
def d2(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def ang2(p, c): return math.atan2(p[1] - c[1], p[0] - c[0])

def circ_int(c1, r1, c2, r2, prefer):
    d = d2(c1, c2)
    if d > r1 + r2 or d < abs(r1 - r2) or d == 0: return None
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d); h = math.sqrt(max(r1 * r1 - a * a, 0))
    ux, uy = (c2[0] - c1[0]) / d, (c2[1] - c1[1]) / d
    px, py = c1[0] + a * ux, c1[1] + a * uy
    s1, s2 = (px - h * uy, py + h * ux), (px + h * uy, py - h * ux)
    return s1 if d2(s1, prefer) <= d2(s2, prefer) else s2

def bisect(f, lo, hi, n=60):
    xs = [lo + (hi - lo) * k / 200 for k in range(201)]
    for k in sorted(range(200), key=lambda k: abs(f(xs[k]))):
        a, b = xs[k], xs[k + 1]
        if f(a) * f(b) <= 0: break
    else: return None
    for _ in range(n):
        m = (a + b) / 2
        if f(a) * f(m) <= 0: b = m
        else: a = m
    return (a + b) / 2


# ================================================================ 2D outlines
def seg_stadium(c1, r1, c2, r2):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]; Ln = math.hypot(dx, dy); u = (dx / Ln, dy / Ln); n = (-u[1], u[0])
    k = (r1 - r2) / Ln; s = math.sqrt(1 - k * k)
    m1 = (k * u[0] + s * n[0], k * u[1] + s * n[1]); m2 = (k * u[0] - s * n[0], k * u[1] - s * n[1])
    T = lambda c, r, m: (c[0] + r * m[0], c[1] + r * m[1])
    return [('L', T(c1, r1, m1), T(c2, r2, m1)), ('A', T(c2, r2, m1), (c2[0] + r2 * u[0], c2[1] + r2 * u[1]), T(c2, r2, m2)),
            ('L', T(c2, r2, m2), T(c1, r1, m2)), ('A', T(c1, r1, m2), (c1[0] - r1 * u[0], c1[1] - r1 * u[1]), T(c1, r1, m1))]

def seg_poly(pts): return [('L', pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
def seg_rect(a0, a1, b0, b1): return seg_poly([(a0, b0), (a1, b0), (a1, b1), (a0, b1)])
def seg_circle(c, r): return [('C', c, r)]
def seg_hex(c, r, a0=30.0): return seg_poly([pol(c, r, a0 + 60 * k) for k in range(6)])

def seg_hull(pts, r):
    P = sorted(set(pts))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    H = lo[:-1] + hi[:-1]; n = len(H); out = []
    def nr(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); return (dy / l, -dx / l)
    for i in range(n):
        a, b, c = H[i], H[(i + 1) % n], H[(i + 2) % n]; m = nr(a, b); m2 = nr(b, c)
        bx, by = m[0] + m2[0], m[1] + m2[1]; bl = math.hypot(bx, by); bis = (bx / bl, by / bl)
        out.append(('L', (a[0] + r * m[0], a[1] + r * m[1]), (b[0] + r * m[0], b[1] + r * m[1])))
        out.append(('A', (b[0] + r * m[0], b[1] + r * m[1]), (b[0] + r * bis[0], b[1] + r * bis[1]), (b[0] + r * m2[0], b[1] + r * m2[1])))
    return out


# ================================================================ ops
YZ = dict(o=(0.0, 0.0, 0.0), u=(0.0, 1.0, 0.0), v=(0.0, 0.0, 1.0))      # (a,b) = (y,z), t = x
XY = dict(o=(0.0, 0.0, 0.0), u=(1.0, 0.0, 0.0), v=(0.0, 1.0, 0.0))      # (a,b) = (x,y), t = z
XZ = dict(o=(0.0, 0.0, 0.0), u=(0.0, 0.0, 1.0), v=(1.0, 0.0, 0.0))      # (a,b) = (z,x), t = y

def plate(frame, t, outline, cut=False): return dict(op='plate', t=tuple(sorted(t)), outline=outline, cut=cut, **frame)
def holes(frame, t, pts): return dict(op='holes', t=tuple(sorted(t)), pts=pts, **frame)
def cyl(p, q, r): return dict(op='cyl', p=p, q=q, r=r)

def mirror_op(op):
    o = dict(op)
    if op['op'] in ('plate', 'holes'):
        o['o'] = mir(op['o']); o['u'] = mir(op['u']); o['v'] = mul(mir(op['v']), -1)
        fb = lambda p: (p[0], -p[1])
        if op['op'] == 'plate':
            o['outline'] = [('C', fb(s[1]), s[2]) if s[0] == 'C' else (s[0],) + tuple(fb(p) for p in s[1:]) for s in op['outline']]
        else:
            o['pts'] = [(a, -b, d) for a, b, d in op['pts']]
    elif op['op'] in ('sphere', 'cavity', 'band'): o['c'] = mir(op['c'])
    elif op['op'] == 'cyl': o['p'] = mir(op['p']); o['q'] = mir(op['q'])
    elif op['op'] == 'cone': o['c'] = mir(op['c']); o['d'] = mir(op['d'])
    return o


# ================================================================ servos
MICRO = dict(L=22.8, W=12.2, H=22.7, tip=28.4, shaft_off=6.1, ear_span=32.2, ear_w=(-12.8, -10.3))
HORN_T, ARM_T, HORN_R = 2.5, 2.5, 6.0
# ground modules: Core (spine box + servo holders + eye frames), NeckBlock, JawMount (bridge), Forehead, Cortex (cage)
SPINE = dict(x=(26.0, 30.0), y=(-116.0, -74.0), z=(-44.0, 78.0), front=(-78.0, -74.0), back=(-116.0, -112.0))
ROOF_Z = (78.0, 82.0)
BRIDGE_TOP = -44.0
STRUT_AF = 7.0

# name: (S horn seat, w shaft dir, u body dir, parent, struts [(target, pad normal or None)], extra bracket rects (a0,a1,b0,b1))
SERVOS = {
    'eye_pan':   ((0.0, 0.0, 3.0), (0, 0, 1), (0, -1, 0), 'core', [((0.0, -76.0, 10.0), None)], []),
    'eye_tilt':  ((14.0, -45.0, -26.0), (1, 0, 0), (0, -1, 0), 'core', [], [(26.0, 33.0, -8.6, 8.6)]),
    'lid_up':    ((EX + 39.0, -24.0, 36.0), (1, 0, 0), (0, -1, 0), 'core',
                  [((28.0, -90.0, 36.0), None), ((28.0, -79.0, 62.0), None)], []),
    'lid_low':   ((EX + 36.0, -54.0, -22.0), (1, 0, 0), (0, -1, 0), 'core', [((28.0, -95.0, -20.0), None)], []),
    'cheek':     ((71.5, -14.0, -31.5), (1, 0, 0), (0, -1, 0), 'core',
                  [((40.0, -62.0, BRIDGE_TOP), (0, 0, 1)), ((28.0, -80.0, -40.0), None)], []),
    'lip_up':    ((14.0, 8.0, -32.0), (-1, 0, 0), (0, 1, 0), 'bridge', [((12.0, -26.0, -46.0), None)], []),
    'corner_up': ((34.0, -21.0, -47.0), (-1, 0, 0), (0, -1, 0), 'bridge', [((36.0, -40.0, -46.0), None)], []),
    'corner_lo': ((34.0, -21.0, -82.5), (-1, 0, 0), (0, -1, 0), 'bridge', [((36.0, -40.0, -46.0), None)], []),
    'lip_low':   ((12.0, 15.0, -100.0), (0, 1, 0), (0, 0, 1), 'jaw', [((12.0, 4.0, -116.0), None)], []),
    'brow':      ((40.75, -3.0, 66.0), (-1, 0, 0), (0, -1, 0), 'forehead', [], [(-17.8, 28.4, 8.6, 12.2)]),
    'brow_c':    ((-3.75, -3.0, 66.0), (1, 0, 0), (0, -1, 0), 'forehead', [], [(-17.8, 28.4, -12.2, -8.6)]),
    'nose':      ((9.5, -16.0, 66.0), (-1, 0, 0), (0, -1, 0), 'forehead', [], [(-17.8, 28.4, 8.6, 12.2)]),
}
CENTRAL = ('eye_pan', 'eye_tilt', 'brow_c', 'nose')
BRACKET_OPT = {'cheek': dict(tab=(7.0, 7.0), start='horn'), 'lip_up': dict(tab=(9.0, 1.0)), 'lip_low': dict(tab=(9.0, 1.0))}

def perp_frame(p, d):
    d = unit(d); ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = unit(cross(ref, d)); return dict(o=p, u=u, v=cross(d, u))

def hexbar(p, q, af=STRUT_AF):
    """hex-section strut p -> q (flats af)"""
    return plate(perp_frame(p, sub(q, p)), (0.0, norm(sub(q, p))), seg_hex((0, 0), af / math.sqrt(3), 0.0))

def pad(T, n, size=12.0, t=5.0):
    """landing pad on another module's face at T (n = that face's outward normal); returns (ops, strut end point)"""
    k = max(range(3), key=lambda i: abs(n[i])); fr = {0: YZ, 1: XZ, 2: XY}[k]
    ab = {0: (T[1], T[2]), 1: (T[2], T[0]), 2: (T[0], T[1])}[k]
    c = T[k]; e = c + n[k] * t; h = size / 2
    end = tuple(T[i] + n[i] * (t - 0.4) for i in range(3))            # strut ends inside the pad: a slanted end cap can't dip through
    return [plate(fr, (min(c, e), max(c, e)), seg_rect(ab[0] - h, ab[0] + h, ab[1] - h, ab[1] + h)),
            holes(fr, (min(c, e) - 0.1, max(c, e) + 0.1), [(ab[0], ab[1], 3.4)])], end

def servo_frame(name):
    S, w, u = SERVOS[name][:3]; w, u = unit(w), unit(u); return S, w, u, cross(w, u)

def servo_ops(name):
    S, w, u, v = servo_frame(name); k = MICRO
    a0, a1 = -k['shaft_off'], k['L'] - k['shaft_off']; e = (k['ear_span'] - k['L']) / 2
    return [plate(dict(o=add(S, mul(w, -k['tip'])), u=u, v=v), (0.0, k['H']), seg_rect(a0, a1, -k['W'] / 2, k['W'] / 2)),
            plate(dict(o=S, u=u, v=v), k['ear_w'], seg_rect(a0 - e, a1 + e, -k['W'] / 2, k['W'] / 2)),
            cyl(add(S, mul(w, -(k['tip'] - k['H']))), S, 2.5),
            cyl(S, add(S, mul(w, HORN_T)), HORN_R)]

def bracket_ops(name):
    """frame plate on the ears' top side (window for the body, 2 ear screws) + strut(s) to the targets"""
    S, w, u, v = servo_frame(name); k = MICRO
    a0, a1 = -k['shaft_off'], k['L'] - k['shaft_off']; e = (k['ear_span'] - k['L']) / 2
    t = (k['ear_w'][1], k['ear_w'][1] + 2.5); fr = dict(o=S, u=u, v=v)
    opt = BRACKET_OPT.get(name, {}); TA, TB = opt.get('tab', (9.0, 9.0))    # end tabs carry the struts clear of the ears
    ops = [plate(fr, t, seg_rect(a0 - e - TA, a1 + e + TB, -k['W'] / 2 - 2.5, k['W'] / 2 + 2.5))]
    ops += [plate(fr, t, seg_rect(*r)) for r in SERVOS[name][5]]
    ops += [
           plate(fr, t, seg_rect(a0 - 0.3, a1 + 0.3, -k['W'] / 2 - 0.3, k['W'] / 2 + 0.3), cut=True),
           holes(fr, t, [(a0 - e / 2, 0.0, TAP), (a1 + e / 2, 0.0, TAP)])]
    tm = t[1] + 1.5 if opt.get('start') == 'horn' else sum(t) / 2
    ends = [add(add(S, mul(w, tm)), mul(u, a)) for a, tb in ((a0 - e - TA + 3.0, TA), (a1 + e + TB - 3.0, TB)) if tb >= 7.0]
    for T, n in SERVOS[name][4]:
        A = min(ends, key=lambda p: norm(sub(p, T)))
        if n is not None:
            pops, T = pad(T, n); ops = pops + ops
        ops.insert(0, hexbar(A, T))                            # struts first: the window cut also clears them
    return ops

def arm_frame(name):
    """frame + t range of the arm plane on a servo's horn"""
    S, w, u, v = servo_frame(name)
    k = max(range(3), key=lambda i: abs(w[i])); s = 1 if w[k] > 0 else -1
    fr = {0: YZ, 1: XZ, 2: XY}[k]
    t0 = S[k] + s * HORN_T; t1 = t0 + s * ARM_T
    ab = {0: (S[1], S[2]), 1: (S[2], S[0]), 2: (S[0], S[1])}[k]
    return fr, (min(t0, t1), max(t0, t1)), ab

def horn_holes(c, toward):
    """centre screw + 2 horn-arm screws along the arm"""
    a = ang2(toward, c)
    return [(c[0], c[1], 2.6)] + [(*pol(c, r, math.degrees(a)), 1.5) for r in (6.0, 8.5)]


# ================================================================ eyes (gimbal: pan yoke on a fixed tongue, eye tilts in the yoke)
EYE_R, CAV_R, CONE_HALF = L.EYE_R, 16.0, 48.0
YOKE_HALF = 11.0
PAN_LEVER = 26.0                              # tie bar stays clear of the eye at full pan
PAN_S = SERVOS['eye_pan'][0]
PAN_ARM_Z = (PAN_S[2] + HORN_T, PAN_S[2] + HORN_T + ARM_T)          # 5.5 .. 8
TIE_Z = (PAN_ARM_Z[1] + 0.5, PAN_ARM_Z[1] + 3.0)                       # 8.5 .. 11
TILT_TH = -130.0; TILT_LUG_R = 24.0
TILT_LUG = (EX,) + pol((0, 0), TILT_LUG_R, TILT_TH)
TILT_S = SERVOS['eye_tilt'][0]; TILT_CRANK = 16.0
TILT_C = (TILT_S[1], TILT_S[2]); TILT_T0 = (TILT_C[0], TILT_C[1] + TILT_CRANK)
TILT_ROD_L = d2(TILT_T0, TILT_LUG[1:])
CROSSBAR_R = 2.5

# lids + ground frame
SIDE_BAR = (25.8, 28.8)                       # |dx| from the eye centre
UL_R, LL_R = (21.5, 23.0), (23.3, 24.8)
UL_OPEN, LL_OPEN = (50.0, 115.0), (-95.0, -45.0)
UL_CLOSE, LL_CLOSE = -55.0, 40.0
LID_LEVER = 12.0
UL_LEVER0, LL_LEVER0 = 207.5, -110.0          # UL lever points back at mid-stroke, LL lever points down
X_UL_EAR, X_LL_EAR = (20.0, 22.3), (23.3, 25.3)
X_LL_LEVER, X_UL_LEVER = (29.5, 32.0), (32.5, 35.0)
X_LL_ROD, X_UL_ROD = (35.5, 38.0), (38.5, 41.0)
LID_ARM = {'UL': 14.0, 'LL': 10.0}               # UL 14: rod stays >= 10 mm off the shaft
LID_ARM_DIR = {'UL': 0.0, 'LL': 90.0}

def lid_geom(which):
    S = SERVOS['lid_up' if which == 'UL' else 'lid_low'][0]
    O2 = (S[1], S[2]); T0 = pol(O2, LID_ARM[which], LID_ARM_DIR[which])
    P0 = pol((0, 0), LID_LEVER, UL_LEVER0 if which == 'UL' else LL_LEVER0)
    return O2, T0, P0, d2(T0, P0)

# direct arms (anchor in the arm frame's (a,b))
ANCHORS = {'cheek': (18.0, -30.0), 'lip_up': (28.0, -60.0), 'lip_low': (-98.0, 26.0)}
DIRECT = ('cheek', 'lip_up', 'lip_low')

# mouth corner five-bar (yz)
MC_S1 = SERVOS['corner_up'][0][1:]; MC_S2 = SERVOS['corner_lo'][0][1:]
MC_R = 15.0; MC_A1, MC_A2 = 30.0, -45.0
MC_C = (20.0, -70.0)
MC_T1, MC_T2 = pol(MC_S1, MC_R, MC_A1), pol(MC_S2, MC_R, MC_A2)
MC_L1, MC_L2 = d2(MC_C, MC_T1), d2(MC_C, MC_T2)
X_MC_ARM = (29.0, 31.5); X_MC_L1 = (26.5, 29.0); X_MC_L2 = (24.0, 26.5); X_MC_NODE = (19.0, 24.0)

# jaw four-bar (from layout)
J_S, J_A0, J_B0, J_R = L.JAW_SERVO_SHAFT, L.JAW_CRANK_PIN, L.JAW_LINK_JAW_PIN, L.JAW_LINK_SKULL_PIN


# ================================================================ kinematics
def solve_lid(which, close_frac):
    O2, T0, P0, Lr = lid_geom(which)
    rot = math.radians((UL_CLOSE if which == 'UL' else LL_CLOSE) * close_frac)
    P = rot2(P0, rot); T = circ_int(O2, LID_ARM[which], P, Lr, T0)
    return rot, ang2(T, O2) - ang2(T0, O2), P, T

def solve_mouth(a1_deg, a2_deg):
    T1 = pol(MC_S1, MC_R, MC_A1 + a1_deg); T2 = pol(MC_S2, MC_R, MC_A2 + a2_deg)
    return T1, T2, circ_int(T1, MC_L1, T2, MC_L2, MC_C)

def eye_R(pan, tilt):
    cp, sp, ct, st = math.cos(pan), math.sin(pan), math.cos(tilt), math.sin(tilt)
    Rz = [[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]]; Rx = [[1, 0, 0], [0, ct, -st], [0, st, ct]]
    return [[sum(Rz[i][k] * Rx[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def mat_apply(R, v): return tuple(sum(R[i][j] * v[j] for j in range(3)) for i in range(3))

def solve_eyes(pan, tilt):
    """pan servo angle = pan (parallelogram); tilt crank angle psi from the left ball-jointed rod (3D)"""
    lug = add(E, mat_apply(eye_R(pan, tilt), sub(TILT_LUG, E)))
    Q = lambda ps: (EX, TILT_C[0] - TILT_CRANK * math.sin(ps), TILT_C[1] + TILT_CRANK * math.cos(ps))
    psi = bisect(lambda ps: norm(sub(Q(ps), lug)) - TILT_ROD_L, -1.4, 1.4)
    return pan, psi, lug, (None if psi is None else Q(psi))

def solve_jaw(deg):
    th = math.radians(deg); A = rot2(J_A0, th, J_S); Lr = d2(J_B0, J_R)
    Bof = lambda ph: add(rot2(J_B0, ph, J_A0), sub(A, J_A0))
    ph = bisect(lambda ph: d2(Bof(ph), J_R) - Lr, -1.2, 0.3)
    return th, ph, A, Bof(ph)


# ================================================================ 4x4 transforms (row-major, p' = R p + t)
def m_id(): return [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]
def m_mul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def m_rot(axis, a, c):
    x, y, z = unit(axis); cs, sn = math.cos(a), math.sin(a); C = 1 - cs
    R = [[cs + x * x * C, x * y * C - z * sn, x * z * C + y * sn], [y * x * C + z * sn, cs + y * y * C, y * z * C - x * sn],
         [z * x * C - y * sn, z * y * C + x * sn, cs + z * z * C]]
    t = sub(c, mat_apply(R, c))
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0, 0, 0, 1.0]]
def m_tr(t): M = m_id(); M[0][3], M[1][3], M[2][3] = t; return M
def m_mirror(T):
    M = m_id(); M[0][0] = -1.0; return m_mul(M, m_mul(T, M))
def m_align(p0, q0, p1, q1):
    """rigid transform taking segment p0->q0 onto p1->q1 (rod with ball ends)"""
    a, b = unit(sub(q0, p0)), unit(sub(q1, p1)); ax = cross(a, b); s = norm(ax)
    Rm = m_id() if s < 1e-9 else m_rot(ax, math.atan2(s, dot(a, b)), (0, 0, 0))
    Rp = mat_apply([r[:3] for r in Rm[:3]], p0)
    return m_mul(m_tr(sub(p1, Rp)), Rm)
def X(a, yz): return m_rot((1, 0, 0), a, (0.0, yz[0], yz[1]))
def planar(P0, Q0, P, Q):
    """link in a yz plane: moved from P0-Q0 to P-Q"""
    return m_mul(m_tr((0.0, P[0] - P0[0], P[1] - P0[1])), X(ang2(Q, P) - ang2(Q0, P0), P0))


# ================================================================ parts
def P(name, ops, side='L', group='moving', color=None):
    return dict(name=name, ops=ops, side=side, group=group, color=color)

def eye_frame_ops():
    o = [plate(XY, (-2, 2), seg_stadium((EX, 0), 3.75, (EX, -40), 3.75)),
         plate(XY, (-2, 2), seg_stadium((EX - SIDE_BAR[0] - 1.5, -40), 4.0, (EX + SIDE_BAR[0] + 1.5, -40), 4.0))]
    for xs in ((EX + SIDE_BAR[0], EX + SIDE_BAR[1]), (EX - SIDE_BAR[1], EX - SIDE_BAR[0])):
        o.append(plate(YZ, xs, seg_stadium((0, 0), 5.5, (-40, 0), 4.0)))
    o += [hexbar((EX, -40, 0), (24.0, -76.0, 4.0)), hexbar((EX + SIDE_BAR[0] + 1.5, -40, 0), (28.0, -92.0, 8.0)),
          holes(XY, (-3, 3), [(EX, 0, TAP)]),
          holes(YZ, (EX + SIDE_BAR[0] - 0.5, EX + SIDE_BAR[1] + 0.5), [(0, 0, 10.4)]),
          holes(YZ, (EX - SIDE_BAR[1] - 0.5, EX - SIDE_BAR[0] + 0.5), [(0, 0, TAP)])]
    return o

def spine_ops():
    X0, X1 = SPINE['x']; y0, y1 = SPINE['y']; z0, z1 = SPINE['z']
    o = [plate(YZ, (X0, X1), seg_rect(y0, y1, z0, z1)), plate(YZ, (-X1, -X0), seg_rect(y0, y1, z0, z1)),
         plate(XZ, SPINE['back'], seg_rect(z0, z1, -X1, X1)), plate(XZ, SPINE['front'], seg_rect(z0, z1, -X1, X1))]
    for xs in ((6.0, 22.0), (-22.0, -6.0)):                                     # front windows, centre post stays
        o.append(plate(XZ, SPINE['front'], seg_rect(-20.0, 60.0, xs[0], xs[1]), cut=True))
    for xs in ((X0, X1), (-X1, -X0)):                                            # side wall windows
        o.append(plate(YZ, xs, seg_rect(-106.0, -84.0, -10.0, 60.0), cut=True))
    # electronics deck: sloped plate off the back wall, 8 standoffs (M2.5)
    v = unit((0.0, -0.5, -0.866)); fr = dict(o=(0.0, y0, 72.0), u=(1.0, 0.0, 0.0), v=v)
    o += [plate(fr, (0.0, 4.0), seg_rect(-40.0, 40.0, 0.0, 32.0))]
    st = [(a, b) for a in (-30.0, -10.0, 10.0, 30.0) for b in (7.0, 26.0)]
    w = cross(fr['u'], v)
    for a, b in st:
        P0 = add(fr['o'], add(mul(fr['u'], a), mul(v, b)))
        o.append(cyl(P0, sub(P0, mul(w, 7.0)), 3.2))
    o.append(holes(fr, (-7.1, 4.1), [(a, b, 2.2) for a, b in st]))
    # cortex bolt points on the back wall (M3)
    o.append(holes(XZ, SPINE['back'], [(z, x, 3.4) for z in (0.0, 40.0) for x in (-20.0, 20.0)]))
    return o

def pan_nose_ops():
    """pan bracket front extension = lower anchor of the nose guide rods"""
    return [plate(XY, (-7.3, -4.8), seg_rect(-9.0, 9.0, 10.0, 25.0)),
            holes(XY, (-7.4, -4.7), [(x, ROD_Y, ROD_D) for x in NOSE_RODS])]

def core_ops():
    ops = spine_ops() + pan_nose_ops()[:1]
    left = eye_frame_ops()
    for n in SERVOS:
        if SERVOS[n][3] == 'core':
            b = bracket_ops(n)
            if n in CENTRAL: ops += b
            else: left += b
    return ops + left + [mirror_op(o) for o in left] + pan_nose_ops()[1:]

def neck_block_ops():
    x1, y0, y1, z0, z1 = 28.0, -116.0, -84.0, -90.0, BRIDGE_TOP - 4.0          # front clears the MG996R ears/tabs
    o = [plate(YZ, (x1 - 4, x1), seg_rect(y0, y1, z0, z1)), plate(YZ, (-x1, -x1 + 4), seg_rect(y0, y1, z0, z1)),
         plate(XZ, (y1 - 4, y1), seg_rect(z0, z1, -x1, x1)), plate(XZ, (y0, y0 + 4), seg_rect(z0, z1, -x1, x1)),
         plate(XY, (z0, z0 + 4), seg_rect(-x1, x1, y0, y1)),
         holes(XY, (z0 - 0.1, z0 + 4.1), [(0.0, -100.0, 22.0)] + [(x, y, 3.4) for x in (-14.0, 14.0) for y in (-90.0, -110.0)]),
         holes(YZ, (x1 - 4.1, x1 + 0.1), [(y, -62.0, 3.4) for y in (-90.0, -100.0, -110.0)]),       # cortex bolt rows
         holes(YZ, (-x1 - 0.1, -x1 + 4.1), [(y, -62.0, 3.4) for y in (-90.0, -100.0, -110.0)])]
    return o

# ---------------- forehead module: box + rail + 3 guided brow sliders + guided nose slider
ROD_Y, ROD_D, SLIDE_D = 20.0, 3.0, 3.2
BROW_RODS = (30.0, 44.0)                  # left pair (right mirrored)
BROWC_RODS = (-8.0, 8.0)
NOSE_RODS = (-4.0, 4.0)
RAIL_Z = (23.5, 27.5); BAR_Z = (58.0, 62.0)
BROW_Z, NOSE_Z = 43.0, 9.0                # slider centres at rest
LINK_Y = 11.0; SL_ARM = {'brow': 14.0, 'brow_c': 14.0, 'nose': 27.0}
X_LINK = {'brow': (33.25, 35.75), 'brow_c': (-4.0, -1.5), 'nose': (1.5, 4.0)}
X_LUG = {'brow': (30.75, 33.25), 'brow_c': (-6.5, -4.0), 'nose': (4.5, 7.0)}
SLIDER_X = {'brow': (25.0, 49.0), 'brow_c': (-12.0, 12.0), 'nose': (-8.0, 8.0)}
SLIDER_Z = {'brow': BROW_Z, 'brow_c': BROW_Z, 'nose': NOSE_Z}
SLIDE_RODS = {'brow': BROW_RODS, 'brow_c': BROWC_RODS, 'nose': NOSE_RODS}

def forehead_ops():
    W = 56.0
    rods_top = [(x, ROD_Y, ROD_D) for x in BROW_RODS + tuple(-x for x in BROW_RODS) + BROWC_RODS]
    o = [plate(XY, ROOF_Z, seg_rect(-W, W, -30.0, 25.0)),                                  # roof: wide over the servo box,
         plate(XY, ROOF_Z, seg_rect(-30.0, 30.0, SPINE['y'][0], -30.0)),                     # narrow over the spine (cage clears it)
         plate(XY, ROOF_Z, seg_rect(-16.0, 16.0, -104.0, -44.0), cut=True),                  # roof window (wiring / access)
         plate(XZ, (21.0, 25.0), seg_rect(BAR_Z[1], ROOF_Z[0], -W, W)),                      # front wall
         plate(XY, BAR_Z, seg_rect(-W, W, 15.5, 25.0)),                                       # rod top bar
         plate(YZ, (W - 4, W), seg_rect(14.0, 26.0, RAIL_Z[0], ROOF_Z[0])),
         plate(YZ, (-W, -W + 4), seg_rect(14.0, 26.0, RAIL_Z[0], ROOF_Z[0])),
         plate(XY, RAIL_Z, seg_rect(-W, W, 15.0, 26.0)),                                      # brow rail
         holes(XY, (BAR_Z[0] - 0.1, BAR_Z[1] + 0.1), rods_top),
         holes(XY, (RAIL_Z[0] - 0.1, RAIL_Z[1] + 0.1), rods_top + [(x, ROD_Y, ROD_D) for x in NOSE_RODS]),
         holes(YZ, (W - 4.1, W + 0.1), [(20.0, z, 3.4) for z in (36.0, 50.0)]),               # cortex bolt points
         holes(YZ, (-W - 0.1, -W + 4.1), [(20.0, z, 3.4) for z in (36.0, 50.0)]),
         holes(XY, (ROOF_Z[0] - 0.1, ROOF_Z[1] + 0.1), [(x, -20.0, 3.4) for x in (-48.0, 48.0)] + [(x, -100.0, 3.4) for x in (-22.0, 22.0)])]
    for n in SERVOS:
        if SERVOS[n][3] == 'forehead':
            b = bracket_ops(n); o += b if n in CENTRAL else b + [mirror_op(q) for q in b]
    return o

def guide_rod_ops():
    o = [cyl((x, ROD_Y, RAIL_Z[0]), (x, ROD_Y, BAR_Z[1]), ROD_D / 2) for x in BROW_RODS + tuple(-x for x in BROW_RODS) + BROWC_RODS]
    o += [cyl((x, ROD_Y, -7.3), (x, ROD_Y, RAIL_Z[1]), ROD_D / 2) for x in NOSE_RODS]
    return o

def slider_link_geom(name):
    S = SERVOS[name][0]; tip = (S[1] + SL_ARM[name], S[2]); pin = (LINK_Y, SLIDER_Z[name])
    return (S[1], S[2]), tip, pin, d2(tip, pin)

def solve_slider(name, deg):
    O, tip0, pin0, Lk = slider_link_geom(name)
    tip = pol(O, SL_ARM[name], math.degrees(ang2(tip0, O)) + deg)
    pin = (LINK_Y, tip[1] - math.sqrt(Lk * Lk - (LINK_Y - tip[0]) ** 2))
    return tip, pin, pin[1] - pin0[1]

def slider_ops(name):
    x0, x1 = SLIDER_X[name]; zc = SLIDER_Z[name]; xc = (x0 + x1) / 2; xl = X_LUG[name]
    o = [plate(XY, (zc - 4, zc + 4), seg_rect(x0, x1, 16.0, 24.0)),
         plate(YZ, xl, seg_rect(7.5, 16.5, zc - 4, zc + 4)),
         holes(XY, (zc - 4.1, zc + 4.1), [(x, ROD_Y, SLIDE_D) for x in SLIDE_RODS[name]]),
         holes(YZ, (xl[0] - 0.1, xl[1] + 0.1), [(LINK_Y, zc, BUSH)]),
         plate(XZ, (24.0, 29.0), seg_hex((zc, xc), 5.5)),                                    # face-panel node
         holes(XZ, (23.9, 29.1), [(zc, xc, 3.0)])]
    if name == 'nose':                                                                          # nose bar down to a tip node
        o += [plate(XZ, (25.5, 28.5), seg_rect(zc - 28.0, zc, -3.5, 3.5)),
              plate(XZ, (25.5, 30.0), seg_hex((zc - 28.0, 0.0), 5.0)), holes(XZ, (25.4, 30.1), [(zc - 28.0, 0.0, 3.0)])]
    return o

def slider_arm_ops(name):
    fr, t, S2 = arm_frame(name); tip = slider_link_geom(name)[1]
    return [plate(fr, t, seg_stadium(S2, HORN_R, tip, 3.5)), holes(fr, t, horn_holes(S2, tip) + [(tip[0], tip[1], TAP)])]

def slider_link_ops(name):
    _, tip, pin, _ = slider_link_geom(name); xs = X_LINK[name]
    return [plate(YZ, xs, seg_stadium(tip, 3.5, pin, 3.5)), holes(YZ, xs, [(tip[0], tip[1], BUSH), (pin[0], pin[1], TAP)])]

# ---------------- cortex: removable cranium cage of hex tubes + hex hub nodes, bolted to the core modules
CAGE_C, CAGE_R = (0.0, -55.0, 0.0), (106.0, 118.0, 112.0)
CAGE_RINGS = [(0.0, (-90.0, -45.0, 0.0, 45.0, 90.0)),
              (30.0, (-90.0, -45.0, 0.0, 45.0, 90.0)),
              (55.0, (-150.0, -100.0, -50.0, 0.0, 50.0, 100.0, 150.0))]
CAGE_AF, HUB_AF, HUB_T = 8.0, 14.0, 8.0

def cage_pt(eps, phi):
    e, f = math.radians(eps), math.radians(phi)
    return (CAGE_C[0] + CAGE_R[0] * math.cos(e) * math.sin(f), CAGE_C[1] - CAGE_R[1] * math.cos(e) * math.cos(f),
            CAGE_C[2] + CAGE_R[2] * math.sin(e))

def cage_normal(p):
    return unit(tuple((p[i] - CAGE_C[i]) / CAGE_R[i] ** 2 for i in range(3)))

# tabs on core module faces: (centre, outward face normal, (da, db) in the face frame, holes (a, b), cage nodes (ring, phi) -> leg end (a, b))
def cage_tabs():
    yb = SPINE['y'][0]
    return [((48.0, -20.0, ROOF_Z[1]), (0, 0, 1), (12.0, 12.0), [(48.0, -20.0)], [((2, 150.0), (48.0, -20.0)), ((2, 100.0), (48.0, -20.0))]),
            ((22.0, -100.0, ROOF_Z[1]), (0, 0, 1), (12.0, 12.0), [(22.0, -100.0)], [((2, 50.0), (22.0, -100.0))]),
            ((0.0, yb, 20.0), (0, -1, 0), (52.0, 52.0), [(z, x) for z in (0.0, 40.0) for x in (-20.0, 20.0)],
             [((0, 0.0), (10.0, 0.0)), ((0, 45.0), (0.0, 20.0)), ((0, -45.0), (0.0, -20.0))]),
            ((0.0, -116.0, -66.0), (0, -1, 0), (16.0, 36.0), [(-66.0, x) for x in (-12.0, 12.0)], [((0, 0.0), (-62.0, 0.0))])]

def cage_ops():
    rings = [[cage_pt(e, f) for f in fs] for e, fs in CAGE_RINGS]; top = cage_pt(90.0, 0.0)
    left, centre = [], []
    def hub(p, lst):
        n = cage_normal(p); fr = perp_frame(sub(p, mul(n, HUB_T / 2)), n)
        lst += [plate(fr, (0.0, HUB_T), seg_hex((0, 0), HUB_AF / math.sqrt(3), 0.0)), holes(fr, (-0.1, HUB_T + 0.1), [(0.0, 0.0, 3.0)])]
    def side(*xs):
        if all(abs(x) < 1e-6 for x in xs) or (min(xs) < -1e-6 and max(xs) > 1e-6): return centre
        return left if min(xs) >= -1e-6 else None                      # right-only items come from the mirror
    edges = []
    for i, ring in enumerate(rings):
        edges += [(ring[k], ring[k + 1]) for k in range(len(ring) - 1)]
        up = rings[i + 1] if i + 1 < len(rings) else [top]
        for p in ring:
            for q in sorted(up, key=lambda q: norm(sub(p, q)))[:min(2, len(up))]:
                if (p, q) not in edges: edges.append((p, q))
    edges.append((rings[2][0], rings[2][-1]))                          # front brow bar over the forehead roof
    for p, q in edges:
        b = side(p[0], q[0])
        if b is not None: b.append(hexbar(p, q, CAGE_AF))
    for p in [q for r in rings for q in r] + [top]:
        b = side(p[0])
        if b is not None: hub(p, b)
    for T, n, (da, db), hs, legs in cage_tabs():
        k = max(range(3), key=lambda i: abs(n[i])); fr = {0: YZ, 1: XZ, 2: XY}[k]
        ab = {0: (T[1], T[2]), 1: (T[2], T[0]), 2: (T[0], T[1])}[k]
        c = T[k]; e = c + n[k] * 4.0; tt = (min(c, e), max(c, e))
        lst = centre if abs(T[0]) < 1e-6 else left
        lst += [plate(fr, tt, seg_rect(ab[0] - da / 2, ab[0] + da / 2, ab[1] - db / 2, ab[1] + db / 2)),
                holes(fr, (tt[0] - 0.1, tt[1] + 0.1), [(a, b, 3.4) for a, b in hs])]
        for (ri, phi), (a, b) in legs:
            nd = rings[ri][CAGE_RINGS[ri][1].index(phi)]
            end = {0: (c + n[0] * 2.0, a, b), 1: (b, c + n[1] * 2.0, a), 2: (a, b, c + n[2] * 2.0)}[k]
            (side(nd[0], end[0]) or []).append(hexbar(nd, end, CAGE_AF))
    return centre + left + [mirror_op(o) for o in left]

def yoke_ops():
    y0 = (EX, 0)
    return [plate(XY, (2.5, 4.5), seg_stadium((EX - YOKE_HALF, 0), 3.5, (EX + YOKE_HALF, 0), 3.5)),
            plate(XY, (2.5, 4.5), seg_stadium((EX, 0), 4.5, (EX, -PAN_LEVER), 3.5)),          # pan lever (narrow: exits the eye's rear cone)
            plate(XY, (-4.5, -2.5), seg_stadium((EX - YOKE_HALF, 0), 3.5, (EX + YOKE_HALF, 0), 3.5)),
            plate(YZ, (EX + 9.0, EX + 11.5), seg_rect(-3.5, 3.5, -4.5, 4.5)),
            plate(YZ, (EX - 11.5, EX - 9.0), seg_rect(-3.5, 3.5, -4.5, 4.5)),
            holes(XY, (-5, 5), [(EX, 0, BUSH)]),
            holes(XY, (2, 5), [(EX, -PAN_LEVER, BUSH)]),
            holes(YZ, (EX - 12, EX + 12), [(0, 0, TAP)])]

def eye_ops():
    lug = TILT_LUG[1:]; root = pol((0, 0), CAV_R + 1.0, TILT_TH)
    return [dict(op='sphere', c=E, r=EYE_R), dict(op='cavity', c=E, r=CAV_R),
            dict(op='cone', c=E, d=(0.0, -1.0, 0.0), h=EYE_R + 4, half=CONE_HALF),
            plate(YZ, (EX - 1.5, EX + 1.5), seg_stadium(root, 4.0, lug, 3.0)),
            holes(YZ, (EX - 2, EX + 2), [(lug[0], lug[1], BUSH)]),
            holes(YZ, (EX - EYE_R - 1, EX + EYE_R + 1), [(0, 0, BUSH)]),
            plate(XZ, (EYE_R - 1.2, EYE_R + 1.0), seg_circle((0.0, EX), L.IRIS_R / 2), cut=True)]      # pupil recess

def lid_ops(which):
    UL = which == 'UL'
    r0, r1 = UL_R if UL else LL_R; th0, th1 = UL_OPEN if UL else LL_OPEN
    xe = X_UL_EAR if UL else X_LL_EAR
    o = [dict(op='band', c=E, r0=r0, r1=r1, th0=th0, th1=th1)]
    for xs in ((EX + xe[0], EX + xe[1]), (EX - xe[1], EX - xe[0])):
        o.append(plate(YZ, xs, seg_circle((0, 0), 5.0 if UL else 6.5)))      # ear disc: merges with the band near its pole
    P0 = lid_geom(which)[2]; xl = X_UL_LEVER if UL else X_LL_LEVER
    if UL:
        o += [cyl((EX + xe[0], 0, 0), (EX + xl[1], 0, 0), 3.5)]
    else:
        o += [cyl((EX + xe[0], 0, 0), (EX + xl[1], 0, 0), 5.0)]
    o += [plate(YZ, (EX + xl[0], EX + xl[1]), seg_stadium((0, 0), 6.0, P0, 3.5)),
          holes(YZ, (EX + xl[0] - 0.1, EX + xl[1] + 0.1), [(P0[0], P0[1], TAP)]),
          holes(YZ, (EX - xe[1] - 0.5, EX - xe[0] + 0.5), [(0, 0, BUSH)])]
    if UL: o.append(holes(YZ, (EX + xe[0] - 0.5, EX + xl[1] + 0.5), [(0, 0, TAP)]))
    else: o.append(holes(YZ, (EX + xe[0] - 0.5, EX + xl[1] + 0.5), [(0, 0, 7.2)]))
    return o

def lid_rod_ops(which):
    O2, T0, P0, Lr = lid_geom(which); xr = X_UL_ROD if which == 'UL' else X_LL_ROD
    return [plate(YZ, (EX + xr[0], EX + xr[1]), seg_stadium(P0, 3.5, T0, 3.5)),
            holes(YZ, (EX + xr[0] - 0.1, EX + xr[1] + 0.1), [(P0[0], P0[1], BUSH), (T0[0], T0[1], BUSH)])]

def lid_arm_ops(which):
    name = 'lid_up' if which == 'UL' else 'lid_low'
    fr, t, S2 = arm_frame(name); T0 = lid_geom(which)[1]
    return [plate(fr, t, seg_stadium(S2, HORN_R, T0, 3.5)), holes(fr, t, horn_holes(S2, T0) + [(T0[0], T0[1], TAP)])]

def direct_arm_ops(name):
    fr, t, S2 = arm_frame(name); A = ANCHORS[name]
    k = max(range(3), key=lambda i: abs(SERVOS[name][1][i])); s = 1 if SERVOS[name][1][k] > 0 else -1
    post = (t[0] - 4.0, t[1]) if (s > 0) == (name != 'cheek') else (t[0], t[1] + 4.0)
    if name == 'cheek': post = (t[0] - 6.0, t[1])
    if name == 'lip_low': post = (t[0], t[1] + 6.0)
    return [plate(fr, t, seg_stadium(S2, HORN_R, A, 4.0)), plate(fr, post, seg_hex(A, 4.0)),
            holes(fr, (min(t[0], post[0]) - 0.1, max(t[1], post[1]) + 0.1), horn_holes(S2, A) + [(A[0], A[1], TAP)])]

def pan_arm_ops():
    return [plate(XY, PAN_ARM_Z, seg_stadium(PAN_S[:2], HORN_R, (0.0, -PAN_LEVER), 3.5)),
            holes(XY, PAN_ARM_Z, horn_holes(PAN_S[:2], (0.0, -PAN_LEVER)) + [(0.0, -PAN_LEVER, BUSH)])]

def tie_bar_ops():
    return [plate(XY, TIE_Z, seg_stadium((-EX, -PAN_LEVER), 3.5, (EX, -PAN_LEVER), 3.5)),
            holes(XY, TIE_Z, [(-EX, -PAN_LEVER, TAP), (0.0, -PAN_LEVER, TAP), (EX, -PAN_LEVER, TAP)])]

def tilt_crank_ops():
    fr, t, S2 = arm_frame('eye_tilt')
    return [plate(fr, t, seg_stadium(S2, HORN_R, TILT_T0, 4.0)),
            cyl((-(EX + 3.0), TILT_T0[0], TILT_T0[1]), (EX + 3.0, TILT_T0[0], TILT_T0[1]), CROSSBAR_R),
            holes(fr, t, horn_holes(S2, TILT_T0))]

def tilt_rod_ops():
    a = (EX,) + TILT_T0; b = TILT_LUG; d = unit(sub(b, a))
    return [cyl(add(a, mul(d, CROSSBAR_R + 1.0)), sub(b, mul(d, 4.0)), 1.5)]

def mc_ops(which):
    if which == 'arm1': S2, T, xs = MC_S1, MC_T1, X_MC_ARM
    elif which == 'arm2': S2, T, xs = MC_S2, MC_T2, X_MC_ARM
    if which in ('arm1', 'arm2'):
        return [plate(YZ, xs, seg_stadium(S2, HORN_R, T, 3.5)), holes(YZ, xs, horn_holes(S2, T) + [(T[0], T[1], TAP)])]
    if which == 'link1':
        return [plate(YZ, X_MC_L1, seg_stadium(MC_T1, 3.5, MC_C, 3.5)),
                holes(YZ, X_MC_L1, [(MC_T1[0], MC_T1[1], BUSH), (MC_C[0], MC_C[1], BUSH)])]
    return [plate(YZ, X_MC_L2, seg_stadium(MC_T2, 3.5, MC_C, 4.5)), plate(YZ, X_MC_NODE, seg_hex(MC_C, 4.5)),
            holes(YZ, (X_MC_NODE[0] - 0.1, X_MC_L2[1] + 0.1), [(MC_T2[0], MC_T2[1], BUSH), (MC_C[0], MC_C[1], TAP)])]


def parts():
    out = [P('Core', core_ops(), 'C', 'ground', (200, 200, 200)), P('NeckBlock', neck_block_ops(), 'C', 'ground', (170, 170, 175)),
           P('Forehead', forehead_ops(), 'C', 'ground', (185, 185, 190)), P('Cortex', cage_ops(), 'C', 'cortex', (150, 150, 155)), P('GuideRods', guide_rod_ops(), 'C', 'ground', (200, 160, 60))]
    for n in SERVOS:
        out.append(P(f'Servo_{n}', servo_ops(n), 'C' if n in CENTRAL else 'L', 'jaw' if SERVOS[n][3] == 'jaw' else 'ground', (40, 60, 210)))
    out += [P('Yoke', yoke_ops()), P('Eye', eye_ops(), color=(245, 245, 240)),
            P('PanArm', pan_arm_ops(), 'C'), P('TieBar', tie_bar_ops(), 'C'),
            P('TiltCrank', tilt_crank_ops(), 'C'), P('TiltRod', tilt_rod_ops(), color=(90, 90, 90)),
            P('LidUp', lid_ops('UL'), color=(230, 200, 170)), P('LidLow', lid_ops('LL'), color=(230, 200, 170)),
            P('LidUpRod', lid_rod_ops('UL')), P('LidLowRod', lid_rod_ops('LL')),
            P('LidUpArm', lid_arm_ops('UL')), P('LidLowArm', lid_arm_ops('LL'))]
    for n in DIRECT:
        out.append(P({'cheek': 'Cheek', 'lip_up': 'LipUp', 'lip_low': 'LipLow'}[n], direct_arm_ops(n)))
    for n, nm in (('brow', 'Brow'), ('brow_c', 'BrowC'), ('nose', 'Nose')):
        sd = 'C' if n in CENTRAL else 'L'
        out += [P(nm + 'Arm', slider_arm_ops(n), sd), P(nm + 'Link', slider_link_ops(n), sd),
                P(nm + 'Slider', slider_ops(n), sd, color=(235, 235, 230))]
    out += [P('MouthArmUp', mc_ops('arm1')), P('MouthArmLow', mc_ops('arm2')),
            P('MouthLinkUp', mc_ops('link1')), P('MouthLinkLow', mc_ops('link2'))]
    return out

JAW_EXTRA_OPS = bracket_ops('lip_low')      # joined into the jaw (with its mirror)
BRIDGE_MOUNTED = tuple(n for n in SERVOS if SERVOS[n][3] == 'bridge')      # brackets strut down to the jaw bridge plate
BRIDGE_EXTRA_OPS = [o for n in BRIDGE_MOUNTED for o in bracket_ops(n)]


# ================================================================ poses
REST = dict(jaw=0.0, pan=0.0, tilt=0.0, blink=0.0, brow=0.0, brow_c=0.0, nose=0.0, cheek=0.0, lip_up=0.0, lip_low=0.0, mc1=0.0, mc2=0.0)
RANGE = dict(jaw=(0, 65), pan=(-25, 25), tilt=(-20, 20), blink=(0, 1), brow=(-30, 30), brow_c=(-30, 30), nose=(-12, 12), cheek=(-20, 20),
             lip_up=(-20, 20), lip_low=(-30, 30), mc1=(-20, 20), mc2=(-20, 20))

def poses(st):
    """state -> {component name: 4x4 (mm)} for every moving component (left names end _L, right _R, central bare)"""
    s = dict(REST); s.update(st); T = {}
    def both(name, M): T[name + '_L'] = M; T[name + '_R'] = m_mirror(M)
    # jaw
    th, ph, A, B = solve_jaw(s['jaw'])
    Mj = m_mul(m_tr((0.0, A[0] - J_A0[0], A[1] - J_A0[1])), X(ph, J_A0))
    T['Jaw'] = Mj; T['CrankL'] = T['CrankR'] = X(th, J_S)
    T['LinkL'] = T['LinkR'] = X(ang2(B, J_R) - ang2(J_B0, J_R), J_R)
    T['Servo_lip_low_L'] = Mj; T['Servo_lip_low_R'] = m_mirror(Mj)
    # eyes
    pan, tilt = math.radians(s['pan']), math.radians(s['tilt'])
    _, psi, lug, Q = solve_eyes(pan, tilt)
    for sd, Ec in (('L', E), ('R', mir(E))):
        Rz = m_rot((0, 0, 1), pan, Ec)
        T['Yoke_' + sd] = Rz
        T['Eye_' + sd] = m_mul(Rz, m_rot((1, 0, 0), tilt, Ec))
    T['PanArm'] = m_rot((0, 0, 1), pan, PAN_S)
    T['TieBar'] = m_tr((PAN_LEVER * math.sin(pan), PAN_LEVER * (1 - math.cos(pan)), 0.0))
    T['TiltCrank'] = X(psi, TILT_C)
    a0 = (EX,) + TILT_T0
    MrL = m_align(a0, TILT_LUG, Q, lug); T['TiltRod_L'] = MrL
    lugR = add(mir(E), mat_apply(eye_R(pan, tilt), sub(mir(TILT_LUG), mir(E))))
    QR = (-EX, Q[1], Q[2]); T['TiltRod_R'] = m_align(mir(a0), mir(TILT_LUG), QR, lugR)
    # lids
    for w, nm in (('UL', 'Up'), ('LL', 'Low')):
        rot, a, Pp, Tt = solve_lid(w, s['blink'])
        O2, T0, P0, _ = lid_geom(w)
        both('Lid' + nm, X(rot, (0.0, 0.0)))
        both(f'Lid{nm}Arm', X(a, O2))
        both(f'Lid{nm}Rod', planar(P0, T0, Pp, Tt))
    # direct arms
    for n, nm in (('brow', 'Brow'), ('brow_c', 'BrowC'), ('nose', 'Nose')):
        O, tip0, pin0, _ = slider_link_geom(n); tip, pin, dz = solve_slider(n, s[n])
        Ms = {nm + 'Arm': X(math.radians(s[n]), O), nm + 'Link': planar(tip0, pin0, tip, pin), nm + 'Slider': m_tr((0.0, 0.0, dz))}
        for k, M in Ms.items():
            if n in CENTRAL: T[k] = M
            else: both(k, M)
    for n, nm in (('cheek', 'Cheek'), ('lip_up', 'LipUp')):
        S = SERVOS[n][0]; both(nm, X(math.radians(s[n]), S[1:]))
    S = SERVOS['lip_low'][0]
    both('LipLow', m_mul(Mj, m_rot((0, 1, 0), math.radians(s['lip_low']), S)))
    # mouth corners
    T1, T2, C = solve_mouth(s['mc1'], s['mc2'])
    both('MouthArmUp', X(math.radians(s['mc1']), MC_S1)); both('MouthArmLow', X(math.radians(s['mc2']), MC_S2))
    both('MouthLinkUp', planar(MC_T1, MC_C, T1, C)); both('MouthLinkLow', planar(MC_T2, MC_C, T2, C))
    T['Servo_lip_low_L'] = Mj
    return T


if __name__ == '__main__':
    print('tilt rod', round(TILT_ROD_L, 2), 'mouth links', round(MC_L1, 2), round(MC_L2, 2))
    for w in ('UL', 'LL'):
        print(w, 'rod', round(lid_geom(w)[3], 2), 'servo deg at close 0/.5/1:',
              [round(math.degrees(solve_lid(w, f)[1]), 1) for f in (0, 0.5, 1.0)])
    for pan in (-25, 0, 25):
        print('pan', pan, 'tilt crank deg', [round(math.degrees(solve_eyes(math.radians(pan), math.radians(t))[1]), 1) for t in (-20, 0, 20)])
    print('jaw', [(d, round(math.degrees(solve_jaw(d)[1]), 1)) for d in (0, 30, 65)])
    print('parts', len(parts()), 'ops', sum(len(p['ops']) for p in parts()))
    for n in ('brow', 'brow_c', 'nose'):
        print(n, 'link', round(slider_link_geom(n)[3], 1), 'slide mm at -/+:', [round(solve_slider(n, RANGE[n][i])[2], 1) for i in (0, 1)])
    for k in ('jaw', 'pan', 'tilt', 'blink', 'mc1', 'brow', 'nose'):
        st = {k: RANGE[k][1]}; print(k, 'ok', len(poses(st)))
