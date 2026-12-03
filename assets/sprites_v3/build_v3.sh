#!/usr/bin/env bash
# v3 / v3.1 rebuild: 1x sprites -> tiles -> sheet/json/palette -> boards -> gameplay mockups
set -e; cd "$(dirname "$0")"
( cd ../vfx_pixelbolt && python3 make_xl.py && ./build.sh wind_cyclone_xl.fx.json >/dev/null )
python3 hero.py && python3 monsters.py && python3 v31.py && python3 sanctum.py && python3 export_sheet.py
python3 board.py && python3 board_v31.py && python3 gameplay_v3.py && python3 gameplay_v31.py
python3 qc_v31.py
