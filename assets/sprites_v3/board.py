"""v3_characters_monsters_hd_pixel.png — neutral grey presentation board (#5a5860), ellipse floor shadows, 3x NEAREST."""
import os, sys, json
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from palette64 import RGB64
from generate_pixel_previews import F3
from hero import hero, STATES
from monsters import ROSTER
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "previews"))
def C(k): return RGB64[k] + (255,)
class B:
    def __init__(s, w, h): s.im = Image.new("RGBA", (w, h), C("BG")); s.p = s.im.load(); s.w, s.h = w, h
    def px(s, x, y, k):
        if 0 <= x < s.w and 0 <= y < s.h: s.p[x, y] = C(k)
    def ell(s, cx, cy, rx, ry, k):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1: s.px(x, y, k)
    def text(s, x, y, t, k):
        for ch in t:
            for j, r in enumerate(F3.get(ch, F3.get(ch.upper(), F3[" "]))):
                for i, c in enumerate(r):
                    if c == "1": s.px(x + i, y + j, k)
            x += 4
    def put(s, im, cx, by, hover=0, label=None, lk="iv"):
        """bottom-centre at (cx, by); hover lifts the sprite and leaves the shadow on the floor"""
        bb = im.getbbox(); w = bb[2] - bb[0]
        s.ell(cx, by - 0.5, max(4, w * 0.36), max(1.6, w * 0.09), "BGS")
        s.im.alpha_composite(im, (int(cx - im.width / 2), int(by - im.height - hover + (im.height - bb[3]))))
        if label: s.text(int(cx - (len(label) * 4 - 1) / 2), by + 4, label, lk)
def build():
    W, H = 372, 300; b = B(W, H)
    b.text(6, 5, "V3 HD PIXEL ROSTER  -  PXSCULPT 1X  -  ER-64", "w"); b.text(W - 6 - 4 * 23 + 1, 5, "BOARD 5A5860  3X NEAREST", "o4")
    def row(y, t): b.text(6, y, t, "o4"); [b.px(x, y + 7, "BGS") for x in range(6, W - 6, 2)]
    row(16, "PLAYER  H2 RUNE-MASK WARLOCK  36X40")
    labs = {"fire": ("FIRE", "d"), "water": ("WATER", "i"), "earth": ("EARTH", "o")}
    for i, (el, pose) in enumerate(STATES):
        lab, lk = labs[el] if pose == "idle" else ("WATER CAST", "j")
        b.put(hero(el, pose).render(), 44 + i * 70, 76, label=lab, lk=lk)
    R = {n: fn().render() for n, fn in ROSTER}
    row(90, "T1  WISPS 28X28  /  SPINED BOAR 34X28")
    for i, (n, lab) in enumerate([("t1_wisp_void", "VOID WISP"), ("t1_wisp_fire", "FIRE WISP"), ("t1_wisp_water", "WATER WISP")]):
        b.put(R[n], 40 + i * 62, 132, hover=5, label=lab)
    b.put(R["t1_boar"], 250, 132, label="SPINED BOAR")
    row(146, "T2  VOID HEXER 34X38  /  OBSIDIAN GARGOYLE 40X34      T3  RUNE-ARMOR BOAR KING 48X46")
    b.put(R["t2_hexer"], 40, 204, label="VOID HEXER"); b.put(R["t2_gargoyle"], 112, 204, hover=6, label="GARGOYLE")
    b.put(R["t3_boar_king"], 230, 204, label="ELITE BOAR KING", lk="e")
    row(218, "T4  BOSS  LAVA TRI-ELEMENT COLOSSUS 60X58")
    b.put(R["t4_colossus"], 120, 290, label=None)
    b.text(190, 238, "- ASYM OBSIDIAN PAULDRON", "iv"); b.text(190, 246, "- FIRE / WATER / EARTH CORE", "iv")
    b.text(190, 254, "- RUNE HAMMER + MOLTEN FIST", "iv"); b.text(190, 262, "- CYCLOPS LAVA EYE", "iv"); b.text(190, 270, "- FACETED ROCK + LAVA VEINS", "iv")
    # QC + save
    img = b.im.convert("RGB"); cols = set(img.getdata()); off = cols - set(RGB64.values())
    path = os.path.join(OUT, "v3_characters_monsters_hd_pixel.png"); img.resize((W * 3, H * 3), Image.NEAREST).save(path)
    return {"file": path, "logical": [W, H], "scale": 3, "unique_colors": len(cols), "off_palette": len(off)}
if __name__ == "__main__":
    print(json.dumps(build()))
