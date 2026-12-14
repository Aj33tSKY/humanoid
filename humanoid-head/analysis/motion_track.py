"""Decompose facial motion from the bare-skeleton recording.
Tracks features, removes camera/skull motion (RANSAC similarity fit), clusters residual trajectories.
python analysis/motion_track.py START_S END_S OUTDIR"""
import sys, json, cv2, numpy as np
from pathlib import Path
VID = "/Users/ajeet/Desktop/humanoid/reference_material/Screen Recording 2026-12-09 at 23.13.12.mov"
t0, t1, out = float(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
SC, STEP = 0.5, 1                           # half-res, every frame (VFR ~27-30 fps)
cap = cv2.VideoCapture(VID); fps = 27.4
cap.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
frames = []
while True:
    ok, f = cap.read()
    if not ok or cap.get(cv2.CAP_PROP_POS_MSEC) > t1 * 1000: break
    if len(frames) == 0 or cap.get(cv2.CAP_PROP_POS_FRAMES) % STEP == 0:
        frames.append(cv2.resize(f, None, fx=SC, fy=SC, interpolation=cv2.INTER_AREA))
g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
H, W = g[0].shape
mask = np.zeros_like(g[0]); mask[int(0.02 * H):int(0.92 * H), int(0.03 * W):int(0.97 * W)] = 255
p0 = cv2.goodFeaturesToTrack(g[0], 2500, 0.004, 5, mask=mask, blockSize=5)
lk = dict(winSize=(17, 17), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
P = [p0.reshape(-1, 2)]; alive = np.ones(len(p0), bool)
for i in range(1, len(g)):
    p1, st, _ = cv2.calcOpticalFlowPyrLK(g[i - 1], g[i], P[-1].reshape(-1, 1, 2).astype(np.float32), None, **lk)
    pb, stb, _ = cv2.calcOpticalFlowPyrLK(g[i], g[i - 1], p1, None, **lk)
    fb = np.linalg.norm(pb.reshape(-1, 2) - P[-1], axis=1)
    alive &= (st.ravel() == 1) & (stb.ravel() == 1) & (fb < 1.5)
    P.append(p1.reshape(-1, 2))
    if i % 20 == 0: print('frame', i, 'alive', int(alive.sum()))
P = np.stack(P)[:, alive]                                # T x N x 2
ref = P[0]
# stabilise: per frame similarity transform frame->ref using RANSAC (rigid skull majority)
R = np.empty_like(P); inl_count = np.zeros(P.shape[1])
for i in range(len(P)):
    Hm, inl = cv2.findHomography(np.ascontiguousarray(P[i], np.float32), np.ascontiguousarray(ref, np.float32), cv2.RANSAC, 2.0, maxIters=5000, confidence=0.999)
    R[i] = cv2.perspectiveTransform(np.ascontiguousarray(P[i], np.float32).reshape(-1, 1, 2), Hm).reshape(-1, 2)
    inl_count += inl.ravel()
res = R - ref[None]                                       # residual motion in ref-frame px
amp = np.percentile(np.linalg.norm(res, axis=2), 97, axis=0)
mov = amp > 2.0                                           # > 2 px (half-res) ~ moving
print(f"{len(frames)} frames, {P.shape[1]} tracks, moving {mov.sum()}")
Rm = res[:, mov]; refm = ref[mov]
# cluster by trajectory correlation (dominant direction signal)
sig = []
for k in range(Rm.shape[1]):
    tr = Rm[:, k] - Rm[:, k].mean(0)
    u, s, vt = np.linalg.svd(tr, full_matrices=False)
    s1 = tr @ vt[0]; s1 = s1 * np.sign(s1[np.argmax(np.abs(s1))]) if False else s1
    sig.append((s1, vt[0], s[0] / np.sqrt(len(tr)), s[1] / (s[0] + 1e-9)))
X = np.stack([z[0] / (np.linalg.norm(z[0]) + 1e-9) for z in sig])
C = np.abs(X @ X.T)                                       # |corr|: same actuator regardless of direction sign
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
D = np.clip(1 - C, 0, 2); np.fill_diagonal(D, 0)
Z = linkage(squareform(D, checks=False), "average"); lab = fcluster(Z, 0.25, "distance")
cnt = {l: int((lab == l).sum()) for l in set(lab)}
keep = [l for l, c in sorted(cnt.items(), key=lambda kv: -kv[1]) if c >= 6]
rng = np.random.default_rng(3); cols = {l: tuple(int(v) for v in rng.integers(40, 255, 3)) for l in keep}
vis = frames[0].copy()
clusters = []
for ci, l in enumerate(keep):
    idx = np.where(lab == l)[0]
    lead = np.mean([sig[k][0] * np.sign(sig[k][0] @ sig[idx[0]][0]) for k in idx], 0)
    for k in idx:
        x, y = refm[k]; d = sig[k][1] * sig[k][2] * 2.5 * np.sign(sig[k][0] @ sig[idx[0]][0])
        cv2.arrowedLine(vis, (int(x), int(y)), (int(x + d[0] * 3), int(y + d[1] * 3)), cols[l], 1, tipLength=0.3)
        cv2.circle(vis, (int(x), int(y)), 2, cols[l], -1)
    cx, cy = refm[idx].mean(0)
    cv2.putText(vis, f"G{ci}", (int(cx) + 6, int(cy)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 3)
    cv2.putText(vis, f"G{ci}", (int(cx) + 6, int(cy)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, cols[l], 1)
    pts = Rm[:, idx]                                       # T x n x 2
    peak_amp = float(np.median([sig[k][2] * 2 * np.sqrt(2) for k in idx]))   # ~peak-to-peak (px) for sinusoid-ish
    v = np.linalg.norm(np.diff(pts, axis=0), axis=2) * fps / STEP
    clusters.append(dict(id=f"G{ci}", n=int(len(idx)), centroid_px=[float(cx / SC), float(cy / SC)],
                         dir=[float(v_) for v_ in np.mean([sig[k][1] * np.sign(sig[k][0] @ sig[idx[0]][0]) for k in idx], 0)],
                         p2p_px_fullres=peak_amp / SC, linearity=float(np.median([1 - sig[k][3] for k in idx])),
                         vmax_px_s_fullres=float(np.percentile(v, 95) / SC), signal=(lead / (np.abs(lead).max() + 1e-9)).round(3).tolist()))
cv2.imwrite(str(out / "clusters.png"), vis)
# cluster-to-cluster correlation of lead signals (coupling between groups)
L = np.stack([np.array(c["signal"]) for c in clusters]); L = (L - L.mean(1, keepdims=True)); L /= np.linalg.norm(L, axis=1, keepdims=True) + 1e-9
json.dump(dict(t0=t0, t1=t1, clusters=clusters, coupling=(L @ L.T).round(2).tolist()), open(out / "clusters.json", "w"))
for c in clusters:
    print(c["id"], c["n"], "at", [round(v) for v in c["centroid_px"]], "dir", [round(v, 2) for v in c["dir"]],
          "p2p", round(c["p2p_px_fullres"], 1), "px lin", round(c["linearity"], 2), "vmax", round(c["vmax_px_s_fullres"]))
print("coupling\n", np.array(json.load(open(out / "clusters.json"))["coupling"]))
