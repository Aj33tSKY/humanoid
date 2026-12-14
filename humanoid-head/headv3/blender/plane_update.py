"""python3 blender/plane_update.py : exact check (plate_clearance.json) -> smooth per-plate layering planes (plate_planes.json).
Each L/centre plate carries ONE plane delta(az, z) = a + b (|az| - az_c) + c (z - z_c) about its own centre (az_c, z_c), so a plate
only ever rises / tilts as a whole -> shells stay clean.  Contact rules: plate-plate -> the higher-RANK plate takes the lift at the
contact; plate-skeleton -> the plate lifts.  Per round: least-squares plane through (contacts: need) + (centre: 0), then raised so
every contact gets its need; slopes capped."""
import json, math, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(H, 'out', 'blender')
CLR_PP, CLR_SK, MARGIN, CY, BMAX, CMAX = 1.2, 1.0, 0.4, -40.0, 0.22, 0.16
RANK = dict(GumUpper=1, Chin=2, SmileUp=3, Brow=4, SideCheek=4, LipLowC=4, LipLow=4, JawSide=5, LipUpC=5, LipUp=5, BrowC=5,
            SmileLow=6, Cheek=7, NoseBridge=8, NoseTip=9, Eyebrow=9)
res = json.load(open(os.path.join(OUT, 'plate_clearance.json'))); info = json.load(open(os.path.join(OUT, 'plate_parts.json')))
frames = {f['name']: f for f in json.load(open(os.path.join(H, 'out', 'blender_anim.json')))['frames']}
PF = os.path.join(OUT, 'plate_planes.json'); planes = json.load(open(PF)) if os.path.exists(PF) else {}
def k0(k): return k[:-2] if k.endswith(('_L', '_R')) else k
def src(k): return k[:-2] + '_L' if k.endswith('_R') else k
def rest(w, part, fname):
    M = frames[fname]['M'].get(part)
    if M:
        R = [[M[i][j] for j in range(3)] for i in range(3)]; d = [w[i] - M[i][3] for i in range(3)]
        w = [sum(R[j][i] * d[j] for j in range(3)) for i in range(3)]
    return abs(math.degrees(math.atan2(w[0], w[1] - CY))), w[2]
C = {}
for a, b, d, fname, w4 in res:
    w = (w4[2], w4[3], w4[1])
    if b.startswith('FP_'):
        ka, kb = a[3:], b[3:]; up = ka if RANK.get(k0(ka), 5) >= RANK.get(k0(kb), 5) else kb; need = CLR_PP - d + MARGIN
    else: up = a[3:]; need = CLR_SK - d + MARGIN
    az, z = rest(w, info['FP_' + up]['part'], fname); C.setdefault(src(up), []).append((az, z, need))
for k, pts in C.items():
    azc, zc = info['FP_' + k]['c']
    # least squares a + b dx + c dz through contacts (need) and the centre (0, weight 1)
    rows = [(1.0, az - azc, z - zc, n) for az, z, n in pts] + [(1.0, 0.0, 0.0, 0.0)]
    import itertools
    S = [[sum(r[i] * r[j] for r in rows) + (1e-3 if i == j else 0) for j in range(3)] for i in range(3)]; y = [sum(r[i] * r[3] for r in rows) for i in range(3)]
    def solve(A, b):                                  # 3x3 Gauss
        A = [row[:] + [bb] for row, bb in zip(A, b)]
        for i in range(3):
            p = max(range(i, 3), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]
            for r in range(3):
                if r != i: f = A[r][i] / A[i][i]; A[r] = [x - f * yv for x, yv in zip(A[r], A[i])]
        return [A[i][3] / A[i][i] for i in range(3)]
    a0, b0, c0 = solve(S, y); b0 = max(-BMAX, min(BMAX, b0)); c0 = max(-CMAX, min(CMAX, c0))
    a0 += max(0.0, max(n - (a0 + b0 * (az - azc) + c0 * (z - zc)) for az, z, n in pts))     # every contact gets its need
    P = planes.get(k, [0.0, 0.0, 0.0, azc, zc]); P[0] += a0; P[1] = max(-BMAX, min(BMAX, P[1] + b0)); P[2] = max(-CMAX, min(CMAX, P[2] + c0)); P[3], P[4] = azc, zc
    planes[k] = [round(x, 3) for x in P]
json.dump(planes, open(PF, 'w'), indent=0)
print('PLANES', {k: v[:3] for k, v in planes.items()})
