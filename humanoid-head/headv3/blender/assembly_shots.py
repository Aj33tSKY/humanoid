"""Blender -b out/gen/plates_tripo_rig.blend --python blender/assembly_shots.py : one quick picture per assembly step
-> out/print/img/step_NN.png. New parts orange, servos blue, parts already fitted grey. Workbench render, a few seconds in all."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json
from mathutils import Vector
from common import *
SK = {o.name: o for o in bpy.data.collections['Skeleton'].objects if o.type == 'MESH' and not o.name.startswith('_')}
print_meshes(SK); detailed_servos(SK)
PL = [o for o in bpy.data.collections['Plates'].objects if o.type == 'MESH']
def pick(*pre): return [n for n in SK if any(n == p or n.startswith(p) for p in pre)]
F, R = (0.8, 1.0, 0.45), (-0.9, -1.0, 0.45)             # view directions: front three-quarter, rear inboard
STEPS = [  # (new parts, show earlier steps too?, view direction)
    (pick('Jaw', 'Servo_lip_c', 'Servo_gum', 'LipC', 'GumArm'), False, F),
    (pick('Base', 'Servo_jaw', 'JawCrank', 'JawLink'), False, (1.0, 0.5, 0.5)),
    ([], True, (1.0, 0.6, 0.3)),                                                         # jaw onto the base: both shown
    (pick('Servo_lip_up', 'LipUp', 'Servo_smile', 'Smile', 'Gum_', 'GumUpper'), True, F),
    (pick('Core', 'Servo_eye_pan', 'Servo_eye_tilt', 'Servo_nose', 'PanArm', 'TiltCrank', 'NoseSlider', 'NoseArm', 'NoseLink'), False, F),
    (pick('NoseBridge', 'NoseTip'), True, F),                                            # core onto the base
    (['EyeFrame_L', 'Yoke_L', 'Eye_L', 'EyeCap_L', 'LidUp_L', 'LidLow_L'], False, (0.2, 1.0, 0.3)),
    (['Servo_lid_up_L', 'LidUpArm_L', 'LidUpRod_L', 'LidLowRod_L', 'TiltRod_L'], 'eye', R),
    (pick('EyeFrame_R', 'Yoke_R', 'Eye_R', 'EyeCap_R', 'LidUp', 'LidLow', 'Servo_lid', 'TiltRod_R', 'TieBar'), True, F),
    (pick('Forehead', 'Servo_brow', 'Brow', 'Eyebrow', 'GuideRods'), True, F),
    (pick('Cheek'), True, F),
    (pick('Cortex'), True, (0.9, -1.0, 0.5)),
    ('plates', True, F)]
s = bpy.context.scene; s.frame_set(0); render_setup(900, 760); s.display.shading.color_type = 'OBJECT'; s.display.shading.show_shadows = False
s.world.color = (1, 1, 1); s.view_settings.view_transform = 'Standard'
for o in bpy.data.objects: o.hide_render = True
cam = camera('asm', (0, 600, 0)); cam.data.type = 'ORTHO'; out = os.path.join(HERE, 'out', 'print', 'img'); os.makedirs(out, exist_ok=True)
done = []; eye = []
for i, (new, keep, d) in enumerate(STEPS, 1):
    if new == 'plates': new_o = PL
    else: new_o = [SK[n] for n in new]
    if i == 3: new_o = [SK[n] for n in STEPS[0][0]]
    if i == 6: new_o = [SK[n] for n in STEPS[4][0] + new]
    if i == 9: new_o = [SK[n] for n in new] + [SK[n] for n in STEPS[6][0] + STEPS[7][0]]
    old = eye if keep == 'eye' else [o for o in done if o not in new_o] if keep else []
    if i == 7: eye = list(new_o)
    for o in bpy.data.objects: o.hide_render = True
    for o in old: o.hide_render = False; o.color = (0.62, 0.64, 0.67, 1)
    for o in new_o: o.hide_render = False; o.color = (0.15, 0.3, 0.75, 1) if o.name.startswith('Servo') else (0.35, 0.35, 0.38, 1) if o.name.startswith('GuideRods') else (0.95, 0.5, 0.1, 1)
    vis = old + new_o; focus = new_o if not old or keep == 'eye' else vis
    P = [o.matrix_world @ Vector(c) for o in (vis if keep == 'eye' else focus) for c in o.bound_box]
    lo = Vector([min(p[k] for p in P) for k in range(3)]); hi = Vector([max(p[k] for p in P) for k in range(3)]); c = (lo + hi) / 2
    dv = Vector(d).normalized(); cam.location = c + dv * 900; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = (hi - lo).length * 1.05
    render(cam, os.path.join(out, f'step_{i:02d}.png'))
    done += [o for o in new_o if o not in done]
print('SHOTS', len(STEPS), 'parts used', len(done), 'of', len(SK) + len(PL), 'missing', sorted(set(SK) - {o.name for o in done}))
