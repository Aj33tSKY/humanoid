#!/bin/sh
# N rounds of tactical layering: lift_update -> rebuild plates -> assign -> relief -> clearance
cd "$(dirname "$0")/.." || exit 1; B=/Applications/Blender.app/Contents/MacOS/Blender
for i in $(seq 1 ${1:-2}); do
  python3 lift_update.py
  $B -b --factory-startup --python blender/gen_plates.py -- tripo 2>&1 | grep -E "Error|Trace"
  $B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
  $B -b out/gen/plates_tripo_rig.blend --python blender/gen_relief.py 2>&1 | grep -E "Error|Trace"
  $B -b out/gen/plates_tripo_rig.blend --python blender/check_plates.py > out/gen/check_rig.txt 2>&1
  echo "ROUND $i"; python3 out/gen/clr_report.py
done; echo LIFT_DONE
