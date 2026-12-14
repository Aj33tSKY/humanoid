"""Plate-part analyser: find the layers of a part along its thin axis and fit each layer's outline
with a few lines and arcs (a human-style sketch), for designed_parts.build_layered.

usage: python layers.py <Instance__01> [...]   -> headv2/layers/<design>.json + a summary line per part
Spec: {frame: {o, u, v, n}, layers: [{t0, t1, outer: [loop], inner: [loop]}]}, loop = list of segments
('L', p0, p1) or ('A', p0, pm, p1), points in (u, v) mm; t along n from o.
"""
import sys, os, json
import numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

R = '/Users/ajeet/Desktop/humanoid/Head_v2/export/parts/'
OUT = os.path.join(os.path.dirname(__file__), 'layers')
HOLE_C = []
TOL = 0.06          # max deviation of a fitted line/arc from the outline, mm


def frame(m, axis=None):
    """thin axis: a world axis if the part is aligned to one, else PCA"""
    S, _ = trimesh.sample.sample_surface_even(m, 6000, seed=1)
    c = S.mean(0); w, V = np.linalg.eigh(np.cov((S - c).T))
    n = V[:, 0]
    if axis is not None: n = np.array(axis, float)
    k = int(np.argmax(np.abs(n)))
    if abs(n[k]) > 0.97:
        n = np.eye(3)[k]
        u = np.eye(3)[(k + 1) % 3]; v = np.cross(n, u)
    else:
        n = n / np.linalg.norm(n); u = V[:, 2] - n * (V[:, 2] @ n); u /= np.linalg.norm(u); v = np.cross(n, u)
    return n, u, v


def section(m, o, n, u, v, t):
    s = m.section(plane_origin=o + t * n, plane_normal=n)
    if s is None: return None
    polys = []
    for p in s.discrete:
        if len(p) < 4: continue
        q = (p - o) @ np.vstack([u, v]).T
        P = Polygon(q).buffer(0)
        if P.area > 0.05: polys.append(P)
    if not polys: return None
    # drilled holes are cut separately: drop small rings centred on a hole axis
    def drilled(P):
        if P.area > 80 or 4 * np.pi * P.area / P.length ** 2 < 0.97: return False
        d = 2 * np.sqrt(P.area / np.pi)
        return any(np.linalg.norm(np.array(P.centroid.coords[0]) - c) < 0.3 and min(abs(d - x) for x in ds) < 0.2 for c, ds in HOLE_C)
    polys = [P for P in polys if not drilled(P)]
    if not polys: return None
    # even-odd: rings nested inside others are holes
    out = None
    for P in sorted(polys, key=lambda P: -P.area):
        out = P if out is None else out.symmetric_difference(P)
    return out.buffer(0)


def _topo(S):
    ps = list(S.geoms) if isinstance(S, MultiPolygon) else [S]
    return (len(ps), sum(len(p.interiors) for p in ps))


def layers_of(m, o, n, u, v):
    d = (m.vertices - o) @ n; lo, hi = d.min(), d.max()
    ts = np.arange(lo + 0.05, hi - 0.04, 0.1)
    groups = []
    for t in ts:
        S = section(m, o, n, u, v, t)
        if S is None or S.is_empty: continue
        if groups and groups[-1]['S'].symmetric_difference(S).area < 0.03 * max(S.area, groups[-1]['S'].area):
            groups[-1]['t1'] = t; groups[-1]['ts'].append(t); groups[-1]['Slast'] = S
        else:
            groups.append(dict(t0=t, t1=t, S=S, Slast=S, ts=[t]))
    th = lambda g: g['t1'] - g['t0'] + 0.1
    # 1. tapers: a run of thin groups with the same topology whose outline moves steadily -> one loft
    out = []
    for g in groups:
        p = out[-1] if out else None
        if p is not None and th(g) < 1.6 and (th(p) < 1.6 or p.get('taper')) and _topo(g['S']) == _topo(p['Slast']):
            hd = p['Slast'].hausdorff_distance(g['S'])
            if 0.02 < hd < 3.0 * (g['t0'] - p['t1'] + 0.1) + 0.1:
                p['t1'] = g['t1']; p['ts'] += g['ts']; p['Slast'] = g['Slast']; p['taper'] = True
                continue
        out.append(g)
    groups = [g for g in out if not (g.get('taper') and th(g) < 0.5)] or out
    for g in groups:
        if g.get('taper') and th(g) < 0.5: g['taper'] = False
    # 2. thin end layer that is an inset of its neighbour = rounded / chamfered edge -> fillet on the neighbour
    for end in (0, -1):
        if len(groups) < 2: break
        g, c = groups[end], groups[1 if end == 0 else -2]
        if th(g) < 1.6 and not g.get('taper') and not c.get('taper') and c['S'].buffer(0.05).contains(g['S']) \
           and c['S'].hausdorff_distance(g['S']) < th(g) + 0.4:
            r = round(min(th(g), 1.5), 2)
            if end == 0: c['t0'] = g['t0']; c['ts'] = g['ts'] + c['ts']; c['round0'] = r
            else: c['t1'] = g['t1']; c['ts'] += g['ts']; c['round1'] = r
            groups.pop(end)
    # 3. other slivers: kept at the ends (standoff bosses), dropped inside (absorbed by neighbours)
    keep = [g for i, g in enumerate(groups) if th(g) >= 0.35 or i in (0, len(groups) - 1)]
    for i, g in enumerate(keep):
        g['a'] = lo if i == 0 else (keep[i - 1]['t1'] + g['t0']) / 2
        g['b'] = hi if i == len(keep) - 1 else (g['t1'] + keep[i + 1]['t0']) / 2
        if g.get('taper'):
            g['S'], g['S1'] = section(m, o, n, u, v, g['t0']), section(m, o, n, u, v, g['t1'])
            g['a'], g['b'] = (lo if i == 0 else g['t0']), (hi if i == len(keep) - 1 else g['t1'])
            # extend neighbours to meet the taper's ends
        elif not (g.get('round0') or g.get('round1')):
            g['S'] = section(m, o, n, u, v, g['ts'][len(g['ts']) // 2])
    for i in range(len(keep) - 1):                      # close gaps next to tapers
        if keep[i + 1].get('taper'): keep[i]['b'] = keep[i + 1]['a']
        if keep[i].get('taper'): keep[i + 1]['a'] = keep[i]['b']
    return keep, lo, hi


def _circle(P):
    x, y = P[:, 0], P[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; b = x * x + y * y
    (cx, cy, k), *_ = np.linalg.lstsq(A, b, rcond=None)
    r = np.sqrt(max(k + cx * cx + cy * cy, 1e-12))
    return np.array([cx, cy]), r


def _x2(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _line_dev(P):
    a, b = P[0], P[-1]; d = b - a; L = np.linalg.norm(d)
    if L < 1e-9: return 1e9
    return np.abs(_x2(d, P - a) / L).max()


def fit_loop(ring, step=0.15):
    """ring -> list of ('L', p0, p1) / ('A', p0, pm, p1), starting at the sharpest corner"""
    ls = ring if hasattr(ring, 'interpolate') else None
    L = ring.length; N = max(int(L / step), 24)
    P = np.array([ring.interpolate(i * L / N).coords[0] for i in range(N)])
    # start at the sharpest corner
    a = np.roll(P, 1, 0) - P; b = np.roll(P, -1, 0) - P
    ang = np.einsum('ij,ij->i', a, b) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-12)
    k = int(np.argmax(ang)); P = np.roll(P, -k, 0); P = np.vstack([P, P[:1]])
    segs = []; i = 0; n = len(P)
    while i < n - 1:
        # longest line
        j = i + 1
        while j + 1 < n and _line_dev(P[i:j + 2]) < TOL: j += 1
        jl = j
        # longest arc
        j = i + 2; ja = None
        while j < n:
            c, r = _circle(P[i:j + 1])
            if r > 80 or np.abs(np.linalg.norm(P[i:j + 1] - c, axis=1) - r).max() > TOL: break
            ja = j; j += 1
        if ja is not None and ja - i >= 4 and ja > jl + 1:
            mid = (i + ja) // 2
            segs.append(('A', P[i].tolist(), P[mid].tolist(), P[ja].tolist())); i = ja
        else:
            segs.append(('L', P[i].tolist(), P[jl].tolist())); i = jl
    # merge collinear consecutive lines
    out = []
    for s in segs:
        if out and s[0] == 'L' and out[-1][0] == 'L':
            a0, a1, b1 = np.array(out[-1][1]), np.array(out[-1][2]), np.array(s[2])
            d = b1 - a0
            if np.linalg.norm(d) > 0 and abs(_x2(d, a1 - a0)) / np.linalg.norm(d) < TOL:
                out[-1] = ('L', out[-1][1], s[2]); continue
        out.append(s)
    # a loop that is one arc (or a few arcs on one circle) is a circle
    if all(x[0] == 'A' for x in out):
        c, r = _circle(P)
        if np.abs(np.linalg.norm(P - c, axis=1) - r).max() < TOL:
            return [('C', [round(c[0], 3), round(c[1], 3)], round(float(r), 3))]
    return [(s[0],) + tuple([round(c, 3) for c in p] for p in s[1:]) for s in out]


def drills(fs, m):
    """stepped holes on every axis from the feature table: [{o: start point, d: direction, steps: [(dia, depth)], end}]"""
    runs = []
    for f in fs:
        if f['kind'] != 'hole': continue
        ax = f['axis'] / np.linalg.norm(f['axis'])
        k = int(np.argmax(np.abs(ax))); ax = ax if ax[k] > 0 else -ax           # canonical direction
        sg = np.sign(f['axis'] @ ax); e = f['ends'] if sg > 0 else f['ends'][::-1]
        tc = f['c'] @ ax
        runs.append(dict(ax=ax, p=f['c'] - tc * ax, a=tc - f['L'] / 2, b=tc + f['L'] / 2, d=2 * f['r'], ends=e))
    out = []
    while runs:
        g = [runs.pop(0)]
        same = [r for r in runs if abs(r['ax'] @ g[0]['ax']) > 0.999 and np.linalg.norm(r['p'] - g[0]['p']) < 0.15]
        g += same; runs = [r for r in runs if not any(r is x for x in same)]
        g.sort(key=lambda r: r['a'])
        chain = [g[0]]
        for r in g[1:]:
            if r['a'] - chain[-1]['b'] < 0.25: chain.append(r)
        ax, p0 = chain[0]['ax'], chain[0]['p']
        lo_open, hi_open = chain[0]['ends'][0].startswith('open'), chain[-1]['ends'][1].startswith('open')
        def far(t_end, dirn):                      # through: run on until the drill clears the part (<= 3 mm)
            o = p0 + t_end * ax + dirn * 0.05 * ax
            loc, _, _ = m.ray.intersects_location([o + dirn * 3.0 * ax], [-dirn * ax])
            ts = sorted(((q - o) @ (dirn * ax)) for q in loc) if len(loc) else []
            ts = [t for t in ts if 0 < t < 3.0]
            return (max(ts) if ts else 0.0) + 0.3
        if lo_open:
            steps = [[round(r['d'], 2), round(r['b'] - r['a'], 3)] for r in chain]
            end = 'through' if hi_open else chain[-1]['ends'][1]
            if end == 'through': steps[-1][1] = round(steps[-1][1] + far(chain[-1]['b'], 1), 3)
            out.append(dict(o=(p0 + chain[0]['a'] * ax).round(3).tolist(), d=ax.round(5).tolist(), steps=steps, end=end))
        elif hi_open:
            steps = [[round(r['d'], 2), round(r['b'] - r['a'], 3)] for r in chain[::-1]]
            out.append(dict(o=(p0 + chain[-1]['b'] * ax).round(3).tolist(), d=(-ax).round(5).tolist(), steps=steps, end=chain[0]['ends'][0]))
    for h in out:
        if h['end'] not in ('through', 'flat', 'drill'): h['end'] = 'flat'
        if h['end'] == 'through': h['end'] = 'flat'           # the extension already clears the part
    return out


def analyse(inst, axis=None):
    m = trimesh.load(R + inst + '.stl')
    import features as F                                   # the holes' common axis is the plate normal
    fs = F.extract(m)
    ax = [f['axis'] for f in fs if f['kind'] == 'hole']
    n, u, v = frame(m, axis if axis is not None else (ax[0] if ax else None))
    o = np.zeros(3)
    holes = drills(fs, m)
    global HOLE_C; HOLE_C = [(np.array([np.array(h['o']) @ u, np.array(h['o']) @ v]), [st[0] for st in h['steps']])
                             for h in holes if abs(abs(np.array(h['d']) @ n) - 1) < 1e-3]
    groups, lo, hi = layers_of(m, o, n, u, v)
    spec = dict(instance=inst, frame=dict(o=o.tolist(), u=u.tolist(), v=v.tolist(), n=n.tolist()), layers=[])
    nseg = 0
    for g in groups:
        S = g['S']
        polys = list(S.geoms) if isinstance(S, MultiPolygon) else [S]
        outer = [fit_loop(p.exterior) for p in polys]
        prev = spec['layers'][-1] if spec['layers'] else None   # same outline as the layer below: reuse its sketch
        if prev is not None and prev.get('_S') is not None and 'outer_top' not in prev:
            PS = prev['_S']
            if _topo(PS) == _topo(S) and PS.exterior.hausdorff_distance(S.exterior) < 0.12 if isinstance(S, Polygon) and isinstance(PS, Polygon) else False:
                outer = prev['outer']
        inner = [fit_loop(r) for p in polys for r in p.interiors]
        nseg += sum(len(l) for l in outer + inner)
        ly = dict(t0=round(g['a'], 3), t1=round(g['b'], 3), outer=outer, inner=inner)
        for k in ('round0', 'round1'):
            if g.get(k): ly[k] = g[k]
        if g.get('taper') and isinstance(S, Polygon) and isinstance(g['S1'], Polygon):
            ly['outer_top'] = [fit_loop(g['S1'].exterior)]
            ly['inner'] = []
        ly['_S'] = S
        spec['layers'].append(ly)
    # fidelity: rebuild volume from layers vs mesh
    vol = sum(g['S'].area * (g['b'] - g['a']) for g in groups)
    for ly in spec['layers']: ly.pop('_S', None)
    spec['holes'] = holes
    spec['fidelity'] = round(vol / m.volume, 3)
    spec['segments'] = nseg
    return spec


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    AUTO = '--auto' in sys.argv
    for arg in [a for a in sys.argv[1:] if a != '--auto']:
        inst, _, name = arg.partition(':')               # Instance__02:DesignName for a different design
        s = analyse(inst)
        if '--auto' in sys.argv[1:2] or AUTO:              # try the three world axes, keep the simplest good one
            best = s
            for k in range(3):
                t = analyse(inst, np.eye(3)[k])
                ok = lambda x: 0.95 <= x['fidelity'] <= 1.3
                if ok(t) and (not ok(best) or len(t['layers']) < len(best['layers'])): best = t
            s = best
        name = name or inst.split('__')[0]
        json.dump(s, open(os.path.join(OUT, name + '.json'), 'w'))
        print(f"{inst:24s} n={np.round(s['frame']['n'], 3).tolist()} layers={len(s['layers'])} "
              f"[{', '.join(f'{l['t0']:.2f}..{l['t1']:.2f}' for l in s['layers'])}] holes={len(s['holes'])} segs={s['segments']} vol ratio={s['fidelity']}")
