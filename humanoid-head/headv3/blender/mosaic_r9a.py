"""Face-plate MOSAIC (v4 round 9): the face is tiled by plates that share vertices, so there are no voids; every shared edge
gets a seam sized from the real motion of the two bones that carry the plates (all key poses), never by hand.

  layout plane: (az deg about x=0,y=CY ; z mm), left side (az > 0).  'name~' = the mirror (-az) of vertex 'name'.
  seam(edge) = max(MIN_SEAM, max closing of the two plates across the edge over all poses + AIR); same part: SAME_SEAM.
  closing = (motion of plate A's edge point - motion of plate B's edge point) . (surface normal of the edge, A -> B).
Plates on one bone and in free edges (eye opening, mouth, outer border) get no offset.
Shapes follow the reference (reference_material/Screenshot 2026-12-14 at 14.55.59.png): big faceted pieces, pointed tips."""
import math
import numpy as np

S = 's'
import os, json
_XF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'blender', 'mosaic_extra.json')
EXTRA = json.load(open(_XF)) if os.path.exists(_XF) else {}      # {'A-B' edge (left-side names): extra mm}
MIN_SEAM, SAME_SEAM, AIR = 2.4, 1.6, 1.0
OVL_T, OVL_EXT, DROP, FADE = 3.5, -1.2, 3.6, 8.0     # closing above OVL_T -> overlap: under plate tucks OVL_EXT under the top one and
                                                    # steps DROP deeper across the band the top plate sweeps (closing + 2), fading over FADE
RANK = dict(GumUpper=1, Chin=2, SmileUp=3, Brow=4, SideCheek=5, LipLowC=4, LipLow=4, JawSide=5, LipUpC=5, LipUp=5, BrowC=5,
            SmileLow=8, UnderEye=7, Cheek=7, NoseBridge=8, NoseTip=9, Eyebrow=9)   # higher = on top
def rank(k): return RANK[k[:-2] if k.endswith(('_L', '_R')) else k]

V = dict(   # ---- vertices (az, z[, S])
 # forehead / brow
 FT=(19, 100), F2=(52, 98), F3=(78, 90), F4=(88, 62), F5=(90, 30), T1=(87, 12, S),
 BC1=(21, 72), E2=(15, 53), E1=(6, 45), EI=(5, 30), G0=(0, 24.5, S),
 E3=(30, 55.5), E4=(44, 53.5), E5=(57, 47.5), E6=(68, 36),
 OC=(75, 10, S), OC2=(73, 15, S),                                   # outer eye corner: brow ridge, forehead tail, under-eye and cheek meet here
 E8=(64, 22.5), E9=(54, 27.5), E10=(42, 29), E11=(30, 27.5), E12=(18, 25), E13=(9.5, 22),
 # nose
 NT=(6, 22.5), NB1=(10, 4), NB2=(11, -16), NB3=(11.5, -33), TP1=(13, -45), TP2=(13, -56), TP3=(6, -62),
 # under eye / cheek
 UI=(22, 2, S), U1=(31, -13), U2=(38, -19), U3=(47, -21.5), U4=(57, -18.5), U5=(66, -9),
 C1=(25, -16), C2=(31, -32), C3=(39, -38), C4=(47, -33), C5=(56, -25), C6=(66, -19),
 K1=(91, -8), CB1=(91, -50, S), CB2=(64, -51),
 # smile
 SW=(19, -41, S), SW2=(27, -37), SU1=(50, -47), SU2=(54, -62), SU3=(51, -80), SU4=(44, -95, S),
 SL1=(20, -61), SL2=(27, -77), SL3=(34, -60), SL4=(37, -76), SL5=(37.5, -90, S),
 SC1=(95, -72), SC2=(92, -100), SC3=(79, -118, S),
 # mouth
 UL1=(6, -89.5), MC=(28, -88, S), MCL=(25.5, -88.5, S), MC2=(31, -96), GU6=(30, -112), LL1=(6, -95.5), LLT=(24, -96.5, S), LL3=(21, -112), LL2=(6, -117),
 GU3=(61, -101), GU4=(62, -114), GU5=(47, -121, S),
 # chin / jaw
 CH1=(30, -118), CH2=(33, -134), CH3=(28, -158), CH4=(14, -170),
 JS1=(93, -121), JS2=(100, -146), JS3=(72, -164, S),
)

def _c(*names):                                    # centre plate: left half listed top->bottom, mirrored back up
    return list(names) + [n + '~' for n in reversed(names) if not n.startswith('G0')]

P = dict(   # ---- plates: part + vertex loop (+ lift spec, fit degree)
 BrowC=dict(part='BrowCSlider', lift=0.5, v=['FT~', 'FT', 'BC1', 'E2', 'E1', 'EI', 'NT', 'NT~', 'EI~', 'E1~', 'E2~', 'BC1~']),
 Brow_L=dict(part='BrowSlider_L', lift=dict(base=0.3, az=[(62, 4.0), (46, 0.0)]),
     v=['FT', 'F2', 'F3', 'F4', 'F5', 'T1', 'OC', 'OC2', 'E6', 'E5', 'E4', 'E3', 'E2', 'BC1']),
 Eyebrow_L=dict(part='Eyebrow_L', lift=dict(base=1.0, az=[(60, 1.5), (40, 0.0)]),
     v=['E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'OC2', 'E8', 'E9', 'E10', 'E11', 'E12', 'E13', 'NT', 'EI']),
 NoseBridge=dict(part='NoseBridge', lift=dict(base=1.0, z=[(4, 2.9), (-10, 0.0)]), deg=2,
     v=['NT~', 'NT', 'NB1', 'NB2', 'NB3', 'NB3~', 'NB2~', 'NB1~']),
 NoseTip=dict(part='NoseTip', lift=1.2, deg=2, v=['NB3~', 'NB3', 'TP1', 'TP2', 'TP3', 'TP3~', 'TP2~', 'TP1~']),
 UnderEye_L=dict(part='Cheek_L', deg=4, lift=dict(base=0.5, az=[(29, 3.6), (36, 0.0)]),   # under-eye crescent wrapping down beside the nose
     v=['E13', 'E12', 'UI', 'U1', 'U2', 'U3', 'U4', 'U5', 'OC', 'C6', 'C5', 'C4', 'C3', 'C2', 'SW2', 'SW', 'TP1', 'NB3', 'NB2', 'NB1', 'NT']),
 Cheek_L=dict(part='Cheek_L', deg=4, lift=1.0, v=['OC', 'T1', 'K1', 'CB1', 'CB2', 'SU1', 'C4', 'C5', 'C6']),   # outer cheekbone
 SmileLow_L=dict(part='SmileLow_L', lift=1.2, v=['SW', 'SW2', 'SL3', 'SL4', 'SL5', 'MC', 'MCL', 'SL2', 'SL1', 'TP2', 'TP1']),
 SmileUp_L=dict(part='SmileUp_L', lift=0.0, v=['SW2', 'C2', 'C3', 'C4', 'SU1', 'SU2', 'SU3', 'SU4', 'SL5', 'SL4', 'SL3']),
 SideCheek_L=dict(part='SmileArm_L', lift=0.0, v=['CB2', 'CB1', 'SC1', 'SC2', 'SC3', 'GU4', 'GU3', 'SU3', 'SU2', 'SU1']),
 GumUpper_L=dict(part='GumUpper_L', lift=0.5, v=['MC', 'SL5', 'SU4', 'SU3', 'GU3', 'GU4', 'GU5', 'CH1', 'GU6', 'MC2']),   # stops at the lip corners (lip lever behind)
 LipUpC=dict(part='LipUpLever', deg=1, lift=dict(base=0.2, z=[(-66, -0.4), (-89, 0.6)]), v=['TP3~', 'TP3', 'UL1', 'UL1~']),
 LipUp_L=dict(part='LipUpLever', deg=1, lift=dict(base=0.0, z=[(-66, -0.4), (-89, 0.6)]), v=['TP3', 'TP2', 'SL1', 'SL2', 'MCL', 'UL1']),
 LipLowC=dict(part='LipCLever', deg=2, lift=dict(base=0.2, z=[(-94, 1.6), (-104, 0.4)]), v=['LL1~', 'LL1', 'LL2', 'LL2~']),
 LipLow_L=dict(part='LipCLever', deg=2, lift=dict(base=0.5, z=[(-94, 1.6), (-104, 0.4)]), v=['LL1', 'LLT', 'LL3', 'LL2']),
 Chin=dict(part='Jaw', lift=dict(base=2.0, z=[(-118, 1.6), (-142, 0.0)], bulge=(-145, 26, 2.5)),
     v=['LL2~', 'LL2', 'LL3', 'CH1', 'CH2', 'CH3', 'CH4', 'CH4~', 'CH3~', 'CH2~', 'CH1~', 'LL3~']),
 JawSide_L=dict(part='Jaw', lift=1.0, v=['CH1', 'GU5', 'GU4', 'SC3', 'JS1', 'JS2', 'JS3', 'CH3', 'CH2']),
)

def vert(n):
    m = n.endswith('~'); q = V[n.rstrip('~')]
    return ((-q[0],) + tuple(q[1:])) if m else q
def swap(n): return n[:-1] if n.endswith('~') else n + '~'

def plates():
    """all plates (L, mirrored R, centre) -> {key: dict(part, verts=[names], ...)}"""
    out = {}
    for k, d in P.items():
        out[k] = dict(d, verts=list(d['v']))
        if k.endswith('_L'):
            part = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            out[k[:-2] + '_R'] = dict(d, part=part, verts=[swap(n) for n in reversed(d['v'])])
    return out

def edges(PL):
    """{frozenset(a, b): [(plate, i)]} for every outline edge"""
    E = {}
    for k, d in PL.items():
        vs = d['verts']
        for i in range(len(vs)):
            E.setdefault(frozenset((vs[i], vs[(i + 1) % len(vs)])), []).append((k, i))
    return E

def seams(PL, surf, frames, n_s=9):
    """surf(az, z) -> (point, normal) on the guide (numpy).  frames: [{'name', 'M': {part: 4x4}}].
    -> {frozenset edge: (width_mm, closing_mm, worst_frame)} for shared edges"""
    E = edges(PL); out = {}
    for key, users in E.items():
        if len(users) != 2: continue
        (ka, ia), (kb, ib) = users; A, B = PL[ka], PL[kb]
        x = EXTRA.get('-'.join(sorted(n.rstrip('~') for n in key)), 0.0)                # feedback from check_plates (mosaic_update.py)
        if A['part'] == B['part']: out[key] = (SAME_SEAM + x, 0.0, '-'); continue
        a0, a1 = vert(A['verts'][ia]), vert(A['verts'][(ia + 1) % len(A['verts'])])
        ca = np.mean([vert(n)[:2] for n in A['verts']], 0)                      # plate A centroid (layout)
        worst = (0.0, '-')
        for t in np.linspace(0.08, 0.92, n_s):
            az, z = a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t
            p, ns = surf(az, z); p2, _ = surf(az + (a1[0] - a0[0]) * 0.02, z + (a1[1] - a0[1]) * 0.02)
            tg = p2 - p; tg /= np.linalg.norm(tg); ne = np.cross(ns, tg); ne /= np.linalg.norm(ne)
            pc, _ = surf(*ca)
            if np.dot(ne, p - pc) < 0: ne = -ne                                    # A -> B (away from A's centre)
            for f in frames:
                MA = np.array(f['M'].get(A['part'], np.eye(4))); MB = np.array(f['M'].get(B['part'], np.eye(4)))
                for dz in (1.0, -1.0, -3.0):                                       # plate front .. back (lifted plates)
                    q = p + ns * dz
                    d = (MA[:3, :3] @ q + MA[:3, 3]) - (MB[:3, :3] @ q + MB[:3, 3])
                    c = float(np.dot(d, ne))
                    if c > worst[0]: worst = (c, f['name'])
        if worst[0] > OVL_T:
            top, under = (ka, kb) if rank(ka) >= rank(kb) else (kb, ka)
            out[key] = (MIN_SEAM, worst[0], worst[1], top, under, x)
        else: out[key] = (max(MIN_SEAM, worst[0] + AIR) + x, worst[0], worst[1])
    # a pair of plates that overlaps anywhere overlaps along its whole shared border (one top plate, one band)
    pair = {}
    for key, v in out.items():
        if len(v) > 3: pair.setdefault(frozenset((v[3], v[4])), (v[3], v[4], v[1]))
    for key, v in list(out.items()):
        if len(v) > 3 or len(E[key]) != 2: continue
        pr = frozenset(k for k, _ in E[key])
        if pr in pair:
            top, under, c = pair[pr]; x = EXTRA.get('-'.join(sorted(n.rstrip('~') for n in key)), 0.0)
            out[key] = (MIN_SEAM, max(v[1], OVL_T), v[2], top, under, x)
    return out

def outline(d, W, rscale):
    """plate vertex loop -> inset loop [(az, z[, S])]: each edge moved inward by half its seam (free edges: 0).
    rscale(az, z): surface mm per layout az-degree (so seams are true mm on the face)"""
    vs = d['verts']; n = len(vs); Q = [vert(x) for x in vs]
    P2 = np.array([[q[0], q[1]] for q in Q], float)
    area = 0.5 * sum(P2[i, 0] * P2[(i + 1) % n, 1] - P2[(i + 1) % n, 0] * P2[i, 1] for i in range(n)); sg = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        a, b = P2[i], P2[(i + 1) % n]; e = W.get(frozenset((vs[i], vs[(i + 1) % n])), (0.0,)); w = e[0] / 2
        if len(e) > 3 and e[4] == d['key']: w = -OVL_EXT                        # under plate of an overlap: tucks under the top plate
        m = (a + b) / 2; k = rscale(*m)                                            # mm per az degree here
        A_, B_ = np.array([a[0] * k, a[1]]), np.array([b[0] * k, b[1]])            # local mm frame
        t = (B_ - A_) / np.linalg.norm(B_ - A_); nrm = sg * np.array([-t[1], t[0]])  # inward
        lines.append((A_ + nrm * w, t, k))
    out = []
    for i in range(n):
        (p1, t1, k1), (p0, t0, k0) = lines[i], lines[i - 1]
        k = (k0 + k1) / 2
        # intersect the two offset lines (in each line's own scale: re-express in this vertex's scale)
        P0 = np.array([p0[0] / k0 * k, p0[1]]); P1 = np.array([p1[0] / k1 * k, p1[1]])
        T0 = np.array([t0[0] / k0 * k, t0[1]]); T1 = np.array([t1[0] / k1 * k, t1[1]])
        M = np.array([T0, -T1]).T
        if abs(np.linalg.det(M)) < 1e-6: X = (P0 + P1) / 2
        else:
            s_, _ = np.linalg.solve(M, P1 - P0); X = P0 + T0 * s_
            if np.linalg.norm(X - P2[i] * [k, 1]) > 12.0: X = (P0 + P1) / 2          # very sharp tip: don't run away
        out.append((float(X[0] / k), float(X[1])) + tuple(Q[i][2:]))
    return out

def dips(k, d, W):
    """overlaps where plate k is the TOP plate -> [(az0, z0, az1, z1, band_mm, -DROP)] for plates.lift_field: the top plate
    steps out by DROP over the band it sweeps across its neighbour (stepping the under plate in would drive it into the skeleton)"""
    vs = d['verts']; out = []
    for i in range(len(vs)):
        e = W.get(frozenset((vs[i], vs[(i + 1) % len(vs)])))
        if e and len(e) > 3 and e[3] == k:
            a, b = vert(vs[i]), vert(vs[(i + 1) % len(vs)]); out.append((a[0], a[1], b[0], b[1], min(e[1], 14.0) + 2.0 + 2 * e[5], -(DROP + e[5])))
    return out
