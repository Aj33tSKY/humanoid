"""Connection list for Head_v2: every screw / shoulder screw / insert in the original assembly, its axis, and the
parts it passes through, in order from under the head to the tip, with the hole each part has there.

usage: python connections.py [--only NAME_SUBSTRING]
writes headv2/connections.json and docs/CONNECTIONS.md
"""
import sys, os, re, json, glob
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import features as F

PARTS = "/Users/ajeet/Desktop/humanoid/Head_v2/export/parts/"
HERE = os.path.dirname(os.path.abspath(__file__))
CONN_RE = re.compile(r"Hex_socket_head_cap_screw|Shoulder|Insert")
OFFS = np.array([0.05, 0.2, 0.5, 1.0, 2.0, 4.0])     # radial probes beyond the connector surface


def connector_geom(m):
    """axis (unit, head -> tip), radial profile and segments of a round fastener"""
    S, _ = trimesh.sample.sample_surface_even(m, 20000, seed=0)
    c = S.mean(0)                                                  # on the axis for a round part
    w, v = np.linalg.eigh(np.cov((S - c).T)); ax = v[:, 2]        # long direction
    # refine the axis: the direction along which the radial spread is most uniform is the axis
    ax = ax / np.linalg.norm(ax)
    if np.abs(ax).max() > 0.995: ax = np.eye(3)[np.argmax(np.abs(ax))] * np.sign(ax[np.argmax(np.abs(ax))])
    d = S - c; t = d @ ax; r = np.linalg.norm(d - np.outer(t, ax), axis=1)
    bins = np.arange(t.min(), t.max() + 0.25, 0.25)
    prof = []
    for a, b in zip(bins[:-1], bins[1:]):
        s = (t >= a) & (t < b)
        prof.append(np.percentile(r[s], 90) if s.sum() > 5 else np.nan)
    prof = np.array(prof)
    # head = the fatter end; flip so the axis runs head -> tip
    n = max(2, len(prof) // 4)
    if np.nanmean(prof[:n]) < np.nanmean(prof[-n:]):
        ax = -ax; t = -t; prof = prof[::-1]; bins = -bins[::-1]
    t0, t1 = bins[0], bins[-1]
    # segments of constant radius
    segs = []
    for i, rr in enumerate(prof):
        if np.isnan(rr): continue
        if segs and abs(segs[-1][2] - rr) < 0.2: segs[-1][1] = bins[i + 1]; segs[-1][2] = max(segs[-1][2], rr)
        else: segs.append([bins[i], bins[i + 1], rr])
    segs = [s for s in segs if s[1] - s[0] >= 0.5]
    return ax, c, t0, t1, segs


def r_at(segs, t):
    for a, b, r in segs:
        if a - 0.13 <= t <= b + 0.13: return r
    return segs[-1][2]


def probe(part, ax, c, t0, t1, segs):
    """per axial station: smallest probe offset at which the part surrounds the axis (None = not there)"""
    u = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
    ang = np.linspace(0, 2 * np.pi, 8, endpoint=False); ring = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
    ts = np.arange(t0 - 1.5, t1 + 1.5, 0.5)
    pts = []
    for t in ts:
        base = c + t * ax; rr = r_at(segs, min(max(t, t0), t1))
        pts.append(base[None])
        for o in OFFS: pts.append(base + (rr + o) * ring)
    P = np.vstack(pts)
    inside = part.contains(P).reshape(len(ts), 1 + 8 * len(OFFS))
    out = []
    for i, t in enumerate(ts):
        if inside[i, 0]: out.append((t, 'solid', 0.0)); continue
        ring_in = inside[i, 1:].reshape(len(OFFS), 8).sum(1)
        k = np.flatnonzero(ring_in >= 6)
        if len(k): out.append((t, 'hole', OFFS[k[0]]))
        elif inside[i, 1:].any(): out.append((t, 'touch', None))
    return out


def summarise(stations, segs):
    if not stations: return None
    ts = np.array([s[0] for s in stations])
    holes = [s for s in stations if s[1] == 'hole']; solid = [s for s in stations if s[1] == 'solid']
    if not holes and not solid: return None                        # only grazes the outside
    rel = []
    if solid: rel.append('SOLID (no hole modelled)')
    if holes:
        gaps = np.array([s[2] for s in holes])
        rr = np.array([r_at(segs, s[0]) for s in holes])
        # hole diameter bracket: between (r + previous offset) and (r + offset)
        lo = 2 * (rr + np.array([OFFS[max(0, list(OFFS).index(g) - 1)] if g > OFFS[0] else 0 for g in gaps]))
        hi = 2 * (rr + gaps)
        rel.append(f"hole d {np.median(lo):.1f}-{np.median(hi):.1f} (screw d {2*np.median(rr):.1f})")
    return dict(t0=float(ts.min()), t1=float(ts.max()), desc='; '.join(rel),
                clearance=float(np.median([s[2] for s in holes])) if holes else 0.0, solid=bool(solid))


def _dilate(lin, k=2):
    sys.path.insert(0, os.path.join(HERE, 'motion'))
    from voxcache import DIMS
    idx = np.array(np.unravel_index(lin, DIMS)).T
    off = np.array([(a, b, c) for a in range(-k, k + 1) for b in range(-k, k + 1) for c in range(-k, k + 1)])
    j = (idx[:, None, :] + off[None]).reshape(-1, 3)
    ok = np.all((j >= 0) & (j < DIMS), 1)
    return np.unique(np.ravel_multi_index(j[ok].T, DIMS))


def main(only=None):
    files = sorted(glob.glob(PARTS + "*.stl"))
    names = [os.path.basename(f)[:-4] for f in files]
    V = dict(np.load(os.path.join(HERE, 'motion', 'vox_0p5.npz')))
    meshes = {}
    def M(n):
        if n not in meshes: meshes[n] = trimesh.load(PARTS + n + ".stl")
        return meshes[n]
    conns = [n for n in names if CONN_RE.search(n) and (not only or only in n)]
    result = []
    for cn in conns:
        m = M(cn)
        ax, c, t0, t1, segs = connector_geom(m)
        if cn not in V: print(cn, 'outside voxel cache, skipped'); continue
        near = _dilate(V[cn], 2)
        cands = [n for n in V if n != cn and np.intersect1d(near, V[n], assume_unique=True).size > 0]
        hits = []
        for n in cands:
            s = summarise(probe(M(n), ax, c, t0, t1, segs), segs)
            if s: hits.append(dict(part=n, **s))
        hits.sort(key=lambda h: h['t0'])
        head = segs[0]
        entry = dict(connector=cn, type=cn.split('__')[0], axis=ax.round(4).tolist(),
                     head_point=(c + head[1] * ax).round(3).tolist(),          # under-head point
                     tip_point=(c + t1 * ax).round(3).tolist(),
                     segments=[dict(from_head=round(a - head[1], 2), to=round(b - head[1], 2), d=round(2 * r, 2)) for a, b, r in segs],
                     parts=[dict(part=h['part'], from_head=round(h['t0'] - head[1], 2), to=round(h['t1'] - head[1], 2),
                                 desc=h['desc']) for h in hits])
        result.append(entry)
        print(f"{cn}: " + " | ".join(f"{p['part']} [{p['from_head']}..{p['to']}] {p['desc']}" for p in entry['parts']), flush=True)
        if len(meshes) > 40: meshes.clear()                        # keep memory low
    json.dump(result, open(os.path.join(HERE, 'connections.json'), 'w'), indent=1)
    write_md(result)


def write_md(result):
    L = ["# Head_v2 connection list", "",
         "Generated by `headv2/connections.py` from the original assembly STLs. Positions in mm (assembly frame).",
         "`from_head` = distance along the fastener from the underside of its head (negative = inside the head zone).", ""]
    for e in result:
        segs = ', '.join(f"d{s['d']} {s['from_head']}..{s['to']}" for s in e['segments'])
        L.append(f"## {e['connector']}")
        L.append(f"- axis {e['axis']}  under-head point {e['head_point']}  tip {e['tip_point']}")
        L.append(f"- body: {segs}")
        for p in e['parts']: L.append(f"  - **{p['part']}** {p['from_head']}..{p['to']}: {p['desc']}")
        if not e['parts']: L.append("  - (no parts found)")
        L.append("")
    # per-part index: every fastener axis each part must provide a hole for
    idx = {}
    for e in result:
        ax = np.array(e['axis']); hp = np.array(e['head_point']); dmax = max(sg['d'] for sg in e['segments'])
        for p in e['parts']:
            if CONN_RE.search(p['part']) or 'washer' in p['part'].lower(): continue
            a = hp + p['from_head'] * ax; b = hp + p['to'] * ax
            d = p['desc']
            role = ('threads into solid (no hole modelled)' if 'SOLID' in d else
                    'head pocket' if p['to'] <= 0.5 else
                    'clearance' if 'hole d' in d and float(d.split('hole d ')[1].split('-')[0]) >= float(d.split('screw d ')[1].rstrip(')')) + 0.25 else
                    'fit / tapped')
            idx.setdefault(p['part'], []).append(dict(connector=e['connector'], axis=e['axis'], start=a.round(2).tolist(),
                                                     end=b.round(2).tolist(), desc=d, role=role))
    json.dump(idx, open(os.path.join(HERE, 'connections_by_part.json'), 'w'), indent=1)
    L += ["", "# By part", "", "Every fastener axis a part must carry. start/end = where the fastener runs inside the part.", ""]
    for part in sorted(idx):
        L.append(f"## {part}")
        for h in idx[part]:
            L.append(f"- {h['role']}: {h['connector'].split('__')[0]} axis {h['axis']} from {h['start']} to {h['end']} ({h['desc']})")
        L.append("")
    os.makedirs(os.path.join(HERE, '..', 'docs'), exist_ok=True)
    open(os.path.join(HERE, '..', 'docs', 'CONNECTIONS.md'), 'w').write('\n'.join(L))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[a.index('--only') + 1] if '--only' in a else None)
