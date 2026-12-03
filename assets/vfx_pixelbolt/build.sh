#!/bin/bash
# Compile + render every Pixelbolt source here. Output: recipes/*.json, out/<name>/ (frames, look.png, gif)
cd "$(dirname "$0")"; PB="node /workspace/tools/Pixelbolt/bin/pixelbolt.js"; mkdir -p recipes out
for src in ${@:-*.fx.json}; do n=${src%.fx.json}
  $PB compile "$src" --out recipes/$n.json --force || exit 1
  $PB render recipes/$n.json --out out/$n --look --gif --gif-scale 4 --force || exit 1
done
