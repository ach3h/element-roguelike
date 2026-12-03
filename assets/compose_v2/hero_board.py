"""v2_hero_redesign_options.png — 3 hero proposals. Board logical px x3 NEAREST.
Detail tiles = sprite x2 (=6x on screen); in-game slice = 1x (=3x on screen, same as v2_03 gameplay)."""
from lib import *
from PIL import Image
R = random.Random(11)
def big(im, n=2): return im.resize((im.width * n, im.height * n), Image.NEAREST)
def floor(cv, x, y, w, h):
    names = ["floor_1"] * 30 + [f"floor_{i}" for i in range(2, 9)]
    for ty in range(y, y + h, 16):
        for tx in range(x, x + w, 16):
            cv.paste(TILE(R.choice(names)).crop((0, 0, min(16, x + w - tx), min(16, y + h - ty))), tx, ty)
INFO = {
 "h1": ("H1 STAR-HAT ARCANIST", "CLASSIC / ORNATE", ["CROOKED STAR HAT", "+ GOLD BUCKLE", "FORKED SCARF = ELEMENT", "GLOW EYES UNDER BRIM", "ORB + MOON STAFF"]),
 "h2": ("H2 RUNE-MASK WARLOCK", "DARK / MYSTIC", ["IVORY HALF RUNE MASK", "HIGH ASYM COLLAR CAPE", "3-ORB HALO: ACTIVE BIG", "ELEMENT VIALS ON BELT", "SIGIL ROD DRAWS LINES"]),
 "h3": ("H3 FOX-HOOD BRUSH MAGE", "CUTE / ON-THEME", ["NOTCHED FOX-EAR HOOD", "BIG ELEMENT-IRIS EYES", "FLUFFY TAIL + CAPE", "GIANT RUNE BRUSH", "TIP DIPPED IN ELEMENT"]),
}
ECOL = {"fire": "d", "water": "i", "earth": "o"}
def build():
    W, H = 476, 300; cv = Cv(W, H, "1")
    cv.text(6, 5, "HERO REDESIGN OPTIONS  -  CLAUDE-PXL 24X28  -  ER-48", "W")
    cv.text(W - 6 - tw("DETAIL 6X   IN-GAME 3X"), 5, "DETAIL 6X   IN-GAME 3X", "6", outline=None)
    for r, hid in enumerate(["h1", "h2", "h3"]):
        y0 = 16 + r * 94
        cv.rect(3, y0 - 1, W - 6, 92, "k"); cv.rect(4, y0, W - 8, 90, "2")
        name, tag, feats = INFO[hid]
        cv.text(8, y0 + 4, name, "e"); cv.text(8, y0 + 12, tag, "6", outline=None)
        for i, f in enumerate(feats): cv.text(8, y0 + 24 + i * 8, "- " + f if i else "- " + f, "7", outline=None)
        # detail tiles: 3 idle states + cast
        for i, (el, pose) in enumerate([("fire", "idle"), ("water", "idle"), ("earth", "idle"), ("water", "cast")]):
            tx = 104 + i * 58
            cv.rect(tx, y0 + 4, 56, 74, "3" if i < 3 else "4"); cv.frame(tx, y0 + 4, 56, 74, "k")
            im = big(SPR(f"{hid}_{el}_{pose}")); cv.ellipse(tx + 28, y0 + 70, 18, 3, "1")
            cv.paste(im, tx + 28 - im.width // 2, y0 + 72 - im.height)
            lab = el.upper() if pose == "idle" else "CAST"
            cv.text(tx + 28 - tw(lab) // 2, y0 + 81, lab, ECOL[el] if pose == "idle" else "W")
        # in-game 1x slice on remapped 0x72 tiles
        sx, sy, sw, sh = 340, y0 + 4, 130, 74
        floor(cv, sx, sy, sw, sh); cv.frame(sx - 1, sy - 1, sw + 2, sh + 2, "k")
        for tx in range(sx, sx + sw, 16): cv.paste(TILE("wall_top_mid").crop((0, 0, min(16, sx + sw - tx), 16)), tx, sy)
        cv.rect(sx, sy + 16, sw, 1, "1")
        put(cv, SPR(f"{hid}_water_cast"), sx + 36, sy + 66)
        put(cv, SPR("slime"), sx + 106, sy + 66, fl=True)
        pts = [(sx + 50, sy + 40), (sx + 72, sy + 28), (sx + 92, sy + 44), (sx + 76, sy + 56)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1] + 1, b[0], b[1] + 1, "k", dash=(4, 3)); cv.line(*a, *b, "j", dash=(4, 3))
        for p in pts[1:]: cv.paste(SPR("rune_node"), p[0] - 2, p[1] - 2)
        cv.text(sx, sy + 77, "IN-GAME 1X SLICE", "6", outline=None)
    return cv.save("v2_hero_redesign_options.png", 3)
if __name__ == "__main__":
    print(json.dumps(build()))
