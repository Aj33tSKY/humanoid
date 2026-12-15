"""Reliable full build: one part per call, crash-safe log, cloud checkpoints.
In Fusion:  g = {}; exec(fusion_head.py, g); exec(polish_all.py, g)
    g['new_doc'](g)                 use the empty active design (or make one), direct modelling
    g['queue'](g)                   ordered part names still to build
    g['build_next'](g, n=1)         build the next n parts (both sides); logs to out/build_log.json
    g['rebuild_changed'](g)         incremental: only parts whose recipe fingerprint changed (+ delete removed parts)
    POLISH = False: no fillets while iterating; g['rebuild_unpolished'](g) polishes everything for the final print build
    g['checkpoint'](g, 'label')     save the document to the active Fusion project
A part marked '_current' in the log without a result crashed Fusion last time: it is rebuilt in safe mode."""
import json, os, time, traceback
import adsk.core, adsk.fusion

def _log_path(g): return os.path.join(g['HERE'], 'out', 'build_log.json')
def _load(g):
    f = _log_path(g); return json.load(open(f)) if os.path.exists(f) else {}
def _save(g, d): json.dump(d, open(_log_path(g), 'w'), indent=1)

SAVE_PROJECT, SAVE_NAME = 'Default Project', 'HeadV4_skeleton'
ORDER = ('jaw', 'core', 'servos', 'eyes', 'lids', 'face', 'cortex')

def order(g):
    """all rig parts in build order: structure, servos, eyes, lids, face (incl. bought smile-drive hardware), cortex"""
    st = g['stage_lists'](); names = [p['name'] for L in st for p in L]
    extra = [p['name'] for p in g['RIG'].parts() if p['name'] not in names]       # e.g. HW_* smile drive
    return names[:-len(st[-1])] + extra + names[-len(st[-1]):]

def new_doc(g):
    app = adsk.core.Application.get(); des = adsk.fusion.Design.cast(app.activeProduct)
    if des is None or des.rootComponent.occurrences.count or des.rootComponent.bRepBodies.count:
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        des = adsk.fusion.Design.cast(app.activeProduct)
    des.designType = adsk.fusion.DesignTypes.DirectDesignType          # python is the history
    if os.path.exists(_log_path(g)): os.remove(_log_path(g))
    return app.activeDocument.name

def queue(g):
    d = _load(g); return [n for n in order(g) if n not in d.get('_built', [])]

POLISH_ON = False          # iterating: plain solids + fit cuts, no fillets / edge breaks. Final print build: set True and rebuild_unpolished()

def _r(x):
    if isinstance(x, float): return round(x, 3)
    if isinstance(x, (list, tuple)): return [_r(v) for v in x]
    if isinstance(x, dict): return {k: _r(x[k]) for k in sorted(x)}
    return x
def fingerprint(g, p):
    """hash of the part's full recipe (every variant's ops + colour): changes iff rig.py would build it differently"""
    import hashlib
    return hashlib.sha1(json.dumps(_r([[v, ops] for v, ops in g['_part_variants'](p)] + [p.get('color')]), default=str).encode()).hexdigest()[:16]

def changed(g):
    """parts to rebuild: never built, recipe changed since its build, or gone from the rig (to delete)"""
    d = _load(g); fp = d.get('_fp', {}); parts = {p['name']: p for p in g['RIG'].parts()}
    todo = [n for n in order(g) if n not in fp or fp[n][0] != fingerprint(g, parts[n])]
    gone = [n for n in fp if n not in parts]
    return todo, gone

def stamp_built(g):
    """one-off backfill: fingerprint parts already built from the CURRENT rig.py (only valid if rig.py is unchanged since)"""
    d = _load(g); d.setdefault('_fp', {}); parts = {p['name']: p for p in g['RIG'].parts()}
    for n in d.get('_built', []):
        if n in parts and n not in d['_fp']: d['_fp'][n] = [fingerprint(g, parts[n]), d.get(n + '#pol', True)]
    _save(g, d); return len(d['_fp'])

def rebuild_changed(g, budget=240):
    """incremental update: rebuild only changed parts (time-boxed; call again until it returns remaining 0)"""
    todo, gone = changed(g); t0 = time.time(); out = []
    if gone:
        root = g['_design']().rootComponent; d = _load(g)
        for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
            if any(o.component.name == n or o.component.name.startswith(n + '_') for n in gone): o.deleteMe()
        for n in gone: d['_fp'].pop(n, None)
        _save(g, d)
    for n in todo:
        if time.time() - t0 > budget: break
        try: out += build_next(g, names=[n])
        except Exception as ex:                       # never let one part raise: Fusion would roll back the whole call
            d = _load(g); d.setdefault('_failed', {})[n] = traceback.format_exc()[-600:]; d['_current'] = None; _save(g, d)
            root = g['_design']().rootComponent; p = next(p for p in g['RIG'].parts() if p['name'] == n)
            vn = {v for v, _ in g['_part_variants'](p)}
            for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
                if o.component.name in vn: o.deleteMe()
            out.append((n, 'FAILED'))
    return out, len(changed(g)[0])

def rebuild_unpolished(g, budget=240):
    """final print build: polish every part that was built plain"""
    d = _load(g); todo = [n for n, (h, pol) in d.get('_fp', {}).items() if not pol]; t0 = time.time(); out = []
    for n in todo:
        if time.time() - t0 > budget: break
        out += build_next(g, names=[n], polish=True)
    return out, len(todo) - len(out)

def build_next(g, n=1, names=None, polish=None):
    pol = POLISH_ON if polish is None else polish
    d = _load(g); d.setdefault('_built', []); d.setdefault('_fp', {}); out = []
    todo = list(names) if names else queue(g)[:n]
    for nm in todo:
        safe = d.get('_current') == nm                                  # it crashed Fusion last time
        d['_current'] = nm; _save(g, d)
        t = time.time(); p = next(p for p in g['RIG'].parts() if p['name'] == nm)
        des = g['_design'](); root = des.rootComponent
        vs = g['_part_variants'](p); vnames = {v for v, _ in vs}
        for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
            if o.component.name in vnames: o.deleteMe()
        for v, ops in vs:
            comp = g['build_part'](root, v, ops, polish=pol, safe=safe); g['_paint'](des, comp, p['color'])
            d[v] = dict(g['POLISH_LOG'].get(v, {}), bodies_final=comp.bRepBodies.count, safe=safe)
            adsk.doEvents()
        d[nm + '#s'] = round(time.time() - t, 1); d['_current'] = None
        if nm not in d['_built']: d['_built'].append(nm)
        d['_fp'][nm] = [fingerprint(g, p), pol]; d[nm + '#pol'] = pol
        _save(g, d); out.append((nm, d[nm + '#s']))
    return out

def checkpoint(g, label):
    app = adsk.core.Application.get(); doc = app.activeDocument
    if doc.dataFile is None:                       # first save: its own design, never over the user's HeadV3 / HeadV31
        prj = next(p for p in app.data.dataProjects if p.name == SAVE_PROJECT)
        ok = doc.saveAs(SAVE_NAME, prj.rootFolder, label, '')
    else:
        ok = doc.save(label)
    return ok, doc.name
