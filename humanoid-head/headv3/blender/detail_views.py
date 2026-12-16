"""Blender -b out/gen/plates_tripo_rig.blend --python blender/detail_views.py   (then: out/mv/venv/bin/python blender/exploded_label.py detail)
Close-ups for beginners: up to 3 per assembly step -> out/print/img/detail_<step>_<k>.png + detail.json.
Only the parts being joined are shown (see-through), with the real hardware from out/fasteners.json and out/drc.json:
brass = heat-set insert in its hole, red = M3 screw pulled out along its axis, blue = dowel pin pulled out, green = servo screw."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, json, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
from common import *
SK = {o.name: o for o in bpy.data.collections['Skeleton'].objects if o.type == 'MESH' and not o.name.startswith('_')}
print_meshes(SK); detailed_servos(SK)
JAW = ['Jaw', 'Servo_lip_c', 'Servo_gum_L', 'Servo_gum_R', 'LipCArm', 'LipCRod', 'LipCLever', 'GumArm_L', 'GumArm_R']
BASE = ['Base', 'Servo_jaw', 'Servo_jaw_b', 'JawCrank', 'JawLink', 'JawCrank2', 'JawLink2']
CORE = ['Core', 'Servo_eye_pan', 'Servo_eye_tilt', 'Servo_nose', 'PanArm', 'TiltCrank', 'NoseSlider', 'NoseArm', 'NoseLink']
EYE = ['EyeFrame_L', 'Yoke_L', 'Eye_L', 'EyeCap_L', 'LidUp_L', 'LidLow_L']
FORE = [n for n in SK if n.startswith(('Forehead', 'Servo_brow', 'Brow', 'Eyebrow'))]
STEPS = [  # (key, title, parts already there, parts fitted now)
 ('01', '1 Jaw sub-assembly', [], JAW), ('02', '2 Base sub-assembly', [], BASE), ('03', '3 Jaw onto Base', BASE, JAW),
 ('04', '4a Upper lip', ['Base'], ['Servo_lip_up', 'LipUpArm', 'LipUpRod', 'LipUpLever']),
 ('05', '4b Smile and gum', ['Base', 'Jaw', 'GumArm_L'], ['Servo_smile_L', 'SmileArm_L', 'SmileDrive_L', 'SmileLink_L', 'SmileUp_L', 'SmileLow_L', 'Gum_L', 'GumUpper_L']),
 ('06', '5 Core sub-assembly', [], CORE), ('07', '6 Core onto Base', ['Base', 'NoseSlider'], ['Core', 'NoseBridge', 'NoseTip']),
 ('08', '7 Eye unit', [], EYE), ('09', '8 Lid drive', EYE, ['Servo_lid_up_L', 'LidUpArm_L', 'LidUpRod_L', 'LidLowRod_L', 'TiltRod_L']),
 ('10', '9 Eyes onto Core', ['Core', 'PanArm', 'TiltCrank'], ['EyeFrame_L', 'EyeFrame_R', 'Yoke_L', 'Yoke_R', 'TieBar']),
 ('11', '10a Forehead sub-assembly', [], FORE), ('12', '10b Forehead onto Core', ['Core'], ['Forehead']),
 ('13', '11 Cheeks', ['EyeFrame_L', 'EyeFrame_R'], ['Cheek_L', 'Cheek_R']), ('14', '12 Cortex shell', ['Core', 'Base', 'Forehead', 'EyeFrame_L', 'EyeFrame_R'], ['Cortex'])]
OUT = os.path.join(HERE, 'out')
ITEMS = []                                                        # hardware: kind, parts, target point, pull-out direction, draw data
for f in json.load(open(os.path.join(OUT, 'fasteners.json'))):
    if f['kind'] == 'M3 screw':
        a, b = Vector(f['a']), Vector(f['b']); u = (a - b).normalized(); parts = list(f['parts'])
        if len(parts) == 1:
            if not (parts == ['Base'] and abs(b.x - 35) < 2 and abs(b.z + 90) < 3): continue          # single-part screws: only the left jaw axle is shown (right is the same)
            parts = ['Base', 'Jaw']; y, z = b.y, b.z; X1 = Vector((1, 0, 0)); P_ = lambda x: Vector((x, y, z))       # hanger boss 35.4, jaw wall 43.8 .. 48.6 mm
            ITEMS.append(dict(kind='insert', parts=parts, at=P_(37.9), d=-X1, a=P_(35.4), b=P_(40.4), pull=-X1 * 16.0, note='from the inboard face'))
            ITEMS.append(dict(kind='bearing', parts=parts, at=P_(46.2), d=X1, a=P_(43.8), b=P_(48.6), pull=X1 * 16.0))
            ITEMS.append(dict(kind='axle', parts=parts, at=P_(48.6), d=X1, a=P_(36.6), b=P_(48.6), pull=X1 * 40.0)); continue
        ITEMS.append(dict(kind='screw', parts=parts, at=b, d=-u, a=b + u * 10.0, b=b)); ITEMS.append(dict(kind='insert', parts=parts, at=b + u * 7.5, d=-u, a=b + u * 5.0, b=b + u * 10.0))
    elif f['kind'] == 'servo ear screw':
        p, d = Vector(f['p']), Vector(f['d']).normalized(); ITEMS.append(dict(kind='servo screw', parts=list(f['parts']), at=p, d=d, a=p - d * 8.0, b=p, ins=bool(f.get('insert'))))
ACC = [(Vector(a_['p']), a_) for a_ in json.load(open(os.path.join(OUT, 'access.json')))] if os.path.exists(os.path.join(OUT, 'access.json')) else []   # tool room per fastener (blender/access_check.py)
def acc_note(pt):
    """' - TIGHT ...' for a fastener that a straight driver cannot simply reach (left side measured; the right is its mirror)"""
    best = min(ACC, key=lambda q: min((q[0] - pt).length, (Vector((-q[0].x, q[0].y, q[0].z)) - pt).length), default=None)
    if best is None or min((best[0] - pt).length, (Vector((-best[0].x, best[0].y, best[0].z)) - pt).length) > 3.5 or best[1]['rating'] == 'open': return ''
    return f" - {best[1]['rating'].upper()}: {best[1]['free']:.0f} mm tool room"
CUT = []                                                          # cut lengths as listed in the guide (out/pins.json: includes the washer allowance)
for g, L_ in json.load(open(os.path.join(OUT, 'pins.json'))).items():
    for e in L_:
        if e[3:] == ['washer']: continue
        m_ = (Vector(e[0]) + Vector(e[1])) / 2; CUT.append((m_, round(e[2] * 2) / 2))
        if g.endswith('_L'): CUT.append((Vector((-m_.x, m_.y, m_.z)), round(e[2] * 2) / 2))
def cut_len(mid, fallback):
    d_, L = min(((mid - m_).length, L) for m_, L in CUT); return L if d_ < 4.0 else fallback
for p in json.load(open(os.path.join(OUT, 'drc.json')))['pins']:
    a, b = Vector(p['p0']), Vector(p['p1']); ITEMS.append(dict(kind='pin', parts=list(p['parts']), at=(a + b) / 2, d=(b - a).normalized(), a=a, b=b, r=1.5 if p.get('tag') == 'p3' else 1.0,
                                                               glue=(p['glue'] or [''])[0], L=cut_len((a + b) / 2, math.ceil((b - a).length))))
COL = {'bearing': (0.45, 0.45, 0.50), 'screw': (0.85, 0.10, 0.10), 'axle': (0.85, 0.10, 0.10), 'insert': (0.95, 0.70, 0.05), 'pin': (0.10, 0.30, 0.90), 'servo screw': (0.05, 0.55, 0.25)}
PART_COL = [(0.72, 0.78, 0.88), (0.96, 0.80, 0.60), (0.74, 0.90, 0.74), (0.90, 0.76, 0.90), (0.90, 0.90, 0.66), (0.70, 0.90, 0.90)]
def rod(a, b, r, name, head=0.0):
    bm = bmesh.new(); ax = (b - a); L = ax.length; M = Matrix.Translation((a + b) / 2) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=L, matrix=M)
    if head: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=head, radius2=head, depth=3.0, matrix=Matrix.Translation(b + ax.normalized() * 1.5) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update(); REST = {}
for o in SK.values():
    m = o.matrix_world.copy(); o.animation_data_clear(); o.parent = None; o.matrix_world = m; REST[o.name] = m.copy()
render_setup(1300, 1000); sh = s.display.shading; sh.color_type = 'OBJECT'; sh.show_shadows = False; sh.show_object_outline = True; sh.show_cavity = False
s.world.color = (1, 1, 1); s.view_settings.view_transform = 'Standard'
cam = camera('det', (0, 600, 0)); cam.data.type = 'ORTHO'; img = os.path.join(OUT, 'print', 'img'); META = []; used = set()
for f in os.listdir(img):
    if f.startswith('detail_'): os.remove(os.path.join(img, f))
def uv(p): q = world_to_camera_view(s, cam, p); return [round(q.x, 4), round(1 - q.y, 4)]
for key, title, old, new in STEPS:
    allp = set(old) | set(new); newp = set(new)
    rel = [i for i, it in enumerate(ITEMS) if i not in used and set(it['parts']) <= allp and set(it['parts']) & newp]
    shots = []
    while rel and len(shots) < 3:                                 # greedy: the densest 38 mm neighbourhood first
        best = max(rel, key=lambda i: sum(1 for j in rel if (ITEMS[i]['at'] - ITEMS[j]['at']).length < 38.0))
        cl = [j for j in rel if (ITEMS[best]['at'] - ITEMS[j]['at']).length < 38.0]; shots.append(cl); rel = [j for j in rel if j not in cl]; used.update(cl)
    for k, cl in enumerate(shots, 1):
        its = [ITEMS[i] for i in cl]; names = sorted({n for it in its for n in it['parts'] if n in SK})
        for o in bpy.data.objects: o.hide_render = True
        for o in SK.values(): o.matrix_world = REST[o.name].copy()
        for j, n in enumerate(names): o = SK[n]; o.hide_render = False; o.color = PART_COL[j % len(PART_COL)] + (1,)
        bpy.context.view_layer.update()
        GAP = 34.0; shift = {}                                         # screwed joints: lift the part under the screw head off along the screw
        for it in its:
            if it['kind'] != 'screw': continue
            u_ = -it['d']; e1 = u_.orthogonal().normalized(); e2 = u_.cross(e1)
            def inside(n):                                            # how many of 4 points beside the counterbore, 2 mm under the head, are inside this part
                o = SK[n]; Mi = o.matrix_world.inverted(); k_ = 0
                for e in (e1, -e1, e2, -e2):
                    pt = Mi @ (it['b'] + u_ * 2.0 + e * 3.6); ok, q, nrm, _ = o.closest_point_on_mesh(pt); k_ += (pt - q).dot(nrm) < 0
                return k_
            cp = max([n for n in it['parts'] if n in SK], key=inside); it['clear'] = cp
            if cp not in shift: shift[cp] = it['d'] * GAP
        for n, v in shift.items(): SK[n].matrix_world.translation = REST[n].translation + v
        c = sum((it['at'] for it in its), Vector()) / len(its); scr = [it for it in its if it['kind'] in ('screw', 'servo screw', 'axle')]
        if scr:
            d0 = sum((it['d'] for it in scr), Vector()); d0 = d0.normalized() if d0.length > 0.3 else scr[0]['d']
            side = Vector((0.55, 0.75, 0.35)); side = (side - d0 * side.dot(d0)); side = side.normalized() if side.length > 0.2 else d0.orthogonal().normalized()
            dv = (d0 * (0.55 if shift else 0.9) + side).normalized(); c = c + d0 * (GAP * 0.8 if shift else 6.0)
        else:
            ax = its[0]['d']; dv = (ax * (1 if c.dot(ax) >= 0 else -1) + Vector((0.3, 0.45, 0.4))).normalized()
        cam.location = c + dv * 1500; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); tmp = []; ann = []
        ext = max([(it['at'] - c).length for it in its] + [14.0]); cam.data.ortho_scale = (ext + (62.0 if shift else 30.0)) * 2.3; bpy.context.view_layer.update()
        seen = {}
        for it in its:
            kd = it['kind']; col = COL[kd]
            if kd == 'insert':
                off = it.get('pull') or it['d'] * 13.0; o = rod(it['a'] + off, it['b'] + off, 2.3, 'ins'); lab = 'heat-set insert' + (', ' + it['note'] if it.get('note') else ' (melt in first)')
            elif kd == 'bearing': off = it['pull']; o = rod(it['a'] + off, it['b'] + off, 4.0, 'brg', head=4.9); lab = 'F693ZZ bearing, flange outside'
            elif kd == 'axle': off = it['pull']; o = rod(it['a'] + off, it['b'] + off, 1.5, 'scr', head=2.75); lab = 'M3x12 axle screw (snug only)'
            elif kd == 'screw': off = it['d'] * (GAP + 22.0); o = rod(it['a'] + off, it['b'] + off, 1.5, 'scr', head=2.75); lab = 'M3 screw through ' + it['clear'].replace('_L', '').replace('_R', '') + acc_note(it['b'])
            elif kd == 'servo screw': off = it['d'] * 16.0; o = rod(it['a'] + off, it['b'] + off, 1.0, 'ssc', head=1.9); lab = ('M3x8 screw through the servo ear into a heat-set insert (from the body side)' if it.get('ins') else 'servo screw (from the body side)') + acc_note(it['at'])
            else:
                sg = 1.0 if it['d'].dot(dv) >= 0 else -1.0; off = it['d'] * sg * (it['L'] + 22.0); o = rod(it['a'] + off, it['b'] + off, it['r'], 'pin')
                lab = f"{'3' if it['r'] > 1.2 else '2'} mm pin, {it['L']:g} mm" + (f", glue in {it['glue'].replace('_L', '').replace('_R', '')}" if it['glue'] else '')
            o.color = col + (1,); tmp.append(o)
            if lab in seen: seen[lab]['n'] += 1; seen[lab]['more'].append([uv(it['at']), uv(it['at'] + off)])
            else: seen[lab] = dict(label=lab, n=1, a=uv(it['at']), b=uv(it['at'] + off), col=col, more=[]); ann.append(seen[lab])
        for a_ in ann:
            if a_['n'] > 1: a_['label'] = f"{a_['n']} x {a_['label']}"
        f = f'detail_{key}_{k}.png'; render(cam, os.path.join(img, f))
        META.append(dict(file=f, title=f'{title}: close-up {k}', labels=True, groups=ann, parts=[[n.replace('_L', '').replace('_R', ''), PART_COL[j % len(PART_COL)]] for j, n in enumerate(names)]))
        for o in tmp: bpy.data.objects.remove(o)
json.dump(META, open(os.path.join(img, 'detail.json'), 'w')); print('DETAILS', len(META), 'hardware shown', len(used), 'of', len(ITEMS))
