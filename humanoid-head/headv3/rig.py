"""Head v3 rig: every mechanism's geometry (as primitive ops), kinematics and poses. Pure python (also runs inside Fusion).

Frame: origin between the eye centres, x = head's left, y = forward, z = up, mm. Left-side parts are defined; right-side
parts are x-mirrors posed by the mirrored transform M T M (eyes pan the same way: handled explicitly).
Primitive ops (consumed by fusion_head.py):
  plate  : o,u,v frame, t=(t0,t1) along w=u x v, outline = segments in (a,b): ('L',p,q) ('A',p,m,q) ('C',c,r); cut=True cuts
  holes  : o,u,v, t=(t0,t1), pts=[(a,b,d)]   (cut)
  sphere : c, r   cavity : c, r (cut)   cyl : p, q, r   cone : c (apex), d (unit), h, half (deg) (cut)
  band   : c, r0, r1, th0, th1  (spherical shell band about the x axis through c, th from +y toward +z, deg)
"""
import math, json, importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
_spec = importlib.util.spec_from_file_location('layout', os.path.join(_HERE, 'layout.py'))
L = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(L)

import sys
_sp = importlib.util.spec_from_file_location('hw', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hw.py'))
HW = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(HW)      # fresh load (Fusion keeps modules cached)
# ---- HEAD SCALE. Everything below is written in MODEL units; parts() / poses() hand out mm = model * SC.
# Printed geometry grows by SC (more room round the same servos). Bought hardware stays real size, so every hardware
# number (servo bodies + horns, pins, rods, screws, inserts, tool holes) is divided by SC here and comes out real.
SC = 1.2
def hwu(x): return x / SC
for _k in ('PIN3_FIX', 'PIN3_RUN', 'BRG_OD', 'BRG_W', 'BRG_SEAT', 'INS_D', 'INS_L', 'INS_BOSS', 'M3_CLR', 'M3_CB_D', 'M3_CB_H', 'M2_PILOT', 'M2_CLR', 'BUSH_D', 'PIN_D', 'PIN_FIX', 'PIN_RUN',
           'PIN_EYE_OD', 'SERVO_PILOT', 'HORN_PILOT', 'HORN_DRIVER', 'ROD_PRESS', 'ROD_SLIDE', 'WALL', 'WALL_MIN', 'MG996R_HOLES_V',
           'MG996R_HORN_PILOT', 'M3_TF_PILOT'):
    setattr(HW, _k, getattr(HW, _k) / SC)
HW.M3_HEAD = tuple(x / SC for x in HW.M3_HEAD); HW.MG996R_HORN_R = tuple(x / SC for x in HW.MG996R_HORN_R)
HW.TIE_SLOT = tuple(x / SC for x in HW.TIE_SLOT); HW.ARM_T = {k: v / SC for k, v in HW.ARM_T.items()}
BUSH3, TAP3 = HW.PIN3_RUN, HW.PIN3_FIX         # heavy pivots (jaw drive): 3 mm dowel; their bores carry the pin tag 'p3'
BUSH, TAP = HW.PIN_RUN, HW.PIN_FIX           # PIVOT STANDARD: 2 mm dowel pin. TAP = glue bore (pin fixed in this part), BUSH = running bore
EX = L.EYE_SPACING / 2                         # 37.455
E = (EX, 0.0, 0.0)                             # left eye centre
EDX = 4.0                                      # v4: lid drive / ears / side bars moved in by the eye shrink (R20 -> R15)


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
def tag(h, pin): h['pin'] = pin; return h            # name a pin: coaxial bores with different tags are different pins

# ---- standard face-plate node (every skin / face-plate mount uses this). Face plates (Blender) carry a small hex boss
# that keys into the node's inset pocket; an M3 short heat-set insert (3-4 mm) goes in the hole from the pocket floor.
FACE_NODE = dict(af=9.0, t=5.0, pocket_af=6.5, pocket_d=1.0, hole_d=hwu(4.0), boss_af=6.2, boss_h=0.8, spot=4.0)   # insert hole real; the rest scales with the skins
def face_node(P, n, spin=0.0):
    """hex node whose BACK face is centred on P, growing along unit normal n (front face = P + n*t)"""
    k = FACE_NODE; f = perp_frame(P, unit(n)); r, ri = k['af'] / math.sqrt(3), k['pocket_af'] / math.sqrt(3)
    sol = plate(f, (0.0, k['t']), seg_hex((0.0, 0.0), r, spin)); sol['node'] = True
    pk = plate(f, (k['t'] - k['pocket_d'], k['t'] + 0.1), seg_hex((0.0, 0.0), ri, spin), cut=True); pk['late'] = True
    hl = holes(f, (-1.5, k['t'] + 0.1), [(0.0, 0.0, k['hole_d'])]); hl['late'] = True; hl['node'] = True
    sp = plate(f, (k['t'], k['t'] + k['spot']), seg_hex((0.0, 0.0), r + 0.8, spin), cut=True); sp['late'] = True; sp['spot'] = True
    return [sol, pk, hl, sp]                     # v4c spot-face: nothing of the part itself stands in front of the landing face
def _fpt(fr, a, b, t):
    w = cross(fr['u'], fr['v']); return add(add(add(fr['o'], mul(fr['u'], a)), mul(fr['v'], b)), mul(w, t))
def _fw(fr): return cross(fr['u'], fr['v'])

def mirror_op(op):
    o = dict(op)
    if op['op'] in ('plate', 'holes'):
        o['o'] = mir(op['o']); o['u'] = mir(op['u']); o['v'] = mul(mir(op['v']), -1)
        fb = lambda p: (p[0], -p[1])
        if op['op'] == 'plate':
            o['outline'] = [('C', fb(s[1]), s[2]) if s[0] == 'C' else (s[0],) + tuple(fb(p) for p in s[1:]) for s in op['outline']]
        else:
            o['pts'] = [(a, -b, d) for a, b, d in op['pts']]
    elif op['op'] == 'sweep': o['pts'] = [mir(p) for p in op['pts']]; o['n'] = mir(op['n'])
    elif op['op'] in ('sphere', 'cavity', 'band'): o['c'] = mir(op['c'])
    elif op['op'] == 'cyl': o['p'] = mir(op['p']); o['q'] = mir(op['q'])
    elif op['op'] == 'cone': o['c'] = mir(op['c']); o['d'] = mir(op['d'])
    return o


# ================================================================ servos
MICRO_MM = dict(L=22.8, W=12.2, H=22.7, tip=28.4, shaft_off=6.1, ear_span=32.2, ear_w=(-12.8, -10.3))      # MG90S, real mm
def _hwd(d): return {k: (tuple(x / SC for x in v) if isinstance(v, tuple) else v / SC) for k, v in d.items()}
MICRO = _hwd(MICRO_MM)
HORN_T, ARM_T, HORN_R = hwu(2.5), HW.ARM_T['MICRO'], hwu(6.0)        # BUILD_STANDARD: MG90S arms 2.5 (width carries the torque)
# ground modules: Core (spine box + servo holders + eye frames), NeckBlock, JawMount (bridge), Forehead, Cortex (cage)
SPINE = dict(x=(26.0, 30.0), y=(-116.0, -74.0), z=(-44.0, 78.0), front=(-78.0, -74.0), back=(-116.0, -112.0))
BRIDGE_TOP = -44.0
STRUT_AF = 7.0

# forehead: rods lean back FH_TILT with the forehead; (s, b) = (along rod, forward normal) from the rail top point FH_B (y, z)
FH_TILT = 22.0
FH_D = (-math.sin(math.radians(FH_TILT)), math.cos(math.radians(FH_TILT)))
FH_N = (FH_D[1], -FH_D[0])
FH_B = (14.0, 29.5); DFH = FH_B[0] - 20.0   # DFH: shift of the whole forehead/nose column vs v3 (fixed coords follow it)                             # v4: rail 8 back (9.6 mm real) - target face
def sb(s, b): return (FH_B[0] + s * FH_D[0] + b * FH_N[0], FH_B[1] + s * FH_D[1] + b * FH_N[1])
# nose module: its own steeper rods, pivoting about the brow rail (FH_B) -> below the nasion the nose drops near-vertical, close to the skull
NOSE_TILT = 0.0          # v3x proportions: rods vertical -> nose + smile pivots ~6.5 mm (real) further back (was 6)
ND = (-math.sin(math.radians(NOSE_TILT)), math.cos(math.radians(NOSE_TILT)))
NN = (ND[1], -ND[0])
def sbn(s, b): return (FH_B[0] + s * ND[0] + b * NN[0], FH_B[1] + s * ND[1] + b * NN[1])
def _fr(name): return (sbn, ND, NN) if name == 'nose' else (sb, FH_D, FH_N)
SL_S0, SL_PIN_B, SL_LINK, SL_ARM = 32.0, -10.0, 24.0, 18.0      # slider rest s, pin offset behind, link, servo arm
FH_WING_X, FH_WING_ANG = 14.0, 22.0        # brow line: straight across the glabella, swept back toward the temples
FH_TEMPLE_X, FH_TEMPLE_ANG = 46.0, 50.0    # past the brow rods the frame sweeps hard back toward the temples
def bo(x):
    a = abs(x)
    return -(min(max(a - FH_WING_X, 0.0), FH_TEMPLE_X - FH_WING_X) * math.tan(math.radians(FH_WING_ANG))
             + max(a - FH_TEMPLE_X, 0.0) * math.tan(math.radians(FH_TEMPLE_ANG)))
SL_PIN_BS = {'brow': -18.0, 'brow_c': SL_PIN_B, 'nose': SL_PIN_B}
SL_S0S = {'brow': SL_S0, 'brow_c': SL_S0, 'nose': -20.0}          # nose bridge rides the short rods below the brow rail
SL_LINKS = {'brow': 13.0, 'brow_c': SL_LINK, 'nose': 22.0}   # v3x nose 22 (was 25.5): servo stays at its old height with the vertical rods   # side brow link 13: drops the side servos 10 mm under the centre one (tool path to their screws)
def slg(name):
    """(servo yz, arm tip yz, link pin yz) at rest: arm square to the rods, so the tip runs along them"""
    f, D, N = _fr(name)
    pin = f(SL_S0S[name], SL_PIN_BS[name]); L = SL_LINKS[name]; tip = (pin[0] + L * D[0], pin[1] + L * D[1])
    return (tip[0] - SL_ARM * N[0], tip[1] - SL_ARM * N[1]), tip, pin
SL_SRV = slg('brow_c')[0]
SL_A0 = math.atan2(FH_N[1], FH_N[0])
ROOF_Z = (SL_SRV[1] + MICRO['W'] / 2 + 2.5 - 0.4, SL_SRV[1] + MICRO['W'] / 2 + 2.5 + 3.6)                     # bracket edge (W/2 + 2.5) overlaps the roof 0.4
SPINE['z'] = (SPINE['z'][0], ROOF_Z[0])

# name: (S horn seat, w shaft dir, u body dir, parent, struts [(target, pad normal or None)], extra bracket rects (a0,a1,b0,b1))
# ---------------- lips: servo -> arm -> pushrod -> lip lever on a pivot post; every chain lies in a YZ plane
# chain coords (f, h) = (y, z) relative to the lip point L; X = absolute x planes of each member.
# Servo bodies sit inboard, horn + arm outboard; the pushrod runs back inboard over the horn to a lever beside the lip.
# DS3225 25 kg digital servo (datasheet drawing): case 40 x 20 x 40.4, ears 54.5 with holes 49.5 x 10, ear underside 27.7 above the base.
# tip = outer-arm seat: the supplied metal arm is ~4 thick and its outer face sits ~47.9 above the base (scaled off the drawing: MEASURE)
BIG_MM = dict(L=40.0, W=20.0, H=40.4, tip=43.9, shaft_off=10.0, ear_span=54.5, hole_span=49.5, ear_w=(-16.2, -13.7), horn_r=7.0, horn_t=4.0)   # real mm
BIG = _hwd(BIG_MM)
SERVO_KIND = {'jaw': BIG, 'jaw_b': BIG}
LIP_ARM = 10.0
def _hz(a): return (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)
CHAINS = {      # upper + lower lip: one curved bar each, lever on the centre line; 2 angled chin-side panels; jaw-borne servos on the floor
    'lip_up': dict(L=(0.0, 27.5, -68.0), P=(-11.0, 6.0), B=(-12.0, -4.0), S=(-20.0 + DFH, 28.0), arm=-100.0, Sx=9.0,
                   X=dict(lever=(-4.3, -1.8), post=(-1.3, 1.2), rod=(5.0, 7.5), arm=(11.5, 14.0)), side='C', parent='bridge', name='LipUp'),   # rod clears the case top (x 4.65)
    'lip_c':  dict(L=(0.0, 25.0, -84.0), P=(-8.0, -10.0), B=(-8.0, -18.0), S=(-24.0, -26.5), arm=90.0, Sx=9.5,
                   X=dict(lever=(1.25, 3.75), post=(-1.75, 0.75), rod=(4.25, 6.75), arm=(12.0, 14.5)), side='C', parent='jaw', name='LipC'),
}
def cyz(c, f, h): L = CHAINS[c]['L']; return (L[1] + f, L[2] + h)
def chain_servo(c):
    C = CHAINS[c]; return (C['Sx'],) + cyz(c, *C['S'])

SERVOS = {
    'eye_pan':   ((0.0, -8.0, 3.0), (0, 0, 1), (0, -1, 0), 'core', [], []),     # pan deck plate back to the spine (core_ops)
    'eye_tilt':  ((14.0, -45.0, -26.0), (1, 0, 0), (0, -1, 0), 'core', [], [(26.0, 33.0, -8.6, 8.6)]),
    # lid servos sit behind each eye, inboard; pushrods run forward beside the eye to levers on the lids' inner ears
    'lid_up':    ((EX - 6.0 + 25.0 / 12.0, -60.0, 9.0), (-1, 0, 0), (0, -1, 0), 'core', [], []),          # ONE servo per eye for both lids (2026-12-15, blender/lid_fast.py): behind the eye, above the gusset
    'lip_up':    (chain_servo('lip_up'), (1, 0, 0), (0, 0, -1), 'bridge', [], [(17.0, 25.0, 0.5, 14.0)]),   # v3x: arm 6 back with the lever post   # central; bracket arm carries the lever post
    'lip_c':     (chain_servo('lip_c'), (1, 0, 0), (0, -1, 0), 'jaw', [], []),
    'gum':       ((25.0, -45.5, -110.5), (1, 0, 0), (0, -1, 0), 'jaw', [], []),          # gum servo on the jaw floor (drives the crescent foot)
    # jaw (reference): ONE MG996R on the centre line, shaft along x, body forward; bracket plate up into the bridge
    # jaw: two MG996R stacked on the centre line (bodies straddle x = 0), horns out to opposite sides (reference layout).
    # lower one drives the left linkage, upper one the right; ears bolt to bracket plates that rise to the bridge
    'jaw':       ((BIG['H'] / 2 + BIG['tip'] - BIG['H'], -56.0, -84.0), (1, 0, 0), (0, 1, 0), 'bridge', [],
                  [(-24.0, -14.0, 0.0, 40.0), (31.0, 39.0, 0.0, 40.0)]),          # posts behind / ahead of the upper servo
    'jaw_b':     ((-(BIG['H'] / 2 + BIG['tip'] - BIG['H']), -56.0, -66.0), (-1, 0, 0), (0, 1, 0), 'bridge', [],
                  [(-15.0, 31.0, -22.0, -8.0)]),                                   # full-length web up to the bridge
    'brow':      ((40.75,) + slg('brow')[0], (-1, 0, 0), (0, -1, 0), 'forehead', [], [(-14.0, 30.4, MICRO['W'] / 2 + 2.0, ROOF_Z[0] + 0.4 - slg('brow')[0][1])]),
    'brow_c':    ((6.0,) + SL_SRV, (-1, 0, 0), (0, -1, 0), 'forehead', [], []),
    'nose':      ((2.3,) + slg('nose')[0], (1, 0, 0), (0, -1, 0), 'core', [], []),   # deep, between the eyes; web plate down to the pan deck (core_ops)
}
CENTRAL = ('eye_pan', 'eye_tilt', 'brow_c', 'nose', 'lip_up', 'lip_c', 'jaw', 'jaw_b')
BRACKET_OPT = {'eye_pan': dict(tab=(1.0, 9.0)), 'smile': dict(tab=(3.0, -0.3), vpad=(2.5, 2.5)), 'lip_up': dict(tab=(1.0, 3.5)), 'lip_c': dict(tab=(0.0, 1.0), vpad=(1.2, 2.5)),
               'gum': dict(tab=(1.0, 1.0)), 'lid_up': dict(pilot_deep=3.0), 'lid_low': dict(pilot_deep=5.5), 'jaw': dict(tab=(1.0, 1.0), vpad=(2.5, 0.3)), 'jaw_b': dict(tab=(1.0, 1.0), vpad=(2.5, 0.3)),
               }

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
            holes(fr, (min(c, e) - 0.1, max(c, e) + 0.1), [(ab[0], ab[1], HW.M3_CLR)])], end

def servo_frame(name):
    S, w, u = SERVOS[name][:3]; w, u = unit(w), unit(u); return S, w, u, cross(w, u)

def servo_ops(name):
    S, w, u, v = servo_frame(name); k = SERVO_KIND.get(name, MICRO)
    a0, a1 = -k['shaft_off'], k['L'] - k['shaft_off']; e = (k['ear_span'] - k['L']) / 2
    return [plate(dict(o=add(S, mul(w, -k['tip'])), u=u, v=v), (0.0, k['H']), seg_rect(a0, a1, -k['W'] / 2, k['W'] / 2)),
            plate(dict(o=S, u=u, v=v), k['ear_w'], seg_rect(a0 - e, a1 + e, -k['W'] / 2, k['W'] / 2)),
            cyl(add(S, mul(w, -(k['tip'] - k['H']))), S, hwu(2.5)),
            cyl(S, add(S, mul(w, k.get('horn_t', HORN_T))), k.get('horn_r', HORN_R))]

def bracket_ops(name):
    """frame plate on the ears' top side (window for the body, 2 ear screws) + strut(s) to the targets"""
    S, w, u, v = servo_frame(name); k = SERVO_KIND.get(name, MICRO)
    a0, a1 = -k['shaft_off'], k['L'] - k['shaft_off']; e = (k['ear_span'] - k['L']) / 2
    big = k is BIG
    t = (k['ear_w'][1], k['ear_w'][1] + (5.0 if big else 3.0)); fr = dict(o=S, u=u, v=v)      # BUILD_STANDARD: 5 mm holds M3 inserts
    opt = BRACKET_OPT.get(name, {}); TA, TB = opt.get('tab', (9.0, 9.0))    # end tabs carry the struts clear of the ears
    vp = opt.get('vpad', (2.5, 2.5))
    ops = [plate(fr, t, seg_rect(a0 - e - TA, a1 + e + TB, -k['W'] / 2 - vp[0], k['W'] / 2 + vp[1]))]
    ops += [plate(fr, t, seg_rect(*r)) for r in SERVOS[name][5]]
    ops += [
           plate(fr, t, seg_rect(a0 - 0.3, a1 + 0.3, -k['W'] / 2 - 0.3, k['W'] / 2 + 0.3), cut=True),
           ]
    if big:                                                     # DS3225 (v4m): 4x M3x8 machine screws through the ears into heat-set inserts (jaw servos come out for service;
                                                                # thread-forming screws in PLA only survive a few refits). Bore right through the 5 mm plate, insert melted in from the ear side
        eh = (k['hole_span'] - k['L']) / 2                      # ear holes 49.5 apart: 4.75 outside the case ends
        for a in (a0 - eh, a1 + eh):
            for b in (-HW.MG996R_HOLES_V, HW.MG996R_HOLES_V):
                ops += HW.insert(add(add(S, mul(w, t[0])), add(mul(u, a), mul(v, b))), mul(w, -1.0), t[1] - t[0])
    else:                                                       # MG90S: the supplied self-tappers, 1.7 pilot through the plate
        ops += [HW.through(fr, (t[0], t[1] + opt.get('pilot_deep', 0.0)), [(a0 - e / 2, 0.0, HW.SERVO_PILOT), (a1 + e / 2, 0.0, HW.SERVO_PILOT)])]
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
    a = ang2(toward, c); L_ = d2(toward, c)
    return [(c[0], c[1], hwu(4.5))] + [(*pol(c, hwu(r), math.degrees(a)), hwu(1.5)) for r in (6.0, 8.5) if hwu(r) <= L_ - hwu(3.5)]   # 1.6 wall to the pin bore


# ================================================================ eyes (gimbal: pan yoke on a fixed tongue, eye tilts in the yoke)
EYE_R, CAV_R, CONE_HALF = L.EYE_R, 12.4, 55.0   # v4b: human-size eye R14 (16.8 mm real), 2.2 shell          # v4: eye R20 -> R15 (18 mm real: human at our scale)
YOKE_HALF = 11.0
PAN_LEVER = 26.0                              # tie bar stays clear of the eye at full pan
PAN_S = SERVOS['eye_pan'][0]
PAN_ARM_Z = (PAN_S[2] + HORN_T, PAN_S[2] + HORN_T + ARM_T)          # 5.5 .. 8
TIE_Z = (PAN_ARM_Z[1] + 0.5, PAN_ARM_Z[1] + 3.0)                       # 8.5 .. 11
TILT_TH = -130.0; TILT_LUG_R = 26.5; TB_DX = 4.6                 # tilt balls sit 4.6 outboard of the eye centre plane
TILT_LUG = (EX,) + pol((0, 0), TILT_LUG_R, TILT_TH)
TILT_S = SERVOS["eye_tilt"][0]; TILT_CRANK = 17.6 * 8.7 / 11.0                 # scaled with the lug radius (24 -> 26.5): same +-30 deg crank swing
TILT_C = (TILT_S[1], TILT_S[2]); TILT_T0 = (TILT_C[0], TILT_C[1] + TILT_CRANK)
TILT_LUGB = (EX, 0.0, -8.7); TILT_A0 = (EX + TB_DX,) + TILT_T0   # ball centres: eye ball ON the pan axis (pan only spins it: no L/R
                                                                  # divergence), inside the shell under the yoke; crank ball outboard
TILT_ROD_L = norm(sub(TILT_A0, TILT_LUGB))
CROSSBAR_R = 2.5

# lids + ground frame
SIDE_BAR = (18.1, 20.6)                       # v4: 0.5 outboard of the LL ear (was 25.8, 28.8)                       # |dx| from the eye centre
UL_R, LL_R = (14.6, 15.8), (16.4, 17.6)                 # 1.5 / 3.6 off the R15.5 eye
UL_OPEN, LL_OPEN = (50.0, 115.0), (-95.0, -45.0)
UL_CLOSE, LL_CLOSE = -55.0, 40.0
LID_LEVER = {'UL': 18.0, 'LL': 22.0}          # lever is part of the lid's INNER ear (between the eyes)
UL_LEVER0, LL_LEVER0 = 125.0, 195.0           # UL lever points up-back (outside its own shell), LL lever points back: its rod passes over the tilt crossbar
X_UL_EAR, X_LL_EAR = (14.4, 15.8), (16.2, 17.7)        # v4: UL ear inside the LL band's pole (1.5 clear), LL ear merges with its band
X_UL_ROD, X_LL_ROD = (11.4, 13.9), (8.5, 11.0)         # |dx| inboard of the eye centre: horn arm 6.0-8.1, LL rod next to it, UL rod outside that
LID_STROKE = -60.0                            # horn travel open -> closed; both lids close together (within 2 %)
LID_ARM_DIR = {'UL': 120.0, 'LL': 90.0}       # the two horn pins at rest
LID_ROD_HW, LID_LEV_HW, LID_PIN_R = 2.1, 3.0, 1.7      # half widths checked in lid_fast.py (5 mm rods, 4 mm pin spacers)

def lid_geom(which):
    """one horn, two pins: the pin radius follows from 'lever fully closed at the end of the horn stroke' (closed form)"""
    S = SERVOS['lid_up'][0]; O2 = (S[1], S[2]); R = LID_LEVER[which]; a0 = UL_LEVER0 if which == 'UL' else LL_LEVER0
    P0 = pol((0, 0), R, a0); P1 = pol((0, 0), R, a0 + (UL_CLOSE if which == 'UL' else LL_CLOSE))
    e0, e1 = pol((0, 0), 1.0, LID_ARM_DIR[which]), pol((0, 0), 1.0, LID_ARM_DIR[which] + LID_STROKE)
    A0, A1 = (O2[0] - P0[0], O2[1] - P0[1]), (O2[0] - P1[0], O2[1] - P1[1])
    r = (A1[0] ** 2 + A1[1] ** 2 - A0[0] ** 2 - A0[1] ** 2) / (2 * (A0[0] * e0[0] + A0[1] * e0[1] - A1[0] * e1[0] - A1[1] * e1[1]))
    T0 = (O2[0] + r * e0[0], O2[1] + r * e0[1])
    return O2, T0, P0, d2(T0, P0)

# jaw four-bar (from layout)
J_S, J_A0, J_B0, J_R = L.JAW_SERVO_SHAFT, L.JAW_CRANK_PIN, L.JAW_LINK_JAW_PIN, L.JAW_LINK_SKULL_PIN


# ================================================================ kinematics
def solve_lid(which, close_frac):
    """the horn is the master: horn angle = close_frac * LID_STROKE -> lever rotation, horn angle, lever pin, horn pin"""
    O2, T0, P0, Lr = lid_geom(which); a = math.radians(LID_STROKE * close_frac); T = rot2(T0, a, O2)
    guess = rot2(P0, math.radians((UL_CLOSE if which == 'UL' else LL_CLOSE) * close_frac))
    P = circ_int((0.0, 0.0), LID_LEVER[which], T, Lr, guess); rot = ang2(P, (0, 0)) - ang2(P0, (0, 0))
    return (rot + math.pi) % (2 * math.pi) - math.pi, a, P, T

def eye_R(pan, tilt):
    cp, sp, ct, st = math.cos(pan), math.sin(pan), math.cos(tilt), math.sin(tilt)
    Rz = [[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]]; Rx = [[1, 0, 0], [0, ct, -st], [0, st, ct]]
    return [[sum(Rz[i][k] * Rx[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def mat_apply(R, v): return tuple(sum(R[i][j] * v[j] for j in range(3)) for i in range(3))

def solve_eyes(pan, tilt):
    """pan servo angle = pan (parallelogram); tilt crank angle psi from the left ball-jointed rod (3D)"""
    lug = add(E, mat_apply(eye_R(pan, tilt), sub(TILT_LUGB, E)))
    Q = lambda ps: (EX + TB_DX, TILT_C[0] - TILT_CRANK * math.sin(ps), TILT_C[1] + TILT_CRANK * math.cos(ps))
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
    ops = [o for o in ops if not o.get('late')] + [o for o in ops if o.get('late')]     # node pockets/holes cut last
    return dict(name=name, ops=ops, side=side, group=group, color=color)

# static cheekbone (per side): bolts to the eye frame's outer side bar (2x M3) and carries 3 face nodes on hex struts
CHEEK_BOLTS = (-17.0, -10.5)                                     # bolt y on the side bar (z 0)
CHEEK_NODES = dict(apex=((48.0, 0.0, -26.5), (0.45, 0.85, -0.25)), under=((34.0, 3.4, -22.0), (0.15, 0.99, 0.07)))   # v4d: under-eye crescent node (3.5 under the skin, 28.5 mm from the eye centre: outside the lower-lid sweep)   # v4b: on the target cheekbone (was 56, 3.5, -28)   # one node under the outer eye corner, tucked in toward the face
CHEEK_FORK = (58.5, -14.5, -17.0)                                   # bend: strap down the side of the head, then in under the eye
def bar(pts, w, th, n, caps=(True, True)):
    """one smooth swept bar through pts (width w, thickness th, broad face toward n) + round end caps"""
    o = [dict(op='sweep', pts=list(pts), w=w, th=th, n=n)]
    for cap, (p, q) in zip(caps, ((pts[0], pts[1]), (pts[-1], pts[-2]))):
        if cap:
            t = unit(sub(q, p)); nn = unit(sub(n, mul(t, dot(n, t))))
            o.append(cyl(sub(p, mul(nn, th / 2 + 0.3)), add(p, mul(nn, th / 2 + 0.3)), w / 2))   # end boss 0.3 proud each face (no coincident faces)
    return o

def _strip_n(p, q, w, th, nrm):
    """flat strip p -> q, half-width w, thickness th, broad face toward nrm (orthogonalised against the strip axis)"""
    u = unit(sub(q, p)); n = unit(sub(nrm, mul(u, dot(nrm, u)))); fr = dict(o=p, u=u, v=cross(n, u))
    return plate(fr, (-th / 2, th / 2), seg_stadium((0.0, 0.0), w, (norm(sub(q, p)), 0.0), w))
def cheek_ops():
    """reference cheekbone, designed as one part: a flat side plate (one sketch: rounded hull round both bolts and the elbow)
    lying on the side of the head, and one swept arm from the plate's lower end in under the eye to the face node"""
    x0 = EX + SIDE_BAR[1]; xb = (x0 + 0.2, x0 + 3.2)                 # 3.0 plate: 0.8 mm clear of the cortex shell
    fork = CHEEK_FORK; P, n = CHEEK_NODES['apex']; seat = sub(P, mul(unit(n), 1.0))
    o = [plate(YZ, xb, seg_hull([(CHEEK_BOLTS[0], 0.0), (CHEEK_BOLTS[1], 0.0), (fork[1], fork[2])], 4.5))]
    # v4i: apex node removed (the cheekbone plate is static on the cortex now); only the under-eye node remains
    Pu, nu = CHEEK_NODES['under']; su = sub(Pu, mul(unit(nu), 1.0))                  # v4d: short branch from the apex seat in under the eye
    o += bar([(xb[0] + 1.2, fork[1], fork[2]), su], 6.0, 3.0, (0.2, 1.0, -0.2), caps=(False, False)) + face_node(Pu, nu)   # v4i: one straight arm from inside the side plate to the under-eye node (the dog-leg via the old apex seat stood 2 mm into the under-eye plate)
    return o + [holes(YZ, (xb[0] - 0.1, xb[1] + 0.1), [(y, 0.0, HW.M3_CLR) for y in CHEEK_BOLTS])]

def eye_frame_ops():
    o = [plate(XY, (-1.75, 1.75), seg_stadium((EX, 0), 3.3, (EX, -40), 3.3)),            # v4: tongue 3.5 thick (yoke 0.5 clear)
         plate(XY, (-2, 2), seg_stadium((EX - SIDE_BAR[0] - 1.5, -40), 4.0, (EX + SIDE_BAR[0] + 1.5, -40), 4.0))]
    for xs in ((EX + SIDE_BAR[0], EX + SIDE_BAR[1]), (EX - SIDE_BAR[1], EX - SIDE_BAR[0])):
        o.append(plate(YZ, xs, seg_stadium((0, 0), 2.4, (-40, 0), 4.0)))   # v4b: slim nose at the lid pin (outer eye corner)
    o.append(plate(YZ, (EX + SIDE_BAR[0] + 1.6, EX + SIDE_BAR[1] + 0.5), seg_rect(-8.0, 4.0, -4.0, 4.0), cut=True))   # outer face stepped in at the canthus
    o.append(plate(YZ, (EX - X_LL_ROD[1] - 0.6, EX - X_LL_ROD[0] + 0.6), seg_poly([(-37.1, 2.1), (-35.9, 2.1), (-35.9, 0.9)]), cut=True))   # v4k: crossbar's front top edge chamfered under the lower-lid rod (0.29 -> 0.9 mm)
    o += [tag(holes(XY, (-3, 3), [(EX, 0, BUSH)]), 'captive'),                          # pan pin runs (no glue inside the eye)
          holes(YZ, (EX + SIDE_BAR[0] - 0.5, EX + SIDE_BAR[1] + 0.5), [(0, 0, TAP)]),
          holes(YZ, (EX - SIDE_BAR[1] - 0.5, EX - SIDE_BAR[0] + 0.5), [(0, 0, TAP)])]
    for y in CHEEK_BOLTS + (-30.0,):                          # cheek 2x + cortex cheekbone tab 1x: M3 into inserts; 2 mm bosses inside the side bar
        o += HW.boss((EX + SIDE_BAR[0] - 2.0, y, 0.0), (1.0, 0.0, 0.0), 2.1, od=7.0) + HW.insert((EX + SIDE_BAR[1], y, 0.0), (1.0, 0.0, 0.0))
    return o

def spine_ops():
    X0, X1 = SPINE['x']; y0, y1 = SPINE['y']; z0, z1 = SPINE['z']
    o = [plate(YZ, (X0, X1), seg_rect(y0, y1, z0, z1)), plate(YZ, (-X1, -X0), seg_rect(y0, y1, z0, z1)),
         plate(XZ, SPINE['back'], seg_rect(z0, z1, -X1, X1)), plate(XZ, SPINE['front'], seg_rect(z0, z1, -X1, X1))]
    for xs in ((6.0, 22.0), (-22.0, -6.0)):                                     # front windows, centre post stays
        o.append(plate(XZ, SPINE['front'], seg_rect(-20.0, 60.0, xs[0], xs[1]), cut=True))
    for xs in ((X0, X1), (-X1, -X0)):                                            # side wall windows
        o.append(plate(YZ, xs, seg_rect(-106.0, -87.0, -10.0, 60.0), cut=True))   # v4l: front edge -87 (was -84): the eye-frame bolts at y -82.5 keep 1.9 of wall round their counterbores
    # electronics deck: sloped plate off the back wall, 8 standoffs (M2.5)
    v = unit((0.0, -0.5, -0.866)); fr = dict(o=(0.0, y0, 72.0), u=(1.0, 0.0, 0.0), v=v)
    o += [plate(fr, (0.0, 4.0), seg_rect(-40.0, 40.0, 0.0, 32.0))]
    st = [(a, b) for a in (-30.0, -10.0, 10.0, 30.0) for b in (7.0, 26.0)]
    w = cross(fr['u'], v)
    for a, b in st:
        P0 = add(fr['o'], add(mul(fr['u'], a), mul(v, b)))
        o.append(cyl(P0, sub(P0, mul(w, 7.0)), 3.2))
    o.append(holes(fr, (-7.1, 4.1), [(a, b, hwu(2.2)) for a, b in st]))
    for sx in (1.0, -1.0):                                                     # feet: bolt down onto the Base from below
        o.append(plate(XY, (-44.0, -38.0), seg_rect(*sorted((sx * 18.0, sx * 26.5)), -113.0, -87.0)))
        for y in BASE_BOLT_Y: o += HW.insert((sx * BASE_BOLT_X, y, -44.0), (0.0, 0.0, -1.0))
    for x, y in ROOF_BOLTS:                                                    # Forehead roof bolts down onto the spine
        P0 = (x, y, z1); o += HW.boss(add(P0, (0.0, 0.0, -9.0)), (0.0, 0.0, 1.0), 9.0) + HW.insert(P0, (0.0, 0.0, 1.0))
    # cortex bolt points on the back wall (M3)
    for z in (0.0, 40.0):                                                      # M3 into inserts, 1.5 mm bosses inside the box
        for x in (-20.0, 20.0):
            o += HW.boss((x, y0 + 3.9, z), (0.0, 1.0, 0.0), 1.5) + HW.insert((x, y0, z), (0.0, -1.0, 0.0))
    return o

NOSE_STRUT_A, NOSE_STRUT_W = (17.5 + DFH, -36.0), (21.0 + DFH, -42.0)   # v3y strut (y, z): hangs under the rod tab, behind the rod ends, in front of the upper-lip servo
def pan_nose_ops():   # v3y: tab b -4.5 (was -9) clears the upper-lip servo
    """pan bracket front tab (r3 bosses: 1.5 wall round the rods, 0.5 clear of SmileLow) + a strut down to the lower anchor of the long nose rods (below the carriage's travel)"""
    s0, s1 = NOSE_ROD_S[0] - 2.0, NOSE_ROD_S[0] + 2.0; A = (0.0,) + sbn(sum((s0, s1)) / 2, -12.0)
    return [plate(FHN_TF, (s0, s1), seg_rect(-7.5, 7.5, -4.5, 2.0))] + [plate(FHN_TF, (s0, s1), seg_circle((x, 0.0), 3.0)) for x in NOSE_RODS] + \
           [holes(FHN_TF, (s0 - 0.1, s1 + 0.1), [(x, 0.0, ROD_D) for x in NOSE_RODS])] + \
           [plate(YZ, xs, sg) for xs in ((3.2, 6.2), (-6.2, -3.2))                 # dogleg under the lower cross arm's path
            for sg in (seg_stadium(NOSE_STRUT_A, 2.0, NOSE_STRUT_W, 2.2), seg_stadium(NOSE_STRUT_W, 2.2, NK_F, NK_R))] + \
           [holes(YZ, (-6.3, 6.3), [NK_F + (TAP,)])]                       # fixed pin: bottom of the nose never moves

LID_WALL_X = (SPINE['x'][1], 35.2)              # Core side wall: spine -> eye crossbar, carries both lid servos (was 5 struts a side)

def lid_wall_ops():
    x0, x1 = LID_WALL_X
    o = [plate(YZ, LID_WALL_X, seg_rect(-100.0, -37.0, -38.0, 43.0)),
         plate(XY, (-2.0, 2.0), seg_poly([(x1 - 0.5, -37.0), (EX + SIDE_BAR[1], -37.0), (EX + SIDE_BAR[1], -44.0), (x1 - 0.5, -80.0)]))]   # gusset: outer side bar
    S, w, u, v = servo_frame('lid_up'); k = MICRO; a0, a1 = -k['shaft_off'], k['L'] - k['shaft_off']; e = (k['ear_span'] - k['L']) / 2
    y, z, hw_ = S[1], S[2], k['W'] / 2 + 0.3                         # YZ frame: (a, b) = (y, z), t = x; servo u = -y
    # the servo's bracket plate (bracket_ops) stands outboard of the wall: two ribs tie it back
    for ya in ((y - a0 + e + 6.0, y - a0 + e + 9.0), (y - a1 - e - 9.0, y - a1 - e - 6.0)):
        o.append(plate(XZ, ya, seg_rect(z - hw_ - 2.2, z + hw_ + 2.2, x1 - 3.0, S[0] - k['ear_w'][1])))
    o.append(plate(YZ, (x0 - 0.1, 38.0), seg_rect(y - a1 - 0.3, y - a0 + 0.3, z - hw_, z + hw_), cut=True))        # body + horn through the wall
    o.append(plate(YZ, (EX - 8.6, EX - 5.5), seg_circle((y, z), 20.2), cut=True))                                   # recess: the two-pin horn arm swings inside the wall's inboard face
    o.append(plate(YZ, LID_WALL_X, seg_rect(-90.0, -50.0, -18.0, -4.0), cut=True))      # lightening window (below the servo)
    for zz in (24.0, -24.0): o += HW.tie_slots(YZ, LID_WALL_X, (-95.0, zz), along=(0.0, 1.0))   # servo lead -> spine
    o.append(plate(YZ, (x0 - 0.1, x1 + 0.1), seg_rect(-56.0, -36.5, -15.5, -5.5), cut=True))   # tilt crossbar + rod swing (tilt +-20)
    return o

def pan_web_ops():
    """pan deck (plate under the pan servo ears) runs straight back to the spine front; a web plate carries the nose bracket"""
    return [plate(XY, (-6.0, -2.5), seg_rect(-5.5, 5.5, -76.0, -27.0)),          # clear of the eye-frame crossbar ends; 1.4 mm behind the pan servo ear tips (the corner fillet there is ~0.9: at 0.4 it bit the ear)
            plate(XY, (-6.1, -5.0), seg_rect(-5.6, 5.6, -51.0, -39.0), cut=True),   # 1 mm relief over the tilt crossbar (0.9 clear at rest)
            plate(YZ, (-8.8, -5.8), seg_rect(7.0 + DFH, 14.6 + DFH, -7.3, 25.0))]   # v4k: front edge 0.5 mm behind the nose slider's back face (the two faces lay in one plane)

EYE_BOLTS = [(-82.5, 35.0), (-82.5, -22.0), (-95.0, -16.0), (-95.0, -33.0)]   # v4l: front pair at y -82.5 (was -79: the screw head, r 2.75 mm, met the spine front wall 1.5 mm from its axis)
#   # (y, z): EyeFrame lid wall -> spine side wall

def core_ops():
    """spine box + central servo brackets (pan, tilt, nose); the eye frames are separate modules bolted to the side walls"""
    ops = spine_ops() + pan_web_ops()
    for n in SERVOS:
        if SERVOS[n][3] == 'core' and n in CENTRAL: ops += bracket_ops(n)
    for sx in (1.0, -1.0):                                       # M3x10 SHCS from inside the box (hex key through the side window)
        for y, z in EYE_BOLTS: ops += HW.bolt((sx * SPINE['x'][0], y, z), (-sx, 0.0, 0.0), SPINE['x'][1] - SPINE['x'][0])
    return ops

def eyeframe_ops():
    """left eye module: eye frame (tongue, crossbar, side bars) + lid wall + both lid servo brackets; inserts face the spine"""
    o = eye_frame_ops() + lid_wall_ops()
    for n in SERVOS:
        if SERVOS[n][3] == 'core' and n not in CENTRAL: o += bracket_ops(n)
    for y, z in EYE_BOLTS: o += HW.insert((LID_WALL_X[0], y, z), (-1.0, 0.0, 0.0), depth=LID_WALL_X[1] - LID_WALL_X[0] + 0.2)   # THROUGH the wall: the blind hole left a 0.24 mm skin on the outer face
    return o

ROOF_BOLTS = [(sx * 23.5, y) for sx in (1.0, -1.0) for y in (-109.5, -80.5)]   # spine corner bosses -> Forehead roof (4x M3 from above)
BASE_BOLT_X, BASE_BOLT_Y = 21.0, (-108.0, -92.0)          # Core spine -> Base: 4x M3 from below, through the bridge into inserts

def base_ops():
    """root part: neck block + bridge plate in one print (plate on the bed); the Core spine bolts down onto it"""
    o = neck_block_ops() + jaw_mount_ops()
    for sx in (1.0, -1.0):
        for y in BASE_BOLT_Y:
            o += HW.bolt((sx * BASE_BOLT_X, y, -48.0), (0.0, 0.0, -1.0), 4.0)
            o += [HW.through(XY, (-90.0, -86.0), [(sx * BASE_BOLT_X, y, hwu(8.0))])]      # driver access through the neck floor
    return o

# hardware joints that touch by design (ball in socket, stud in its threaded hole): skipped by the interference sweep
JOINED = {frozenset(p) for p in (('SmileArm', 'SmileDrive'), ('SmileUp', 'SmileDrive'), ('TiltRod', 'Eye'), ('TiltRod', 'TiltCrank'))}   # ball in socket (by design): the preview-mesh sweep skips them, blender/joined_check.py tests them with the real cavities
def clear_need(loss):
    """real-world clearance (mm) two moving parts need at their nearest spot: 0.4 for two printed faces and pin play + what the gap
    loses when every servo sits 5 % of its stroke off (clear_check measures that loss), at most 1.5"""
    return min(1.5, 0.4 + loss)
_RS = {}
def range_states(n=32, seed=7):
    """poses that cover the FULL range of motion without every combination (2^11 corners alone would be 2048):
      rest + each axis alone at both ends                                  (23)
      corner poses, every axis at an end, picked so that EVERY combination of three axes' ends occurs at least once  (about 30)
      n Latin-hypercube samples of all axes together (each axis cut into n bands, every band used once): the middle of the range"""
    if (n, seed) in _RS: return _RS[(n, seed)]
    import random, itertools
    ax = sorted(RANGE); rnd = random.Random(seed); m = len(ax)
    S = [{}] + [{k: RANGE[k][i]} for k in ax for i in (0, 1)]
    need = {(c, b) for c in itertools.combinations(range(m), 3) for b in itertools.product((0, 1), repeat=3)}; rows = []
    while need:                                                           # greedy covering array: best of 40 random corners each round
        best = max((tuple(rnd.randint(0, 1) for _ in range(m)) for _ in range(40)), key=lambda r: sum(1 for c, b in need if (r[c[0]], r[c[1]], r[c[2]]) == b))
        got = {(c, b) for c, b in need if (best[c[0]], best[c[1]], best[c[2]]) == b}
        if got: need -= got; rows.append(best)
    S += [{k: RANGE[k][r[i]] for i, k in enumerate(ax)} for r in rows]
    col = {k: rnd.sample(range(n), n) for k in ax}
    S += [{k: RANGE[k][0] + (RANGE[k][1] - RANGE[k][0]) * (col[k][i] + 0.5) / n for k in ax} for i in range(n)]
    _RS[(n, seed)] = S; return S
BALL_SWING_MAX = 31.0                                              # neck meets the socket rim here
def balls():
    """every ball joint (left side, rest pose, model units): link, ball part, centre, neck axis (ball -> its part), socket axis"""
    return [('SmileDrive', 'SmileArm', SL_K0, SL_KN, SL_KAX), ('SmileDrive', 'SmileUp', SL_P0, SL_PAX, SL_PAX),
            ('TiltRod', 'TiltCrank', TILT_A0, (-1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)), ('TiltRod', 'Eye', TILT_LUGB, (0.0, 0.0, -1.0), (0.0, 0.0, -1.0))]

def neck_block_ops():
    x1, y0, y1, z0, z1 = 28.0, -116.0, -84.0, -90.0, BRIDGE_TOP - 4.0          # front clears the MG996R ears/tabs
    o = [plate(YZ, (x1 - 4, x1), seg_rect(y0, y1, z0, z1)), plate(YZ, (-x1, -x1 + 4), seg_rect(y0, y1, z0, z1)),
         plate(XZ, (y1 - 4, y1), seg_rect(z0, z1, -x1, x1)), plate(XZ, (y0, y0 + 4), seg_rect(z0, z1, -x1, x1)),
         plate(XY, (z0, z0 + 4), seg_rect(-x1, x1, y0, y1)),
         holes(XY, (z0 - 0.1, z0 + 4.1), [(0.0, -100.0, 22.0)] + [(x, y, HW.M3_CLR) for x in (-14.0, 14.0) for y in (-90.0, -110.0)]),
         holes(YZ, (x1 - 4.1, x1 + 0.1), [(y, -62.0, HW.M3_CLR) for y in (-90.0, -100.0, -110.0)]),       # cortex bolt rows
         holes(YZ, (-x1 - 0.1, -x1 + 4.1), [(y, -62.0, HW.M3_CLR) for y in (-90.0, -100.0, -110.0)]),
         ]
    for x in (-12.0, 12.0):                                                  # cortex back legs: M3 into inserts (boss inside the block)
        o += HW.boss((x, y0 + 3.9, -66.0), (0.0, 1.0, 0.0), 1.5) + HW.insert((x, y0, -66.0), (0.0, -1.0, 0.0))
    return o

# ---------------- forehead module: tilted rod box; L / R brow sliders + centre forehead-nose bar, servos high inside
FH_TF = dict(o=(0.0, FH_B[0], FH_B[1]), u=(1.0, 0.0, 0.0), v=(0.0, FH_N[0], FH_N[1]))      # (a, b) = (x, b), t = s
FH_NF = dict(o=(0.0, FH_B[0], FH_B[1]), u=(1.0, 0.0, 0.0), v=(0.0, -FH_D[0], -FH_D[1]))    # (a, b) = (x, -s), t = b
FHN_TF = dict(o=(0.0, FH_B[0], FH_B[1]), u=(1.0, 0.0, 0.0), v=(0.0, NN[0], NN[1]))          # nose-rod versions
FHN_NF = dict(o=(0.0, FH_B[0], FH_B[1]), u=(1.0, 0.0, 0.0), v=(0.0, -ND[0], -ND[1]))
ROD_D, SLIDE_D = HW.ROD_PRESS, HW.ROD_SLIDE
BROW_RODS = (30.0, 44.0)                  # left pair (right mirrored)
BROWC_RODS = (-14.0, 14.0)                # 8 mm from the nose rods (+-6) where both enter the rail: 5 mm wall
NOSE_RODS = (-4.5, 4.5)                   # long rods either side of the nose bar, brow rail -> lower anchor (4.5: 1.5 wall at the anchor inside SmileLow's path)
NOSE_ROD_S = (-62.0, -2.0)               # fixed rod span (s); the nose carriage slides along it
NOSE_LOW_BLK = -49.0                     # carriage lower bushing block (s at rest)
RAIL_S, TOPBAR_S, NOSE_BKT = (-4.0, 0.0), (56.0, 60.0), (-42.0, -38.0)
RAIL_B = (-6.0, 2.0)
NOSE_DS = -52.0                           # nose block below the forehead block (same bar)
NOSE_BAR = (-80.0, 4.0)                   # bar s range relative to the slider centre
X_LINK = {'brow': (33.25, 35.75), 'brow_c': (-1.5, 1.0), 'nose': (1.5, 4.0)}
X_LUG = {'brow': (30.75, 32.85), 'brow_c': (-4.0, -1.9), 'nose': (-1.0, 1.1)}      # 0.4 washer gap to the link
SLIDER_X = {'brow': (25.0, 49.0), 'brow_c': (-17.6, 17.6), 'nose': (-9.0, 9.0)}
SLIDE_RODS = {'brow': BROW_RODS, 'brow_c': BROWC_RODS, 'nose': NOSE_RODS}
FH_W = 56.0

FH_RAIL_X, FH_TOP_X = 60.0, 52.0           # front outline tapers: wide brow rail, narrower top bar

def chevron(xw, b0, b1, b0_end=None):
    """(x, b) outline of a brow-line band between b0 and b1, following the swept brow line bo(x)"""
    xs = (-xw, -FH_TEMPLE_X, -FH_WING_X, FH_WING_X, FH_TEMPLE_X, xw)
    be = b0 if b0_end is None else b0_end
    return seg_poly([(x, (be if abs(x) == xw else b0) + bo(x)) for x in xs] + [(x, b1 + bo(x)) for x in reversed(xs)])

def side_frame_ops():
    """slanted side frame from the brow-rail end up and in to the top-bar end (left side)"""
    Pr = (FH_RAIL_X,) + sb(RAIL_S[0] / 2, 1.0 + bo(FH_RAIL_X))
    Pt = (FH_TOP_X,) + sb(sum(TOPBAR_S) / 2, 1.0 + bo(FH_TOP_X))
    u = unit(sub(Pt, Pr)); g = math.radians(FH_TEMPLE_ANG)
    m3 = (math.sin(g), math.cos(g) * FH_N[0], math.cos(g) * FH_N[1]); v = unit(sub(m3, mul(u, dot(m3, u))))
    L = norm(sub(Pt, Pr))
    return [plate(dict(o=Pr, u=u, v=v), (-2.0, 2.0), seg_rect(-2.0, L + 2.0, -4.0, 4.0))]

def brow_rods():
    return [(x, bo(x)) for x in BROW_RODS]

def forehead_ops():
    W = FH_W; rods_xb = brow_rods() + [(-x, b) for x, b in brow_rods()] + [(x, 0.0) for x in BROWC_RODS]
    ry = [(W - 1.5, -27.0), (W - 4.5, bo(W) * FH_N[0])] + [(x, bo(x) * FH_N[0]) for x in (FH_TEMPLE_X, FH_WING_X)]   # v4c: front corner cut to the skull
    o = [plate(XY, ROOF_Z, seg_poly([(-W, -30.0), (W, -30.0)] + ry + [(-x, y) for x, y in reversed(ry)])),  # roof (front follows the brow line)
         plate(XY, ROOF_Z, seg_rect(-30.0, 30.0, SPINE['y'][0], -30.0)),                     # narrow over the spine (cage clears it)
         plate(FH_TF, TOPBAR_S, chevron(FH_TOP_X, -4.0, 6.0)),                           # rod top bar
         plate(FH_TF, RAIL_S, chevron(FH_RAIL_X, RAIL_B[0], RAIL_B[1], -2.0)),                         # brow rail
         *side_frame_ops(), *[mirror_op(q) for q in side_frame_ops()],
         plate(XY, ROOF_Z, seg_rect(-16.0, 16.0, -104.0, -44.0), cut=True),                  # roof window (wiring / access)
         *[q for q in (plate(dict(o=(44.0, 0.0, ROOF_Z[1]), u=(0.0, 1.0, 0.0), v=(-0.7071, 0.0, 0.7071)), (0.0, 10.0),
                             seg_rect(-27.0, 2.0, -12.0, 6.0), cut=True),) for q in (q, mirror_op(q))],   # v4c: roof top-outer edge chamfered under the skull curve
         plate(XY, ROOF_Z, seg_rect(32.5, 39.0, -38.0 + DFH, -6.0), cut=True),                     # arm / link slots
         plate(XY, ROOF_Z, seg_rect(-39.0, -32.5, -38.0 + DFH, -6.0), cut=True),
         plate(XY, ROOF_Z, seg_rect(-2.3, 4.3, -33.0 + DFH, -6.0), cut=True),
         *[plate(FH_TF, (RAIL_S[0] - ROD_BOSS, RAIL_S[0] + 0.1), seg_poly([(x - 3.5, bo(x - 3.5) + RAIL_B[1]), (x + 3.5, bo(x + 3.5) + RAIL_B[1]),
                                                                         (x + 3.5, bo(x + 3.5) - 4.0), (x - 3.5, bo(x - 3.5) - 4.0)]))
           for x, b in rods_xb[:4]],  # rod seat bosses under the rail: v4b rail-deep blocks (front = rail front, the brow arm swings over them)
                                                                                    # (centre pair: the nose rods pass right beside them -> 4 mm seat + glue)
         holes(FH_TF, (TOPBAR_S[0] - 6.0, TOPBAR_S[1] + 8.0), [(x, b, ROD_D) for x, b in rods_xb]),                # also through the roof
         holes(FH_TF, (RAIL_S[0] - ROD_BOSS - 0.1, RAIL_S[1] + 0.1), [(x, b, ROD_D) for x, b in rods_xb]),
         holes(FHN_TF, (RAIL_S[0] - 0.6, RAIL_S[1] + 0.6), [(x, 0.0, hwu(3.45)) for x in NOSE_RODS]),     # steady only (Ø3.4): the Base anchor owns the rods (review H4)
]
    for x, y in CAGE_ROOF_SCREWS:                                                                    # cortex: short M3 inserts (4 mm roof). v4l: were at (36.5, -26) = in the arm slot and (50, -36) = behind the roof edge
        o += HW.insert((x, y, ROOF_Z[1]), (0.0, 0.0, 1.0), depth=hwu(4.0))   # M3 x 4 short insert in the 4.8 roof (review M11)
    for n in SERVOS:
        if SERVOS[n][3] == 'forehead':
            b = bracket_ops(n); o += b if n in CENTRAL else b + [mirror_op(q) for q in b]
    return o

ROD_BOSS = 4.0                           # BUILD_STANDARD: >= 8 mm press-fit per rod end -> boss under the 4 mm rail / nose anchor
def _rod(x, s0, s1, b=0.0, f=sb):
    p, q = f(s0, b), f(s1, b); return cyl((x,) + p, (x,) + q, ROD_D / 2)

def guide_rod_ops():
    o = [_rod(x, RAIL_S[0] - ROD_BOSS, TOPBAR_S[1], b) for x, b in brow_rods() + [(-x, b) for x, b in brow_rods()]]
    o += [_rod(x, RAIL_S[0], TOPBAR_S[1]) for x in BROWC_RODS]
    return o + [_rod(x, NOSE_ROD_S[0] - 1.5, NOSE_ROD_S[1], 0.0, sbn) for x in NOSE_RODS]     # short seats both ends: CA-glue (no room for bosses)

def slider_link_geom(name):
    return slg(name) + (SL_LINKS[name],)

def solve_slider(name, deg):
    """servo deg -> (tip, pin, slide s): pin moves along the rod, link length fixed"""
    srv, _, pin0 = slg(name); _, D, N = _fr(name)
    a = math.atan2(N[1], N[0]) + math.radians(deg); tip = (srv[0] + SL_ARM * math.cos(a), srv[1] + SL_ARM * math.sin(a))
    r = (pin0[0] - tip[0], pin0[1] - tip[1]); rd = r[0] * D[0] + r[1] * D[1]
    ds = -rd - math.sqrt(rd * rd - (r[0] ** 2 + r[1] ** 2) + SL_LINKS[name] ** 2)
    return tip, (pin0[0] + ds * D[0], pin0[1] + ds * D[1]), ds

# ---------------- eyebrows (per side, per the reference): a curved arc over the eye lying on the forehead surface.
# Inner end pinned on a hanger of the centre (brow_c) carriage; a short flat arm hangs from the outer (brow) carriage's
# hex-node pin down to the arc. Pins square to the forehead (FH_N), so it is planar in (x, s): centre high + sides low
# reads sad / scared, the opposite angry, level neutral.
def fh3(x, s, b): return (x,) + sb(s, b)
def eb_s(x):                                                    # rest brow centre-line (x -> s): rises to a peak, drops at the tail
    return 2.0 - 4.0 * ((x - 32.0) / 20.0) ** 2 if x < 32.0 else 2.0 - 6.0 * ((x - 32.0) / 28.0) ** 2   # v3x: 2 lower; v4b: flatter tail (sad pose clears the lids)
EB_X = (12.0, 50.0)                                             # v4c: bar + round cap end ~4 past the outer eye corner (x 51.5)
EB_I0 = (EB_X[0], eb_s(EB_X[0]))                                # inner pivot (x, s)
_g = math.radians(FH_WING_ANG)
EB_Q0 = (37.0 + 7.9 * math.sin(_g), SL_S0 - 14.0)               # outer carriage hex-node pin (x, s)
EB_P0 = (EB_Q0[0], eb_s(EB_Q0[0]) + 2.4)                        # v4c: arm pin straight under the carriage pin (vertical arm), on a lug
                                                                # at the brow's top edge: the brow outboard of it stays below the arm
EB_LK = d2(EB_Q0, EB_P0)
EB_N3 = (0.0, FH_N[0], FH_N[1])
# v4c eyebrow, drawn like a sketch: in the top view its FRONT is one ellipse (half-width EB_FA, falling EB_FD at the edge)
# that runs 3.5 under the target skin's brow ridge; front view = the eb_s arc; EB_T thick, rounded section (Fusion sweep).
EB_F0, EB_FD, EB_FA, EB_T, EB_KR = 8.1, 25.0, 55.0, 2.5, 3.5
def eb_front(x): x = min(abs(x), EB_FA - 1e-6); return EB_F0 - EB_FD * (1.0 - math.sqrt(1.0 - (x / EB_FA) ** 2))
# pivot seats: flat (square to the pins) at the lowest point of the brow back within the knuckle radius
EB_SEAT_I, EB_SEAT_P = eb_front(EB_I0[0] + EB_KR) - EB_T, eb_front(EB_P0[0] + EB_KR) - EB_T
# the arm swings in the pin plane, so it is FLAT (constant b) - 0.5 behind the brow seat, 2.2 thick
EB_LB = (EB_SEAT_P - 0.5 - 2.2, EB_SEAT_P - 0.5)
assert EB_LB[0] >= bo(EB_Q0[0] - 3.2) + RAIL_B[1] + 0.4 - 1e-6 and EB_LB[0] >= bo(BROW_RODS[1]) + ROD_D / 2 + 0.5, EB_LB

def _fh_strip(p, q, w, th):
    u = unit(sub(q, p)); n = unit(sub(EB_N3, mul(u, dot(EB_N3, u)))); fr = dict(o=p, u=u, v=cross(n, u))
    return plate(fr, (-th / 2, th / 2), seg_stadium((0.0, 0.0), w, (norm(sub(q, p)), 0.0), w))

def _fh_hole(x, s, b0, b1, d):
    return holes(dict(o=fh3(x, s, 0.0), u=(1.0, 0.0, 0.0), v=(0.0, -FH_D[0], -FH_D[1])), (b0, b1), [(0.0, 0.0, d)])

def _fh_disc(x, s, b0, b1, r, hexa=False):
    fr = dict(o=fh3(x, s, 0.0), u=(1.0, 0.0, 0.0), v=(0.0, -FH_D[0], -FH_D[1]))
    return plate(fr, (b0, b1), seg_hex((0.0, 0.0), r) if hexa else seg_circle((0.0, 0.0), r))

def eyebrow_ops():
    """one swept bar along the brow arc (front view eb_s, top view the eb_front ellipse), round end caps; flat pivot pads
    behind it at the inner pin and the arm pin; skin node set back through the bar at the peak"""
    xs = [EB_X[0] + (EB_X[1] - EB_X[0]) * i / 20 for i in range(21)]
    pts = [fh3(x, eb_s(x), eb_front(x) - EB_T / 2) for x in xs]
    o = bar(pts, 7.2, EB_T, EB_N3)
    for (x, sv), seat in ((EB_I0, EB_SEAT_I), (EB_P0, EB_SEAT_P)):
        o += [_fh_disc(x, sv, seat, eb_front(x + EB_KR), EB_KR + 0.6)]           # pad: seat .. never in front of the bar
        sp = _fh_disc(x, sv, seat - 4.0, seat, EB_KR + 0.8); sp['cut'] = True; o += [sp]   # spot face: nothing behind the seat
    xm = 32.0; fpk = dict(o=fh3(xm, eb_s(xm), 0.0), u=(1.0, 0.0, 0.0), v=(0.0, -FH_D[0], -FH_D[1]))
    o += face_node(_fpt(fpk, 0.0, 0.0, eb_front(xm) - EB_T - 2.0), _fw(fpk))                 # node through the bar, 0.5 proud
    o += [_fh_hole(EB_I0[0], EB_I0[1], EB_SEAT_I - 0.4, eb_front(EB_I0[0]) + 0.4, BUSH),
          _fh_hole(EB_P0[0], EB_P0[1], EB_SEAT_P - 0.4, eb_front(EB_P0[0]) + 0.4, TAP)]
    return o

def eyebrow_arm_ops():
    """short flat arm: outer carriage node pin -> eyebrow. The strip follows the swept brow (9 deg to the pins); each end is a
    round pad with both faces square to its pin (spot-faced), so the arm seats flat on the carriage boss and the brow knuckle"""
    q, p = EB_Q0, EB_P0; th = EB_LB[1] - EB_LB[0]; bq = bp = sum(EB_LB) / 2   # v4c: flat, vertical (Q straight above P)
    padq = (bq - th / 2, bq + th / 2); padp = (bp - th / 2, bp + th / 2)     # p pad up to 0.5 under the brow
    o = [_fh_strip(fh3(q[0], q[1], bq), fh3(p[0], p[1], bp), 2.6, th),   # v4k: strip + brow pad r 2.6 (were 3.0 / 3.2): 0.36 -> 0.6 mm off the brow rail at the bottom of the travel
         _fh_disc(q[0], q[1], padq[0], padq[1], 3.2), _fh_disc(p[0], p[1], padp[0], padp[1], 2.6)]   # v4k: brow pad r 2.95: 0.36 -> 0.66 mm off the brow rail at the bottom of the travel
    for (x, sv), (b0, b1) in ((q, padq), (p, padp)):
        for c0, c1 in ((b1, b1 + 4.0), (b0 - 4.0, b0)):
            d = _fh_disc(x, sv, c0, c1, 3.6); d['cut'] = True; o.append(d)
    return o + [_fh_hole(q[0], q[1], padq[0] - 0.1, padq[1] + 0.1, BUSH), _fh_hole(p[0], p[1], padp[0] - 0.1, padp[1] + 0.1, BUSH)]

def eyebrow_solve(dc, do):
    """centre / outer carriage slides -> (eyebrow matrix, arm matrix) (left side), or None"""
    I = (EB_I0[0], EB_I0[1] + dc); Q = (EB_Q0[0], EB_Q0[1] + do)
    te = math.atan2(do - dc, EB_P0[0] - EB_I0[0]); h = rot2((EB_P0[0] - EB_I0[0], EB_P0[1] - EB_I0[1]), te)
    P = circ_int(I, d2(EB_I0, EB_P0), Q, EB_LK, (I[0] + h[0], I[1] + h[1]))         # branch nearest the small-angle guess
    if P is None: return None
    th = ang2(P, I) - ang2(EB_P0, EB_I0); D3 = (0.0, FH_D[0], FH_D[1])
    Mb = m_mul(m_tr(mul(D3, dc)), m_rot(mul(EB_N3, -1.0), th, fh3(EB_I0[0], EB_I0[1], 0.0)))
    bq = bp = sum(EB_LB) / 2
    Ma = m_align(fh3(EB_Q0[0], EB_Q0[1], bq), fh3(EB_P0[0], EB_P0[1], bp), fh3(Q[0], Q[1], bq), fh3(P[0], P[1], bp))
    return Mb, Ma, math.degrees(th)

def slider_ops(name):
    c = SL_S0S[name]; xl = X_LUG[name]; pb = SL_PIN_BS[name]; pin = slg(name)[2]
    f, _, _ = _fr(name); TF = FHN_TF if name == 'nose' else FH_TF
    if name == 'brow':                                                   # block square to the swept brow line, node facing out
        g = math.radians(FH_WING_ANG); t, m = (math.cos(g), -math.sin(g)), (math.sin(g), math.cos(g))
        (xa, ba), (xb, bb) = brow_rods()
        def P2(p, ft, fm): return (p[0] + ft * t[0] + fm * m[0], p[1] + ft * t[1] + fm * m[1])
        blk = seg_poly([P2((xa, ba), -5, -5), P2((xb, bb), 3, -5), P2((xb, bb), 3, 5), P2((xa, ba), -5, 5)])
        xc = 37.0; pc = (xc, bo(xc))
        fp = seg_poly([P2(pc, -4, 4.9), P2(pc, 4, 4.9), P2(pc, 4, 7.3), P2(pc, -4, 7.3)])   # v4b: 0.7 thinner (steeper wing: arm in front)
        m3 = (m[0], m[1] * FH_N[0], m[1] * FH_N[1])
        nb = c - 3.0; n0 = (xc + 7.2 * m[0],) + sb(nb, bo(xc) + 7.2 * m[1]); nf = perp_frame(n0, m3)
        bl = bo(sum(xl) / 2) - 5.0 / math.cos(g) + 1.0                 # lug runs from inside the block back to the pin
        q = EB_Q0; bq0 = EB_LB[0] - 0.5
        o = [plate(FH_TF, (c - 4, c + 4), blk), plate(FH_TF, (c - 10.0, c + 4.0), fp),
             ] + face_node(n0, m3) + \
            [plate(FH_TF, (q[1], c - 3.0), seg_rect(q[0] - 3.2, 42.0, bq0 - 3.5, bq0)),                       # v4b: hanger between the rods
             _fh_disc(q[0], q[1], bq0 - 3.5, bq0, 3.2), _fh_hole(q[0], q[1], bq0 - 4.0, bq0 + 0.1, TAP)]   # eyebrow-arm pin boss
        rods = brow_rods()
    else:
        x0, x1 = SLIDER_X[name]; bl = -4.0
        o = [plate(TF, (c - 4, c + 4), seg_rect(x0, x1, -5.0, 5.0))]
        rods = [(x, 0.0) for x in SLIDE_RODS[name]]
    o += [plate(YZ, xl, seg_poly([f(c - 4, pb - 3.5), f(c + 4, pb - 3.5), f(c + 4, bl), f(c - 4, bl)])),
          holes(TF, (c - 4.1, c + 4.1), [(x, b, SLIDE_D) for x, b in rods]),
          holes(YZ, (xl[0] - 0.1, xl[1] + 0.1), [pin + (BUSH,)])]
    if name == 'brow':
        return o
    elif name == 'brow_c':                                               # forehead bar down to the glabella
        o += [plate(FH_TF, (c - 16.0, c + 4.0), seg_rect(-4.0, 4.0, 2.4, 4.1)),
              plate(FH_NF, (2.4, 4.1), seg_rect(-4.0, 4.0, -(c - 15.0), -(EB_I0[1] + 7.0))),             # hanger down to the brows:
              plate(FH_NF, (2.4, 4.1), seg_stadium((0.0, -(EB_I0[1] + 8.0)), 4.0, (EB_I0[0], -EB_I0[1]), 3.5)),   # a V, so the
              plate(FH_NF, (2.4, 4.1), seg_stadium((0.0, -(EB_I0[1] + 8.0)), 4.0, (-EB_I0[0], -EB_I0[1]), 3.5))]  # middle stays high
        for xx in (EB_I0[0], -EB_I0[0]):                                                               # eyebrow pivot studs
            o += [_fh_disc(xx, EB_I0[1], 4.0, EB_SEAT_I - 0.4, 2.6), _fh_hole(xx, EB_I0[1], 2.6, EB_SEAT_I - 0.3, TAP)]
        for sn in (c,):                                                  # v4i: one node (the second sat 12 lower and carried nothing)
            o += face_node(_fpt(FH_NF, 0.0, -sn, 4.0), _fw(FH_NF))
    else:                                                                # nose carriage: lower bushing block + the nose bar
        lb = (NOSE_LOW_BLK - 4.0, NOSE_LOW_BLK + 4.0)
        # block back trimmed to b -3.5: clears the core at the top of travel
        o += [plate(TF, lb, seg_rect(x0, x1, -3.5, 5.0)), holes(TF, (lb[0] - 0.1, lb[1] + 0.1), [(x, 0.0, SLIDE_D) for x in NOSE_RODS])]
        o += nose_bar_ops()
    return o

# nose (per the reference): ONE straight bar on the angled nose rods with a bridge node, two cross arms carrying the
# smile-bar pivots, and a small hinged tip block that sticks out a little. Smile lines (per side): 2 bars hinged on the
# cross arms, their lower ends joined by a coupler = a four-bar riding on the nose. One servo per side (body inboard)
# drives the lower joint through arm + short link. A short lever on the lower bar + a small link pitch the nose tip.
NB_BRIDGE_S, NB_HINGE_S = -48.5, -72.0                          # nose-rod s of the bridge node and the tip hinge
NB_HB = 6.5                                                      # hinge axis depth (mid nose plate)
SM_PIVOTS = {'SmileUp': (13.5, -56.0), 'SmileLow': (12.0, -65.0)}   # v4: upper pin 2.5 lower (lower-lid lever room)   # (x, s) of each pin on the nose cross arms
SM_PHI = 30.0                                                    # bar plane turned back from the frontal plane (cheek wrap)
SM_DB = -DFH                                                      # v4: smile lines 3 back (world); the nose column went DFH back
SM_O = (SM_PIVOTS['SmileUp'][0],) + sbn(-52.5, 2.0 - DFH - SM_DB)
SM_E1 = (0.0,) + ND                                              # up along the nose
SM_E2 = (math.cos(math.radians(SM_PHI)), -math.sin(math.radians(SM_PHI)) * NN[0], -math.sin(math.radians(SM_PHI)) * NN[1])
SM_NRM = cross(SM_E1, SM_E2)
SM_F = dict(o=SM_O, u=SM_E1, v=SM_E2)
def sm3(a, c): return add(SM_O, add(mul(SM_E1, a), mul(SM_E2, c)))
def _sm_ac(x, s):                                                # pivot (x, s) -> bar-plane (a, c)
    d = sub((x,) + sbn(s, 2.0 - DFH - SM_DB), SM_O); return (dot(d, SM_E1), dot(d, SM_E2))
# layers along the bar-plane normal (t): bars on the cheek surface, then coupler, drive link, servo arm, horn
SM_T = {'front': (0.3, 2.3), 'bar': (-2.8, -0.3), 'link': (-5.6, -3.1), 'drive': (-8.4, -5.9), 'arm': (-11.2, -8.7)}
SM_N1, SM_N2 = _sm_ac(*SM_PIVOTS['SmileUp']), _sm_ac(*SM_PIVOTS['SmileLow'])
SM_B1, SM_B2 = (-33.0, 38.5), (-43.0, 22.0)                       # lower joints: below the outer eye corner / beside the mouth corner
SM_BARS = {'SmileUp': (SM_N1, SM_B1), 'SmileLow': (SM_N2, SM_B2)}
SM_L1, SM_L2, SM_LC = d2(SM_N1, SM_B1), d2(SM_N2, SM_B2), d2(SM_B1, SM_B2)
_d = ((SM_B2[0] - SM_N2[0]) / SM_L2, (SM_B2[1] - SM_N2[1]) / SM_L2)
# smile lines: lower joint not driven yet (to be linked later); the four-bar rides the nose at its rest shape.
# gums (per side), as the reference: a folding pair of ARMS beside the mouth, all in the side (YZ) plane on x-axis pins:
#   upper servo (deep in the cheek, body inboard) arm -> upper gum arm -> elbow at the mouth corner -> curved lower arm
#   (crescent) -> foot on the arm of the gum servo on the jaw. Closed: folded, elbow forward; as the jaw drops they straighten.
GUM_S, GUM_RA = (25.0, -45.5, -110.5), 24.0                       # 11.5 behind the jaw's front pin boss: straight driver path to the horn screw                        # jaw gum servo horn seat (body inboard), arm forward + up 15
GUM_B0 = (GUM_S[1] + GUM_RA * math.cos(math.radians(45)), GUM_S[2] + GUM_RA * math.sin(math.radians(45)))
# the arms angle inward toward the mouth corner (x shrinks toward the elbow); every pin stays on the x axis so the
# chain is still planar. Pin bosses tuck INSIDE the servo arms.
GUM_XF = (GUM_S[0] + HORN_T + ARM_T + 0.4, GUM_S[0] + HORN_T + ARM_T + 2.4)   # crescent foot boss: outboard of the jaw gum arm (clears the jaw motor)
GUM_E0 = (4.0, -102.0)                                             # v3z: elbow 8 back (was 30, -92): the folding gum chain runs behind the face-plate layer
GUM_XEC, GUM_XEU = (19.4, 21.9), (23.0, 25.5)                      # elbow bosses: crescent (inner), upper arm (outer)
SM_DX = 14.0                                                       # smile servos moved outboard (reference: gum upper arm + its cheek node sit far out)
UP_S, UP_R, UP_A = (31.1 + SM_DX, -20.0, -54.0), 19.5, -75.0     # horn at the side of the face: the gum arm's top sits outboard of the smile lines' ends
UP_T0 = (UP_S[1] + UP_R * math.cos(math.radians(UP_A)), UP_S[2] + UP_R * math.sin(math.radians(UP_A)))
GUM_XT = (UP_S[0] - 4.2, UP_S[0] - 1.7)                             # upper gum arm top boss: on a short stand-off inboard of the servo arm tip
GUM_U, GUM_C = d2(UP_T0, GUM_E0), d2(GUM_E0, GUM_B0)
def _tq(p): d = sub(p, SM_O); return (dot(d, SM_E1), dot(d, SM_E2), dot(d, SM_NRM))   # 3D -> bar-plane (a, c, t)
# smile-line drive: short flat link with ball ends from the upper servo arm tip (outboard, on the gum-arm pin) to the
# smile lines' lower joint B2 (pin layer SL_T). A smile turns the arm tip back + up and pulls B2 out / up.
SL_R, SL_A = 19.0, 34.0                                                              # smile link pick-up radius on the upper servo arm (the gum arm takes the tip)
SL_K0 = (UP_S[0] + HORN_T + ARM_T / 2, UP_S[1] + SL_R * math.cos(math.radians(SL_A)), UP_S[2] + SL_R * math.sin(math.radians(SL_A)))            # ball at the arm lobe's TIP, in the arm's own plane (on the inner face it swung into the SmileUp bar)
SL_KN = (0.0, -math.cos(math.radians(SL_A)), -math.sin(math.radians(SL_A)))                                                         # its neck points back along the lobe to the hub: the link leaves square to it
SM_LG = (SM_B1[0] + 12.0 * (SM_N1[0] - SM_B1[0]) / SM_L1, SM_B1[1] + 12.0 * (SM_N1[1] - SM_B1[1]) / SM_L1)   # ball stud on SmileUp, 12 mm up from its lower end
SL_T = -10.0                                                       # ball stud stands back from SmileUp, behind the coupler layer
SL_P0 = add(sm3(*SM_LG), mul(SM_NRM, SL_T))
SL_L = norm(sub(SL_K0, SL_P0))
_sb = unit((SM_N1[0] - SM_B1[0], SM_N1[1] - SM_B1[1])); SL_PAX = add(mul(SM_E1, _sb[0]), mul(SM_E2, _sb[1]))   # SmileUp ball neck: IN the bar plane, up the bar (the drive link arrives across it, >= 96 deg: bar and neck never meet)
SL_PD = 5.6                                                        # neck root post stands this far up the bar from the ball
SL_KAX = SL_KN                                                    # arm-end socket axis (link frame, rest)
SERVOS['smile'] = (UP_S, (1.0, 0.0, 0.0), (0.0, 0.0, -1.0), 'bridge', [], [])   # web plate to the bridge edge (jaw_mount_ops)
SM_Q = (SM_N2[0] - 5.0, SM_N2[1])                                # short lever on the lower bar, down along the nose (face side): its small link pitches the tip
# nose tip: block hinged under the nose bar (axis x), sticks out a little; side lugs take the small links from the bars
NT_H = sbn(NB_HINGE_S, NB_HB)
NT_T = (NT_H[0] - 11.0 * ND[0] + 5.0 * NN[0], NT_H[1] - 11.0 * ND[1] + 5.0 * NN[1])
NT_P = (NT_H[0] + 13.0 * NN[0], NT_H[1] + 13.0 * NN[1])               # lug just in front of the hinge: moves up/down along the link
NT_PX = 10.9
def _q3(Q): return add(sm3(*Q), mul(SM_NRM, SM_T['front'][1] + 1.7))   # rod end rides on the lever's face
NT_LK = norm(sub((NT_PX,) + NT_P, _q3(SM_Q)))
# two-plate nose (knee): bridge plate hinged on the nose-bar knuckle, tip plate hinged to it, tip BOTTOM on a fixed pin.
# slider up -> knee straightens (top stretches); slider down -> knee folds forward (compressed)
# reference profile (Screenshot 18.01.19): long bridge sloping down from between the eyes, low tip, short tip piece
# hooking back to a fixed pin behind the tip
# sized from the reference: bridge 22 mm leaning 72 deg, tip piece 11 mm back+down 30 deg, small r2.8 hinges.
# F must stay out of the lower smile cross arm's path (s -73.6..-52.5 at b <= 9).
# v3z knee (reference 18.01.19): ONE long straight bridge pinned on the nose bar between the eyes (no step/hump under
# the eyes), knee at its front-bottom; the tip is a small L hanging off the knee - short near-vertical front, flat tip
# corner carrying the hex (45 deg down), flat bottom running back to the fixed pin. Searched for -9 / +6 deg tip
# rotation (nose lo / hi) with >= 1 mm to the nose bar, its cross arms and the upper-lip servo.
NK_H0, NK_R = sbn(-33.0, 4.5), 2.8          # pinned through the nose bar (knuckle boss), z 2 model
NK_KT = sbn(-62.5, 20.5)                      # knee (y 42, z -33): dorsum ~24 deg off vertical, bridge 38
NK_F = sbn(-77.5, 5.0)                        # fixed pin (y 25, z -48) under the bar foot, in front of the lip servo: tip link 23
NK_DROP = (1.0, -8.0)                         # tip front: near-vertical below the knee
NK_LB, NK_LT = d2(NK_H0, NK_KT), d2(NK_KT, NK_F)
NK_TIP_ARM = (49.0, -47.5)                  # (y, z) end of the tip link's forward arm, just behind the nose-tip plate
NK_TIP_OFF = 1.0                            # v4d: tip node only 1.0 proud of its link (no pin boss at the tip corner): a small nose plate
NK_OFF = 3.5                                # face nodes stand clear of the r2.8 pin bosses (0.7 mm)
NK_K0 = circ_int(NK_H0, NK_LB, NK_F, NK_LT, (NK_KT[0] + 3.0, NK_KT[1]))
def nose_knee(ds):
    H = (NK_H0[0] + ds * ND[0], NK_H0[1] + ds * ND[1])
    return H, circ_int(H, NK_LB, NK_F, NK_LT, NK_K0)
def _fwd_node(P, Q, off, r, webs, f=0.5):
    """face-plate hex node standing `off` in front of link P->Q, held by web plates (x ranges `webs`) that keep the
    middle clear of the pin bosses (r3.5) of the plates it straddles"""
    d = unit((0.0, Q[0] - P[0], Q[1] - P[1])); n = (0.0, -d[2], d[1])
    if n[1] * NN[0] + n[2] * NN[1] < 0: n = mul(n, -1)
    C = (0.0, P[0] + f * (Q[0] - P[0]), P[1] + f * (Q[1] - P[1]))
    M = add(C, mul(n, off)); a = 0.866 * r - 0.8
    web = [tuple(add(add(C, mul(d, sa)), mul(n, sn))[1:]) for sa, sn in ((-a, 2.0), (a, 2.0), (a, off + 1.0), (-a, off + 1.0))]
    return face_node(M, n) + \
           ([plate(YZ, xs, seg_poly(web)) for xs in webs] if off > 1.3 else [])      # no web when the node sits on the link (off 1.0 gave a zero-height plate: Fusion could not build it)

def sm_planar(P0, Q0, P, Q):
    return m_mul(m_tr(sub(sm3(*P), sm3(*P0))), m_rot(SM_NRM, ang2(Q, P) - ang2(Q0, P0), sm3(*P0)))

def _tip_angle(ds, Mlow):
    H = (NT_H[0] + ds * ND[0], NT_H[1] + ds * ND[1]); P0 = (NT_P[0] + ds * ND[0], NT_P[1] + ds * ND[1])
    Q = mat_apply([r[:3] for r in Mlow[:3]], _q3(SM_Q)); Q = add(Q, (Mlow[0][3], Mlow[1][3], Mlow[2][3]))
    def f(th):
        P = rot2((P0[0] - H[0], P0[1] - H[1]), th); return norm(sub((NT_PX, H[0] + P[0], H[1] + P[1]), Q)) - NT_LK
    grid = [i * 0.01 for i in range(-120, 121)]; roots = []    # all sign changes, keep the one nearest rest
    for u, v in zip(grid, grid[1:]):
        fu, fv = f(u), f(v)
        if fu == 0 or (fu > 0) != (fv > 0):
            for _ in range(40):
                m = (u + v) / 2
                if (f(m) > 0) == (fu > 0): u, fu = m, f(m)
                else: v = m
            roots.append((u + v) / 2)
    th = min(roots, key=abs); P = rot2((P0[0] - H[0], P0[1] - H[1]), th)
    return th, (NT_PX, H[0] + P[0], H[1] + P[1]), Q

def smile_ops(name):
    N, K = SM_BARS[name]; t = SM_T['bar']
    fn = 26.0 if name == 'SmileUp' else 19.0                             # node 26 / 19 mm up from the link pin (clear of the ball stand-off)
    L_ = d2(N, K); Kn = (K[0] + (N[0] - K[0]) * fn / L_, K[1] + (N[1] - K[1]) * fn / L_)
    o = [plate(SM_F, t, seg_stadium(N, 3.5, K, 3.5)),
         ] + face_node(_fpt(SM_F, Kn[0], Kn[1], t[0]), _fw(SM_F))         # skin node on the bar, independent of the pins
    o += [holes(SM_F, (t[0] - 0.1, t[1] + 0.1), [K + (TAP,)])]           # link pin glued in the bar
    hs = [N + (BUSH,)]
    if name == 'SmileLow':                                               # short lever toward the nose for the tip link
        tf = SM_T['front']                                               # lever on the face side of the bar (pin boss starts past it)
        o += [plate(SM_F, (t[1] - 0.1, tf[1]), seg_circle(N, 3.5))]           # pin boss: one piece, OD 7 round the bushing
        return o + [holes(SM_F, (t[0] - 0.1, tf[1] + 0.1), [N + (BUSH,)])]
    G3 = sm3(*SM_LG)                                                     # SmileUp: ball-stud stand-off for the drive link (ball in the link eye)
    Gp = add(G3, mul(SL_PAX, SL_PD))                                     # post behind the bar, SL_PD up the bar from the ball; the ball
    o += [cyl(add(Gp, mul(SM_NRM, t[0] + 0.2)), add(Gp, mul(SM_NRM, SL_T - 2.5)), 2.5)]   # sits on a short neck pointing back DOWN the bar from the post's foot
    o += ball_ops(SL_P0, SL_PAX, add(SL_P0, mul(SL_PAX, SL_PD - 1.0)))
    return o + [holes(SM_F, (t[0] - 0.1, t[1] + 3.1), hs)]

def smile_link_ops():
    t = SM_T['link']
    return [plate(SM_F, t, seg_stadium(SM_B1, 2.9, SM_B2, 2.9)), holes(SM_F, (t[0] - 0.1, t[1] + 0.1), [SM_B1 + (BUSH,), SM_B2 + (BUSH,)])]   # v4k: r 2.9 (was 3.5): the upper gum arm's top boss and the smile arm pass it at smile 30

def smile_arm_ops():
    """upper servo arm (YZ plane)"""
    S2 = UP_S[1:]; t = (UP_S[0] + HORN_T, UP_S[0] + HORN_T + ARM_T)
    return [                                           # v4i: side-cheek plate is static now: no plate node on this arm
            plate(YZ, t, seg_stadium(S2, HORN_R, UP_T0, 3.0)), plate(YZ, t, seg_stadium(S2, HORN_R, (SL_K0[1] + SL_KN[1] * 6.2, SL_K0[2] + SL_KN[2] * 6.2), 2.6)),     # 2-lobe horn arm; this lobe stops 6.2 short of its ball
            plate(YZ, (GUM_XT[1] + 2.0, t[0]), seg_circle(UP_T0, 3.0)),   # spacer to the gum arm (2 mm washer gap: the slanted arm edge)
            holes(YZ, (GUM_XT[1] + 0.1, t[1] + 0.1), [UP_T0 + (TAP,)]), holes(YZ, _ho(t), horn_holes(S2, UP_T0))] + ball_ops(SL_K0, SL_KN, add(SL_K0, mul(SL_KN, 5.6)))       # ball on a short neck off the lobe's end

def _slope_strip(p, q, w, th=2.5):
    """flat strip between 3D points p, q, broad face toward x (pins stay x-axis)"""
    u = unit(sub(q, p)); n = unit(sub((1.0, 0.0, 0.0), mul(u, u[0]))); fr = dict(o=p, u=u, v=cross(n, u))
    return plate(fr, (-th / 2, th / 2), seg_stadium((0.0, 0.0), w, (norm(sub(q, p)), 0.0), w))

def gum_ops():
    """lower gum arm: crescent from the jaw-servo foot up and INWARD to the elbow; hex node for a face panel"""
    B, T = GUM_B0, GUM_E0; d = (T[0] - B[0], T[1] - B[1]); L = math.hypot(*d); e = (d[0] / L, d[1] / L); n = (e[1], -e[0])
    if n[1] > 0: n = (-n[0], -n[1])                                   # bulges down / forward
    xa, xb = sum(GUM_XF) / 2, sum(GUM_XEC) / 2
    fs = [i / 8 for i in range(9)]
    def xf(f): k = max(0.0, (f - 0.25) / 0.75); return xa + (xb - xa) * k * k * (3 - 2 * k)   # outboard past the jaw side, then eases in
    pts = [(xf(f), B[0] + e[0] * L * f + n[0] * 3.0 * 4 * f * (1 - f), B[1] + e[1] * L * f + n[1] * 3.0 * 4 * f * (1 - f)) for f in fs]
    pts = [(p[0] + (0.3 if f <= 0.25 else 0.0),) + p[1:] for f, p in zip(fs, pts)]     # foot nudged out: clears the gum arm at 2.4
    o = bar(pts, 7.0, 2.4, (1.0, 0.0, 0.0), caps=(False, False))      # one smooth crescent (was 8 chained strips); end discs cap it
    o += [plate(YZ, GUM_XF, seg_circle(B, 4.0)), plate(YZ, GUM_XEC, seg_circle(T, 4.0))]
    M = pts[5]; xm = (M[0] - 1.25 - 2.5, M[0] - 1.25)
    # v4i: gum panel node removed (the under-jaw plate it carried is gone)
    o += [plate(YZ, (GUM_XF[1], GUM_XF[1] + 1.5), seg_circle(B, 5.0), cut=True)]   # v4: foot face flush with its boss (pin washer seats on it)
    o += [plate(YZ, (GUM_XEC[0] - 1.5, GUM_XEC[0]), seg_circle(T, 3.2), cut=True)]   # elbow face flush with its boss: the bar's slanted tail stood 0.3 proud under the pin's push-on washer
    return o + [holes(YZ, _ho(GUM_XF), [B + (BUSH,)]), holes(YZ, (GUM_XEC[0] - 0.1, GUM_XEU[0] - 0.2), [T + (BUSH,)])]   # elbow bore runs through the bar's tail

GU_DROP = 1.8
GU_BOW = 4.0                                                           # upper gum arm bows inboard: it passes inside the under-jaw plate's top edge
GU_NODE_F, GU_NODE_N = 0.45, (0.8, 0.6, 0.0)                           # lower-cheek plate node near the top of the upper gum arm (reference)
def gum_upper_ops():
    """upper gum arm (reference '<'): straight from the servo arm tip at the side of the face, down + in UNDER the smile
    lines' ends to the elbow at the mouth corner"""
    p = (sum(GUM_XT) / 2,) + UP_T0; q = (sum(GUM_XEU) / 2,) + GUM_E0
    u = unit(sub(q, p)); n = unit(sub((1.0, 0.0, 0.0), mul(u, u[0]))); off = mul(cross(n, u), -GU_DROP)
    p2, q2 = add(p, off), add(q, off)                                  # strip runs a little low across the pin line: clears the smile bar ends
    def bow(f): k = min(1.0, f / 0.25); return GU_BOW * (k * k * (3 - 2 * k) if f < 0.25 else (1.0 - f) / 0.75)     # v4g: steps inboard right under the top boss, eases back to the elbow
    def sm(k): k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)
    def mid(f): c = add(p2, mul(sub(q2, p2), f)); return (c[0] - bow(f),) + c[1:]
    # the bar leaves BOTH bosses flat and on the pin centre (it used to start as a square stub beside the top boss and cut
    # through both bosses at ~25 deg): the drop eases in over the first / last 30 %, a small bump cancels the x slope at each end
    EA, ED = 0.2, 0.3; ph = lambda t: t * (1 - t) ** 2 if t < 1 else 0.0
    c0 = -(mid(1e-4)[0] - mid(0.0)[0]) / 1e-4; c1 = (mid(1.0)[0] - mid(1 - 1e-4)[0]) / 1e-4
    def at(f):
        c = add(p, mul(sub(q, p), f)); k = sm(f / ED) * sm((1 - f) / ED)
        return (c[0] - bow(f) + c0 * EA * ph(f / EA) + c1 * EA * ph((1 - f) / EA), c[1] + off[1] * k, c[2] + off[2] * k)
    P = mid(GU_NODE_F)
    FS = [0.0, 0.04, 0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.76, 0.82, 0.88, 0.92, 0.96, 1.0]
    return bar([at(f) for f in FS], 7.0, 2.4, (1.0, 0.0, 0.0), caps=(False, False)) + face_node((P[0] + 0.6,) + P[1:], GU_NODE_N) + \
           [plate(YZ, GUM_XT, seg_circle(UP_T0, 3.6)), plate(YZ, GUM_XEU, seg_circle(GUM_E0, 4.0)),
            plate(YZ, (GUM_XT[0] - 1.3, GUM_XT[0]), seg_circle(UP_T0, 2.9), cut=True),      # v4j: washer pocket in the strip under the top boss: the smile-arm pin's tip + push-on washer sat 1 mm inside the strip
            holes(YZ, (GUM_XT[0] - 0.1, GUM_XT[1] + 2.0), [UP_T0 + (BUSH,)]), holes(YZ, _ho(GUM_XEU), [GUM_E0 + (TAP,)])]

# PRINTED SNAP-FIT BALL JOINT (spatial links: eye tilt rods, smile drive). Ball printed on the arm / lug / crank on a short
# neck; the link's slotted socket snaps over it. Socket face sits 1.5 past the ball centre on the neck side: the opening is
# the sphere section there (r 2.66 < ball 3.0: 0.34 snap per side), the neck can swing ~31 deg before touching the rim.
BALL_R, BALL_NECK_R = 3.0, 1.5
SOCK_R, SOCK_CAV, SOCK_FACE, SOCK_CAP, SOCK_SLOT = 4.2, 3.05, 1.5, 3.4, 0.8   # housing r 4.2 (1.4 mm wall at the equator): 4.6 came within 0.4 mm of the eye's inner wall and the SmileUp skin
def ball_ops(c, ax, base):
    """ball centred at c on a neck along unit ax (ax points from the ball toward the part it grows from), neck from c to base"""
    return [dict(op='sphere', c=c, r=BALL_R), cyl(c, base, BALL_NECK_R)]
def socket_ops(c, ax, along, r=None):
    """socket housing round a ball at c; ax = neck direction (open side), along = link direction (slots run across it)"""
    ax = unit(ax); f = perp_frame(c, ax); s_ = unit(cross(ax, unit(sub(along, mul(ax, dot(along, ax))))))
    sa, sb_ = dot(s_, f['u']), dot(s_, f['v'])
    slot = [(sa * k * 6 + (-sb_) * w, sb_ * k * 6 + sa * w) for k, w in ((-1, -SOCK_SLOT / 2), (1, -SOCK_SLOT / 2), (1, SOCK_SLOT / 2), (-1, SOCK_SLOT / 2))]
    sl = plate(f, (-0.8, SOCK_FACE + 0.1), seg_poly(slot), cut=True); sl['late'] = True       # 2 snap slots: open face -> just past the centre
    cv = dict(op='cavity', c=c, r=SOCK_CAV); cv['late'] = True
    en = plate(f, (SOCK_FACE, SOCK_FACE + 2 * BALL_R + 2.0), seg_circle((0.0, 0.0), BALL_R + 0.25), cut=True); en['late'] = True   # v4l: the ball's way in is cut clear last: a bar joined to the housing can't stand in it (void_check)
    return [cyl(sub(c, mul(ax, SOCK_CAP)), add(c, mul(ax, SOCK_FACE)), r or SOCK_R), cv, sl, en]

SL_BAR = (1.5, 3.0, 1.9)                                           # bar: ends sit off the ball centres (1.5 toward the cap at the arm: clear of that ball's neck; 3 behind the SmileUp ball: clear of the bar's edge), radius 1.9 (0.45 clear at the tightest pose)
def smile_drive_ops():
    """printed link: snap socket on the servo-arm ball (neck along the arm lobe) and on the SmileUp ball (neck up the bar, in its plane), round bar between"""
    a, b = SL_K0, SL_P0; u = unit(sub(b, a))
    return [cyl(sub(a, mul(SL_KAX, SL_BAR[0])), sub(b, mul(SM_NRM, SL_BAR[1])), SL_BAR[2])] + socket_ops(a, SL_KAX, u) + socket_ops(b, SL_PAX, u)

def gum_arm_ops():
    S2 = GUM_S[1:]; t = (GUM_S[0] + HORN_T, GUM_S[0] + HORN_T + ARM_T)
    return [plate(YZ, t, seg_stadium(S2, HORN_R, GUM_B0, 3.1)), holes(YZ, _ho(t), horn_holes(S2, GUM_B0) + [GUM_B0 + (TAP,)])]   # v4k: tip r 3.1 (was 3.5): 0.87 -> 1.3 mm off the second jaw crank at gum 25

def face_solve(s):
    """nose + upper servo + jaw + gum servo -> smile-line + gum poses (left side)"""
    def ap(M, p): return add(mat_apply([r[:3] for r in M[:3]], p), (M[0][3], M[1][3], M[2][3]))
    ds = solve_slider('nose', s['nose'])[2]
    Mn = m_tr((0.0, ds * ND[0], ds * ND[1]))
    a = math.radians(s['smile']); T = rot2((UP_T0[0] - UP_S[1], UP_T0[1] - UP_S[2]), a); T = (UP_S[1] + T[0], UP_S[2] + T[1])
    Mj = jaw_M(s)
    Ma = m_mul(Mj, X(math.radians(s['gum']), GUM_S[1:]))
    b3 = ap(Ma, (GUM_S[0],) + GUM_B0); B = (b3[1], b3[2])
    E = circ_int(B, GUM_C, T, GUM_U, GUM_E0)
    if E is None: return None
    N1, N2 = (SM_N1[0] + ds, SM_N1[1]), (SM_N2[0] + ds, SM_N2[1])
    Kp = rot2((SL_K0[1] - UP_S[1], SL_K0[2] - UP_S[2]), a); K = (SL_K0[0], UP_S[1] + Kp[0], UP_S[2] + Kp[1]); ka, kc, kt = _tq(K); r2 = SL_L ** 2 - (kt - SL_T) ** 2
    if r2 <= 0: return None
    G = circ_int(N1, d2(SM_N1, SM_LG), (ka, kc), math.sqrt(r2), (SM_LG[0] + ds, SM_LG[1]))
    if G is None: return None
    th = ang2(G, N1) - ang2(SM_LG, SM_N1); B1 = rot2((SM_B1[0] - SM_N1[0], SM_B1[1] - SM_N1[1]), th); B1 = (N1[0] + B1[0], N1[1] + B1[1])
    B2 = circ_int(N2, SM_L2, B1, SM_LC, SM_B2)
    if B2 is None: return None
    M = {'SmileUp': sm_planar(SM_N1, SM_B1, N1, B1), 'SmileLow': sm_planar(SM_N2, SM_B2, N2, B2),
         'SmileLink': sm_planar(SM_B1, SM_B2, B1, B2), 'SmileArm': X(a, UP_S[1:]),
         'SmileDrive': m_align(SL_K0, SL_P0, K, add(sm3(*G), mul(SM_NRM, SL_T))),
         'GumArm': Ma, 'Gum': planar(GUM_B0, GUM_E0, B, E), 'GumUpper': planar(UP_T0, GUM_E0, T, E)}
    H, K = nose_knee(ds)
    if K is None: return None
    M['NoseBridge'] = planar(NK_H0, NK_K0, H, K); M['NoseTip'] = planar(NK_F, NK_K0, NK_F, K)
    return M

_tc = (NK_K0[0] + NK_DROP[0], NK_K0[1] + NK_DROP[1])
NK_TIP_FRONT = (_tc[0] + 0.7071 * (NK_OFF + FACE_NODE['t']), _tc[1] - 0.7071 * (NK_OFF + FACE_NODE['t']))   # tip node front (y, z), node faces 45 deg down
def nose_tip_ops():
    """lower nose piece, a small L: knee pin (top), front face dropping below it, back to the fixed pin; face node in front"""
    C = (NK_K0[0] + NK_DROP[0], NK_K0[1] + NK_DROP[1])
    return [plate(YZ, (-3.0, 3.0), seg_stadium(NK_K0, NK_R, C, NK_R)), plate(YZ, (-3.0, 3.0), seg_stadium(C, NK_R, NK_F, NK_R)),
            plate(YZ, (-3.0, 3.0), seg_stadium(C, NK_R - 0.3, NK_TIP_ARM, NK_R - 0.3)),                     # v4g: forward arm in the link's own plane out to the (deeper) nose-tip plate: no stand-off post
            holes(YZ, (-3.1, 3.1), [NK_K0 + (TAP,), NK_F + (BUSH,)])] + _fwd_node((C[0] + 3.0, C[1] + 3.0), C, NK_TIP_OFF, 3.5, [(-3.0, 3.0)], f=1.0)   # v3y: node faces 45 deg down-forward (reference)   # node centred on the drop corner: 1.7 wall to the knee pin

def nose_bridge_ops():
    """upper nose plate: long cheeks straddling the bar knuckle and the tip, joined by the front face-plate node"""
    o = [plate(YZ, xs, seg_stadium(NK_H0, NK_R, NK_K0, NK_R)) for xs in ((3.6, 6.1), (-6.1, -3.6))]   # v4c: 2.5 cheeks (side of the nasal bridge)                  # 3.0 cheeks
    return o + _fwd_node(NK_H0, NK_K0, 0.0, 4.5, [(3.6, 6.1), (-6.1, -3.6)], f=0.6) + \
           [holes(YZ, (-6.7, 6.7), [NK_H0 + (BUSH,), NK_K0 + (BUSH,)])]

def nose_bar_ops():
    """front strip of the nose slider: bridge node, cross arms with the smile pivots, knuckle for the tip hinge"""
    c = SL_S0S['nose']
    prof = [(3.0, c + 4.0), (3.5, NB_BRIDGE_S + 6.0), (3.0, -67.0)]
    pl = [(x, -sv) for x, sv in prof] + [(-x, -sv) for x, sv in reversed(prof)]
    o = [plate(FHN_NF, (4.9, 8.0), seg_poly(pl)),
         plate(YZ, (-3.0, 3.0), seg_circle(NK_H0, NK_R)),   # v3z: knuckle boss on the bar
         holes(YZ, (-3.55, 3.55), [NK_H0 + (TAP,)])]        # through the full bar width (3.1-3.5 at the pin)
    fr = FHN_NF; Na = cross(fr['u'], fr['v'])
    def ab(X): d = sub(X, fr['o']); return (dot(d, fr['u']), dot(d, fr['v']))      # point -> arm sketch coords
    for k, (x, sp) in SM_PIVOTS.items():                 # cross arm with a pad at each end; pin boss = angled stand-off behind it
        P3 = sm3(*SM_BARS[k][0])
        ta = (6.5 - DFH - SM_DB, 9.0 - DFH - SM_DB) if k == 'SmileLow' else (4.9 - DFH - SM_DB, 8.0 - DFH - SM_DB)   # v4: arms stay at the unmoved smile pivots, web back to the bar                # lower arm stands proud: the tip lever turns under it
        t0 = 3.0 if k == 'SmileLow' else 0.1                             # lower boss clears the tip lever
        tq = dot(sub(P3, fr['o']), Na); c = dot(SM_NRM, Na)               # pin axis is 30 deg off the arm normal
        Lf = (ta[1] + 1.5 - tq) / c                                       # boss runs out through the front face: trimmed flush below
        back, front = ab(add(P3, mul(SM_NRM, (ta[0] - tq) / c))), ab(add(P3, mul(SM_NRM, (ta[1] - tq) / c)))
        ra = 4.2 if k == 'SmileLow' else 4.9                              # v4k: upper arm wide (closes the 0.24 mm slit between the two arms), lower slim (0.7 mm over the nose tip at nose -12)
        o += [plate(FHN_NF, ta, seg_stadium((-front[0], front[1]), ra, (front[0], front[1]), ra))]   # one outline: arm + end pads (covers the boss where it crosses)
        for sx in (1, -1):
            Q = (sx * P3[0], P3[1], P3[2]); nrm = SM_NRM if sx > 0 else (-SM_NRM[0], SM_NRM[1], SM_NRM[2])
            o += [cyl(add(Q, mul(nrm, t0)), add(Q, mul(nrm, Lf)), 3.75)]
            o += [plate(FHN_NF, (ta[1], ta[1] + 4.0), seg_circle((sx * front[0], front[1]), 6.0), cut=True)]   # flush with the arm's front
    # (bar bridge node removed: the NoseBridge plate hinges here and carries the bridge face node)
    ch = dict(o=(15.0, 21.2, -30.0), u=(0.0, 0.0, 1.0), v=(0.640, -0.768, 0.0))      # v4c: arm ends chamfered along the cheek beside
    cut = plate(ch, (0.0, 15.0), seg_rect(-18.0, 18.0, -15.0, 15.0), cut=True)       # the nose (skin recedes 1.2 per unit outboard)
    o += [cut, mirror_op(cut)]
    o += [holes(SM_F, (-0.3, 4.5), [N + (TAP,) for N, _ in SM_BARS.values()]),         # pins end inside the chamfer (4.8 glued)
          mirror_op(holes(SM_F, (-0.3, 4.5), [N + (TAP,) for N, _ in SM_BARS.values()]))]
    return o

def slider_arm_ops(name):
    fr, t, S2 = arm_frame(name)
    tip = slg(name)[1]
    return [plate(fr, t, seg_stadium(S2, HORN_R, tip, 3.5)), holes(fr, t, horn_holes(S2, tip) + [tip + (TAP,)])]

def slider_link_ops(name):
    xs = X_LINK[name]
    _, tip, pin = slg(name)
    return [plate(YZ, xs, seg_stadium(tip, 3.5, pin, 3.5)), holes(YZ, xs, [tip + (BUSH,), pin + (TAP,)])]

# ---------------- cortex: removable skull-shaped frame of hex tubes + hex hubs, open back for the electronics deck
CAGE_AF, HUB_AF, HUB_T = 8.0, 16.0, 10.0
CAGE_CTR = (0.0, -60.0, 10.0)
# human head outline: flat-ish crown, temples pulled in, near-vertical sides just outside the face mechanisms, narrowing to the jaw
# snug: ~10 mm off the parts it frames; ties into the forehead roof, the eye frame (cheekbone), spine and neck block
EAR_HUB = (59.0, -61.0, -55.0)          # v4i: ear hub: 18 mm behind the ear plate's centre, one 66 mm bar from S5 (bars from Z1 / L1 crossed the lid servo / the base) (the ear had only 28 mm stand-offs from the base)
CAGE_N = dict(A1=(38.0, -40.0, 96.0),   # v4: front/top nodes pulled inside the target skull (was A1 54,-10,96 S1 76,-36,86 Z1 76,-34,6)
              A2=(42.0, -114.0, 88.0), T0=(0.0, -58.0, 100.0), S1=(63.8, -60.9, 74.6),      # v4i: S1 S2 S3 O1 pulled 1.4-3.2 mm toward the centre: every hub now sits >= 16 mm
              S2=(71.6, -89.0, 39.8), S3=(49.4, -137.0, 55.7), O1=(35.1, -145.7, 12.5), Z1=(68.0, -46.0, 6.0),   # under the fitted skull surface (3 mm shell + 1.5 air + hub corner), so the skull keeps the mask's size
              S5=(72.0, -92.0, -14.0), L1=(44.0, -126.0, -40.0), E1=EAR_HUB)
CAGE_E = [('S5', 'E1'), ('A1', 'T0'), ('A2', 'T0'), ('A1', 'A2'), ('A1', 'S1'), ('A2', 'S3'), ('A2', 'S2'), ('S1', 'S2'), ('S1', 'Z1'),
          ('Z1', 'S2'), ('Z1', 'S5'), ('S2', 'S3'), ('S2', 'S5'), ('S5', 'L1'), ('S3', 'O1'), ('O1', 'L1'), ('S2', 'O1'),
          ('A1', "A1'"), ('L1', "L1'")]
BOSS_AF = 11.0                          # v4l: leg boss on a tab (was the 16 mm hub hex, centred ON the screw)
def cage_tabs():
    """(face frame, t range, outline, holes (a, b), legs [(node, leg end)])
    v4l (void_check): every leg lands in a boss BESIDE the screw, >= 4 mm clear of its head; before, the legs / bosses stood on the screw holes
    (cheekbone, lower back, front roof), the front roof tab sat over the arm slot and the rear one behind the roof edge (nothing to screw into)"""
    W, yb = FH_W, SPINE['y'][0]; xs = EX + SIDE_BAR[1]
    return [('L', XY, (ROOF_Z[1], ROOF_Z[1] + 4.0), seg_rect(18.0, 32.0, -40.5, -16.0), [(25.0, -22.0)], [('A1', (25.0, -33.0, ROOF_Z[1] + 8.0))]),   # roof: inboard of the arm slot, on solid roof
            ('L', YZ, (xs, xs + 4.0), seg_rect(-35.0, -24.0, -5.0, 18.0), [(-30.0, 0.0)],      # cheekbone: eye frame (boss straight above the screw: the eye frame's gusset is behind the tab, the cheek plate in front; rear edge -35: at -36 the sharp corner met the gusset fillet)
             [('Z1', (xs + 8.0, -29.5, 11.0))]),
            ('C', XZ, (yb - 4.0, yb), seg_rect(-6.0, 46.0, -26.0, 26.0), [(z, x) for z in (0.0, 40.0) for x in (-20.0, 20.0)],
             [('O1', (20.0, yb - 8.0, 20.0))]),
            ('C', XZ, (yb - 4.0, yb), seg_rect(-74.0, -47.0, -18.0, 18.0), [(-66.0, x) for x in (-12.0, 12.0)],
             [('L1', (12.0, yb - 8.0, -55.0))])]
CAGE_ROOF_SCREWS = [(sx * 25.0, -22.0) for sx in (1.0, -1.0)]            # Forehead roof inserts under the roof tabs

def cage_ops():
    N = dict(CAGE_N); N.update({k + "'": mir(v) for k, v in CAGE_N.items()})
    left, centre = [], []
    def put(lst_l, op):
        lst_l.append(op)
    for a, b in CAGE_E:
        (centre if b.endswith("'") else left).append(hexbar(N[a], N[b], CAGE_AF))
    inc = {k: [] for k in N}
    for a, b in CAGE_E:
        inc[a].append(unit(sub(N[b], N[a]))); inc[b].append(unit(sub(N[a], N[b])))
    for k, p in CAGE_N.items():
        out = unit(sub(p, CAGE_CTR)); n = (0.0, 0.0, 0.0)
        for i in range(len(inc[k])):                                   # hub axis = normal of the plane its bars lie in
            for j in range(i + 1, len(inc[k])):
                c = cross(inc[k][i], inc[k][j])
                if norm(c) > 0.2: n = add(n, mul(c, 1.0 if dot(c, out) > 0 else -1.0))
        n = unit(n) if norm(n) > 1e-6 else out
        fr = perp_frame(sub(p, mul(n, HUB_T / 2)), n)
        (centre if abs(p[0]) < 1e-6 else left).extend(
            [plate(fr, (0.0, HUB_T), seg_hex((0, 0), HUB_AF / math.sqrt(3), 0.0)), holes(fr, (-0.1, HUB_T + 0.1), [(0.0, 0.0, hwu(3.0))])])
    for side, fr, t, outline, hs, legs in cage_tabs():
        lst = left if side == 'L' else centre
        lst += [plate(fr, t, outline), holes(fr, (t[0] - 0.1, t[1] + 0.1), [(a, b, HW.M3_CLR) for a, b in hs])]
        k = {id(YZ): 0, id(XZ): 1, id(XY): 2}[id(fr)]
        for nd, end in legs:                                           # leg lands in a hex boss on the tab's outer face
            left.append(hexbar(N[nd], end, CAGE_AF))
            tb = (t[0] - 8.0, t[0]) if k == 1 else (t[1], t[1] + 8.0)
            ab = (end[1], end[2]) if k == 0 else (end[2], end[0]) if k == 1 else (end[0], end[1])
            left += [plate(fr, tb, seg_hex(ab, BOSS_AF / math.sqrt(3), 30.0 if k == 0 else 0.0))]   # cheekbone boss: flats across the 12 mm tab
    ops = centre + left + [mirror_op(o) for o in left]
    return [o for o in ops if o['op'] != 'holes'] + [o for o in ops if o['op'] == 'holes']     # v4l: every bore drilled last (bars added after a hub / tab hole had filled it again)

def yoke_ops():
    y0 = (EX, 0)
    return [plate(XY, (2.25, 4.0), seg_stadium((EX - 5.5, 0), 3.5, (EX + 5.5, 0), 3.5)),          # v4 R15 eye: ends at the tilt plates (+-9)
            plate(XY, (2.25, 4.0), seg_stadium((EX, 0), 4.5, (EX, -PAN_LEVER), 2.8)),          # pan lever (narrow: exits the eye's rear cone)
            plate(XY, (-4.0, -2.25), seg_stadium((EX - 5.5, 0), 3.5, (EX + 5.5, 0), 3.5)),
            plate(YZ, (EX + 6.5, EX + 9.0), seg_rect(-3.5, 3.5, -4.0, 4.0)),
            plate(YZ, (EX - 9.0, EX - 6.5), seg_rect(-3.5, 3.5, -4.0, 4.0)),
            tag(holes(XY, (-3.4, 4.1), [(EX, 0, BUSH)]), 'captive'),                         # 0.6 floor: the pan pin can't drop out
            holes(XY, (2, 4.1), [(EX, -PAN_LEVER, BUSH)]),
            tag(holes(YZ, (EX + 6.4, EX + 9.1), [(0, 0, BUSH)]), 'tilt'), tag(holes(YZ, (EX - 9.1, EX - 6.4), [(0, 0, BUSH)]), 'tilt')]   # yoke turns on the eye's pins

# eyeball in two pieces so it can be built round the gimbal: the REAR RING (tilt-pin bosses, tilt ball) slides over the
# yoke from the front, the tilt pins go in from outside (bench, no frame yet); the unit slides back onto the EyeFrame tongue and
# the pan pin drops in through a 2.6 hole at the ring's top pole; the FRONT CAP (pupil) presses on with 2 glued dowels.
EYE_SPLIT = 3.5                                   # split plane y (in front of the tilt axis; the ring's bosses stop at y +-3)
EYE_DOWELS = [(7.33, EX + 8.73), (-7.33, EX - 8.73)]   # v4: dowels sit in the 2.9 shell wall (r 13.6), no pads   # (z, x) on the split face: diagonal, clear of the top access hole and the yoke's tilt swing
def _cap_boss(y0, y1): return [cyl((x, y0, z), (x, y1, z), 1.4) for z, x in EYE_DOWELS]   # v4c: r1.4 pads inside the 1.6 shell (dowel r 11.4, 40 deg: clear of the yoke's tilt plates at 20 deg tilt)
def eye_ops():
    return [dict(op='sphere', c=E, r=EYE_R), dict(op='cavity', c=E, r=CAV_R),
            dict(op='cone', c=E, d=(0.0, -1.0, 0.0), h=EYE_R + 4, half=CONE_HALF),
            plate(XZ, (EYE_SPLIT, EYE_R + 2.0), seg_circle((0.0, EX), EYE_R + 2.0), cut=True),          # front cap is its own part
            plate(XY, (-EYE_R - 1.0, -6.0), seg_poly([(EX - 4.0, -0.7), (EX + 5.4, -0.7), (EX + 9.4, -11.0), (EX + 9.4, -15.0), (EX - 7.3, -15.0), (EX - 7.3, -11.0)]), cut=True),   # rod slot in the ring's floor: the tilt rod sweeps here (pan +-25 x tilt +-20, 0.6 clear); it used to cut through the shell edge
            *ball_ops(TILT_LUGB, (0.0, 0.0, -1.0), (EX, 0.0, -CAV_R - 0.5)),                             # tilt ball: neck down into the shell (added after the slot: the neck stays whole)
            *_cap_boss(EYE_SPLIT - 4.5, EYE_SPLIT + 0.0),
            plate(YZ, (EX + 9.5, EX + CAV_R + 0.5), seg_circle((0.0, 0.0), 3.0)),                     # tilt-pin bosses inside the shell
            plate(YZ, (EX - CAV_R - 0.5, EX - 9.5), seg_circle((0.0, 0.0), 3.0)),                     # (0.5 from the yoke plates)
            tag(holes(YZ, (EX + 9.4, EX + EYE_R + 0.5), [(0, 0, TAP)]), 'tilt'), tag(holes(YZ, (EX - EYE_R - 0.5, EX - 9.4), [(0, 0, TAP)]), 'tilt'),
            tag(holes(XZ, (EYE_SPLIT - 4.0, EYE_SPLIT + 0.1), [(a, b, TAP) for a, b in EYE_DOWELS]), 'cap'),
            dict(holes(XY, (CAV_R - 1.0, EYE_R + 1.0), [(EX, 0, hwu(2.6))]), k='access')]          # top pole: pan pin is pushed down through here (under the upper lid)

def eye_cap_ops():
    return [dict(op='sphere', c=E, r=EYE_R), dict(op='cavity', c=E, r=CAV_R),
            plate(XZ, (-EYE_R - 2.0, EYE_SPLIT), seg_circle((0.0, EX), EYE_R + 2.0), cut=True),
            *_cap_boss(EYE_SPLIT, EYE_SPLIT + 1.5),
            tag(holes(XZ, (EYE_SPLIT - 0.1, EYE_SPLIT + 1.8), [(a, b, TAP) for a, b in EYE_DOWELS]), 'cap'),
            plate(XZ, (EYE_R - 1.2, EYE_R + 1.0), seg_circle((0.0, EX), L.IRIS_R / 2), cut=True)]      # pupil recess

def lid_ops(which):
    UL = which == 'UL'
    r0, r1 = UL_R if UL else LL_R; th0, th1 = UL_OPEN if UL else LL_OPEN
    xe = X_UL_EAR if UL else X_LL_EAR
    o = [dict(op='band', c=E, r0=r0, r1=r1, th0=th0, th1=th1)]
    o += [plate(YZ, xs, seg_rect(-40.0, 40.0, -40.0, 40.0), cut=True) for xs in ((EX + xe[1], EX + 30.0), (EX - 30.0, EX - xe[1]))]   # v4b: band ends at its ears (no pole caps past them)
    re = 3.0 if UL else 3.3                                                # v4b: small ears (outer eye corner)
    if not UL: o += [plate(YZ, xs, seg_circle((0, 0), 3.8), cut=True) for xs in ((EX + 15.0, EX + xe[0]), (EX - xe[0], EX - 15.0))]   # v4k: band relieved round its pole inboard of the ear: the upper lid's ear turns there (was 0.34 mm from the band, now the 0.48 between the ears)
    for xs in ((EX + xe[0], EX + xe[1]), (EX - xe[1], EX - xe[0])):
        o.append(plate(YZ, xs, seg_circle((0, 0), re)))                      # ear disc: merges with the band near its pole
    P0 = lid_geom(which)[2]; xi = (EX - xe[1], EX - xe[0])
    xr = X_UL_ROD if UL else X_LL_ROD; xg = (xi[0] - 0.1, max(xi[1], EX - xr[1] - 0.5) + 0.1)
    o += [plate(YZ, xi, seg_stadium((0, 0), re, P0, LID_LEV_HW)),           # drive lever on the inner ear
          holes(YZ, xg, [(P0[0], P0[1], TAP)]),
          holes(YZ, (EX - xe[1] - (0.1 if UL else 0.5), EX - xe[0] + 0.1), [(0, 0, BUSH)]),          # inner ends flush: the lid pins stop short of the eye
          holes(YZ, (EX + xe[0] - 0.1, EX + xe[1] + (0.1 if UL else 0.5)), [(0, 0, BUSH)])]
    if xg[1] > xi[1] + 0.2: o.insert(-3, plate(YZ, (xi[1] - 0.2, xg[1] - 0.1), seg_circle(P0, 3.0 if UL else LID_PIN_R)))   # spacer to the rod (0.5 gap)
    if UL:                                          # spot faces: the shell stands 0.7 proud of the ear near the pole -> cut it flat
        o += [plate(YZ, (EX + xe[1], EX + xe[1] + 2.0), seg_circle((0, 0), re + 0.3), cut=True),   # so each ear seats flat
              plate(YZ, (EX - xe[1] - 2.0, EX - xe[1]), seg_circle((0, 0), re + 0.3), cut=True)]    # on the lower lid's ear
    return o

def lid_rod_ops(which):
    O2, T0, P0, Lr = lid_geom(which); xr = X_UL_ROD if which == 'UL' else X_LL_ROD
    xs = (EX - xr[1], EX - xr[0])
    return [plate(YZ, xs, seg_stadium(P0, LID_ROD_HW, T0, LID_ROD_HW)),
            holes(YZ, (xs[0] - 0.1, xs[1] + 0.1), [(P0[0], P0[1], BUSH), (T0[0], T0[1], BUSH)])]

def lid_arm_ops():
    """two-pin horn arm: one lobe per lid; the UL pin carries a spacer through the LL rod's layer"""
    fr, t, S2 = arm_frame('lid_up'); TU, TL = lid_geom('UL')[1], lid_geom('LL')[1]; xs = (EX - X_UL_ROD[0] + 0.4, t[0] + 0.1)
    return [plate(fr, t, seg_stadium(S2, HORN_R, TU, LID_LEV_HW)), plate(fr, t, seg_stadium(S2, HORN_R, TL, LID_LEV_HW)),
            plate(YZ, xs, seg_circle(TU, LID_PIN_R)),
            holes(fr, t, horn_holes(S2, TU) + [(TL[0], TL[1], TAP)]), holes(YZ, (xs[0] - 0.1, t[1] + 0.1), [(TU[0], TU[1], TAP)])]

def direct_arm_ops(name):
    fr, t, S2 = arm_frame(name); A = ANCHORS[name]
    k = max(range(3), key=lambda i: abs(SERVOS[name][1][i])); s = 1 if SERVOS[name][1][k] > 0 else -1
    post = (t[0] - 4.0, t[1]) if (s > 0) == (name != 'cheek') else (t[0], t[1] + 4.0)
    if name == 'cheek': post = (t[0] - 6.0, t[1])
    if name in ('lip_low', 'lip_up'): post = (t[0], t[1] + 6.0)
    return [plate(fr, t, seg_stadium(S2, HORN_R, A, 4.0)), plate(fr, post, seg_hex(A, 4.0)),
            holes(fr, (min(t[0], post[0]) - 0.1, max(t[1], post[1]) + 0.1), horn_holes(S2, A) + [(A[0], A[1], TAP)])]

def pan_arm_ops():
    PP = (0.0, PAN_S[1] - PAN_LEVER)                      # v4: servo 4 back; same crank as the yokes (parallelogram holds)
    return [plate(XY, PAN_ARM_Z, seg_stadium(PAN_S[:2], HORN_R, PP, 3.5)),
            holes(XY, PAN_ARM_Z, horn_holes(PAN_S[:2], PP) + [PP + (BUSH,)])]

def tie_bar_ops():
    PP = (0.0, PAN_S[1] - PAN_LEVER)
    return [plate(XY, TIE_Z, seg_stadium((-EX, -PAN_LEVER), 3.5, (EX, -PAN_LEVER), 3.5)), plate(XY, TIE_Z, seg_stadium((0.0, -PAN_LEVER), 3.5, PP, 3.5))] + \
           [plate(XY, (4.5, TIE_Z[0] + 0.2), seg_circle((sx * EX, -PAN_LEVER), 3.0)) for sx in (1, -1)] + \
           [holes(XY, (4.4, TIE_Z[1] + 0.1), [(-EX, -PAN_LEVER, TAP), (EX, -PAN_LEVER, TAP)]), holes(XY, _ho(TIE_Z), [PP + (TAP,)])]

def tilt_crank_ops():
    fr, t, S2 = arm_frame('eye_tilt')
    return [plate(fr, t, seg_stadium(S2, HORN_R, TILT_T0, 4.0)),
            cyl((-(EX + 1.0), TILT_T0[0], TILT_T0[1]), (EX + 1.0, TILT_T0[0], TILT_T0[1]), CROSSBAR_R),
            holes(fr, t, horn_holes(S2, TILT_T0))] + ball_ops(TILT_A0, (-1.0, 0.0, 0.0), (EX + 0.5,) + TILT_T0) + \
           [mirror_op(o) for o in ball_ops(TILT_A0, (-1.0, 0.0, 0.0), (EX + 0.5,) + TILT_T0)]

TILT_BAR_UP = 1.0                                                  # the bar meets the eye-end socket 1 above the ball centre: at full tilt it ran into the ball's neck
def tilt_rod_ops():
    """printed link: snap socket on the crank ball (neck -x) and on the eye's pan-axis ball (neck -z), through the rear cone"""
    a, b = TILT_A0, TILT_LUGB; u = unit(sub(b, a))
    return [cyl(a, add(b, (0.0, 0.0, TILT_BAR_UP)), 2.2)] + socket_ops(a, (-1.0, 0.0, 0.0), u) + socket_ops(b, (0.0, 0.0, -1.0), u, r=4.05)

def coupon_ops():
    """fit coupon (print FIRST, flat, profile A): hole ladders in 0.05 steps round every bore size of the build, insert holes,
    an MG90S window and a DS3225 (25 kg jaw servo) window. Ladders run small -> large from the notched corner (x = 0, y = 0).
    Row 1 (y 5):  1.80 .. 2.50  -> Ø2 dowel: glue bore (PIN_FIX) = snug push, running bore (PIN_RUN) = turns freely
    Row 2 (y 13): 2.80 .. 3.50  -> Ø3 rod: press seat (ROD_PRESS) and carriage bore (ROD_SLIDE)
    Row 3 (y 22): M3 insert 3.9 .. 4.3 | M3 clearance 3.4 | horn-screw driver 4.5 | servo pilots 1.5 / 1.7 / 1.8
    Row 2 also sizes the 3 mm jaw dowels (PIN3_FIX glue / PIN3_RUN running).
    Far strip (4.8 thick = the jaw wall): F693ZZ bearing bores 7.90 .. 8.15 in 0.05 steps -> BRG_OD = firm thumb press, flange seats flat"""
    k, B = MICRO_MM, BIG_MM; W = 80.0; y1 = 30.0; y2 = y1 + 26.0    # REAL mm: the coupon is built unscaled
    o = [plate(XY, (0.0, 5.0), seg_rect(0.0, W, 0.0, y1)),                                          # ladders, 5 thick
         plate(XY, (0.0, 3.0), seg_rect(0.0, W, y1, y2)),                                           # MG90S window, 3 thick
         plate(XY, (0.0, 5.0), seg_rect(0.0, W, y2, y2 + 26.0)),                                    # DS3225 window, 5 thick
         plate(XY, (-0.1, 5.1), seg_rect(-0.1, 2.5, -0.1, 2.5), cut=True),                          # orientation notch
         plate(XY, (-0.1, 3.1), seg_rect(W / 2 - k['L'] / 2 - 0.3, W / 2 + k['L'] / 2 + 0.3, y1 + 13.0 - k['W'] / 2 - 0.3, y1 + 13.0 + k['W'] / 2 + 0.3), cut=True),
         plate(XY, (-0.1, 5.1), seg_rect(W / 2 - B['L'] / 2 - 0.3, W / 2 + B['L'] / 2 + 0.3, y2 + 13.0 - B['W'] / 2 - 0.3, y2 + 13.0 + B['W'] / 2 + 0.3), cut=True),
         holes(XY, (-0.1, 3.1), [(W / 2 + sx * (k['ear_span'] / 2 - (k['ear_span'] - k['L']) / 4), y1 + 13.0, 1.7) for sx in (-1, 1)])]
    for xa in (W / 2 - B['hole_span'] / 2, W / 2 + B['hole_span'] / 2):                              # DS3225 ear holes 49.5 x 10
        for i, dy in enumerate((-5.0, 5.0)): o += [holes(XY, (-0.1, 5.1), [(xa, y2 + 13.0 + dy, (3.9, 4.0, 4.1, 4.2)[i + 2 * (xa > W / 2)])])]   # heat-set insert bores (v4m: jaw servos on inserts)
    lad = lambda a: [round(a + 0.05 * i, 2) for i in range(15)]
    y3 = y2 + 26.0
    o += [plate(XY, (0.0, 4.8), seg_rect(0.0, W, y3, y3 + 14.0)), holes(XY, (-0.1, 4.9), [(10.0 + 12.0 * i, y3 + 7.0, round(7.90 + 0.05 * i, 2)) for i in range(6)])]
    o += [holes(XY, (-0.1, 5.1), [(5.0 + 5.0 * i, 5.0, d) for i, d in enumerate(lad(1.80))]),
          holes(XY, (-0.1, 5.1), [(5.0 + 5.0 * i, 13.0, d) for i, d in enumerate(lad(2.80))]),
          holes(XY, (-0.1, 5.1), [(6.0 + 8.0 * i, 22.5, d) for i, d in enumerate((3.9, 4.0, 4.1, 4.2, 4.3, 3.4, 4.5, 1.5, 1.7, 1.8))])]
    return o

def _parts_model():
    out = [P('Core', core_ops(), 'C', 'ground', (200, 200, 200)), P('Base', base_ops(), 'C', 'ground', (170, 170, 175)),
           P('Forehead', forehead_ops() + [q for x, y in ROOF_BOLTS for q in HW.bolt((x, y, ROOF_Z[1]), (0.0, 0.0, 1.0), ROOF_Z[1] - ROOF_Z[0], cb=False)], 'C', 'ground', (185, 185, 190)), P('Cheek', cheek_ops(), 'L', 'ground', (215, 205, 190)), P('EyeFrame', eyeframe_ops(), 'L', 'ground', (205, 200, 195)), P('Cortex', cage_ops(), 'C', 'cortex', (150, 150, 155)), P('GuideRods', guide_rod_ops(), 'C', 'ground', (200, 160, 60))]
    for n in SERVOS:
        out.append(P(f'Servo_{n}', servo_ops(n), 'C' if n in CENTRAL else 'L', 'jaw' if SERVOS[n][3] == 'jaw' else 'ground', (40, 60, 210)))
    out += [P('Yoke', yoke_ops()), P('Eye', eye_ops(), color=(245, 245, 240)), P('EyeCap', eye_cap_ops(), color=(250, 250, 248)),
            P('PanArm', pan_arm_ops(), 'C'), P('TieBar', tie_bar_ops(), 'C'),
            P('TiltCrank', tilt_crank_ops(), 'C'), P('TiltRod', tilt_rod_ops(), color=(90, 90, 90)),
            P('LidUp', lid_ops('UL'), color=(230, 200, 170)), P('LidLow', lid_ops('LL'), color=(230, 200, 170)),
            P('LidUpRod', lid_rod_ops('UL')), P('LidLowRod', lid_rod_ops('LL')),
            P('LidUpArm', lid_arm_ops())]
    for c, C in CHAINS.items():
        out += [P(C['name'] + 'Arm', chain_arm_ops(c), C['side']), P(C['name'] + 'Rod', chain_rod_ops(c), C['side']),
                P(C['name'] + 'Lever', chain_lever_ops(c), C['side'], color=(235, 235, 230))]
    out += [P('Jaw', jaw_ops(), 'C', 'jaw', (230, 225, 210)),
            P('JawCrank', jaw_crank_ops(), 'C', color=(230, 225, 210)), P('JawLink', jaw_link_ops(), 'C'),
            P('JawCrank2', jaw_crank_ops(True), 'C', color=(230, 225, 210)), P('JawLink2', jaw_link_ops(True), 'C')]
    out += [P('SmileUp', smile_ops('SmileUp')), P('SmileLow', smile_ops('SmileLow')),
            P('Gum', gum_ops(), color=(235, 235, 230)), P('GumUpper', gum_upper_ops(), color=(235, 235, 230)), P('GumArm', gum_arm_ops()), P('SmileDrive', smile_drive_ops(), color=(70, 70, 75))]
    for n, nm in (('brow', 'Brow'), ('brow_c', 'BrowC'), ('nose', 'Nose')):
        sd = 'C' if n in CENTRAL else 'L'
        out += [P(nm + 'Arm', slider_arm_ops(n), sd), P(nm + 'Link', slider_link_ops(n), sd),
                P(nm + 'Slider', slider_ops(n), sd, color=(235, 235, 230))]
    out += [P('Eyebrow', eyebrow_ops(), color=(235, 235, 230)), P('EyebrowArm', eyebrow_arm_ops())]
    out += [P('SmileLink', smile_link_ops()), P('SmileArm', smile_arm_ops()),
            P('NoseTip', nose_tip_ops(), 'C', color=(235, 235, 230)), P('NoseBridge', nose_bridge_ops(), 'C', color=(235, 235, 230))]
    return out

def scale_op(o, s=None):
    """model -> mm: every length x s (angles untouched)"""
    s = SC if s is None else s; q = dict(o); P3 = lambda p: tuple(x * s for x in p)
    for k in ('o', 'p', 'q', 'c'):
        if k in q: q[k] = P3(q[k])
    for k in ('r', 'h', 'w', 'th', 'r0', 'r1'):
        if k in q: q[k] = q[k] * s
    if 't' in q: q['t'] = tuple(x * s for x in q['t'])
    if q['op'] == 'plate':
        q['outline'] = [('C', P3(g[1]), g[2] * s) if g[0] == 'C' else (g[0],) + tuple(P3(p) for p in g[1:]) for g in q['outline']]
    elif q['op'] == 'holes': q['pts'] = [(a * s, b * s, d * s) for a, b, d in q['pts']]
    elif q['op'] == 'sweep': q['pts'] = [P3(p) for p in q['pts']]
    return q

# ---- mask seat (v4f): face nodes relocated under the mask plates. node_moves.py is generated by blender/gen_assign.py from the
# approved mask (mm; sided parts: the _L node). Each moved node is the standard face_node at its new place on a strut from the old seat.
def _node_moves():
    # read the FILE every time: a plain `from node_moves import MOVES` is cached by a long-lived interpreter (Fusion kept building
    # with the moves from its first import, or none at all: nodes off their plates, Cheek / NoseBridge in two pieces)
    f = os.path.join(_HERE, 'node_moves.py')
    if not os.path.exists(f): return []
    sp = importlib.util.spec_from_file_location('node_moves_fresh', f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.MOVES
MOVES = _node_moves()
NODE_RAW = [False]; NODE_POST_AF = 7.0        # stand-off post: a hex column from the part to its node (reads as one boss, prints without support along its axis)
try: STATIC_NODES = json.load(open(os.path.join(_HERE, 'out', 'gen', 'static_nodes.json')))
except Exception: STATIC_NODES = []
def _moved_ops(p):
    """face nodes moved under their plates + the fixed-frame nodes for the static plates (blender/gen_assign.py -> out/gen/static_nodes.json, mm)"""
    ops = _moved_ops0(p)
    if NODE_RAW[0]: return ops
    add_, late_ = [], []
    for m in STATIC_NODES:
        if m['part'] != p['name'] or m.get('ref'): continue
        n = unit(tuple(m['normal'])); back = sub(tuple(x / SC for x in m['new']), mul(n, FACE_NODE['t'])); a = tuple(x / SC for x in m['from'])
        fn_ = face_node(back, n); add_ += ([hexbar(a, add(back, mul(n, 1.0)), NODE_POST_AF)] if math.dist(a, back) > 1.0 else []) + [q for q in fn_ if not q.get('late')]; late_ += [q for q in fn_ if q.get('late')]
    if not add_: return ops
    k = next((i for i, o in enumerate(ops) if isinstance(o, dict) and o.get('late')), len(ops))                  # solids before the part's late cuts
    return ops[:k] + add_ + ops[k:] + late_
def _moved_ops0(p):
    mv = [m for m in MOVES if m['part'] == p['name']]
    if NODE_RAW[0] or not mv: return p['ops']
    ops, out, i = p['ops'], [], 0
    def seat(m, back_old, n_old):
        n = unit(tuple(m['normal'])); back = sub(tuple(x / SC for x in m['new']), mul(n, FACE_NODE['t'])); a = tuple(x / SC for x in m['from']) if m.get('from') else sub(back_old, mul(n_old, 1.5))
        posts = [a] + ([(-a[0], a[1], a[2])] if abs(back[0]) < 1e-6 and abs(a[0]) > 0.5 and p['side'] == 'C' else [])     # centre-line node of a symmetric part: a post from BOTH sides (NoseBridge's node used to tie its two cheeks; on one post the other cheek was a loose piece)
        return face_node(back, n) + ([hexbar(a_, add(back, mul(n, 1.0)), NODE_POST_AF) for a_ in posts] if math.dist(a, back) > 1.0 else [])
    late, drop = [], []
    for o in ops:                                   # P() sorts a node's late cuts to the end of the part: match them by the node frame
        if not (o.get('node') and o['op'] == 'plate'): continue
        w = cross(o['u'], o['v']); c = mul(add(o['o'], mul(w, o['t'][1])), SC); new = []
        for m in mv:
            if m.get('anchor') and math.dist(m['anchor'], c) < 0.1: new += seat(m, o['o'], w)
        hit = [m for m in mv if m.get('old') and math.dist(m['old'], c) < 0.1]
        if hit: new += seat(hit[0], o['o'], w); drop.append(o['o'])
        o['_new'] = [q for q in new if not q.get('late')]; late += [q for q in new if q.get('late')]
    for o in ops:
        new = o.pop('_new', None) if isinstance(o, dict) else None
        gone = any(o.get('o') == d and (o.get('node') or o.get('late')) for d in drop)
        if not gone: out.append(o)
        if new: out += new
    return out + late

def parts():
    """every part in mm: model geometry x SC (hardware numbers were divided by SC, so they come out real size)"""
    out = [dict(p, ops=[scale_op(o) for o in _moved_ops(p)]) for p in _parts_model()]
    pf = os.path.join(_HERE, 'out', 'pins.json')                      # modelled 2 mm dowels (written by drc.py in mm), ride with their glue part
    if os.path.exists(pf):
        for g, L_ in json.load(open(pf)).items():
            base = g[:-2] if g[-2:] in ('_L', '_R') else g
            out.append(P('HW_Pins_' + base, [cyl(tuple(e[0]), tuple(e[1]), 2.75 if e[3:] == ['washer'] else 1.5 if e[3:] == ['p3'] else HW.PIN_D * SC / 2) for e in L_], 'L' if g[-2:] == '_L' else 'C', color=(160, 160, 165)))   # pins + push-on washers (OD 5.5)
    return out

def servo_frame_mm(name):
    S, w, u, v = servo_frame(name); return tuple(x * SC for x in S), w, u, v

def _with_mirror(name, ops): return ops if name in CENTRAL else ops + [mirror_op(o) for o in ops]

# ---------------- lip chains
def chain_geom(c):
    C = CHAINS[c]; A0 = pol(C['S'], LIP_ARM, C['arm']); return C['S'], A0, C['P'], C['B']

def solve_chain(c, deg):
    S, A0, P, B0 = chain_geom(c); A = pol(S, LIP_ARM, CHAINS[c]['arm'] + deg)
    B = circ_int(P, d2(P, B0), A, d2(A0, B0), B0)
    return A, B, ang2(B, P) - ang2(B0, P)

def _cf(c):
    L = CHAINS[c]['L']; return dict(o=(0.0, L[1], L[2]), u=(0.0, 1.0, 0.0), v=(0.0, 0.0, 1.0))      # (a,b) = (f,h), t = x

def _ho(x): return (x[0] - 0.1, x[1] + 0.1)

def chain_arm_ops(c):
    fr = _cf(c); S, A0, _, _ = chain_geom(c); x = CHAINS[c]['X']['arm']
    xr = CHAINS[c]['X']['rod']
    return [plate(fr, x, seg_stadium(S, HORN_R, A0, 3.5)), plate(fr, (xr[1] + 0.5, x[0] + 0.2), seg_circle(A0, 3.0)),   # spacer to the rod (0.5 gap)
            holes(fr, (xr[1] + 0.4, x[1] + 0.1), horn_holes(S, A0)[:0] + [A0 + (TAP,)]), holes(fr, _ho(x), horn_holes(S, A0))]

def chain_rod_ops(c):
    fr = _cf(c); _, A0, _, B0 = chain_geom(c); x = CHAINS[c]['X']['rod']
    return [plate(fr, x, seg_stadium(A0, 3.0, B0, 3.0)), holes(fr, _ho(x), [A0 + (BUSH,), B0 + (BUSH,)])]

LIP_NODE_BACK = 2.0   # v4d: lip nodes sunk 2.0 into the lip bar (2.4 mm deeper): flat lip plates sit on the skin
LIP_NODE_N = {'lip_up': ((0.0, 0.85, 0.52), (0.5, 0.82, 0.3)), 'lip_c': ((0.0, 0.97, 0.26), (0.49, 0.86, 0.15))}   # skin normals at the lip nodes (skin.py, centre / side)
def chain_lever_ops(c):
    fr = _cf(c); _, _, P, B0 = chain_geom(c); C = CHAINS[c]; x = C['X']['lever']; L = C['L']
    o = [plate(fr, x, seg_stadium(P, 3.5, (0.0, 0.0), 3.5)), plate(fr, x, seg_stadium(P, 3.5, B0, 3.0))]
    zt = (L[2] - 2.0, L[2] + 2.0); xm = sum(x) / 2
    if c == 'lip_up':                                   # one curved upper lip, 3 hex nodes, driven at its middle
        pts = [(x_, y_ + L[1] - 36.0) for x_, y_ in ((-14.0, 32.5), (-7.0, 35.5), (0.0, 36.5), (7.0, 35.5), (14.0, 32.5))]   # v3x: rides with L
        o += bar([(x_, y_ - 1.5, L[2]) for x_, y_ in pts], 8.0, 4.0, (0.0, 1.0, 0.0), caps=(False, False))   # one lip bar as wide as its nodes
        o += [plate(XY, zt, seg_stadium((xm, L[1] - 3.0), 2.5, (xm, L[1]), 2.5))]
        nodes = [(x_, y_ + 0.5 - LIP_NODE_BACK) for x_, y_ in (pts[0], pts[2], pts[4])]
    elif c == 'lip_c':                                  # one curved lower lip, 3 hex nodes, driven at its middle
        pts = [(x_, y_ + L[1] - 35.0) for x_, y_ in ((-13.0, 31.5), (-6.5, 34.5), (0.0, 35.5), (6.5, 34.5), (13.0, 31.5))]   # v3x: rides with L
        o += bar([(x_, y_ - 1.5, L[2]) for x_, y_ in pts], 8.0, 4.0, (0.0, 1.0, 0.0), caps=(False, False))
        o += [plate(XY, zt, seg_stadium((xm, L[1] - 3.0), 2.5, (xm, L[1]), 2.5))]
        nodes = [(x_, y_ + 0.5 - LIP_NODE_BACK) for x_, y_ in (pts[0], pts[2], pts[4])]
    else:                                               # chin-side panel: faces out / forward / down, rides on the lever end
        n = unit((0.55, 0.6, -0.58)); pf = perp_frame(L, n)
        o += [plate(pf, (-1.25, 1.25), seg_hull([(-7.0, -4.5), (7.0, -4.5), (7.0, 4.5), (-7.0, 4.5)], 2.5)),
              *face_node(_fpt(pf, 0.0, 0.0, 1.0), _fw(pf)),
              cyl((xm, L[1], L[2]), L, 3.0)]
        nodes = []
    if c == 'lip_up':
        o += [plate(fr, (x[1] - 0.2, C['X']['rod'][0] - 0.5), seg_circle(B0, 3.0)),      # spacer: lever eye out to the rod (0.5 washer gap)
              holes(fr, (x[1] - 0.3, C['X']['rod'][0] - 0.4), [B0 + (TAP,)])]
    for x_, y_ in nodes:
        dz = -2.5 if (c == 'lip_c' and x_ == 0.0) else 0.0         # centre lower-lip node hangs lower: the upper-lip lever's pin boss passes above
        sn = LIP_NODE_N[c][0 if x_ == 0.0 else 1]                         # v4c: nodes face along the target lip surface (skin normal there)
        o += face_node((x_, y_, L[2] + dz), unit((math.copysign(sn[0], x_) if x_ else 0.0, sn[1], sn[2])), 30.0)
    return o + [holes(fr, _ho(x), [P + (BUSH,), B0 + (TAP,)])]

def chain_post_ops(c, base_h=None, foot=None):
    """lever pivot post beside the lever: on the jaw it stands on the floor, on the skull it is a hub on the servo bracket.
    foot: (u, v) end of the post instead of the floor (v4c jaw: the post runs back-down onto the lip servo bracket, so the
    floor in front of the chin node stays clear)"""
    fr = _cf(c); P = CHAINS[c]['P']; x = CHAINS[c]['X']['post']
    end = foot if foot is not None else (P[0], base_h)
    return [plate(fr, x, seg_stadium(P, 3.5, end, 3.5) if base_h is not None or foot is not None else seg_hex(P, 5.0)),
            holes(fr, _ho(x), [P + (TAP,)])]

# ---------------- jaw (reference husk_cad): ONE MG996R on the centre line under the bridge, horn crank + link down to a lug on the
# jaw's left wall; the jaw hinges at the rear on two ground hangers that drop INSIDE the jaw walls -> the jaw is the widest part.
# Four-bar: ground (hinge H, servo G) - crank G->C - link C->J - jaw H->J. 1 DOF (open/close), like a human TMJ.
JAW_H = (-78.0, -75.0)                                    # hinge (y, z): high and back (TMJ), level between the two servo shafts
JAW_G, JAW_GB = (-56.0, -84.0), (-56.0, -66.0)            # MG996R shafts: lower (left linkage), upper (right linkage)
JAW_AL = ang2(JAW_GB, JAW_H) - ang2(JAW_G, JAW_H)         # the right linkage is the left one turned 44.5 deg about the hinge:
                                                          # same crank, same link, identical motion (no fighting between the servos)
JAW_CR, JAW_A0, JAW_ARM_OFF = 20.0, -100.0, -40.0             # crank pin radius / rest angle; angle from the pin line to the servo's metal arm
JAW_C0 = pol(JAW_G, JAW_CR, JAW_A0)
JAW_J0 = (-86.0, -100.0)                                 # jaw lug: on a ramus lobe of the wall BEHIND and below the hinge (the only free sweep for the 24 mm arm)
JAW_C0B, JAW_J0B = rot2(JAW_C0, JAW_AL, JAW_H), rot2(JAW_J0, JAW_AL, JAW_H)
JAW_SIDE_X = (36.5, 40.5)                                 # jaw walls (outermost)
HANGER_X, HANGER_BOSS = (31.5, 36.0), 29.5                # ground hanger inside the wall (0.5 washer gap) + bearing boss inward
JAW_S = (SERVOS['jaw'][0][0],) + JAW_G                    # horn seat x 20.4: servo case x -15.3..15.3
CRANK_X = (JAW_S[0] + BIG['horn_t'], JAW_S[0] + BIG['horn_t'] + 5.0)
LINK_X = (CRANK_X[1] + 0.5, CRANK_X[1] + 3.0)
LUG_X = (LINK_X[1] + 0.5, JAW_SIDE_X[0] + 0.5)            # lug boss off the wall
FLOOR_Z = (-122.0, -118.0)
# closed-mouth rest: a pad on each jaw wall meets a foot on each ground hanger when the mouth is shut. With the head standing on its
# jaw the upper head's weight goes through these (about 10 N each, 39 mm from the hinge) and the servos carry nothing.
JAW_STOP_P, JAW_STOP_GAP = (-52.0, -95.0), hwu(0.5)        # pad centre on the jaw (y, z); gap = stick-on felt pad (also keeps the CAD touch-free)
def jaw_stop_geo():
    r = (JAW_STOP_P[0] - JAW_H[0], JAW_STOP_P[1] - JAW_H[1]); L_ = math.hypot(*r); t = (r[0] / L_, r[1] / L_); d = (-t[1], t[0])   # d = closing direction
    F = (JAW_STOP_P[0] + d[0] * (6.0 + JAW_STOP_GAP), JAW_STOP_P[1] + d[1] * (6.0 + JAW_STOP_GAP)); e = lambda c, k: (c[0] + t[0] * k, c[1] + t[1] * k)
    return dict(pad=(e(JAW_STOP_P, -4.0), e(JAW_STOP_P, 4.0)), foot=(e(F, -4.0), e(F, 4.0)), arm=(F[0] + 3.0 * d[0], F[1] + 3.0 * d[1]))
JAW_REAR_Y = (-72.0, -68.0)                               # low rear wall: ties the two walls (gum servos sit just ahead)

def solve_jaw4(deg):
    """servo deg (+ opens) -> (jaw opening rad, crank pin C, lug pin J)"""
    c = rot2(JAW_C0, -math.radians(deg), JAW_G); L_ = d2(JAW_C0, JAW_J0)
    ph = bisect(lambda p: d2(rot2(JAW_J0, -p, JAW_H), c) - L_, -0.3, 0.9)
    return ph, c, (None if ph is None else rot2(JAW_J0, -ph, JAW_H))

def jaw_M(s):
    ph = solve_jaw4(s['jaw'])[0]; return X(-ph, JAW_H)

JAW_SIDE_NODE = (-34.0, -110.0)          # outer wall face, halfway chin (y 37) -> jaw angle (y -70), mid-height of the wall

CHIN_NODE_X = 13.0
def jaw_ops():
    H = JAW_H
    def wall(J):                                       # tall side plate: hinge at the top-back, drive lug, down to the floor and chin
        sg = jaw_stop_geo()
        return [plate(YZ, JAW_SIDE_X, seg_hull([H, J, JAW_STOP_P, (-49.0, -108.0), (-46.0, -116.0), (JAW_REAR_Y[0] + 5.0, -116.0)], 6.0)),
                plate(YZ, (HANGER_X[0], JAW_SIDE_X[0] + 0.5), seg_stadium(sg['pad'][0], 3.0, sg['pad'][1], 3.0)),      # closed-mouth rest pad (flat side up-forward)   # v4h: front corner 10 further back: the gum-arm jaw plate sweeps across here   # v4: front corner 18 back (chin narrows)
                cyl((LUG_X[0], J[0], J[1]), (JAW_SIDE_X[0] + 0.5, J[0], J[1]), 4.5),            # lug boss: link pin glued here
                tag(HW.through(YZ, (LUG_X[0], JAW_SIDE_X[1]), [J + (TAP3,)]), 'p3'),            # 3 mm link pin glued here
                HW.through(YZ, JAW_SIDE_X, [H + (HW.BRG_OD,)]),                                 # hinge: F693ZZ bearing pressed in from the outer face (flange outside), M3 axle into the hanger
                HW.through(YZ, JAW_SIDE_X, [GUM_S[1:] + (hwu(6.0),)]),                          # driver access to the gum horn screw
                *face_node((JAW_SIDE_X[1],) + JAW_SIDE_NODE, (1.0, 0.0, 0.0))]                  # jaw-side plate (mandible body)
    side = wall(JAW_J0) + [mirror_op(q) for q in wall(JAW_J0B)]
    lug = []
    pts = [(40.5, JAW_REAR_Y[0]), (40.5, -38.0), (22.0, -10.0), (19.5, 8.0), (16.0, 19.0), (8.0, 27.0)]   # v4h: floor edge 6 mm inboard at mid-jaw (the gum-arm jaw plate sweeps past it)
    #pts = [(40.5, JAW_REAR_Y[0]), (40.5, -38.0), (30.0, -10.0), (19.0, 8.0), (5.0, 15.5)]   # v4: chin 20 back (target face)     # back to the hinge box; narrows to a pointed chin
    pts = pts + [(-x, y) for x, y in pts]
    zc = FLOOR_Z[0] + FACE_NODE['af'] / math.sqrt(3)                                         # chin node sits ON the floor plane (prints floor down)
    o = side + lug + [plate(XY, FLOOR_Z, seg_hull(pts, 2.0)),
         plate(XZ, JAW_REAR_Y, seg_rect(FLOOR_Z[0], -108.0, -JAW_SIDE_X[1], JAW_SIDE_X[1])),      # rear wall of the box
         *face_node((CHIN_NODE_X, 22.0, zc), (0.0, 1.0, 0.0)), *face_node((-CHIN_NODE_X, 22.0, zc), (0.0, 1.0, 0.0))]   # v4c: two chin nodes either side of the lower-lip lever post (it stood in front of a single centre node)
    for c in ('lip_c',):
        bh = FLOOR_Z[1] + 1.0 - CHAINS[c]['L'][2]
        o += _with_mirror(c, chain_post_ops(c, bh)) + _with_mirror(c, bracket_ops(c))
    o += _with_mirror('gum', bracket_ops('gum'))
    for sx in (1.0, -1.0): o += HW.tie_slots(XY, FLOOR_Z, (sx * 14.0, -65.5), along=(1.0, 0.0))   # jaw servo leads: tie at the hinge (least motion)
    k = math.sqrt(85.0); ch = dict(o=(35.3, 0.0, -122.0), u=(0.0, 1.0, 0.0), v=(7.0 / k, 0.0, 6.0 / k))   # v4c: 40 deg chamfer along the jaw's
    cut = plate(ch, (0.0, 20.0), seg_rect(-80.0, -15.0, -10.0, 8.4), cut=True)                      # lower outer edge (mandible angle), below the side node
    fc = plate(XY, (FLOOR_Z[0] - 0.1, FLOOR_Z[1] + 0.1), seg_poly([(42.5, -41.0), (30.0, -41.0), (26.0, -24.0), (24.0, -12.0), (24.0, 5.0), (42.5, 5.0)]), cut=True)   # v4k: floor edge notched in front of the side wall: the under-jaw plate on the gum arm rises through here with the gum raised and the smile on (was 2.4 mm INTO the floor)
    return o + [cut, mirror_op(cut), fc, mirror_op(fc)]

def jaw_crank_ops(right=False):
    """jaw crank (one part, used twice): a plate on the outer face of the DS3225's metal arm, 2x M3 into the arm's own holes
    (20 and 24 mm), link pin glued 31 mm out on the same line"""
    G, C = (JAW_GB, JAW_C0B) if right else (JAW_G, JAW_C0); a = math.degrees(ang2(C, G))
    hs = [pol(G, rr, a + JAW_ARM_OFF) for rr in HW.MG996R_HORN_R]
    o = [plate(YZ, CRANK_X, seg_circle(G, 8.0)), plate(YZ, CRANK_X, seg_stadium(G, 6.0, C, 5.0)), plate(YZ, CRANK_X, seg_stadium(G, 6.0, hs[1], 5.2)),
         HW.through(YZ, CRANK_X, [G + (hwu(7.5),)]), tag(HW.through(YZ, CRANK_X, [C + (TAP3,)]), 'p3')]     # centre: the arm's M3 screw head
    o += [plate(YZ, (CRANK_X[0] - 0.1, CRANK_X[1] + 0.1), seg_stadium(hs[0], HW.M3_CLR / 2, hs[1], HW.M3_CLR / 2), cut=True),     # one slot for both arm screws
          plate(YZ, (CRANK_X[1] - HW.M3_CB_H, CRANK_X[1] + 0.1), seg_stadium(hs[0], HW.M3_CB_D / 2, hs[1], HW.M3_CB_D / 2), cut=True)]   # heads sunk: the link sweeps over them
    return [mirror_op(q) for q in o] if right else o

def jaw_link_ops(right=False):
    C, J = (JAW_C0B, JAW_J0B) if right else (JAW_C0, JAW_J0)
    o = [plate(YZ, LINK_X, seg_stadium(C, 4.0, J, 4.0)), tag(HW.through(YZ, LINK_X, [C + (BUSH3,), J + (BUSH3,)]), 'p3')]      # 3 mm pins: 9.6 mm wide link
    return [mirror_op(q) for q in o] if right else o

STOP_X = (HANGER_X[0] + 1.4, HANGER_X[1])                  # rest arm + foot: inboard face 1.2 back from the hanger's, the gum crescent's foot sweeps past it (was 0.1 mm INTO it at gum 25, jaw part open)
def jaw_hanger_ops():
    """left ground hanger from the bridge down to the hinge, bearing boss inboard (pin runs here)"""
    H = JAW_H; xs = JAW_SIDE_X[1] - HW.BRG_W                  # inner face of the bearing (its outer face is flush with the wall's outside)
    sg = jaw_stop_geo()
    return [plate(YZ, HANGER_X, seg_stadium((H[0], BRIDGE_TOP - 7.0), 7.0, H, 7.0)),
            plate(YZ, STOP_X, seg_stadium(H, 5.0, sg['arm'], 3.5)), plate(YZ, STOP_X, seg_stadium(sg['foot'][0], 3.0, sg['foot'][1], 3.0)),   # rest arm + foot over the jaw's pad
            cyl((HANGER_BOSS, H[0], H[1]), (HANGER_X[0] + 0.5, H[0], H[1]), 4.0),
            cyl((HANGER_X[1] - 0.5, H[0], H[1]), (xs, H[0], H[1]), HW.BRG_SEAT / 2),                 # seat ring: the M3 axle clamps the bearing's inner race onto it
            *HW.insert((HANGER_BOSS, H[0], H[1]), (-1.0, 0.0, 0.0)),                                 # insert from the inboard boss face: the axle pulls it INTO the plastic
            *HW.bolt((xs, H[0], H[1]), (1.0, 0.0, 0.0), xs - HANGER_BOSS - HW.INS_L, cb=False)]

def jaw_mount_ops():
    """ground: bridge plate under the skull block, every bridge-mounted bracket, idler plates, the upper-lip lever post"""
    o = [plate(XY, (-48.0, -44.0), seg_rect(-44.0, 44.0, -116.0, -39.5))]
    o += [plate(XY, (-48.0, -44.0), seg_rect(14.0, 24.0, -42.0, -22.0))]         # tab forward over the front jaw motor's strut
    for n in SERVOS:
        if SERVOS[n][3] == 'bridge': o += _with_mirror(n, bracket_ops(n))
    hg = jaw_hanger_ops(); o += hg + [mirror_op(k) for k in hg]                     # jaw hinge hangers (inside the jaw walls)
    o += chain_post_ops('lip_up')
    S, w, u, v = servo_frame('lip_up'); k = MICRO; e = (k['ear_span'] - k['L']) / 2
    tab = add(add(S, mul(w, k['ear_w'][1] + 1.25)), mul(u, k['L'] - k['shaft_off'] + e + BRACKET_OPT['lip_up']['tab'][1] - 1.5))
    o += pan_nose_ops()                                                        # lower anchor of the long nose rods
    o += [plate(XY, (-48.0, -44.0), seg_rect(4.0, 16.0, -40.0, -30.0))]
    for sx in (1.0, -1.0): o += HW.tie_slots(XY, (-48.0, -44.0), (sx * 16.0, -60.0), along=(0.0, 1.0))   # lower-face servo leads
    # webs instead of struts (flat plates in the bracket planes, merged into the bridge)
    def _earx(n):
        S_, w_ = servo_frame(n)[:2]; x0 = S_[0] + w_[0] * MICRO['ear_w'][1]; return tuple(sorted((x0, x0 + w_[0] * 3.0)))
    xs = (43.5, _earx('smile')[1])                                       # ear plane back to the bridge edge (x 44)
    sw = plate(YZ, tuple(sorted(xs)), seg_poly([(-43.5, -47.5), (-30.0, -47.5), (-24.0, -41.0), (-24.0, -31.2), (-43.5, -38.0)]))   # v4g: rear edge 0.6 mm clear of the eye frame's side bar (servo moved inboard)
    o += [sw, mirror_op(sw)]                                                   # smile bracket -> bridge edge
    sr = plate(YZ, (36.3, 39.7), seg_rect(-14.7, -12.2, -67.0, -41.9), cut=True)      # v4j: relief in the smile bracket's front rim: the smile link swung 1.2 mm into it (smile 30 with gum -10, and at nose low)
    sr2 = plate(YZ, (36.3, 39.7), seg_rect(-16.0, -12.2, -48.4, -41.9), cut=True)      # deeper over the end tab (link comes 2.4 in there); 2.9 wall left to the ear screw
    sr3 = plate(YZ, (36.3, 39.7), seg_poly([(-12.0, -72.0), (-17.0, -72.0), (-12.0, -61.0)]), cut=True)   # v4k: bracket plate's lower front corner cut off (4.3 mm left to the ear screw): the upper gum arm sweeps across it with the jaw open and the gum raised (was 0.4 mm INTO it)
    o += [sr, mirror_op(sr), sr2, mirror_op(sr2), sr3, mirror_op(sr3)]
    _LUB = SERVOS['lip_up'][0][1] - MICRO['W'] / 2 - 0.3                    # v4: web stops 0.3 behind the lip servo body
    o += [plate(YZ, _earx('lip_up'), seg_poly([(-41.0, -48.0), (_LUB, -48.0), (_LUB, -33.3), (18.6 + DFH, -33.3), (18.6 + DFH, -30.0),   # v3x: top 1.8 lower (nose carriage at the bottom of its travel)
                                                          
                                                           (-36.0, -33.5), (-41.0, -44.0)]))]   # upper-lip bracket -> bridge
    return o


# ================================================================ poses
REST = dict(jaw=0.0, pan=0.0, tilt=0.0, blink=0.0, brow=0.0, brow_c=0.0, nose=0.0, smile=0.0, lip_up=0.0, lip_c=0.0, gum=0.0)
RANGE = dict(jaw=(0, 30.6), pan=(-25, 25), tilt=(-20, 20), blink=(0, 1), brow=(-12, 12), brow_c=(-18, 25), nose=(-12, 8), smile=(-8, 30),
             lip_up=(-2, 14), lip_c=(0, 15), gum=(-10, 25))   # lips press together at lip_up -18 + lip_c -10 (0.7 mm left)

def poses(st):
    """state -> {component: 4x4} in mm (model translation x SC)"""
    T = _poses_model(st)
    return {k: [[M[i][j] * (SC if (j == 3 and i < 3) else 1.0) for j in range(4)] for i in range(4)] for k, M in T.items()}

def _poses_model(st):
    """state -> {component name: 4x4 (mm)} for every moving component (left names end _L, right _R, central bare)"""
    s = dict(REST); s.update(st); T = {}
    def both(name, M): T[name + '_L'] = M; T[name + '_R'] = m_mirror(M)
    # jaw
    ph, jc, jj = solve_jaw4(s['jaw']); Mj = X(-ph, JAW_H)
    T['Jaw'] = Mj
    T['JawCrank'] = X(-math.radians(s['jaw']), JAW_G)
    T['JawLink'] = planar(JAW_C0, JAW_J0, jc, jj)
    T['JawCrank2'] = X(-math.radians(s['jaw']), JAW_GB)                   # upper servo: same angle (its own command is mirrored)
    T['JawLink2'] = planar(JAW_C0B, JAW_J0B, rot2(jc, JAW_AL, JAW_H), rot2(jj, JAW_AL, JAW_H))
    for n in SERVOS:
        if SERVOS[n][3] == 'jaw':
            if n in CENTRAL: T['Servo_' + n] = Mj
            else: both('Servo_' + n, Mj)
    for c, C in CHAINS.items():
        Mp = Mj if C['parent'] == 'jaw' else m_id()
        S, A0, P, B0 = chain_geom(c); A, B, ph = solve_chain(c, s[c])
        Ms = {'Arm': X(math.radians(s[c]), cyz(c, *S)), 'Lever': X(ph, cyz(c, *P)), 'Rod': planar(cyz(c, *A0), cyz(c, *B0), cyz(c, *A), cyz(c, *B))}
        for k, M in Ms.items():
            M = m_mul(Mp, M)
            if C['side'] == 'C': T[C['name'] + k] = M
            else: both(C['name'] + k, M)
    # eyes
    pan, tilt = math.radians(s['pan']), math.radians(s['tilt'])
    _, psi, lug, Q = solve_eyes(pan, tilt)
    # one crank drives both eyes: the right eye (mirror frame: pan -> -pan) takes the tilt that fits ITS rod at the same crank
    lugm = lambda tr: add(E, mat_apply(eye_R(-pan, tr), sub(TILT_LUGB, E)))
    tiltR = bisect(lambda tr: norm(sub(lugm(tr), Q)) - TILT_ROD_L, tilt - 0.15, tilt + 0.15) if Q else None
    tiltR = tilt if tiltR is None else tiltR
    for sd, Ec, tl in (('L', E, tilt), ('R', mir(E), tiltR)):
        Rz = m_rot((0, 0, 1), pan, Ec)
        T['Yoke_' + sd] = Rz
        T['Eye_' + sd] = T['EyeCap_' + sd] = m_mul(Rz, m_rot((1, 0, 0), tl, Ec))
    T['PanArm'] = m_rot((0, 0, 1), pan, PAN_S)
    T['TieBar'] = m_tr((PAN_LEVER * math.sin(pan), PAN_LEVER * (1 - math.cos(pan)), 0.0))
    T['TiltCrank'] = X(psi, TILT_C)
    a0 = TILT_A0
    T['TiltRod_L'] = m_align(a0, TILT_LUGB, Q, lug)
    T['TiltRod_R'] = m_mirror(m_align(a0, TILT_LUGB, Q, lugm(tiltR)))
    # lids
    for w, nm in (('UL', 'Up'), ('LL', 'Low')):
        rot, a, Pp, Tt = solve_lid(w, s['blink'])
        O2, T0, P0, _ = lid_geom(w)
        both('Lid' + nm, X(rot, (0.0, 0.0)))
        if w == 'UL': both('LidUpArm', X(a, O2))
        both(f'Lid{nm}Rod', planar(P0, T0, Pp, Tt))
    # direct arms
    for n, nm in (('brow', 'Brow'), ('brow_c', 'BrowC'), ('nose', 'Nose')):
        O, tip0, pin0, _ = slider_link_geom(n); tip, pin, ds = solve_slider(n, s[n])
        Ms = {nm + 'Arm': X(math.radians(s[n]), O), nm + 'Link': planar(tip0, pin0, tip, pin),
              nm + 'Slider': m_tr((0.0, ds * _fr(n)[1][0], ds * _fr(n)[1][1]))}
        for k, M in Ms.items():
            if n in CENTRAL: T[k] = M
            else: both(k, M)
    EB = eyebrow_solve(solve_slider('brow_c', s['brow_c'])[2], solve_slider('brow', s['brow'])[2])
    if EB: both('Eyebrow', EB[0]); both('EyebrowArm', EB[1])
    # nose tip + smile lines (per side four-bar riding the nose, driven at the lower joint)
    F = face_solve(s)
    if F:
        for k, M in F.items():
            if k in ('NoseTip', 'NoseBridge'): T[k] = M
            else: both(k, M)
    return T


def face_nodes():
    """every standard face-plate node at the rest pose: front-face centre, outward normal, hex vertex direction"""
    out = []
    for p in parts():
        vs = [(p['name'], p['ops'])] if p['side'] == 'C' else [(p['name'] + '_L', p['ops']), (p['name'] + '_R', [mirror_op(o) for o in p['ops']])]
        for nm, ops in vs:
            for o in ops:
                if not o.get('node') or o['op'] != 'plate': continue
                w = cross(o['u'], o['v']); c = add(o['o'], mul(w, o['t'][1]))
                a, b = o['outline'][0][1]; vx = unit(add(mul(o['u'], a), mul(o['v'], b)))
                out.append(dict(part=nm, static=p['group'] in ('ground', 'cortex'), front_centre=[round(v, 3) for v in c],
                                normal=[round(v, 4) for v in w], hex_vertex_dir=[round(v, 4) for v in vx]))
    return out

import types; HW.R = types.SimpleNamespace(holes=holes, perp_frame=perp_frame, cyl=cyl, add=add, mul=mul, plate=plate, seg_poly=seg_poly)

if __name__ == '__main__':
    import sys, json
    if len(sys.argv) > 1 and sys.argv[1] == 'nodes':
        os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'), exist_ok=True)
        fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'face_nodes.json')
        NODE_RAW[0] = True; raw = face_nodes(); NODE_RAW[0] = False
        json.dump(dict(units='mm', pose='rest', spec=FACE_NODE, nodes=face_nodes(), nodes_raw=raw), open(fn, 'w'), indent=1)
        print(len(face_nodes()), 'nodes ->', fn); sys.exit(0)
    print('tilt rod', round(TILT_ROD_L, 2))
    for w in ('UL', 'LL'):
        print(w, 'rod', round(lid_geom(w)[3], 2), 'servo deg at close 0/.5/1:',
              [round(math.degrees(solve_lid(w, f)[1]), 1) for f in (0, 0.5, 1.0)])
    for pan in (-25, 0, 25):
        print('pan', pan, 'tilt crank deg', [round(math.degrees(solve_eyes(math.radians(pan), math.radians(t))[1]), 1) for t in (-20, 0, 20)])
    print('jaw4', [(d, round(math.degrees(solve_jaw4(d)[0]), 1)) for d in range(0, 61, 10)])
    print('face', sum(face_solve(dict(REST, nose=n, smile=a, jaw=jw, gum=g)) is None for n in RANGE['nose'] for a in RANGE['smile'] for jw in (0, 15.3, 30.6) for g in RANGE['gum']), 'unsolved')
    print('parts', len(parts()), 'ops', sum(len(p['ops']) for p in parts()))
    for n in ('brow',):
        print(n, 'link', round(slider_link_geom(n)[3], 1), 'slide mm at -/+:', [round(solve_slider(n, RANGE[n][i])[2], 1) for i in (0, 1)])
    for k in ('jaw', 'pan', 'tilt', 'blink', 'smile', 'nose', 'lip_up', 'lip_c', 'gum'):
        st = {k: RANGE[k][1]}; print(k, 'ok', len(poses(st)))
