#!/bin/sh
# sh bundle_n.sh <episode folder> <n> [plate prefixes ...] [-- film shots ...] : small Remotion bundle of short n -> <episode>/out/_bundle
set -e; cd "$(dirname "$0")/../$1"; N=$2; shift 2; A=../../remotion/public/aether; mkdir -p out/_pub/aether/plates out/_pub/aether/shots out/_pub/aether/short$N; k=plates
cp -u $A/plates/heads_off.png out/_pub/aether/plates/
for x in "$@"; do if [ "$x" = "--" ]; then k=shots; elif [ $k = plates ]; then cp -u $A/plates/${x}_*.png out/_pub/aether/plates/; else cp -u $A/shots/$x.mp4 out/_pub/aether/shots/; fi; done
cp -u $A/short$N/* out/_pub/aether/short$N/; E=$(pwd -W)
cd ../../remotion && npx remotion bundle src/index.ts --out-dir "$E/out/_bundle" --public-dir "$E/out/_pub" 2>&1 | tail -1
