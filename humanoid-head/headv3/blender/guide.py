"""Blender -b --python blender/guide.py : smooth face guide surface (fit only), cropped to the face, outer skin only -> out/blender/face_guide.ply
also prints each node in (az, z) cylindrical coords for plate layout"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_fit import *
import bmesh
CY = -40.0                                  # cylinder axis: x=0, y=CY (vertical)
def cyl(P): return np.degrees(np.arctan2(P[..., 0], P[..., 1] - CY)), P[..., 2]

reset(); o, _ = load_base(); fit(o, report=False)
# keep outer skin only: a face is kept if a ray from far outside (radially from the axis) reaches it first
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); kill = []
for f in bm.faces:
    c = f.calc_center_median(); d = Vector((c.x, c.y - CY, 0));
    if d.length < 1e-6: continue
    d.normalize(); src = c + d * 120; hit = bvh.ray_cast(src, -d, 200)
    if c.y < -35 or c.z < -175 or c.z > 100 or (hit[0] is not None and (hit[0] - c).length > 0.6): kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
# Taubin smoothing (no shrink): strong round the mouth (base-mesh lip creases), mild elsewhere; rim fixed; then re-seat the nodes
def taubin(o, it=40, lam=0.5, mu=-0.53):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; rim = np.array([v.is_boundary for v in bm.verts]); bm.free()
    V = np.array([v.co[:] for v in o.data.vertices])
    mouth = np.exp(-((V[:, 0] / 38.0) ** 2) - ((V[:, 2] + 92.0) / 30.0) ** 2)            # 1 at the mouth centre
    w = (0.25 + 0.75 * mouth) * (~rim)
    for k in range(it):
        for f in (lam, mu):
            L = np.array([V[n].mean(0) if n else V[i] for i, n in enumerate(nb)]) - V
            V = V + (f * w)[:, None] * L
    mesh_set(o, V)
taubin(o)
for _ in range(2): node_fix(o)
print('NODE STANDOFF', node_fix(o, report=False))
bpy.ops.wm.ply_export(filepath=os.path.join(OUT, 'face_guide.ply'), export_normals=False, export_uv=False, export_colors='NONE')
for n in nodes():
    p = np.array(n['front_centre']); a, z = cyl(p); print('NODE %-12s az %6.1f z %7.1f  x %6.1f y %5.1f' % (n['part'], a, z, p[0], p[1]))
for ex in (44.95, -44.95):
    print('EYE az %.1f' % cyl(np.array([ex, 24.0, 0.0]))[0])
print('GUIDE verts', len(o.data.vertices))
