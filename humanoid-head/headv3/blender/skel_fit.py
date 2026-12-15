"""Blender -b --python blender/skel_fit.py : preview skeleton (rig.py) vs the target head (out/blender/target_head.ply).
Radial depth of every part under the outer skin, at rest and over all states (worst). Plates need CLR under the skin
(2 plate + 0.8 air + margin). Face nodes report their own depth (front face -> skin) separately.  -> out/skel_fit.json"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig; HERE = rig_mesh.HERE
import export_anim
CLR = float(os.environ.get('CLR', 4.0)); RC = np.array([0.0, -40.0, -20.0])
EYE_OPEN = ('Eye_', 'EyeCap_')
CORNER_PARTS = ('EyeFrame_', 'LidLow_', 'LidUp_')  # user decision 2026-12-14: wide cheek/brow plate corners cover the lid pivot (reference style)
CORNER = np.array([(rig.EX + rig.SIDE_BAR[1]) * 1.2, 0.0, 0.0]); CORNER_R = 9.0                    # seen through the lid opening: may stand proud of the skin there
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.wm.ply_import(filepath=os.path.join(HERE, 'out', 'blender', 'target_head.ply')); H = bpy.context.selected_objects[0]
bvh = BVHTree.FromObject(H, bpy.context.evaluated_depsgraph_get())
def skin_r(P):
    d = P - RC; r = np.linalg.norm(d, axis=1); d = d / r[:, None]; out = np.full(len(P), np.nan)
    for i, (q, u) in enumerate(zip(P, d)):
        h = bvh.ray_cast(Vector(RC + u * 400), Vector(-u), 800)
        if h[0] is not None: out[i] = np.linalg.norm(np.array(h[0]) - RC)
    return out - r                                   # + = under the skin
objs = rig_mesh.build()
LOC = {}
for n, o in objs.items():
    V = np.array([v.co[:] for v in o.data.vertices]); LOC[n] = V[np.unique(np.floor(V / 1.5).astype(np.int64), axis=0, return_index=True)[1]]
states = [s for s in export_anim.states() if s[0] in (os.environ.get('STATES') or 'rest').split(',')] if os.environ.get('STATES') != 'all' else export_anim.states()
res = {}
for name, st in states:
    T = rig.poses(st)
    for n, V in LOC.items():
        M = np.array(T.get(n, np.eye(4))); W = V @ M[:3, :3].T + M[:3, 3]
        W = W[(W[:, 1] > -60)]                        # front half of the head only (the back is the cranium dome's job)
        if n.startswith(CORNER_PARTS):                # outer eye corner (lid pivot): left open in the eye opening and covered by the
            C = np.outer(np.sign(W[:, 0]), [1.0, 0.0, 0.0]) * CORNER   # the pivot on the point's own side (plate corners)
            W = W[np.linalg.norm(W - C, axis=1) > CORNER_R]
        if not len(W): continue
        d = skin_r(W); k = np.nanargmin(d) if np.isfinite(d).any() else None
        if k is None: continue
        if n not in res or d[k] < res[n][0]: res[n] = (float(d[k]), name, [round(float(x), 1) for x in W[k]])
rows = sorted((v[0], n, v[1], v[2]) for n, v in res.items() if v[0] < CLR and not n.startswith(EYE_OPEN))
print(f'PARTS under {CLR} mm below the target skin (negative = sticking out), front half, states: {len(states)}')
for d, n, s, p in rows: print(f'  {n:18s} {d:6.1f}  {s:10s} at {p}')
nd = []
for nn in rig.face_nodes():
    p = np.array(nn['front_centre']); d = skin_r(p[None])[0]; nd.append((nn['part'], round(float(d), 1), [round(x, 1) for x in p]))
print('NODES front face -> skin (want ~3..12: plate 2 + post):')
for n, d, p in nd: print(f'  {n:16s} {d:6.1f}  at {p}')
json.dump(dict(parts=rows, nodes=nd), open(os.path.join(HERE, 'out', 'skel_fit.json'), 'w'), indent=0)
