#!/bin/zsh
# fast exact layering loop: preview build (7 s) -> exact check (18 s) -> bumps; N rounds or until clean
cd "$(dirname $0)/.." ; B=/Applications/Blender.app/Contents/MacOS/Blender
for i in $(seq 1 ${1:-8}); do
  $B -b --factory-startup --python blender/plates.py 2>&1 | grep -E "rror" && { echo BUILD FAILED; exit 1; } ; 
  n=$($B -b out/blender/plates.blend --python blender/check_plates.py 2>&1 | grep CLEARANCE | awk '{print $NF}')
  echo "ROUND $i pairs $n"; [ "$n" = "0" ] && break
  python3 blender/seam_update.py
done
