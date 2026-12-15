#!/bin/sh
# full mask -> skeleton seat: plates, node seats (DRC-clean), rig nodes, animation, rebuild, relief, clearance
cd "$(dirname "$0")/.." || exit 1; B=/Applications/Blender.app/Contents/MacOS/Blender
if [ "$1" = fit ]; then (cd out/gen && for y in 0 40 75; do ../mv/venv/bin/python plates_fit.py tripo $y | grep -E "Error|Trace"; done); fi
$B -b --factory-startup --python blender/gen_plates.py -- tripo 2>&1 | grep -E "Error|Trace|DONE"
$B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
python3 seat_nodes.py | grep -E "^round|unmoved" | tail -3
python3 rig.py nodes; python3 rig.py | grep unsolved; python3 blender/export_anim.py | tail -1
$B -b --factory-startup --python blender/gen_plates.py -- tripo 2>&1 | grep -E "Error|Trace|DONE"
$B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo_rig.blend --python blender/gen_relief.py 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo_rig.blend --python blender/check_plates.py > out/gen/check_rig.txt 2>&1
python3 out/gen/clr_report.py; echo SEAT_ALL_DONE
