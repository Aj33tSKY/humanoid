"""Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_conflict_view.py : skeleton coloured by part, plates ghosted, red dots at the clearance hits"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, colorsys, math
from common import *
GEN = os.path.dirname(bpy.data.filepath); R = json.load(open(os.path.join(OUT, 'plate_clearance.json')))
render_setup(1400, 1400); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_xray = False; sh.show_object_outline = True
names = sorted(o.name for o in bpy.data.collections['Skeleton'].objects); key = {}
for i, n in enumerate(sorted(set(n[:-2] if n.endswith(('_L', '_R')) else n for n in names))): key[n] = colorsys.hsv_to_rgb((i * 0.381) % 1, 0.55, 0.9)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    b = o.name[:-2] if o.name.endswith(('_L', '_R')) else o.name
    if o.name.startswith('GP_'): o.color = (0.85, 0.85, 0.85, 0.25); o.display_type = 'WIRE' if '--wire' in sys.argv else 'SOLID'; o.hide_render = '--noplates' in sys.argv
    elif o.name.startswith(('GR_', 'GX_')): o.hide_render = True
    elif b in key: o.color = (*key[b], 1); o.hide_render = False
for r in R:
    if r[1].startswith('GP_') or r[2] > 0: continue
    az, z, x, y = r[4]; bpy.ops.mesh.primitive_uv_sphere_add(radius=1.8, location=(x, y, z), segments=12, ring_count=6); bpy.context.object.color = (1, 0, 0, 1)
for nm, loc, tg, lens in (('low', (260, 330, -230), (20, 0, -95), 85), ('side', (500, 60, -60), (40, -30, -60), 70), ('front', (0, 480, -95), (0, 0, -95), 90), ('back', (-250, -420, 120), (0, -60, 40), 60)):
    render(camera(nm, loc, target=tg, lens=lens), os.path.join(GEN, f'cf_{nm}.png'), 1)
