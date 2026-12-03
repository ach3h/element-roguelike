"""v2_01_sprites_pxl.png and v2_02_vfx_pixelbolt.png (4x NEAREST)."""
from lib import *
R = random.Random(3)
def tiles(cv, x, y, w, h):
    names = ["floor_1"] * 30 + [f"floor_{i}" for i in range(2, 9)]
    for ty in range(y, y + h, 16):
        for tx in range(x, x + w, 16):
            t = TILE(R.choice(names)).crop((0, 0, min(16, x + w - tx), min(16, y + h - ty))); cv.paste(t, tx, ty)
def panel(cv, x, y, w, h, title, sub=None, floor=True):
    cv.rect(x - 1, y - 1, w + 2, h + 2, "k")
    if floor: tiles(cv, x, y, w, h)
    else: cv.rect(x, y, w, h, "1")
    cv.rect(x, y, w, 9, "1"); cv.rect(x, y + 9, w, 1, "k")
    cv.text(x + 3, y + 2, title, "7", outline=None)
    if sub: cv.text(x + w - 3 - tw(sub), y + 2, sub, "5", outline=None)

# ===================================================================== 01 sprites
def sprites():
    W, H = 400, 304; cv = Cv(W, H, "2")
    cv.text(4, 4, "V2 SPRITES - CLAUDE-PXL .PX.JS - ER-48 HUE-SHIFTED RAMPS", "W", outline="k")
    # palette ramps
    panel(cv, 4, 14, 392, 30, "ER-48 PALETTE", "48 COLORS", floor=False)
    x = 8
    for r in ["k1234567", "Ww", "abcde", "fghij", "lmnop", "qrst", "uv", "xyzABC", "DEGH", "IJKL", "MNO"]:
        for k in r: cv.rect(x, 27, 6, 12, k); cv.frame(x, 27, 6, 12, "k") if k != "k" else None; x += 7
        x += 3
    # heroes: FINAL = H2 rune-mask warlock (idle x3 elements + cast x3)
    panel(cv, 4, 50, 392, 62, "PLAYER FINAL  H2 RUNE-MASK WARLOCK", "24X28 / 26X30 OUTLINED")
    for i, (el, pose) in enumerate([(e, p) for p in ("", "_cast") for e in ("fire", "water", "earth")]):
        cx = 28 + i * 40 + (12 if i >= 3 else 0)
        put(cv, SPR(f"mage_{el}{pose}"), cx, 104)
        lab = el.upper() if not pose else "CAST"
        cv.text(cx - tw(lab) // 2, 105, lab, {"fire": "d", "water": "i", "earth": "o"}[el], outline="k")
    cv.text(274, 86, "|", "5", outline=None) if False else None
    cv.text(160, 60, "", "7")
    cv.text(272, 62, "ACTIVE ORB BIGGER", "6", outline=None); cv.text(272, 70, "3-ORB HALO ON BACK", "6", outline=None)
    cv.text(272, 78, "MASK EYE-SLIT GLOW", "6", outline=None); cv.text(272, 86, "SIGIL ROD DRAWS LINE", "6", outline=None)
    O = 66
    # monsters
    panel(cv, 158, 50 + O, 238, 66, "CORE MONSTERS", "1X SIZE")
    for x, n, lab in [(176, "slime", "SLIME"), (210, "boar", "BOAR"), (244, "hexer", "HEXER"), (282, "gargoyle", "GARGOYLE"), (346, "boar_king", "BOAR KING")]:
        put(cv, SPR(n), x, 102 + O, fl=False); cv.text(x - tw(lab) // 2, 106 + O, lab, "6", outline="k")
    # boss + variants
    panel(cv, 4, 50 + O, 148, 182, "BOSS  ELEMENTAL GOLEM", "36X40")
    put(cv, SPR("golem"), 50, 150 + O)
    cv.text(10, 70 + O, "FIRE CRYSTAL", "d", outline="k"); cv.text(10, 78 + O, "WATER CRYSTAL", "i", outline="k")
    cv.text(10, 86 + O, "3-ELEMENT CORE", "e", outline="k")
    put(cv, SPR("slime_squash"), 104, 132 + O); put(cv, SPR("slime_fire"), 130, 132 + O)
    cv.text(84, 138 + O, "SQUASH  BURN", "6", outline="k")
    # walls
    panel(cv, 158, 122 + O, 238, 62, "WALLS  EARTH HP STATES + COLLAPSE / LAVA", None)
    labs = ["100%", "66%", "33%", "C1", "C2", "C3"]
    for i, n in enumerate(["intact", "cracked", "broken", "collapse1", "collapse2", "collapse3"]):
        put(cv, SPR("earthwall_" + n), 178 + i * 28, 172 + O); cv.text(170 + i * 28, 174 + O, labs[i], "6", outline="k")
    put(cv, SPR("lavawall"), 364, 172 + O); put(cv, SPR("lavawall"), 382, 172 + O, shad=False)
    panel(cv, 158, 190 + O, 238, 42, "HUD ICONS + PROPS", "0X72 CC0 TILES")
    for i, n in enumerate(["icon_fire", "icon_water", "icon_earth"]): cv.paste(SPR(n), 166 + i * 20, 208 + O)
    cv.paste(SPR("xp_gem"), 228, 214 + O); cv.paste(SPR("bullet"), 240, 213 + O); cv.paste(SPR("rune_node"), 252, 213 + O)
    for i, n in enumerate(["column", "skull", "crate", "wall_banner_red", "flask_big_blue"]):
        t = TILE(n)
        if t.height > 30: t = t.crop((0, 0, 16, 30))
        cv.paste(t, 270 + i * 24, 230 + O - t.height)
    return cv.save("v2_01_sprites_pxl.png", 4)

# ===================================================================== 02 vfx
def vfx():
    W, H = 588, 306; cv = Cv(W, H, "2")
    cv.text(4, 4, "V2 ELEMENT VFX - PIXELBOLT JSON RECIPES - 1X FRAMES", "W", outline="k")
    PW, PH = 142, 100
    def P(c, r, w=1): return 4 + c * (PW + 4), 14 + r * (PH + 4), PW * w + 4 * (w - 1)
    # fire wall
    x, y, w = P(0, 0); panel(cv, x, y, w, PH, "FIRE WALL", "LOOP 8F")
    cv.paste(FX("fire_wall", 2), x + 21, y + 24); put(cv, SPR("slime_fire"), x + 40, y + 92); put(cv, SPR("mage_fire"), x + 110, y + 96)
    # water
    x, y, w = P(1, 0); panel(cv, x, y, w, PH, "WATER POOL", "RIPPLE 12F")
    cv.paste(FX("water_pool", 3), x + 21, y + 30); put(cv, SPR("slime"), x + 60, y + 66, shad=False)
    # earth wall states
    x, y, w = P(2, 0); panel(cv, x, y, w, PH, "EARTH WALL", "30HP CELL")
    for i, n in enumerate(["intact", "cracked", "broken", "collapse2"]):
        put(cv, SPR("earthwall_" + n), x + 18 + i * 34, y + 60)
    cv.paste(FX("earth_hit", 3), x + 96, y + 52)
    for i, lab in enumerate([">66%", "33-66", "<33", "BREAK"]): cv.text(x + 6 + i * 34, y + 64, lab, "6", outline="k")
    put(cv, SPR("boar"), x + 100, y + 94); cv.text(x + 8, y + 84, "HIT DUST FX", "o", outline="k")
    # wind
    x, y, w = P(3, 0); panel(cv, x, y, w, PH, "WIND  FIRE+WATER", "PULL 90")
    cv.paste(FX("wind_cyclone", 6), x + 27, y + 10)
    put(cv, SPR("slime"), x + 30, y + 86); put(cv, SPR("slime"), x + 116, y + 80, fl=True)
    for d in range(4): cv.px(x + 40 + d * 3, y + 80 - d, "s"); cv.px(x + 104 - d * 3, y + 74 - d, "s")
    # lava wall
    x, y, w = P(0, 1); panel(cv, x, y, w, PH, "LAVA WALL  FIRE+EARTH", "60HP")
    for i in range(5): cv.paste(SPR("lavawall"), x + 24 + i * 19, y + 40)
    cv.paste(FX("lava_wall_fx", 2), x + 21, y + 26); put(cv, SPR("boar"), x + 70, y + 96, fl=True)
    cv.text(x + 6, y + 70, "REFLECT 8  24DPS", "d", outline="k")
    # mud
    x, y, w = P(1, 1); panel(cv, x, y, w, PH, "MUD  WATER+EARTH", "-55% ROOT")
    cv.paste(FX("mud_bog", 4), x + 21, y + 30)
    for sx in (56, 90):
        put(cv, SPR("slime_squash"), x + sx, y + 60, shad=False)
        for dx in (-5, -1, 4): cv.line(x + sx + dx, y + 60, x + sx + dx + (1 if dx > 0 else -1), y + 57, "B")
    # cataclysm 4 frames (wide)
    x, y, w = P(2, 1, 2); panel(cv, x, y, w, PH, "CATACLYSM  FIRE+WATER+EARTH", "ONE-SHOT 16F")
    for i, f in enumerate([0, 2, 4, 7]):
        fx = FX("cataclysm", f).crop((14, 24, 114, 120)); gx = x + 2 + i * 72 + 50
        if i == 0: put(cv, SPR("golem"), gx, y + 98, shad=False); cv.paste(fx, x + 2 + i * 72, y + 10)
        else: cv.paste(fx, x + 2 + i * 72, y + 10); put(cv, SPR("golem"), gx, y + 98, shad=False)
        cv.text(x + 4 + i * 72, y + 12, f"F{f}", "6", outline="k")
    # rune line strip
    x, y, w = P(0, 2, 4); h = 80; panel(cv, x, y, w, h, "RUNE LINE  DRAW > NODE > CROSS FLASH > CAST", "DASHED, ABOVE ZONES")
    # step 1: drawing over a water zone (shows overlap distinction)
    cv.paste(FX("water_pool", 5).crop((10, 4, 90, 44)), x + 10, y + 26)
    steps = [[(x + 14, y + 60), (x + 50, y + 34), (x + 80, y + 50)],
             [(x + 160, y + 64), (x + 196, y + 30), (x + 226, y + 60), (x + 180, y + 52)],
             [(x + 300, y + 64), (x + 336, y + 30), (x + 366, y + 60), (x + 310, y + 44)]]
    for si, pts in enumerate(steps):
        for (a, b) in zip(pts, pts[1:]):
            cv.line(a[0], a[1] + 1, b[0], b[1] + 1, "k", dash=(4, 3)); cv.line(*a, *b, "j", dash=(4, 3))
        for p in pts[1:]: cv.paste(SPR("rune_node"), p[0] - 2, p[1] - 2)
        put(cv, SPR("mage_water"), pts[0][0] - 6, pts[0][1] + 10)
    cv.paste(FX("rune_flash", 1), x + 316 - 20, y + 49 - 20)
    cv.text(x + 100, y + 40, ">", "7"); cv.text(x + 250, y + 40, ">", "7"); cv.text(x + 400, y + 40, ">", "7")
    cv.paste(FX("fire_wall", 4).crop((0, 0, 100, 44)), x + 430, y + 24)
    cv.text(x + 420, y + 70, "SPELL CAST", "e", outline="k")
    return cv.save("v2_02_vfx_pixelbolt.png", 4)

if __name__ == "__main__":
    print(json.dumps(sprites())); print(json.dumps(vfx()))
