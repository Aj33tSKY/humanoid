"""Blender -b --factory-startup --python blender/gen_probe.py -- name rotz_deg : raw-unit front depth map (forward -> +Y after rotz) -> out/gen/probe_<name>.npz"""
import bpy, os, sys, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; name, rz = a[0], float(a[1])
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'gen')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'reference_material', 'gen', name + '.glb'))
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; bpy.context.view_layer.objects.active = o; o.select_set(True)
o.matrix_world = Matrix.Rotation(math.radians(rz), 4, 'Z') @ o.matrix_world; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
m = o.modifiers.new('d', 'DECIMATE'); m.ratio = 0.15; bpy.ops.object.modifier_apply(modifier='d')
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); S = 0.002
xs = np.arange(-0.5, 0.5, S); zs = np.arange(0.55, -0.55, -S); D = np.full((len(zs), len(xs)), np.nan, np.float32)
for i, z in enumerate(zs):
    for j, x in enumerate(xs):
        h = bvh.ray_cast(Vector((x, 5, z)), Vector((0, -1, 0)), 10)
        if h[0] is not None: D[i, j] = h[0].y
np.savez_compressed(os.path.join(OUT, f'probe_{name}.npz'), D=D, xs=xs, zs=zs); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'raw_{name}.blend')); print('PROBE', np.nanmin(D), np.nanmax(D))
