"""Fast preview skeleton straight from rig.py ops (no Fusion): solids unioned, big cuts (plate cut / cavity / cone) applied,
small holes skipped. build(names=None) -> {object name: obj}, objects at rest pose, mm."""
import sys, os, math, importlib
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import rig; importlib.reload(rig)

def _arc(p, m, q, n=10):
    (x1, y1), (x2, y2), (x3, y3) = p, m, q
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-9: return [p, q]
    ux = ((x1*x1 + y1*y1) * (y2 - y3) + (x2*x2 + y2*y2) * (y3 - y1) + (x3*x3 + y3*y3) * (y1 - y2)) / d
    uy = ((x1*x1 + y1*y1) * (x3 - x2) + (x2*x2 + y2*y2) * (x1 - x3) + (x3*x3 + y3*y3) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy); a1, a2, a3 = (math.atan2(y - uy, x - ux) for x, y in (p, m, q))
    def ccw(a, b): return (b - a) % (2 * math.pi)
    sweep = ccw(a1, a3);
    if ccw(a1, a2) > sweep: sweep -= 2 * math.pi            # go the way that passes m
    k = max(3, int(abs(sweep) / (math.pi / 12)) + 1)
    return [(ux + r * math.cos(a1 + sweep * i / k), uy + r * math.sin(a1 + sweep * i / k)) for i in range(k + 1)]

def outline_pts(ol):
    if ol[0][0] == 'C':
        (c, r) = ol[0][1], ol[0][2]; n = max(16, int(r * 2)); return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    P = []
    for s in ol:
        seg = [s[1], s[2]] if s[0] == 'L' else _arc(s[1], s[2], s[3])
        for q in seg:
            if not P or math.hypot(q[0] - P[-1][0], q[1] - P[-1][1]) > 1e-4: P.append(q)
    if len(P) > 1 and math.hypot(P[0][0] - P[-1][0], P[0][1] - P[-1][1]) < 1e-4: P.pop()
    return P

def _mesh(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def prism(name, op):
    o_, u, v = np.array(op['o']), np.array(op['u']), np.array(op['v']); w = np.cross(u, v); t0, t1 = op['t']
    P = outline_pts(op['outline']); n = len(P)
    a = np.array(P); area = 0.5 * np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])
    if area < 0: P = P[::-1]
    V = [o_ + u * x + v * y + w * t for t in (t0, t1) for x, y in P]
    F = [list(range(n))[::-1], [n + i for i in range(n)]] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    return _mesh(name, V, F)

def cylinder(name, p, q, r, r2=None, seg=20):
    p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.linalg.norm(d); d /= L
    ref = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0]); e1 = np.cross(ref, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    r2 = r if r2 is None else r2; V = []
    for c, rr in ((p, r), (q, r2)):
        for i in range(seg):
            a = 2 * math.pi * i / seg; V.append(c + rr * (math.cos(a) * e1 + math.sin(a) * e2))
    F = [list(range(seg))[::-1], [seg + i for i in range(seg)]] + [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
    return _mesh(name, V, F)

def sphere(name, c, r):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); o.data.transform(Matrix.Translation(c)); return o

def band(name, op, nphi=24, nth=12):
    c = np.array(op['c']); th = np.radians(np.linspace(op['th0'], op['th1'], nth + 1)); ph = np.linspace(0, math.pi, nphi + 1)
    def pt(r, f, t): return c + r * np.array([math.cos(f), math.sin(f) * math.cos(t), math.sin(f) * math.sin(t)])
    V = [pt(r, f, t) for r in (op['r0'], op['r1']) for f in ph for t in th]
    W = (nphi + 1) * (nth + 1); idx = lambda k, i, j: k * W + i * (nth + 1) + j; F = []
    for i in range(nphi):
        for j in range(nth):
            F.append([idx(1, i, j), idx(1, i + 1, j), idx(1, i + 1, j + 1), idx(1, i, j + 1)])
            F.append([idx(0, i, j), idx(0, i, j + 1), idx(0, i + 1, j + 1), idx(0, i + 1, j)])
    for i in range(nphi):
        for j, s in ((0, 1), (nth, -1)):
            q = [idx(0, i, j), idx(0, i + 1, j), idx(1, i + 1, j), idx(1, i, j)]; F.append(q if s > 0 else q[::-1])
    for j in range(nth):
        for i, s in ((0, 1), (nphi, -1)):
            q = [idx(0, i, j), idx(1, i, j), idx(1, i, j + 1), idx(0, i, j + 1)]; F.append(q if s < 0 else q[::-1])
    o = _mesh(name, V, F); _fix_normals(o); return o

def sweep(name, op, n=24):
    P = np.array(op['pts'], float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); S = []
    for k in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[k - 1:k + 3]
        for t in np.linspace(0, 1, n, endpoint=(k == len(P) - 3)):
            S.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    S = np.array(S); nn = np.array(op['n'], float); w, th = op['w'] / 2, op['th'] / 2; V = []
    for i in range(len(S)):
        t = S[min(i + 1, len(S) - 1)] - S[max(i - 1, 0)]; t /= np.linalg.norm(t)
        b = nn - t * nn.dot(t); b /= np.linalg.norm(b); u = np.cross(b, t)
        V += [S[i] + u * a * w + b * c * th for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m = len(S); F = [[0, 1, 2, 3][::-1], [4 * (m - 1) + k for k in range(4)]]
    for i in range(m - 1):
        for k in range(4): F.append([4 * i + k, 4 * i + (k + 1) % 4, 4 * (i + 1) + (k + 1) % 4, 4 * (i + 1) + k])
    o = _mesh(name, V, F); _fix_normals(o); return o

def _fix_normals(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

def solid(name, op):
    k = op['op']
    if k == 'plate': return prism(name, op)
    if k == 'cyl': return cylinder(name, op['p'], op['q'], op['r'])
    if k in ('sphere', 'cavity'): return sphere(name, op['c'], op['r'])
    if k == 'cone':
        base = np.array(op['c']) + np.array(op['d']) * op['h']; return cylinder(name, op['c'], base, 0.01, op['h'] * math.tan(math.radians(op['half'])))
    if k == 'band': return band(name, op)
    if k == 'sweep': return sweep(name, op)
    return None

def is_cut(op): return op['op'] in ('holes', 'cavity', 'cone') or (op['op'] == 'plate' and op.get('cut'))

def boolean(target, tools, operation):
    if not tools: return
    col = bpy.data.collections.new('_tools'); bpy.context.scene.collection.children.link(col)
    for t in tools:
        for c in t.users_collection: c.objects.unlink(t)
        col.objects.link(t)
    def _closed(o):                                              # MANIFOLD silently returns the target alone if any operand is not a closed 2-manifold
        ec = {}
        for p_ in o.data.polygons:
            for k_ in p_.edge_keys: ec[k_] = ec.get(k_, 0) + 1
        return all(c_ == 2 for c_ in ec.values())
    m = target.modifiers.new('b', 'BOOLEAN'); m.operation = operation; m.operand_type = 'COLLECTION'; m.collection = col; m.solver = 'MANIFOLD' if all(_closed(o) for o in [target] + list(tools)) else 'EXACT'
    bpy.context.view_layer.objects.active = target
    try: bpy.ops.object.modifier_apply(modifier=m.name)
    except Exception as e:
        print('BOOL FAIL', target.name, operation, e); target.modifiers.remove(m)
        if operation == 'UNION':                                   # fallback: plain join
            for t in tools:
                col.objects.unlink(t); bpy.context.scene.collection.objects.link(t)
            with bpy.context.temp_override(active_object=target, selected_editable_objects=[target] + list(tools)): bpy.ops.object.join()
            col = None if not col.objects else col
    for t in (list(col.objects) if col else []): bpy.data.objects.remove(t)
    if col: bpy.data.collections.remove(col)

def build_part(name, ops):
    """ops in order, like the Fusion build: runs of solids are unioned, runs of big cuts subtracted (a solid listed after a cut
    stays, e.g. bosses inside a cavity); holes and late cuts skipped"""
    ops = [o for o in ops if not (is_cut(o) and (o['op'] == 'holes' or (o.get('late') and not o.get('spot'))))]   # node spot-faces kept: they decide plate seating
    runs = []
    for i, o in enumerate(ops):
        c = is_cut(o)
        if not runs or runs[-1][0] != c: runs.append((c, []))
        runs[-1][1].append((i, o))
    tgt = None
    for c, items in runs:
        objs = [solid(f'{name}.{"c" if c else "s"}{i}', dict(o, cut=False) if c else o) for i, o in items]; objs = [x for x in objs if x]
        if not objs: continue
        if c:
            if tgt: boolean(tgt, objs, 'DIFFERENCE')
            else:
                for x in objs: bpy.data.objects.remove(x)
        elif tgt is None: tgt = objs[0]; tgt.name = name; boolean(tgt, objs[1:], 'UNION')
        else: boolean(tgt, objs, 'UNION')
    return tgt

def variants(skip=('HW_Pins_',)):
    for p in rig.parts():
        if p['name'].startswith(skip): continue
        if p['side'] == 'C': yield p['name'], p['ops']
        else:
            yield p['name'] + '_L', p['ops']; yield p['name'] + '_R', [rig.mirror_op(o) for o in p['ops']]

def build(names=None):
    out = {}
    for n, ops in variants():
        if names and n not in names: continue
        o = build_part(n, ops)
        if o: out[n] = o
    return out

if __name__ == '__main__':
    import time; t = time.time()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    objs = build(); print('BUILT', len(objs), 'parts in', round(time.time() - t, 1), 's')
    d = os.path.join(HERE, 'out', 'head_preview'); os.makedirs(d, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'out', 'blender', 'rig_preview.blend'))
