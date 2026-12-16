import os, json
H = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
def go(start=0, extra=False):
    g = {'__file__': os.path.join(H, 'fusion_head.py'), '__name__': 'fh'}
    exec(open(os.path.join(H, 'fusion_head.py')).read(), g); exec(open(os.path.join(H, 'sweep_run.py')).read(), g)
    if not extra:
        g['sweep_run'](g, start); res = json.load(open(os.path.join(H, 'out', 'sweep_grid.json')))
        open(os.path.join(H, 'out', 'sweep_done.txt'), 'w').write(repr({k: len(v['hits']) for k, v in res.items()})); return
    # the animation's own extreme states (ball joints, smile, eyes): the 10-pose grid does not hold them all
    want = ('grid2', 'grid3', 'grid4', 'grid6', 'grid7', 'smile_hi', 'smile_lo', 'tilt_hi', 'tilt_lo', 'angry', 'frown')
    S = [(n, s) for n, s in json.load(open(os.path.join(H, 'out', 'anim_states.json'))) if n in want]; out = {}
    for n, s in S[start:]:
        out[n] = g['sweep_bb']([s]); json.dump(out, open(os.path.join(H, 'out', 'sweep_extra.json'), 'a' if False else 'w'), indent=1)
    open(os.path.join(H, 'out', 'sweep_extra_done.txt'), 'w').write(repr({k: len(v) for k, v in out.items()}))
