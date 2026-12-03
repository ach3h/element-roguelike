#!/bin/bash
# Rebuild all v2 art from editable sources. (out/ dirs are rebuildable caches; export/ holds the delivered files.)
set -e; cd "$(dirname "$0")"
python3 vfx_pixelbolt/make_sources.py >/dev/null 2>&1 || (cd vfx_pixelbolt && python3 make_sources.py)
(cd vfx_pixelbolt && ./build.sh >/dev/null)
(cd sprites_pxl && node /workspace/tools/claude-pxl/bin/pxl.js build characters.px.js >/dev/null && python3 hero_src/paint_heroes.py && node /workspace/tools/claude-pxl/bin/pxl.js build hero_options.px.js >/dev/null)
(cd tiles_0x72 && python3 map_0x72.py)
(cd compose_v2 && python3 gallery.py && python3 gameplay.py && python3 hero_board.py) | tee ../previews/qc_report_v2.jsonl
