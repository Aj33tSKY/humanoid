#!/bin/zsh
# mosaic loop: build plates (seams from bone motion + feedback widths) -> exact motion check -> widen contact edges; N rounds or clean
cd "$(dirname $0)/.." ; B=/Applications/Blender.app/Contents/MacOS/Blender
for i in $(seq 1 ${1:-6}); do
  $B -b --factory-startup --python blender/plates.py 2>&1 | grep -E "Error" && { echo BUILD FAILED; exit 1; }
  $B -b out/blender/plates.blend --python blender/check_plates.py > out/blender/check_last.txt 2>&1
  n=$(grep CLEARANCE out/blender/check_last.txt | awk '{print $NF}'); pp=$(grep -c "'FP_[^']*', 'FP_" out/blender/check_last.txt)
  echo "ROUND $i pairs $n (plate-plate $pp)"; [ "$n" = "0" ] && break
  python3 blender/mosaic_update.py
done
