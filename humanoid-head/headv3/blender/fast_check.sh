#!/bin/sh
# rig.py or mask changed -> plates, seats, nodes, animation, skeleton collisions, rules, rebuild, relief, mounts, clearance report
# $1 = view: also renders (mask + mounts + conflicts); $2 = report lines
cd "$(dirname "$0")/.." || exit 1; B=/Applications/Blender.app/Contents/MacOS/Blender; R=--norender; [ "$1" = view ] && R=
python3 rig.py | grep -E "unsolved|Error"
$B -b --factory-startup --python blender/gen_plates.py -- tripo --norender 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
python3 seat_nodes.py; python3 rig.py nodes > /dev/null; python3 blender/export_anim.py > /dev/null
( $B -b --python blender/skel_check.py 2>&1 | grep -E "HIT PAIRS|NEW" | cut -c1-150; $B -b --python blender/joined_check.py 2>&1 | grep -E "JOINED ball|JOINED   HIT|Error|Trace" | cut -c1-170; $B -b --python blender/pieces_check.py 2>&1 | grep -E "PIECES|Error|Trace" | cut -c1-170; python3 drc.py 2>&1 | grep -E "^R[0-9]" | grep -v R8 | cut -c1-120 ) > out/gen/skel_drc.txt 2>&1 &
$B -b --factory-startup --python blender/gen_plates.py -- tripo $R 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo_rig.blend --python blender/gen_relief.py 2>&1 | grep -E "Error|Trace"
cp out/gen/plates_tripo_rig.blend out/gen/rig_premount.blend
$B -b out/gen/plates_tripo_rig.blend --python blender/gen_mounts.py -- ${1:-x} 2>&1 | grep -E "MOUNTS|Error|Trace"
$B -b out/gen/plates_tripo_rig.blend --python blender/check_plates.py > out/gen/check_rig.txt 2>&1
wait; cat out/gen/skel_drc.txt
python3 out/gen/clr_report.py | cut -c1-110 | head -${2:-24}
if [ "$1" = view ]; then $B -b out/gen/plates_tripo_rig.blend --python blender/gen_conflict_view.py 2>&1 | grep -E "Error|Trace"; fi; true
# every plate vs every skeleton part at rest (own carrier included) + every screw point is a real through hole
$B -b out/gen/plates_tripo_rig.blend --python blender/static_hits.py 2>&1 | grep -E "^SH [A-Zp]|Error"
$B -b out/gen/plates_tripo_rig.blend --python blender/hole_check.py 2>&1 | grep -E "^HOLE|Error"
# real-world clearance of every pair, static + moving, over the full range of motion (rule: rig.clear_need; poses: rig.range_states)
$B -b out/gen/plates_tripo_rig.blend --python blender/gen_anim.py 2>&1 | grep -E "Error|Trace"
$B -b out/gen/head_anim.blend --python blender/clear_check.py 2>&1 | grep -E "^CLEAR|Error|Trace" | cut -c1-150
