"""Face plates: outlines in cylindrical (az deg, z mm) about the vertical axis x=0, y=CY; projected on the smooth guide.
Blender -b --python blender/plates.py [-- names]  -> out/blender/plates.blend, out/blender/plates/*.stl, renders"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from common import *

CY, R0 = -40.0, 80.0          # cylinder axis y; mm per radian for the (u, v) layout plane
T_PLATE = 2.0                 # plate thickness (2 mm: two-layer stack step = 2 + 0.8 air)
PREVIEW = os.environ.get('PREVIEW', '1') != '0'   # default: fast preview (coarse sheet, no remesh/holes, key renders); PREVIEW=0 for print geometry
ZB = -115.0                  # below this the projection rays tilt down (chin underside)
SEAM = 3.0                    # default seam width (each side insets SEAM/2): dark gaps like the reference

# ---- layout (left side, az > 0; *_L mirrored to *_R).  part = skeleton part the plate rides on
S = 's'   # marks a sharp (pointed) outline vertex
SAME = 1.2  # seam between plates split on the same part (no relative motion)
L = dict(   # v4 round 8 - reference (Screenshot 2026-12-14 14.55.59): heavy brow-ridge crescents down to the eye, under-eye crescents tight
 #  under it, wide cheek corners round the outer eye corner, compact angular nose, nasolabial blade + outer smile plate, flat faceted lips.
 BrowC=dict(part='BrowCSlider', lift=0.5, pts=[(-17, 100), (17, 100), (21, 74), (12, 56), (0, 40, S), (-12, 56), (-21, 74)]),
 Brow_L=dict(part='BrowSlider_L', lift=dict(base=0.3, az=[(62, 5.5), (46, 0.0)], bump=[(21, 80, 5, 40, -5.2)]),
     pts=[(21, 100), (52, 98), (76, 90), (86, 66), (88, 30), (81, 15, S), (75, 27), (68, 41), (58, 53), (44, 59), (26, 61, S)]),
 Eyebrow_L=dict(part='Eyebrow_L', lift=dict(base=1.0, az=[(60, 1.5), (40, 0.0)]),          # brow ridge: covers the upper lid line
     pts=[(4, 45), (16, 51), (30, 54), (44, 52), (56, 46), (66, 35), (73, 20, S), (64, 23), (54, 27), (42, 28.5), (30, 27), (18, 25), (8, 24), (4, 30)]),
 NoseBridge=dict(part='NoseBridge', lift=dict(base=1.0, z=[(4, 2.9), (-10, 0.0)]), deg=2,
     pts=[(-5, 22), (5, 22), (7, 4), (8.5, -16), (10, -33), (-10, -33), (-8.5, -16), (-7, 4)]),
 NoseTip=dict(part='NoseTip', lift=1.2, deg=2, pts=[(-9, -37), (9, -37), (12, -47), (11, -56), (6, -62), (-6, -62), (-11, -56), (-12, -47)]),
 UnderEye_L=dict(part='Cheek_L', lift=dict(base=0.5, az=[(30, 3.6), (38, 0.0)]),           # under-eye crescent, tight under the lower lid
     pts=[(25, -3, S), (31, -13), (38, -19), (47, -21.5), (57, -18.5), (65, -10), (72, 2, S), (65, -16), (56, -21.5), (47, -28), (39, -33), (32, -29), (27, -17)]),
 Cheek_L=dict(part='Cheek_L', deg=6, lift=dict(base=1.0, z=[(-30, 0.0), (-40, 3.8)], az=[(18, -1.4), (25, 0.0)]),
     pts=[(16, 9), (19, -3), (23, -16), (29, -32), (39, -37.5), (47, -32.5), (55, -26), (64, -20), (71, -8), (76, 6, S), (84, 2), (90, -12), (90, -50, S),
          (60, -53), (38, -47), (27, -38), (20, -27), (16, -14)]),
 SmileLow_L=dict(part='SmileLow_L', lift=1.9, pts=[(21, -44, S), (28, -46), (33, -60), (36, -76), (36, -89, S), (28, -78), (22, -61)]),   # nasolabial blade
 SmileUp_L=dict(part='SmileUp_L', lift=dict(base=-0.4, az=[(49, -2.6), (42, 0.0)]),     # outer smile plate beside the fold
     pts=[(29, -41, S), (37, -42.5), (46, -49), (50, -62), (48, -80), (41, -93, S), (38, -80), (36, -62), (31, -48)]),
 GumUpper_L=dict(part='GumUpper_L', lift=-2.4, pts=[(34, -98), (50, -93), (60, -100), (58, -114), (46, -120, S), (34, -110)]),
 SideCheek_L=dict(part='SmileArm_L', lift=dict(base=-1.0, z=[(-100, 0.0), (-112, -2.5)], bump=[(50, -66, 9, 28, 7.0)]),
     pts=[(57, -57), (88, -50), (93, -72), (90, -100), (78, -118, S), (60, -102), (52, -78)]),
 LipUpC=dict(part='LipUpLever', seam_same=True, deg=1, lift=dict(base=0.2, z=[(-74, -0.4), (-89, 0.6)]),   # flat facets like the reference
     pts=[(-6, -73), (6, -73), (6, -89.5), (-6, -89.5)]),
 LipUp_L=dict(part='LipUpLever', seam_same=True, deg=1, lift=dict(base=0.0, z=[(-74, -0.4), (-89, 0.6)]),
     pts=[(6, -73), (15, -72), (22, -80), (26, -89, S), (6, -89.5)]),
 LipLowC=dict(part='LipCLever', seam_same=True, deg=2, lift=dict(base=0.2, z=[(-94, -2.0), (-104, 0.4)]),
     pts=[(-6, -93.5), (6, -93.5), (6, -114), (-6, -114)]),
 LipLow_L=dict(part='LipCLever', seam_same=True, deg=2, lift=dict(base=0.5, z=[(-94, -2.0), (-104, 0.4)]),
     pts=[(6, -93.5), (24, -95, S), (19.5, -109), (6, -114)]),
 Chin=dict(part='Jaw', lift=dict(base=2.0, z=[(-118, 0.6), (-142, 0.0)], bulge=(-145, 26, 2.5)),
     pts=[(-24, -117), (24, -117), (32, -134), (28, -158), (14, -170), (-14, -170), (-28, -158), (-32, -134)]),
 JawSide_L=dict(part='Jaw', lift=1.0, pts=[(34, -121), (66, -116), (92, -120), (99, -146), (72, -164, S), (36, -160)]),
)
def with_bumps(spec, extra):
    if not extra: return spec
    if np.isscalar(spec): spec = dict(base=float(spec))
    elif isinstance(spec, (list, tuple)): spec = dict(z=list(spec))
    return dict(spec, plane=list(spec.get('plane', [])) + [tuple(extra)])

_PF = os.path.join(OUT, 'plate_pulls.json'); PULLS = json.load(open(_PF)) if os.path.exists(_PF) else {}
def layout(bumps=None):
    """bumps: {plate key: [(az, z, r_az, r_z, amp)]} from layer_solve.py (out/blender/plate_bumps.json), applied to L and its mirror"""
    if bumps is None:
        f = os.path.join(OUT, 'plate_planes.json'); bumps = json.load(open(f)) if os.path.exists(f) and not os.environ.get('NO_BUMPS') else {}
    out = {}
    for k, d0 in L.items():
        d = dict(d0, lift=with_bumps(d0.get('lift', 0.0), bumps.get(k)), pulls=PULLS.get(k, [])); out[k] = d
        if k.endswith('_L'):
            part = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            out[k[:-2] + '_R'] = dict(d, part=part, pts=[(-q[0],) + tuple(q[1:]) for q in reversed(d['pts'])])
    return out

R_CORNER, R_SHARP = 3.0, 0.7    # corner fillet radii (mm, layout plane): crisp shard look like the reference

def catmull(P, n=6):
    """outline in layout (az deg, z) -> closed polygon with straight edges and small filleted corners (uv mm).
    (kept the old name: every caller builds outlines through here)"""
    F = [q[2] if len(q) > 2 else None for q in P]; Q = uv(P); out = []
    for i in range(len(Q)):
        p0, p1, p2 = Q[i - 1], Q[i], Q[(i + 1) % len(Q)]
        a, b = p0 - p1, p2 - p1; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        th = math.acos(max(-1.0, min(1.0, float(a @ b))))
        r = R_SHARP if F[i] == S else R_CORNER
        t = min(r / max(math.tan(th / 2), 1e-3), 0.45 * min(la, lb))
        A, B = p1 + a * t, p1 + b * t
        for k in range(n + 1):
            u = k / n; out.append(tuple((1 - u) ** 2 * A + 2 * u * (1 - u) * p1 + u * u * B))
    out = np.array(out); keep = np.linalg.norm(out - np.roll(out, 1, 0), axis=1) > 1e-6   # drop repeated points (zero-length corners)
    return out[keep]

def uv(pts): return np.array([(math.radians(q[0]) * R0, q[1]) for q in pts])

def inset(C, d):
    """offset a closed smooth curve inward by d (orientation-independent)"""
    area = 0.5 * np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]); s = 1 if area > 0 else -1
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = s * np.stack([-T[:, 1], T[:, 0]], 1); return C + N * d

def resample(C, step=1.2):
    seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.concatenate([[0], np.cumsum(seg)]); n = max(12, int(s[-1] / step))
    t = np.linspace(0, s[-1], n, endpoint=False); Cc = np.vstack([C, C[:1]])
    return np.stack([np.interp(t, s, Cc[:, 0]), np.interp(t, s, Cc[:, 1])], 1)

def pulled(C, pulls):
    """local seam pull-back: each pull (az, z, r, dist) moves outline points within r (mm, uv plane) inward by dist (1 - (d/r)^2)^2"""
    if not len(pulls): return C
    area = 0.5 * np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]); sg = 1 if area > 0 else -1
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = sg * np.stack([-T[:, 1], T[:, 0]], 1)
    side = np.sign(C[:, 0].mean()) or 1.0; D = np.zeros(len(C))
    for az, z, r, dist in pulls:
        q = np.array([side * math.radians(az) * R0, z]); dd = np.linalg.norm(C - q, axis=1)
        D = np.maximum(D, dist * np.clip(1 - (dd / r) ** 2, 0, 1) ** 2)
    for _ in range(6): D = 0.25 * np.roll(D, 1) + 0.5 * D + 0.25 * np.roll(D, -1)      # smooth the seam curve
    return C + N * D[:, None]

def inside(P, C):
    x, y = P[:, 0], P[:, 1]; res = np.zeros(len(P), bool); j = len(C) - 1
    for i in range(len(C)):
        xi, yi, xj, yj = C[i, 0], C[i, 1], C[j, 0], C[j, 1]
        res ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return res

def guide():
    bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'face_guide.ply')); g = bpy.context.selected_objects[0]; g.name = 'Guide'
    g.hide_render = True; return g, BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())

def rays(U):
    O, D = [], []
    for u, v in U:
        a = u / R0
        if v > ZB: d = Vector((math.sin(a), math.cos(a), 0)); org = Vector((0, CY, v))
        else: d = Vector((math.sin(a), math.cos(a), (v - ZB) / 45.0)).normalized(); org = Vector((0, CY, ZB))   # under the chin: rays tilt down
        O.append(org); D.append(d)
    return O, D

def lift_field(spec, U):
    """Plate back offset from the guide per layout point (az, z).  spec: number | legacy [(z_a, l_a), (z_b, l_b)] |
    dict(base=, az=[(a0, d0), (a1, d1)], z=[(z0, d0), (z1, d1)], bump=[(az0, z0, r_az, r_z, amp), ...], bulge=(z_c, h, amp)).
    az uses |az| so mirrored R plates match.  Graded terms clamp outside their range; bumps are smooth (1 - r^2)^2 dips/lifts."""
    U = np.asarray(U, float); A, Z = np.degrees(np.abs(U[:, 0]) / R0), U[:, 1]          # |az| in degrees, z mm
    if np.isscalar(spec): return np.full(len(U), float(spec))
    if isinstance(spec, (list, tuple)): spec = dict(z=list(spec))
    U = np.asarray(U, float)
    def grade(c, g):
        (c0, d0), (c1, d1) = g; k = np.clip((c - c1) / (c0 - c1), 0, 1); return d1 + (d0 - d1) * k
    L = np.full(len(U), float(spec.get('base', 0.0)))
    if 'az' in spec: L += grade(A, spec['az'])
    if 'z' in spec: L += grade(Z, spec['z'])
    for az0, z0, ra, rz, amp in spec.get('bump', []):
        r2 = ((A - az0) / ra) ** 2 + ((Z - z0) / rz) ** 2; L += amp * np.clip(1 - r2, 0, 1) ** 2
    for a0, b0, c0, azc, zc in spec.get('plane', []):                # smooth whole-plate rise + tilt (layer_loop)
        L += a0 + b0 * (A - azc) + c0 * (Z - zc)
    for a0, z0, a1, z1, band, drop in spec.get('dips', []):            # mosaic overlap: stepped down where the top plate slides over
        P0 = np.array([math.radians(a0) * R0, z0]); P1 = np.array([math.radians(a1) * R0, z1]); T = P1 - P0; l2 = max(T @ T, 1e-9)
        tt = np.clip(((U - P0) @ T) / l2, 0, 1); dist = np.linalg.norm(U - (P0 + tt[:, None] * T), axis=1)
        from mosaic import FADE
        L -= drop * np.clip(1 - (dist - band) / FADE, 0, 1)
    if 'bulge' in spec:
        zc, h, amp = spec['bulge']; L += amp * np.clip(1 - ((Z - zc) / h) ** 2, 0, 1)
    return L

def project(bvh, U, lift=0.0, deg=3):
    """(u, v) -> smooth shell: depth along each ray = least-squares polynomial (deg) in (u, v) through the outermost guide
    hits, + lift.  The plate keeps the face's overall curvature but none of the base mesh's local creases/nostrils."""
    O, D = rays(U); t = np.full(len(U), np.nan)
    for k, (org, d) in enumerate(zip(O, D)):
        h = bvh.ray_cast(org + d * 200, -d, 260)
        if h[0] is not None: t[k] = (h[0] - org).dot(d)
    U = np.asarray(U, float); ok = ~np.isnan(t); miss = [False] * len(U)
    if ok.sum() < 12: return [o + d * 60 for o, d in zip(O, D)], [True] * len(U)
    c = U[ok].mean(0); s_ = np.abs(U[ok] - c).max(0) + 1e-6
    def basis(Q):
        x, y = ((Q - c) / s_).T; return np.stack([x ** i * y ** j for i in range(deg + 1) for j in range(deg + 1 - i)], 1)
    A = basis(U[ok]); coef = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ t[ok])
    res = np.abs(A @ coef - t[ok]); print('  FIT deg', deg, 'max dev %.1f  rms %.2f' % (res.max(), np.sqrt((res ** 2).mean())))
    lift = lift_field(lift, U)
    T = basis(U) @ coef + lift
    return [o + d * float(tt) for o, d, tt in zip(O, D, T)], miss

def sheet_smooth(P, faces, n_rim, it, lam=0.5, mu=-0.53):
    """Taubin-smooth the projected sheet (interior only: the outline stays where it was drawn) -> no guide creases"""
    if not it: return P
    nb = [set() for _ in range(len(P))]
    for f in faces:
        for i in range(len(f)): nb[f[i]].add(f[i - 1]); nb[f[i - 1]].add(f[i])
    nb = [list(x) for x in nb]; w = np.ones(len(P)); w[:n_rim] = 0.0; w[[i for i, x in enumerate(nb) if not x]] = 0.0
    for _ in range(it):
        for f in (lam, mu):
            L = np.array([P[x].mean(0) if x else P[i] for i, x in enumerate(nb)]) - P; P = P + (f * w)[:, None] * L
    return P

def plate_mesh(name, pts, bvh, seam=SEAM, grid=1.6, lift=0.0, smooth=0, deg=3, pulls=()):
    C = pulled(resample(inset(catmull(pts), seam / 2), 1.2), pulls)
    lo, hi = C.min(0), C.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], grid), np.arange(lo[1], hi[1], grid)); G = np.stack([gx.ravel(), gy.ravel()], 1)
    G = G[inside(G, C)]; Ci = inset(C, 0.9 * grid); G = G[inside(G, Ci)]                 # keep interior grid clear of the rim
    verts = [Vector((p[0], p[1])) for p in np.vstack([C, G])]; edges = [(i, (i + 1) % len(C)) for i in range(len(C))]
    vo, eo, fo, _, _, _ = delaunay_2d_cdt(verts, edges, [list(range(len(C)))], 1, 1e-6)
    P3, miss = project(bvh, [(v.x, v.y) for v in vo], lift, deg)
    fo = [f for f in fo if not any(miss[i] for i in f)]
    if any(miss): print('  WARN', name, 'guide misses', sum(miss))
    P3 = sheet_smooth(np.array([p[:] for p in P3]), fo, len(C), smooth)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P3], [], [list(f) for f in fo]); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    # outward normals: compare with radial direction
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices); rad = Vector((c.x, c.y - CY, 0)).normalized()
    avg = sum((p.normal for p in me.polygons), Vector())
    if avg.dot(rad) < 0:
        for p in me.polygons: p.flip()
    me.update(); return o

def boss_parts(node, post_len):
    """seat pad + post (round, Ø9) from the node front face up into the plate, hex locating boss into the pocket"""
    z = Vector(node['normal']).normalized(); x = Vector(node['hex_vertex_dir']).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4(); R.translation = Vector(node['front_centre'])
    objs = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=4.5, depth=post_len + 0.6, location=(0, 0, (post_len + 0.6) / 2))   # stops inside the 2 mm plate
    a = bpy.context.object; a.matrix_world = R @ a.matrix_world; objs.append(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=6.2 / math.sqrt(3), depth=0.8, location=(0, 0, -0.4))
    b = bpy.context.object; b.matrix_world = R @ b.matrix_world; objs.append(b)
    return objs, R

def mosaic_layout(bvh):
    """round 9: plates from blender/mosaic.py, seams sized from the bone motion over every key pose"""
    import mosaic
    def surf(az, z):
        O, D = rays([(math.radians(az) * R0, z)]); h = bvh.ray_cast(O[0] + D[0] * 200, -D[0], 260)
        if h[0] is None: return np.array([math.sin(math.radians(az)) * 70, CY + math.cos(math.radians(az)) * 70, z]), np.array([0, 1.0, 0])
        return np.array(h[0][:]), np.array(h[1][:])
    def rscale(az, z):
        p, _ = surf(az, z); return math.hypot(p[0], p[1] - CY) * math.pi / 180.0
    PL = mosaic.plates(); W = mosaic.seams(PL, surf, anim())
    print('SEAMS (edge: width mm, closing mm, pose)')
    for k_, v_ in sorted(W.items(), key=lambda kv: -kv[1][1]):
        w, c, fn = v_[:3]
        if c > 0.5 and not any(x.endswith('~') for x in k_):
            print('  %-12s seam %4.1f closing %5.1f %-10s %s' % ('-'.join(sorted(k_)), w, c, fn, ('OVERLAP top ' + v_[3]) if len(v_) > 3 else ''))
    json.dump({'-'.join(sorted(k_)): v for k_, v in W.items()}, open(os.path.join(OUT, 'mosaic_seams.json'), 'w'), indent=0)
    out = {}
    for k_, d in PL.items():
        d = dict(d, key=k_); lf = d.get('lift', 0.0); lf = dict(base=float(lf)) if np.isscalar(lf) else dict(lf)
        dp = mosaic.dips(k_, d, W)
        if dp: lf['dips'] = dp; print('  TOP', k_, [(round(x[4], 1)) for x in dp])
        out[k_] = dict(part=d['part'], lift=lf, deg=d.get('deg', 3), pts=mosaic.outline(d, W, rscale), mosaic=True, pulls=[])
    return out

def build(name, d, bvh, nodes_by_part, mat_):
    seam = 0.0 if d.get('mosaic') else SAME if d.get('seam_same') else SEAM
    o = plate_mesh(name, d['pts'], bvh, seam=seam, grid=2.6 if PREVIEW else 1.6, lift=d.get('lift', 0.0), smooth=d.get('smooth', 0), deg=d.get('deg', 3), pulls=d.get('pulls', ()))
    sbvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())     # the smoothed sheet (outer face) for post lengths
    OUTLINE = pulled(resample(inset(catmull(d['pts']), seam / 2), 1.2), d.get('pulls', ()))
    sol = o.modifiers.new('t', 'SOLIDIFY'); sol.thickness = T_PLATE; sol.offset = -1.0; sol.use_even_offset = True
    bpy.context.view_layer.objects.active = o
    for s in bpy.context.selected_objects: s.select_set(False)
    o.select_set(True); bpy.ops.object.modifier_apply(modifier='t')
    holes = []; posts = []
    for n in nodes_by_part.get(d['part'], []):
        p, nv = Vector(n['front_centre']), Vector(n['normal']).normalized()
        if not inside(uv([(math.degrees(math.atan2(p.x, p.y - CY)), p.z)]), OUTLINE)[0]: continue
        h = sbvh.ray_cast(p + nv * 80, -nv, 200)
        if h[0] is None: h = bvh.ray_cast(p + nv * 80, -nv, 200)
        if h[0] is None: continue
        L_ = (h[0] - p).dot(nv) - T_PLATE                           # node face -> plate back (sheet already lifted)
        ax = nv.orthogonal().normalized(); ay = nv.cross(ax)          # shallowest point under the whole Ø9 post footprint
        for k_ in range(12):
            th = 2 * math.pi * k_ / 12; q_ = p + (ax * math.cos(th) + ay * math.sin(th)) * 4.5
            h2 = sbvh.ray_cast(q_ + nv * 80, -nv, 200)
            if h2[0] is not None: L_ = min(L_, (h2[0] - q_).dot(nv) - T_PLATE)
        if L_ < 0.3: print('  WARN', name, 'post', round(L_, 2), 'mm: plate back sits on/below the node face')
        objs, R = boss_parts(n, max(L_, 0.0)); posts += objs; holes.append(R)
    for b in posts: b.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    if not PREVIEW:
        rm = o.modifiers.new('fuse', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.3
        sm = o.modifiers.new('round', 'CORRECTIVE_SMOOTH'); sm.factor = 0.5; sm.iterations = 8; sm.smooth_type = 'LENGTH_WEIGHTED'; sm.use_only_smooth = True
        bpy.ops.object.modifier_apply(modifier='fuse'); bpy.ops.object.modifier_apply(modifier='round')
        for R in holes:                                            # M3 clearance through boss + plate (visible screw head on the face)
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.7, depth=40, location=(0, 0, 10)); c = bpy.context.object; c.matrix_world = R @ c.matrix_world
            bo = o.modifiers.new('h', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = c; bo.solver = 'EXACT'
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='h'); bpy.data.objects.remove(c)
    o.data.materials.clear(); o.data.materials.append(mat_); bpy.ops.object.shade_smooth()
    o['part'] = d['part']; o['nodes'] = len(holes); return o

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
    reset(); g, bvh = guide(); sk = import_skeleton(); fr = anim()
    lid_m, eye_m = mat('lid', (0.86, 0.86, 0.84), 0.75), mat('eyeball', (0.97, 0.97, 0.97), 0.3)
    for n_, o_ in sk.items():
        if n_.startswith(('LidUp_', 'LidLow_')): o_.data.materials.clear(); o_.data.materials.append(lid_m)
        elif n_.startswith('Eye_'): o_.data.materials.clear(); o_.data.materials.append(eye_m)
    NB = {}
    for n in nodes(): NB.setdefault(n['part'], []).append(n)
    pal = [(0.86, 0.86, 0.84)]; mats = mat('plate', pal[0], 0.75)
    os.makedirs(os.path.join(OUT, 'plates'), exist_ok=True); built = {}
    c = coll('Plates')
    LAY = mosaic_layout(bvh) if os.environ.get('MOSAIC', '1') != '0' else layout()
    for k, d in LAY.items():
        if only and k not in only: continue
        print('PLATE>', k); o = build('FP_' + k, d, bvh, NB, mats); built[k] = o            # FP_ prefix: never collides with skeleton names
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o); print('PLATE', k, 'on', d['part'], 'nodes', o['nodes'], 'verts', len(o.data.vertices))
        if d['part'] in sk: o.parent = sk[d['part']]; o.matrix_parent_inverse = Matrix.Identity(4)
    json.dump({k: [[float(math.degrees(abs(c[0]) / R0)), float(c[1])] for c in pulled(resample(inset(catmull(d['pts']), (0.0 if d.get('mosaic') else SAME if d.get('seam_same') else SEAM) / 2), 1.2), d['pulls'])]
               for k, d in LAY.items() if not k.endswith('_R')}, open(os.path.join(OUT, 'plate_outlines.json'), 'w'))
    keyframe_all(sk, fr)
    render_setup(); sh = bpy.context.scene.display.shading; sh.light = 'MATCAP'
    marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
    for k, loc in CAMS.items():
        if PREVIEW and k not in ('front', 'three_q'): continue
        render(camera(k, loc), os.path.join(OUT, f'plates_{k}.png'), 1)
    for st in (('angry', 'surprise', 'smile') if PREVIEW else ('smile', 'surprise', 'talk3', 'angry')):
        render(bpy.data.objects['three_q'], os.path.join(OUT, f'plates_three_q_{st}.png'), marks[st])
    cl = camera('close', (190, 300, -60), target=(10, 20, -75), lens=55)
    render(cl, os.path.join(OUT, 'plates_close_rest.png'), 1); render(cl, os.path.join(OUT, 'plates_close_smile.png'), marks['smile'])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plates.blend')); print('DONE')
