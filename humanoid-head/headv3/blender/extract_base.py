"""Blender -b <bundle.blend> --disable-autoexec --python blender/extract_base.py -- <out_dir>
Pulls the CC0 realistic animation head (multires level 2 baked) + sclera centres -> base_head.ply + base_head.json (metres, Blender -Y forward)."""
import bpy, sys, json, os
out = sys.argv[sys.argv.index('--') + 1]
dg = bpy.context.evaluated_depsgraph_get(); info = {}
for name in ('GEO-head_animation_realistic', 'GEO-head_sculpting_realistic'):
    o = bpy.data.objects[name]
    for m in o.modifiers:
        if m.type == 'MULTIRES': m.levels = 2; print('MR', name, m.total_levels)
    dg.update(); e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e)
    me.transform(o.matrix_world)
    tmp = bpy.data.objects.new(name + '_x', me); bpy.context.scene.collection.objects.link(tmp)
    for s in bpy.context.selected_objects: s.select_set(False)
    tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
    tag = 'anim' if 'animation' in name else 'sculpt'
    bpy.ops.wm.ply_export(filepath=os.path.join(out, f'base_head_{tag}.ply'), export_selected_objects=True, apply_modifiers=False, export_normals=False, export_uv=False, export_colors='NONE')
    eyes = {}
    for side in 'LR':
        s = bpy.data.objects[f'{name}.sclera.{side}']
        c = sum((s.matrix_world @ v.co for v in s.data.vertices), __import__('mathutils').Vector()) / len(s.data.vertices)
        eyes[side] = list(c); eyes[side + '_r'] = s.dimensions.x / 2
    info[tag] = dict(verts=len(me.vertices), faces=len(me.polygons), eyes=eyes)
json.dump(info, open(os.path.join(out, 'base_head.json'), 'w'), indent=1); print('INFO', info)
