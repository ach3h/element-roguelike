#!/usr/bin/env python3
"""Export @魔法-美术 pixel matrices (assets/generate_pixel_previews.py) to JSON for the web runtime.
Single source of truth stays in the Python art script; rerun after art changes:
    /workspace/pwvenv/bin/python tools/export_art_matrices.py   (any python3 with numpy+PIL)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'assets'))
import generate_pixel_previews as gp  # noqa: E402

def idx_rows(a):
    """numpy index array -> list of strings, '.' transparent, else base-32 palette index char"""
    al = '0123456789abcdefghijklmnopqrstuv'
    return [''.join('.' if v == gp.T else al[int(v)] for v in row) for row in a]

out = {
    'source': 'assets/generate_pixel_previews.py',
    'charMap': gp.CH,
    'elem': gp.ELEM,
    'font3': gp.F3,
    'font5': gp.F5,
    'rows': {k: getattr(gp, k) for k in ['MAGE', 'SLIME', 'BOAR', 'HEXER', 'GARGOYLE', 'BOARKING', 'BULLET', 'XPORB', 'ICON_FIRE', 'ICON_WATER', 'ICON_EARTH']},
    # golem is built procedurally in python; export final indexed pixels (already outlined) per core
    'golem': {c: idx_rows(gp.golem(c)) for c in ['fire', 'water', 'earth']},
}
dst = os.path.join(ROOT, 'assets', 'sprites', 'pixel_matrices.json')
with open(dst, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print('wrote', dst)
