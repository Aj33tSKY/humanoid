"""Blender -b out/blender/plates.blend --python blender/layer_solve.py [-- iters]
Automatic plate LAYERING (never trimming).  Each plate = its smooth sheet (front) + back sheet (T below), sampled from the same
outline/lift as plates.py.  Every animation frame: plate vs plate (different parts) and plate vs skeleton.  Violations
(< CLR_PP to another plate, < CLR_SK to the skeleton, or inside) become smooth local lift bumps:
  plate-plate: the higher-RANK plate rises, the lower one dips (split), so the edge tucks under its neighbour;
  plate-skeleton: the plate rises.
Bumps accumulate in out/blender/plate_bumps.json (read by plates.py layout()).  Mirror plates share bumps (|az|)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import plates as PL
from common import OUT, anim

ITERS = int(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else 6
CLR_PP, CLR_SK, MARGIN, GRID = 1.2, 1.0, 0.35, 1.6
RA, RZ = 7.0, 10.0                      # bump radii (deg az, mm z)
RANK = dict(GumUpper=1, Chin=2, SmileUp=3, Brow=4, SideCheek=4, LipLowC=4, LipLow=4, JawSide=5, LipUpC=5, LipUp=5, BrowC=5,
            SmileLow=6, Cheek=7, NoseBridge=8, NoseTip=9, Eyebrow=9)
def key0(k): return k[:-2] if k.endswith(('_L', '_R')) else k
def src(k): return k[:-2] + '_L' if k.endswith('_R') else k          # the L dict that owns the bumps

BF = os.path.join(OUT, 'plate_bumps.json')
bumps = json.load(open(BF)) if os.path.exists(BF) else {}
g = bpy.data.objects['Guide']; gbvh = BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())
fr = anim()
SK = {}
for o in bpy.data.collections['Skeleton'].objects:
    if o.name.startswith('_'): continue
    V = np.array([v.co[:] for v in o.data.vertices])
    SK[o.name] = (BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in o.data.polygons]), V.min(0), V.max(0))
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
def xf(T, P): return P @ T[:3, :3].T + T[:3, 3]
def inside(b, q, D=Vector((0.5773, 0.5774, 0.5773))):
    o, n = Vector(q), 0
    while n < 60:
        h = b.ray_cast(o, D, 600.0)
        if h[0] is None: break
        n += 1; o = h[0] + D * 1e-3
    return n % 2 == 1

def sheet(d):
    seam = PL.SAME if d.get('seam_same') else PL.SEAM
    C = PL.resample(PL.inset(PL.catmull(PL.uv(d['pts'])), seam / 2), GRID)
    lo, hi = C.min(0), C.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], GRID), np.arange(lo[1], hi[1], GRID))
    G = np.stack([gx.ravel(), gy.ravel()], 1); G = G[PL.inside(G, C)]; G = G[PL.inside(G, PL.inset(C, 0.8 * GRID))]
    verts = [Vector((p[0], p[1])) for p in np.vstack([C, G])]; edges = [(i, (i + 1) % len(C)) for i in range(len(C))]
    vo, eo, fo, _, _, _ = delaunay_2d_cdt(verts, edges, [list(range(len(C)))], 1, 1e-6)
    U = np.array([(v.x, v.y) for v in vo])
    P, miss = PL.project(gbvh, U, d.get('lift', 0.0), d.get('deg', 3)); P = np.array([p[:] for p in P])
    O, D = PL.rays(U); D = np.array([x[:] for x in D])
    F = P; B = P - D * PL.T_PLATE                                  # front sheet (projected), back sheet
    fo = [list(f) for f in fo]; n = len(P)
    faces = fo + [[i + n for i in f] for f in fo]
    AZ = np.degrees(np.abs(U[:, 0]) / PL.R0)
    return dict(U=np.stack([AZ, U[:, 1]], 1), V=np.vstack([F, B, 0.5 * (F + B)]), surf=np.vstack([F, B]), faces=faces, n=n)

def solve_once():
    import io, contextlib
    lay = PL.layout(bumps)
    with contextlib.redirect_stdout(io.StringIO()):
        SH = {k: sheet(d) for k, d in lay.items()}
    for k, s in SH.items():
        s['part'] = lay[k]['part']; s['bvh'] = BVHTree.FromPolygons(s['surf'].tolist(), s['faces'])
        s['lo'], s['hi'] = s['V'].min(0), s['V'].max(0)
    viol = {}                                                     # (src plate) -> list of (need, az, z)
    def add(k, need, U):
        viol.setdefault(src(k), []).append((need, float(U[0]), float(U[1])))
    worst = {}
    LIPS = ('LipUp', 'LipUpC', 'LipLow', 'LipLowC', 'LipUpLever', 'LipCLever')
    def lipish(n): return key0(n) in LIPS or n in LIPS
    for f in fr:
        interlock = f['name'] == 'grid1'           # software interlock: lower lip may not rise while the upper lip is fully down
        W = {k: xf(M(f, s['part']), s['V']) for k, s in SH.items()}
        WB = {k: (W[k].min(0), W[k].max(0)) for k in SH}
        keys = list(SH)
        for i, a in enumerate(keys):
            A = SH[a]
            # plate vs plate
            for b in keys[i + 1:]:
                Bp = SH[b]
                if A['part'] == Bp['part']: continue
                if interlock and lipish(a) and lipish(b): continue
                if (WB[a][0] > WB[b][1] + 2).any() or (WB[a][1] < WB[b][0] - 2).any(): continue
                Tb = np.linalg.inv(M(f, Bp['part'])); Q = xf(Tb, W[a])
                m = ((Q > Bp['lo'] - 2).all(1) & (Q < Bp['hi'] + 2).all(1))
                for idx in np.nonzero(m)[0]:
                    h = Bp['bvh'].find_nearest(Vector(Q[idx]), CLR_PP + 0.01)
                    if h[0] is None and not False:
                        continue
                    d = h[3]
                    # inside B's slab?  (point between B's front and back sheets along B's ray: front-side normal test)
                    need = CLR_PP - d + MARGIN
                    ua = A['U'][idx % A['n']]; ub = Bp['U'][h[2] if h[2] < len(Bp['faces']) and False else 0]
                    vb = Bp['faces'][h[2]][0] % Bp['n']; ub = Bp['U'][vb]
                    ra, rb = RANK.get(key0(a), 5), RANK.get(key0(b), 5)
                    up, dn, uu, ud = (a, b, ua, ub) if ra >= rb else (b, a, ub, ua)
                    add(up, 1.5 * need, uu)      # monotone: only the upper plate rises (dips fought the skeleton)
                    wk = tuple(sorted((key0(a), key0(b)))); worst[wk] = min(worst.get(wk, 9), d)
            # plate vs skeleton
            for s_, (sb, slo, shi) in SK.items():
                if s_ == A['part'] or s_.startswith('HW_Pins_' + A['part']): continue
                if interlock and lipish(a) and lipish(s_): continue
                T = M(f, s_); Ti = np.linalg.inv(T); Q = xf(Ti, W[a])
                m = ((Q > slo - 2).all(1) & (Q < shi + 2).all(1))
                if not m.any(): continue
                for idx in np.nonzero(m)[0][::2]:
                    q = Vector(Q[idx]); h = sb.find_nearest(q, 6.0)
                    ins = False
                    if h[0] is None:
                        continue
                    d = h[3]
                    if (q - h[0]).dot(h[1]) < 0 and inside(sb, q): d = -d
                    if d >= CLR_SK: continue
                    need = CLR_SK - d + MARGIN
                    add(a, need, A['U'][idx % A['n']])
                    wk = (key0(a), s_); worst[wk] = min(worst.get(wk, 9), d)
    return viol, worst

for it in range(ITERS):
    viol, worst = solve_once()
    print('ITER', it, 'violating pairs', len(worst), 'worst', sorted(((round(v, 2), k) for k, v in worst.items()))[:12], flush=True)
    if not viol: break
    for k, L in viol.items():                                     # cluster: strongest need first, one bump per 8 mm region
        ups = sorted([v for v in L if v[0] > 0], reverse=True); dns = sorted([v for v in L if v[0] < 0])
        for group in (ups, dns):
            taken = []
            for need, az, z in group:
                if any(abs(az - a2) < RA * 0.6 and abs(z - z2) < RZ * 0.6 for a2, z2 in taken): continue
                taken.append((az, z)); amp = float(np.clip(need, -2.5, 2.5)); B = bumps.setdefault(k, [])
                near = [b for b in B if abs(b[0] - az) < RA * 0.5 and abs(b[1] - z) < RZ * 0.5 and np.sign(b[4]) == np.sign(amp)]
                if near: near[0][4] = round(near[0][4] + amp, 2)          # grow the existing bump: few, broad, smooth lifts
                else: B.append([round(az, 2), round(z, 2), RA, RZ, round(amp, 2)])
    json.dump(bumps, open(BF, 'w'), indent=0)
print('BUMPS', {k: len(v) for k, v in bumps.items()}); print('SOLVED' if not viol else 'NOT CONVERGED')
