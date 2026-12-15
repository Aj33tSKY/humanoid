"""out/mv/venv/bin/python blender/lid_fast.py [--drop TieBar,Forehead] [--side out] [--plot]      (seconds; no Blender)
Single-servo eyelid search on occupancy grids built from out/gen/lid_tris.npz (blender/lid_cache.py, once per skeleton change).
One horn with two pins drives the upper and the lower lid through two rods. Everything is checked in 2D per x-layer:
rods, horn lobes, levers, pins and the servo body against every part (pan/tilt extremes), against each other and against the lid shells.
--drop: parts to ignore (what-if: that part gets moved or relieved).  --side out: mechanism on the outer ears.  Units: model (x 1.2 = mm)."""
import sys, os, math, time, json, itertools
import numpy as np, cv2
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, H); GEN = os.path.join(H, 'out', 'gen')
import rig
t00 = time.time(); RES = 0.5; EX = rig.EX
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
DROP = set(filter(None, (arg('--drop', '') or '').split(','))); SIDE = -1 if arg('--side') == 'out' else 1
OLD = ('Servo_lid', 'LidUpArm', 'LidUpRod', 'LidLowArm', 'LidLowRod', 'LidUp_', 'LidLow_')        # replaced by the new drive / checked analytically
# ---------------------------------------------------------------- occupancy grids (cached)
def voxels():
    src = os.path.join(GEN, 'lid_tris.npz'); dst = os.path.join(GEN, 'lid_vox.npz')
    if os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(src):
        z = np.load(dst); return z['LO'], {k: np.unpackbits(z[k]).reshape(z['shape']).astype(bool) for k in z.files if k not in ('LO', 'shape')}
    z = np.load(src); LO, HI = z['LO'], z['HI']; n = np.ceil((HI - LO) / RES).astype(int); out = {}
    for k in z.files:
        if k in ('LO', 'HI'): continue
        T = (z[k].astype(np.float64) - LO) / RES - 0.5 + np.array([0, 1e-4, 2.3e-4]); D = np.zeros(n, np.int16)       # cell-centre coordinates (tiny shift: no ties)
        A, B, C = T[:, 0], T[:, 1], T[:, 2]; nx = np.cross(B - A, C - A)[:, 0]
        for a, b, c, s in zip(A, B, C, nx):
            if abs(s) < 1e-9: continue
            y0, y1 = max(0, math.ceil(min(a[1], b[1], c[1]))), min(n[1] - 1, math.floor(max(a[1], b[1], c[1])))
            z0, z1 = max(0, math.ceil(min(a[2], b[2], c[2]))), min(n[2] - 1, math.floor(max(a[2], b[2], c[2])))
            if y1 < y0 or z1 < z0: continue
            Y, Z = np.mgrid[y0:y1 + 1, z0:z1 + 1]
            w0 = ((b[1] - a[1]) * (Z - a[2]) - (b[2] - a[2]) * (Y - a[1])) / s; w1 = ((c[1] - b[1]) * (Z - b[2]) - (c[2] - b[2]) * (Y - b[1])) / s; w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            X = (w1 * a[0] + w2 * b[0] + w0 * c[0])[m]; ix = np.clip(np.ceil(X), 0, n[0]).astype(int); ok = ix < n[0]
            np.add.at(D, (ix[ok], Y[m][ok], Z[m][ok]), 1 if s > 0 else -1)
        out[k] = np.cumsum(D, axis=0) != 0
    np.savez_compressed(dst, LO=LO, shape=n, **{k: np.packbits(v) for k, v in out.items()})
    return LO, out
LO, VOX = voxels(); NX, NY, NZ = next(iter(VOX.values())).shape
PARTS = [k for k in VOX if not k.startswith(OLD) and k not in DROP and not any(k.startswith(d) for d in DROP)]
def xi(d0, d1):
    a, b = sorted((EX - SIDE * d0, EX - SIDE * d1)); return max(0, int((a - LO[0]) / RES)), min(NX, int(math.ceil((b - LO[0]) / RES)))
_DM = {}
def dmap(d0, d1, skip=()):
    """distance (model units) from each (y, z) to the nearest occupied cell within the x-layer d0..d1 (|dx| from the eye centre, on the working side)"""
    key = (round(d0, 2), round(d1, 2), tuple(skip))
    if key not in _DM:
        i0, i1 = xi(d0, d1); occ = np.zeros((NY, NZ), bool)
        for k in PARTS:
            if not any(k.startswith(s) for s in skip): occ |= VOX[k][i0:i1].any(0)
        _DM[key] = cv2.distanceTransform((~occ).astype(np.uint8), cv2.DIST_L2, 5) * RES
    return _DM[key]
def look(dm, P):
    """clearance at points P[..., 2] = (y, z)"""
    iy = np.clip(((P[..., 0] - LO[1]) / RES).astype(int), 0, NY - 1); iz = np.clip(((P[..., 1] - LO[2]) / RES).astype(int), 0, NZ - 1); return dm[iy, iz]
def seg_clear(dm, A, B, n=14):
    t = np.linspace(0, 1, n)[:, None]; return look(dm, A[..., None, :] * (1 - t) + B[..., None, :] * t).min(-1)
def who(d0, d1, A, B, r):
    """names of the parts within r of segment A-B in that layer (for the report)"""
    i0, i1 = xi(d0, d1); out = []
    for k in PARTS:
        occ = VOX[k][i0:i1].any(0)
        if occ.any() and seg_clear(cv2.distanceTransform((~occ).astype(np.uint8), cv2.DIST_L2, 5) * RES, np.array(A), np.array(B)) < r: out.append(k)
    return out
# ---------------------------------------------------------------- mechanism
N = 8; CLR = 0.45; ROD_HW, LEV_HW, PIN_R, ARM_HW = 2.1, 3.0, 1.7, 3.0       # half widths (5 mm rods, Ø2 pins with a 4 mm spacer); clearance 0.55 mm
CLOSE = {'U': rig.UL_CLOSE, 'L': rig.LL_CLOSE}; EAR = {'U': rig.X_UL_EAR, 'L': rig.X_LL_EAR}
BAND = {'U': (rig.UL_R, rig.UL_OPEN, rig.X_UL_EAR[1]), 'L': (rig.LL_R, rig.LL_OPEN, rig.X_LL_EAR[1])}      # lid shell: radii, angular span at rest, |dx| reach
k = rig.MICRO; BODY = (-k['shaft_off'] - 0.5, k['L'] - k['shaft_off'] + 0.5, k['W'] / 2 + 0.4); EARS = (k['ear_span'] - k['L']) / 2; BODY_LEN = 23.6
def e(a): a = np.radians(a); return np.stack([np.cos(a), np.sin(a)], -1)
def chain(O, stroke, R, a0, lobe, which):
    """arrays over (lever angle a0, lobe direction): arm radius, rod length, lever pin P[k], horn pin T[k], lever rotation[k], transmission, ok"""
    a0, lobe = np.meshgrid(np.asarray(a0, float), np.asarray(lobe, float), indexing='ij'); O = np.asarray(O, float)
    P0 = R * e(a0); P1 = R * e(a0 + CLOSE[which]); e0, e1 = e(lobe), e(lobe + stroke)
    den = 2 * (((O - P0) * e0).sum(-1) - ((O - P1) * e1).sum(-1)); r = ((O - P1) ** 2).sum(-1) - ((O - P0) ** 2).sum(-1)
    with np.errstate(all='ignore'):
        r = r / den; L = np.linalg.norm(O + r[..., None] * e0 - P0, axis=-1)
        ph = lobe[..., None] + stroke * np.linspace(0, 1, N + 1); T = O + r[..., None, None] * e(ph)                 # [a, l, k, 2]
        D = np.linalg.norm(T, axis=-1); u = T / D[..., None]; a = (R * R - L[..., None] ** 2 + D * D) / (2 * D); h2 = R * R - a * a
        pr = np.stack([-u[..., 1], u[..., 0]], -1); sg = np.sign((u[..., 0, 0] * P0[..., 1] - u[..., 0, 1] * P0[..., 0]))[..., None, None]
        P = a[..., None] * u + sg * np.sqrt(np.maximum(h2, 0))[..., None] * pr
        rot = np.degrees(np.arctan2(P[..., 1], P[..., 0])) - a0[..., None]; rot = (rot + 180) % 360 - 180
        rod = (T - P) / L[..., None, None]; lev = P / R; arm = (T - O) / r[..., None, None]
        tr = np.degrees(np.arcsin(np.clip(np.minimum(np.abs(rod[..., 0] * lev[..., 1] - rod[..., 1] * lev[..., 0]), np.abs(rod[..., 0] * arm[..., 1] - rod[..., 1] * arm[..., 0])), 0, 1))).min(-1)
        ok = np.isfinite(r) & (r > 7.0) & (r < 20.0) & (h2.min(-1) > 0) & (np.abs(rot[..., -1] - CLOSE[which]) < 1.0) & (np.abs(rot[..., 0]) < 0.5) & (tr > 30)
    return dict(r=r, L=L, P=P, T=T, rot=rot, tr=tr, ok=ok, a0=a0, lobe=lobe)
def band_gap(Pts, hw, rotk, other, d0, d1):
    """clearance of points (radius hw) to the OTHER lid's shell where the layer d0..d1 lies inside its reach; Pts [..., k, m, 2], rotk [k]"""
    (r0, r1), (t0, t1), reach = BAND[other]
    if min(d0, d1) > reach: return np.full(Pts.shape[:-3], 99.0)
    rad = np.linalg.norm(Pts, axis=-1); ang = np.degrees(np.arctan2(Pts[..., 1], Pts[..., 0])) - rotk[:, None]; mid = (t0 + t1) / 2
    da = np.abs((ang - mid + 180) % 360 - 180) - (t1 - t0) / 2; g = np.maximum(np.maximum(r0 - rad, rad - r1), np.radians(np.maximum(da, 0)) * rad) - hw
    return g.min((-1, -2))
def pt_seg(P, A, B):
    v = B - A; w = P - A; t = np.clip((w * v).sum(-1) / np.maximum((v * v).sum(-1), 1e-9), 0, 1); return np.linalg.norm(w - t[..., None] * v, axis=-1)
def evaluate(O, stroke, lay, RU=18.0, RL=22.0, angU=range(95, 176, 10), angL=range(95, 266, 10), lobes=range(0, 360, 15), skipA=('EyeFrame',)):
    """lay: dict arm=(d0,d1), U=(d0,d1) rod plane, L=(d0,d1) rod plane. Returns list of dict candidates for this servo position."""
    O = np.asarray(O, float); out = []; el = {}
    for w, R, angs in (('U', RU, angU), ('L', RL, angL)):
        c = chain(O, stroke, R, list(angs), list(lobes), w); rd = lay[w]; ld = EAR[w]; g = np.full(c['ok'].shape, 99.0)
        if not c['ok'].any(): return []
        P, T = c['P'], c['T']; t = np.linspace(0, 1, 10)[:, None]
        g = np.minimum(g, seg_clear(dmap(*rd), P, T).min(-1) - ROD_HW)                                         # rod
        g = np.minimum(g, seg_clear(dmap(*lay['arm'], skip=skipA), np.broadcast_to(O, T.shape), T).min(-1) - ARM_HW)       # horn lobe (the wall behind it gets a recess)
        g = np.minimum(g, seg_clear(dmap(*ld), P * (6.5 / R), P).min(-1) - LEV_HW)                             # lever outside its pivot boss
        g = np.minimum(g, look(dmap(min(rd[0], ld[0]), max(rd[1], ld[1])), P).min(-1) - PIN_R)                 # lever pin + spacer through the layers between
        g = np.minimum(g, look(dmap(min(rd[0], lay['arm'][1]), max(rd[0], lay['arm'][1]) + 0.01), T).min(-1) - PIN_R)      # horn pin + spacer
        oth = 'L' if w == 'U' else 'U'; rk = np.linspace(0, CLOSE[oth], N + 1)                                 # other lid's shell (in step within a few %)
        S = P[..., None, :] * (1 - t) + T[..., None, :] * t
        g = np.minimum(g, band_gap(S, ROD_HW, rk, oth, *rd)); own = np.linspace(0, CLOSE[w], N + 1)
        g = np.minimum(g, band_gap(S, ROD_HW, own, w, *rd))                                                    # and its own shell (rod end must sit outside the band)
        g = np.minimum(g, band_gap((P[..., None, :] * (6.5 / R) * (1 - t) + P[..., None, :] * t), LEV_HW, rk, oth, *ld))
        g = np.minimum(g, pt_seg(O, P, T).min(-1) - ROD_HW - 5.0 if abs(rd[0] - lay['arm'][0]) < 2.6 else 99.0)       # rod next to the arm plane: clear of the horn hub
        c['g'] = np.where(c['ok'], g, -99.0); el[w] = c
        if not (c['g'] > CLR).any(): return [dict(part=True, nU=0, nL=0)]                                    # this lid cannot be driven from here: skip the rest
    iu = np.argwhere(el['U']['g'] > CLR); il = np.argwhere(el['L']['g'] > CLR)
    if not len(iu) or not len(il): return [dict(part=True, nU=len(iu), nL=len(il), gU=float(el['U']['g'].max()), gL=float(el['L']['g'].max()))]
    U = {k: v[iu[:, 0], iu[:, 1]][:, None] for k, v in el['U'].items()}; Lw = {k: v[il[:, 0], il[:, 1]][None, :] for k, v in el['L'].items()}
    PU, TU, PL, TL = U['P'], U['T'], Lw['P'], Lw['T']; g = np.minimum(U['g'], Lw['g']) + 0 * (PU[..., 0, 0] + PL[..., 0, 0])
    def crosses(span, plane): return min(span) < plane[0] + 0.05 and max(span) > plane[1] - 0.05 or (plane[0] < max(span) and plane[1] > min(span))
    sp = {'pinU': (lay['U'][1] if lay['U'][1] <= EAR['U'][0] else lay['U'][0], EAR['U'][0]), 'pinL': (lay['L'][1] if lay['L'][1] <= EAR['L'][0] else lay['L'][0], EAR['L'][0]),
          'hpU': (lay['arm'][1], lay['U'][0]), 'hpL': (lay['arm'][1], lay['L'][0])}
    Z0 = np.zeros_like(PU)
    for pin, X in (('pinU', PU), ('hpU', TU), ('pinL', PL), ('hpL', TL)):                                     # every pin against every moving member whose layer it passes through
        for nm, (A, B), hw, pl in (('rodU', (PU, TU), ROD_HW, lay['U']), ('rodL', (PL, TL), ROD_HW, lay['L']), ('levU', (Z0, PU), LEV_HW, EAR['U']), ('levL', (Z0 + 0 * PL, PL + 0 * PU), LEV_HW, EAR['L'])):
            if nm[-1] == pin[-1] or not (min(sp[pin]) < pl[1] - 0.05 and max(sp[pin]) > pl[0] + 0.05): continue
            g = np.minimum(g, pt_seg(X + 0 * (A + B), A + 0 * X, B + 0 * X).min(-1) - hw - PIN_R)
    if lay['U'][0] < lay['L'][1] and lay['L'][0] < lay['U'][1]:                                               # rods share a layer: keep them apart along their whole length
        t = np.linspace(0, 1, 9)[:, None]; SU = PU[..., None, :] * (1 - t) + TU[..., None, :] * t
        g = np.minimum(g, np.min([pt_seg(SU[..., j, :], PL + 0 * PU, TL + 0 * TU) for j in range(9)], 0).min(-1) - 2 * ROD_HW)
    sync = np.abs(U['rot'] / CLOSE['U'] - Lw['rot'] / CLOSE['L']).max(-1); tr = np.minimum(U['tr'], Lw['tr'])
    sc = np.minimum(g, 3.0) * 10 + tr - 60 * sync; sc[g <= CLR] = -1e9; j = np.unravel_index(np.argmax(sc), sc.shape)
    if sc[j] < -1e8: return [dict(part=True, nU=len(iu), nL=len(il), pair_gap=float(g.max()))]
    a, b = j; return [dict(O=[float(v) for v in O], stroke=stroke, lay=lay, gap=round(float(g[j]), 2), trans=round(float(tr[j]), 1), sync=round(float(sync[j]), 3), n_ok=int((g > CLR).sum()),
                           U=dict(R=RU, lever=float(U['a0'][a, 0]), lobe=float(U['lobe'][a, 0]), arm=round(float(U['r'][a, 0]), 2), rod=round(float(U['L'][a, 0]), 2)),
                           L=dict(R=RL, lever=float(Lw['a0'][0, b]), lobe=float(Lw['lobe'][0, b]), arm=round(float(Lw['r'][0, b]), 2), rod=round(float(Lw['L'][0, b]), 2)))]
def body_ok(O, lay):
    """servo body behind the horn (on the side away from the rods), 4 orientations; returns the best orientation's clearance"""
    sd = lay['arm'][0] - rig.HORN_T; best = (-99.0, 0)
    for beta in ([int(arg('--beta'))] if arg('--beta') else (0, 90, 180, 270)):       # body long axis direction in the side view (cable leaves at its far end)
        ax, pr = e(beta), e(beta + 90); g = 99.0
        tail = np.asarray(O) + (BODY[1] + 6.0) * ax; g = min(g, float(look(dmap(sd - 14.0, sd - 4.0, skip=('EyeFrame',)), tail)) - 0.5)      # 7 mm of free space past the body end for the lead
        for (d0, d1), (a0, a1) in (((sd - BODY_LEN, sd - 1.0), BODY[:2]), ((sd - 10.7, sd - 8.5), (BODY[0] - EARS, BODY[1] + EARS))):
            A, Wd = np.meshgrid(np.linspace(a0, a1, 16), np.linspace(-BODY[2], BODY[2], 7)); Pt = np.asarray(O) + A[..., None] * ax + Wd[..., None] * pr
            g = min(g, float(look(dmap(d0, d1, skip=('EyeFrame',)), Pt).min()))
            if ((Pt[..., 0] > -45.0) & (Pt[..., 0] < -35.0) & (np.abs(Pt[..., 1]) < 5.0)).any(): g = -1.0              # tilt crossbar (part of the eye frame) stays
            if '--cut-gusset' not in sys.argv and ((Pt[..., 0] > -80.0) & (Pt[..., 0] < -44.0) & (np.abs(Pt[..., 1]) < 2.6)).any(): g = -1.0      # eye frame gusset (z +-2 behind the crossbar) stays
        if g > best[0]: best = (g, beta)
    return best
LAYOUTS = {'LA-UB': dict(arm=(6.0, 8.1), L=(8.5, 11.0), U=(11.4, 13.9)), 'UA-LB': dict(arm=(6.0, 8.1), U=(8.5, 11.0), L=(11.4, 13.9)),
           'both-B': dict(arm=(8.9, 11.0), U=(11.4, 13.9), L=(11.4, 13.9))}
def plot(c, path):
    """side view (y forward to the right, z up): parts in the two rod layers, members at open (green) and closed (red)"""
    S = 6; occ = np.zeros((NY, NZ), np.uint8)
    for d in (c['lay']['U'], c['lay']['L']):
        i0, i1 = xi(*d)
        for k in PARTS: occ |= VOX[k][i0:i1].any(0).astype(np.uint8)
    img = cv2.resize(np.where(occ.T[::-1] > 0, 150, 245).astype(np.uint8), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST); img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    def px(p): return (int((p[0] - LO[1]) / RES * S), int((NZ - (p[1] - LO[2]) / RES) * S))
    O = np.array(c['O']); cv2.circle(img, px((0, 0)), int(rig.EYE_R / RES * S), (200, 160, 60), 2)
    for w, col in (('U', None), ('L', None)):
        m = c[w]; ch = chain(O, c['stroke'], m['R'], [m['lever']], [m['lobe']], w)
        for k, colr in ((0, (40, 150, 40)), (N, (40, 40, 210))):
            P, T = ch['P'][0, 0, k], ch['T'][0, 0, k]
            cv2.line(img, px((0, 0)), px(P), colr, int(2 * LEV_HW / RES * S * 0.5)); cv2.line(img, px(P), px(T), colr, int(2 * ROD_HW / RES * S * 0.5)); cv2.line(img, px(O), px(T), colr, int(2 * ARM_HW / RES * S * 0.5))
    ax, pr = e(c['body']), e(c['body'] + 90); box = [O + a * ax + w_ * pr for a, w_ in ((BODY[0], -BODY[2]), (BODY[1], -BODY[2]), (BODY[1], BODY[2]), (BODY[0], BODY[2]))]
    cv2.polylines(img, [np.array([px(q) for q in box], np.int32)], True, (200, 60, 60), 2); cv2.imwrite(path, img)
def search(positions, strokes, RLs, layouts):
    res = []; nb = 0
    for (y, z), (ln, lay) in itertools.product(positions, layouts.items()):
        if math.hypot(y, z) < 26: continue
        bg, beta = body_ok((y, z), lay)
        if bg < CLR: continue
        nb += 1
        for stroke, RL in itertools.product(strokes, RLs):
            for c in evaluate((y, z), stroke, lay, RL=RL):
                if not c.get('part'): c.update(layout=ln, body=beta, body_gap=round(bg, 1)); res.append(c)
    return res, nb
def score(c): return min(c['gap'], 3) * 10 + c['trans'] - 60 * c['sync'] + min(c['body_gap'], 3) * 3
if __name__ == '__main__':
    t0 = time.time(); only = arg('--layout'); lays = {k: v for k, v in LAYOUTS.items() if not only or k == only}
    if arg('--at'): pos = [tuple(float(v) for v in arg('--at').split(','))]; res, nb = search(pos, (60.0, -60.0, 75.0, -75.0), (22.0, 25.0), lays)
    else:
        res, nb = search(itertools.product(range(-78, -27, 6), range(-42, 46, 6)), (60.0, -60.0), (22.0,), lays)               # coarse pass
        top = sorted(res, key=score, reverse=True)[:4]; near = {(c['O'][0] + dy, c['O'][1] + dz) for c in top for dy in (-3, 0, 3) for dz in (-3, 0, 3)}
        r2, _ = search(sorted(near), (60.0, -60.0, 75.0, -75.0), (22.0, 25.0), {c['layout']: lays[c['layout']] for c in top}); res += r2           # refine round the best
    res.sort(key=score, reverse=True)
    print('LIDFAST side', 'out' if SIDE < 0 else 'in', '| dropped', sorted(DROP) or '-', '| servo positions with room', nb, '| working layouts', len(res), '| %.1f s (+%.1f s load)' % (time.time() - t0, t0 - t00))
    seen = set()
    for c in res:
        key = (round(c['O'][0] / 6), round(c['O'][1] / 6))
        if key in seen: continue
        seen.add(key); print('LIDFAST', c['layout'], 'servo', c['O'], 'body', c['body'], 'stroke', c['stroke'], '| gap', c['gap'], 'trans', c['trans'], 'sync', c['sync'], '| U', c['U'], '| L', c['L'])
        if len(seen) >= 6: break
    json.dump(res[:40], open(os.path.join(GEN, 'lid_fast.json'), 'w'), indent=1)
    if res and '--plot' in sys.argv: plot(res[0], os.path.join(GEN, 'lid_fast.png'))
