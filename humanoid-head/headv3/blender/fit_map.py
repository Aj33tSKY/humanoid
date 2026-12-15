"""Blender -b --python blender/fit_map.py : conventional head (uniform scale, eye-matched) vs the skeleton at rest.
Prints landmarks (vs headshot ratios) and, per skeleton part, how deep it sits under the skin (needs >= CLEAR)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_fit import *
S = float(os.environ.get('S', 44.95 / 32.3)); DY = float(os.environ.get('DY', 0)); CLR = float(os.environ.get('CLR', 4.5))
reset(); o, ex0 = load_base(); V = np.array([v.co[:] for v in o.data.vertices]) * S; V[:, 1] += DY
# headshot proportions: shorter midface (base z at scale S -> target z), above the eyes untouched
ZT = [(-300, -298), (-162, -160), (-116, -111), (-100, -94), (-65, -62), (-48, -46), (0, 0), (300, 300)]
if not os.environ.get('RAW'): V[:, 2] = pchip(*zip(*ZT))(V[:, 2])
mesh_set(o, V)
import bmesh
for ex in (44.95, -44.95):                     # fill the eye sockets: human eyeball + lid skin (R 19.5) so rays stop at the lid surface
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=19.5); bmesh.ops.translate(bm, verts=bm.verts, vec=(ex, 0, 0))
    me = bpy.data.meshes.new('eye'); bm.to_mesh(me); bm.free(); e = bpy.data.objects.new('eye', me); bpy.context.scene.collection.objects.link(e)
    with bpy.context.temp_override(active_object=o, selected_editable_objects=[o, e]): bpy.ops.object.join()
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
bpy.ops.wm.ply_export(filepath=os.path.join(OUT, 'target_head.ply'), export_selected_objects=True, export_normals=False, export_uv=False, export_colors='NONE')
ipd = 2 * ex0 * S
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
def front(x, z):
    h = bvh.ray_cast(Vector((x, 400, z)), Vector((0, -1, 0)), 800); return None if h[0] is None else h[0][1]
P = {z: front(0.0, z) for z in range(-200, 120)}; P = {z: y for z, y in P.items() if y is not None}
def ext(z0, z1, f): return f(((z, y) for z, y in P.items() if z0 <= z <= z1), key=lambda t: t[1])
nose = ext(-90, -20, max); sub_ = ext(nose[0] - 22, nose[0] - 4, min); sto = ext(sub_[0] - 40, sub_[0] - 8, min)
chin = ext(-200, sto[0] - 15, max); men = min(z for z in P if z < chin[0] and P[z] > chin[1] - 40)
brow = ext(5, 60, max); nasion = ext(0, brow[0], min)
print(f'HEAD S {S:.3f} IPD {ipd:.1f} eye R {12.0*S:.1f}')
for k, (z, y) in dict(brow=brow, nasion=nasion, nose_tip=nose, subnasale=sub_, stomion=sto, chin=chin).items():
    print(f'  {k:10s} z {z:7.1f} y {y:6.1f}  z/IPD {-z/ipd:5.2f}')
print(f'  menton     z {men:7.1f}           z/IPD {-men/ipd:5.2f}')
print('  midline profile z:y', ' '.join(f'{z}:{P[z]:.0f}' for z in range(-170, 110, 10) if z in P))
print('  headshots z/IPD: nose base .63  mouth 1.03  chin bottom 1.76')
sk = import_skeleton(); rows = []; RC0 = np.array([0.0, -40.0, -20.0])
for n, ob in sorted(sk.items()):
    W = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', W); W = W.reshape(-1, 3)
    W = W[np.unique(np.floor(W / 2.0).astype(np.int64), axis=0, return_index=True)[1]]
    worst = (1e9, None)
    for q in W:
        d = q - RC0; r = np.linalg.norm(d); d = d / r
        h = bvh.ray_cast(Vector(RC0 + d * 400), Vector(-d), 800)
        if h[0] is None: continue
        s_ = np.linalg.norm(np.array(h[0]) - RC0) - r                # + = under the outer skin (radial)
        if s_ < worst[0]: worst = (s_, q)
    if worst[1] is not None and worst[0] < CLR: rows.append((worst[0], n, worst[1]))
print(f'PARTS closer than {CLR} mm under the skin (negative = sticking out):')
for s, n, q in sorted(rows): print(f'  {n:18s} {s:6.1f}   at x {q[0]:6.1f} y {q[1]:6.1f} z {q[2]:7.1f}')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'fit_map.blend'))
