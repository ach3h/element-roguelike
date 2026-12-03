"""pixel QC: ER-64 membership, binary alpha (no AA / soft glow), integer NEAREST blocks for previews."""
import glob, json, os
from PIL import Image
from palette64 import RGB64
P = set(RGB64.values()); HERE = os.path.dirname(os.path.abspath(__file__)); rep = []
for f in sorted(glob.glob(f"{HERE}/export/**/*.png", recursive=True)):
    im = Image.open(f).convert("RGBA"); d = list(im.getdata())
    rep.append({"file": os.path.relpath(f, HERE), "size": im.size, "off_palette": len({p[:3] for p in d if p[3]} - P), "semi_alpha": sum(1 for p in d if 0 < p[3] < 255)})
for f, s in [("v3_1_new_monsters_and_pillars.png", 3), ("v3_1_sanctum_gameplay_20x9.png", 2)]:
    im = Image.open(f"{HERE}/../../previews/{f}").convert("RGB"); w, h = im.size
    small = im.resize((w // s, h // s), Image.NEAREST); ok = small.resize((w, h), Image.NEAREST).tobytes() == im.tobytes()
    rep.append({"file": f, "logical": [w // s, h // s], "scale": s, "integer_blocks": ok, "off_palette": len(set(small.getdata()) - P)})
bad = [r for r in rep if r.get("off_palette") or r.get("semi_alpha") or r.get("integer_blocks") is False]
open(f"{HERE}/../../previews/qc_report_v3_1.jsonl", "w").write("\n".join(json.dumps(r) for r in rep))
print(len(rep), "checked;", len(bad), "failures")
