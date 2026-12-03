"""v3_1_new_monsters_and_pillars.png — #5a5860 board, ellipse shadows, 3x NEAREST."""
import os, json
from PIL import Image
from board import B, OUT
from palette64 import RGB64
from v31 import bomb_ember, toxic_shroom, mini_shroom, brazier, obelisk, rune_pillar
def build():
    W, H = 372, 212; b = B(W, H)
    b.text(6, 5, "V3.1 NEW MECHANIC MONSTERS + RESONANCE PILLARS", "w"); b.text(W - 6 - 4 * 12 + 1, 5, "ER-64  3X NN", "o4")
    def row(y, t): b.text(6, y, t, "o4"); [b.px(x, y + 7, "BGS") for x in range(6, W - 6, 2)]
    row(16, "BOMB EMBER 30X30          SPLITTING TOXIC SHROOM 34X34 + MINI 20X22")
    b.put(bomb_ember("dash").render(), 34, 74, hover=3, label="DASH", lk="d")
    b.put(bomb_ember("charge").render(), 92, 74, hover=3, label="CHARGE!", lk="e")
    b.put(toxic_shroom().render(), 176, 74, label="TOXIC SHROOM", lk="C")
    mini = mini_shroom().render()
    b.put(mini, 238, 74, label="MINI", lk="s"); b.put(mini.transpose(Image.FLIP_LEFT_RIGHT), 266, 74)
    b.text(292, 34, "- SPLITS INTO", "iv"); b.text(292, 42, "  2-3 MINIS", "iv"); b.text(292, 52, "- EMBER BLASTS", "iv"); b.text(292, 60, "  EARTH WALLS", "iv")
    row(92, "RESONANCE PILLARS 32X44  -  ACTIVE / COOLDOWN")
    for i, (fn, name, lk) in enumerate([(brazier, "FIRE BRAZIER", "d"), (obelisk, "WATER FONT", "i"), (rune_pillar, "EARTH RUNE", "e")]):
        cx = 62 + i * 124
        b.put(fn(True).render(), cx - 20, 170, label="ACTIVE", lk=lk); b.put(fn(False).render(), cx + 22, 170, label="COOL", lk="o4")
        b.text(int(cx - (len(name) * 4 - 1) / 2), 192, name, "w")
    img = b.im.convert("RGB"); cols = set(img.getdata()); off = cols - set(RGB64.values())
    path = os.path.join(OUT, "v3_1_new_monsters_and_pillars.png"); img.resize((W * 3, H * 3), Image.NEAREST).save(path)
    return {"file": path, "logical": [W, H], "scale": 3, "unique_colors": len(cols), "off_palette": len(off)}
if __name__ == "__main__":
    print(json.dumps(build()))
