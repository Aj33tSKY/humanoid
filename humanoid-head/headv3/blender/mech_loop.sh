#!/bin/bash
# blender/mech_loop.sh N : build -> motion check -> raise contacting plates (mech_update), N rounds or until clean
cd "$(dirname "$0")/.."; B=/Applications/Blender.app/Contents/MacOS/Blender
for i in $(seq 1 ${1:-4}); do
  $B -b --factory-startup --python blender/${BUILDER:-mask_plates}.py > out/blender/mech_build.log 2>&1
  $B -b out/blender/plates.blend --python blender/check_plates.py 2>&1 | grep -E "CLEARANCE|^   \[" > out/blender/check_last.txt
  n=$(head -1 out/blender/check_last.txt | awk '{print $NF}'); echo "ROUND $i pairs $n"
  [ "$n" = "0" ] && break
  python3 blender/mech_update.py
done
