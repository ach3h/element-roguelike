"""v3 monster roster (pxsculpt). T1 wisps 28x28, boar 34x28 | T2 hexer 34x38, gargoyle 40x34 |
T3 elite rune-armoured boar king 48x46 | T4 boss lava tri-element colossus 60x58. All 3/4 view."""
import math
from pxsculpt import Sprite
from ramps import *

def crack(S, pts, glow, core):
    """emissive crack: dark rim + glowing centre pixels along a polyline"""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for t in range(n + 1):
            x = round(x0 + (x1 - x0) * t / n); y = round(y0 + (y1 - y0) * t / n)
            S.px(x, y, glow if t % 3 else core)

# ------------------------------------------------------------------ T1 wisp 28x28 (void / fire / water)
WISP = {"void": (VOID, ["E", "G", "H", "pk", "W"], "pk"), "fire": (EMBER, LAVA, "w"), "water": (["f", "g", "h", "i", "j"], WATER, "W")}
def wisp(kind="void"):
    S = Sprite(28, 28); body, glow, hot = WISP[kind]
    # flowing smoke / flame tail trailing behind (left), two curls
    S.part("tail1", S.cap((10, 11), (2, 6), 4.6, 1.0), body, 0, bias=-0.05)
    S.part("tail2", S.cap((10, 16), (2, 20), 3.6, 0.8), body, 0, bias=-0.12)
    S.part("tail3", S.cap((6, 9), (1, 12), 1.6, 0.6), body, 1, bias=-0.1)
    S.part("body", S.ell(16, 13, 8.4, 8.0), body, 2, bulge=1.25)
    S.part("rim", S.ell(16, 13, 8.4, 8.0) & ~S.ell(15, 14, 7.8, 7.6), glow, 3, emissive=True, line=False, bias=0.4)
    S.part("crest1", S.poly([(14, 6), (17, 0), (19, 6)]), body, 2); S.part("crest2", S.poly([(20, 7), (25, 3), (23, 10)]), body, 2)
    # sharp slanted glowing eyes (3/4 view: near eye larger)
    EYE = {"void": ("H", "pk"), "fire": ("e", "w"), "water": ("s", "W")}[kind]
    S.pxs([(11, 10), (12, 10), (13, 11), (14, 11), (15, 12), (11, 11), (12, 12), (13, 13), (14, 13), (15, 13)], "k")
    S.pxs([(12, 11), (13, 12), (14, 12)], EYE[0]); S.px(13, 12, EYE[1])
    S.pxs([(18, 12), (19, 11), (20, 11), (21, 10), (22, 10), (23, 10), (18, 13), (19, 14), (20, 13), (21, 13), (22, 12), (23, 11)], "k")
    S.pxs([(19, 13), (19, 12), (20, 12), (21, 12), (21, 11), (22, 11)], EYE[0]); S.pxs([(20, 12), (21, 11)], EYE[1])
    S.pxs([(14, 17), (15, 18), (16, 18), (17, 18), (18, 18), (19, 17)], "k"); S.pxs([(16, 17), (17, 17)], glow[2])
    S.pxs([(21, 7), (22, 8), (12, 7)], hot)
    for (x, y), c in zip([(1, 3), (0, 9), (3, 23), (24, 23), (26, 16), (5, 25), (0, 16)], [2, 3, 2, 3, 2, 1, 3]): S.px(x, y, glow[c])
    return S

# ------------------------------------------------------------------ T1/T2 spined charging boar 34x28
def boar():
    S = Sprite(34, 28); FUR = ["k", "l", "m", "n", "o"]
    S.part("legFarB", S.cap((7, 19), (5, 25), 2.0, 1.6), FUR, 0, bias=-0.2)
    S.part("legFarF", S.cap((21, 20), (24, 25), 2.0, 1.6), FUR, 0, bias=-0.2)
    S.part("body", S.ell(14, 15, 11.5, 8.0, rot=-0.12), FUR, 2, bulge=1.1)
    S.part("belly", S.ell(15, 20, 8, 3.2), ["l", "m", "m", "n", "o"], 3, line=False, bias=-0.15)
    S.part("mane", S.poly([(3, 12), (8, 7), (16, 5), (23, 7), (25, 11), (18, 9), (10, 10)]), ["k", "l", "m", "n", "o"], 4)
    S.part("head", S.ell(25, 15, 6.2, 5.8), FUR, 5, bulge=1.1)
    S.part("snout", S.cap((28, 17), (32, 19), 2.8, 2.5), ["l", "m", "n", "o", "p"], 6)
    S.part("ear", S.poly([(22, 9), (24, 5), (26, 10)]), FUR, 7)
    S.part("legNearB", S.cap((10, 20), (11, 26), 2.4, 1.9), FUR, 8)
    S.part("legNearF", S.cap((24, 20), (27, 26), 2.4, 1.9), FUR, 8)
    for x in (11, 27): S.part(f"hoof{x}", S.rect(x - 2, 25, 4, 2), OBS, 9)
    # back spines (bone)
    for i, (x, y) in enumerate([(6, 9), (10, 6), (14, 4), (18, 4), (22, 6)]):
        S.part(f"spine{i}", S.poly([(x - 1, y + 2), (x - 3 + i % 2, y - 4), (x + 2, y + 1)]), BONE, 10)
    # tusks
    S.part("tusk", S.poly([(29, 20), (31, 21), (33, 16), (32, 15), (31, 18)]), BONE, 11)
    S.pxs([(32, 18), (33, 19)], "k"); S.px(31, 18, "k")       # nostril
    S.pxs([(25, 13), (26, 13)], "k"); S.px(26, 13, "H"); S.px(25, 14, "D")     # eye
    for x0 in range(5, 22, 4): S.carve("body", [(x0, 14), (x0 + 2, 17)])       # fur strokes
    S.carve("head", [(22, 17), (24, 19)])
    return S

# ------------------------------------------------------------------ T2 void hexer 34x38
def hexer():
    S = Sprite(34, 38)
    robe = ["k", "1", "D", "c2", "c3"]
    S.part("staff", S.cap((27, 9), (25, 36), 0.9, 0.9), FUR, 0)
    S.part("staffhook", S.cap((27, 9), (31, 5), 0.9) | S.cap((31, 5), (29, 1), 0.9), FUR, 0)
    S.part("crystal", S.poly([(27, 3), (29, 0), (31, 3), (29, 8)]), MAG, 1, emissive=True)
    S.part("robeBack", S.poly([(9, 14), (22, 13), (25, 34), (21, 37), (18, 34), (14, 37), (11, 34), (7, 36), (5, 30)]), robe, 2, folds=(1.15, 2.0, 0.1))
    S.part("robeFront", S.poly([(16, 15), (24, 14), (28, 33), (25, 31), (23, 35), (20, 32)]), robe, 4, folds=(1.2, 1.6, 0.2), bias=0.08)
    S.part("sash", S.poly([(10, 22), (24, 21), (24, 23), (10, 24)]), ["k", "a", "b", "c", "d"], 5, shape="cylx")
    S.part("hood", S.poly([(8, 10), (12, 3), (17, 0), (23, 3), (26, 9), (24, 16), (10, 17)]), robe, 6, bulge=1.1)
    S.part("hoodhole", S.ell(19, 10, 4.6, 4.4), ["k", "k", "k", "1", "1"], 7, line=False)
    S.part("sleeveF", S.cap((22, 15), (25, 22), 2.6, 2.3), robe, 8)
    S.part("handF", S.ell(25.5, 22.5, 1.7, 1.6), BONE, 9)
    S.part("sleeveB", S.cap((11, 15), (8, 23), 2.5, 2.2), robe, 3, bias=-0.1)
    S.part("handB", S.ell(7.5, 24, 1.6, 1.5), BONE, 3)
    # glowing eyes in the hood + mouth glow
    S.pxs([(17, 10), (18, 10)], "H"); S.px(18, 10, "pk"); S.pxs([(21, 10), (22, 10)], "H"); S.px(21, 10, "pk")
    S.pxs([(17, 9), (22, 9)], "E")
    S.pxs([(19, 13), (20, 13)], "D")
    # orbiting runes / dark sparks
    for (x, y), c in zip([(4, 20), (3, 26), (31, 12), (32, 20), (6, 14)], ["G", "E", "G", "E", "H"]): S.px(x, y, c)
    S.carve("robeBack", [(13, 25), (12, 34)]); S.carve("robeBack", [(18, 25), (18, 33)]); S.carve("robeFront", [(23, 18), (25, 30)])
    return S

# ------------------------------------------------------------------ T2 winged obsidian gargoyle 40x34
def gargoyle():
    S = Sprite(40, 34)
    S.part("wingB", S.poly([(14, 12), (6, 2), (1, 7), (1, 16), (4, 13), (5, 20), (8, 16), (10, 21), (15, 17)]), ["k", "u", "o1", "o2", "o3"], 0, bias=-0.1)
    S.part("wingF", S.poly([(24, 12), (31, 1), (38, 4), (39, 14), (36, 12), (35, 19), (32, 15), (29, 20), (25, 17)]), ["k", "u", "o1", "o2", "o3"], 1, bias=0.0)
    S.part("legB", S.cap((15, 23), (13, 29), 2.6, 2.0), OBS, 2, bias=-0.1)
    S.part("body", S.ell(20, 18, 7.0, 7.5), OBS, 3, facets=(5, 0.6))
    S.part("legF", S.cap((24, 23), (26, 29), 2.8, 2.2), OBS, 5)
    S.part("head", S.ell(21, 9, 5.2, 4.6), OBS, 6, bulge=1.1)
    S.part("jaw", S.poly([(18, 11), (26, 10), (25, 14), (19, 14)]), OBS, 7)
    S.part("hornB", S.poly([(17, 6), (13, 3), (12, 0), (16, 2), (19, 5)]), BONE, 5)
    S.part("hornF", S.poly([(23, 5), (25, 1), (29, 0), (27, 3), (25, 6)]), BONE, 8)
    S.part("armF", S.cap((25, 15), (29, 22), 2.2, 1.8), OBS, 8)
    S.part("armB", S.cap((15, 15), (12, 21), 2.0, 1.6), OBS, 2, bias=-0.1)
    for x, y in [(29, 23), (12, 22), (26, 30), (13, 30)]:
        S.pxs([(x - 1, y), (x, y + 1), (x + 1, y)], "iv")            # claws
    # wing bones (light struts) on membranes
    for pts in ([(14, 12), (6, 2)], [(13, 13), (1, 7)], [(12, 14), (4, 13)], [(12, 16), (8, 16)]): S.carve("wingB", pts, d=-1, bevel=False)
    for pts in ([(24, 12), (31, 1)], [(25, 12), (38, 4)], [(26, 13), (36, 12)], [(26, 15), (32, 15)]): S.carve("wingF", pts, d=-1, bevel=False)
    S.pxs([(20, 9), (21, 9)], "H"); S.px(21, 9, "pk"); S.pxs([(24, 9), (25, 9)], "H"); S.px(24, 9, "pk")
    S.pxs([(20, 12), (21, 13), (22, 12), (23, 13), (24, 12)], "iv")   # fangs
    S.carve("body", [(17, 16), (19, 20), (23, 20)], key="E"); S.px(20, 18, "G")
    return S

# ------------------------------------------------------------------ T3 elite rune-armoured boar king 48x46
def boar_king():
    S = Sprite(48, 46); FUR = ["k", "l", "m", "n", "o"]; k = 1.38; ox, oy = 0.5, 7
    P = lambda x, y: (ox + x * k, oy + y * k)
    def cap(p0, p1, r0, r1): return S.cap(P(*p0), P(*p1), r0 * k, r1 * k)
    def ell(cx, cy, rx, ry, rot=0): return S.ell(*P(cx, cy), rx * k, ry * k, rot)
    def poly(pts): return S.poly([P(*q) for q in pts])
    S.part("legFarB", cap((7, 19), (5, 25), 2.0, 1.6), FUR, 0, bias=-0.2)
    S.part("legFarF", cap((21, 20), (24, 25), 2.0, 1.6), FUR, 0, bias=-0.2)
    S.part("body", ell(14, 15, 11.5, 8.0, -0.12), FUR, 2, bulge=1.1)
    S.part("belly", ell(15, 20, 8, 3.2), ["l", "m", "m", "n", "o"], 3, line=False, bias=-0.15)
    # armour saddle over the back, gold trim, rune cracks
    S.part("saddle", poly([(2, 13), (6, 7), (15, 4), (22, 6), (23, 12), (20, 17), (10, 18), (3, 17)]), OBS, 4, facets=(6, 0.5))
    S.part("trim", poly([(3, 17), (10, 18), (20, 17), (20, 18.2), (10, 19.2), (3, 18.2)]), GOLD, 5, line=False)
    S.part("head", ell(25, 15, 6.2, 5.8), FUR, 6, bulge=1.1)
    S.part("helm", poly([(20, 10), (26, 8.5), (29.5, 11), (27, 13), (21, 13)]), OBS, 7, bias=0.1)
    S.part("snout", cap((28, 17), (32, 19), 2.8, 2.5), ["l", "m", "n", "o", "p"], 8)
    S.part("pauldron", ell(19.5, 13.5, 3.6, 3.2), OBS, 8, bulge=1.3)
    S.part("legNearB", cap((10, 20), (11, 26), 2.4, 1.9), FUR, 9)
    S.part("legNearF", cap((24, 20), (27, 26), 2.4, 1.9), FUR, 9)
    for x in (11, 27): S.part(f"greave{x}", poly([(x - 2.4, 22.5), (x + 2.2, 22.5), (x + 2.2, 27), (x - 2.4, 27)]), OBS, 10)
    for i, (x, y) in enumerate([(5, 9), (9, 6), (13, 4), (17, 4), (21, 6)]):
        S.part(f"spike{i}", poly([(x - 1.2, y + 2), (x - 2.5 + i % 2, y - 4.5), (x + 1.8, y + 1)]), BONE, 11)
    S.part("pspike", poly([(18.5, 11.5), (20, 7.5), (21, 11.5)]), BONE, 11)
    S.part("crown", poly([(21, 9), (21, 5), (22.5, 7), (24, 4), (25.5, 7), (27, 5), (28, 9.5)]), GOLD, 12)
    S.part("tusk", poly([(29, 20), (31, 21), (33.3, 15.5), (32.3, 15), (31, 18)]), BONE, 12)
    S.part("tusk2", poly([(27, 20), (28.5, 21), (29.5, 18), (28.5, 17.5)]), BONE, 11)
    S.pxs([(45, 31), (45, 32)], "k")                                       # nostril
    S.pxs([(34, 26), (35, 26), (36, 26)], "k"); S.px(35, 26, "e"); S.px(36, 26, "w"); S.px(35, 27, "c")   # eye
    S.px(33, 11, "H"); S.px(33, 12, "b")
    crack(S, [(6, 21), (11, 17), (15, 19), (20, 15)], "c", "e"); crack(S, [(22, 23), (26, 26), (29, 23)], "d", "w")
    crack(S, [(25, 18), (28, 20)], "c", "e"); S.pxs([(13, 41), (14, 41), (36, 41), (37, 41)], "c")
    for x0 in range(6, 26, 5): S.carve("body", [(x0, 29), (x0 + 2, 32)])
    return S

# ------------------------------------------------------------------ T4 boss: lava tri-element colossus 60x58
def colossus():
    S = Sprite(60, 58)
    lavarock = OBS
    S.part("legB", S.poly([(18, 38), (26, 38), (25, 52), (27, 56), (15, 56), (17, 50)]), lavarock, 0, facets=(5, 0.6), bias=-0.15)
    S.part("armB", S.cap((14, 20), (10, 34), 5.0, 4.0), lavarock, 1, facets=(5, 0.6), bias=-0.15)
    S.part("hammerHandle", S.cap((10, 37), (6, 47), 1.2, 1.2), FUR, 4)
    S.part("hammerHead", S.poly([(0, 45), (13, 44), (14, 56), (1, 57)]), OBS, 3, facets=(4, 0.5), bias=0.1)
    S.part("hammerRune", S.poly([(5, 47), (9, 47), (9, 54), (5, 54)]), WATER, 4, emissive=True, line=False)
    S.part("fistB", S.ell(10, 37, 4.6, 4.2), lavarock, 5, facets=(4, 0.6))
    S.part("torso", S.poly([(16, 14), (40, 12), (46, 24), (40, 40), (20, 41), (13, 28)]), lavarock, 6, facets=(6, 0.8))
    S.part("pelvis", S.poly([(20, 37), (40, 36), (39, 44), (22, 45)]), lavarock, 7, facets=(5, 0.5))
    S.part("legF", S.poly([(31, 40), (41, 40), (44, 51), (47, 56), (31, 56), (33, 50)]), lavarock, 8, facets=(5, 0.6))
    S.part("head", S.poly([(24, 6), (33, 4), (37, 9), (35, 15), (25, 15), (22, 10)]), lavarock, 9, facets=(4, 0.5))
    S.part("brow", S.poly([(23, 7), (34, 5), (35, 7), (24, 9)]), OBS, 10, bias=0.25)
    S.part("hornL", S.poly([(24, 7), (21, 1), (26, 5)]), BONE, 10); S.part("hornR", S.poly([(32, 5), (35, 0), (35, 6)]), BONE, 10)
    S.part("pauldronB", S.ell(17, 15, 7.5, 6.0), OBS, 10, bulge=1.2)
    S.part("pauldronF", S.ell(42, 15, 10.0, 7.5), OBS, 11, bulge=1.3, facets=(5, 0.5))
    for i, (x, y, dx) in enumerate([(36, 9, -1), (42, 7, 0), (48, 9, 1), (52, 13, 2)]):
        S.part(f"spike{i}", S.poly([(x - 2, y + 2), (x + dx, y - 6), (x + 2, y + 2)]), BONE, 12)
    S.part("spikeB", S.poly([(13, 11), (11, 4), (16, 10)]), BONE, 9)
    S.part("armF", S.cap((46, 22), (50, 37), 5.5, 4.5), lavarock, 13, facets=(5, 0.6))
    S.part("fistF", S.ell(51, 41, 7.0, 6.0), LAVA, 14, emissive=True)              # molten fist
    S.part("fistCrust", S.ell(51, 41, 7.0, 6.0) & ~S.ell(52, 42, 5.2, 4.4), lavarock, 15)
    S.part("core", S.ell(30, 26, 6.0, 6.0), ["k", "k", "k", "k", "k"], 16, flat=1)
    # tri-element core: fire / water / earth wedges with white centre
    for ang0, kk in ((-90, LAVA), (30, WATER), (150, EARTHG)):
        pts = [(30, 26)] + [(30 + 5.2 * math.cos(math.radians(a)), 26 + 5.2 * math.sin(math.radians(a))) for a in range(ang0 - 55, ang0 + 56, 22)]
        S.part(f"core{ang0}", S.poly(pts), kk, 17, emissive=True, line=False)
    S.px(30, 26, "W"); S.px(29, 25, "W")
    # cyclops eye
    S.pxs([(28, 9), (29, 9), (30, 9), (31, 9)], "k"); S.pxs([(29, 10), (30, 10)], "k"); S.pxs([(29, 9), (30, 9)], "e"); S.px(30, 9, "w")
    S.pxs([(27, 12), (32, 12)], "c")
    # lava veins
    crack(S, [(36, 26), (41, 22), (44, 26)], "c", "e"); crack(S, [(24, 26), (19, 30), (17, 27)], "c", "e")
    crack(S, [(30, 32), (29, 38), (32, 43)], "d", "e"); crack(S, [(36, 45), (38, 51), (37, 55)], "c", "d")
    crack(S, [(22, 44), (21, 50), (23, 54)], "b", "d"); crack(S, [(47, 27), (49, 33)], "c", "e")
    crack(S, [(38, 12), (44, 13), (47, 17)], "c", "e")
    for (x, y), c in zip([(55, 33), (57, 36), (53, 31), (45, 49), (58, 41)], ["e", "d", "w", "d", "c"]): S.px(x, y, c)
    return S

ROSTER = [("t1_wisp_void", lambda: wisp("void")), ("t1_wisp_fire", lambda: wisp("fire")), ("t1_wisp_water", lambda: wisp("water")),
          ("t1_boar", boar), ("t2_hexer", hexer), ("t2_gargoyle", gargoyle), ("t3_boar_king", boar_king), ("t4_colossus", colossus)]
if __name__ == "__main__":
    import os; os.makedirs("export/1x", exist_ok=True)
    for n, fn in ROSTER: fn().render().save(f"export/1x/{n}.png"); print(n)
