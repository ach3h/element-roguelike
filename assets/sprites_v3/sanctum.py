"""Shadow Sanctum arena kit (v3.1): big low-contrast slab floor (32x32 / 48x32 variants), engraved dark rune circle,
thick walls with 6-8px hard foot shadow, broken columns / sconces / cracks. Draws onto a compose_v2 lib.Cv (ER-64 keys)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "compose_v2")); sys.path.insert(0, HERE)
import lib
from palette64 import RGB64
lib.RGB.update(RGB64)
from lib import Cv
from pxsculpt import Sprite
from ramps import *

# floor value ladder (all very dark, low chroma): seam k < shade 1 < slab 2 < bevel 3
def slab(cv, x0, y0, w, h, rnd, fill=None):
    fill = fill or rnd.choice(["2"] * 7 + ["1"])
    lite, dark = ("3", "1") if fill == "2" else ("2", "k")
    cv.rect(x0, y0, w, h, fill)
    cv.rect(x0, y0, w - 1, 1, lite); cv.rect(x0, y0, 1, h - 1, lite)               # top-left bevel
    cv.rect(x0 + 1, y0 + h - 2, w - 2, 1, dark); cv.rect(x0 + w - 2, y0 + 1, 1, h - 2, dark)   # bottom-right bevel
    cv.rect(x0, y0 + h - 1, w, 1, "k"); cv.rect(x0 + w - 1, y0, 1, h, "k")          # seam
    r = rnd.random()
    if r < 0.22:                                                                     # hairline crack (engraved: dark + lit lip)
        x, y = x0 + rnd.randint(4, w - 8), y0 + rnd.randint(3, 8)
        for _ in range(rnd.randint(5, 11)):
            cv.px(x, y, "k" if fill == "1" else "1"); cv.px(x + 1, y, lite if rnd.random() < 0.5 else fill)
            x += rnd.choice([-1, 0, 1]); y += 1
            if not (x0 + 2 < x < x0 + w - 3 and y < y0 + h - 3): break
    elif r < 0.34:                                                                   # chipped corner
        for i in range(3):
            for j in range(3 - i): cv.px(x0 + w - 2 - j, y0 + h - 2 - i, "k")
    elif r < 0.46:                                                                   # moss stain in a seam corner
        cx, cy = x0 + rnd.choice([1, w - 4]), y0 + rnd.choice([1, h - 4])
        for dx, dy in [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2)][:rnd.randint(3, 6)]: cv.px(cx + dx, cy + dy, "x")
        cv.px(cx + 1, cy, "y")
    if rnd.random() < 0.3:                                                           # a pebble
        px_, py_ = x0 + rnd.randint(4, w - 6), y0 + rnd.randint(4, h - 6); cv.px(px_, py_, lite); cv.px(px_ + 1, py_, fill); cv.px(px_, py_ + 1, dark)

def floor(cv, x0, y0, x1, y1, seed=11):
    rnd = random.Random(seed); y = y0; row = 0
    while y < y1:
        x = x0 - (row * 19) % 48
        while x < x1:
            w = rnd.choice([32, 48, 48, 32, 64]) if rnd.random() > 0.08 else 16
            slab(cv, x, y, w, 32, rnd); x += w
        y += 32; row += 1

def engrave(cv, pts, k="1", lip="3"):
    for x, y in pts: cv.px(x, y + 1, lip)
    for x, y in pts: cv.px(x, y, k)

def ellpts(cx, cy, rx, ry, a0=0, a1=2 * math.pi, step=None):
    n = int(max(rx, ry) * (a1 - a0) * 1.3); out = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n; p = (round(cx + rx * math.cos(a)), round(cy + ry * math.sin(a)))
        if not out or out[-1] != p: out.append(p)
    return out

def rune_circle(cv, cx, cy, R=96, sq=0.48, seed=3):
    rnd = random.Random(seed)
    engrave(cv, ellpts(cx, cy, R, R * sq)); engrave(cv, ellpts(cx, cy, R - 6, (R - 6) * sq))
    engrave(cv, ellpts(cx, cy, R * 0.62, R * 0.62 * sq)); engrave(cv, ellpts(cx, cy, R * 0.26, R * 0.26 * sq))
    # hexagram between inner rings
    for off in (0, math.pi / 3):
        P = [(round(cx + R * 0.62 * math.cos(off + k * 2 * math.pi / 3)), round(cy + R * 0.62 * sq * math.sin(off + k * 2 * math.pi / 3))) for k in range(3)]
        for a, b in zip(P, P[1:] + P[:1]):
            n = max(abs(b[0] - a[0]), abs(b[1] - a[1])); engrave(cv, [(round(a[0] + (b[0] - a[0]) * t / n), round(a[1] + (b[1] - a[1]) * t / n)) for t in range(n + 1)])
    # glyph band between the two outer rings
    G = ["111|010|010", "101|111|101", "110|011|001", "010|111|010", "111|101|100", "011|110|011", "100|111|001"]
    for i in range(28):
        a = i * 2 * math.pi / 28; gx = round(cx + (R - 3) * math.cos(a)) - 1; gy = round(cy + (R - 3) * sq * math.sin(a)) - 1
        g = G[rnd.randrange(len(G))].split("|")
        for j, r in enumerate(g):
            for k, c in enumerate(r):
                if c == "1" and abs(j - 1) < 2: cv.px(gx + k, gy + j - (j == 2), "1")
    # tiny dull inlay studs at the six points (the only "3" accents, very sparse)
    for k in range(6):
        a = k * math.pi / 3; cv.px(round(cx + R * 0.62 * math.cos(a)), round(cy + R * 0.62 * sq * math.sin(a)), "4")
    engrave(cv, ellpts(cx, cy, 3, 1.5))

def broken_column(h=36, top=10):
    S = Sprite(20, h + 4)
    S.part("base", S.poly([(1, h - 3), (19, h - 3), (19, h + 3), (1, h + 3)]), ["k", "2", "3", "4", "5"], 0)
    S.part("shaft", S.poly([(4, top), (16, top + 3), (16, h - 3), (4, h - 3)]), ["k", "2", "3", "4", "5"], 1, shape="cylx", bias=0.1)
    S.part("break", S.poly([(4, top), (8, top - 3), (11, top + 1), (14, top - 1), (16, top + 3), (10, top + 4)]), ["k", "3", "4", "5", "6"], 2, bias=0.2)
    for x in (7, 10, 13): S.carve("shaft", [(x, top + 5), (x, h - 4)])
    S.carve("shaft", [(5, top + 9), (8, top + 14), (6, top + 18)], d=2)
    return S.render()

def sconce(cv, x, y):
    for dx, dy, k in [(0, 0, "5"), (1, 0, "6"), (2, 0, "5"), (1, 1, "5"), (1, 2, "4"), (-1, -1, "5"), (3, -1, "5")]: cv.px(x + dx, y + dy, k)
    for dx, dy, k in [(0, -2, "d"), (1, -2, "e"), (2, -2, "d"), (1, -3, "w"), (0, -3, "e"), (1, -4, "e"), (2, -4, "d"), (1, -5, "d")]: cv.px(x + dx, y + dy, k)
    for dx, dy in [(-2, -4), (4, -4), (-2, 0), (4, 0), (1, -7)]: cv.px(x + dx, y + dy, "4")       # hard-pixel lit stone

def walls(cv, W, H, top=44, side=20, bottom=12, seed=5):
    rnd = random.Random(seed)
    # --- top wall: cap + block face
    cv.rect(0, 0, W, 6, "3"); cv.rect(0, 0, W, 1, "4"); cv.rect(0, 5, W, 1, "1")
    for x in range(0, W, 24): cv.px(x, 1, "1"); cv.px(x, 2, "1"); cv.px(x, 3, "1"); cv.px(x, 4, "1")
    for r, yy in enumerate(range(6, top - 4, 10)):
        off = 0 if r % 2 == 0 else 14
        for xx in range(-off, W, 28):
            f = rnd.choice(["3", "3", "3", "2"])
            cv.rect(xx, yy, 28, 10, f); cv.rect(xx, yy, 27, 1, "4" if f == "3" else "3"); cv.rect(xx, yy + 8, 27, 1, "2" if f == "3" else "1")
            cv.rect(xx + 27, yy, 1, 10, "1"); cv.rect(xx, yy + 9, 28, 1, "1")
            if rnd.random() < 0.18:
                cx_, cy_ = xx + rnd.randint(3, 22), yy + 1
                for i in range(rnd.randint(4, 8)): cv.px(cx_ + (i // 2) * rnd.choice([0, 1]), cy_ + i, "1")
    cv.rect(0, top - 4, W, 3, "2"); cv.rect(0, top - 4, W, 1, "4"); cv.rect(0, top - 1, W, 1, "k")       # plinth course
    # hard foot shadow 7px (keeps slab seams readable inside it)
    for y in range(top, top + 7):
        for x in range(0, W):
            p = cv.get(x, y)[:3]
            if p != RGB64["k"]: cv.px(x, y, "1" if y < top + 6 or (x + y) % 2 else "1")
    for x in range(side, W, 2): cv.px(x, top + 7, "1")
    # --- side walls (top-down caps); left wall throws a 6px shadow onto the floor
    for x0, x1, inner in [(0, side, side), (W - side, W, W - side)]:
        cv.rect(x0, top - 4, x1 - x0, H - top + 4, "3")
        for yy in range(top, H, 16): cv.rect(x0, yy, x1 - x0, 1, "1"); cv.rect(x0 + 1, yy + 1, x1 - x0 - 2, 1, "4")
    cv.rect(side - 1, top - 4, 1, H, "1"); cv.rect(side, top, 1, H, "k")
    for y in range(top, H - bottom):
        for x in range(side + 1, side + 7):
            if cv.get(x, y)[:3] != RGB64["k"]: cv.px(x, y, "1")
    cv.rect(W - side, top - 4, 1, H, "4"); cv.rect(W - side - 1, top, 1, H, "k")         # right wall: lit inner edge
    cv.rect(W - side + 1, top - 4, 3, H, "4"); cv.rect(W - side + 4, top - 4, 1, H, "1")
    # --- bottom wall cap
    cv.rect(0, H - bottom, W, bottom, "3"); cv.rect(0, H - bottom, W, 1, "4"); cv.rect(0, H - bottom - 1, W, 1, "k")
    for x in range(0, W, 24): cv.rect(x, H - bottom + 2, 1, bottom - 2, "1")
    for x in range(10, W, 70): sconce(cv, x + 30, 26)
    col = broken_column(); col2 = broken_column(30, 12)
    for (x, y, c) in [(2, top - 22, col), (W - 21, top - 22, col), (2, H - 52, col2), (W - 21, H - 52, col2)]:
        cv.paste(c, x, y)
    for x, y in [(23, top + 9), (26, top + 11), (690, top + 12), (24, H - 20), (694, H - 24)]: cv.px(x, y, "3"); cv.px(x + 1, y, "2"); cv.px(x, y + 1, "1")

def export_tiles():
    d = os.path.join(HERE, "export", "tiles"); os.makedirs(d, exist_ok=True)
    rnd = random.Random(21); sheet = Cv(48 * 4 + 32 * 4 + 7, 32, bg="k"); x = 0; i = 0
    for w in [32, 32, 32, 32, 48, 48, 48, 48]:
        t = Cv(w, 32, bg="2"); slab(t, 0, 0, w, 32, rnd, fill=None); t.im.save(os.path.join(d, f"sanctum_slab_{w}x32_{i}.png"))
        sheet.paste(t.im, x, 0); x += w + 1; i += 1
    sheet.im.save(os.path.join(d, "sanctum_floor_tiles.png"))
    broken_column().save(os.path.join(d, "sanctum_broken_column.png"))
    return d
if __name__ == "__main__":
    print(export_tiles())
