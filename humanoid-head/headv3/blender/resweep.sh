#!/bin/sh
# swept outlines, one pass (about 1 min): untrimmed plates -> each yielding plate is cut back where a priority neighbour sweeps through it -> refit.
# Only where stacking cannot work: JawFront > JawSide/SmileLow/LipLow ; NoseTip > SmileLow ; Eyebrow L|R meet on the centre line.
# Everything else is STACKED (lift_tripo.json): brow group deep -> proud = Brow < BrowC < Eyebrow. Cuts are one straight edge per neighbour.
# Run after any change to plate positions (widen/lift json), carriers or the rig's motion; then blender/fast_check.sh.
cd "$(dirname "$0")/.." || exit 1; B=/Applications/Blender.app/Contents/MacOS/Blender
rm -f out/gen/sweep_*.npz
fit() { (cd out/gen && for y in 0 40 75; do ../mv/venv/bin/python plates_fit.py tripo $y 2>&1 | grep -E "Error|Trace"; done); }
fit; $B -b --factory-startup --python blender/gen_plates.py -- tripo --norender 2>&1 | grep -E "Error|Trace"
$B -b out/gen/plates_tripo.blend --python blender/gen_assign.py 2>&1 | grep -E "Error|Trace"
sw() { $B -b out/gen/plates_tripo_rig.blend --python blender/sweep_mask.py -- "$@" 2>&1 | grep -E "SWEEP [A-Z]|Error|Trace"; }
sw JawSide,LipLow --vs GP_JawFront &
sw SmileLow --vs GP_JawFront,=GP_NoseTip &
sw Eyebrow --vs GP_Eyebrow_R,GP_UnderEye &
wait; fit
