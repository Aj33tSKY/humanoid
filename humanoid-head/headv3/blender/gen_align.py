"""Blender -b --factory-startup --python blender/gen_align.py
Import the generated reference head, find the eyeballs (sphere fits), scale/rotate/translate into the rig frame
(mm, x lateral, y forward, z up, eye centres at (+-44.9, 0, 0)), decimate, save out/gen/gen_aligned.blend + .ply, render overlays."""
import bpy, os, math, sys, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'gen'); EXH = 44.9
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'reference_material', 'gen', 'head_gen.glb'))
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
n = len(o.data.vertices); V = np.empty(n * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
def sphere(c0, r0=0.077):
    c = np.array(c0, float); r = r0
    for it in range(12):
        d = np.linalg.norm(V - c, axis=1); P = V[(np.abs(d - r) < max(0.035 * 0.75 ** it, 0.006)) & (V[:, 1] < c[1] + 0.02)]     # front hemisphere band
        A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); s = np.linalg.lstsq(A, b, rcond=None)[0]; c = s[:3]; r = math.sqrt(s[3] + c @ c)
    d = np.linalg.norm(P - c, axis=1); return c, r, len(P), float(np.std(d))
def eye(x, z):
    front = V[(np.abs(V[:, 0] - x) < 0.02) & (np.abs(V[:, 2] - z) < 0.02)][:, 1].min()       # frontmost surface at the eye = eyeball/lid apex
    return sphere((x, front + 0.077, z))
E = [eye(-0.269, 0.227), eye(0.144, 0.227)]
for c, r, k, sd in E: print('EYE', np.round(c, 4), 'r', round(r, 4), 'pts', k, 'sd', round(sd, 4))
cA, cB = E[0][0], E[1][0]; s = 2 * EXH / np.linalg.norm(cB - cA); mid = (cA + cB) / 2
ax = (cB - cA) / np.linalg.norm(cB - cA)                      # gen +X side eye minus -X side eye
# rig frame: gen forward is -Y.  x_rig = -ax (180 deg about z), z_rig = up made orthogonal, y_rig = z x x ... keep right-handed
xr = -ax; zr = np.array([0, 0, 1.0]); zr = zr - xr * (zr @ xr); zr /= np.linalg.norm(zr); yr = np.cross(zr, xr)
R = np.array([xr, yr, zr]); print('SCALE mm/unit', round(s, 2), 'eye r mm', round(E[0][1] * s, 1), round(E[1][1] * s, 1), 'fwd check (should be ~ -1 on gen Y):', np.round(yr, 3))
M = Matrix.Identity(4); M3 = (R * s); 
for i in range(3):
    for j in range(3): M[i][j] = M3[i, j]
t = -M3 @ mid; M[0][3], M[1][3], M[2][3] = t
o.matrix_world = M; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
m = o.modifiers.new('d', 'DECIMATE'); m.ratio = 0.12; bpy.ops.object.modifier_apply(modifier='d'); o.name = 'GenHead'
V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
print('ALIGNED verts', len(V), 'bbox', np.round(V.min(0), 1), np.round(V.max(0), 1))
json.dump(dict(scale=s, eye_r=[E[0][1] * s, E[1][1] * s]), open(os.path.join(OUT, 'gen_align.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'gen_aligned.blend'))
bpy.ops.wm.ply_export(filepath=os.path.join(OUT, 'gen_aligned.ply'), export_selected_objects=True)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.82, 0.82, 0.8)
sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sc.render.resolution_x = sc.render.resolution_y = 1200
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.75, 0.77, 0.8)
def ortho(name, yaw, pitch=0.0):
    cam = bpy.data.cameras.new(name); cam.type = 'ORTHO'; cam.ortho_scale = 300; c = bpy.data.objects.new(name, cam); sc.collection.objects.link(c)
    a, p = math.radians(yaw), math.radians(pitch); tgt = Vector((0, 0, -30)); d = Vector((math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)))
    c.location = tgt + d * 600; c.rotation_euler = (tgt - c.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = 3000
    sc.camera = c; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
ortho('al_front', 0); ortho('al_yaw15', 15); ortho('al_yaw40', 40); ortho('al_side', 90); ortho('al_yawm40', -40)
