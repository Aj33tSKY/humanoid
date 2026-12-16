"""Blender -b --python blender/joined_check.py : the ball joints, which the preview-mesh skeleton sweep skips as 'joined'.
Built with their REAL shapes (socket cavity, snap slots, eye cuts) and tested in every animation state plus DENSE in-betweens:
  1. swing: angle between each ball's neck and its socket axis (rig.BALL_SWING_MAX: the neck meets the socket rim)
  2. surface intersection of the link with its ball part (BVH); exact volume of the worst state for each hitting pair
-> out/joined_check.json. Should print 0 pairs and no swing over the limit."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig; HERE = rig_mesh.HERE; SC = rig.SC
import export_anim
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
BALLS = rig.balls(); PAIRS = sorted({(l, p) for l, p, *_ in BALLS} | {('TiltRod', 'EyeCap')}); need = {a for p in PAIRS for a in p}
def exact(name, ops):
    ops = [o for o in ops if o['op'] != 'holes']; tgt = None; runs = []
    for o in ops:
        c = rig_mesh.is_cut(o)
        if not runs or runs[-1][0] != c: runs.append((c, []))
        runs[-1][1].append(o)
    for c, items in runs:
        objs = [rig_mesh.solid(f'{name}.x{i}', dict(o, cut=False) if c else o) for i, o in enumerate(items)]; objs = [x for x in objs if x]
        if not objs: continue
        if c:
            if tgt: rig_mesh.boolean(tgt, objs, 'DIFFERENCE')
        elif tgt is None: tgt = objs[0]; tgt.name = name; rig_mesh.boolean(tgt, objs[1:], 'UNION')
        else: rig_mesh.boolean(tgt, objs, 'UNION')
    return tgt
base = lambda n: n[:-2] if n[-2:] in ('_L', '_R') else n
objs = {n: exact(n, ops) for n, ops in rig_mesh.variants() if base(n) in need}
bpy.context.view_layer.update()
LOC = {}
for n, o in objs.items():
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    LOC[n] = (np.array([v.co[:] for v in bm.verts]) if len(bm.verts) else np.zeros((0, 3)), [[v.index for v in f.verts] for f in bm.faces]); bm.free()
def vol_int(a, b, Ma, Mb):
    A = a.copy(); A.data = a.data.copy(); B = b.copy(); B.data = b.data.copy()
    for o, M in ((A, Ma), (B, Mb)): bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix(np.array(M).tolist())
    bpy.context.view_layer.update()
    m = A.modifiers.new('i', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = B; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); me = A.evaluated_get(dg).to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(A.matrix_world)
    v = abs(bm.calc_volume()) if len(bm.faces) else 0.0
    bb = [round(x, 1) for x in list(np.min([v_.co[:] for v_ in bm.verts], 0)) + list(np.max([v_.co[:] for v_ in bm.verts], 0))] if len(bm.verts) else None
    bm.free(); A.evaluated_get(dg).to_mesh_clear()
    for o in (A, B): bpy.data.objects.remove(o)
    return v, bb
ST = export_anim.states(); SUB = int(os.environ.get('DENSE', 3)); full = lambda st: dict(rig.REST, **st)
ST = ST + [(f'{ST[i][0]}+{j}/{SUB}', {k: full(ST[i][1])[k] + (full(ST[i + 1][1])[k] - full(ST[i][1])[k]) * j / SUB for k in rig.REST}) for i in range(len(ST) - 1) for j in range(1, SUB)]
ST = ST + [(f'range{i}', st) for i, st in enumerate(rig.range_states())]      # + the full-range sample (axis ends, corner poses, mixed samples)
mir = lambda p: (-p[0], p[1], p[2]); res = {}; swing = {}
for name, st in ST:
    T = rig.poses(st); bv = {}
    def M(n): return np.array(T.get(n, np.eye(4)))
    def bvh(n):
        if n not in bv: m = M(n); bv[n] = BVHTree.FromPolygons([tuple(v) for v in LOC[n][0] @ m[:3, :3].T + m[:3, 3]], LOC[n][1])
        return bv[n]
    for sfx, mm in (('_L', lambda p: p), ('_R', mir)):
        for l, p, c, nax, sax in BALLS:
            a = l + sfx; b = p + sfx if p + sfx in objs else p
            an = M(b)[:3, :3] @ np.array(mm(nax)); so = M(a)[:3, :3] @ np.array(mm(sax))
            ang = math.degrees(math.acos(max(-1.0, min(1.0, float(an @ so) / (np.linalg.norm(an) * np.linalg.norm(so))))))
            w = swing.setdefault(f'{a} on {b}', dict(max=0.0, at=None))
            if ang > w['max']: w['max'] = round(ang, 1); w['at'] = name
        for pa, pb in PAIRS:
            a = pa + sfx; b = pb + sfx if pb + sfx in objs else pb
            if not (a in objs and b in objs and objs[a] and objs[b]): continue
            n = len(bvh(a).overlap(bvh(b)))
            if n:
                r = res.setdefault(f'{a} x {b}', dict(states=0, tris=0, at=None, st=None, rest=False)); r['states'] += 1; r['rest'] |= name == 'rest'
                if n > r['tris']: r['tris'] = n; r['at'] = name; r['st'] = st
for k, r in res.items():
    a, b = k.split(' x '); T = rig.poses(r.pop('st')); r['mm3'], r['box'] = vol_int(objs[a], objs[b], T.get(a, np.eye(4)), T.get(b, np.eye(4))); r['mm3'] = round(r['mm3'], 2)
over = {k: w for k, w in swing.items() if w['max'] > rig.BALL_SWING_MAX - 3.0}
print(f'JOINED ball joints: {len(swing)}, states {len(ST)}; pairs hitting: {len(res)}; swing within 3 deg of the {rig.BALL_SWING_MAX:.0f} deg limit: {len(over)}')
for k, w in sorted(swing.items(), key=lambda kv: -kv[1]['max']): print(f"JOINED   swing {k:28s} max {w['max']:5.1f} deg at {w['at']}")
for k, r in sorted(res.items()): print(f"JOINED   HIT {k:28s} states {r['states']:3d} rest {r['rest']} worst {r['mm3']:6.2f} mm3 at {r['at']} box {r['box']}")
json.dump(dict(swing=swing, hits=res), open(os.path.join(HERE, 'out', 'joined_check.json'), 'w'), indent=1)
