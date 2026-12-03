"""Pack export/1x/*.png into export/sprites_v3_sheet.png + .json (TexturePacker-hash style) and dump ER-64 palette."""
import os, json, glob
from PIL import Image
from palette64 import RGB64
HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(HERE, "export")
files = sorted(glob.glob(os.path.join(EX, "1x", "*.png")))
ims = [(os.path.basename(f)[:-4], Image.open(f).convert("RGBA")) for f in files]
W = 256; x = y = rowh = 0; pos = {}
for n, im in ims:
    if x + im.width > W: x, y, rowh = 0, y + rowh + 1, 0
    pos[n] = (x, y); x += im.width + 1; rowh = max(rowh, im.height)
sheet = Image.new("RGBA", (W, y + rowh), (0, 0, 0, 0))
frames = {}
for n, im in ims:
    px, py = pos[n]; sheet.paste(im, (px, py))
    frames[n + ".png"] = {"frame": {"x": px, "y": py, "w": im.width, "h": im.height}, "rotated": False, "trimmed": False,
                          "spriteSourceSize": {"x": 0, "y": 0, "w": im.width, "h": im.height},
                          "sourceSize": {"w": im.width, "h": im.height}, "pivot": {"x": 0.5, "y": 1.0}}
sheet.save(os.path.join(EX, "sprites_v3_sheet.png"))
json.dump({"frames": frames, "meta": {"app": "pxsculpt v3", "image": "sprites_v3_sheet.png", "format": "RGBA8888",
           "size": {"w": sheet.width, "h": sheet.height}, "scale": "1", "palette": "ER-64", "filter": "nearest"}},
          open(os.path.join(EX, "sprites_v3_sheet.json"), "w"), indent=1)
keys = list(RGB64)
json.dump({k: "#%02x%02x%02x" % RGB64[k] for k in keys}, open(os.path.join(EX, "palette_er64.json"), "w"), indent=1)
with open(os.path.join(EX, "palette_er64.gpl"), "w") as f:
    f.write("GIMP Palette\nName: ER-64\nColumns: 8\n#\n")
    for k in keys: f.write("%3d %3d %3d\t%s\n" % (*RGB64[k], k))
pal = Image.new("RGB", (8, 8))
for i, k in enumerate(keys): pal.putpixel((i % 8, i // 8), RGB64[k])
pal.resize((128, 128), Image.NEAREST).save(os.path.join(EX, "palette_er64.png"))
print(len(frames), sheet.size, len(keys))
