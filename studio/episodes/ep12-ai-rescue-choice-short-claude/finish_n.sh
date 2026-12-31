#!/bin/sh
# sh finish_n.sh <episode folder> <n> <seconds> <concurrency> [plates ...] [-- film shots ...] : out/frames -> clips -> bundle -> Remotion -> out/episode.mp4 and out/episode_ig.mp4
set -e; H=$(cd "$(dirname "$0")" && pwd); D=$1; N=$2; T=$3; K=$4; shift 4; cd "$H/../$D"; P=../../.venv/Scripts/python.exe; A=../../remotion/public/aether/short$N; mkdir -p "$A"
FD=$($P -c "import json;print(json.load(open('../../../config.json'))['ffmpeg_dir'].replace(chr(92),'/').replace('C:','/c'))"); PATH="$PATH:$FD"
C="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"; V="scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
for d in out/frames/*/; do [ -d "$d" ] || continue; s=$(basename "$d"); ffmpeg -y -v error -framerate 30 -i out/frames/$s/%04d.png -vf "$V" $C -c:v libx264 -preset slow -crf 11 -g 15 "$A/$s.mp4"; done
sh "$H/bundle_n.sh" "$D" $N "$@"; E=$(pwd -W)
(cd ../../remotion && npx remotion render "$E/out/_bundle" AetherShort$N "$E/out/picture.mp4" --concurrency=$K --codec=h264 --crf=11 --pixel-format=yuv420p --color-space=bt709 --image-format=jpeg --jpeg-quality=96 --muted > "$E/out/render.log" 2>&1)
ffmpeg -y -v error -i out/picture.mp4 -i audio/short.wav -map 0:v -map 1:a -vf "$V" $C -c:v libx264 -preset slow -crf 15 -x264-params aq-mode=3 -maxrate 30M -bufsize 60M -r 30 -c:a aac -b:a 256k -ar 48000 -t $T -movflags +faststart out/episode.mp4
ffmpeg -y -v error -i out/episode.mp4 -c:v libx264 -preset slow -crf 17 -profile:v high -level 4.2 -bf 2 -g 60 -flags +cgop -maxrate 14M -bufsize 14M -pix_fmt yuv420p $C -r 30 -c:a aac -b:a 128k -ar 48000 -ac 2 -movflags +faststart out/episode_ig.mp4
echo FINISHED $D
