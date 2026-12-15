"""Blender -b --python blender/skel_check.py : fast skeleton motion sweep (preview meshes from rig.py, no Fusion).
Every animation state (export_anim.states()) -> pose all parts -> BVH overlap between non-joined parts.
Also FIT=1: radial depth of every part under the target skin (out/blender/target_head.ply) at rest.  -> out/skel_check.json"""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig
HERE = rig_mesh.HERE
sys.path.insert(0, os.path.join(HERE, 'blender')); import export_anim
t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
objs = rig_mesh.build(); print('built', len(objs), round(time.time() - t0, 1), 's')
LOC = {n: (np.array([v.co[:] for v in o.data.vertices]), [p.vertices[:] for p in o.data.polygons]) for n, o in objs.items()}
def base(n): return n[:-2] if n[-2:] in ('_L', '_R') else n
def joined(a, b):
    if frozenset((base(a), base(b))) not in rig.JOINED: return False
    return a[-2:] == b[-2:] or a[-2:] not in ('_L', '_R') or b[-2:] not in ('_L', '_R')
hits = {}
states = export_anim.states() if not os.environ.get('STATES') else [s for s in export_anim.states() if s[0] in os.environ['STATES'].split(',')]
if os.environ.get('DENSE'):                                     # in-between motion: servo angles interpolated between key states
    ks, SUB, full = states, int(os.environ['DENSE']), (lambda st: dict(rig.REST, **st))
    states = [(f'{ks[i][0]}+{j}/{SUB}', {k: full(ks[i][1])[k] + (full(ks[i + 1][1])[k] - full(ks[i][1])[k]) * j / SUB for k in rig.REST})
              for i in range(len(ks) - 1) for j in range(1, SUB)]
for name, st in states:
    T = rig.poses(st); B, BB = {}, {}
    for n, (V, F) in LOC.items():
        M = np.array(T.get(n, np.eye(4))); W = V @ M[:3, :3].T + M[:3, 3]
        B[n] = BVHTree.FromPolygons([tuple(v) for v in W], F); BB[n] = (W.min(0), W.max(0))
    ns = sorted(B)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if joined(a, b): continue
            (la, ha), (lb, hb) = BB[a], BB[b]
            if (la > hb).any() or (lb > ha).any(): continue
            ov = B[a].overlap(B[b])
            if ov:
                Ma, Mb = np.array(T.get(a, np.eye(4))), np.array(T.get(b, np.eye(4))); C = []
                for pa, pb in ov[:300]:
                    Ta = LOC[a][0][list(LOC[a][1][pa])] @ Ma[:3, :3].T + Ma[:3, 3]; Tb = LOC[b][0][list(LOC[b][1][pb])] @ Mb[:3, :3].T + Mb[:3, 3]
                    ea, eb = np.ptp(Ta, 0).max(), np.ptp(Tb, 0).max(); C.append((Ta if ea < eb else Tb).mean(0))
                C = np.array(C)
                hits.setdefault((a, b), []).append((name, len(ov), [round(float(x), 1) for x in np.r_[C.min(0), C.max(0)]]))
print('SWEEP', len(states), 'states', round(time.time() - t0, 1), 's')
out = sorted(((a, b, v) for (a, b), v in hits.items()), key=lambda r: -max(x[1] for x in r[2]))
for a, b, v in out: print(f'  {a:16s} {b:16s} states {len(v):2d}  worst {max(v, key=lambda x: x[1])}')
print('HIT PAIRS', len(out))
# explicit, reviewed list of allowed MATING contacts (servo in its mount, horn on its servo, rod in its bushing, bolted faces, eye cap on the eye):
# out/skel_allowed.json rows [a, b, most triangles seen]. Not regenerated automatically: a pair that is not on it, or that grows, is reported.
af = os.path.join(HERE, 'out', 'skel_allowed.json'); ALLOW = {(x[0], x[1]): x[2] for x in json.load(open(af))} if os.path.exists(af) else {}
new = [(a, b, v) for a, b, v in out if (a, b) not in ALLOW or max(x[1] for x in v) > 1.5 * ALLOW[(a, b)] + 2]
print('NEW vs baseline', len(new))
for a, b, v in new: print(f'  NEW {a:16s} {b:16s} states {len(v):2d} worst {max(v, key=lambda x: x[1])[:2]} at {max(v, key=lambda x: x[1])[2]} (allowed {ALLOW.get((a, b), "not on the list")})')
json.dump([dict(a=a, b=b, states=v) for a, b, v in out], open(os.path.join(HERE, 'out', 'skel_check.json'), 'w'), indent=0)
