"""Blender -b --factory-startup --python blender/gen_plates.py
Clean plates rebuilt from the generated reference head: out/gen/plates_<yaw>.json (outline + fitted surface per plate) ->
3 mm shells with rounded rims, mirrored; rendered over our skeleton.  -> out/gen/gen_plates.blend, gp_*.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from common import *
GEN = os.path.join(OUT, '..', 'gen'); T = 4.0; G = 1.5
WRAP = dict(NoseBridge=(13.0, 14.0, 3.0, 6.0, 7.0), NoseTip=(11.0, 10.0, 4.0, 8.0, 8.0))      # solid nose parts: wall depth mm, flare deg, full-depth land mm, blend width mm, half-width of the T-deep centre channel
def pip(P, C):
    x, y = P[:, 0][:, None], P[:, 1][:, None]; x0, y0 = C[:, 0][None], C[:, 1][None]; x1, y1 = np.roll(C[:, 0], -1)[None], np.roll(C[:, 1], -1)[None]
    return (((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)).sum(1) % 2 == 1
def surf(d):
    if d['hf']:
        h = d['hf']; g = np.array(h['grid'])
        def f(u, v):
            a = np.clip((u - h['u0']) / h['step'], 0, g.shape[1] - 1.001); b = np.clip((h['v0'] - v) / h['step'], 0, g.shape[0] - 1.001)
            j, i = a.astype(int), b.astype(int); fa, fb = a - j, b - i
            return g[i, j] * (1 - fa) * (1 - fb) + g[i, j + 1] * fa * (1 - fb) + g[i + 1, j] * (1 - fa) * fb + g[i + 1, j + 1] * fa * fb
        return f
    c0, sc, deg, co = d['c0'], d['sc'], d['deg'], np.array(d['coef'])
    def f(u, v):
        a, b = (u - c0[0]) / sc, (v - c0[1]) / sc; return sum(co[k] * a ** i * b ** j for k, (i, j) in enumerate((i, j) for i in range(deg + 1) for j in range(deg + 1 - i)))
    return f
def build(name, d, U, V, W, mirror=False):
    C = np.array(d['outline']); lo, hi = C.min(0), C.max(0); f = surf(d)
    P = np.mgrid[lo[0]:hi[0]:G, lo[1]:hi[1]:G].reshape(2, -1).T; P = P[pip(P, C)]
    P = P[[np.min(np.linalg.norm(C - q, axis=1)) > G * 0.6 for q in P]] if len(P) else P
    pts = [Vector(q) for q in C] + [Vector(q) for q in P]; n = len(C)
    v2, _, f2, _, _, _ = delaunay_2d_cdt(pts, [(i, (i + 1) % n) for i in range(n)], [list(range(n))], 1, 1e-4)
    uv = np.array([tuple(q) for q in v2]); w = f(uv[:, 0], uv[:, 1])
    bm = bmesh.new(); vs = [bm.verts.new(U * float(a) + V * float(b) + W * float(c)) for (a, b), c in zip(uv, w)]
    for t in f2:
        try: bm.faces.new([vs[i] for i in t])
        except ValueError: pass
    wr = WRAP.get(name.replace('GP_', ''))
    if wr:                                                          # solid nose: front skin lofted to a back surface that is T deep in the middle channel
        dep, fl, land, lw, band = wr; n_ = len(C); ar = 0.5 * np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1])   # and full wall depth along the lateral edges
        tt = np.roll(C, -3, axis=0) - np.roll(C, 3, axis=0); NX = tt[:, 1] / (np.linalg.norm(tt, axis=1) + 1e-9) * np.sign(ar)
        WG = np.clip((np.abs(NX) - 0.55) / 0.25, 0, 1); WG = np.convolve(np.r_[WG[-6:], WG, WG[:6]], np.ones(13) / 13, 'valid'); WG = WG * WG * (3 - 2 * WG)
        ex = np.maximum(dep * WG - T, 0.0)                                                     # extra depth wanted at each outline point
        D = np.linalg.norm(uv[:, None, :] - C[None, :, :], axis=2); K = np.clip((lw + land - D) / lw, 0, 1); K = K * K * (3 - 2 * K)
        ch = np.clip((np.abs(uv[:, 0] - C[:, 0].mean()) - band) / 3.0, 0, 1); ch = ch * ch * (3 - 2 * ch)      # centre channel stays T deep: node seat + carrier
        dv = T + (K * ex[None, :]).max(1) * ch; bk = []
        for i, v in enumerate(vs):
            sh = U * (math.copysign(1, NX[i]) * dep * math.tan(math.radians(fl)) * float(WG[i])) if i < n_ else Vector((0, 0, 0))
            bk.append(bm.verts.new(v.co + sh - W * float(dv[i])))
        for t in f2:
            try: bm.faces.new([bk[i] for i in reversed(t)])
            except ValueError: pass
        for i in range(n_):
            try: bm.faces.new([vs[i], vs[(i + 1) % n_], bk[(i + 1) % n_], bk[i]])
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if (bm.calc_volume(signed=True) if wr else sum(fc.normal.dot(W) * fc.calc_area() for fc in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])   # closed solid: by volume sign
    if mirror:
        for v in bm.verts: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    if not wr: m = o.modifiers.new('solid', 'SOLIDIFY'); m.thickness = T; m.offset = -1.0; m.use_even_offset = True; m.use_quality_normals = True
    b = o.modifiers.new('rim', 'BEVEL'); b.width = 0.7; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(40 if wr else 55)
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2
    P_ = np.empty(len(me2.vertices) * 3); me2.vertices.foreach_get('co', P_); P_ = P_.reshape(-1, 3)             # view coordinates kept per vertex (sweep_mask maps swept contacts back to the outline)
    if mirror: P_[:, 0] *= -1
    for an_, ax_ in (('pu', U), ('pv', V)): me2.attributes.new(an_, 'FLOAT', 'POINT').data.foreach_set('value', P_ @ np.array(ax_))
    for p_ in me2.polygons: p_.use_smooth = True
    if d.get('riv') and '--rivets' in sys.argv:                  # decorative rivets off: gen_mounts adds the real screw points at the nodes
        bm = bmesh.new()
        for ru, rv in d['riv']:
            if not pip(np.array([[ru, rv]]), C)[0]: continue
            c_ = U * ru + V * rv + W * (float(f(np.array([ru]), np.array([rv]))[0]) - 1.3)
            if mirror: c_.x = -c_.x
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=2.7, matrix=Matrix.Translation(c_))
        if bm.verts:
            mr = bpy.data.meshes.new(name + '_riv'); bm.to_mesh(mr); r_ = bpy.data.objects.new(name.replace('GP_', 'GR_'), mr); bpy.context.scene.collection.objects.link(r_)
            for p_ in mr.polygons: p_.use_smooth = True
            EXTRA.append(r_)
        bm.free()
    return o
EXTRA = []; SKULL_GROW, SKULL_T = 1.0, 3.0      # r15: the cap is a real 3 mm shell now: 1.5 further out so its inside clears the cortex
TF_Q = ((90.7, -33.6, 32.0), (89.1, -36.7, 85.0), (80.7, 2.4, 32.0))          # temple-front filler: outer face through the temple plate's front edge (bottom, top) and the brow's outer edge (mm)
SKULL_YT, SKULL_ZE = -88.0, -36.0          # side panels drop behind the temple / cheekbone plates (y < YT) down to ear level (ZE)
SKULL_X, SKULL_ZB, SKULL_YB, SKULL_SEAM = 62.0, 93.0, -150.0, 1.5      # crown | side split (mm), side panels' lower edge (just above the temple plates), open back from here, seam width
def skull(J):
    """skull = three simple shells cut from the fitted dome by flat planes: a crown and two side panels. Front rim = the fitted brow plane; open at the back."""
    C0, P0, n, deg, co = np.array(J['C']), Vector(J['P0']), Vector(J['n']), J['deg'], np.array(J['coef']); out = []
    def dome(gr=0.0):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
        for v in bm.verts:
            d = np.array(v.co); d /= np.linalg.norm(d); a = abs(d[0]); k = 0; r = 0.0
            for i in range(0, deg + 1, 2):
                for j in range(deg + 1 - i):
                    for l in range(deg + 1 - i - j): r += co[k] * a ** i * d[1] ** j * d[2] ** l; k += 1
            v.co = Vector(C0 + d * (r + SKULL_GROW + gr)); v.tag = r < 75.0
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.tag], context='VERTS')      # directions below the fitted dome (the fit collapses there)
        return bm
    def cut(bm, co_, no_): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(co_), plane_no=Vector(no_), clear_inner=True)      # keeps the side the normal points to
    g = SKULL_SEAM / 2
    for name, planes in (('GP_Skull', [((SKULL_X - g, 0, 0), (-1, 0, 0)), ((-SKULL_X + g, 0, 0), (1, 0, 0))]),
                         ('GP_SkullSide_L', [((SKULL_X + g, 0, 0), (1, 0, 0)), ((0, 0, SKULL_ZB), (0, 0, 1))]),
                         ('GP_SkullSide_R', [((-SKULL_X - g, 0, 0), (-1, 0, 0)), ((0, 0, SKULL_ZB), (0, 0, 1))])):
        bm = dome(); cut(bm, P0, n); cut(bm, (0, SKULL_YB, 0), (0, 1, 0))
        for c_, n_ in planes: cut(bm, c_, n_)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        for p in me.polygons: p.use_smooth = True
        m = o.modifiers.new('solid', 'SOLIDIFY'); m.thickness = SKULL_T; m.offset = -1.0; m.use_even_offset = True
        b = o.modifiers.new('rim', 'BEVEL'); b.width = 0.7; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(55)
        out.append(o)
    # filler between the temple plate and the brow (the reference covers this static gap): one flat rounded panel spanning the two plate edges
    for sg, name in ((1, 'GP_SkullTemple_L'), (-1, 'GP_SkullTemple_R')):
        A, B, C = Vector(TF_Q[0]), Vector(TF_Q[1]), Vector(TF_Q[2]); e1 = (C - A).normalized(); nn = e1.cross(B - A).normalized(); e2 = nn.cross(e1)
        if nn.x < 0: nn = -nn
        w, h, r = (C - A).length, (B - A).dot(e2), 7.0; ring = []
        for cx, cy, a0 in ((w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)):
            ring += [(cx + r * math.cos(math.radians(a0 + t)), cy + r * math.sin(math.radians(a0 + t))) for t in range(0, 91, 15)]
        bm = bmesh.new(); vs_ = [bm.verts.new(A + e1 * x + e2 * y) for x, y in ring]; f = bm.faces.new(vs_)
        if f.normal.dot(nn) < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])      # interior points for the screw seats
        if sum((f_.normal.dot(nn) for f_ in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        if sg < 0:
            for v in bm.verts: v.co.x = -v.co.x
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new('solid', 'SOLIDIFY'); m.thickness = SKULL_T; m.offset = -1.0
        b = o.modifiers.new('rim', 'BEVEL'); b.width = 0.7; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(55)
        out.append(o)
    return out
def finish_skull():
    """the skull shells become real solids (3 mm)"""
    for sk in [o for o in bpy.data.objects if o.name.startswith('GP_Skull') and o.modifiers]:
        dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(sk.evaluated_get(dg)); sk.modifiers.clear(); sk.data = me2
        for p_ in me2.polygons: p_.use_smooth = True
if __name__ == '__main__':
    reset(); sk = import_skeleton(); c = coll('GenPlates')
    TAG = sys.argv[sys.argv.index('--') + 1]
    for yaw in ('0', '40', '75'):
        if not os.path.exists(os.path.join(GEN, f'plates_{TAG}_{yaw}.json')): continue
        J = json.load(open(os.path.join(GEN, f'plates_{TAG}_{yaw}.json'))); U, V, W = Vector(J['U']), Vector(J['V']), Vector(J['W'])
        for k, d in J['plates'].items():
            if '--nocap' in sys.argv and k == 'Cap': continue
            # the json side is view-left (u < 0 = +x): name it _L, mirror for _R
            for nm, mir in ((k, False),) + (((k[:-2] + '_R', True),) if k.endswith('_L') else ()):
                o = build('GP_' + nm, d, U, V, W, mir)
                for cc in o.users_collection: cc.objects.unlink(o)
                c.objects.link(o); print('GP', nm, len(o.data.vertices))
    if os.path.exists(os.path.join(GEN, f'skull_{TAG}.json')) and '--nocap' not in sys.argv:
        for o in skull(json.load(open(os.path.join(GEN, f'skull_{TAG}.json')))):
            for cc in o.users_collection: cc.objects.unlink(o)
            c.objects.link(o)
    for e in EXTRA: e.color = (0.45, 0.45, 0.44, 1)
    for part, host in (('NoseSide', 'NoseBridge'), ('NoseTipSide', 'NoseTip')):      # the nose wraps: front + both side faces are one part
        hs = bpy.data.objects.get('GP_' + host); ps = [bpy.data.objects.get(f'GP_{part}_{sd}') for sd in 'LR']
        if hs and all(ps):
            bpy.ops.object.select_all(action='DESELECT')
            for q in ps + [hs]: q.select_set(True)
            bpy.context.view_layer.objects.active = hs; bpy.ops.object.join()
    fp = os.path.join(GEN, f'fit_{TAG}.json')                       # rigid seat of the whole mask on the skeleton: pitch about the eye axis (fit by gen_assign numbers)
    if os.path.exists(fp) and '--nofit' not in sys.argv:
        FJ = json.load(open(fp)); Rm = Matrix.Translation((0, FJ.get('shift_y', 0.0), 0)) @ Matrix.Rotation(math.radians(FJ['pitch_deg']), 4, 'X')
        for o_ in bpy.data.objects:
            if o_.name.startswith(('GP_', 'GR_')): o_.data.transform(Rm); o_.data.update()
    wf = os.path.join(GEN, f'widen_{TAG}.json')                     # jaw widening: one smooth lateral field over the whole lower face (seams move together), centre line untouched
    if os.path.exists(wf) and '--nowiden' not in sys.argv:
        WJ = json.load(open(wf)); sm = lambda t: max(0.0, min(1.0, t)) ** 2 * (3 - 2 * max(0.0, min(1.0, t)))
        for o_ in bpy.data.objects:
            if not o_.name.startswith(('GP_', 'GR_')) or o_.name.startswith('GP_Skull'): continue
            for v in o_.data.vertices:
                x, y, z = v.co; dx = 0.0
                for F_ in WJ['fields']:
                    if F_.get('only') and o_.name[3:].rsplit('_', 1)[0] not in F_['only']: continue                             # yr = (behind, ahead): the jaw plate swings out toward the jaw angle
                    if 'shift' in F_: sh_ = F_['shift']; v.co.x += -sh_[0] if o_.name.endswith('_R') else sh_[0]; v.co.y += sh_[1]; v.co.z += sh_[2]; x, y, z = v.co; continue   # seam shift: whole plate moved in its own surface (x mirrored on the right side)
                    if 'rot' in F_:                                      # front-view turn about a pivot (deg, pivot x, pivot z on the left side; mirrored on the right): + lifts the outer end
                        a_, px_, pz_ = F_['rot']; sg_ = -1.0 if o_.name.endswith('_R') else 1.0; ca_, sa_ = math.cos(math.radians(a_)), math.sin(math.radians(a_)); ux_, uz_ = sg_ * v.co.x - px_, v.co.z - pz_
                        v.co.x = sg_ * (px_ + ux_ * ca_ - uz_ * sa_); v.co.z = pz_ + ux_ * sa_ + uz_ * ca_; x, y, z = v.co; continue
                    if 'rigid' in F_: dx += F_['rigid']; continue        # whole plate stands out by this much (no distortion)
                    dx += F_['a'] * sm((abs(x) - F_['x0']) / F_['xr']) * sm((F_['z_top'] - z) / F_['zr']) * sm(1 - (F_['yc'] - y) / F_['yr'][0] if y < F_['yc'] else 1 - (y - F_['yc']) / F_['yr'][1])
                v.co.x += math.copysign(dx, x)
            o_.data.update()
    lf = os.path.join(GEN, f'lift_{TAG}.json')                      # tactical layering: a plate stands a little prouder so it passes over its neighbour / its carrier's neighbours
    if os.path.exists(lf) and '--nolift' not in sys.argv:
        LJ = json.load(open(lf))
        for o_ in bpy.data.objects:
            if not o_.name.startswith('GP_'): continue
            nm = o_.name[3:]; b_ = nm[:-2] if nm.endswith(('_L', '_R')) else nm; h_ = LJ.get(b_, 0.0)
            if not h_: continue
            nrm = sum((v.normal for v in o_.data.vertices if v.normal.dot((v.co - Vector((0, -60, -20))).normalized()) > 0.5), Vector()).normalized()
            for q in (o_, bpy.data.objects.get('GR_' + nm)):
                if q: q.data.transform(Matrix.Translation(nrm * h_)); q.data.update()
    nf = os.path.join(GEN, f'notch_{TAG}.json')                     # clearance windows (blender/notch_find.py): a moving arm passes through this bit of a plate's edge
    if os.path.exists(nf) and '--nonotch' not in sys.argv:
        for key, N_ in json.load(open(nf)).items():
            for sd, sx in (('_L', 1), ('_R', -1)):
                o_ = bpy.data.objects.get('GP_' + N_['plate'] + sd)
                if not o_: continue
                Pn = [Vector((sx * a_, b_, c_)) for a_, b_, c_ in N_['pts']]; nn = Vector((sx * N_['n'][0], N_['n'][1], N_['n'][2])); cen = sum(Pn, Vector()) / len(Pn)
                bm = bmesh.new()
                for q in Pn:
                    r_ = q - cen; r_ = r_ - nn * r_.dot(nn); q2 = cen + r_ + (r_.normalized() * 1.5 if r_.length > 1e-6 else Vector())
                    for h_ in (-9.0, 9.0): bm.verts.new(q2 + nn * h_)
                bmesh.ops.convex_hull(bm, input=bm.verts[:]); me_ = bpy.data.meshes.new('_notch'); bm.to_mesh(me_); bm.free()
                cu = bpy.data.objects.new('_notch', me_); bpy.context.scene.collection.objects.link(cu)
                md = o_.modifiers.new('notch', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cu; md.solver = 'EXACT'
                dg_ = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o_.evaluated_get(dg_)); o_.modifiers.clear(); o_.data = m2; bpy.data.objects.remove(cu)
                for p_ in m2.polygons: p_.use_smooth = True
                print('NOTCH', key, sd, len(Pn))
    for sx in (1, -1):                                             # iris + pupil so the eyes read as eyes
        for nm, r, y, col in (('Iris', 6.5, 15.6, (0.25, 0.6, 0.9, 1)), ('Pupil', 2.6, 16.0, (0.02, 0.02, 0.03, 1))):
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=1.2, location=(sx * 44.9, y, 0), rotation=(math.radians(90), 0, 0), vertices=48)
            e = bpy.context.object; e.name = f'GX_{nm}_{sx}'; e.color = col
    finish_skull()
    if '--norender' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(GEN, f'plates_{TAG}.blend')); print('DONE'); sys.exit(0)
    render_setup(1200, 1200); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_object_outline = True; sh.object_outline_color = (0.05, 0.05, 0.05)
    for o_ in bpy.data.objects:
        if o_.type != 'MESH': continue
        o_.color = (0.86, 0.86, 0.84, 1) if o_.name.startswith('GP_') else (0.95, 0.95, 0.96, 1) if o_.name.startswith(('Eye_', 'EyeCap_')) else \
                   (0.86, 0.86, 0.84, 1) if o_.name.startswith(('LidUp_', 'LidLow_')) else o_.color[:] if o_.name.startswith(('GX_', 'GR_')) else (0.07, 0.07, 0.075, 1)
    cam = bpy.data.cameras.new('fo'); cam.type = 'ORTHO'; cam.ortho_scale = 300; fo = bpy.data.objects.new('fo', cam)
    bpy.context.scene.collection.objects.link(fo); fo.location = (0, 400, -30); fo.rotation_euler = (math.radians(90), 0, math.radians(180))
    render(fo, os.path.join(GEN, f'gp_{TAG}_front.png'), 1)
    render(camera('q', (300, 420, 20), target=(20, 0, -35), lens=60), os.path.join(GEN, f'gp_{TAG}_q.png'), 1)
    render(camera('sd', (560, 60, -30), target=(0, 0, -30), lens=60), os.path.join(GEN, f'gp_{TAG}_side.png'), 1)
    for o_ in bpy.data.objects:                                    # mask alone (eyes + lids kept) to judge the look without the old skeleton
        if o_.type == 'MESH' and not o_.name.startswith(('GP_', 'GR_', 'GX_', 'Eye_', 'EyeCap_', 'LidUp_', 'LidLow_')): o_.hide_render = True
    bpy.context.scene.world.color = (0.16, 0.17, 0.19)
    render(fo, os.path.join(GEN, f'gp_{TAG}_front_m.png'), 1); render(bpy.data.objects['q'], os.path.join(GEN, f'gp_{TAG}_q_m.png'), 1); render(bpy.data.objects['sd'], os.path.join(GEN, f'gp_{TAG}_side_m.png'), 1)
    render(camera('nz', (150, 330, -20), target=(0, 40, -45), lens=110), os.path.join(GEN, f'gp_{TAG}_nose_m.png'), 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(GEN, f'plates_{TAG}.blend')); print('DONE')
