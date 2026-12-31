#!/bin/sh
# sh bundle.sh : Remotion bundle of the short with only the files it needs -> out/_bundle
cd "$(dirname "$0")"; A=../../remotion/public/aether; mkdir -p out/_pub/aether/plates out/_pub/aether/shots out/_pub/aether/short1
cp -u $A/plates/choice_*.png $A/plates/heads_*.png out/_pub/aether/plates/; cp -u $A/shots/s03a.mp4 $A/shots/s03b.mp4 $A/shots/s07.mp4 out/_pub/aether/shots/; cp -u $A/short1/* out/_pub/aether/short1/
E=$(pwd -W 2>/dev/null || pwd); cd ../../remotion && npx remotion bundle src/index.ts --out-dir "$E/out/_bundle" --public-dir "$E/out/_pub" 2>&1 | tail -1
