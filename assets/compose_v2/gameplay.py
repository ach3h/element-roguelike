"""v2_03_gameplay_20x9.png — logical 640x288 (20:9), 3x NEAREST -> 1920x864."""
from lib import *
W, H, S = 640, 288, 3
R = random.Random(7)

def floor(cv):
    names = ["floor_1"] * 40 + [f"floor_{i}" for i in range(2, 9)]
    for ty in range(0, H, 16):
        for tx in range(0, W, 16): cv.paste(TILE(R.choice(names)), tx, ty)

def top_wall(cv):
    for tx in range(0, W, 16):
        cv.paste(TILE("wall_top_mid"), tx, 0); cv.paste(TILE("wall_mid"), tx, 16)
    for x, n in [(176, "wall_banner_red"), (272, "wall_banner_blue"), (368, "wall_banner_green"), (528, "wall_banner_red")]:
        cv.paste(TILE(n), x, 16)
    for x, c in [(224, "red"), (448, "blue")]:
        cv.paste(TILE("wall_fountain_top_1"), x, 0); cv.paste(TILE(f"wall_fountain_mid_{c}_anim_f0"), x, 16)
        cv.paste(TILE(f"wall_fountain_basin_{c}_anim_f0"), x, 32)
    cv.rect(0, 32, W, 2, "1")                         # drop shadow under the wall face
    for x in range(0, W, 3): cv.px(x, 34, "1")

def column(cv, x, y):
    shadow(cv, x + 8, y + 48, 18); cv.paste(TILE("column"), x, y)

def ui_bar(cv, x, y, w, h, frac, fill, hi, lo, bg="1", est=None, estk=None):
    cv.rect(x - 1, y - 1, w + 2, h + 2, "k"); cv.rect(x, y, w, h, bg)
    fw = int(w * frac); cv.rect(x, y, fw, h, fill); cv.rect(x, y, fw, 1, hi); cv.rect(x, y + h - 1, fw, 1, lo)
    if est:
        ex = int(w * (frac - est))
        for xx in range(x + ex, x + fw):
            for yy in range(y, y + h):
                if (xx + yy) % 4 < 2: cv.px(xx, yy, estk)
        cv.rect(x + ex, y - 1, 1, h + 2, "W")

def octa(cv, cx, cy, r, edge, bg):
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            if abs(x) + abs(y) <= r * 1.42 and abs(x) <= r and abs(y) <= r:
                cv.px(cx + x, cy + y, bg)
    pts = [(cx - r + 4, cy - r), (cx + r - 4, cy - r), (cx + r, cy - r + 4), (cx + r, cy + r - 4), (cx + r - 4, cy + r), (cx - r + 4, cy + r), (cx - r, cy + r - 4), (cx - r, cy - r + 4)]
    for i in range(8): cv.line(*pts[i], *pts[(i + 1) % 8], edge)

def element_button(cv, cx, cy, icon, sel=False, dimmed=False, key="1"):
    if sel:
        octa(cv, cx, cy, 17, "k", "k"); octa(cv, cx, cy, 16, "j", "g"); octa(cv, cx, cy, 14, "i", "f")
    else:
        octa(cv, cx, cy, 15, "k", "k"); octa(cv, cx, cy, 14, "4" if not dimmed else "3", "1")
    im = SPR(icon)
    if dimmed: im = dim(im, 2)
    cv.paste(im, cx - im.width // 2, cy - im.height // 2)
    cv.text(cx + 9, cy + 9, key, "5" if dimmed else "7")

def bang(cv, x, y):
    for yy in range(5): cv.rect(x - 1, y + yy - 1, 3, 1, "k")
    cv.rect(x - 1, y - 1, 3, 7, "k"); cv.rect(x - 1, y + 6, 3, 3, "k")
    cv.rect(x, y, 1, 5, "H"); cv.px(x, y + 7, "H")

def dmg(cv, x, y, n, k="W"): cv.text(x, y, str(n), k)

def build():
    cv = Cv(W, H); floor(cv); top_wall(cv)
    # ---------------- props from 0x72 (CC0) + pxl rubble
    for x, y, n in [(20, 44, "skull"), (602, 48, "crate"), (586, 40, "crate"), (300, 262, "skull"), (150, 266, "floor_spikes_anim_f0")]:
        cv.paste(TILE(n), x, y)
    for x, y in [(104, 184), (420, 196), (520, 266), (60, 140), (250, 120)]:
        cv.paste(SPR("rubble"), x, y)
    column(cv, 16, 64); column(cv, 560, 30)

    # ---------------- zones (ground layer, bottom first)
    cv.paste(FX("mud_bog", 4), 336, 214)                       # water+earth: mud
    cv.paste(FX("water_pool", 3), 174, 204)                    # water pool
    # earth wall vertical line (left), damage states top->bottom
    for i, st in enumerate(["intact", "intact", "cracked", "broken", "collapse1"]):
        im = SPR("earthwall_" + st); cv.paste(im, 112, 78 + i * 15)
    # lava wall row (fire+earth): thicker, magma seams, then Pixelbolt glow/embers on top
    for i in range(5): cv.paste(SPR("lavawall"), 400 + i * 19, 56)
    cv.paste(FX("lava_wall_fx", 2), 397, 42)

    # ---------------- actors (y-sorted manually)
    m = SPR("mage_water_cast")   # FINAL hero H2, water active, casting
    # rune line being drawn (dashed, cold white-blue, dark under-shadow) with nodes + cross flash
    pts = [(274, 153), (306, 130), (336, 152), (306, 174), (291, 142)]
    for (a, b) in zip(pts, pts[1:]):
        cv.line(a[0], a[1] + 1, b[0], b[1] + 1, "k", dash=(4, 3)); cv.line(*a, *b, "j", dash=(4, 3))
    for p in pts[1:-1]: cv.paste(SPR("rune_node"), p[0] - 2, p[1] - 2)
    cv.paste(FX("rune_flash", 1), 291 - 20, 142 - 20)
    cv.paste(SPR("rune_node"), pts[-1][0] - 2, pts[-1][1] - 2)

    # fire wall (back row of flames behind enemies)
    cv.paste(FX("fire_wall", 2), 150, 44)
    burning = remap(SPR("slime"), lambda k: {"A": "b", "B": "c", "C": "e", "z": "a", "y": "a"}.get(k, k))
    for x, y in [(170, 96), (214, 100)]: put(cv, burning, x, y)
    dmg(cv, 164, 76, 12, "d"); dmg(cv, 212, 80, 12, "d")

    # wind cyclone (fire+water) pulling a ring of enemies
    cv.paste(FX("wind_cyclone", 6), 300, 30)
    for x, y, fl in [(318, 92), (380, 104), (352, 112)] and [(318, 92, 0), (382, 104, 1), (350, 116, 0)]:
        put(cv, SPR("slime"), x, y, fl=fl)
        for d in range(3): cv.px(x - 10 - d * 3 if not fl else x + 10 + d * 3, y - 5 - d, "s")
    put(cv, SPR("boar"), 336, 82)

    # earth-wall side: boars bashing the wall (one telegraphing a charge)
    put(cv, SPR("boar"), 92, 160, fl=True); put(cv, SPR("boar"), 88, 124, fl=True)
    cv.paste(FX("earth_hit", 3), 100, 118)
    put(cv, SPR("boar"), 186, 190, fl=True); bang(cv, 186, 164)
    cv.line(197, 186, 248, 174, "H", dash=(3, 3))
    for x, y in [(40, 110), (60, 176), (26, 160)]: put(cv, SPR("slime"), x, y)

    # water pool: slimes wading (slowed), XP gems
    for x, y in [(206, 236), (246, 228)]: put(cv, SPR("slime"), x, y, shad=False)
    for x, y in [(232, 196), (240, 200), (152, 214), (290, 184)]: cv.paste(SPR("xp_gem"), x, y)

    # mud bog: rooted slimes + vulnerable mark
    for x, y in [(372, 244), (408, 236)]:
        put(cv, SPR("slime_squash"), x, y, shad=False)
        for dx in (-5, -1, 4): cv.line(x + dx, y, x + dx + (1 if dx > 0 else -1), y - 3, "B")
    dmg(cv, 398, 216, 31, "e")

    # boar king (elite) slamming into lava wall
    bk = SPR("boar_king"); put(cv, bk, 456, 112)
    cv.rect(443, 87, 26, 4, "k"); cv.rect(444, 88, 17, 2, "H"); cv.rect(461, 88, 7, 2, "D")
    dmg(cv, 496, 76, 24, "d")

    # hexers + bullets aimed at the mage
    for x, y in [(520, 120), (480, 160)]: put(cv, SPR("hexer"), x, y, fl=True)
    for (x0, y0) in [(512, 106), (472, 146)]:
        for t in (0.25, 0.5, 0.72):
            bx, by = x0 + (268 - x0) * t, y0 + (160 - y0) * t
            cv.paste(SPR("bullet"), bx - 2, by - 2)
    for x, y in [(430, 186), (300, 230)]: put(cv, SPR("gargoyle"), x, y, fl=x > 300)

    # boss: elemental golem hit by the three-element cataclysm
    cv.paste(FX("cataclysm", 4), 548 - 64, 208 - 96 + 2)
    put(cv, SPR("golem"), 548, 208, shad=False)
    dmg(cv, 556, 150, 80, "e")

    # extra swarm pressure (Archvale-style density)
    for x, y in [(140, 262), (176, 276), (112, 244), (330, 272), (452, 270), (500, 250), (590, 268), (470, 222), (420, 150), (380, 176), (150, 130)]:
        put(cv, SPR("slime"), x, y, fl=x > 262)
    put(cv, SPR("boar"), 520, 280, fl=False); put(cv, SPR("gargoyle"), 590, 104, fl=True)
    for x, y in [(160, 150), (200, 140), (330, 200), (360, 190), (128, 210)]: cv.paste(SPR("xp_gem"), x, y)
    # player last (on top), small element aura dots
    cv.ring(262, 170, 15, 5, "g"); cv.ring(262, 170, 13, 4, "i", dash=(4, 3))   # water element ground ring (hard-edged)
    put(cv, m, 262, 172)
    put(cv, SPR("slime"), 236, 160)          # one slime close to the player

    # ---------------- HUD
    ui_bar(cv, 2, 1, W - 4, 3, 0.62, "e", "w", "d", bg="3")
    for x in range(34, W - 4, 32): cv.px(x, 2, "k")
    cv.rect(4, 8, 19, 17, "k"); cv.frame(5, 9, 17, 15, "5"); cv.rect(6, 10, 15, 13, "1")
    cv.text(8, 11, "LV", "6", outline=None); cv.text(11, 16, "4", "W", font="5", outline=None)
    ui_bar(cv, 27, 9, 104, 7, 0.86, "c", "d", "b", bg="a")
    cv.text(30, 10, "HP", "W"); t = "86/100"; cv.text(129 - tw(t), 10, t, "W")
    ui_bar(cv, 27, 19, 80, 5, 0.58, "h", "i", "g", bg="f", est=0.18, estk="j")
    cv.text(110, 19, "38/66", "j")
    # boss bar
    bx = 220; cv.text(bx, 9, "ELEMENTAL GOLEM", "7"); ui_bar(cv, bx, 16, 200, 4, 0.47, "G", "H", "E", bg="D")
    # top-right counters + pause
    cv.text(480, 9, "KILL", "5", outline=None); cv.text(480, 15, "128", "W", font="5")
    cv.text(516, 9, "WAVE", "5", outline=None); cv.text(516, 15, "3/9", "W", font="5")
    cv.text(552, 9, "TIME", "5", outline=None); cv.text(552, 15, "1:42", "W", font="5")
    cv.rect(614, 8, 20, 18, "k"); cv.frame(615, 9, 18, 16, "5"); cv.rect(616, 10, 16, 14, "2")
    cv.rect(620, 13, 3, 8, "7"); cv.rect(626, 13, 3, 8, "7")
    # floating joystick (left zone)
    jx, jy = 64, 232
    cv.ellipse(jx, jy, 28, 28, "1"); cv.ring(jx, jy, 28, 28, "4"); cv.ring(jx, jy, 26, 26, "3", dash=(3, 2))
    for dx, dy in ((0, -22), (0, 22), (-22, 0), (22, 0)): cv.px(jx + dx, jy + dy, "5")
    kx, ky = jx + 9, jy - 6
    cv.ellipse(kx, ky, 11, 11, "k"); cv.ellipse(kx, ky, 10, 10, "5"); cv.ellipse(kx - 1, ky - 1, 8, 8, "6"); cv.ellipse(kx - 3, ky - 3, 3, 3, "7")
    # element column (right, centred y~0.62H). Drawing in progress -> unselected keys dimmed.
    ex, ey = 614, 178
    element_button(cv, ex, ey - 36, "icon_fire", dimmed=True, key="1")
    element_button(cv, ex, ey, "icon_water", sel=True, key="2")
    element_button(cv, ex, ey + 36, "icon_earth", dimmed=True, key="3")
    return cv

if __name__ == "__main__":
    print(json.dumps(build().save("v2_03_gameplay_20x9.png", S)))
