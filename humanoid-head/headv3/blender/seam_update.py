"""python3 blender/seam_update.py : exact check -> local seams (border pull-backs, plate_pulls.json) or small uniform lifts
(plate_planes.json, interior overlaps only).  Plate shells are never deformed.  Caps: seam pull 3.5 mm, uniform lift 1.5 mm."""
import json, math, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(H, 'out', 'blender')
PP, SK, MARGIN, CY, MM = 0.8, 1.0, 0.4, -40.0, math.pi / 180 * 80.0      # MM: mm per az degree on the layout plane
EDGE, R_PULL, PULL_MAX, LIFT_MAX = 7.0, 15.0, 3.5, 1.5
RANK = dict(GumUpper=1, Chin=2, SmileUp=3, Brow=4, SideCheek=4, LipLowC=4, LipLow=4, JawSide=5, LipUpC=5, LipUp=5, BrowC=5,
            SmileLow=6, UnderEye=6, Cheek=7, NoseBridge=8, NoseTip=9, Eyebrow=9)
J = lambda f: json.load(open(os.path.join(OUT, f)))
res, info, OL = J('plate_clearance.json'), J('plate_parts.json'), J('plate_outlines.json')
frames = {f['name']: f for f in json.load(open(os.path.join(H, 'out', 'blender_anim.json')))['frames']}
pulls = J('plate_pulls.json') if os.path.exists(os.path.join(OUT, 'plate_pulls.json')) else {}
planes = J('plate_planes.json') if os.path.exists(os.path.join(OUT, 'plate_planes.json')) else {}
def k0(k): return k[:-2] if k.endswith(('_L', '_R')) else k
def src(k): return k[:-2] + '_L' if k.endswith('_R') else k
def rest(w, k, fname):
    M = frames[fname]['M'].get(info['FP_' + k]['part'])
    if M:
        R = [[M[i][j] for j in range(3)] for i in range(3)]; d = [w[i] - M[i][3] for i in range(3)]
        w = [sum(R[j][i] * d[j] for j in range(3)) for i in range(3)]
    return abs(math.degrees(math.atan2(w[0], w[1] - CY))), w[2]
def edge(k, az, z):
    best = (1e9, None)
    for a2, z2 in OL[src(k)]:
        d = math.hypot((a2 - az) * MM, z2 - z)
        if d < best[0]: best = (d, (a2, z2))
    return best
def pull(k, p, need):
    L = pulls.setdefault(src(k), [])
    for q in L:
        if math.hypot((q[0] - p[0]) * MM, q[1] - p[1]) < 7.0: q[3] = round(min(PULL_MAX, q[3] + need), 2); return
    L.append([round(p[0], 2), round(p[1], 2), R_PULL, round(min(PULL_MAX, need), 2)])
def lift(k, need):
    c = info['FP_' + k]['c']; P = planes.setdefault(src(k), [0.0, 0.0, 0.0, c[0], c[1]]); P[0] = round(min(LIFT_MAX * 3, P[0] + min(LIFT_MAX, need)), 2)
n_seam = n_lift = 0
for a, b, d, fname, w4 in res:
    w = (w4[2], w4[3], w4[1]); ka = a[3:]
    if b.startswith('FP_'):
        kb = b[3:]; need = PP - d + MARGIN
        dn, up = (ka, kb) if RANK.get(k0(ka), 5) < RANK.get(k0(kb), 5) else (kb, ka)
        done = False
        for k in (dn, up):                       # seam on the lower plate's border, else on the upper's border
            e, p = edge(k, *rest(w, k, fname))
            if e < EDGE: pull(k, p, need); n_seam += 1; done = True; break
        if not done: lift(up, need); n_lift += 1
    else:
        need = SK - d + MARGIN; e, p = edge(ka, *rest(w, ka, fname))
        if e < EDGE: pull(ka, p, need); n_seam += 1
        else: lift(ka, need); n_lift += 1
json.dump(pulls, open(os.path.join(OUT, 'plate_pulls.json'), 'w'), indent=0)
json.dump(planes, open(os.path.join(OUT, 'plate_planes.json'), 'w'), indent=0)
print('SEAMS', n_seam, 'LIFTS', n_lift, '| max pull', max((q[3] for L in pulls.values() for q in L), default=0), '| lifts', {k: v[0] for k, v in planes.items()})
