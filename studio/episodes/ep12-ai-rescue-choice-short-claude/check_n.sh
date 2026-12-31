#!/bin/sh
# sh check_n.sh <episode folder> : every check of the finished short, side by side -> <episode>/out/qa/*.txt and review/contact.jpg
cd "$(dirname "$0")/../$1"; export PYTHONUTF8=1; P=../../.venv/Scripts/python.exe; FD=$($P -c "import json;print(json.load(open('../../../config.json'))['ffmpeg_dir'].replace(chr(92),'/').replace('C:','/c'))"); PATH="$PATH:$FD"; mkdir -p out/qa; export QC_OUT="$(pwd -W)/out/qa"; V=out/episode.mp4; Q=../../scripts/cinecode/qc.py
for k in hook black freeze dup; do $P $Q $k $V > out/qa/$k.txt 2>&1 & done; wait
for k in loud pops repeats; do $P $Q $k $V > out/qa/$k.txt 2>&1 & done; wait
($P ../../scripts/qa/film_gate.py $V --vertical yes > out/qa/gate.txt 2>&1; echo "film_gate exit $?" >> out/qa/gate.txt) & ($P ../../scripts/publish_short.py . --dry-run > out/qa/dry.txt 2>&1) &
N=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $V); ffmpeg -y -v error -i $V -vf "fps=22/$N,scale=270:-2,tile=11x2" -frames:v 1 review/contact.jpg & wait
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate -of compact $V
for k in hook black freeze dup loud pops repeats; do echo "--- $k"; tail -6 out/qa/$k.txt | cut -c1-260; done; echo "--- gate"; tail -8 out/qa/gate.txt | cut -c1-260; echo "--- dry run"; grep -i "gate\|fail\|error" out/qa/dry.txt
