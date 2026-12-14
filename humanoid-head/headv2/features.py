"""Exact cylindrical-feature table for a mesh part (holes, bosses, fillet arcs), in any direction.

Method: coplanar triangles -> facets; facets joined where the dihedral angle is small but non-zero
(tessellated curved surface; tangent planes are excluded because their angle is ~0); every connected
patch gets a cylinder fit (axis = least-variance direction of the normals, circle fit in the plane).
Coaxial patches with the same diameter are merged. Holes get through/blind by probing past each end.

usage:  python features.py <part.stl> [--json out.json]
        python features.py --diff <original.stl> <designed.stl>
"""
import sys, json
import numpy as np, trimesh
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix


def _grow(m, lo=0.4, hi=30.0):
    """coplanar triangles -> facets; facets joined across small non-zero dihedral angles"""
    nf = len(m.faces)
    label = np.arange(nf)
    for i, fc in enumerate(m.facets): label[fc] = nf + i
    uniq, lab = np.unique(label, return_inverse=True)
    adj = m.face_adjacency; ang = np.degrees(m.face_adjacency_angles)
    a, b = lab[adj[:, 0]], lab[adj[:, 1]]
    ok = (a != b) & (ang > lo) & (ang < hi)
    n = len(uniq)
    g = coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(n, n))
    _, comp = connected_components(g, directed=False)
    fc = comp[lab]
    order = np.argsort(fc); bounds = np.flatnonzero(np.diff(fc[order])) + 1
    return np.split(order, bounds)


def _split(m, faces, lo=0.4, hi=30.0):
    """a patch that is not one cylinder: every adjacent face pair votes for (axis, centre, radius);
    votes are clustered and each cluster's faces become a sub-patch"""
    fs = set(faces.tolist())
    adj = m.face_adjacency; ang = np.degrees(m.face_adjacency_angles)
    sel = np.array([i for i in range(len(adj)) if adj[i, 0] in fs and adj[i, 1] in fs and lo < ang[i] < hi], dtype=int)
    if len(sel) == 0: return []
    N = m.face_normals; C = m.triangles_center
    votes = []
    for k in sel:
        f, g = adj[k]
        ax = np.cross(N[f], N[g]); ln = np.linalg.norm(ax)
        if ln < 1e-6: continue
        ax /= ln
        if ax[np.argmax(np.abs(ax))] < 0: ax = -ax
        u = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(ax, u)
        P = lambda v: np.array([v @ u, v @ w])
        pa, da, pb, db = P(C[f]), P(N[f]), P(C[g]), P(N[g])
        Mx = np.c_[da, -db]
        if abs(np.linalg.det(Mx)) < 1e-9: continue
        sa, sb = np.linalg.solve(Mx, pb - pa)
        if sa * sb <= 0: continue
        r = (abs(sa) + abs(sb)) / 2
        if r > 80: continue
        c2 = pa + sa * da
        votes.append((f, g, ax, c2[0] * u + c2[1] * w, r))
    clusters = []
    for f, g, ax, c, r in votes:
        for cl in clusters:
            if abs(cl['ax'] @ ax) > 0.998 and abs(cl['r'] - r) < max(0.1, 0.04 * r):
                d = cl['c'] - c; d -= (d @ ax) * ax
                if np.linalg.norm(d) < max(0.12, 0.04 * r):
                    cl['f'].update((f, g)); cl['n'] += 1; break
        else:
            clusters.append(dict(ax=ax, c=c, r=r, f={f, g}, n=1))
    return [np.array(sorted(cl['f'])) for cl in clusters if cl['n'] >= 2]


def _axial_runs(m, faces):
    """split a coaxial face set where its extent along the axis has a gap (two separate holes on one line)"""
    N = m.face_normals[faces]; A = m.area_faces[faces]
    w, v = np.linalg.eigh((N * A[:, None]).T @ N); ax = v[:, 0]
    T = m.vertices[m.faces[faces]] @ ax                  # (n, 3) vertex positions along the axis
    lo, hi = T.min(1), T.max(1); o = np.argsort(lo)
    runs, cur, end = [], [o[0]], hi[o[0]]
    for i in o[1:]:
        if lo[i] > end + 0.05: runs.append(cur); cur = [i]
        else: cur.append(i)
        end = max(end, hi[i])
    runs.append(cur)
    return [faces[np.array(r)] for r in runs]


def _patches(m):
    cand = []
    for p in _grow(m):
        if len(p) < 6: continue
        if _fit(m, p) is not None: cand.append(p)
        elif len(p) > 12: cand.extend(_split(m, p))
    return cand


def _fit(m, faces):
    N = m.face_normals[faces]; A = m.area_faces[faces]
    if A.sum() < 0.05 or len(faces) < 4: return None
    w, v = np.linalg.eigh((N * A[:, None]).T @ N)
    ax = v[:, 0]
    if w[0] / max(w.sum(), 1e-9) > 0.02: return None              # normals not perpendicular to one axis
    vid = np.unique(m.faces[faces]); P = m.vertices[vid]
    u = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); vv = np.cross(ax, u)
    x, y = P @ u, P @ vv
    M = np.c_[2 * x, 2 * y, np.ones_like(x)]
    sol, *_ = np.linalg.lstsq(M, x * x + y * y, rcond=None)
    cx, cy = sol[0], sol[1]; r = np.sqrt(max(sol[2] + cx * cx + cy * cy, 0))
    if r < 0.4 or r > 80: return None
    res = np.abs(np.hypot(x - cx, y - cy) - r).max()
    if res > max(0.06, 0.02 * r): return None
    t = P @ ax
    c3 = cx * u + cy * vv                                         # axis point (t = 0)
    # concave (hole) if face normals point toward the axis
    C = m.triangles_center[faces]; rad = C - c3 - np.outer(C @ ax, ax)
    concave = np.mean(np.sum(rad * N, axis=1) < 0) > 0.5
    ang = np.degrees(np.arctan2(y - cy, x - cx)); ang = np.sort(ang)
    gaps = np.diff(np.r_[ang, ang[0] + 360]); cover = 360 - gaps.max()
    # canonical axis sign: largest component positive
    if ax[np.argmax(np.abs(ax))] < 0: ax = -ax; t = -t
    return dict(axis=ax, c=c3, r=r, t0=t.min(), t1=t.max(), cover=cover, concave=concave, area=A.sum())


def _close(f, g, tol=0.15):
    if abs(abs(f['axis'] @ g['axis']) - 1) > 1e-3: return False
    d = f['c'] - g['c']; d -= (d @ f['axis']) * f['axis']
    return np.linalg.norm(d) < tol


def _collect(m, ax, c, r, concave, tol=0.03):
    """every triangle of the mesh lying on the cylinder (axis ax through c, radius r)"""
    N = m.face_normals
    T = m.triangles - c
    rad = T - (T @ ax)[..., None] * ax
    dist = np.linalg.norm(rad, axis=2)
    on = np.all(np.abs(dist - r) < max(tol, 0.01 * r), axis=1) & (np.abs(N @ ax) < 0.03)
    idx = np.where(on)[0]
    if len(idx) == 0: return idx
    Cn = rad.mean(1)[idx]
    inward = np.sum(Cn * N[idx], axis=1) < 0
    return idx[inward == concave]


def extract(m):
    # seeds: every patch / fragment that fits a cylinder
    seeds = []
    for p in _patches(m):
        f = _fit(m, p)
        if f is None: continue
        if any(_close(f, g, 0.05) and abs(g['r'] - f['r']) < 0.03 for g in seeds): continue
        seeds.append(f)
    out = []
    for sd in seeds:
      for cc in (True, False):                                   # both the hole and the boss on this cylinder
        faces = _collect(m, sd['axis'], sd['c'], sd['r'], cc)
        if len(faces) < 4: continue
        for run in _axial_runs(m, faces):
            if len(run) < 4: continue
            f = _fit(m, run)
            if f is None: continue
            dup = [i for i, g in enumerate(out) if g['concave'] == f['concave'] and _close(f, g, 0.1) and
                   abs(g['r'] - f['r']) < 0.05 and min(g['t1'], f['t1']) - max(g['t0'], f['t0']) > 0.5 * min(g['t1'] - g['t0'], f['t1'] - f['t0'])]
            if dup:
                i = dup[0]
                if f['cover'] * (f['t1'] - f['t0']) > out[i]['cover'] * (out[i]['t1'] - out[i]['t0']): out[i] = f
                continue
            out.append(f)
    for f in out:
        f['c'] = f['c'] + (f['t0'] + f['t1']) / 2 * f['axis']
        f['L'] = f['t1'] - f['t0']
        f['kind'] = ('hole' if f['concave'] else 'boss') if f['cover'] > 300 else ('arc-in' if f['concave'] else 'arc-out')
        if f['kind'] == 'hole':
            ends = []
            for sg in (-1, 1):
                ds = np.arange(0.05, 4.0, 0.05)
                q = f['c'] + np.outer(f['L'] / 2 + ds, sg * f['axis'])
                inside = m.contains(q)
                if inside[0]: ends.append('flat')
                elif not inside.any(): ends.append('open')
                else:
                    d = ds[np.argmax(inside)]
                    # 118 deg drill point: tip length = r / tan(59)
                    ends.append('drill' if abs(d - f['r'] / np.tan(np.radians(59))) < 0.25 else f'open{d:.1f}')
            f['ends'] = ends
            f['through'] = all(e.startswith('open') for e in ends)
    return out


def fmt(f):
    a = f['axis']; ax = 'XYZ'[np.argmax(np.abs(a))] if np.abs(a).max() > 0.999 else f"({a[0]:+.3f},{a[1]:+.3f},{a[2]:+.3f})"
    c = f['c']; extra = ''
    if f['kind'] == 'hole': extra = f"x {f['t0']:.2f}..{f['t1']:.2f}  ends {f['ends'][0]}/{f['ends'][1]}"
    return (f"{f['kind']:7s} d{2*f['r']:6.2f}  axis {ax:22s} centre ({c[0]:7.2f},{c[1]:7.2f},{c[2]:7.2f})  "
            f"len {f['L']:5.2f}  cover {f['cover']:3.0f}  {extra}")


def to_json(fs):
    return [{k: (v.tolist() if isinstance(v, np.ndarray) else (bool(v) if isinstance(v, np.bool_) else v))
             for k, v in f.items()} for f in fs]


def diff(fo, fd, kinds=('hole', 'boss')):
    """match each original hole/boss to the designed table: same axis line, diameter, span, ends"""
    rows = []
    for f in [f for f in fo if f['kind'] in kinds]:
        best = None
        for g in fd:
            if g['kind'] != f['kind'] or not _close(f, g, 0.1) or abs(g['r'] - f['r']) > 0.05: continue
            ov = min(f['t1'], g['t1']) - max(f['t0'], g['t0'])
            if ov > 0 and (best is None or ov > best[0]): best = (ov, g)
        if best is None: status = 'MISSING'
        else:
            g = best[1]; probs = []
            if abs(g['t0'] - f['t0']) > 0.15 or abs(g['t1'] - f['t1']) > 0.15:
                probs.append(f"span {g['t0']:.2f}..{g['t1']:.2f} vs {f['t0']:.2f}..{f['t1']:.2f}")
            if f['kind'] == 'hole' and g.get('ends') != f.get('ends'): probs.append(f"ends {g.get('ends')} vs {f.get('ends')}")
            status = 'ok' if not probs else 'DIFF ' + '; '.join(probs)
        rows.append((status, f))
    return rows


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--diff':
        mo, md = trimesh.load(a[1]), trimesh.load(a[2])
        fo, fd = extract(mo), extract(md)
        rows = diff(fo, fd)
        for st, f in rows: print(f"{'ok  ' if st == 'ok' else 'FAIL'} {fmt(f)}" + ('' if st == 'ok' else f"\n       -> {st}"))
        print(f"{sum(s == 'ok' for s, _ in rows)}/{len(rows)} features match")
    else:
        fs = extract(trimesh.load(a[0]))
        for f in sorted(fs, key=lambda f: (f['kind'], -f['r'])):
            if f['kind'] in ('hole', 'boss') or (f['cover'] >= 80 and np.abs(f['axis']).max() > 0.999): print(fmt(f))
        if '--json' in a: json.dump(to_json(fs), open(a[a.index('--json') + 1], 'w'), indent=1)
