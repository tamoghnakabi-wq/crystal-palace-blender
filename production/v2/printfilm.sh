#!/bin/zsh
set -eu
set -o pipefail
cd "${0:A:h}"
mkdir -p ../../outputs
name=Crystal-Palace-MotionBricks
.venv/bin/python - <<'PY'
from pathlib import Path
from PIL import Image
for i in range(1,1441):
 p=Path('frames/shot%04d.jpg'%i)
 assert p.stat().st_size>220000,p
 with Image.open(p) as im:assert im.size==(3840,2160),p
PY
./grade frames 1 1440 | ffmpeg -hide_banner -v error -y -f rawvideo -pix_fmt rgb24 -s 3840x2160 -framerate 24 -i pipe:0 -i field/print.wav -map 0:v -map 1:a -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p' -color_trc bt709 -colorspace bt709 -color_primaries bt709 -c:v libx264 -preset fast -crf 15 -threads 5 -g 48 -pix_fmt yuv420p -c:a aac -af 'volume=1.6dB' -ar 48000 -b:a 256k -movflags +faststart -metadata title="The Crystal Palace at Sydenham" -metadata comment="Blender Cycles and NVIDIA MotionBricks. Stereo location sound." "$name-4K.mp4"
mv "$name-4K.mp4" ../../outputs/
.venv/bin/python verifyfilm.py 4K
ffmpeg -hide_banner -v error -y -threads 4 -i "../../outputs/$name-4K.mp4" -map 0:v -map 0:a -vf 'scale=1920:1080:flags=lanczos' -c:v libx264 -crf 16 -preset fast -threads 5 -g 48 -c:a copy -movflags +faststart "$name-1080p.mp4"
mv "$name-1080p.mp4" ../../outputs/
.venv/bin/python verifyfilm.py 1080p
