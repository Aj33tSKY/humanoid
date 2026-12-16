import adsk.core, adsk.fusion, os, json, glob
H = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
def go(msg, start=0):
    app = adsk.core.Application.get(); doc = app.activeDocument
    assert doc.name.startswith('HeadV4_skeleton'), doc.name
    des = adsk.fusion.Design.cast(app.activeProduct); root = des.rootComponent; em = des.exportManager
    d = os.path.join(H, 'out', 'print', 'skeleton'); have = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(d, '*.stl'))}; n = 0; split = []
    mk = os.path.join(H, 'out', 'fexport_done.txt')
    if os.path.exists(mk): os.remove(mk)
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i); c = o.component; nm = c.name
        if nm not in have: continue
        nb = c.bRepBodies.count; lumps = sum(c.bRepBodies.item(j).lumps.count for j in range(nb))
        if nm != 'GuideRods' and (nb != 1 or lumps != 1): split.append((nm, nb, lumps))
        if i < start: continue
        was = o.isLightBulbOn; o.isLightBulbOn = True
        em.execute(em.createSTLExportOptions(o, os.path.join(d, nm + '.stl'))); o.isLightBulbOn = was; n += 1
    out = dict(doc=doc.name, restl=n, stl=len(have), split=split)
    out['f3d'] = em.execute(em.createFusionArchiveExportOptions(os.path.join(H, 'out', 'print', 'HeadV4_skeleton.f3d')))
    out['saved'] = doc.save(msg)
    json.dump(out, open(os.path.join(H, 'out', 'print', 'fusion_export.json'), 'w')); open(mk, 'w').write(repr(out)); return out
