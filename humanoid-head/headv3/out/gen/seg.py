import numpy as np, cv2, sys
from scipy import ndimage as ndi
tag, yaw = sys.argv[1], sys.argv[2]; NT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.94
z = np.load(f'depth_{tag}_{yaw}.npz'); D, N, us, vs = z['D'], z['N'], z['us'], z['vs']; S = 0.5
ok = ~np.isnan(D); Df = np.where(ok, D, -999)
# smooth-connectivity: pixel joins neighbour if depth step small and normals agree
def link(ax):
    d = np.abs(np.diff(Df, axis=ax)); n = (N * np.roll(N, -1, axis=ax)).sum(-1); n = n[:-1] if ax == 0 else n[:, :-1]
    return (d < 0.9) & (n > NT)
lv, lh = link(0), link(1)
smooth = np.zeros(D.shape, bool); smooth[:-1] |= lv; smooth[1:] |= lv; smooth[:, :-1] &= np.r_['1', lh, np.ones((D.shape[0], 1), bool)][:, :-1] | True
edge = np.zeros(D.shape, bool); edge[:-1] |= ~lv; edge[1:] |= ~lv; edge[:, :-1] |= ~lh; edge[:, 1:] |= ~lh
core = ok & ~edge & (N[..., 2] > 0.25)
core = ndi.binary_opening(core, iterations=1)
lab, n = ndi.label(core); area = ndi.sum(core, lab, np.arange(1, n + 1)) * S * S
keep = [i + 1 for i in np.argsort(-area) if area[i] > 90]            # mm^2
print('regions', n, 'kept', len(keep))
rng = np.random.default_rng(3); Z = 2; img = np.zeros(D.shape + (3,), np.uint8)
sh = np.clip(N[..., 2] * 0.6 + N[..., 1] * 0.4, 0, 1); img[...] = (sh * 110)[..., None]; info = []
for k, l in enumerate(keep):
    m = lab == l; c = rng.integers(60, 255, 3); img[m] = (0.55 * c + 0.45 * img[m]).astype(np.uint8)
    ys, xs = np.nonzero(m); cu, cv_ = us[int(xs.mean())], vs[int(ys.mean())]; info.append((k, round(float(cu), 1), round(float(cv_), 1), round(float(area[l - 1])), round(float(np.nanmean(D[m])), 1)))
    info[-1] = info[-1] + ((int(xs.mean()), int(ys.mean())),)
img = cv2.resize(img, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
for r in info: cv2.putText(img, str(r[0]), (r[5][0] * Z - 10, r[5][1] * Z + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
S = S / Z
for u in range(-140, 150, 10):
    j = int((u - us[0]) / S); cv2.line(img, (j, 0), (j, img.shape[0]), (0, 255, 255) if u % 50 else (0, 0, 255), 1)
for v in range(-180, 180, 10):
    i = int((vs[0] - v) / S); cv2.line(img, (0, i), (img.shape[1], i), (0, 255, 255) if v % 50 else (0, 0, 255), 1)
cv2.imwrite(f'seg_{tag}_{yaw}.png', img); np.savez_compressed(f'seg_{tag}_{yaw}.npz', lab=lab, keep=np.array(keep))
for r in info[:70]: print(r[:5])
S = 0.5
if False:   # symmetry / yaw check on smooth dome + cheeks: depth at mirrored u
    for v in (120, 100, 60):
        i = int((vs[0] - v) / S); print('v', v, [(u, round(float(D[i, int((u - us[0]) / S)] - D[i, int((-u - us[0]) / S)]), 1)) for u in (20, 40, 60, 80)])
