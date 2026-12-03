"""wind_cyclone_xl: 1.6x geometry re-author of wind_cyclone (natively rendered at 1x by Pixelbolt — no upscaling)."""
import json
F = 1.6; d = json.load(open("wind_cyclone.fx.json")); d["name"] = "wind_cyclone_xl"; d["width"] = d["height"] = 140
def sc(o, k=None):
    if isinstance(o, dict): return {kk: sc(v, kk) for kk, v in o.items()}
    if isinstance(o, list): return [sc(v, k) for v in o]
    if isinstance(o, (int, float)) and not isinstance(o, bool) and k in ("at", "radius", "around", "width", "area", "speed", "length", "scale"):
        return round(o * F, 2) if k not in ("length", "at", "area", "scale") else int(round(o * F))
    return o
fx = d["effects"]["loop"]
for L in fx["layers"]:
    for k in ("at", "radius", "around", "width", "scale"):
        if k in L: L[k] = sc(L[k], k)
for E in fx["emitters"]:
    for k in ("at", "area", "speed"):
        if k in E: E[k] = sc(E[k], k)
    if "ring" in E: E["ring"]["radius"] = sc(E["ring"]["radius"], "radius")
    if "attract" in E: E["attract"]["at"] = sc(E["attract"]["at"], "at")
    if "blob" in E: E["blob"]["radius"] = sc(E["blob"]["radius"], "radius")
    E["rate"] = E["rate"] * 2
json.dump(d, open("wind_cyclone_xl.fx.json", "w"))
