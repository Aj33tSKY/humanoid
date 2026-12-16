"""Blender -b out/gen/plates_tripo_rig.blend --python blender/exploded_views.py   (then: out/mv/venv/bin/python blender/exploded_label.py)
Exploded view per assembly step -> out/print/img/explode_NN.png + explode.json (2D anchor points for the labels).
Each step: BASE parts stay put (grey); each GROUP is one colour, moved out along the way it is fitted."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from common import *
SK = {o.name: o for o in bpy.data.collections['Skeleton'].objects if o.type == 'MESH' and not o.name.startswith('_')}
print_meshes(SK); detailed_servos(SK)
PL = {o.name: o for o in bpy.data.collections['Plates'].objects if o.type == 'MESH'}
def pick(*pre): return [n for n in SK if any(n == p or n.startswith(p) for p in pre)]
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
JAWSUB = pick('Jaw', 'Servo_lip_c', 'Servo_gum', 'LipC', 'GumArm'); JAWSUB = [n for n in JAWSUB if not n.startswith(('JawCrank', 'JawLink'))]
BASESUB = pick('Base', 'Servo_jaw', 'JawCrank', 'JawLink')
LOWER = pick('Servo_lip_up', 'LipUp', 'Servo_smile', 'Smile', 'Gum_', 'GumUpper')
CORESUB = pick('Core', 'Servo_eye_pan', 'Servo_eye_tilt', 'Servo_nose', 'PanArm', 'TiltCrank', 'NoseSlider', 'NoseArm', 'NoseLink')
EYE = lambda s: [n + s for n in ('EyeFrame', 'Yoke', 'Eye', 'EyeCap', 'LidUp', 'LidLow', 'Servo_lid_up', 'LidUpArm', 'LidUpRod', 'LidLowRod', 'TiltRod')]
FORE = pick('Forehead', 'Servo_brow', 'Brow', 'Eyebrow', 'GuideRods')
# step: (title, base parts, [(label, parts, direction or None = auto, distance mm)], view direction)
STEPS = [
 ('1 Jaw sub-assembly', ['Jaw'], [('lip servo', ['Servo_lip_c'], Z, 70), ('LipCArm + LipCRod', ['LipCArm', 'LipCRod'], Y + Z * 0.5, 80), ('LipCLever', ['LipCLever'], Y - Z * 0.3, 90),
    ('gum servo L', ['Servo_gum_L'], Z + X * 0.3, 80), ('GumArm L', ['GumArm_L'], None, 80), ('gum servo R', ['Servo_gum_R'], Z - X * 0.3, 80), ('GumArm R', ['GumArm_R'], None, 80)], (0.7, 1.0, 0.6)),
 ('2 Base sub-assembly', ['Base'], [('DS3225 rear', ['Servo_jaw'], -Z - Y * 0.7, 90), ('DS3225 front', ['Servo_jaw_b'], -Z + Y * 0.7, 90), ('JawCrank', ['JawCrank'], None, 95), ('JawLink', ['JawLink'], None, 125),
    ('JawCrank2', ['JawCrank2'], None, 95), ('JawLink2', ['JawLink2'], None, 125)], (1.0, 0.7, 0.45)),
 ('3 Jaw onto Base', BASESUB, [('jaw sub-assembly', JAWSUB, -Z, 70)], (1.0, 0.7, 0.3)),
 ('4a Upper lip', ['Base'], [('lip servo', ['Servo_lip_up'], Y + Z * 0.8, 60), ('LipUpArm + LipUpRod', ['LipUpArm', 'LipUpRod'], Y + X * 0.8, 100), ('LipUpLever', ['LipUpLever'], Y - Z * 0.6, 110)], (0.7, 1.0, 0.4)),
 ('4b Smile and gum (left shown, right the same)', ['Base', 'Jaw'], [('smile servo', ['Servo_smile_L'], X, 60), ('SmileArm', ['SmileArm_L'], X, 115), ('SmileDrive', ['SmileDrive_L'], X + Z * 0.3, 165),
    ('SmileLink', ['SmileLink_L'], Y, 45), ('SmileUp', ['SmileUp_L'], Y + Z * 0.6, 80), ('SmileLow', ['SmileLow_L'], Y - Z * 0.5, 80), ('Gum', ['Gum_L'], X - Z * 0.4, 110), ('GumUpper', ['GumUpper_L'], X + Y * 0.6, 140)], (1.0, 0.8, 0.35)),
 ('5 Core sub-assembly', ['Core'], [('pan servo', ['Servo_eye_pan'], Y + Z * 0.9, 70), ('tilt servo', ['Servo_eye_tilt'], None, 45), ('nose servo', ['Servo_nose'], X + Y * 0.3, 70), ('PanArm', ['PanArm'], Y + Z * 0.9, 125),
    ('TiltCrank', ['TiltCrank'], None, 80), ('NoseSlider', ['NoseSlider'], Y - Z * 0.2, 110), ('NoseArm', ['NoseArm'], X + Y * 0.3, 115), ('NoseLink', ['NoseLink'], X + Y * 0.3, 150)], (0.8, 1.0, 0.45)),
 ('6 Core onto Base', BASESUB + JAWSUB + LOWER, [('core sub-assembly', CORESUB, Z, 90), ('NoseBridge', ['NoseBridge'], Y + Z, 150), ('NoseTip', ['NoseTip'], Y, 60)], (0.9, 1.0, 0.3)),
 ('7 Eye unit (left shown)', ['EyeFrame_L'], [('Yoke', ['Yoke_L'], Y, 45), ('Eye', ['Eye_L'], Y, 95), ('EyeCap', ['EyeCap_L'], Y, 140), ('LidUp', ['LidUp_L'], Z + Y * 0.5, 75), ('LidLow', ['LidLow_L'], -Z + Y * 0.5, 75)], (0.9, 1.0, 0.35)),
 ('8 Lid drive (left shown, from behind)', ['EyeFrame_L', 'Yoke_L', 'Eye_L', 'EyeCap_L', 'LidUp_L', 'LidLow_L'], [('lid servo', ['Servo_lid_up_L'], -Y, 50), ('two-pin horn', ['LidUpArm_L'], -X, 35),
    ('lower-lid rod', ['LidLowRod_L'], -X, 60), ('upper-lid rod', ['LidUpRod_L'], -X, 85), ('TiltRod', ['TiltRod_L'], -Z, 45)], (-1.0, -0.35, 0.4)),
 ('9 Eyes onto Core', CORESUB, [('eye module L', EYE('_L'), X, 70), ('eye module R', EYE('_R'), -X, 70), ('TieBar', ['TieBar'], Y, 80)], (0.5, 1.0, 0.45)),
 ('10a Forehead sub-assembly', ['Forehead'], [('brow servo L', ['Servo_brow_L'], None, 45), ('brow servo R', ['Servo_brow_R'], None, 45), ('centre brow servo', ['Servo_brow_c'], None, 45),
    ('guide rods', ['GuideRods'], Z, 70), ('BrowSlider L + Eyebrow', ['BrowSlider_L', 'Eyebrow_L', 'EyebrowArm_L'], Y + X * 0.5, 90), ('BrowSlider R + Eyebrow', ['BrowSlider_R', 'Eyebrow_R', 'EyebrowArm_R'], Y - X * 0.5, 90),
    ('BrowCSlider', ['BrowCSlider'], Y, 120), ('arms + links', ['BrowArm_L', 'BrowLink_L', 'BrowArm_R', 'BrowLink_R', 'BrowCArm', 'BrowCLink'], -Y, 60)], (0.6, 1.0, 0.5)),
 ('10b Forehead onto Core', CORESUB + EYE('_L') + EYE('_R') + ['TieBar'], [('forehead sub-assembly', FORE, Z, 80)], (0.8, 1.0, 0.35)),
 ('11 Cheeks', CORESUB + EYE('_L') + EYE('_R') + ['TieBar'], [('Cheek L', ['Cheek_L'], X, 60), ('Cheek R', ['Cheek_R'], -X, 60)], (0.6, 1.0, 0.35)),
 ('12 Cortex shell', [n for n in SK if n != 'Cortex'], [('Cortex', ['Cortex'], -Y, 190)], (1.0, -0.45, 0.4)),
 ('13 Face plates', list(SK), [(n, [n], 'radial', 45) for n in PL], (0.75, 1.0, 0.3))]
PAL = [(0.90, 0.35, 0.10), (0.10, 0.45, 0.80), (0.15, 0.62, 0.30), (0.75, 0.15, 0.55), (0.85, 0.65, 0.05), (0.05, 0.60, 0.65), (0.55, 0.30, 0.75), (0.80, 0.20, 0.20)]
ALL = dict(SK); ALL.update({'P:' + k: v for k, v in PL.items()})
s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update(); REST = {}
for o in list(SK.values()) + list(PL.values()):
    m = o.matrix_world.copy(); o.animation_data_clear(); o.parent = None; o.matrix_world = m; REST[o.name] = m.copy()
render_setup(1300, 1000); sh = s.display.shading; sh.color_type = 'OBJECT'; sh.show_shadows = False; sh.show_object_outline = True
s.world.color = (1, 1, 1); s.view_settings.view_transform = 'Standard'
cam = camera('exp', (0, 600, 0)); cam.data.type = 'ORTHO'; out = os.path.join(HERE, 'out', 'print', 'img'); META = []
def corners(o): return [o.matrix_world @ Vector(c) for c in o.bound_box]
def centre(objs):
    P = [p for o in objs for p in corners(o)]; return Vector([(min(p[k] for p in P) + max(p[k] for p in P)) / 2 for k in range(3)])
for i, (title, base, groups, view) in enumerate(STEPS, 1):
    for o in bpy.data.objects: o.hide_render = True
    for o in list(SK.values()) + list(PL.values()): o.matrix_world = REST[o.name].copy()
    bpy.context.view_layer.update()
    B = [SK[n] for n in base]; bc = centre(B); G = []
    for o in B: o.hide_render = False; o.color = (0.72, 0.74, 0.77, 1)
    for k, (label, names, d, dist) in enumerate(groups):
        objs = [PL[n] if d == 'radial' else SK[n] for n in names]; c0 = centre(objs)
        if d == 'radial': v = (c0 - Vector((0, -60, 0))).normalized()
        elif d is None: v = c0 - bc; a = max(range(3), key=lambda j: abs(v[j])); v = Vector([(1 if v[j] > 0 else -1) if j == a else 0 for j in range(3)])
        else: v = Vector(d).normalized()
        col = (0.90, 0.55, 0.15) if d == 'radial' else PAL[k % len(PAL)]
        for o in objs: o.hide_render = False; o.color = col + (1,); o.matrix_world.translation = REST[o.name].translation + v * dist
        G.append((label, c0, c0 + v * dist, col))
    bpy.context.view_layer.update()
    vis = [o for o in list(SK.values()) + list(PL.values()) if not o.hide_render]; P = [p for o in vis for p in corners(o)]
    dv = Vector(view).normalized(); c = Vector([(min(p[j] for p in P) + max(p[j] for p in P)) / 2 for j in range(3)])
    cam.location = c + dv * 1500; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    U = [cam.matrix_world.inverted() @ p for p in P]; w = max(abs(u.x) for u in U) * 2; h = max(abs(u.y) for u in U) * 2
    cam.data.ortho_scale = max(w, h * 1.3) * 1.22; bpy.context.view_layer.update()
    f = f'explode_{i:02d}.png'; render(cam, os.path.join(out, f))
    def uv(p): q = world_to_camera_view(s, cam, p); return [round(q.x, 4), round(1 - q.y, 4)]
    META.append(dict(file=f, title=title, labels=d != 'radial', groups=[dict(label=l, a=uv(a), b=uv(b), col=col) for l, a, b, col in G]))
json.dump(META, open(os.path.join(out, 'explode.json'), 'w')); print('EXPLODED', len(META))
