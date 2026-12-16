"""Blender -b --python blender/rough_check.py [-- names...] : construction audit of the exported skeleton STLs (out/print/skeleton).
Per part: separate shells (floating bits), open / non-manifold edges, THIN skin (wall under 0.45 mm = less than one nozzle line:
fins, slivers, proud steps left by a cut) as area in mm2 with its bounding box, and narrow slots (air gap under 0.3 mm).
-> out/rough_check.json ; prints only the parts with something to look at."""
import sys, os, json, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(HERE, 'out', 'print', 'skeleton')
want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
THIN, GAP = 0.45, 0.30; res = {}
for f in sorted(glob.glob(os.path.join(D, '*.stl'))):
    n = os.path.basename(f)[:-4]
    if want and n not in want: continue
    if n.endswith('_R') and os.path.exists(os.path.join(D, n[:-2] + '_L.stl')): continue          # mirror twins
    bpy.ops.wm.stl_import(filepath=f); o = bpy.context.selected_objects[0]
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4); bm.normal_update()
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen = set(); shells = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); cnt = 0
        while st:
            a = st.pop(); cnt += 1
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        shells.append(cnt)
    bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bv = BVHTree.FromBMesh(bm); thin = 0.0; gap = 0.0; tp = []; gp = []
    for fc in bm.faces:
        a = fc.calc_area()
        if a < 1e-4: continue
        c = fc.calc_center_median(); nn = fc.normal
        h = bv.ray_cast(c - nn * 1e-3, -nn, THIN)
        if h[0] is not None and h[1].dot(nn) < -0.5: thin += a; tp.append(c[:])           # opposite skin, facing out the far side
        h = bv.ray_cast(c + nn * 1e-3, nn, GAP)
        if h[0] is not None and h[1].dot(nn) < -0.5: gap += a; gp.append(c[:])
    box = lambda P: [round(float(x), 1) for x in list(np.min(P, 0)) + list(np.max(P, 0))] if P else None
    r = dict(shells=len(shells), small_shells=sorted(shells)[:-1][:4], bad_edges=bad, thin_mm2=round(thin / 2, 1), thin_box=box(tp), gap_mm2=round(gap / 2, 1), gap_box=box(gp))
    res[n] = r; bm.free(); bpy.data.objects.remove(o)
json.dump(res, open(os.path.join(HERE, 'out', 'rough_check.json'), 'w'), indent=1)
flag = {n: r for n, r in res.items() if r['shells'] > 1 or r['bad_edges'] or r['thin_mm2'] > 1.0 or r['gap_mm2'] > 1.0}
print(f'ROUGH parts checked {len(res)} flagged {len(flag)}')
for n, r in sorted(flag.items(), key=lambda kv: -(kv[1]['thin_mm2'] + kv[1]['gap_mm2'] + 100 * (kv[1]['shells'] > 1))):
    print(f"ROUGH   {n:18s} shells {r['shells']} {r['small_shells']} bad edges {r['bad_edges']:3d} thin {r['thin_mm2']:6.1f} mm2 {r['thin_box']} gap {r['gap_mm2']:6.1f} mm2 {r['gap_box']}")
