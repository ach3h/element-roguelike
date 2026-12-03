"""v3 hero — H2 rune-mask warlock, 36x40, 3/4 view facing right. States: fire / water / earth idle, water cast."""
from pxsculpt import Sprite
from ramps import *
W, H = 36, 40

def orb(S, cx, cy, r, el, z, active):
    S.part(f"orb_{el}", S.ell(cx, cy, r, r), ELEM[el], z, emissive=True, line=False)
    S.px(cx - r // 2, cy - r // 2, "W")
    if active:
        k = ELEM[el]
        if el == "fire":
            S.pxs([(cx, cy - r - 2), (cx + 1, cy - r - 3), (cx - 2, cy - r - 1)], k[3]); S.px(cx + 2, cy - r - 1, k[2])
        elif el == "water":
            S.pxs([(cx - r - 1, cy + 1), (cx + r + 1, cy - 1), (cx, cy + r + 2)], k[3]); S.px(cx + 1, cy + r + 3, k[2])
        else:
            S.pxs([(cx - r - 2, cy), (cx + r + 1, cy + 2), (cx - 1, cy + r + 2)], "o"); S.px(cx + r + 2, cy + 1, "m")

def hero(el="water", pose="idle"):
    S = Sprite(W, H); cast = pose == "cast"
    # ---------------- orbs: two inactive small ones behind, the active one big and in front
    others = [e for e in ("fire", "water", "earth") if e != el]
    if not cast:
        orb(S, 8, 9, 2, others[0], 0, False); orb(S, 12, 3, 2, others[1], 0, False)
    else:
        orb(S, 5, 5, 2, others[0], 0, False); orb(S, 14, 2, 2, others[1], 0, False)
    # ---------------- back cape (far side), flaring left/back
    if not cast:
        back = [(13, 14), (20, 13), (21, 30), (17, 37), (14, 34), (11, 38), (8, 34), (5, 37), (4, 31), (7, 22)]
    else:
        back = [(14, 13), (20, 13), (20, 28), (14, 33), (11, 30), (7, 33), (3, 28), (1, 30), (2, 22), (6, 17)]
    S.part("backcape", S.poly(back), CLOAK, 1, folds=(1.1, 2.2, 0.15), bias=-0.12)
    # ---------------- legs / boots
    S.part("legL", S.cap((17, 29), (16, 37), 2.2, 2.0), TUNIC, 2)
    S.part("legR", S.cap((22, 29), (23, 37), 2.3, 2.2), TUNIC, 3)
    S.part("bootL", S.poly([(13, 35), (18, 35), (19, 38), (13, 38)]), OBS, 4)
    S.part("bootR", S.poly([(21, 35), (26, 35), (27, 38), (21, 38)]), OBS, 4)
    # ---------------- torso tunic + belt with element vials
    S.part("torso", S.poly([(15, 15), (25, 14), (26, 30), (14, 30)]), ["k", "f", "I", "J", "K"], 5, folds=(1.3, 0.9, 0.0))
    S.part("belt", S.poly([(14, 23), (26, 22), (26, 25), (14, 26)]), FUR, 6, shape="cylx")
    S.part("buckle", S.rect(19, 22, 3, 3), GOLD, 7)
    for i, (x, e) in enumerate([(15, "fire"), (23, "water"), (25, "earth")]):
        S.part(f"vial{i}", S.rect(x, 25, 2, 3), ELEM[e], 8, emissive=True); S.px(x, 25, "iv"); S.px(x + 1, 25, "iv")
    # ---------------- front cape panel (near side) with gold trim
    if not cast:
        front = [(23, 13), (28, 14), (30, 22), (29, 33), (27, 31), (25, 34), (24, 27)]
    else:
        front = [(23, 13), (28, 13), (31, 18), (33, 24), (30, 25), (31, 30), (27, 27), (25, 29), (24, 22)]
    fm = S.poly(front); S.part("frontcape", fm, CLOAK, 9, folds=(1.2, 1.8, 0.25))
    # ---------------- collar: tall on the near (right) side, low on the far side
    S.part("collarR", S.poly([(22, 6), (26, 5), (28, 13), (24, 16), (22, 14)]), CLOAK, 10, bias=0.05)
    S.part("collarL", S.poly([(12, 13), (16, 12), (18, 16), (13, 17)]), CLOAK, 10)
    S.part("trimR", S.poly([(26, 5), (27, 5), (29, 13), (28, 14)]), GOLD, 11, line=False)
    S.part("trimL", S.poly([(12, 13), (16, 12), (16, 13), (12, 14)]), GOLD, 11, line=False)
    # ---------------- head: dark swept hair, ivory rune half-mask, glowing eye slit
    S.part("hair", S.poly([(13, 4), (18, 1), (24, 3), (25, 8), (23, 13), (15, 14), (12, 9)]), HAIR, 6)
    S.part("fringe", S.poly([(21, 2), (26, 4), (27, 8), (24, 10)]), HAIR, 12)
    S.part("mask", S.ell(21.2, 9.6, 3.8, 4.6), IVORY, 11, bulge=1.3)
    S.part("shadowface", S.poly([(15, 8), (18, 7), (18, 14), (15, 13)]), ["k", "k", "1", "1", "2"], 10, line=False)
    S.part("crest", S.poly([(19, 4), (21, 1), (23, 4), (21, 6)]), GOLD, 13)
    k = ELEM[el]
    # eye slit across the mask (dark recess + element glow), second eye glinting in the shadowed half
    S.line(18, 9, 24, 9, "k"); S.line(19, 10, 23, 10, "k"); S.line(19, 9, 23, 9, k[2]); S.pxs([(20, 9), (21, 9)], k[4]); S.px(22, 9, k[3])
    S.px(16, 10, k[3]); S.px(17, 10, k[2])
    # gold rune marks on the mask
    S.pxs([(22, 6), (23, 7), (22, 7)], "g3"); S.pxs([(21, 12), (22, 13), (23, 12), (22, 11)], "g2"); S.px(22, 12, "e")
    # ---------------- far arm + active orb in the left hand
    if not cast:
        S.part("armL", S.cap((14, 16), (11, 24), 2.4, 2.0), CLOAK, 8, bias=-0.05)
        S.part("handL", S.ell(10.5, 25, 1.8, 1.6), OBS, 9)
        orb(S, 6, 21, 4, el, 14, True)
    else:
        S.part("armL", S.cap((14, 16), (9, 19), 2.4, 2.0), CLOAK, 8)
        S.part("handL", S.ell(8, 19, 1.8, 1.6), OBS, 9)
        orb(S, 6, 12, 4, el, 14, True)
    # ---------------- near arm + rune staff
    if not cast:
        S.part("staff", S.cap((32, 11), (32, 38), 0.9, 0.9), OBS, 15)
        S.part("ring1", S.rect(31, 21, 3, 1), GOLD, 16, line=False); S.part("ring2", S.rect(31, 31, 3, 1), GOLD, 16, line=False)
        S.part("armR", S.cap((27, 15), (30, 21), 2.4, 2.0), CLOAK, 14)
        S.part("handR", S.ell(31.5, 22.5, 1.8, 1.8), OBS, 17)
        S.part("sigilring", S.ell(32, 7, 3.4, 3.8) & ~S.ell(32, 7, 2.0, 2.4), GOLD, 15)
        S.part("sigil", S.poly([(32, 4), (34, 7), (32, 10), (30, 7)]), ELEM[el], 16, emissive=True, line=False)
        S.px(32, 5, "W")
    else:
        S.part("staff", S.cap((25, 34), (31, 8), 0.9, 0.9), OBS, 15)
        S.part("armR", S.cap((27, 15), (29, 18), 2.4, 2.0), CLOAK, 14)
        S.part("handR", S.ell(29.0, 19.0, 1.9, 1.9), OBS, 17)
        S.part("sigilring", S.ell(32, 5, 3.4, 3.8) & ~S.ell(32, 5, 2.0, 2.4), GOLD, 15)
        S.part("sigil", S.poly([(32, 2), (34, 5), (32, 8), (30, 5)]), ELEM[el], 16, emissive=True, line=False)
        S.px(32, 3, "W")
        # drawn light-arc (rune stroke) trailing from the sigil
        for (x, y) in [(35, 8), (35, 10), (34, 12), (34, 14), (35, 16), (35, 18)]: S.px(x, y, k[3])
        S.pxs([(35, 12), (33, 16)], k[4]); S.px(34, 20, k[2])
    # ---------------- cloth fold creases
    S.carve("backcape", [(9, 26), (8, 33)] if not cast else [(7, 22), (4, 27)]); S.carve("backcape", [(14, 26), (13, 33)] if not cast else [(11, 21), (9, 29)])
    S.carve("frontcape", [(26, 18), (27, 30)] if not cast else [(27, 17), (30, 23)])
    S.carve("torso", [(18, 16), (18, 21)])
    # hem embers / mist trailing (element particles)
    pts = [(4, 36), (2, 33), (6, 39)] if not cast else [(0, 25), (2, 33), (5, 36), (0, 31)]
    for i, p in enumerate(pts): S.px(*p, k[3 if i % 2 else 2])
    return S

STATES = [("fire", "idle"), ("water", "idle"), ("earth", "idle"), ("water", "cast")]
if __name__ == "__main__":
    import os
    os.makedirs("export/1x", exist_ok=True)
    for el, pose in STATES:
        hero(el, pose).render().save(f"export/1x/hero_{el}_{pose}.png")
