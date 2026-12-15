"""Mechanical face plates (reference Valentine/Husk style), built like CAD parts, not sculpted:
  shell  = constant-thickness T slice of ONE simple surface (sphere | vertical cylinder | plane) fitted to the target skin
           under the plate, lifted `lift` mm;
  cutter = the outline (lines + 3-point arcs, filleted corners) drawn in the FRONT view (x, z mm), projected onto the
           surface and extruded along the surface normal -> walls square to the face, crisp edges;
  plate  = shell INTERSECT cutter, 0.5 mm edge break (bevel), Ø9 posts down to the part's face nodes.
Blender -b --factory-startup --python blender/mech_plates.py [-- names]  -> out/blender/plates.blend (+ renders mech_*.png)
check_plates.py runs unchanged on the result.  Left side (x > 0) is drawn; *_L plates are mirrored to *_R."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import *

T = 3.0                      # plate thickness (reference plates read ~3 mm)
EYE = (44.9, 0.0)            # eye centre, front view (x, z) mm  (rig EX 37.455 x 1.2)

# ---------------------------------------------------------------- outline geometry (front view, x z mm)
def arc3(p0, pm, p1, step=0.5):
    """circular arc p0 -> p1 through pm"""
    (ax, ay), (bx, by), (cx, cy) = p0, pm, p1
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, am, a1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (p0, pm, p1))
    def ccw(a, b): return (b - a) % (2 * math.pi)
    if ccw(a0, am) <= ccw(a0, a1): sweep = ccw(a0, a1)               # going ccw from a0 passes am before a1
    else: sweep = -ccw(a1, a0)
    n = max(4, int(abs(sweep) * r / step))
    return np.array([(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)])

def outline(spec, rdef=2.0, step=0.4):
    """spec: [start(x,z[,r]), item, ...]; item = (x,z[,r]) straight line to it | ('arc', mid, (x,z[,r])) 3-point arc.
    r = fillet radius at that vertex (default rdef). Closed back to start (line) unless the last item ends on it."""
    st = spec[0]; cur = np.array(st[:2], float); pieces, rads = [], []
    items = list(spec[1:])
    for it in items:
        if isinstance(it[0], str):
            end = it[2]; P = arc3(tuple(cur), it[1], tuple(end[:2]))
        else:
            end = it; P = np.array([cur, end[:2]], float)
        pieces.append(P); rads.append(end[2] if len(end) > 2 else rdef); cur = np.array(end[:2], float)
    if np.linalg.norm(cur - np.array(st[:2])) > 1e-6:
        pieces.append(np.array([cur, st[:2]], float)); rads.append(st[2] if len(st) > 2 else rdef)
    else: rads[-1] = st[2] if len(st) > 2 else rads[-1]
    def dense(P):
        out = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(np.linalg.norm(b - a) / step))
            out += [a + (b - a) * (i / n) for i in range(1, n + 1)]
        return np.array(out)
    pieces = [dense(P) for P in pieces]
    def cum(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    trims = [[0.0, 0.0] for _ in pieces]; corners = []
    for i in range(len(pieces)):                      # join at the end of piece i
        A, B = pieces[i], pieces[(i + 1) % len(pieces)]
        di = A[-1] - A[-2]; do = B[1] - B[0]; di /= np.linalg.norm(di); do /= np.linalg.norm(do)
        turn = math.acos(max(-1, min(1, float(di @ do))))
        r = rads[i]; t = 0.0
        if turn > math.radians(3) and r > 0:
            t = min(r * math.tan(turn / 2), 0.45 * cum(A)[-1], 0.45 * cum(B)[-1])
        trims[i][1] = t; trims[(i + 1) % len(pieces)][0] = t; corners.append(t)
    def at(P, s):
        c = cum(P); j = min(max(np.searchsorted(c, s) - 1, 0), len(P) - 2); f = (s - c[j]) / max(c[j + 1] - c[j], 1e-9)
        return P[j] + (P[j + 1] - P[j]) * f
    out = []
    for i, P in enumerate(pieces):
        c = cum(P); a, b = trims[i][0], c[-1] - trims[i][1]
        seg = [at(P, a)] + [q for q, s in zip(P, c) if a < s < b] + [at(P, b)]
        out += seg
        t = trims[i][1]; B = pieces[(i + 1) % len(pieces)]
        if t > 0:                                     # quadratic fillet through the corner
            p0, ctl, p1 = at(P, b), P[-1], at(B, trims[(i + 1) % len(pieces)][0])
            for k in range(1, 8):
                u = k / 8; out.append((1 - u) ** 2 * p0 + 2 * u * (1 - u) * ctl + u * u * p1)
    out = np.array(out); keep = [0]
    for k in range(1, len(out)):
        if np.linalg.norm(out[k] - out[keep[-1]]) > 0.05: keep.append(k)
    out = out[keep]
    if np.linalg.norm(out[0] - out[-1]) < 0.05: out = out[:-1]
    a = 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
    return out if a > 0 else out[::-1]

def pip(P, C):
    x, y = P[:, 0], P[:, 1]; ins = np.zeros(len(P), bool); j = len(C) - 1
    for i in range(len(C)):
        xi, yi, xj, yj = C[i, 0], C[i, 1], C[j, 0], C[j, 1]
        ins ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return ins

# ---------------------------------------------------------------- the plates (left side; reference frames plate_frames/eye_t13.png, eye34_t9.png)
EX, EZ = EYE
P = dict(
 # brow crescent: orbital rim from a point beside the nose root, over the eye, tail curling down the outer side
 Eyebrow_L=dict(part='Eyebrow_L', surf='sphere', lift=1.5,
     o=[(14, 9, 0.8), ('arc', (EX, 41), (70, -9, 0.8)), ('arc', (EX + 2, 23), (14, 9, 0.8))]),
 # under-eye crescent: lower orbital rim, point at the inner corner
 UnderEye_L=dict(part='Cheek_L', surf='sphere', lift=1.0,
     o=[(19, -5, 0.8), ('arc', (EX, -22.5), (67, -17, 0.8)), ('arc', (EX - 2, -37), (19, -5, 0.8))]),
 # cheekbone: under the under-eye crescent, diagonal lower edge
 Cheek_L=dict(part='Cheek_L', surf='sphere', lift=1.0,
     o=[(16, -15), ('arc', (EX - 2, -39.5), (70, -21)), (80, -26, 3), (82, -38, 4), (24, -52, 3), (16, -36)]),
 # side forehead: lower edge concentric above the brow crescent, inner point down beside the centre plate
 Brow_L=dict(part='BrowSlider_L', surf='sphere', lift=3.0,
     o=[(11, 17, 0.8), ('arc', (EX, 44.5), (74, -3, 1.0)), (84, 30, 6), (80, 96, 8), (24, 100, 3), (13, 60)]),
 # centre forehead: wide top, concave sides into a tab down to the nose root
 BrowC=dict(part='BrowCSlider', surf='sphere', lift=2.5,
     o=[(-20, 100, 3), (20, 100, 3), ('arc', (11, 64), (6.5, 32, 1.5)), (0, 27, 1.0), (-6.5, 32, 1.5), ('arc', (-11, 64), (-20, 100, 3))]),
 # nose bridge: tapered, flared at the bottom
 NoseBridge=dict(part='NoseBridge', surf='sphere', lift=1.5,
     o=[(-5.5, 22, 2), (5.5, 22, 2), (8, -14, 4), (11, -32, 3), (-11, -32, 3), (-8, -14, 4)]),
)

# ---------------------------------------------------------------- construction
def skin_bvh():
    bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); h = bpy.context.selected_objects[0]
    b = BVHTree.FromObject(h, bpy.context.evaluated_depsgraph_get()); bpy.data.objects.remove(h); return b

def skin_pts(bvh, C):
    lo, hi = C.min(0), C.max(0); g = np.mgrid[lo[0]:hi[0]:1.5, lo[1]:hi[1]:1.5].reshape(2, -1).T
    g = g[pip(g, C)]; out = []
    for x, z in g:
        h = bvh.ray_cast(Vector((x, 300, z)), Vector((0, -1, 0)), 600)
        if h[0] is not None: out.append(tuple(h[0]))
    for x, z in C[::4]:
        h = bvh.ray_cast(Vector((x, 300, z)), Vector((0, -1, 0)), 600)
        if h[0] is not None: out.append(tuple(h[0]))
    return np.array(out)

def fit(kind, S, rmin=35.0):
    """convex-constrained: centre on the patch's inward normal, radius searched (a CAD-style single surface, never concave)"""
    m = S.mean(0); n = np.linalg.svd(S - m)[2][2]
    out = m - np.array([0.0, -40.0, -30.0]); n = n if n @ out > 0 else -n
    if kind == 'plane': return dict(kind='plane', c=m, n=n, r=1e9)
    best = None
    for R in np.geomspace(rmin, 800, 80):
        c = m - n * R
        dist = np.linalg.norm(S - c, axis=1) if kind == 'sphere' else np.linalg.norm((S - c)[:, :2], axis=1)
        e = float(np.std(dist))
        if best is None or e < best[0]: best = (e, c, R)
    return dict(kind=kind, c=best[1], r=best[2], err=best[0])

def hit(sf, x, z, R):
    """front intersection of the ray (x, +inf, z) -> -y with the surface lifted to radius R (plane: offset R)"""
    if sf['kind'] == 'plane':
        c = sf['c'] + sf['n'] * R; n = sf['n']; y = c[1] - (n[0] * (x - c[0]) + n[2] * (z - c[2])) / n[1]
        return np.array([x, y, z]), n
    c = sf['c']
    if sf['kind'] == 'sphere': rr = R * R - (x - c[0]) ** 2 - (z - c[2]) ** 2
    else: rr = R * R - (x - c[0]) ** 2
    y = c[1] + math.sqrt(max(rr, 0.0)); p = np.array([x, y, z])
    nv = p - c if sf['kind'] == 'sphere' else np.array([p[0] - c[0], p[1] - c[1], 0.0])
    return p, nv / np.linalg.norm(nv)

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o

def shell(sf, R, mean_n):
    """closed solid between the surface at R and R - T"""
    bm = bmesh.new()
    if sf['kind'] == 'plane':
        n = Vector(sf['n']); c = Vector(sf['c']) + n * (R - T / 2)
        bmesh.ops.create_cube(bm, size=1.0); M = n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((400, 400, T, 1))
        M.translation = c; bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return mesh_obj('shell', bm)
    for rad, flip in ((R, False), (R - T, True)):
        tmp = bmesh.new()
        if sf['kind'] == 'sphere':
            bmesh.ops.create_uvsphere(tmp, u_segments=256, v_segments=128, radius=rad)
            ax = Vector(mean_n).orthogonal().normalized(); rot = Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()   # poles off the plate
            bmesh.ops.transform(tmp, matrix=rot, verts=tmp.verts)
        else:
            bmesh.ops.create_cone(tmp, cap_ends=True, segments=720, radius1=rad, radius2=rad, depth=600)
        bmesh.ops.translate(tmp, vec=Vector(sf['c']), verts=tmp.verts)
        if flip: bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return mesh_obj('shell', bm)

def cutter(Q, N):
    """outline loop Q on the surface, normals N: loft from Q - 25N to Q + 25N, fan caps"""
    bm = bmesh.new(); n = len(Q)
    inn = [bm.verts.new(q - 25 * nn) for q, nn in zip(Q, N)]; out = [bm.verts.new(q + 25 * nn) for q, nn in zip(Q, N)]
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((inn[i], inn[j], out[j], out[i]))
    ci = bm.verts.new(np.mean([v.co for v in inn], 0)); co = bm.verts.new(np.mean([v.co for v in out], 0))
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((inn[j], inn[i], ci)); bm.faces.new((out[i], out[j], co))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj('cut', bm)

def build(name, d, sbvh, NB, mat_):
    C = outline(d['o'])
    S = skin_pts(sbvh, C); sf = fit(d['surf'], S)
    if sf['kind'] != 'plane':                         # lift: shift R so the surface sits `lift` above the skin on average
        dist = np.linalg.norm(S - sf['c'], axis=1) if sf['kind'] == 'sphere' else np.linalg.norm((S - sf['c'])[:, :2], axis=1)
        R = float(np.mean(dist)) + d.get('lift', 0.0) + T          # outer face = skin + lift + T  (back face = skin + lift)
    else: R = d.get('lift', 0.0) + T
    QN = [hit(sf, x, z, R) for x, z in C]; Q = np.array([q for q, _ in QN]); N = np.array([nn for _, nn in QN])
    Q = Q - N * (T / 2)                               # loop at mid-thickness
    sh = shell(sf, R, N.mean(0)); cu = cutter(Q, N)
    bo = sh.modifiers.new('b', 'BOOLEAN'); bo.operation = 'INTERSECT'; bo.object = cu; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = sh; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cu)
    sh.name = name; sh.data.name = name
    pb = BVHTree.FromObject(sh, bpy.context.evaluated_depsgraph_get()); posts = []; rep = []
    for nd in NB.get(d['part'], []):
        p, nv = Vector(nd['front_centre']), Vector(nd['normal']).normalized()
        h = pb.ray_cast(p - nv * 30, nv, 80)
        if h[0] is None: rep.append('miss'); continue
        L = (h[0] - p).dot(nv); rep.append(round(L, 1))
        if L > 0.2:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.5, depth=L + 0.8, location=(0, 0, (L + 0.8) / 2))
            c = bpy.context.object; c.matrix_world = Matrix.Translation(p) @ nv.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ c.matrix_world; posts.append(c)
    for s in bpy.context.selected_objects: s.select_set(False)
    for c in posts: c.select_set(True)
    sh.select_set(True); bpy.context.view_layer.objects.active = sh
    if posts: bpy.ops.object.join()
    bv = sh.modifiers.new('edge', 'BEVEL'); bv.width = 0.5; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    sh.data.materials.append(mat_)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    sh['part'] = d['part']; sh['nodes'] = len(rep)
    print('PLATE %-12s on %-13s %-6s R %6.1f fit err %.1f  verts %5d  posts %s' % (name, d['part'], sf['kind'], R, sf.get('err', 0), len(sh.data.vertices), rep))
    return sh

def mirrored(P):
    out = {}
    for k, d in P.items():
        out[k] = d
        if k.endswith('_L'):
            m = dict(d); m['part'] = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            def mx(it):
                if isinstance(it[0], str): return (it[0], (-it[1][0], it[1][1]), mx(it[2]))
                return (-it[0],) + tuple(it[1:])
            m['o'] = [mx(it) for it in d['o']]
            out[k[:-2] + '_R'] = m
    return out

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
    reset(); sbvh = skin_bvh(); sk = import_skeleton(); fr = anim()
    lid_m, eye_m = mat('lid', (0.55, 0.56, 0.58), 0.5), mat('eyeball', (0.97, 0.97, 0.97), 0.3)
    for n_, o_ in sk.items():
        if n_.startswith(('LidUp_', 'LidLow_')): o_.data.materials.clear(); o_.data.materials.append(lid_m)
        elif n_.startswith('Eye_'): o_.data.materials.clear(); o_.data.materials.append(eye_m)
    NB = {}
    for n in nodes(): NB.setdefault(n['part'], []).append(n)
    pm = mat('plate', (0.86, 0.86, 0.84), 0.75); c = coll('Plates')
    for k, d in mirrored(P).items():
        if only and k not in only and k[:-2] + '_L' not in only: continue
        o = build('FP_' + k, d, sbvh, NB, pm)
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
        if d['part'] in sk: o.parent = sk[d['part']]; o.matrix_parent_inverse = Matrix.Identity(4)
    keyframe_all(sk, fr)
    render_setup(1100, 1100); bpy.context.scene.display.shading.color_type = 'OBJECT'
    for o_ in bpy.data.objects:
        if o_.type != 'MESH': continue
        o_.color = (0.86, 0.86, 0.84, 1) if o_.name.startswith('FP_') else (0.95, 0.95, 0.96, 1) if o_.name.startswith('Eye_') else \
                   (0.45, 0.46, 0.48, 1) if o_.name.startswith(('LidUp_', 'LidLow_')) else (0.07, 0.07, 0.075, 1)
    marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
    cam = bpy.data.cameras.new('fo'); cam.type = 'ORTHO'; cam.ortho_scale = 220; fo = bpy.data.objects.new('fo', cam)
    bpy.context.scene.collection.objects.link(fo); fo.location = (0, 400, 10); fo.rotation_euler = (math.radians(90), 0, math.radians(180))
    render(fo, os.path.join(OUT, 'mech_front.png'), 1)
    render(camera('q', (230, 330, 60), target=(25, 0, 10), lens=70), os.path.join(OUT, 'mech_three_q.png'), 1)
    for st in ('surprise', 'angry'):
        if st in marks: render(bpy.data.objects['q'], os.path.join(OUT, f'mech_three_q_{st}.png'), marks[st])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plates.blend')); print('DONE')
