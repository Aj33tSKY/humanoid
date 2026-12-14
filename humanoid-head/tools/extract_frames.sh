#!/usr/bin/env bash
# Usage: tools/extract_frames.sh <video.mp4> <out_dir> [fps=6] [crop=W:H:X:Y]
# Extracts numbered frames for annotation (reference/annotations.csv). Needs ffmpeg.
set -euo pipefail
vid="$1"; out="$2"; fps="${3:-6}"; crop="${4:-}"
mkdir -p "$out"
vf="fps=$fps"
[ -n "$crop" ] && vf="$vf,crop=$crop"
ffmpeg -v error -i "$vid" -vf "$vf" "$out/f_%05d.png"
echo "wrote $(ls "$out" | wc -l) frames to $out (frame N is at t=(N-1)/$fps s)"
