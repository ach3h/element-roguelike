"""Offline art bake for the v0.2.0 runtime (no AI images, ER-64 only, 1x true pixels).
Outputs into assets/runtime/ (committed; rebuild with `python3 tools/bake_art.py`):
  sanctum_arena_1280x640.png   Shadow Sanctum arena (spec §4.5.1): slabs pasted from sprites_v3/export/tiles/*.png,
                               engraved rune circle + thick walls / foot shadows / sconces / broken columns from
                               sprites_v3/sanctum.py. QC: floor never brighter than ER-64 '4' #343a52.
  hero_fire_cast.png / hero_earth_cast.png
                               TEMPORARY palette-swap of hero_water_cast (element pixels only) until the art team
                               delivers real fire/earth cast frames (v3 only ships water_cast).
  vfx/wind_cyclone_xl_sheet_1x.png + .atlas.json
                               copy of the 140x140 Pixelbolt XL cyclone, which is only present in vfx_pixelbolt/out/.
"""
import os, sys, json, random, shutil, collections
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'assets'); V3 = os.path.join(A, 'sprites_v3'); OUT = os.path.join(A, 'runtime')
os.makedirs(os.path.join(OUT, 'vfx'), exist_ok=True)
sys.path.insert(0, V3)
import sanctum as SN                      # brings compose_v2.lib (Cv) + ER-64 RGB
from lib import Cv
PAL = json.load(open(os.path.join(V3, 'export', 'palette_er64.json')))
INV = {v.lower(): k for k, v in PAL.items()}
ARENA = json.load(open(os.path.join(ROOT, 'data', 'arena.json')))

def bake_arena():
    W, H = ARENA['w'], ARENA['h']; wl = ARENA['walls']
    cv = Cv(W, H, bg='2')
    tiles = os.path.join(V3, 'export', 'tiles')
    slabs = {32: [], 48: []}
    for f in sorted(os.listdir(tiles)):
        if f.startswith('sanctum_slab_'):
            im = Image.open(os.path.join(tiles, f)).convert('RGBA'); slabs[im.width].append(im)
    rnd = random.Random(ARENA.get('seed', 11)); y = wl['top']; row = 0
    x0, x1, y1 = wl['side'], W - wl['side'], H - wl['bottom']
    while y < y1:                                       # sanctum.floor(): staggered rows of 32/48 slabs
        x = x0 - (row * 19) % 48
        while x < x1:
            w = rnd.choice([32, 48, 48, 32])
            cv.paste(rnd.choice(slabs[w]), x, y); x += w
        y += 32; row += 1
    rc = ARENA['runeCircle']
    SN.rune_circle(cv, rc['x'], rc['y'], R=rc['r'], sq=rc['squash'])
    SN.walls(cv, W, H, top=wl['top'], side=wl['side'], bottom=wl['bottom'])
    im = cv.im.convert('RGB')               # QC the bare floor (decor columns are props, not floor)
    col = Image.open(os.path.join(tiles, 'sanctum_broken_column.png')).convert('RGBA')
    for d in ARENA.get('columns', []): cv.paste(col, d['x'] - col.width // 2, d['y'] - col.height)
    out = os.path.join(OUT, 'sanctum_arena_1280x640.png'); cv.im.convert('RGB').save(out); px = im.load(); px2 = cv.im.convert('RGB').load(); off = set(); bad = []; maxlum = 0; lim = sum(int(PAL['4'][i:i + 2], 16) for i in (1, 3, 5))
    for yy in range(H):
        for xx in range(W):
            h = '#%02x%02x%02x' % px2[xx, yy]
            if h not in INV: off.add(h)
            if x0 + 8 <= xx < x1 - 6 and wl['top'] + 8 <= yy < y1 - 2:
                maxlum = max(maxlum, sum(px[xx, yy]))
                if sum(px[xx, yy]) > lim and len(bad) < 5: bad.append((xx, yy, px[xx, yy]))
    assert not off, f'off-palette colours {sorted(off)[:8]}'
    assert maxlum <= lim, f'floor too bright {maxlum} > {lim} {bad}'
    return {'arena': out, 'floorMaxRGBSum': maxlum, 'limit#343a52': lim}

def bake_hero_casts():
    d = os.path.join(V3, 'export', '1x')
    L = lambda n: Image.open(os.path.join(d, n)).convert('RGBA')
    wi, wc = L('hero_water_idle.png'), L('hero_water_cast.png'); out = {}
    for el in ('fire', 'earth'):
        ei = L(f'hero_{el}_idle.png'); votes = collections.defaultdict(collections.Counter)
        a, b = wi.load(), ei.load()
        for y in range(wi.height):
            for x in range(wi.width):
                if a[x, y] != b[x, y] and a[x, y][3] and b[x, y][3]: votes[a[x, y]][b[x, y]] += 1
        WATER = {tuple(int(PAL[k][i:i + 2], 16) for i in (1, 3, 5)) + (255,) for k in 'fghijW'}   # element ramp only
        M = {s: c.most_common(1)[0][0] for s, c in votes.items() if s in WATER}
        res = Image.new('RGBA', wc.size); r = res.load(); c = wc.load()
        for y in range(wc.height):
            for x in range(wc.width):
                p = c[x, y]
                r[x, y] = b[x, y] if p == a[x, y] else M.get(p, p)   # static pixels: exact idle; moved pixels: ramp swap
        p = os.path.join(OUT, f'hero_{el}_cast.png'); res.save(p); out[el] = {'path': p, 'swaps': len(M)}
    return out

def copy_xl():
    src = os.path.join(A, 'vfx_pixelbolt', 'out', 'wind_cyclone_xl')
    shutil.copyfile(os.path.join(src, 'wind_cyclone_xl.png'), os.path.join(OUT, 'vfx', 'wind_cyclone_xl_sheet_1x.png'))
    j = json.load(open(os.path.join(src, 'wind_cyclone_xl.atlas.json'))); j['meta']['image'] = 'wind_cyclone_xl_sheet_1x.png'
    json.dump(j, open(os.path.join(OUT, 'vfx', 'wind_cyclone_xl.atlas.json'), 'w'), indent=1)
    return len(j['frames'])

if __name__ == '__main__':
    print(json.dumps({'arena': bake_arena(), 'hero': bake_hero_casts(), 'xlFrames': copy_xl()}, indent=1))
