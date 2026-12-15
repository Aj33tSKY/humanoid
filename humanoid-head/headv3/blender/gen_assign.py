"""Blender -b out/gen/plates_tripo.blend --python blender/gen_assign.py
Skeleton pass step 1: give every GP_ plate its rig part, measure each face node against its plate (out/gen/node_gaps.json),
save out/gen/plates_tripo_rig.blend with a 'Plates' collection that blender/check_plates.py can sweep."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import HERE, coll, nodes
GEN = os.path.dirname(bpy.data.filepath)
PART = dict(Brow='BrowSlider', BrowC='BrowCSlider', Eyebrow='Eyebrow', UnderEye='Cheek', Zygoma='Forehead', SmileUp='SmileUp', SmileLow='SmileLow', SideCheek='Forehead',
            NoseBridge='NoseBridge', NoseTip='NoseTip', LipUpC='LipUpLever', LipUp='LipUpLever', LipLowC='LipCLever', LipLow='LipCLever', Chin='Jaw', JawSide='Jaw',
            JawFront='GumUpper', Temple='Forehead', Ear='Forehead', Skull='Forehead', SkullSide='Forehead', SkullTemple='Forehead')
SIDED = ('BrowSlider', 'Eyebrow', 'Cheek', 'SmileUp', 'SmileLow', 'SmileArm', 'GumUpper', 'Gum')
pc = coll('Plates'); BV = {}
for o in [o for o in bpy.data.objects if o.name.startswith('GP_')]:
    n = o.name[3:]; sd = n[-2:] if n.endswith(('_L', '_R')) else ''; base = n[:-2] if sd else n; p = PART[base]; o['part'] = p + (sd if p in SIDED else '')
    for c in o.users_collection: c.objects.unlink(o)
    pc.objects.link(o); o.hide_render = False
    BV[o.name] = (o['part'], BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [q.vertices[:] for q in o.data.polygons]))
rep = []
for i, nd in enumerate(nodes()):
    c, nrm = Vector(nd['front_centre']), Vector(nd['normal']); best = None
    for name, (part, b) in BV.items():
        if part != nd['part']: continue
        ts = []; o_ = c - nrm * 150; t0 = 0.0
        while len(ts) < 20:
            h = b.ray_cast(o_ + nrm * t0, nrm, 400 - t0)
            if h[0] is None: break
            t0 += h[3] + 1e-3; ts.append(t0 - 150)
        near = b.find_nearest(c); lat = float(near[3]) if near[0] is not None else 999
        r = dict(node=i, part=nd['part'], plate=name[3:], back=round(min(ts, key=abs), 1) if ts else None, front=round(max(ts), 1) if ts else None, nearest=round(lat, 1))
        if best is None or r['nearest'] < best['nearest']: best = r
    rep.append(best or dict(node=i, part=nd['part'], plate=None)); print('NODE', rep[-1])
json.dump(rep, open(os.path.join(GEN, 'node_gaps.json'), 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(GEN, 'plates_tripo_rig.blend'))
# ---- node targets: nearest interior point of the plate's back surface (hex fully under the plate), node normal = plate normal there
from mathutils.kdtree import KDTree
import math
HC = Vector((0, -60, -20)); TT = 4.0; tg = []; ANY = {}; EDGE_SEAT = 6.5
for o in [o for o in bpy.data.objects if o.name.startswith('GP_')]:
    me = o.data; fr_ = [q for q in me.polygons if q.normal.dot(q.center - HC) > 0.3 * (q.center - HC).length]; ec = {}      # visible face of the plate
    for q in fr_:
        for k in q.edge_keys: ec[k] = ec.get(k, 0) + 1
    bd = [me.vertices[i_].co for i_ in {i_ for k, c_ in ec.items() if c_ == 1 for i_ in k}]                                # its outline
    kb = KDTree(len(bd)); [kb.insert(c, i_) for i_, c in enumerate(bd)]; kb.balance()
    F = [(kb.find(me.vertices[i_].co)[2], me.vertices[i_].co.copy(), me.vertices[i_].normal.copy()) for i_ in {i_ for q in fr_ for i_ in q.vertices}]
    emax = max(e for e, _, _ in F); lim = min(EDGE_SEAT, 0.85 * emax)                                                      # screw seat: hole centre >= EDGE_SEAT from the plate edge (small plates: their widest spot)
    I = [(c - n * TT, n) for e, c, n in F if e >= lim]
    if emax < EDGE_SEAT and not o.name.endswith('_R'): print('SEATROOM', o.name[3:], 'widest spot only', round(emax, 1), 'mm from the edge')
    ANY[o.name] = (o['part'], I)
RAW = json.load(open(os.path.join(HERE, 'out', 'face_nodes.json'))).get('nodes_raw') or nodes()
NODE_PLATE = {8: 'JawSide_L', 9: 'JawSide_R', 10: 'Chin', 11: 'Chin'}; ADD = {}; MOVES = []       # SideCheek is tabbed to the back of Zygoma (same carrier: SmileArm), no node of its own; MOVES = []
def base(p): return p[:-2] if p.endswith(('_L', '_R')) else p
import rig_mesh; _RB = {}
from common import anim; FR = anim()
OTH = {o.name: (BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [q.vertices[:] for q in o.data.polygons]), o.name) for o in bpy.data.collections['Skeleton'].objects if not o.name.startswith('_') and o.type == 'MESH'}
OTH.update({k: (v[1], v[0]) for k, v in BV.items()})     # plates too: a node / post must not sweep under a neighbour's plate (key GP_x -> bvh, carrier part)
def raw_bvh(part):
    """the part's own body without any face node (L side for sided parts), mm"""
    if part not in _RB:
        rig = rig_mesh.rig; rig.NODE_RAW[0] = True; ops = [o for q in rig.parts() if q['name'] == part for o in q['ops']]; rig.NODE_RAW[0] = False
        no = {tuple(round(x, 3) for x in o['o']) for o in ops if o.get('node')}; ops = [o for o in ops if not o.get('node') and not (o.get('late') and tuple(round(x, 3) for x in o.get('o', ())) in no)]    # the old node's spot-face cuts go with it
        o = rig_mesh.build_part('_raw_' + part, ops); _RB[part] = BVHTree.FromPolygons([(o.matrix_world @ v.co)[:] for v in o.data.vertices], [q.vertices[:] for q in o.data.polygons]); bpy.data.objects.remove(o)
    return _RB[part]
PAIR_R = []
for i, nd in enumerate(RAW):
    c, nrm = Vector(nd['front_centre']), Vector(nd['normal'])
    own = [(nm, I) for nm, (p, I) in ANY.items() if p == nd['part'] and I and (i not in NODE_PLATE or nm == 'GP_' + NODE_PLATE[i])]
    if not own: print('TGT', i, nd['part'], 'no plate'); continue
    nm, (b, n) = min(((nm, min(I, key=lambda q: (q[0] - c).length)) for nm, I in own), key=lambda r: (r[1][0] - c).length)
    d = b - c; along = d.dot(nrm); lat = (d - nrm * along).length
    mv = abs(along) > 1.0 or lat > 2.0 or nrm.angle(n) > np.radians(8.0)      # also re-seat a node that is not square to its plate (screw axis)
    print('TGT', i, nd['part'], nm[3:], 'along', round(along, 1), 'lateral', round(lat, 1), 'turn', round(np.degrees(nrm.angle(n))), 'MOVE' if mv else 'keep')
    if nd['part'].endswith('_R'): continue
    if abs(c.x) > 1.0 and c.x < 0 and base(nd['part']) not in SIDED: PAIR_R.append((i, nd, nm[3:])); continue      # right node of a centre part: mirror of its left partner (below)
    if mv:
        I = dict(own)[nm]; cs = []
        if abs(c.x) < 1e-6: I = [(Vector((0.0, q[0].y, q[0].z)), Vector((0.0, q[1].y, q[1].z)).normalized()) for q in I if abs(q[0].x) < 1.2] or I    # centre-line node stays on the centre line
        bp = base(nd['part']); rb = raw_bvh(bp); T_ = 6.0                    # seats ranked by post length: the node sits where its own part's body is nearest behind the plate
        def post(q):
            bk = q[0] - q[1] * T_; h = rb.find_nearest(bk); v = h[0] - bk; L = v.length
            return L, [round(x, 2) for x in (h[0] + (v / L if L > 1e-6 else -q[1]) * 1.2)]
        if abs(c.x) > 1.0 and bp not in SIDED: I = [q for q in I if q[0].x * c.x > 0 and abs(q[0].x) >= 8.0] or I      # paired nodes of a centre part: each keeps to its own side
        I2 = []
        for q in I:
            if all((q[0] - k[0]).length > 2.5 for k in I2): I2.append(q)
        def clash(q, an):                                                  # node body + post vs every OTHER skeleton part at rest
            pts = [q[0] - q[1] * t for t in (0.5, 3.0, 5.5)] + [(q[0] - q[1] * T_).lerp(Vector(an), t) for t in (0.33, 0.66)]
            return any(bv.find_nearest(x, 5.2 + 1.2)[0] is not None for nm_, (bv, pt_) in OTH.items() if base(pt_) != bp for x in pts)
        R_ = sorted(((post(q), q) for q in I2), key=lambda r: (clash(r[1], r[0][1]), r[0][0]))[:40]
        def pose_clash(q, an):                                             # the same test with every neighbour in every key pose (own part's frame)
            pts = [q[0] - q[1] * t for t in (0.5, 3.0, 5.5)] + [(q[0] - q[1] * T_).lerp(Vector(an), t) for t in (0.33, 0.66)]
            for f in FR:
                Mo = Matrix(f['M'][nd['part']]) if nd['part'] in f['M'] else Matrix.Identity(4)
                for nm_, (bv, pt_) in OTH.items():
                    if base(pt_) == bp: continue
                    Ti = (Matrix(f['M'][pt_]) if pt_ in f['M'] else Matrix.Identity(4)).inverted() @ Mo
                    if any(bv.find_nearest(Ti @ x, 5.2 + 0.8)[0] is not None for x in pts): return True
            return False
        good = next((k for k, r in enumerate(R_[:10]) if not r[0][0] > 25 and not pose_clash(r[1], r[0][1])), None)
        if good: R_.insert(0, R_.pop(good))
        print('SEAT', bp, nm[3:], 'pick', good, 'post', round(R_[0][0][0], 1))
        MOVES.append(dict(part=bp, plate=nm[3:], old=[round(v, 3) for v in c], cands=[([round(v, 2) for v in q[0]], [round(v, 4) for v in q[1]], an, round(L, 1)) for (L, an), q in R_]))
    if i in ADD:
        I = ANY['GP_' + ADD[i]][1]; cen = sum((q[0] for q in I), Vector()) / len(I); b2, n2 = min(I, key=lambda q: (q[0] - cen).length)
        MOVES.append(dict(part=base(nd['part']), plate=ADD[i], anchor=[round(v, 3) for v in c], new=[round(v, 2) for v in b2], normal=[round(v, 4) for v in n2]))
        print('ADD', ADD[i], 'strut mm', round((b2 - c).length, 1))
for i, nd, pl in PAIR_R:                                                    # symmetric seats: the right node of a centre part takes its left partner's seat, mirrored
    c = nd['front_centre']; m = next((m for m in MOVES if m['part'] == base(nd['part']) and 'old' in m and abs(m['old'][0] + c[0]) < 0.6 and abs(m['old'][1] - c[1]) < 0.6 and abs(m['old'][2] - c[2]) < 0.6), None)
    if m: MOVES.append(dict(part=m['part'], plate=pl, old=[round(v, 3) for v in c], cands=[([-q[0][0]] + q[0][1:], [-q[1][0]] + q[1][1:], [-q[2][0]] + q[2][1:], q[3]) for q in m['cands']]))
# ---- static plates (cheekbone, temple, ear, skull cap): two screw seats each on the fixed frame, on a hex stand-off grown from the nearest fixed part
STATIC_PL = dict(Zygoma=('Cortex',), Temple=('Cortex',), Skull=('Cortex',), SkullSide=('Cortex',), SkullTemple=('Forehead', 'Cortex', 'EyeFrame'), Ear=('Cortex', 'Base'), SideCheek=('EyeFrame', 'Base', 'Cortex')); SN = []; T_ = 6.0      # Skull cap: an open shell, fixed separately (still to design)
MOVING = {k for f in FR for k in f['M']}
O_ST = [(nm_, bv, pt_) for nm_, (bv, pt_) in OTH.items() if pt_ not in MOVING]; O_MV = [(nm_, bv, pt_) for nm_, (bv, pt_) in OTH.items() if pt_ in MOVING]
import drc; _PH = {}
def wall_ok(part, q):
    """drc rule R2 for a new fixed-frame node: MIN_WALL of material to every bore of its part"""
    if part not in _PH: _PH[part] = [h for n_, p_, ops in drc.variants() if n_ in (part, part + '_L') for h in drc.hole_list(ops) if h['k'] != 'node']
    p0, p1 = tuple(q[0] - q[1] * T_), tuple(q[0]); r = rig_mesh.rig.FACE_NODE['af'] * rig_mesh.rig.SC / math.sqrt(3)
    return all(drc.seg_dist(p0, p1, h['p0'], h['p1']) - r - h['d'] / 2 >= drc.MIN_WALL + 0.3 for h in _PH[part])
CL = {}
def sclash(pts, own, me_):
    """pts = (point, reach): the node as a true cylinder (rim rings, 1 mm of air) + the stand-off as a row of spheres"""
    for nm_, bv, pt_ in O_ST:
        if pt_ != own and nm_ != me_ and any(bv.find_nearest(x, r_)[0] is not None for x, r_ in pts): CL[nm_] = CL.get(nm_, 0) + 1; return True
    for f in FR:
        for nm_, bv, pt_ in O_MV:
            Ti = Matrix(f['M'][pt_]).inverted()
            if any(bv.find_nearest(Ti @ x, r_)[0] is not None for x, r_ in pts): CL[nm_] = CL.get(nm_, 0) + 1; return True
    return False
def node_pts(q, an, nP, bk_):
    u_ = q[1].orthogonal().normalized(); v_ = q[1].cross(u_); R_n = 6.3
    ring = [(q[0] - q[1] * t + (u_ * math.cos(k * math.pi / 4) + v_ * math.sin(k * math.pi / 4)) * (R_n * f_), 1.0) for t in (0.3, 3.0, 6.0) for k in range(8) for f_ in (1.0, 0.5)]
    return ring + [(q[0] - q[1] * t, 1.0) for t in (0.3, 3.0, 6.0)] + [(bk_.lerp(Vector(an), t / nP), 5.2 + 0.8) for t in range(1, nP)]
for o in [o for o in bpy.data.objects if o.name.startswith('GP_') and not o.name.endswith('_R') and base(o.name[3:]) in STATIC_PL]:
    nb = o.name[3:]; I = ANY[o.name][1]; ctr = not nb.endswith('_L'); I = [q for q in I if q[0].x > 10.0] if ctr else I; I2 = []
    if len(I) > 1500: I = I[::len(I) // 1500 + 1]
    for q in I:
        if all((q[0] - k[0]).length > 3.0 for k in I2): I2.append(q)
    P_ = np.array([q[0][:] for q in I2]); span = float(np.linalg.norm(P_.max(0) - P_.min(0))); R_ = []
    for q in I2:
        bk = q[0] - q[1] * T_; c_ = []
        for part in STATIC_PL[base(nb)]:
            h = raw_bvh(part).find_nearest(bk); v = h[0] - bk; L = v.length; c_.append((L, [round(x, 2) for x in (h[0] + (v / L if L > 1e-6 else -q[1]) * 1.2)], part))
        R_ += [(c, q) for c in c_]                                           # every carrier is a candidate, not just the nearest
    R_.sort(key=lambda r: r[0][0]); got = []; WHY = {}
    for k, gap_ in ((0, 0.0), (1, max(18.0, 0.35 * span)), (1, 12.0)):          # second seat: well apart if it can be, else at least 12 mm away (the hex key already stops the plate turning)
        if len(got) > k: continue
        tried = 0
        for (L, an, part), q in R_:
            if L > 30.0 or tried > 150: break                                # 8.4 mm hex stand-off: 30 mm long is still > 100 N/mm at the tip in PLA; these plates carry no load
            if got and (part != got[0][2] or any((q[0] - g[3][0]).length < gap_ for g in got)): continue
            fp_ = q[0] + q[1] * (TT + 0.5); u_ = q[1].orthogonal().normalized(); v_ = q[1].cross(u_)                 # screwdriver path: straight out from the head, nothing over it
            if any(bv.ray_cast(fp_ + d_, q[1], 60.0)[0] is not None for nm_, (bv, pt_) in OTH.items() if nm_.startswith('GP_') and nm_ != o.name for d_ in (Vector(), u_ * 3.3, -u_ * 3.3, v_ * 3.3, -v_ * 3.3)): WHY['driver'] = WHY.get('driver', 0) + 1; continue
            if not wall_ok(part, q): WHY['wall'] = WHY.get('wall', 0) + 1; continue
            tried += 1; bk_ = q[0] - q[1] * T_; nP = max(2, int((bk_ - Vector(an)).length / 2.5))
            if sclash(node_pts(q, an, nP, bk_), part + '_L' if part + '_L' in OTH else part, o.name): WHY['clash'] = WHY.get('clash', 0) + 1; continue
            if any(BV[o.name][1].find_nearest(x, 5.2 + 0.8)[0] is not None for x in [bk_.lerp(Vector(an), t / nP) for t in range(1, nP + 1)] if (x - q[0]).length > 11.0): continue      # a slanted stand-off must not cross its own plate (its foot included)
            got.append((L, an, part, q)); break
    CL.clear()
    print('STATIC', nb, 'span', round(span), 'seats', [(g[2], round(g[0], 1), [round(x) for x in g[3][0]]) for g in got])
    for L, an, part, q in got:
        sided = part + '_L' in OTH                                           # sided carrier: rig mirrors the left node itself; the right entry is only a reference for the checks
        for sx in (1, -1):
            SN.append(dict(part=part, obj=part + ('_L' if sx > 0 else '_R') if sided else part, plate=nb if sx > 0 or ctr else nb[:-2] + '_R', new=[round(sx * q[0].x, 2), round(q[0].y, 2), round(q[0].z, 2)],
                           normal=[round(sx * q[1].x, 4), round(q[1].y, 4), round(q[1].z, 4)], **{'from': [sx * an[0], an[1], an[2]]}, post=round(L, 1), **({'ref': True} if sided and sx < 0 else {})))
json.dump(SN, open(os.path.join(GEN, 'static_nodes.json'), 'w'), indent=1)
json.dump(MOVES, open(os.path.join(GEN, 'node_cands.json'), 'w'))
_unused = ('# generated by blender/gen_assign.py from the approved mask (out/gen/plates_tripo.blend): face nodes seated under their plates, mm\nMOVES = [\n' + ''.join('    %r,\n' % m for m in MOVES) + ']\n')
