"""Palette-map 0x72 DungeonTileset II v1.7 (CC0) environment tiles + props into ER-48.
Stone/floor colours use a fixed hand-picked table (keeps the original shading steps, no new colours);
everything else snaps to the nearest ER-48 colour. Pixel grid is untouched (1:1)."""
import os, re, sys, glob, json
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "palettes"))
from palette_v2 import PAL, RGB
SRC = "/workspace/tools/0x72/0x72_DungeonTilesetII_v1.7/frames"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapped")
os.makedirs(OUT, exist_ok=True)
H = lambda h: tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
FLOOR = {"#222222": "1", "#483b3a": "2", "#775c55": "3", "#aa8d7a": "4", "#d3bfa9": "5"}
WALL  = {"#222222": "1", "#483b3a": "3", "#775c55": "4", "#aa8d7a": "5", "#d3bfa9": "6",
         "#21141b": "k", "#23151d": "1", "#140c11": "k"}
KEEP = re.compile(r"^(floor_|wall_|column|edge_down|hole|doors_|skull|crate|chest_|flask_|coin|bomb|lever|button|ui_heart)")
def nearest(c):
    return min(RGB, key=lambda k: sum((a - b) ** 2 * w for a, b, w in zip(RGB[k], c, (3, 4, 2))))
report = {}
for f in sorted(glob.glob(SRC + "/*.png")):
    n = os.path.basename(f)[:-4]
    if not KEEP.match(n): continue
    table = FLOOR if n.startswith(("floor_", "hole", "edge_down")) else WALL
    im = Image.open(f).convert("RGBA"); px = im.load(); used = set()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < 128: px[x, y] = (0, 0, 0, 0); continue
            h = "#%02x%02x%02x" % (r, g, b)
            k = table.get(h) or nearest((r, g, b)); used.add(k)
            px[x, y] = RGB[k] + (255,)
    im.save(os.path.join(OUT, n + ".png")); report[n] = sorted(used)
json.dump(report, open(os.path.join(OUT, "_keys_used.json"), "w"), indent=0)
print(len(report), "tiles mapped ->", OUT)
