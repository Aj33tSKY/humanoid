"""Fusion builder. Run INSIDE Fusion via the MCP script tool, e.g.:
    exec(open('/Users/ajeet/Desktop/humanoid/humanoid-head/headv2/fusion_build.py').read())
    def run(_context): build_batch('/…/_gen_b1')
Each part = one component, built flat on XY (layers offset in Z), then moved to its assembled position.
Lengths: spec is mm, Fusion API is cm."""
import adsk.core, adsk.fusion, json, re, math, os, time

def load_specs(path):
    text = open(path).read()
    return {m.group(1): json.loads(m.group(2)) for m in re.finditer(r'const SPEC_(\w+) = (\{.*?\n\] \});', text, re.S)}

class PartTimeout(Exception): pass

def _pip(pt, poly):
    x, y = pt; inside = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: inside = not inside
    return inside

def _area_centroid(poly):
    a = cx = cy = 0.0; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]; w = x1 * y2 - x2 * y1
        a += w; cx += (x1 + x2) * w; cy += (y1 + y2) * w
    a *= 0.5
    return abs(a), (cx / (6 * a), cy / (6 * a))

def hole_loops(loops):
    """Loops nested at odd depth are holes. Returns [(area_mm2, (cx,cy)_mm)]."""
    out = []
    for i, A in enumerate(loops):
        depth = sum(1 for j, B in enumerate(loops) if j != i and _pip(A[0], B))
        if depth % 2 == 1: out.append(_area_centroid(A))
    return out

def build_part(design, key, spec, ref=None, mode='join', limit_s=30):
    t_start = time.time()
    root = design.rootComponent
    O = adsk.core.Point3D.create(*[v / 10.0 for v in spec['o']])
    N = adsk.core.Vector3D.create(*spec['n']); N.normalize()
    X = adsk.core.Vector3D.create(*spec['x']); d = X.dotProduct(N)
    X.x -= d * N.x; X.y -= d * N.y; X.z -= d * N.z; X.normalize()
    Y = N.crossProduct(X)
    m = adsk.core.Matrix3D.create(); m.setWithCoordinateSystem(O, X, Y, N)
    occ = root.occurrences.addNewComponent(m)  # placed at creation: transform2 set later is NOT kept in parametric timeline
    comp = occ.component; comp.name = key
    for li, L in enumerate(spec['layers']):
        L = dict(L); L['loops'] = [lp for lp in L['loops'] if _area_centroid(lp)[0] >= 0.05]   # drop sliver loops
        if not L['loops'] and not L['circles']: continue                                     # empty layer
        if time.time() - t_start > limit_s:
            occ.deleteMe(); raise PartTimeout('%s: %.0fs at layer %d/%d' % (key, time.time() - t_start, li, len(spec['layers'])))
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.isComputeDeferred = True   # big speedup: no profile recompute per added curve
        for lp in L['loops']:
            n = len(lp)
            for j in range(n):
                a = lp[j]; b = lp[(j + 1) % n]
                sk.sketchCurves.sketchLines.addByTwoPoints(
                    adsk.core.Point3D.create(a[0] / 10.0, a[1] / 10.0, 0),
                    adsk.core.Point3D.create(b[0] / 10.0, b[1] / 10.0, 0))
        for cx, cy, r in L['circles']:
            sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx / 10.0, cy / 10.0, 0), r / 10.0)
        sk.isComputeDeferred = False
        HOLES = hole_loops(L['loops'])
        objs = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            ap = p.areaProperties(adsk.fusion.CalculationAccuracy.MediumCalculationAccuracy); hole = False
            for cx, cy, r in L['circles']:
                if (abs(ap.centroid.x - cx / 10.0) < 0.003 and abs(ap.centroid.y - cy / 10.0) < 0.003
                        and 0.8 * math.pi * (r / 10.0) ** 2 < ap.area < 1.25 * math.pi * (r / 10.0) ** 2):
                    hole = True
            for harea, (hx, hy) in HOLES:
                a_mm2 = ap.area * 100.0
                if abs(ap.centroid.x - hx / 10.0) < 0.003 and abs(ap.centroid.y - hy / 10.0) < 0.003 and abs(a_mm2 - harea) < 0.08 * harea + 0.05:
                    hole = True
            if not hole: objs.add(p)
        if objs.count == 0: continue
        op = adsk.fusion.FeatureOperations.JoinFeatureOperation if (li and mode == 'join') else adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        ein = comp.features.extrudeFeatures.createInput(objs, op)
        if L['z0'] > 1e-6:
            ein.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(L['z0'] / 10.0))
        ein.setDistanceExtent(False, adsk.core.ValueInput.createByReal(L['t'] / 10.0))
        comp.features.extrudeFeatures.add(ein)
    if mode == 'combine' and comp.bRepBodies.count > 1:
        tools = adsk.core.ObjectCollection.create()
        for i in range(1, comp.bRepBodies.count): tools.add(comp.bRepBodies.item(i))
        cin = comp.features.combineFeatures.createInput(comp.bRepBodies.item(0), tools)
        cin.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
        comp.features.combineFeatures.add(cin)
    rep = measure(occ, key)
    if ref and key in ref:
        r = ref[key]
        rep['vol_err_%'] = round((rep['vol_cm3'] - r['vol_cm3']) / r['vol_cm3'] * 100, 2)
        rep['ext_err_mm'] = round(max(abs(a - c) for a, c in zip(rep['ext_mm'], r['ext_mm'])), 2)
        rep['centre_err_mm'] = round(max(abs(a - c) for a, c in zip(rep['centre_mm'], r['centre_mm'])), 2)
    return rep

def measure(occ, key):
    xs = []; ys = []; zs = []; vol = 0.0; faces = 0; nb = 0; solid = True
    for b in occ.bRepBodies:
        nb += 1; vol += b.volume; faces += b.faces.count; solid = solid and b.isSolid
        calc = b.meshManager.createMeshCalculator(); calc.setQuality(adsk.fusion.TriangleMeshQualityOptions.LowQualityTriangleMesh)
        mesh = calc.calculate(); pts = mesh.nodeCoordinatesAsFloat
        xs += pts[0::3]; ys += pts[1::3]; zs += pts[2::3]
    lo = [min(xs), min(ys), min(zs)]; hi = [max(xs), max(ys), max(zs)]
    ext = sorted(round((h - l) * 10, 1) for h, l in zip(hi, lo))
    ctr = [round((h + l) * 5, 1) for h, l in zip(hi, lo)]
    return {'key': key, 'bodies': nb, 'solid': solid, 'faces': faces, 'vol_cm3': round(vol, 4), 'ext_mm': ext, 'centre_mm': ctr}

OUT_DIR = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv2/fusion_out'

def checkpoint(design, name='head_v2_checkpoint.f3d'):
    os.makedirs(OUT_DIR, exist_ok=True)
    em = design.exportManager
    tmp = os.path.join(OUT_DIR, 'tmp_' + name)
    em.execute(em.createFusionArchiveExportOptions(tmp))
    os.replace(tmp, os.path.join(OUT_DIR, name))   # atomic: never leaves a half-written file

def log_line(rep):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, 'progress.jsonl'), 'a') as f:
        f.write(json.dumps(rep) + '\n')

def build_batch(gen_dir, limit=10**9, budget_s=60, only=None, max_layers=19, max_pts=1000, skip=('EyeCorePivotHolder',), mode='join', limit_s=30, ckpt_each=True):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    specs = load_specs(os.path.join(gen_dir, 'specs.fs.txt'))
    ref = json.load(open(os.path.join(gen_dir, 'ref.json')))
    existing = {o.component.name for o in design.rootComponent.occurrences}
    out = []; t0 = time.time()
    for key, spec in specs.items():
        if key in existing: continue
        if len(out) >= limit or time.time() - t0 > budget_s: break
        if only and key not in only: continue
        if key in skip: continue
        npts = sum(len(l) for L in spec['layers'] for l in L['loops'])
        if len(spec['layers']) > max_layers or npts > max_pts: r = {'key': key, 'skipped': 'heavy: layers=%d pts=%d' % (len(spec['layers']), npts)}; out.append(r); log_line(r); continue
        t1 = time.time()
        try: r = build_part(design, key, spec, ref, mode, limit_s)
        except PartTimeout as e: r = {'key': key, 'skipped': 'timeout ' + str(e)}; out.append(r); log_line(r); continue
        except Exception as e:
            for o in list(design.rootComponent.occurrences):
                if o.component.name == key: o.deleteMe()
            r = {'key': key, 'skipped': 'ERROR ' + str(e)[:300]}; out.append(r); log_line(r); continue
        r['secs'] = round(time.time() - t1, 1); out.append(r); log_line(r)
        if ckpt_each: checkpoint(design)   # save after every part (unless disabled for heavy parts)
    checkpoint(design)
    return out

def verify_all(gen_dir):
    app = adsk.core.Application.get(); design = adsk.fusion.Design.cast(app.activeProduct)
    ref = json.load(open(os.path.join(gen_dir, 'ref.json'))); out = []
    for occ in design.rootComponent.occurrences:
        rep = measure(occ, occ.component.name); r = ref.get(rep['key'])
        if r:
            rep['vol_err_%'] = round((rep['vol_cm3'] - r['vol_cm3']) / r['vol_cm3'] * 100, 2)
            rep['ext_err_mm'] = round(max(abs(a - c) for a, c in zip(rep['ext_mm'], r['ext_mm'])), 2)
            rep['centre_err_mm'] = round(max(abs(a - c) for a, c in zip(rep['centre_mm'], r['centre_mm'])), 2)
        out.append(rep)
    return out

def build_group(gen_dir, names, out_name, mode='stack', limit_s=300, max_pts=9000):
    """Build `names` in a FRESH empty design (fast: small document), save to fusion_out/parts/<out_name>.f3d, close it.
    Parts are already placed in assembly position (spec frame), so groups can be inserted into an assembly as-is."""
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    specs = load_specs(os.path.join(gen_dir, 'specs.fs.txt')); ref = json.load(open(os.path.join(gen_dir, 'ref.json')))
    res = []
    for key in names:
        t1 = time.time()
        try:
            r = build_part(design, key, specs[key], ref, mode, limit_s)
        except PartTimeout as e:
            r = {'key': key, 'skipped': 'timeout ' + str(e)}
        except Exception as e:
            for o in list(design.rootComponent.occurrences):
                if o.component.name == key: o.deleteMe()
            r = {'key': key, 'skipped': 'ERROR ' + str(e)[:300]}
        r['secs'] = round(time.time() - t1, 1); r['group'] = out_name; res.append(r); log_line(r)
        os.makedirs(os.path.join(OUT_DIR, 'parts'), exist_ok=True)
        em = design.exportManager; tmp = os.path.join(OUT_DIR, 'parts', 'tmp_' + out_name + '.f3d')
        em.execute(em.createFusionArchiveExportOptions(tmp))            # save after every part
        os.replace(tmp, os.path.join(OUT_DIR, 'parts', out_name + '.f3d'))
    doc.close(False)   # scratch doc only; contents are saved on disk
    return res
