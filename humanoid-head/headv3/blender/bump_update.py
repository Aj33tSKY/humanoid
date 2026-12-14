"""python3 blender/bump_update.py : turn the exact check (out/blender/plate_clearance.json) into layering bumps.
plate-plate: the higher-RANK plate gets a smooth lift at the contact (in its own rest layout coords); plate-skeleton: the plate lifts.
Bumps merge into the nearest existing one (few broad lifts).  Writes out/blender/plate_bumps.json; prints remaining count."""
import json, math, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(H, 'out', 'blender')
CLR_PP, CLR_SK, MARGIN, GAIN, RA, RZ, CY = 1.2, 1.0, 0.4, 1.3, 7.0, 10.0, -40.0
RANK = dict(GumUpper=1, Chin=2, SmileUp=3, Brow=4, SideCheek=4, LipLowC=4, LipLow=4, JawSide=5, LipUpC=5, LipUp=5, BrowC=5,
            SmileLow=6, Cheek=7, NoseBridge=8, NoseTip=9, Eyebrow=9)
res = json.load(open(os.path.join(OUT, 'plate_clearance.json'))); parts = json.load(open(os.path.join(OUT, 'plate_parts.json')))
frames = {f['name']: f for f in json.load(open(os.path.join(H, 'out', 'blender_anim.json')))['frames']}
BF = os.path.join(OUT, 'plate_bumps.json'); bumps = json.load(open(BF)) if os.path.exists(BF) else {}
def key(n): return n[3:]
def k0(k): return k[:-2] if k.endswith(('_L', '_R')) else k
def src(k): return k[:-2] + '_L' if k.endswith('_R') else k
def rest_azz(w, part, fname):
    M = frames[fname]['M'].get(part)
    if not M: x, y, z = w
    else:                                           # inverse rigid transform
        R = [[M[i][j] for j in range(3)] for i in range(3)]; t = [M[i][3] for i in range(3)]
        d = [w[i] - t[i] for i in range(3)]; x, y, z = (sum(R[j][i] * d[j] for j in range(3)) for i in range(3))
    return abs(math.degrees(math.atan2(x, y - CY))), z
def bump(k, az, z, amp):
    B = bumps.setdefault(src(k), [])
    near = [b for b in B if abs(b[0] - az) < RA * 0.5 and abs(b[1] - z) < RZ * 0.5 and b[4] > 0]
    if near: near[0][4] = round(near[0][4] + amp, 2)
    else: B.append([round(az, 2), round(z, 2), RA, RZ, round(amp, 2)])
n = 0
for a, b, d, fname, w4 in res:
    w = (w4[2], w4[3], w4[1])
    if b.startswith('FP_'):
        ka, kb = key(a), key(b); up = ka if RANK.get(k0(ka), 5) >= RANK.get(k0(kb), 5) else kb
        need = CLR_PP - d + MARGIN; az, z = rest_azz(w, parts['FP_' + up], fname)
    else:
        up = key(a); need = CLR_SK - d + MARGIN; az, z = rest_azz(w, parts[a], fname)
    bump(up, az, z, min(2.5, GAIN * need)); n += 1
json.dump(bumps, open(BF, 'w'), indent=0); print('UPDATE', n, 'contacts ->', sum(len(v) for v in bumps.values()), 'bumps')
