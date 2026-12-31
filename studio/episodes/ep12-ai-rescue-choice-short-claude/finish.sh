#!/bin/sh
# sh finish.sh : out/frames -> clips -> Remotion -> out/episode.mp4 (1080x1920, 30 fps, bt709 tv, -14 LUFS)
set -e; cd "$(dirname "$0")"; P=../../.venv/Scripts/python.exe; A=../../remotion/public/aether/short1
FD=$($P -c "import json;print(json.load(open('../../../config.json'))['ffmpeg_dir'].replace(chr(92),'/').replace('C:','/c'))"); PATH="$PATH:$FD"
C="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
for s in s01 s02a s02b s04; do ffmpeg -y -v error -framerate 30 -i out/frames/$s/%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" $C -c:v libx264 -preset slow -crf 11 -g 15 $A/$s.mp4; done
cp out/frames/s04/0102.png out/s04_last.png; ffmpeg -y -v error -i out/s04_last.png -q:v 2 $A/s04_last.jpg
sh bundle.sh; E=$(pwd -W)
(cd ../../remotion && npx remotion render "$E/out/_bundle" AetherShort1 "$E/out/picture.mp4" --concurrency=3 --codec=h264 --crf=11 --pixel-format=yuv420p --color-space=bt709 --image-format=jpeg --jpeg-quality=96 --muted > "$E/out/render.log" 2>&1)
ffmpeg -y -v error -i out/picture.mp4 -i audio/short1.wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" $C -c:v libx264 -preset slow -crf 15 -x264-params aq-mode=3 -maxrate 30M -bufsize 60M -r 30 -c:a aac -b:a 256k -ar 48000 -t 45.5 -movflags +faststart out/episode.mp4
echo FINISHED
