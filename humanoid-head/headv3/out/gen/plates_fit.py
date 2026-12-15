"""venv python plates_fit.py : segmented regions (seg_<yaw>.npz) -> clean plate definitions plates_<yaw>.json
each plate: smoothed outline polygon (u, v mm in the view) + robust bivariate polynomial surface w(u, v) (rivets rejected)"""
import numpy as np, cv2, json, sys
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev
tag, yaw = sys.argv[1], sys.argv[2]; S = 0.5
z = np.load(f'depth_{tag}_{yaw}.npz'); D, us, vs = z['D'], z['us'], z['vs']; sg = np.load(f'seg_{tag}_{yaw}.npz'); lab, keep = sg['lab'], list(sg['keep'])
TAB = {('gen', '0'): dict(Brow_L=([2], 0), BrowC=([4], 1), Eyebrow_L=([6], 0), UnderEye_L=([15], 0), Zygoma_L=([11], 0), SmileUp_L=([7], 0), SmileLow_L=([13], 0),
                 NoseBridge=([26], 1), NoseTip=([21], 1), LipUpC=([29], 1), LipUp_L=([31], 0), LipLowC=([33], 1), LipLow_L=([42], 0), MouthCorner_L=([36], 0), Chin=([3], 1), Cap=([0], 1)),
       ('tripo', '0'): dict(Brow_L=([3], 0), BrowC=([1], 1), NoseBridge=([11], 1, -1), NoseTip=([13], 1, -1), LipUpC=([19], 1), LipLowC=([21], 1), Chin=([2], 1)),
       ('tripo', '40'): dict(Eyebrow_L=([8], 0, 0, 'sweep'), UnderEye_L=([11], 0), SmileUp_L=([5], 0), SmileLow_L=([7], 0, 0, 'sweep'), LipUp_L=([20], 0), LipLow_L=([22], 0, 0, 'sweep'), Temple_L=([2], 0, 9)),
       ('tripo', '75'): dict(Zygoma_L=([1], 0), SideCheek_L=([9], 0), Ear_L=([5], 0, 6), JawSide_L=([3], 0, 8, 'sweep'), JawFront_L=([6, 10, 26], 0, 6, (-60.0, -104.0)))}[tag, yaw]
HALF = UU_ = None
UU, VV = np.meshgrid(us, vs); out = {}
def terms(u, v, deg): return np.stack([u ** i * v ** j for i in range(deg + 1) for j in range(deg + 1 - i)], -1)
for name, spec in TAB.items():
    ids, sym = spec[:2]; SM = spec[2] if len(spec) > 2 else 0; SWB = None
    m = np.isin(lab, [keep[i] for i in ids]); mfull = m.copy()                    # the surface is fitted on the whole region: trimming the outline never moves it
    if len(spec) > 3 and not isinstance(spec[3], str): m = m & (UU >= spec[3][0]) & (VV <= spec[3][1])
    if 'sweep' in spec:                                     # outline = region minus everything the plate's sweep touches (blender/sweep_mask.py)
        import os
        if os.path.exists(f'sweep_{name}.npz') and not os.environ.get('NOSWEEP'):
            _z = np.load(f'sweep_{name}.npz'); uv = _z['uv']; sr = _z['src'] if 'src' in _z else np.zeros(len(uv), int); bad = np.zeros(m.shape, bool)
            cj = np.clip(np.round((uv[:, 0] - us[0]) / S).astype(int), 0, m.shape[1] - 1); ri = np.clip(np.round((vs[0] - uv[:, 1]) / S).astype(int), 0, m.shape[0] - 1); bad[ri, cj] = True
            # designed cut, not the raw swept footprint: per cluster of contact, ONE straight edge - the line that clears every marked point for the least plate area
            RR, CC = np.indices(m.shape); cut = np.zeros(m.shape, bool); a0 = int(m.sum()); nc = 0
            for g in np.unique(sr) if len(uv) else []:                           # one edge per neighbour that sweeps into this plate
                pts = np.c_[ri[sr == g], cj[sr == g]].astype(float); best = None; nc += 1
                for th in np.radians(np.arange(0.0, 360.0, 3.0)):
                    d0, d1 = np.sin(th), np.cos(th); hp = RR * d0 + CC * d1 >= (pts @ np.array([d0, d1])).min() - 3.0; a = int((m & hp).sum())
                    if best is None or a < best[0]: best = (a, hp)
                cut |= best[1]
            m = m & ~cut; SWB = cut; print(f'{name:14s} straight cuts {nc}: area kept {int(m.sum()) / max(a0, 1):.0%}')
    m0 = m.copy(); m = ndi.binary_closing(m, iterations=3); m = ndi.binary_fill_holes(m)
    if sym: m = m & (UU <= 0.25); m = m | np.roll(m[:, ::-1], 1, axis=1); m = ndi.binary_closing(m, iterations=3); m = ndi.binary_fill_holes(m)
    m = ndi.binary_closing(np.pad(m, 40), iterations=10)[40:-40, 40:-40]; m = ndi.binary_fill_holes(m)   # complete edges hidden under an overlapping plate (notches < ~10 mm)
    if SM > 0: m = ndi.gaussian_filter(m.astype(float), SM) > 0.5
    if SWB is not None: m = m & ~SWB; m = ndi.gaussian_filter(m.astype(float), 3.0) > 0.5      # round the new corners (3 px radius)
    if SM < 0:                                                                   # designed part: convex outline (drops hinge notches)
        hc = cv2.convexHull(np.argwhere(m)[:, ::-1].astype(np.int32)); mh = np.zeros(m.shape, np.uint8); cv2.fillPoly(mh, [hc], 1); m = mh > 0
    m = ndi.binary_opening(m, iterations=2)
    l2, n2 = ndi.label(m); m = l2 == (1 + np.argmax(ndi.sum(m, l2, np.arange(1, n2 + 1))))
    md = ndi.binary_dilation(m, iterations=2)                                   # +1.0 mm (was 1.5: neighbours touched; this opens a ~1 mm seam): the rounded rim lost to the edge filter
    # surface fit on the core (eroded) pixels
    core = ndi.binary_erosion(mfull, iterations=2) & ~np.isnan(D) & ((UU <= 0.25) if sym else True); u, v, w = UU[core], VV[core], D[core]
    if sym: u, v, w = np.r_[u, -u], np.r_[v, v], np.r_[w, w]
    c0 = np.array([u.mean(), v.mean()]); sc = max(np.ptp(u), np.ptp(v)) / 2; deg = 4 if core.sum() * S * S > 900 else 3
    A = terms((u - c0[0]) / sc, (v - c0[1]) / sc, deg); wt = np.ones(len(w))
    for it in range(6):
        co = np.linalg.lstsq(A * wt[:, None], w * wt, rcond=None)[0]; r = w - A @ co; s = 1.4826 * np.median(np.abs(r)) + 0.05; wt = np.where(r > 2 * s, 0.05, 1.0)   # rivets stand proud
    rms = float(np.sqrt(np.mean((r[wt > 0.5]) ** 2)))
    mo = ndi.binary_opening(md, iterations=4); l3, n3 = ndi.label(mo)                       # drop drips / bridges narrower than ~4 mm
    if n3: md = l3 == (1 + np.argmax(ndi.sum(mo, l3, np.arange(1, n3 + 1))))
    cs, _ = cv2.findContours(md.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
    ap = cv2.approxPolyDP(c.reshape(-1, 1, 2), 3.0, True)[:, 0, :]                          # 1.5 mm polygon -> find the true corners
    idx = [int(np.argmin(((c - q) ** 2).sum(1))) for q in ap]; na = len(ap); corners = []
    for k in range(na):
        e0, e1 = ap[k] - ap[k - 1], ap[(k + 1) % na] - ap[k]
        ang = np.degrees(np.arccos(np.clip(e0 @ e1 / (np.linalg.norm(e0) * np.linalg.norm(e1) + 1e-9), -1, 1)))
        if ang > 48: corners.append(idx[k])
    corners = sorted(set(corners)); cm = np.stack([us[0] + c[:, 0] * S, vs[0] - c[:, 1] * S], 1).astype(float); pts = []
    def span(P, per=False):
        if len(P) < 6: return P
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; keepi = np.r_[True, np.diff(d) > 1e-6]; P, d = P[keepi], d[keepi]
        w = np.ones(len(P)); w[0] = w[-1] = 50                                               # pin the corners
        tck, _ = splprep([P[:, 0], P[:, 1]], u=d, w=w, s=len(P) * 0.3 ** 2, per=per, k=3); t = np.linspace(0, d[-1], max(4, int(d[-1] / 1.2)), endpoint=per is False)
        return np.stack(splev(t, tck), 1)
    if len(corners) < 2: pts = [span(np.r_[cm, cm[:1]], per=True)]
    else:
        for a_, b_ in zip(corners, corners[1:] + [corners[0] + len(cm)]): pts.append(span(np.take(cm, range(a_, b_ + 1), axis=0, mode='wrap'))[:-1])
    poly = np.vstack(pts)
    cx = poly[:, 0]; st = 1
    # measured relief kept on top of the smooth fit (creases), rivets found and removed
    ys, xs = np.nonzero(md); i0, i1, j0, j1 = max(0, ys.min() - 6), ys.max() + 7, max(0, xs.min() - 6), xs.max() + 7
    Us, Vs = UU[i0:i1, j0:j1], VV[i0:i1, j0:j1]; half = (Us <= 0.25) if sym else np.ones(Us.shape, bool)
    Pm = terms((np.where(half, Us, -Us) - c0[0]) / sc, (Vs - c0[1]) / sc, deg) @ co
    ok = ndi.binary_erosion(m0, iterations=1)[i0:i1, j0:j1] & ~np.isnan(D[i0:i1, j0:j1]) & half
    res = np.where(ok, np.nan_to_num(D[i0:i1, j0:j1]) - Pm, 0.0); bump = res - ndi.median_filter(res, size=21)
    rl, rn = ndi.label((bump > 0.5) & ndi.binary_erosion(ok, iterations=3)); riv = []
    for k in range(1, rn + 1):
        a_ = (rl == k).sum() * S * S
        if 5 < a_ < 60:
            cy, cx_ = ndi.center_of_mass(rl == k); ru, rv = float(Us[0, 0] + cx_ * S), float(Vs[0, 0] - cy * S); riv.append([ru, rv])
            if sym and ru < -3: riv.append([-ru, rv])
    okd = ok & ~ndi.binary_dilation(rl > 0, iterations=4) & (np.abs(res) < 3.0); g = lambda a_: ndi.gaussian_filter(a_.astype(float), 3.0)
    det = np.clip(g(res * okd) / np.maximum(g(okd), 0.35), -2.5, 2.5)
    H = Pm                                                                       # measured relief is only 0.1-0.3 mm: the source plates are smooth, so keep the clean fit
    if sym:                                                                      # mirror the plated half across u = 0
        jj = np.arange(j0, j1); jm = (len(us) - jj) - j0; val = (jm >= 0) & (jm < H.shape[1]); Hm = H.copy()
        for q in np.nonzero((us[jj] > 0.25) & val)[0]: Hm[:, q] = H[:, jm[q]]
        H = Hm
    hf = dict(u0=float(us[j0]), v0=float(vs[i0]), step=S, grid=H.round(2).tolist())
    out[name] = dict(riv=riv, hf=hf, outline=poly.round(2).tolist(), c0=c0.tolist(), sc=float(sc), deg=deg, coef=co.tolist(), sym=sym, rms=round(rms, 2), area=float(md.sum() * S * S))
    print('%-14s deg %d  rms %.2f mm  area %5.0f  outline pts %d corners %d rivets %d detail %.2f' % (name, deg, rms, md.sum() * S * S, len(poly), len(corners), len(riv), float(np.abs(det[okd]).mean()) if okd.any() else 0))
json.dump(dict(U=z['U'].tolist(), V=z['V'].tolist(), W=z['W'].tolist(), plates=out), open(f'plates_{tag}_{yaw}.json', 'w'))
