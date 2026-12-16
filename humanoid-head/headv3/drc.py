"""Design-rule check (pure python half). Run: python3 drc.py  -> prints findings, writes out/drc.json.
Rules (docs/BUILD_STANDARD.md):
  R1 pivots: every pin axis shared by >= 2 parts has exactly one 'glue' bore (PIN_FIX) and the rest 'run' bores (PIN_RUN).
     No brass bushings / self-tap screws as pivots any more.
  R2 face nodes stay independent of pivots: >= MIN_WALL of material between the node (hex body + its insert hole) and any pin bore.
  R3 holes in one part keep >= MIN_WALL between them (hole edge to hole edge), unless coaxial (counterbores).
  R4 every part is connected to the Base through pins / screws / rods / servo mounts / contacts (no floating parts).
Fusion half (drc_fusion.py): R5 wall all round every hole (edge distance), R6 tool access for every screw / pin."""
import json, math, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, hw
from rig import add, sub, mul, dot, cross, unit, norm, mirror_op

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_WALL = 1.5           # hole-to-hole / hole-to-node material (>= 3 perimeters + skin)
SELF_RETAINED = {('Base', 'Jaw')}      # symmetric pairs: the part is held between its two hinges
MIN_GAP_GLUE, MIN_GAP_RUN = 0.35, 0.3   # R1d: glue part | run part, run | run (BUILD_STANDARD: 0.5 washer gap)
MIN_SMALL = 0.9          # between two small screw pilots (< 2 mm, e.g. the horn screw pair)
MAX_PIN_GAP = 1.0        # bare pin between two parts on one axis (washer gap); more = unsupported pin

def variants():
    for p in rig.parts():
        if p['name'].startswith('HW_Pins_'): continue
        if p['side'] == 'C': yield p['name'], p, p['ops']
        else:
            yield p['name'] + '_L', p, p['ops']
            yield p['name'] + '_R', p, [mirror_op(o) for o in p['ops']]

KINDS = [(hw.PIN_FIX, 'pin-glue'), (hw.PIN_RUN, 'pin-run'), (hw.M2_PILOT, 'm2-pilot'), (hw.M3_CLR, 'm3-clr'), (hw.INS_D, 'insert'),
         (hw.M3_CB_D, 'm3-cb'), (hw.ROD_PRESS, 'rod-press'), (hw.ROD_SLIDE, 'rod-slide'), (hw.M3_TF_PILOT, 'm3-tf'), (3.15, 'bushing(old)'), (1.5, 'horn-screw'),
         (2.6, 'horn-centre'), (4.5, 'horn-driver'), (6.0, 'driver'), (8.0, 'tool'), (2.2, 'm2-clr'), (hw.BRG_OD, 'bearing')]
def kind(d, node=False):
    if node: return 'node'
    for v, k in KINDS:
        if abs(d - v) < 0.03: return k
    return f'd{d:g}'

def hole_list(ops):
    out = []
    for o in ops:
        if o['op'] != 'holes': continue
        w = unit(cross(o['u'], o['v']))
        for a, b, d in o['pts']:
            c = add(o['o'], add(mul(o['u'], a), mul(o['v'], b)))
            k_ = ('pin-glue' if abs(d - hw.PIN3_FIX) < 0.03 else 'pin-run') if o.get('pin') == 'p3' else kind(d, o.get('node', False))      # 3 mm heavy pivots: by tag (3.0 is also the guide-rod press bore)
            out.append(dict(p0=add(c, mul(w, o['t'][0])), p1=add(c, mul(w, o['t'][1])), w=w, d=d, k=k_, tag=o.get('pin')))
    return out

def nodes(ops):
    """face-node solids: (P back centre, front centre, circumradius)"""
    out = []
    for o in ops:
        if o['op'] == 'plate' and o.get('node') and not o['cut']:
            w = unit(cross(o['u'], o['v']))
            out.append(dict(p0=add(o['o'], mul(w, o['t'][0])), p1=add(o['o'], mul(w, o['t'][1])), r=rig.FACE_NODE['af'] * rig.SC / math.sqrt(3)))
    return out

def seg_dist(p0, p1, q0, q1):
    """min distance between segments p0p1 and q0q1"""
    u, v, w0 = sub(p1, p0), sub(q1, q0), sub(p0, q0)
    a, b, c, d, e = dot(u, u), dot(u, v), dot(v, v), dot(u, w0), dot(v, w0)
    D = a * c - b * b; sN, sD, tN, tD = 0.0, D, 0.0, D
    if D < 1e-9: sN, sD, tN, tD = 0.0, 1.0, e, c
    else:
        sN, tN = b * e - c * d, a * e - b * d
        if sN < 0: sN, tN, tD = 0.0, e, c
        elif sN > sD: sN, tN, tD = sD, e + b, c
    if tN < 0:
        tN = 0.0
        sN, sD = (0.0, sD) if -d < 0 else ((sD, sD) if -d > a else (-d, a))
    elif tN > tD:
        tN = tD
        sN, sD = (0.0, sD) if (-d + b) < 0 else ((sD, sD) if (-d + b) > a else (-d + b, a))
    sc = 0.0 if abs(sN) < 1e-9 else sN / sD; tc = 0.0 if abs(tN) < 1e-9 else tN / tD
    return norm(sub(add(w0, mul(u, sc)), mul(v, tc)))

def coaxial(h1, h2, tol=0.35, gap=12.0):
    if abs(dot(h1['w'], h2['w'])) < 0.999: return False
    r = sub(h2['p0'], h1['p0']); off = sub(r, mul(h1['w'], dot(r, h1['w'])))
    if norm(off) > tol: return False
    s = sorted([0.0, dot(sub(h1['p1'], h1['p0']), h1['w'])])
    t = sorted([dot(sub(h2['p0'], h1['p0']), h1['w']), dot(sub(h2['p1'], h1['p0']), h1['w'])])
    return max(s[0], t[0]) - min(s[1], t[1]) < gap

PIVOT_K = ('pin-glue', 'pin-run', 'bushing(old)')


# ---- R1d support: where is a part's SOLID material along a pin axis (just outside the bore)?
def _arc_pts(a, m, b, n=8):
    import cmath
    A, M, B = complex(*a), complex(*m), complex(*b)
    w = (M - A) / (B - A) if B != A else 0
    try:
        c = A + (B - A) * ((w - abs(w) ** 2) / (2j * w.imag))
    except ZeroDivisionError:
        return [a, b]
    r = abs(A - c); t0, t1, tm = cmath.phase(A - c), cmath.phase(B - c), cmath.phase(M - c)
    def between(t, lo, hi): return (t - lo) % (2 * math.pi) <= (hi - lo) % (2 * math.pi)
    if not between(tm, t0, t1): t0, t1 = t1, t0
    span = (t1 - t0) % (2 * math.pi); pts = [c + r * cmath.exp(1j * (t0 + span * k / n)) for k in range(n + 1)]
    if t0 != cmath.phase(A - c): pts = pts[::-1]
    return [(p.real, p.imag) for p in pts]
def _poly(outline):
    if outline and outline[0][0] == 'C': return ('C',) + outline[0][1:]
    P = []
    for s in outline:
        P += [s[1], s[2]] if s[0] == 'L' else _arc_pts(s[1], s[2], s[3])
    return P
def _inside(P, x, y):
    if P and P[0] == 'C': return math.hypot(x - P[1][0], y - P[1][1]) <= P[2]
    c = False; n = len(P)
    for i in range(n):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
def solid_at(ops, p):
    """True if p is inside the part's solids minus its cuts (plates, cylinders, spheres; holes ignored: we probe outside the bore)"""
    def hit(o):
        if o['op'] == 'plate':
            w = cross(o['u'], o['v']); q = sub(p, o['o']); t = dot(q, w)
            if not (o['t'][0] - 1e-6 <= t <= o['t'][1] + 1e-6): return False
            P = o.setdefault('_P', _poly(o['outline'])); return _inside(P, dot(q, o['u']), dot(q, o['v']))
        if o['op'] == 'cyl':
            a = sub(o['q'], o['p']); L = norm(a)
            if L < 1e-9: return False
            s = dot(sub(p, o['p']), a) / L
            return -1e-6 <= s <= L + 1e-6 and norm(sub(sub(p, o['p']), mul(a, s / L))) <= o['r']
        if o['op'] == 'sphere': return norm(sub(p, o['c'])) <= o['r']
        return False
    ins = False
    for o in ops:
        if o['op'] == 'cavity':
            if ins and norm(sub(p, o['c'])) <= o['r']: ins = False
        elif o['op'] in ('plate', 'cyl', 'sphere'):
            if o.get('cut'):
                if ins and hit(o): ins = False
            elif not ins and hit(o): ins = True
    return ins
def _states():
    ns = {}; exec(open(os.path.join(HERE, 'sweep_run.py')).read().split('def sweep_run')[0], ns)
    return ns['grid'](rig.RANGE)
_POSES = None
def _inv_apply(M, p):
    q = [p[i] - M[i][3] for i in range(3)]; return tuple(sum(M[j][i] * q[j] for j in range(3)) for i in range(3))
def _apply(M, p): return tuple(sum(M[i][j] * p[j] for j in range(3)) + M[i][3] for i in range(3))
def seg_free(OPS_ALL, g, P, Q):
    """a pin lengthened from P to Q (riding with part g): no part is ever inside that length (r 1.45, + 0.3 beyond the tip) over the sweep grid"""
    global _POSES
    L = norm(sub(Q, P))
    if L < 1e-6: return True
    if _POSES is None: _POSES = [rig.poses(st) for st in _states()]
    w = unit(sub(Q, P)); a = unit(cross(w, (1.0, 0.0, 0.0) if abs(w[0]) < 0.9 else (0.0, 1.0, 0.0))); b = cross(w, a); n_ = max(2, int(L / 0.2) + 1)
    pts = [add(add(P, mul(w, 0.05 + (L + 0.25) * i / n_)), add(mul(a, r * math.cos(k * math.pi / 4)), mul(b, r * math.sin(k * math.pi / 4)))) for i in range(n_ + 1) for r in (0.0, 1.45) for k in (range(8) if r else (0,))]
    for T in _POSES:
        Mg = T.get(g, rig.m_id()); W = [_apply(Mg, X) for X in pts]
        for k, ops in OPS_ALL.items():
            Mk = T.get(k, rig.m_id())
            if any(solid_at(ops, _inv_apply(Mk, X)) for X in W): return False
    return True
def washer_blocked(OPS_ALL, n, g, o, w, face, sg):
    """pin end + Ø5.5 washer envelope (0.2..1.4 past the face): first neighbour that is ever inside it over the sweep grid"""
    global _POSES
    if _POSES is None: _POSES = [rig.poses(st) for st in _states()]
    a = unit(cross(w, (1.0, 0.0, 0.0) if abs(w[0]) < 0.9 else (0.0, 1.0, 0.0))); b = cross(w, a)
    pts = [add(add(o, mul(w, face + sg * t)), add(mul(a, r * math.cos(k * math.pi / 4)), mul(b, r * math.sin(k * math.pi / 4))))
           for t in (0.3, 0.8, 1.4) for r in (0.0, 1.2, 2.75) for k in (range(8) if r else (0,))]
    for T in _POSES:
        Mg = T.get(g, rig.m_id())
        W = [_apply(Mg, P) for P in pts]
        for k, ops in OPS_ALL.items():
            Mk = T.get(k, rig.m_id())
            if any(solid_at(ops, _inv_apply(Mk, P)) for P in W): return k
    return None

def material(ops, o0, w, a0, a1, rr=1.7, step=0.05):
    """[lo, hi] of solid material along the axis o0 + w s, s in [a0-1, a1+1], probed at radius rr (4 sides)"""
    e1 = unit(cross(w, (0.0, 0.0, 1.0) if abs(w[2]) < 0.9 else (1.0, 0.0, 0.0))); e2 = cross(w, e1)
    S = [s for s in [a0 - 1.0 + step * k for k in range(int((a1 - a0 + 2.0) / step) + 1)]
         if any(solid_at(ops, add(add(o0, mul(w, s)), mul(e, rr))) for e in (e1, mul(e1, -1), e2, mul(e2, -1)))]
    return (min(S), max(S)) if S else None

def run(contacts=None):
    V = list(variants()); H = {n: hole_list(ops) for n, _, ops in V}; N = {n: nodes(ops) for n, _, ops in V}
    OPS = {n: ops for n, _, ops in V}
    G = {n: p['group'] for n, p, _ in V}
    F = collections.defaultdict(list)
    # ---- R1 pin axes: cluster coaxial pivot-type holes across parts
    allh = [(n, i, h) for n in H for i, h in enumerate(H[n]) if h['k'] in PIVOT_K]
    par = list(range(len(allh)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(allh)):
        for j in range(i + 1, len(allh)):
            if allh[i][2]['tag'] == allh[j][2]['tag'] and coaxial(allh[i][2], allh[j][2], gap=3.0): par[f(i)] = f(j)
    axes = collections.defaultdict(list)
    for i, x in enumerate(allh): axes[f(i)].append(x)
    pins = []
    for grp in axes.values():
        parts = sorted({n for n, _, _ in grp})
        if len(parts) < 2:
            F['R1c pivot bore with no partner (dangling / wrong mate)'].append(f"{parts[0]}: {grp[0][2]['k']} at {tuple(round(x, 1) for x in grp[0][2]['p0'])}")
            continue
        ks = collections.Counter(h['k'] for _, _, h in grp)
        L = [dot(sub(e, grp[0][2]['p0']), grp[0][2]['w']) for _, _, h in grp for e in (h['p0'], h['p1'])]
        w0 = grp[0][2]['w']; b0 = grp[0][2]['p0']
        pin = dict(parts=parts, kinds=dict(ks), span=round(max(L) - min(L) - 0.2, 1), at=[round(x, 1) for x in grp[0][2]['p0']],
                   glue=[n for n, _, h in grp if h['k'] == 'pin-glue'], tag=grp[0][2]['tag'],
                   p0=add(b0, mul(w0, min(L) + 0.1)), p1=add(b0, mul(w0, max(L) - 0.1)))
        pins.append(pin)
        w = grp[0][2]['w']; o0 = grp[0][2]['p0']
        iv = sorted((min(dot(sub(h['p0'], o0), w), dot(sub(h['p1'], o0), w)), max(dot(sub(h['p0'], o0), w), dot(sub(h['p1'], o0), w)), n) for n, _, h in grp)
        pin.update(o=o0, w=w, iv=[[a0, a1, n, h['d']] for (a0, a1, n), h in zip(iv, [h for _, _, h in sorted(grp, key=lambda x: min(dot(sub(x[2]['p0'], o0), w), dot(sub(x[2]['p1'], o0), w)))])])
        glue = {n for n, _, h in grp if h['k'] == 'pin-glue'}
        if grp[0][2]['tag'] != 'cap':                                  # R1d washer gap between neighbours on the pin (real faces, not bores)
            mats = []
            for a0_, a1_, n in iv:
                m = material(OPS[n], o0, w, a0_, a1_)
                if m: mats.append((max(m[0], a0_ - 0.6), min(m[1], a1_ + 0.6), n))
            mats.sort()
            for (p0_, p1_, n0), (q0_, q1_, n1) in zip(mats, mats[1:]):
                if n0 == n1 or q1_ <= p1_ or p0_ >= q0_ and q1_ <= p1_: continue        # same part / fork (one inside the other)
                need = MIN_GAP_GLUE if (n0 in glue or n1 in glue) else MIN_GAP_RUN
                g = q0_ - p1_ - 0.05
                if g < need - 0.03: F['R1d washer gap too small'].append(f"{n0} | {n1}: {g:.2f} (need {need}) at {tuple(round(x, 1) for x in add(o0, mul(w, p1_)))}")
        end = iv[0][1]
        for a0, a1, n in iv[1:]:
            if a0 - end > MAX_PIN_GAP + 0.25: F['R1b unsupported pin span (gap between parts on one pin)'].append(f"{'/'.join(parts)}: {a0 - end - 0.2:.1f} mm bare before {n}")
            end = max(end, a1)
        if (ks.get('pin-glue', 0) < 1 and grp[0][2]['tag'] != 'captive') or set(ks) - {'pin-glue', 'pin-run'}:
            F['R1 pivot not to standard (one glue bore + run bores)'].append(f"{'/'.join(parts)}: {dict(ks)}")
    for n in H:
        for h in H[n]:
            if h['k'] != 'node': continue
            for m in H:
                if m != n and any(coaxial(h, x, gap=2.0) for x in H[m] if x['k'] in PIVOT_K):
                    F['R2b face-node insert hole used as a pivot'].append(f'{m} pivots in the node of {n}')
    # ---- R2 nodes vs pin bores, R3 hole-to-hole wall
    for n in H:
        hs = [h for h in H[n] if h['k'] != 'node']
        for nd in N[n]:
            for h in hs:
                g = seg_dist(nd['p0'], nd['p1'], h['p0'], h['p1']) - nd['r'] - h['d'] / 2
                if g < MIN_WALL: F['R2 face node merged with a hole / pivot'].append(f'{n}: node at {tuple(round(x, 1) for x in nd["p0"])} vs {h["k"]} bore, wall {g:.1f}')
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                a, b = hs[i], hs[j]
                if abs(dot(a['w'], b['w'])) > 0.999 and coaxial(a, b, tol=0.05, gap=0.0): continue
                g = seg_dist(a['p0'], a['p1'], b['p0'], b['p1']) - a['d'] / 2 - b['d'] / 2
                if g < (MIN_SMALL if max(a['d'], b['d']) < 2.0 else MIN_WALL): F['R3 holes too close'].append(f'{n}: {a["k"]} / {b["k"]} wall {g:.2f} at {tuple(round(x, 1) for x in a["p0"])}')
    # ---- R4 connectivity
    E = collections.defaultdict(set)
    def link(a, b): E[a].add(b); E[b].add(a)
    for p in pins:
        for a in p['parts'][1:]: link(p['parts'][0], a)
    names = list(H)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if any(coaxial(x, y, tol=0.2, gap=0.5) for x in H[a] for y in H[b] if x['k'] not in PIVOT_K): link(a, b)
    balls = {n: [o['c'] for o in ops if o['op'] == 'sphere' and abs(o['r'] - rig.BALL_R * rig.SC) < 1e-4] for n, _, ops in V}
    socks = {n: [o['c'] for o in ops if o['op'] == 'cavity' and abs(o['r'] - rig.SOCK_CAV * rig.SC) < 1e-4] for n, _, ops in V}
    for a in balls:
        for b in socks:
            if any(norm(sub(x, y)) < 0.05 for x in balls[a] for y in socks[b]): link(a, b)
    for c in contacts or []:
        if c[2] < 0.05: link(c[0], c[1])
    seen, todo = {'Base'}, ['Base']
    while todo:
        x = todo.pop()
        for y in E[x] - seen: seen.add(y); todo.append(y)
    for n in names:
        if n not in seen: F['R4 floating (not connected to the Base)'].append(n)
    return F, pins

# ======================================================================== R6 tool access (fastener list for drc_fusion.py)
MODULES = [('jaw', ('Jaw', 'Servo_lip_c', 'Servo_gum', 'LipC', 'GumArm', 'HW_Pins_Jaw', 'HW_Pins_LipC', 'HW_Pins_GumArm')),
           ('base', ('Base', 'Servo_jaw', 'JawCrank', 'JawLink', 'JawCrank2', 'JawLink2', 'HW_Pins_JawCrank', 'Servo_lip_up', 'Servo_smile', 'LipUp', 'Smile', 'Gum', 'HW_Pins_Base', 'HW_Pins_LipUp', 'HW_Pins_Smile', 'HW_Pins_Gum')),
           ('core', ('Core', 'Servo_eye_pan', 'Servo_eye_tilt', 'PanArm', 'TieBar', 'TiltCrank', 'HW_Pins_TieBar')),
           ('eye', ('EyeFrame', 'Yoke', 'Eye', 'Lid', 'Servo_lid', 'TiltRod', 'HW_Pins_EyeFrame', 'HW_Pins_Yoke', 'HW_Pins_Eye', 'HW_Pins_Lid')),
           ('nose', ('Nose', 'Servo_nose', 'HW_Pins_Nose')),
           ('forehead', ('Forehead', 'GuideRods', 'Brow', 'Eyebrow', 'Servo_brow', 'HW_Pins_Brow', 'HW_Pins_Eyebrow')),
           ('cheek', ('Cheek',)), ('cortex', ('Cortex',))]
BENCH_ORDER = {'eye': ('Yoke', 'Eye_', 'HW_Pins_Eye_', 'EyeFrame', 'Servo_lid', 'HW_Pins_EyeFrame', 'EyeCap', 'Lid', 'TiltRod')}   # within-module fitting order
def bench_rank(n):
    for m, order in BENCH_ORDER.items():
        for i, p in enumerate(order):
            if n.startswith(p): return i
    return 99
def module(n):
    for i, (m, pre) in enumerate(MODULES):
        if any(n.startswith(p) for p in pre): return i
    return len(MODULES)

def fasteners(pins):
    V = list(variants()); H = {n: hole_list(ops) for n, _, ops in V}; out = []
    srv = {}
    for nm in rig.SERVOS:
        for sd in ([''] if nm in rig.CENTRAL else ['_L', '_R']):
            S, w, u, v = rig.servo_frame_mm(nm)
            if sd == '_R': S, w = rig.mir(S), rig.mir(w)
            srv['Servo_' + nm + sd] = (S, w)
    # screws: coaxial clusters of screw-type holes
    allh = [(n, h) for n in H for h in H[n] if h['k'] in ('m3-clr', 'm3-cb', 'insert', 'm2-pilot', 'm3-tf')]
    used = set()
    for i, (n, h) in enumerate(allh):
        if i in used: continue
        grp = [(n, h)]; used.add(i)
        for j in range(i + 1, len(allh)):
            if j not in used and coaxial(h, allh[j][1], tol=0.3, gap=1.0): grp.append(allh[j]); used.add(j)
        parts = sorted({x for x, _ in grp}); ks = {y['k'] for _, y in grp}
        w = h['w']; L = [dot(sub(e, h['p0']), w) for _, y in grp for e in (y['p0'], y['p1'])]
        a, b = add(h['p0'], mul(w, min(L))), add(h['p0'], mul(w, max(L)))
        ear_ins = False
        if ks == {'insert'} and len(parts) == 1:                         # v4m: big-servo ears screw into heat-set inserts (M3x8): an insert on the servo's ear-hole pattern
            s = min(srv, key=lambda k: norm(sub(srv[k][0], h['p0']))); base = s[6:-2] if s[-2:] in ('_L', '_R') else s[6:]; kk = rig.SERVO_KIND.get(base)
            if kk is not None and 'hole_span' in kk and abs(dot(w, srv[s][1])) > 0.99:
                S0, w0, u0, v0 = rig.servo_frame_mm(base); q = sub(h['p0'], S0); ua, va = dot(q, u0), dot(q, v0); eh = (kk['hole_span'] - kk['L']) / 2 * rig.SC
                ear_ins = abs(abs(va) - hw.MG996R_HOLES_V) < 0.6 and min(abs(ua - (-kk['shaft_off'] * rig.SC - eh)), abs(ua - ((kk['L'] - kk['shaft_off']) * rig.SC + eh))) < 0.6
        if ks <= {'m2-pilot', 'm3-tf'} or ear_ins:                       # servo ear screw: tool comes down the shaft side
            s = min(srv, key=lambda k: norm(sub(srv[k][0], h['p0'])))
            if norm(sub(srv[s][0], h['p0'])) > 45: continue
            S_, sw = srv[s]; base = s[6:-2] if s[-2:] in ('_L', '_R') else s[6:]; ew = rig.SERVO_KIND.get(base, rig.MICRO)['ear_w'][0] * rig.SC
            e = add(a, mul(sw, dot(sub(S_, a), sw) + ew))                # v4l: the bracket plate lies on the shaft side of the ears (bracket_ops), so the screw goes in through the
            out.append(dict(kind='servo ear screw', p=e, d=mul(sw, -1.0), r=2.0, L=50.0, need=30.0, parts=parts + [s], both=False, insert=ear_ins))   # ear from the BODY side: head on the ear's underside, driver alongside the body (was drawn / tested from the shaft side)
        elif 'm3-cb' in ks or 'm3-clr' in ks:
            cb = [y for _, y in grp if y['k'] == 'm3-cb']
            if cb: e = cb[0]['p1']; d = cb[0]['w']; both = False
            else:                                                        # no counterbore: the head sits at the clearance-hole end (the end away from the insert)
                clr = [y for _, y in grp if y['k'] == 'm3-clr']; ins = [y for _, y in grp if y['k'] == 'insert']; mid = lambda y: mul(add(y['p0'], y['p1']), 0.5)
                if clr and ins: hb = norm(sub(b, mid(clr[0]))) < norm(sub(a, mid(clr[0]))); both = False
                elif ins: hb = norm(sub(b, mid(ins[0]))) > norm(sub(a, mid(ins[0]))); both = False
                else: hb, both = True, True
                e, d = (b, w) if hb else (a, mul(w, -1.0))
            if norm(sub(a, e)) < norm(sub(b, e)): a, b = b, a            # b = head end, a = thread end (the pictures pull the screw out from b)
            out.append(dict(kind='M3 screw', p=e, d=d, r=2.0, L=60.0, need=25.0, parts=parts, both=both, a=a, b=b))   # hex key / ball driver
    grp = {n: g for n, g in ((n, p['group']) for n, p, _ in variants())}
    for p in pins:
        d = unit(sub(p['p1'], p['p0'])); gl = p['glue'][0] if p['glue'] else p['parts'][0]
        if grp.get(gl) == 'moving' and p.get('tag') != 'tilt': continue        # pre-glued into its (small, loose) part on the bench, then the run parts slide on
        out.append(dict(kind='pin', p=p['p1'], d=d, r=0.95, L=p['span'] + 15.0, need=p['span'] + 5.0, parts=p['parts'], both=True, a=p['p0'], b=p['p1']))
    for n in H:                                                   # horn centre screw through the arm's driver hole
        for h in H[n]:
            if h['k'] in ('horn-driver', 'driver'): out.append(dict(kind='horn screw', p=h['p1'], d=h['w'], r=2.0, L=50.0, need=30.0, parts=[n], both=True, a=h['p0'], b=h['p1']))
    for f in out:
        f['module'] = max(module(x) for x in f['parts']); f['bench'] = len({module(x) for x in f['parts']}) == 1
        sides = {x[-2:] for x in f['parts'] if x[-2:] in ('_L', '_R')}; f['side'] = sides.pop() if len(sides) == 1 else None
    return out

if __name__ == '__main__':
    fz = os.path.join(HERE, 'out', 'audit_fusion.json')
    con = json.load(open(fz))['contacts'] if os.path.exists(fz) else []
    F, pins = run(con)
    json.dump(dict(findings=F, pins=pins), open(os.path.join(HERE, 'out', 'drc.json'), 'w'), indent=1)
    # pins.json: modelled dowels, grouped by the part they are glued in (left + central variants; rig mirrors the right)
    by = collections.defaultdict(list); WASH = collections.defaultdict(list)
    OPS_ALL = {n: ops for n, _, ops in variants()}
    for p in pins:
        g = p['glue'][0] if p['glue'] else p['parts'][0]
        if g.endswith('_R'): continue
        a_, b_ = p['p0'], p['p1']
        if p.get('tag') == 'tilt':                   # eye tilt stub: pushed in from outside, sunk 0.9 under the eye surface
            out_ = abs(abs(a_[0]) - rig.EX * rig.SC) > abs(abs(b_[0]) - rig.EX * rig.SC)
            dd = unit(sub(b_, a_))
            if out_: a_ = add(a_, mul(dd, 0.9))
            else: b_ = sub(b_, mul(dd, 0.9))
        # R8 axial retention: a RUNNING part at a pin end could slide off -> Ø2 push-on retaining washer (pin +1.0 past it)
        if p.get('tag') not in ('tilt', 'captive') and tuple(p['parts']) not in SELF_RETAINED:
            dd = unit(sub(b_, a_)); iv = sorted(p['iv']); wends = []
            for end, (i0, i1, n, _) in (('lo', iv[0]), ('hi', iv[-1])):
                if n in p['glue']: continue
                m = material(OPS_ALL[n], p['o'], p['w'], i0, i1)
                if not m: continue
                face = m[0] if end == 'lo' else m[1]; sg = -1.0 if end == 'lo' else 1.0
                Pp = add(p['o'], mul(p['w'], face + sg * 0.6))
                if any(solid_at(ops, Pp) for k, ops in OPS_ALL.items() if k != n): continue      # a neighbour already stops it
                hit = washer_blocked(OPS_ALL, n, g, p['o'], p['w'], face, sg)
                if hit:                                                   # a neighbour passes within the washer envelope (some pose):
                    F['R8 neighbour-retained (no washer room)'].append(f"{'/'.join(p['parts'])} {end}: on {n}, by {hit}")
                    continue                                              # it is also the axial stop (gap < 1.4 < pin engagement)
                F['R8 retaining washer (push-on, Ø2)'].append(f"{'/'.join(p['parts'])} {end}: on {n}")
                w0 = add(p['o'], mul(p['w'], face + sg * 0.2)); w1 = add(p['o'], mul(p['w'], face + sg * 0.5))
                tip = add(p['o'], mul(p['w'], face + sg * 1.2))
                if end == 'lo': a_ = tip if dot(sub(a_, tip), dd) > 0 else a_
                else: b_ = tip if dot(sub(tip, b_), dd) > 0 else b_
                w1 = add(p['o'], mul(p['w'], face + sg * 1.0))            # v4n: printed collar, OD 5.0 x 0.8, glued on the pin end (push-on washers this small are hard to buy); inside the checked envelope
                WASH[g].append([w0, w1, 0.8, 'washer']); wends.append(end)
        if p.get('tag') == 'p3':                                         # v4n: 3 mm heavy pins are bought as stock steel dowels (no cutting): lengthen to the next stock length where there is room
            dd = unit(sub(b_, a_)); L0 = norm(sub(b_, a_)); L1 = min(x for x in (8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0) if x >= L0 - 0.05); ex = L1 - L0
            for ea, eb in ((0.0, ex), (ex, 0.0), (ex / 2, ex / 2), (None, None)):
                if ea is None:                                            # no room for the longer dowel: the shorter stock length, without its collar (the pin then ends about flush with the link)
                    L2 = max(x for x in (8.0, 10.0, 12.0, 14.0, 16.0) if x <= L0); cut_ = L0 - L2
                    if len(wends) == 1 and cut_ <= 1.0:
                        if wends[0] == 'hi': b_ = sub(b_, mul(dd, cut_))
                        else: a_ = add(a_, mul(dd, cut_))
                        WASH[g].pop(); F['p3 pin: shorter stock length, no collar'].append(f"{'/'.join(p['parts'])}: {L0:.2f} -> {L2:g}")
                    else: F['p3 pin: stock length does not fit'].append(f"{'/'.join(p['parts'])}: {L0:.2f} -> {L1:g}")
                    break
                if seg_free(OPS_ALL, g, sub(a_, mul(dd, ea)), a_) and seg_free(OPS_ALL, g, b_, add(b_, mul(dd, eb))):
                    a_, b_ = sub(a_, mul(dd, ea)), add(b_, mul(dd, eb)); break
        by[g].append([a_, b_, round(norm(sub(b_, a_)), 1)] + (['p3'] if p.get('tag') == 'p3' else []))
    for g, L in WASH.items(): by[g] += L
    json.dump(by, open(os.path.join(HERE, 'out', 'pins.json'), 'w'), indent=1)
    json.dump(dict(findings=F, pins=pins), open(os.path.join(HERE, 'out', 'drc.json'), 'w'), indent=1)
    FS = fasteners(pins); json.dump(FS, open(os.path.join(HERE, 'out', 'fasteners.json'), 'w'), indent=1)
    print('fasteners:', collections.Counter(f['kind'] for f in FS))
    L = sorted(round(x[2]) for v in by.values() for x in v if len(x) == 3)
    print('pins (left+central; x2 for mirrored parts):', collections.Counter(L))
    for k, v in F.items():
        print(f'{k}: {len(v)}')
        for x in v[:60 if not k.startswith('R8') else 0]: print('   ', x)
    print('pin axes:', len(pins))

