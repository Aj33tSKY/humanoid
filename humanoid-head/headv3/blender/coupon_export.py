"""Blender -b --python blender/coupon_export.py : fit coupon (rig.coupon_ops, real mm) -> out/print/00_FitCoupon.stl
Only the ops the coupon uses: XY plates with straight outlines (add / cut) and round through holes."""
import sys, os, math; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, H)
import bpy, bmesh, rig
bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(bm, name):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def prism(pts, t, name):
    bm = bmesh.new(); lo = [bm.verts.new((x, y, t[0])) for x, y in pts]; hi = [bm.verts.new((x, y, t[1])) for x, y in pts]; n = len(pts)
    bm.faces.new(lo); bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(bm, name)
def boolean(a, b, op):
    m = a.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = b
    bpy.context.view_layer.objects.active = a; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(b)
body = None; late = []; nh = 0
for i, o in enumerate(rig.coupon_ops()):
    if o['op'] == 'plate':
        p = prism([s[1] for s in o['outline']], o['t'], f'p{i}')
        if o.get('cut'): late.append(p)
        elif body is None: body = p
        else: boolean(body, p, 'UNION')
    elif o['op'] == 'holes':
        for x, y, d in o['pts']:
            late.append(prism([(x + d / 2 * math.cos(2 * math.pi * k / 96), y + d / 2 * math.sin(2 * math.pi * k / 96)) for k in range(96)], o['t'], f'h{i}')); nh += 1
for c in late: boolean(body, c, 'DIFFERENCE')
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-3); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if not e.is_manifold], sides=8); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bad = [e for e in bm.edges if not e.is_manifold]
for e in bad[:8]: print('  open', [tuple(round(c, 2) for c in v.co) for v in e.verts], len(e.link_faces))
vol = bm.calc_volume(); open_ = len(bad); bm.to_mesh(body.data); bm.free()
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True)
f = os.path.join(H, 'out', 'print', '00_FitCoupon.stl'); bpy.ops.wm.stl_export(filepath=f, export_selected_objects=True)
d = body.dimensions; print(f'COUPON {d.x:.0f} x {d.y:.0f} x {d.z:.1f} mm | holes {nh} | {vol / 1000:.1f} cm3 | open edges {open_}')
