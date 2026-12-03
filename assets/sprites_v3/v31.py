"""v3.1 expansion (pxsculpt, ER-64): bomb ember 30x30 (dash / charge), splitting toxic mushroom 34x34 + mini-shroom 20x22,
three elemental resonance pillars 32x44 (active / cooldown). 3/4 view, light from upper-left."""
import math, os
from pxsculpt import Sprite
from ramps import *
from monsters import crack

TOXCAP = ["k", "u", "D", "q", "r"]          # cap: shadow plum -> deep teal (hue shift cool->toxic)
STEM = ["u", "y", "z", "A", "B"]            # mossy stem: olive -> acid
GILL = ["k", "u", "v", "D", "E"]
ROCK = ["k", "2", "3", "4", "5"]            # dark temple stone (pillars) - deliberately low value
ROCKL = ["1", "3", "4", "5", "6"]
CHAR = ["k", "u", "o1", "o2", "o3"]         # scorched obsidian shell

def rays(S, cx, cy, spec, keys):
    for ang, r0, r1 in spec:
        c, s_ = math.cos(ang), math.sin(ang)
        for t in range(r0, r1 + 1):
            S.px(round(cx + c * t), round(cy + s_ * t), keys[0] if t > r1 - 2 else keys[1])

# ------------------------------------------------------------------ Bomb Ember 30x30
def bomb_ember(state="dash"):
    S = Sprite(30, 30)
    if state == "dash":
        # blazing tail trailing back-left, three tongues
        S.part("tail1", S.cap((14, 15), (2, 9), 5.2, 1.0), LAVA, 0, emissive=True, line=False, bias=0.1)
        S.part("tail2", S.cap((13, 18), (1, 22), 3.8, 0.8), LAVA, 0, emissive=True, line=False)
        S.part("tail3", S.cap((12, 12), (5, 4), 2.6, 0.6), EMBER, 1, emissive=True, line=False, bias=0.2)
        S.part("shell", S.ell(18, 16, 9.2, 8.6, 0.25), CHAR, 3, facets=(6, 0.5), bulge=1.3, bias=0.14)
        S.part("horn", S.poly([(17, 8), (21, 2), (23, 9)]), CHAR, 3)
        S.part("horn2", S.poly([(23, 10), (28, 7), (26, 13)]), CHAR, 3)
        S.part("jaw", S.ell(21, 21, 6, 3.6, 0.3), CHAR, 4, bias=-0.1)
        crack(S, [(10, 15), (13, 12), (15, 15), (17, 11)], "d", "e")
        crack(S, [(11, 19), (14, 18), (16, 20), (19, 19)], "d", "e"); crack(S, [(12, 10), (14, 8), (16, 9)], "c", "d"); crack(S, [(26, 16), (27, 19)], "d", "e"); crack(S, [(20, 8), (21, 10)], "d", "e")
        S.line(16, 22, 24, 21, "c"); S.pxs([(18, 22), (20, 22), (22, 21)], "e")              # molten grin
        for x, y in [(17, 13), (18, 13), (19, 14), (20, 14), (21, 15), (17, 14), (18, 16), (19, 16), (20, 16), (21, 16),
                     (23, 14), (24, 13), (25, 12), (26, 12), (23, 15), (24, 15), (25, 14), (26, 13)]: S.px(x, y, "k")
        S.pxs([(18, 14), (19, 15), (20, 15), (24, 14), (25, 13)], "w"); S.pxs([(19, 15), (24, 14), (20, 15)], "W"); S.pxs([(18, 15), (25, 13)], "e")
        for (x, y), k in zip([(1, 4), (3, 13), (0, 17), (4, 26), (7, 2), (2, 27), (9, 26), (0, 11)], "edcedcwd"): S.px(x, y, k)
        S.pxs([(26, 22), (27, 21)], "d")
    else:  # charge: swelling white-hot core, shell plates bursting, sharp fire spikes
        S.part("core", S.ell(15, 15, 9.6, 9.6), ["c", "d", "e", "w", "W"], 1, emissive=True, line=False, bias=-0.25)
        for i, (a0, a1) in enumerate([(0.2, 1.3), (1.6, 2.6), (2.9, 3.9), (4.2, 5.0), (5.3, 6.0)]):
            pts = [(15 + 10.4 * math.cos(a0), 15 + 10.4 * math.sin(a0)), (15 + 10.4 * math.cos(a1), 15 + 10.4 * math.sin(a1)),
                   (15 + 6.8 * math.cos(a1 - 0.1), 15 + 6.8 * math.sin(a1 - 0.1)), (15 + 6.8 * math.cos(a0 + 0.1), 15 + 6.8 * math.sin(a0 + 0.1))]
            S.part(f"plate{i}", S.poly(pts), CHAR, 3, bias=0.1)
        S.pxs([(11, 12), (12, 13), (13, 14), (12, 15), (19, 12), (18, 13), (17, 14), (18, 15)], "b")             # squeezed > < eyes
        S.pxs([(13, 18), (14, 19), (15, 19), (16, 19), (17, 18), (14, 18), (15, 18), (16, 18)], "b"); S.pxs([(15, 18)], "a")
        rays(S, 15, 15, [(a, 11, 14 if i % 2 else 13) for i, a in enumerate([k * math.pi / 6 + 0.26 for k in range(12)])], ["e", "d"])
        for x, y in [(1, 6), (28, 4), (27, 26), (2, 25), (15, 0), (29, 15), (0, 15), (15, 29)]: S.px(x, y, "w")
    return S

# ------------------------------------------------------------------ Splitting Toxic Mushroom 34x34 + Mini 20x22
def toxic_shroom():
    S = Sprite(34, 34)
    S.part("footB", S.ell(11, 30, 4, 2.6), STEM, 0, bias=-0.2)
    S.part("stem", S.cap((15, 28), (17, 19), 5.6, 4.6), STEM, 2, bulge=1.2)
    S.part("armB", S.cap((10, 21), (7, 25), 2.0, 1.6), STEM, 1, bias=-0.15)
    S.part("footF", S.ell(21, 31, 4.4, 2.6), STEM, 3)
    S.part("armF", S.cap((22, 21), (26, 24), 2.2, 1.8), STEM, 4)
    S.part("gills", S.ell(17, 14, 13, 3.0, -0.12), GILL, 5, line=False)
    S.part("cap", S.ell(16, 9.5, 15.5, 8.6, -0.12) & ~S.ell(17, 15.2, 13.5, 4.2, -0.12), TOXCAP, 6, bulge=1.5, bias=0.06)
    S.part("capTip", S.poly([(25, 4), (31, 2), (30, 8)]), TOXCAP, 6)
    for i, (x, y, r) in enumerate([(9, 6, 2.2), (17, 4, 1.8), (23, 8, 2.4), (13, 11, 1.4), (5, 11, 1.3), (28, 10, 1.2)]):
        S.part(f"spot{i}", S.ell(x, y, r, r * 0.8), ["A", "B", "C", "t", "W"] if i % 2 == 0 else ["q", "r", "s", "t", "t"], 7, emissive=True, line=False)
    for x in range(7, 28, 3): S.carve("gills", [(x, 13), (x + 1, 16)], key="k")
    # sly glowing eyes + smirk
    S.pxs([(16, 20), (17, 20), (18, 21), (19, 21), (16, 21), (17, 22), (18, 22), (21, 21), (22, 20), (23, 20), (21, 22), (22, 22), (23, 21)], "k")
    S.pxs([(17, 21), (18, 21), (22, 21)], "C"); S.pxs([(17, 21), (22, 21)], "t")
    S.pxs([(19, 25), (20, 26), (21, 26), (22, 26), (23, 25)], "k"); S.px(23, 24, "k")
    S.carve("stem", [(12, 22), (12, 28)]); S.carve("stem", [(15, 24), (15, 29)])
    for (x, y), k in zip([(3, 2), (8, 0), (29, 15), (2, 17), (31, 20), (13, 1), (32, 0)], "sCtBsBC"): S.px(x, y, k)
    return S

def mini_shroom(v=0):
    S = Sprite(20, 22); dx = 0
    S.part("legB", S.cap((7, 18), (5, 20), 1.6, 1.4), STEM, 0, bias=-0.2)
    S.part("stem", S.cap((9, 18), (10, 12), 4.0, 3.4), STEM, 2, bulge=1.2)
    S.part("legF", S.cap((12, 18), (14, 20), 1.7, 1.5), STEM, 3)
    S.part("gills", S.ell(10, 9.6, 7.4, 2.2, -0.2), GILL, 4, line=False)
    S.part("cap", S.ell(9.5, 6.6, 8.6, 5.6, -0.25) & ~S.ell(10.5, 10.6, 7.2, 2.6, -0.2), TOXCAP, 5, bulge=1.2)
    for i, (x, y, r) in enumerate([(6, 4, 1.5), (12, 3.4, 1.2), (14, 7, 1.1)]):
        S.part(f"spot{i}", S.ell(x, y, r, r * 0.85), ["A", "B", "C", "t", "W"] if i != 1 else ["q", "r", "s", "t", "t"], 6, emissive=True, line=False)
    S.pxs([(10, 13), (13, 13), (10, 14), (13, 14)], "k"); S.pxs([(11, 13), (14, 13)], "C")
    S.pxs([(11, 16), (12, 16), (13, 15)], "k")
    for (x, y), k in zip([(1, 1), (17, 1), (18, 12), (0, 12)], "sCts"): S.px(x, y, k)
    return S

# ------------------------------------------------------------------ Resonance pillars 32x44
def _plinth(S):
    S.part("base", S.poly([(3, 37), (29, 37), (31, 43), (1, 43)]), ROCK, 0, facets=(5, 0.4))
    S.part("step", S.poly([(6, 33), (26, 33), (27, 37.5), (5, 37.5)]), ROCKL, 1, bias=0.1)
    S.carve("base", [(1, 40), (31, 40)]); S.carve("base", [(10, 38), (9, 43)]); S.carve("base", [(22, 38), (23, 43)])

def brazier(active=True):
    S = Sprite(32, 44); _plinth(S)
    S.part("shaft", S.poly([(10, 22), (22, 22), (21, 34), (11, 34)]), ROCKL, 2, shape="cylx", bias=0.12)
    S.part("band", S.rect(9, 27, 14, 2), ROCK, 3, shape="cylx")
    S.part("bowl", S.poly([(3, 15), (29, 15), (25, 22), (7, 22)]), ROCKL, 4, shape="cylx", bulge=1.1, bias=0.12)
    S.part("lip", S.ell(16, 15, 13.5, 2.6), ROCK if not active else ["k", "a", "b", "c", "d"], 5, emissive=active, line=False)
    for x in (7, 13, 19, 25): S.carve("bowl", [(x, 17), (x - 1, 21)])
    S.carve("shaft", [(16, 23), (15, 33)])
    S.pxs([(14, 30), (15, 31), (17, 31), (18, 30), (16, 29)], "o1" if not active else "c")      # carved sigil
    if active:
        for i, (b, t, r) in enumerate([((16, 14), (15, 1), 6.2), ((10, 14), (7, 5), 3.4), ((22, 14), (25, 4), 3.6), ((13, 13), (12, 3), 2.2), ((20, 13), (21, 6), 2.2)]):
            S.part(f"flame{i}", S.cap(b, t, r, 0.6), LAVA if i in (0, 3) else EMBER[1:] + ["e"], 6 + (i == 0), emissive=True, line=False, bias=0.1 if i == 0 else -0.05)
        S.part("heart", S.cap((16, 13), (16, 8), 2.4, 1.0), ["e", "w", "W", "W", "W"], 8, emissive=True, line=False)
        for (x, y), k in zip([(4, 2), (27, 0), (29, 8), (2, 9), (19, 0), (11, 0)], "dewdec"): S.px(x, y, k)
        S.pxs([(4, 16), (5, 17), (27, 16), (26, 17)], "d")           # warm rim light on the bowl
    else:
        S.part("ash", S.ell(16, 14, 11, 2.2), ["k", "1", "2", "3", "4"], 6, line=False, bias=-0.1)
        S.pxs([(12, 13), (18, 14), (21, 13)], "a"); S.px(15, 13, "b")
        for x, y in [(15, 11), (16, 10), (16, 9), (15, 8), (14, 7), (14, 6), (15, 5), (16, 4), (17, 3), (20, 9), (21, 8), (21, 7), (20, 6), (19, 5)]:
            S.px(x, y, "6" if y > 6 else "5")
    return S

def obelisk(active=True):
    S = Sprite(32, 44); _plinth(S)
    S.part("body", S.poly([(9, 34), (23, 34), (21, 10), (11, 10)]), ROCKL, 2, facets=(7, 0.3), bias=0.15)
    S.part("face", S.poly([(17, 11), (21, 10), (23, 34), (18, 34)]), ROCK, 3, bias=-0.1)      # shaded side face
    S.part("cap", S.poly([(10, 10), (22, 10), (16, 3)]), ROCKL, 4)
    S.part("basin", S.ell(16, 35, 11, 2.6), ROCK, 4, line=False)
    rk, rc = (("h", "j") if active else ("1", "2"))
    for y in (14, 20, 26):
        S.pxs([(13, y), (14, y - 1), (15, y), (14, y + 1), (14, y + 2), (13, y + 3), (15, y + 3)], rk); S.px(14, y, rc)
    S.pxs([(19, 15), (19, 16), (20, 17), (19, 22), (20, 23), (19, 28), (20, 29)], "h" if active else "1")
    if active:
        S.part("pool", S.ell(16, 35, 10, 2.0), WATER, 5, emissive=True, line=False)
        S.part("crown", S.ell(16, 2.6, 4.2, 2.8), WATER, 6, emissive=True, line=False, bias=0.1)
        S.part("plume", S.cap((16, 9), (16, 1), 3.4, 2.2) | S.cap((15, 4), (9, 2), 1.4, 0.8) | S.cap((17, 4), (23, 2), 1.4, 0.8), WATER, 6, emissive=True, line=False, bias=0.05)
        S.part("stream", S.cap((15, 10), (14, 33), 1.3, 1.8), WATER, 6, emissive=True, line=False, bias=-0.1)
        S.part("arcL", S.cap((9, 3), (6, 8), 1.0, 0.8), WATER, 6, emissive=True, line=False); S.part("arcR", S.cap((23, 3), (26, 8), 1.0, 0.8), WATER, 6, emissive=True, line=False)
        S.pxs([(6, 11), (5, 14), (26, 11), (27, 15), (5, 20), (27, 22)], "i"); S.pxs([(5, 17), (27, 19)], "j")
        S.part("veil", S.poly([(13, 4), (19, 4), (20, 9), (12, 9)]), ["g", "h", "i", "i", "j"], 5, emissive=True, line=False, bias=-0.2)
        for (x, y), k in zip([(2, 33), (30, 32), (3, 30), (29, 29), (10, 0), (22, 1), (1, 35), (31, 36)], "jWijjiWj"): S.px(x, y, k)
        S.pxs([(11, 11), (12, 12)], "j")
    else:
        S.carve("body", [(12, 16), (14, 21), (13, 26)], d=2); S.carve("face", [(20, 24), (21, 30)], d=1)
        S.pxs([(14, 35), (17, 35), (19, 36)], "3"); S.pxs([(11, 33), (21, 33)], "5")
    return S

def rune_pillar(active=True):
    S = Sprite(32, 44); _plinth(S)
    S.part("rock", S.poly([(8, 34), (24, 34), (25, 20), (22, 9), (17, 6), (11, 9), (7, 18)]), ROCKL, 2, facets=(5, 0.9), bulge=1.1, bias=0.15)
    S.part("chip", S.poly([(19, 7), (23, 4), (24, 10)]) if not active else S.poly([(17, 6), (22, 9), (19, 10)]), ROCKL, 2, facets=(4, 0.6))
    rk = ("e", "w", "p") if active else ("m", "n", "l")
    crack(S, [(12, 12), (14, 16), (12, 20), (15, 24), (13, 29)], rk[0], rk[1])
    crack(S, [(18, 14), (20, 18), (19, 22)], rk[2], rk[0]); S.pxs([(17, 27), (18, 26), (19, 27), (18, 28)], rk[0])
    if active:
        for i, (x, y, r) in enumerate([(26, 6, 2.6), (5, 12, 2.2), (27, 17, 1.8), (16, 1.8, 1.6)]):
            S.part(f"float{i}", S.poly([(x - r, y), (x - r * 0.3, y - r * 0.9), (x + r, y - r * 0.4), (x + r * 0.6, y + r * 0.8), (x - r * 0.4, y + r * 0.7)]), ROCKL, 4)
        for (x, y), k in zip([(26, 10), (5, 15), (27, 20), (16, 4)], "pope"): S.px(x, y, k)
        for (x, y), k in zip([(3, 28), (29, 26), (10, 4), (22, 1)], "epwe"): S.px(x, y, k)
        S.pxs([(9, 33), (23, 33)], "p")
    else:
        for i, (x, y, r) in enumerate([(27, 40, 2.2), (4, 41, 1.8)]):
            S.part(f"fallen{i}", S.ell(x, y, r, r * 0.75), ROCK, 5)
        S.carve("rock", [(21, 12), (23, 19), (21, 25)], d=2)
    return S

ROSTER31 = [("t2_bomb_ember_dash", lambda: bomb_ember("dash")), ("t2_bomb_ember_charge", lambda: bomb_ember("charge")),
            ("t2_toxic_shroom", toxic_shroom), ("t1_mini_shroom", mini_shroom),
            ("pillar_fire_active", lambda: brazier(True)), ("pillar_fire_cooldown", lambda: brazier(False)),
            ("pillar_water_active", lambda: obelisk(True)), ("pillar_water_cooldown", lambda: obelisk(False)),
            ("pillar_earth_active", lambda: rune_pillar(True)), ("pillar_earth_cooldown", lambda: rune_pillar(False))]
if __name__ == "__main__":
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export", "1x"); os.makedirs(d, exist_ok=True)
    pd = os.path.join(os.path.dirname(d), "pillars"); os.makedirs(pd, exist_ok=True)
    for n, fn in ROSTER31:
        im = fn().render(); im.save(os.path.join(d, n + ".png"))
        if n.startswith("pillar"): im.save(os.path.join(pd, n + ".png"))
        print(n)
