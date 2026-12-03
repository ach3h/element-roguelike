"""v3_gameplay_mockup_20x9.png — logical 720x324 (20:9), 2x NEAREST -> 1440x648. v3 pxsculpt sprites on 0x72 tiles + Pixelbolt FX."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "compose_v2")); sys.path.insert(0, HERE)
import lib
from palette64 import RGB64
lib.RGB.update(RGB64)                       # ER-64 = ER-48 + v3 extras
import gameplay as g2
from lib import *
from hero import hero
from monsters import wisp, boar, hexer, gargoyle, boar_king, colossus
W, H = 720, 324; g2.W, g2.H = W, H
SP = {}
def sp(name, fn):
    if name not in SP: SP[name] = fn().render()
    return SP[name].copy()
def put3(cv, im, cx, by, hover=0, fl=False):
    if fl: im = flip(im)
    bb = im.getbbox(); w = bb[2] - bb[0]
    cv.ellipse(cx, by - 1, max(4, w * 0.38), max(1.6, w * 0.1), "1")
    cv.paste(im, cx - im.width // 2, by - bb[3] - hover)

def build():
    cv = Cv(W, H); g2.R.seed(7); g2.floor(cv); g2.top_wall(cv)
    for x, y, n in [(20, 46, "skull"), (690, 48, "crate"), (672, 40, "crate"), (330, 300, "skull")]: cv.paste(TILE(n), x, y)
    for x, y in [(104, 214), (470, 220), (580, 300), (60, 160), (270, 140)]: cv.paste(SPR("rubble"), x, y)
    g2.column(cv, 16, 70); g2.column(cv, 640, 30)
    # ---------------- ground zones
    cv.paste(FX("mud_bog", 4), 380, 248); cv.paste(FX("water_pool", 3), 170, 236)
    for i, st in enumerate(["intact", "intact", "cracked", "broken", "collapse1"]): cv.paste(SPR("earthwall_" + st), 120, 84 + i * 15)
    for i in range(5): cv.paste(SPR("lavawall"), 470 + i * 19, 56)
    cv.paste(FX("lava_wall_fx", 2), 467, 42)
    # ---------------- rune line from the hero's sigil (drawn before actors so sprites stay readable)
    hx, hy = 300, 206
    pts = [(hx + 15, hy - 36), (hx + 52, hy - 62), (hx + 86, hy - 36), (hx + 52, hy - 12), (hx + 34, hy - 46)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1] + 1, b[0], b[1] + 1, "k", dash=(4, 3)); cv.line(*a, *b, "j", dash=(4, 3))
    for p in pts[1:]: cv.paste(SPR("rune_node"), p[0] - 2, p[1] - 2)
    cv.paste(FX("rune_flash", 1), 335 - 20, 166 - 20)
    # ---------------- fire wall + burning wisps
    cv.paste(FX("fire_wall", 2), 160, 48)
    for x, y in [(186, 112), (236, 116)]: put3(cv, sp("wf", lambda: wisp("fire")), x, y, hover=4)
    g2.dmg(cv, 180, 80, 12, "d"); g2.dmg(cv, 232, 84, 12, "d")
    # ---------------- wind cyclone pulling void wisps
    cv.paste(FX("wind_cyclone", 6), 360, 34)
    for x, y, fl in [(372, 96, 0), (440, 110, 1), (404, 122, 0)]: put3(cv, sp("wv", lambda: wisp("void")), x, y, hover=4, fl=fl)
    # ---------------- boars at the earth wall, one telegraphing a charge at the hero
    put3(cv, sp("boar", boar), 98, 180, fl=False); put3(cv, sp("boar", boar), 92, 140)
    cv.paste(FX("earth_hit", 3), 108, 132)
    put3(cv, sp("boar", boar), 214, 214); g2.bang(cv, 220, 180); cv.line(232, 208, 282, 200, "H", dash=(3, 3))
    for x, y in [(44, 120), (40, 200), (60, 250)]: put3(cv, sp("ww", lambda: wisp("water")), x, y, hover=4)
    # ---------------- mud / water victims
    for x, y in [(210, 266), (256, 262)]: put3(cv, sp("ww", lambda: wisp("water")), x, y, hover=3)
    for x, y in [(410, 278), (452, 270)]: put3(cv, sp("boar", boar), x, y)
    g2.dmg(cv, 440, 244, 31, "e")
    # ---------------- elite boar king at the lava wall
    put3(cv, sp("bk", boar_king), 520, 134, fl=True)
    cv.rect(500, 84, 34, 4, "k"); cv.rect(501, 85, 22, 2, "H"); cv.rect(523, 85, 10, 2, "D"); g2.dmg(cv, 548, 92, 24, "d")
    # ---------------- hexers + gargoyle + bullets
    for x, y in [(588, 150), (556, 196)]: put3(cv, sp("hx", hexer), x, y, fl=True)
    for (x0, y0) in [(574, 120), (540, 168)]:
        for t in (0.25, 0.5, 0.72):
            cv.paste(SPR("bullet"), x0 + (hx + 6 - x0) * t - 2, y0 + (hy - 22 - y0) * t - 2)
    put3(cv, sp("ga", gargoyle), 470, 200, hover=6, fl=True); put3(cv, sp("ga", gargoyle), 660, 110, hover=6, fl=True)
    # ---------------- boss colossus under the cataclysm
    cv.paste(FX("cataclysm", 4), 628 - 64, 286 - 96 + 2)
    put3(cv, sp("co", colossus), 628, 288, fl=True); g2.dmg(cv, 620, 214, 80, "e")
    for x, y in [(160, 300), (520, 300), (700, 296), (340, 312)]: put3(cv, sp("wv", lambda: wisp("void")), x, y, hover=4)
    for x, y in [(180, 170), (226, 160), (360, 230), (390, 220), (130, 236)]: cv.paste(SPR("xp_gem"), x, y)
    # ---------------- hero (on top) with water ground ring
    cv.ring(hx, hy - 1, 19, 6, "g"); cv.ring(hx, hy - 1, 17, 5, "i", dash=(4, 3))
    put3(cv, sp("hero", lambda: hero("water", "cast")), hx, hy)
    # ---------------- HUD (v2 layout, re-anchored to 720 wide)
    g2.ui_bar(cv, 2, 1, W - 4, 3, 0.62, "e", "w", "d", bg="3")
    for x in range(34, W - 4, 32): cv.px(x, 2, "k")
    cv.rect(4, 8, 19, 17, "k"); cv.frame(5, 9, 17, 15, "5"); cv.rect(6, 10, 15, 13, "1")
    cv.text(8, 11, "LV", "6", outline=None); cv.text(11, 16, "4", "W", font="5", outline=None)
    g2.ui_bar(cv, 27, 9, 104, 7, 0.86, "c", "d", "b", bg="a"); cv.text(30, 10, "HP", "W"); cv.text(129 - tw("86/100"), 10, "86/100", "W")
    g2.ui_bar(cv, 27, 19, 80, 5, 0.58, "h", "i", "g", bg="f", est=0.18, estk="j"); cv.text(110, 19, "38/66", "j")
    bx = 260; cv.text(bx, 9, "LAVA TRI-ELEMENT COLOSSUS", "7"); g2.ui_bar(cv, bx, 16, 200, 4, 0.47, "G", "H", "E", bg="D")
    for i, (lab, val) in enumerate([("KILL", "128"), ("WAVE", "3/9"), ("TIME", "1:42")]):
        cv.text(560 + i * 36, 9, lab, "5", outline=None); cv.text(560 + i * 36, 15, val, "W", font="5")
    cv.rect(W - 26, 8, 20, 18, "k"); cv.frame(W - 25, 9, 18, 16, "5"); cv.rect(W - 24, 10, 16, 14, "2"); cv.rect(W - 20, 13, 3, 8, "7"); cv.rect(W - 14, 13, 3, 8, "7")
    jx, jy = 66, 262
    cv.ellipse(jx, jy, 30, 30, "1"); cv.ring(jx, jy, 30, 30, "4"); cv.ring(jx, jy, 28, 28, "3", dash=(3, 2))
    kx, ky = jx + 9, jy - 6
    cv.ellipse(kx, ky, 11, 11, "k"); cv.ellipse(kx, ky, 10, 10, "5"); cv.ellipse(kx - 1, ky - 1, 8, 8, "6"); cv.ellipse(kx - 3, ky - 3, 3, 3, "7")
    ex, ey = W - 26, int(H * 0.62)
    g2.element_button(cv, ex, ey - 38, "icon_fire", dimmed=True, key="1"); g2.element_button(cv, ex, ey, "icon_water", sel=True, key="2")
    g2.element_button(cv, ex, ey + 38, "icon_earth", dimmed=True, key="3")
    path = os.path.join(PREV, "v3_gameplay_mockup_20x9.png")
    cv.im.convert("RGB").resize((W * 2, H * 2), Image.NEAREST).save(path)
    return qc(path, 2, cv)
if __name__ == "__main__":
    print(json.dumps(build()))
