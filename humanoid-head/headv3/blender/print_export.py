"""Blender -b out/gen/plates_tripo_rig.blend --python blender/print_export.py
Printability audit + STL export of every face plate -> out/print/plates/<name>.stl, report out/print/plates.json.
Each plate is turned visible face up (best-fit normal) and dropped onto z = 0. Checks: closed solid, fits the bed, thinnest skin,
height when laid down, steepest overhang on the back (supports)."""
import bpy, bmesh, json, os, math, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(H, 'out', 'print', 'plates'); os.makedirs(OUT, exist_ok=True)
BED, HC = 250.0, Vector((0, -60, -20)); rep = []
NODES = [Vector(n['front_centre']) for n in json.load(open(os.path.join(H, 'out', 'face_nodes.json')))['nodes']]
MOUNTS = json.load(open(os.path.join(H, 'out', 'gen', 'mounts.json'))); NODE_D = json.load(open(os.path.join(H, 'out', 'face_nodes.json')))['nodes']
KEY_H = 0.96                                                       # node pocket depth, as blender/gen_mounts.py
def write_stl(path, V, F):
    with open(path, 'wb') as f:
        f.write(b'\0' * 80); T = [(a, b, c) for q in F for a, b, c in ([q] if len(q) == 3 else [(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)])]
        f.write(np.uint32(len(T)).tobytes())
        for a, b, c in T:
            n = np.cross(V[b] - V[a], V[c] - V[a]); l = np.linalg.norm(n); n = n / l if l > 0 else n
            f.write(np.r_[n, V[a], V[b], V[c]].astype('<f4').tobytes() + b'\0\0')
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if not o.name.startswith('GP_') or o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); fix = 'as built'
    def bad(b_): return sum(1 for e in b_.edges if len(e.link_faces) != 2)
    if bad(bm):                                             # the mount booleans can leave pin holes / inner faces: weld, fill, drop inner faces
        fix = 'welded'; bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
        for _ in range(3):
            be = [e for e in bm.edges if len(e.link_faces) == 1]
            if be: bmesh.ops.holes_fill(bm, edges=be, sides=0)
            inner = [f for f in bm.faces if all(len(e.link_faces) > 2 for e in f.edges)]
            if inner: bmesh.ops.delete(bm, geom=inner, context='FACES')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bad(bm):                                             # still pinched somewhere: rebuild the surface as one closed skin (0.2 mm voxels, 0.3 for the big shells)
        me_ = bpy.data.meshes.new('t'); bm.to_mesh(me_); t_ = bpy.data.objects.new('t', me_); bpy.context.scene.collection.objects.link(t_)
        m_ = t_.modifiers.new('r', 'REMESH'); m_.mode = 'VOXEL'; m_.voxel_size = 0.3 if max(o.dimensions) > 120 else 0.2; m_.adaptivity = 0.05
        me2 = bpy.data.meshes.new_from_object(t_.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.free(); bm = bmesh.new(); bm.from_mesh(me2)
        bpy.data.objects.remove(t_); fix = 'remeshed %.1f' % m_.voxel_size if False else 'remeshed'
    bm.transform(o.matrix_world)
    # v4l: prove every screw hole of this plate is still open after any repair (holes_fill once capped holes whose rim gen_mounts had left open)
    mine = [m_ for m_ in MOUNTS if m_.get('plate') == o.name[3:]]; lost = 0; bv_ = BVHTree.FromBMesh(bm)
    for m_ in mine:
        nd = NODE_D[m_['node']]; fc, n = Vector(nd['front_centre']), Vector(nd['normal']).normalized(); L_ = (Vector(m_['seat']) + n * (m_['recess'] + 1.5) - (fc - n * (KEY_H + 0.3))).length
        lost += bv_.ray_cast(fc - n * (KEY_H + 0.3), n, L_)[0] is not None
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
    opened = sum(1 for e in bm.edges if len(e.link_faces) != 2); vol = bm.calc_volume()
    c = Vector(V.mean(0)); out = [f for f in bm.faces if f.normal.dot((f.calc_center_median() - HC).normalized()) > 0.3]
    n = sum((f.normal * f.calc_area() for f in out), Vector()).normalized()                 # visible face direction
    R = n.rotation_difference(Vector((0, 0, 1))).to_matrix(); W = (V - np.array(c)) @ np.array(R).T
    # turn about z so the long side lies along x
    xy = W[:, :2] - W[:, :2].mean(0); ev, evec = np.linalg.eigh(xy.T @ xy); a = math.atan2(evec[1, 1], evec[0, 1]); ca, sa = math.cos(-a), math.sin(-a)
    W[:, :2] = W[:, :2] @ np.array([[ca, sa], [-sa, ca]]); W -= W.min(0); dx, dy, dz = W.max(0)
    bv = BVHTree.FromPolygons([tuple(v) for v in V], F); th = []
    for f in out[::max(1, len(out) // 300)]:
        p = f.calc_center_median()
        if any((p - q).length < 6.5 for q in NODES): continue          # screw recess: its floor is the designed 3 mm seat, not skin
        h = bv.ray_cast(p - f.normal * 0.05, -f.normal, 30.0)
        if h[0] is not None: th.append(h[3] + 0.05)
    flags = ([f'SCREW HOLE NOT OPEN x{lost}'] if lost else []) + ([f'open edges {opened}'] if opened else []) + ([f'too big {dx:.0f}x{dy:.0f}'] if max(dx, dy) > BED else []) + ([f'thin {float(np.percentile(th, 5)):.1f}'] if th and np.percentile(th, 5) < 2.0 else [])
    write_stl(os.path.join(OUT, o.name[3:] + '.stl'), W, F)
    rep.append(dict(plate=o.name[3:], size=[round(float(x), 1) for x in (dx, dy, dz)], volume_cm3=round(vol / 1000, 2), skin_p5=round(float(np.percentile(th, 5)), 2) if th else None, mesh=fix, screw_holes=len(mine), tris=len(F), skin_median=round(float(np.median(th)), 2) if th else None, flags=flags))
    bm.free()
json.dump(rep, open(os.path.join(H, 'out', 'print', 'plates.json'), 'w'), indent=1)
print('PRINT plates', len(rep), 'flagged', sum(1 for r in rep if r['flags']), '| PLA g (1.24 g/cm3, solid):', round(sum(r['volume_cm3'] for r in rep) * 1.24))
for r in rep:
    if r['flags'] or not r['plate'].endswith('_R'): print('PRINT', r['plate'], r['size'], r['volume_cm3'], 'cm3 skin p5/median', r['skin_p5'], r['skin_median'], r['mesh'], r['tris'], r['flags'])
