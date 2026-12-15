"""Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_anim.py : playable file -> out/gen/head_anim.blend
Skeleton keyed at every dense frame of out/blender_anim.json; each plate (and its rivets) is parented to the part that carries it. Timeline markers name the poses."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from common import *
sk = {o.name: o for o in bpy.data.collections['Skeleton'].objects if o.type == 'MESH' and not o.name.startswith('_')}
keyframe_all(sk, anim_dense()); n = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if o.name.startswith('GP_'): car = o.get('part')
    elif o.name.startswith('GR_'): p = next((q for q in bpy.data.objects if q.name.startswith('GP_') and o.name[3:].startswith(q.name[3:])), None); car = p.get('part') if p else None
    elif o.name.startswith('GX_'): car = next((k for k in sk if k.startswith('Eye') and 'Frame' not in k and ((o.name.endswith('_1') and k.endswith('_L')) or (o.name.endswith('_-1') and k.endswith('_R')))), None)
    else: continue
    if car in sk: o.parent = sk[car]; n += 1
    o.hide_viewport = False; o.hide_render = False
s = bpy.context.scene; s.render.fps = 24; s.frame_set(1)
print('ANIM parented', n, 'frames', s.frame_end, 'eye parts', [k for k in sk if 'Eye' in k or 'Lid' in k])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(bpy.data.filepath), 'head_anim.blend'))
