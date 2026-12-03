"""v3_1_sanctum_gameplay_20x9.png — Shadow Sanctum arena, logical 720x324, 2x NEAREST -> 1440x648."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sanctum as SN
import gameplay as g2
from lib import *
from hero import hero
from monsters import wisp, boar, hexer, gargoyle, boar_king
from v31 import bomb_ember, toxic_shroom, mini_shroom, brazier, obelisk, rune_pillar
W, H = 720, 324; g2.W, g2.H = W, H
SP = {}
def sp(name, fn):
    if name not in SP: SP[name] = fn().render()
    return SP[name].copy()
def put3(cv, im, cx, by, hover=0, fl=False, sh="k"):
    if fl: im = flip(im)
    bb = im.getbbox(); w = bb[2] - bb[0]
    cv.ellipse(cx, by - 1, max(4, w * 0.38), max(1.6, w * 0.1), sh)
    cv.paste(im, cx - im.width // 2, by - bb[3] - hover)
def seg(cv, a, b, k, dash=(4, 3), under="k"):
    cv.line(a[0], a[1] + 1, b[0], b[1] + 1, under, dash=dash); cv.line(*a, *b, k, dash=dash)

def build(variant=""):
    cv = Cv(W, H, bg="2")
    SN.floor(cv, 20, 44, W - 20, H - 12)
    SN.rune_circle(cv, 360, 190, R=104, sq=0.46)
    SN.walls(cv, W, H)
    # ---------------- ground fx (kept on top of the quiet floor)
    cv.paste(FX("mud_bog", 4), 262, 262)
    # earth wall segment being rammed
    for i, st in enumerate(["intact", "cracked", "cracked", "broken"]): cv.paste(SPR("earthwall_" + st), 486, 196 + i * 15)
    # ---------------- resonance pillars: fire ACTIVE (being triggered), water COOLDOWN, earth ACTIVE
    put3(cv, sp("pw0", lambda: obelisk(False)), 120, 142)
    put3(cv, sp("pe1", lambda: rune_pillar(True)), 612, 150)
    # ---------------- hero water rune line passing through the fire brazier -> XL wind cyclone
    hx, hy = 236, 248
    bx, by = 336, 186
    cyc = FX("wind_cyclone_xl", 6); cv.paste(cyc, 412 - 70, 182 - 99)
    pts = [(hx + 15, hy - 36), (284, 196), (bx, by - 20), (384, 150), (422, 168)]
    for a, b in zip(pts, pts[1:]): seg(cv, a, b, "j")
    for p in pts[1:]: cv.paste(SPR("rune_node"), p[0] - 2, p[1] - 2)
    cv.paste(FX("rune_flash", 1), bx - 20, by - 50)
    put3(cv, sp("pf1", lambda: brazier(True)), bx, by)
    cv.text(bx - 21, by - 58, "FIRE+WATER", "t"); cv.text(bx - 9, by - 51, "=WIND", "s")
    # wisps sucked into the cyclone
    for x, y, fl, k in [(372, 112, 0, "void"), (452, 118, 1, "void"), (470, 170, 1, "fire"), (396, 204, 0, "void")]:
        put3(cv, sp("w" + k, lambda k=k: wisp(k)), x, y, hover=4, fl=fl)
    g2.dmg(cv, 452, 92, 18, "s"); g2.dmg(cv, 476, 146, 18, "s")
    # ---------------- bomb embers charging the earth wall (from the right)
    put3(cv, sp("bd", lambda: bomb_ember("dash")), 560, 228, hover=2, fl=True)
    put3(cv, sp("bd", lambda: bomb_ember("dash")), 594, 262, hover=2, fl=True)
    put3(cv, sp("bc", lambda: bomb_ember("charge")), 516, 252, hover=1); g2.bang(cv, 512, 212)
    cv.paste(FX("earth_hit", 3), 490, 224)
    # ---------------- toxic shroom + mini swarm in the mud
    put3(cv, sp("ts", toxic_shroom), 186, 300)
    for x, y, fl in [(142, 304, 0), (222, 288, 1), (230, 308, 0), (122, 282, 1)]: put3(cv, sp("ms", mini_shroom), x, y, fl=fl)
    for x, y, k in [(170, 258, "s"), (196, 252, "C"), (160, 248, "t"), (214, 262, "B"), (148, 240, "s"), (184, 240, "t")]: cv.px(x, y, k)
    # ---------------- older v3 roster
    put3(cv, sp("hx", hexer), 652, 228, fl=True)
    for t in (0.3, 0.55, 0.8): cv.paste(SPR("bullet"), 640 + (hx + 6 - 640) * t * 0.5 - 2, 206 + (hy - 22 - 206) * t * 0.5 - 2)
    put3(cv, sp("ga", gargoyle), 76, 206, hover=6)
    put3(cv, sp("bo", boar), 300, 292, fl=True); put3(cv, sp("bo", boar), 336, 284, fl=True); g2.dmg(cv, 312, 256, 9, "o"); put3(cv, sp("bo", boar), 64, 110)
    put3(cv, sp("bk", boar_king), 640, 300, fl=True)
    cv.rect(620, 250, 34, 4, "k"); cv.rect(621, 251, 26, 2, "H"); cv.rect(647, 251, 6, 2, "D")
    for x, y in [(268, 270), (290, 240), (440, 250), (560, 300)]: cv.paste(SPR("xp_gem"), x, y)
    # ---------------- hero
    cv.ring(hx, hy - 1, 19, 6, "g"); cv.ring(hx, hy - 1, 17, 5, "i", dash=(4, 3))
    put3(cv, sp("hero", lambda: hero("water", "cast")), hx, hy)
    # ---------------- HUD
    g2.ui_bar(cv, 2, 1, W - 4, 3, 0.71, "e", "w", "d", bg="3")
    cv.rect(4, 8, 19, 17, "k"); cv.frame(5, 9, 17, 15, "5"); cv.rect(6, 10, 15, 13, "1")
    cv.text(8, 11, "LV", "6", outline=None); cv.text(11, 16, "5", "W", font="5", outline=None)
    g2.ui_bar(cv, 27, 9, 104, 7, 0.78, "c", "d", "b", bg="a"); cv.text(30, 10, "HP", "W"); cv.text(129 - tw("78/100"), 10, "78/100", "W")
    g2.ui_bar(cv, 27, 19, 80, 5, 0.52, "h", "i", "g", bg="f", est=0.16, estk="j"); cv.text(110, 19, "34/66", "j")
    bx2 = 260; cv.text(bx2, 9, "SHADOW SANCTUM  ELITE: RUNE BOAR KING", "7"); g2.ui_bar(cv, bx2, 16, 200, 4, 0.66, "G", "H", "E", bg="D")
    for i, (lab, val) in enumerate([("KILL", "203"), ("WAVE", "4/9"), ("TIME", "2:37")]):
        cv.text(560 + i * 36, 9, lab, "5", outline=None); cv.text(560 + i * 36, 15, val, "W", font="5")
    cv.rect(W - 26, 8, 20, 18, "k"); cv.frame(W - 25, 9, 18, 16, "5"); cv.rect(W - 24, 10, 16, 14, "2"); cv.rect(W - 20, 13, 3, 8, "7"); cv.rect(W - 14, 13, 3, 8, "7")
    ex, ey = W - 34, int(H * 0.56)
    g2.element_button(cv, ex, ey - 38, "icon_fire", dimmed=True, key="1"); g2.element_button(cv, ex, ey, "icon_water", sel=True, key="2")
    g2.element_button(cv, ex, ey + 38, "icon_earth", dimmed=True, key="3")
    jx, jy = 60, 268
    cv.ring(jx, jy, 28, 28, "4"); cv.ring(jx, jy, 26, 26, "3", dash=(3, 2))
    kx, ky = jx + 8, jy - 6
    cv.ellipse(kx, ky, 10, 10, "k"); cv.ellipse(kx, ky, 9, 9, "5"); cv.ellipse(kx - 1, ky - 1, 7, 7, "6"); cv.ellipse(kx - 3, ky - 3, 3, 3, "7")
    path = os.path.join(PREV, f"v3_1_sanctum_gameplay_20x9{variant}.png")
    cv.im.convert("RGB").resize((W * 2, H * 2), Image.NEAREST).save(path)
    return qc(path, 2, cv)
if __name__ == "__main__":
    print(json.dumps(build()))
