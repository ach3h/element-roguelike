"""Writes the editable Pixelbolt sources (*.fx.json) for the v2 element VFX.
All colours come from ER-48 (../palettes/palette_v2.py). Edit numbers here or the JSON directly, then run build.sh."""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "palettes"))
from palette_v2 import PAL
ALIAS = {"P": "4", "Q": "5", "R": "6", "S": "7"}  # Pixelbolt keys must be letters
def pal(keys): return {k: PAL[ALIAS.get(k, k)] for k in keys}
CLEAN = {"corners": True, "strays": True}
FIRE = {"colors": ["a","b","c","d","e","w"], "thresholds": [0.12,0.26,0.42,0.6,0.78,0.93]}
def doc(name, w, h, keys, symbols, effects, anchor=None):
    d = {"format":"pixelforge-fx","version":1,"name":name,"width":w,"height":h,"palette":pal(keys),"symbols":symbols,"effects":effects}
    if anchor: d["anchor"] = anchor
    json.dump(d, open(name + ".fx.json","w"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- fire wall (horizontal, 3/4 view)
bar = ["." + "a"*78 + "."] + ["a"*80]*3 + ["." + "a"*78 + "."]
streams = []
for i, x in enumerate(range(12, 88, 9)):
    hgt = 22 + (i*7) % 9
    streams.append({"kind":"stream","look":"fire","at":[x, 33],"through":[[x+(-1)**i, 33-hgt//2],[x+(-1)**i*2, 33-hgt]],
        "width":[7,8,7],"taper":[1,0.7,0.4,0.05],"head":[0.75,1,0.8,0.9,0.75],"tail":0,"sway":1,"wavelength":12,"waves":1,
        "noise":0.5,"scale":3,"power":1.05,"seed":20+i})
doc("fire_wall", 100, 44, "kabcdewl", {"bar": bar, "ember":["e"], "ember2":["d"], "ember3":["c"], "ember-big":["ew","de"]},
 {"loop": {"frames": 8, "duration": 80, "loop": True, "seed": 3,
   "looks": {"scorch": {"colors": ["l","a"], "thresholds": [0.25, 0.7]}, "fire": FIRE},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"burst","look":"scorch","at":[50,35],"radius":46,"squash":[1,0.16],"noise":0.5,"scale":5,"boil":0,"power":1.2},
     {"kind":"aura","look":"fire","symbol":"bar","at":[10,31],"width":3,"rise":4,"noise":0.8,"scale":3,"boil":16,"power":0.92,"floor":40},
   ] + streams,
   "emitters": [{"at":[50,28],"area":[80,8],"rate":1.4,"angle":[255,285],"speed":[0.6,1.3],"drag":0.03,"life":[5,8],
       "sway":{"amplitude":[1,0],"period":6},"shapes":["ember-big","ember","ember2","ember3"]}]}})

# ---------------------------------------------------------------- water pool with ripples
doc("water_pool", 100, 48, "kfghijW", {"glint":["W"], "glint2":[".j.","jWj",".j."], "drop":["i"]},
 {"loop": {"frames": 12, "duration": 90, "loop": True, "seed": 6,
   "looks": {"pool": {"colors": ["f","g","h"], "thresholds": [0.15, 0.4, 0.95], "outline": "k"},
             "ripple": {"colors": ["h","i","j"], "thresholds": [0.3, 0.6, 0.85]}},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"burst","look":"pool","at":[50,24],"radius":44,"squash":[1,0.45],"noise":0.25,"scale":7,"boil":2,"power":1.5},
     {"kind":"ring","look":"ripple","at":[32,22],"frames":[0,11],"radius":[2,14],"width":2,"squash":[1,0.45],"noise":0.2,"scale":5,"power":[1.3,0.5]},
     {"kind":"ring","look":"ripple","at":[66,27],"frames":[0,11],"radius":[10,20],"width":2,"squash":[1,0.45],"noise":0.2,"scale":5,"power":[0.9,0.2]},
     {"kind":"ring","look":"ripple","at":[66,27],"frames":[0,11],"radius":[1,9],"width":2,"squash":[1,0.45],"noise":0.2,"scale":5,"power":[1.4,0.9]},
     {"kind":"ring","look":"ripple","at":[48,30],"frames":[0,11],"radius":[16,26],"width":1.5,"squash":[1,0.45],"noise":0.3,"scale":5,"power":[0.8,0.1]},
   ],
   "emitters": [{"at":[50,24],"area":[70,16],"rate":0.5,"life":[3,5],"speed":0,"shapes":[["glint2","glint"],["glint"]]},
                {"at":[50,24],"area":[60,12],"rate":0.3,"life":[4,6],"angle":[260,280],"speed":[0.2,0.4],"shapes":["drop"]}]}})

# ---------------------------------------------------------------- wind cyclone (fire + water)
doc("wind_cyclone", 88, 88, "kqrstWnoz", {"mote":["W"],"mote2":["t"],"fleck":["s"],"leaf":["oz"],"leaf2":["n","z"],"spark":[".W.","WtW",".W."]},
 {"loop": {"frames": 16, "duration": 70, "loop": True, "seed": 5,
   "looks": {"core": {"colors": ["k","q"], "thresholds": [0.2, 0.55]},
             "rim": {"colors": ["q","r","s","t","W"], "thresholds": [0.2,0.4,0.6,0.8,0.93], "dither": 0.35},
             "wisp": {"colors": ["r","s","t"], "thresholds": [0.3,0.6,0.9], "front": True}},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"burst","look":"core","at":[44,62],"radius":22,"squash":[1,0.36],"noise":0.35,"scale":5,"boil":6},
     {"kind":"aura","look":"rim","at":[44,62],"around":[22,8],"width":3,"rise":1,"noise":0.5,"scale":4,"boil":8},
     {"kind":"aura","look":"rim","at":[47,46],"around":[14,5],"width":2.5,"rise":1,"noise":0.5,"scale":4,"boil":8,"seed":3},
     {"kind":"aura","look":"rim","at":[51,32],"around":[8,3],"width":2,"rise":1,"noise":0.5,"scale":4,"boil":8,"seed":5},
     {"kind":"slash","look":"rim","at":[44,54],"radius":24,"width":3,"arc":[200,340],"squash":[1,0.45],"noise":0.3,"scale":4},
     {"kind":"slash","look":"rim","at":[44,62],"radius":32,"width":2,"arc":[20,160],"squash":[1,0.38],"noise":0.3,"scale":4,"power":0.8},
   ],
   "emitters": [
     {"at":[44,50],"ring":{"radius":[26,36],"outward":True,"squash":[1,0.55]},"angle":[80,100],"rate":3,"speed":[0.8,1.2],"life":[10,14],
      "attract":{"at":[44,48],"strength":0.22,"swirl":0.25},"drag":0.04,"trail":{"color":"r","length":3},"shapes":["mote","mote2","fleck","leaf","leaf2"]},
     {"at":[44,44],"ring":{"radius":[6,10]},"rate":1,"speed":[0.2,0.4],"life":[10,14],"drag":0.06,
      "attract":{"at":[44,44],"strength":0.02,"swirl":0.14},"turbulence":{"strength":0.08,"scale":7},"blob":{"look":"wisp","radius":[2.2,3,1.6],"power":[1.2,0.55]}},
     {"at":[44,40],"area":[16,24],"rate":0.3,"life":[3,4],"speed":0,"shapes":["spark"]}]}})

# ---------------------------------------------------------------- lava wall overlay: glowing cracks, heat licks, sparks
crack = ["............................................................................................",]
def zig(w=92, h=22, seed=1):
    import random; R = random.Random(seed); g = [["."]*w for _ in range(h)]
    for (x0, y) in [(2,12),(30,8),(58,14)]:
        x = x0
        while x < min(w-2, x0+34):
            g[y][x] = "c"; x += 1
            if R.random() < 0.35: y = max(3, min(h-3, y + R.choice([-1,1]))); g[y][x-1] = "c"
            if R.random() < 0.08:
                yy = y
                for _ in range(R.randint(2,5)):
                    yy += 1 if yy < h-2 else 0; g[yy][x] = "c"
    return ["".join(r) for r in g]
doc("lava_wall_fx", 100, 48, "kabcdewuv", {"cracks": zig(), "spark":["e"],"spark2":["d"],"spark3":["c"],"hot":["w"],"rock":["vu","uk"]},
 {"loop": {"frames": 8, "duration": 90, "loop": True, "seed": 9,
   "looks": {"magma": {"colors": ["b","c","d","e","w"], "thresholds": [0.2,0.4,0.62,0.82,0.95]},
             "lick": {"colors": ["a","b","c","d"], "thresholds": [0.2,0.4,0.62,0.85]}},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"aura","look":"magma","symbol":"cracks","at":[4,18],"width":1.5,"rise":1.4,"noise":0.6,"scale":3,"boil":10,"power":0.95},
     {"kind":"aura","look":"lick","symbol":"cracks","at":[4,4],"width":1,"rise":4,"noise":0.9,"scale":3,"boil":20,"power":[0.5,0.7,0.5,0.6],"floor":20},
   ],
   "emitters": [{"at":[50,14],"area":[86,6],"rate":1.1,"angle":[250,290],"speed":[0.8,1.8],"gravity":[0,0.08],"life":[5,8],
                 "trail":{"color":"b","length":2},"shapes":["hot","spark","spark2","spark3"]}]}})

# ---------------------------------------------------------------- bubbling mud (water + earth)
doc("mud_bog", 100, 48, "kxyzABCl", {
   "b3":[".B.","BCA",".A."],"b4":[".BB.","BCzA","BzzA",".AA."],"b5":[".BBB.","BCzzA","BzzzA","AzzzA",".AAA."],
   "pop":[".C..C.","B....B","......","A....A",".A..A."],"fleck":["B"]},
 {"loop": {"frames": 12, "duration": 100, "loop": True, "seed": 7,
   "looks": {"bog": {"colors": ["x","y","z"], "thresholds": [0.15,0.4,0.9], "light": [-0.5,-0.6],
                     "lit": {"colors": ["A","B"], "thresholds": [0.6,0.92]}, "shade": {"colors": ["x"], "thresholds": [0.5]}, "outline": "k"}},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"burst","look":"bog","at":[50,25],"radius":45,"squash":[1,0.42],"noise":0.3,"scale":6,"boil":3,"power":1.6},
   ],
   "emitters": [
     {"at":[50,25],"area":[70,16],"rate":1.3,"angle":[265,275],"speed":[0.05,0.15],"life":[6,9],
      "shapes":[["b3","b4","b5","b5","pop"],["b3","b4","b4","pop"],["b3","b3","pop"]]},
     {"at":[50,26],"area":[60,12],"rate":0.4,"life":[4,6],"speed":0,"shapes":["fleck"]}]}})

# ---------------------------------------------------------------- cataclysm (fire + water + earth), one-shot
doc("cataclysm", 128, 128, "kWwabcdefghijlmnopuv", {
   "shard":["po","nm"],"shard2":["o","n"],"rockbig":[".op","onm","mml"],"drop":["j","i"],"ember":["e"],"ember2":["d"]},
 {"burst": {"frames": 16, "duration": {"from": 45, "to": 100, "ease": "in"}, "seed": 13,
   "looks": {"flash": {"colors": ["j","w","W"], "thresholds": [0.2,0.5,0.8]},
             "fire": FIRE,
             "water": {"colors": ["f","g","h","i","j"], "thresholds": [0.15,0.3,0.5,0.7,0.9]},
             "earth": {"colors": ["l","m","n","o","p"], "thresholds": [0.15,0.32,0.5,0.7,0.9], "outline": "k"},
             "glyph": {"colors": ["d","e","W"], "thresholds": [0.3,0.6,0.9]}},
   "cleanup": CLEAN,
   "layers": [
     {"kind":"glyph","look":"glyph","at":[64,96],"frames":[0,14],"radius":34,"inner":0.7,"points":3,"runes":9,"squash":[1,0.42],"power":[1,1,0.9,0.5,0]},
     {"kind":"ring","look":"earth","at":[64,96],"frames":[1,12],"radius":[8,46],"width":[8,4],"squash":[1,0.42],"noise":0.5,"scale":5,"power":[1.5,0.4]},
     {"kind":"ring","look":"water","at":[64,96],"frames":[0,9],"radius":[4,40],"width":[5,2],"squash":[1,0.42],"noise":0.3,"scale":5,"power":[1.4,0.3]},
     {"kind":"stream","look":"fire","at":[56,98],"through":[[50,70],[60,40],[54,10]],"frames":[1,13],"width":[12,18,14,6],"taper":[1,0.8,0.5,0.1],
      "head":[0.2,1,1,1],"tail":[0,0,0.3,0.95],"sway":1.4,"wavelength":18,"waves":1.5,"noise":0.55,"scale":3,"power":[1.2,1.1,0.8,0.3],"ease":"linear","seed":1},
     {"kind":"stream","look":"water","at":[72,98],"through":[[78,70],[68,40],[74,8]],"frames":[1,13],"width":[12,17,13,6],"taper":[1,0.8,0.5,0.1],
      "head":[0.2,1,1,1],"tail":[0,0,0.3,0.95],"sway":-1.4,"wavelength":18,"waves":1.5,"noise":0.5,"scale":4,"power":[1.2,1.1,0.8,0.3],"ease":"linear","seed":2},
     {"kind":"stream","look":"earth","at":[64,100],"through":[[63,80],[65,58]],"frames":[1,11],"width":[12,16,12,5],"taper":[1,0.8,0.55,0.2],"head":[0.2,1,1,1],"tail":[0,0,0.3,0.95],"sway":0.5,"wavelength":20,"waves":1,"noise":0.7,"scale":3,"power":[1.3,1.2,0.9,0.3],"ease":"linear","seed":3},
     {"kind":"burst","look":"earth","at":[64,94],"frames":[0,10],"radius":[8,22,24,16],"squash":[1,0.6],"noise":0.6,"scale":4,"power":[1.5,1.3,0.9,0.2],"ease":"linear"},
     {"kind":"burst","look":"fire","at":[64,80],"frames":[0,8],"radius":[8,22,26,14],"noise":0.5,"scale":4,"hole":[0,0.6],"power":[1.6,1.3,0.9,0.3],"ease":"linear"},
     {"kind":"star","look":"flash","at":[64,78],"frames":[0,2],"radius":[30,22],"points":8,"width":4,"ratio":0.5,"power":1.3,"cue":"hit"},
   ],
   "emitters": [
     {"at":[64,90],"area":[20,8],"burst":20,"angle":[215,325],"speed":[2,3.6],"gravity":[0,0.22],"floor":110,"bounce":0.3,"life":[10,14],"spin":[-30,30],
      "shapes":["rockbig","shard","shard2"]},
     {"at":[64,80],"burst":24,"angle":[0,360],"speed":[1.5,3.2],"drag":0.08,"life":[6,10],"trail":{"color":"b","length":2},"shapes":["ember","ember2"]},
     {"at":[64,84],"burst":16,"angle":[200,340],"speed":[1.5,3],"gravity":[0,0.25],"life":[6,9],"shapes":["drop"]}]}})

# ---------------------------------------------------------------- rune cross flash (spell confirm)
doc("rune_flash", 40, 40, "kWwje", {"dot":["W"]}, {"flash": {"frames": 6, "duration": 50, "seed": 2,
   "looks": {"f": {"colors": ["j","w","W"], "thresholds": [0.25,0.55,0.85]}}, "cleanup": CLEAN,
   "layers": [{"kind":"star","look":"f","at":[20,20],"frames":[0,5],"radius":[14,17,10,4],"points":4,"width":3,"ratio":0.45,"power":[1.4,1.2,0.8,0.3],"ease":"linear"},
              {"kind":"ring","look":"f","at":[20,20],"frames":[1,5],"radius":[4,16],"width":2,"power":[1.2,0.2]}]}})

# ---------------------------------------------------------------- earth wall hit dust (damage feedback)
doc("earth_hit", 48, 48, "klmnopPQR", {"chip":["on","nm"],"chip2":["n"],"pebble":["p"]}, {"hit": {"frames": 10, "duration": 60, "seed": 4,
   "looks": {"dust": {"colors": ["P","Q","R"], "thresholds": [0.25,0.55,0.85], "light":[-0.5,-1], "lit":{"colors":["o"],"thresholds":[0.85]}}},
   "cleanup": CLEAN,
   "emitters": [
     {"at":[24,30],"area":[12,6],"burst":10,"angle":[200,340],"speed":[1.2,2.6],"gravity":[0,0.3],"floor":42,"bounce":0.3,"life":[6,8],"spin":[-45,45],"shapes":["chip","chip2","pebble"]},
     {"at":[24,34],"area":[20,4],"burst":7,"angle":[190,350],"speed":[0.6,1.2],"drag":0.1,"gravity":[0,-0.03],"life":[6,8],"blob":{"look":"dust","radius":[2,4,4,2],"power":[1.1,0.6]}}]}})
print("ok")
