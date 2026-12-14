"""Turn a dense traced closed outline (from an STL section/silhouette) into design geometry: lines and true arcs.
fit_outline(pts) -> list of segments, each ('line', p0, p1) or ('arc', p0, pm, p1) with shared endpoints, closed.
Steps: split at corners (turning angle), then each run is a line, an arc, or split recursively (max deviation)
until every piece fits within tol. Adjacent collinear lines / concentric equal-radius arcs are merged.
Near-axis lines are snapped to exact H/V (snap_deg)."""
import numpy as np

def _dedupe(P, eps=1e-4):
    keep = [0]
    for i in range(1, len(P)):
        if np.linalg.norm(P[i] - P[keep[-1]]) > eps: keep.append(i)
    P = P[keep]
    if np.linalg.norm(P[0] - P[-1]) < eps: P = P[:-1]
    return P

def _turn(P):
    a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P
    ang = np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))
    return np.degrees(np.abs(ang))

def _line_dev(Q):
    p0, p1 = Q[0], Q[-1]; d = p1 - p0; L = np.linalg.norm(d)
    if L < 1e-9: return np.linalg.norm(Q - p0, axis=1).max()
    n = np.array([-d[1], d[0]]) / L
    return np.abs((Q - p0) @ n).max()

def _circle(Q):
    A = np.c_[2 * Q, np.ones(len(Q))]; b = (Q ** 2).sum(1)
    sol = np.linalg.lstsq(A, b, rcond=None)[0]; c = sol[:2]; r = np.sqrt(max(sol[2] + c @ c, 0))
    return c, r

def _arc_fit(Q, tol, rmax):
    if len(Q) < 4: return None
    c, r = _circle(Q)
    if not (0.2 < r < rmax): return None
    if np.abs(np.linalg.norm(Q - c, axis=1) - r).max() > tol: return None
    ang = np.unwrap(np.arctan2(Q[:, 1] - c[1], Q[:, 0] - c[0]))
    sweep = ang[-1] - ang[0]
    if abs(sweep) < np.radians(8) or abs(sweep) > np.radians(350): return None
    if np.any(np.diff(ang) * np.sign(sweep) < -1e-6): return None          # must be monotone
    am = (ang[0] + ang[-1]) / 2
    pm = c + r * np.array([np.cos(am), np.sin(am)])
    p0 = c + r * np.array([np.cos(ang[0]), np.sin(ang[0])]); p1 = c + r * np.array([np.cos(ang[-1]), np.sin(ang[-1])])
    return ('arc', Q[0], pm, Q[-1], c, r)

def _fit_run(Q, tol, rmax, out):
    if len(Q) == 2 or _line_dev(Q) <= tol:
        out.append(('line', Q[0], Q[-1])); return
    a = _arc_fit(Q, tol, rmax)
    if a: out.append(a); return
    # split at the point farthest from the chord
    p0, p1 = Q[0], Q[-1]; d = p1 - p0; L = np.linalg.norm(d)
    dev = np.linalg.norm(Q - p0, axis=1) if L < 1e-9 else np.abs((Q - p0) @ (np.array([-d[1], d[0]]) / L))
    k = int(np.argmax(dev[1:-1])) + 1
    _fit_run(Q[:k + 1], tol, rmax, out); _fit_run(Q[k:], tol, rmax, out)

def _merge(segs, tol, rmax):
    changed = True
    while changed and len(segs) > 2:
        changed = False
        for i in range(len(segs)):
            s, t = segs[i], segs[(i + 1) % len(segs)]
            m = None
            if s[0] == t[0] == 'line':
                if _line_dev(np.array([s[1], s[2], t[2]])) <= tol: m = ('line', s[1], t[2])
            elif s[0] == t[0] == 'arc':
                if np.linalg.norm(s[4] - t[4]) < 3 * tol and abs(s[5] - t[5]) < 3 * tol:
                    Q = np.array([s[1], s[2], s[3], t[2], t[3]]); a = _arc_fit_pts(Q, s, t, tol, rmax)
                    if a: m = a
            if m:
                j = (i + 1) % len(segs)
                segs[i] = m; del segs[j]; changed = True; break
    return segs

def _arc_fit_pts(Q, s, t, tol, rmax):
    c = (s[4] + t[4]) / 2; r = (s[5] + t[5]) / 2
    ang = np.unwrap(np.arctan2(Q[:, 1] - c[1], Q[:, 0] - c[0])); sweep = ang[-1] - ang[0]
    if abs(sweep) > np.radians(350) or np.any(np.diff(ang) * np.sign(sweep) < -1e-6): return None
    am = (ang[0] + ang[-1]) / 2
    return ('arc', Q[0], c + r * np.array([np.cos(am), np.sin(am)]), Q[-1], c, r)

def _snap(segs, snap_deg):
    """Make near-horizontal/vertical lines exact by moving shared endpoints."""
    pts = [np.array(s[1], float) for s in segs]          # start point of each segment (= end of previous)
    for i, s in enumerate(segs):
        if s[0] != 'line': continue
        a, b = pts[i], pts[(i + 1) % len(segs)]; d = b - a
        ang = np.degrees(np.arctan2(d[1], d[0])) % 180
        if min(ang, 180 - ang) < snap_deg: m = (a[1] + b[1]) / 2; a[1] = b[1] = m
        elif abs(ang - 90) < snap_deg: m = (a[0] + b[0]) / 2; a[0] = b[0] = m
    out = []
    for i, s in enumerate(segs):
        p0, p1 = pts[i], pts[(i + 1) % len(segs)]
        if s[0] == 'line': out.append(('line', p0.copy(), p1.copy()))
        else: out.append(('arc', p0.copy(), s[2], p1.copy(), s[4], s[5]))
    return out

def fit_outline(pts, tol=0.06, corner_deg=25.0, rmax=150.0, snap_deg=1.5):
    P = _dedupe(np.asarray(pts, float))
    if len(P) < 3: return []
    t = _turn(P)
    corners = list(np.where(t > corner_deg)[0])
    if not corners: corners = [0]
    P = np.roll(P, -corners[0], 0); corners = [(c - corners[0]) % len(P) for c in corners] + [len(P)]
    Pc = np.vstack([P, P[:1]])
    segs = []
    for a, b in zip(corners[:-1], corners[1:]):
        _fit_run(Pc[a:b + 1], tol, rmax, segs)
    segs = _merge(segs, tol, rmax)
    return _snap(segs, snap_deg)

def deviation(segs, pts, n=12):
    """Max distance from the traced points to the fitted outline (sampled)."""
    S = []
    for s in segs:
        if s[0] == 'line':
            k = max(2, int(np.linalg.norm(s[2] - s[1]) / 0.1) + 1)
            S += [s[1] + (s[2] - s[1]) * u for u in np.linspace(0, 1, k)]
        else:
            c, r = s[4], s[5]
            a0 = np.arctan2(*(s[1] - c)[::-1]); am = np.arctan2(*(s[2] - c)[::-1]); a1 = np.arctan2(*(s[3] - c)[::-1])
            A = np.unwrap([a0, am, a1]); k = max(4, int(abs(A[2] - A[0]) * r / 0.1) + 1)
            S += [c + r * np.array([np.cos(u), np.sin(u)]) for u in np.linspace(A[0], A[2], k)]
    S = np.array(S); P = np.asarray(pts, float)
    d = np.sqrt(((P[:, None, :] - S[None]) ** 2).sum(-1)).min(1)
    return float(d.max()), float(np.percentile(d, 95))

def to_json(segs):
    return [{'t': 'line', 'p0': np.round(s[1], 4).tolist(), 'p1': np.round(s[2], 4).tolist()} if s[0] == 'line'
            else {'t': 'arc', 'p0': np.round(s[1], 4).tolist(), 'pm': np.round(s[2], 4).tolist(), 'p1': np.round(s[3], 4).tolist(),
                  'c': np.round(s[4], 4).tolist(), 'r': round(float(s[5]), 4)} for s in segs]
