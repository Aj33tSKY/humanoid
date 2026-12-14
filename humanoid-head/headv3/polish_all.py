"""Reliable full build: one part per call, crash-safe log, cloud checkpoints.
In Fusion:  g = {}; exec(fusion_head.py, g); exec(polish_all.py, g)
    g['new_doc'](g)                 use the empty active design (or make one), direct modelling
    g['queue'](g)                   ordered part names still to build
    g['build_next'](g, n=1)         build the next n parts (both sides), polished; logs to out/build_log.json
    g['checkpoint'](g, 'label')     save the document to the active Fusion project
A part marked '_current' in the log without a result crashed Fusion last time: it is rebuilt in safe mode."""
import json, os, time, traceback
import adsk.core, adsk.fusion

def _log_path(g): return os.path.join(g['HERE'], 'out', 'build_log.json')
def _load(g):
    f = _log_path(g); return json.load(open(f)) if os.path.exists(f) else {}
def _save(g, d): json.dump(d, open(_log_path(g), 'w'), indent=1)

SAVE_PROJECT, SAVE_NAME = 'Default Project', 'HeadV3_polished'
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

def build_next(g, n=1, names=None):
    d = _load(g); d.setdefault('_built', []); out = []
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
            comp = g['build_part'](root, v, ops, safe=safe); g['_paint'](des, comp, p['color'])
            d[v] = dict(g['POLISH_LOG'].get(v, {}), bodies_final=comp.bRepBodies.count, safe=safe)
            adsk.doEvents()
        d[nm + '#s'] = round(time.time() - t, 1); d['_current'] = None
        if nm not in d['_built']: d['_built'].append(nm)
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
