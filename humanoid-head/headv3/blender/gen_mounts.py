"""Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_mounts.py [-- render] : real plate fixings (replaces the decorative rivets).
At every face node (out/face_nodes.json, written by `rig.py nodes`) the plate it carries gets, on its back: a flat landing pad that meets the node's front
face and a hex key (FACE_NODE boss_af x boss_h) that drops into the node's pocket; and through it an M3 clearance hole, countersunk on the visible face.
Fixing: M3x8 countersunk screw from the front into the node's heat-set insert. Saves in place; report -> out/gen/mounts.json"""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import *
sys.path.insert(0, HERE)
import rig
K = rig.FACE_NODE; S = rig.SC
PAD_R, KEY_AF, KEY_H = 4.6, K['boss_af'] * S, K['boss_h'] * S           # pad just inside the node's 9 AF hex (mm)
HOLE_R, CSK_R, CSK_H = 1.7, 3.15, 1.65                                   # M3 clearance; DIN 7991 M3 head 6 x 1.65 (+0.3)
MAXGAP = 9.0
SCREW_L, SEAT, EDGE_MIN = 8.0, 3.0, 5.0        # designed for M3x6 countersunk: head top at most 3 mm above the node face -> 3 mm of thread in the insert (M3x8: 5 mm); hole centre >= 5 mm from the plate edge
GEN = os.path.join(HERE, 'out', 'gen'); ob = bpy.data.objects
for o in [o for o in ob if o.name.startswith('GR_')]: bpy.data.objects.remove(o)        # decorative rivets go
plates = [o for o in ob if o.name.startswith('GP_')]
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
B = {o.name: bvh(o) for o in plates}
def prism(name, c0, c1, r0, r1, n=32, spin=None):
    """frustum from c0 (radius r0) to c1 (radius r1); n = 6 with spin = hex (r = circumradius, spin = a vertex direction)"""
    a = (c1 - c0).normalized(); u = (spin - a * spin.dot(a)).normalized() if spin is not None else a.orthogonal().normalized(); v = a.cross(u)
    bm = bmesh.new(); r_ = [[bm.verts.new(c + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r) for i in range(n)] for c, r in ((c0, r0), (c1, r1))]
    bm.faces.new(r_[0][::-1]); bm.faces.new(r_[1])
    for i in range(n): bm.faces.new([r_[0][i], r_[0][(i + 1) % n], r_[1][(i + 1) % n], r_[1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def vol(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = abs(bm.calc_volume()); bm.free(); return v
FAIL = []; RETRY = []; LEAK = []
def nopen(me):
    """edges of a mesh that do not join exactly two faces (0 on a closed solid)"""
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); k = sum(1 for e in bm.edges if len(e.link_faces) != 2); bm.free(); return k
def turned(tool):
    """the same tool turned 5.6 deg about its own axis and 0.3 % larger: a cut whose faces coincide with an earlier cut upsets the exact solver"""
    V = [v.co.copy() for v in tool.data.vertices]; h = len(V) // 2; c0 = sum(V[:h], Vector()) / h; c1 = sum(V[h:], Vector()) / h; c = (c0 + c1) / 2
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(5.6), 4, (c1 - c0).normalized()) @ Matrix.Scale(1.003, 4) @ Matrix.Translation(-c)
    t2 = bpy.data.objects.new(tool.name + '2', tool.data.copy()); t2.data.transform(M); bpy.context.scene.collection.objects.link(t2); return t2
def boolean(target, tool, op, clean=False, check=None):
    """guarded: a boolean that changes the plate's volume by more than the tool could is undone and reported (open or self-crossing plate mesh).
    v4l: the result must also stay a closed solid. The fallback solvers could leave the rim of a hole open; the print export then capped that hole."""
    keep = target.data.copy(); v0 = vol(target); vt = vol(tool); v1 = 0.0; n0 = nopen(keep); t2 = turned(tool) if op == 'DIFFERENCE' else None
    tries = [(sv, tl) for sv in ('EXACT', 'MANIFOLD', 'FLOAT', 'FAST') for tl in ((tool, t2) if t2 else (tool,))]
    def done(ok):
        bpy.data.objects.remove(tool)
        if t2: bpy.data.objects.remove(t2)
        return ok
    for closed in (True, False):                                             # first a result that is a closed solid; only if no solver gives one, the old rule (and it is reported)
        for solver, tl in tries:
            target.data = keep.copy(); m = target.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = tl
            try: m.solver = solver
            except TypeError: target.modifiers.remove(m); continue
            bpy.context.view_layer.objects.active = target
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except RuntimeError: target.modifiers.clear(); continue
            v1 = vol(target)
            if not (v1 < 0.6 * v0 - vt or v1 > 1.4 * v0 + vt or len(target.data.polygons) == 0) and (check is None or check(target, v0, v1)) and (not closed or nopen(target.data) <= n0):
                if solver != 'EXACT' or tl is t2: RETRY.append((target.name[3:], op, solver + ('' if tl is tool else ' turned')))
                if not closed: LEAK.append((target.name[3:], op, solver, nopen(target.data) - n0))
                bpy.data.meshes.remove(keep); return done(True)
    FAIL.append((target.name[3:], op, round(v0), round(vt), round(v1))); target.data = keep; return done(False)
for p in plates:                                                # weld the centre seam of mirrored plates so the booleans see closed solids
    bm = bmesh.new(); bm.from_mesh(p.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(p.data); bm.free(); p.data.update()
    ec = {}
    for q in p.data.polygons:
        for k in q.edge_keys: ec[k] = ec.get(k, 0) + 1
    if any(c != 2 for c in ec.values()): print('MOUNTS open mesh', p.name, sum(1 for c in ec.values() if c != 2), 'edges')
B = {o.name: bvh(o) for o in plates}
rep = []; DONE = set(); USED = {}; NOHOLE = []; NOSINK = []
for i, nd in enumerate(json.load(open(os.path.join(HERE, 'out', 'face_nodes.json')))['nodes']):
    fc, n = Vector(nd['front_centre']), Vector(nd['normal']).normalized(); best = None
    for p in plates:
        if p.get('part') != nd['part'] and not (p.get('part') == 'Forehead' and nd['part'] in ('Cortex', 'Base', 'EyeFrame_L', 'EyeFrame_R') and (not nd['part'].endswith(('_L', '_R')) or nd['part'][-2:] == p.name[-2:])): continue      # static plates sit on fixed-frame nodes
        h = B[p.name].ray_cast(fc - n * 2.5, n, MAXGAP + 2.5)
        if h[0] is not None and (best is None or h[3] < best[1]): best = (p, h[3] - 2.5, h[0])
    if best is None: rep.append(dict(node=i, part=nd['part'], plate=None)); continue
    if any((fc - q_).length < 9.0 for q_ in USED.get(best[0].name, [])): rep.append(dict(node=i, part=nd['part'], plate=None, spare=True)); continue      # a second node under the same spot: one screw is enough
    USED.setdefault(best[0].name, []).append(fc)
    p, gap, back = best; hf = B[p.name].ray_cast(fc + n * 40.0, -n, 60.0); front = hf[0] if hf[0] is not None else back + n * 3.0
    th = (front - back).dot(n); spin = Vector(nd.get('hex_vertex_dir', (0, 0, 1)))
    # ---- audit, on the plate as it is before any cut -------------------------------------------------------------
    hb = B[p.name].ray_cast(fc - n * 2.5, n, MAXGAP + 2.5); tilt = math.degrees(math.acos(min(1.0, abs(Vector(hb[1]).dot(n)))))          # plate back vs node axis
    u_ = n.orthogonal().normalized(); v_ = n.cross(u_); mid = back + n * (th * 0.5); edge = 99.0
    for k_ in range(24):
        d_ = u_ * math.cos(k_ * math.pi / 12) + v_ * math.sin(k_ * math.pi / 12); he = B[p.name].ray_cast(mid, d_, 40.0)
        if he[0] is not None: edge = min(edge, he[3])
    blocked = [q.name[3:] for q in plates if q is not p and B[q.name].ray_cast(front + n * 0.5, n, 45.0)[0] is not None]              # driver path, rest pose
    rec = max(0.0, gap + th - SEAT)                                                                                                   # head sunk so a short screw still reaches the insert
    flags = [t_ for c_, t_ in ((gap < -0.3, 'node inside plate %.1f' % -gap), (gap > 4.0, 'long pad %.1f' % gap), (th < 2.4, 'thin skin %.1f' % th), (edge < EDGE_MIN, 'edge %.1f' % edge),
                               (tilt > 30.0, 'tilt %.0f deg' % tilt), (bool(blocked), 'driver blocked by ' + ','.join(blocked))) if c_]
    boolean(p, prism('pad', fc, back + n * min(1.2, th * 0.4), PAD_R, PAD_R), 'UNION', clean=p.name not in DONE); DONE.add(p.name)                        # landing pad: node face -> into the plate's back
    boolean(p, prism('key', fc - n * KEY_H, fc + n * 0.2, KEY_AF / math.sqrt(3), KEY_AF / math.sqrt(3), 6, spin), 'UNION', check=lambda t, v0, v1: v1 > v0 + 5.0)   # hex key into the node pocket
    def clear_(t, v0, v1, a_=fc - n * (KEY_H + 0.3), n_=n, L_=(front + n * 1.5 - (fc - n * (KEY_H + 0.3))).length):
        W_ = t.matrix_world; return BVHTree.FromPolygons([W_ @ v.co for v in t.data.vertices], [q.vertices[:] for q in t.data.polygons]).ray_cast(a_, n_, L_)[0] is None
    if not boolean(p, prism('hole', fc - n * (KEY_H + 0.5), front + n * 2.0, HOLE_R, HOLE_R), 'DIFFERENCE', check=clear_): NOHOLE.append(p.name[3:])
    seat = front - n * rec                                                                                                            # top of the screw head
    def sunk_(t, v0=0, v1=0, s_=seat, n_=n, u2=n.orthogonal().normalized()):                                                          # the cone is really there: 8 points just inside it are in free air
        W_ = t.matrix_world; bv_ = BVHTree.FromPolygons([W_ @ v.co for v in t.data.vertices], [q.vertices[:] for q in t.data.polygons]); w2 = n_.cross(u2)
        for k_ in range(8):
            q_ = s_ - n_ * 0.25 + (u2 * math.cos(k_ * math.pi / 4) + w2 * math.sin(k_ * math.pi / 4)) * (HOLE_R + (CSK_R - HOLE_R) * (1 - 0.25 / CSK_H) - 0.3); c_ = 0
            for _ in range(8):
                h_ = bv_.ray_cast(q_, n_, 60.0)
                if h_[0] is None: break
                c_ += 1; q_ = h_[0] + n_ * 1e-3
            if c_ % 2: return False
        return True
    ok_c = boolean(p, prism('csk', seat - n * (CSK_H + 0.4), seat + n * 0.6, HOLE_R - (CSK_R - HOLE_R) * 0.4 / CSK_H, HOLE_R + (CSK_R - HOLE_R) * (CSK_H + 0.6) / CSK_H), 'DIFFERENCE', check=lambda t, v0, v1: clear_(t, v0, v1) and sunk_(t))
    if rec > 0.05: ok_c = boolean(p, prism('cbore', seat + n * 0.3, front + n * 2.0, CSK_R + 0.3, CSK_R + 0.3), 'DIFFERENCE', check=lambda t, v0, v1: clear_(t, v0, v1) and sunk_(t)) and ok_c
    if not (ok_c and sunk_(p)): NOSINK.append(p.name[3:])
    B[p.name] = bvh(p)
    rep.append(dict(node=i, part=nd['part'], plate=p.name[3:], gap=round(gap, 2), skin=round(th, 2), edge=round(edge, 1), tilt=round(tilt), recess=round(rec, 2), seat=[round(v, 3) for v in seat], engage=round(SCREW_L - (gap + th - rec), 1), flags=flags))
# ---- static plates printed as one piece with a static neighbour: solid bridges where the two overlap (no node of their own)
JOIN = (); joins = []; HC = Vector((0, -60, -20))     # (inner plate, outer plate over it, which of the two has no screw of its own)
for a_, b_, mark in JOIN:
    for sd in ('_L', '_R'):
        pa, pb = ob.get('GP_' + a_ + sd), ob.get('GP_' + b_ + sd); H = []
        if not pa or not pb: continue
        for v in list(pa.data.vertices)[::2]:
            d_ = v.normal
            if d_.dot((v.co - HC).normalized()) < 0.5: continue
            h = B[pb.name].ray_cast(v.co + d_ * 0.05, d_, 25.0)
            if h[0] is None: continue
            u_ = d_.orthogonal().normalized(); w_ = d_.cross(u_)
            if all(B[pb.name].ray_cast(v.co + o_ + d_ * 0.05, d_, 28.0)[0] is not None and B[pa.name].ray_cast(v.co + o_ + d_ * 3.0, -d_, 8.0)[0] is not None for o_ in (u_ * 4.5, -u_ * 4.5, w_ * 4.5, -w_ * 4.5)): H.append((v.co.copy(), d_.copy(), h[3]))
        if not H: joins.append((a_ + sd, b_ + sd, 0)); continue
        p0 = min(H, key=lambda r: r[2]); p1 = max(H, key=lambda r: (r[0] - p0[0]).length - 1.5 * r[2]); pk = [p0] + ([p1] if (p1[0] - p0[0]).length > 10.0 else [])
        for c, d_, g in pk: boolean(pa, prism('bridge', c - d_ * 1.5, c + d_ * (g + 1.5), 3.5, 3.5), 'UNION')
        B[pa.name] = bvh(pa); mk = ob['GP_' + mark + sd]; mk['joined_to'] = (b_ if mark == a_ else a_) + sd
        joins.append((a_ + sd, b_ + sd, len(pk), 'pillar mm', [round(r[2], 1) for r in pk], 'apart', round((pk[-1][0] - pk[0][0]).length)))
if joins: print('MOUNTS joined (printed as one piece):', joins)
json.dump(rep, open(os.path.join(GEN, 'mounts.json'), 'w'), indent=1)
have = {r['plate'] for r in rep if r['plate']}
print('MOUNTS', sum(1 for r in rep if r['plate']), 'of', len(rep), 'nodes | gaps mm', sorted(r['gap'] for r in rep if r['plate'] and not r['part'].endswith('_R')))
for r in rep:
    if r.get('flags') and not r['part'].endswith('_R'): print('MOUNTS FLAG', r['node'], r['part'], '->', r['plate'], r['flags'])
print('MOUNTS ok', sum(1 for r in rep if r['plate'] and not r['flags']), 'flagged', sum(1 for r in rep if r.get('flags')), '| edge mm min', min(r['edge'] for r in rep if r['plate']), '| engagement mm', sorted({r['engage'] for r in rep if r['plate']}))
print('MOUNTS failed booleans (undone):', FAIL, '| done with a fallback solver:', RETRY)
print('MOUNTS cuts that left open edges (must be none):', LEAK, '| open edges per plate:', {p_.name[3:]: nopen(p_.data) for p_ in plates if nopen(p_.data)})
print('MOUNTS nodes without a plate:', [(r['node'], r['part']) for r in rep if not r['plate']])
print('MOUNTS screw holes NOT cut:', NOHOLE)
print('MOUNTS countersinks NOT cut:', NOSINK)
print('MOUNTS plates without a node:', sorted(o.name[3:] for o in plates if o.name[3:] not in have and not o.name.endswith('_R') and not o.get('joined_to')))
bpy.ops.wm.save_mainfile()
if 'view' in sys.argv or 'render' in sys.argv:
    render_setup(1200, 1200); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_object_outline = True; sh.object_outline_color = (0.05, 0.05, 0.05); sh.show_cavity = True
    for o_ in ob:
        if o_.type == 'MESH': o_.hide_render = not o_.name.startswith(('GP_', 'GX_', 'Eye_', 'EyeCap_', 'LidUp_', 'LidLow_'))
    bpy.context.scene.world.color = (0.16, 0.17, 0.19)
    cam = bpy.data.cameras.new('fo2'); cam.type = 'ORTHO'; cam.ortho_scale = 300; fo = bpy.data.objects.new('fo2', cam)
    bpy.context.scene.collection.objects.link(fo); fo.location = (0, 400, -30); fo.rotation_euler = (math.radians(90), 0, math.radians(180))
    render(fo, os.path.join(GEN, 'mt_front.png'), 1)
    render(camera('q2', (300, 420, 20), target=(20, 0, -35), lens=60), os.path.join(GEN, 'mt_q.png'), 1)
    render(camera('sd2', (560, 60, -30), target=(0, 0, -30), lens=60), os.path.join(GEN, 'mt_side.png'), 1)
