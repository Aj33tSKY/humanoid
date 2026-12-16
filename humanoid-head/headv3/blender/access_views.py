"""Blender -b out/gen/plates_tripo_rig.blend --python blender/access_views.py   (after blender/access_check.py; then: exploded_label.py accessv)
One see-through picture per group of fasteners that are NOT open to a straight driver (out/access.json): the parts of the joint (blue / tan),
whatever stops the tool (red), the screw position (dark dot) and the free tool room as an orange bar ending in a red disc at the obstacle.
-> out/print/img/access_NN.png + accessv.json (labels)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
from common import *
SK = {o.name: o for o in bpy.data.collections['Skeleton'].objects if o.type == 'MESH' and not o.name.startswith('_')}
print_meshes(SK); detailed_servos(SK)
A = [a for a in json.load(open(os.path.join(HERE, 'out', 'access.json'))) if a['rating'] != 'open']; G = {}
for a in A: G.setdefault((a['kind'], tuple(a['parts']), a['rating'], tuple(a['blocked_by'])), []).append(a)
def rod(a, b, r, col):
    bm = bmesh.new(); ax = b - a; M = Matrix.Translation((a + b) / 2) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=ax.length, matrix=M)
    me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); o.color = col + (1,); o.show_in_front = True; return o
s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
render_setup(1300, 1000); sh = s.display.shading; sh.color_type = 'OBJECT'; sh.show_shadows = False; sh.show_object_outline = True; sh.show_cavity = False; sh.show_xray = True; sh.xray_alpha = 0.62
s.world.color = (1, 1, 1); s.view_settings.view_transform = 'Standard'
cam = camera('acc', (0, 600, 0)); cam.data.type = 'ORTHO'; img = os.path.join(HERE, 'out', 'print', 'img'); META = []
for f in os.listdir(img):
    if f.startswith('access_'): os.remove(os.path.join(img, f))
def uv(p): q = world_to_camera_view(s, cam, p); return [round(q.x, 4), round(1 - q.y, 4)]
NAME = {'M3 screw': 'M3 screw', 'servo ear screw': 'servo ear screw', 'horn screw': 'horn screw', 'pin': 'pin'}
for k, ((kind, parts, rating, by), its) in enumerate(sorted(G.items(), key=lambda g: min(a['free'] for a in g[1])), 1):
    for o in bpy.data.objects: o.hide_render = True
    names = [n for n in parts if n in SK]; blk = [n for n in by if n in SK and n not in names]; key = []
    for j, n in enumerate(names): SK[n].hide_render = False; c = [(0.60, 0.72, 0.90), (0.95, 0.82, 0.62), (0.72, 0.88, 0.72)][j % 3]; SK[n].color = c + (1,); key.append([n.replace('_L', ''), c])
    for n in blk: SK[n].hide_render = False; SK[n].color = (0.92, 0.45, 0.42, 1); key.append([n.replace('_L', '') + ' (in the way)', (0.92, 0.45, 0.42)])
    tmp = []; ann = []; P = []
    for a in its:
        p, d = Vector(a['p']), Vector(a['d']); e = p + d * a['free']; P += [p, e]
        tmp += [rod(p, e, 1.6, (0.95, 0.55, 0.05)), rod(e, e + d * 0.8, 4.5, (0.85, 0.05, 0.05)), rod(p - d * 2.5, p, 2.75, (0.25, 0.05, 0.05))]
        lab = f"{a['free']:.0f} mm of tool room, then {', '.join(x.replace('_L', '') for x in a['blocked_by']) or 'open'}"
        if ann and ann[-1]['label'] == lab: ann[-1]['more'].append((p, e)); ann[-1]['n'] += 1
        else: ann.append(dict(label=lab, a=None, b=None, col=(0.95, 0.45, 0.0), more=[], n=1, pe=(p, e)))
    d0 = Vector(its[0]['d']); side = Vector((0.5, 0.8, 0.45)); side = side - d0 * side.dot(d0); side = side.normalized() if side.length > 0.25 else d0.orthogonal().normalized()
    dv = (side + d0 * 0.35).normalized(); c = sum(P, Vector()) / len(P); ext = max((q - c).length for q in P)
    cam.location = c + dv * 1500; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = max(ext * 2 + 120.0, 170.0); bpy.context.view_layer.update()
    for g in ann:
        p, e = g.pop('pe'); g['a'], g['b'] = uv(p), uv(e); g['more'] = [[uv(p2), uv(e2)] for p2, e2 in g['more']]
        if g['n'] > 1: g['label'] = f"{g['n']} x: " + g['label']
        del g['n']
    f = f'access_{k:02d}.png'; render(cam, os.path.join(img, f))
    META.append(dict(file=f, title=f"{rating.upper()}: {NAME[kind]} at {' + '.join(n.replace('_L', '') for n in parts)}", labels=True, groups=ann, parts=key))
    for o in tmp: bpy.data.objects.remove(o)
json.dump(META, open(os.path.join(img, 'accessv.json'), 'w')); print('ACCESS VIEWS', len(META))
