"""Blender -b out/gen/plates_tripo_rig.blend --python blender/pose_view.py -- pose Name1,Name2,... [out.png] : the named skeleton parts / plates (prefix match) in one pose, 3 views"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, colorsys
from mathutils import Matrix, Vector
from common import *
a = [x for x in sys.argv[sys.argv.index('--') + 1:] if x != '--at' and x.count(',') != 3 or not x.replace(',', '').replace('.', '').replace('-', '').isdigit()]; a = [x for x in a if x != '--at']; pose, names = a[0], a[1].split(','); dst = a[2] if len(a) > 2 else os.path.join(os.path.dirname(bpy.data.filepath), 'pose.png')
f = [f for f in anim() if f['name'] == pose][0]; render_setup(900, 900); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_object_outline = True
lo, hi, i = Vector((9e9,) * 3), Vector((-9e9,) * 3), 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    nm = o.name[3:] if o.name.startswith('GP_') else o.name; show = any(nm.startswith(n) for n in names) and not nm.endswith('_R'); o.hide_render = not show
    if not show: continue
    part = o.get('part', o.name); M = Matrix(f['M'][part]) if part in f['M'] else Matrix.Identity(4); o.matrix_world = M
    i += 1; o.color = (*colorsys.hsv_to_rgb((i * 0.31) % 1, 0.5 if o.name.startswith('GP_') else 0.8, 0.9), 1); print('VIEW', o.name, [round(c, 2) for c in o.color[:3]])
    for j_ in range(0, len(o.data.vertices), 7): w = M @ o.data.vertices[j_].co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
c = (lo + hi) / 2; r = (hi - lo).length; ims = []
if '--at' in sys.argv: q_ = [float(x) for x in sys.argv[sys.argv.index('--at') + 1].split(',')]; c = Vector(q_[:3]); r = q_[3]
for k, d in enumerate(((0.3, 1, 0.2), (1, 0.15, 0.1), (-0.6, -1, 0.3))):
    p = dst.replace('.png', f'_{k}.png'); render(camera(f'c{k}', tuple(c + Vector(d).normalized() * r * 3), target=tuple(c), lens=85), p, 1); ims.append(p)
os.system('ffmpeg -v error -y ' + ' '.join('-i ' + p for p in ims) + f' -filter_complex hstack=3 {dst}')
