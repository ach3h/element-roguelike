"""Shared helpers for the v2 composites: loads pxl sprites, Pixelbolt frames and palette-mapped 0x72 tiles,
draws pixel-font HUD, and runs QC. Everything stays on the ER-48 palette, hard edges, NEAREST upscale only."""
import os, sys, glob, re, math, json, random
from PIL import Image, ImageOps
A = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(A, "palettes")); sys.path.insert(0, A)
from palette_v2 import PAL, RGB
from generate_pixel_previews import F3, F5, bres   # v1 pixel fonts (3x5 / 5x7), reused
PREV = os.path.normpath(os.path.join(A, "..", "previews"))
RAMPS = ["k1234567", "kabcdew", "kfghij", "klmnop", "kqrst", "kuv", "xyzABC", "kDEGH", "kIJKL", "MNO"]
def C(k): return RGB[k] + (255,)
_cache = {}
def load(p):
    if p not in _cache: _cache[p] = Image.open(p).convert("RGBA")
    return _cache[p].copy()
def SPR(n): return load(f"{A}/sprites_pxl/out/sprites/{n}.png")
def TILE(n): return load(f"{A}/tiles_0x72/mapped/{n}.png")
def FX(name, frame):
    fs = glob.glob(f"{A}/vfx_pixelbolt/out/{name}/frames/*-{frame}.png")
    assert fs, (name, frame); return load(fs[0])
def FXN(name): return len(glob.glob(f"{A}/vfx_pixelbolt/out/{name}/frames/*.png"))
def flip(im): return ImageOps.mirror(im)
def remap(im, fn):
    px = im.load(); inv = {v: k for k, v in RGB.items()}
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3]: px[x, y] = C(fn(inv[p[:3]]))
    return im
def step(k, n=-1):
    for r in RAMPS:
        if k in r:
            i = max(0, min(len(r) - 1, r.index(k) + n)); return r[i]
    return {"W": "7", "w": "e"}.get(k, k) if n < 0 else k
def dim(im, n=2): return remap(im, lambda k: step(k, -n) if k != "k" else k)
def whiteflash(im): return remap(im, lambda k: "k" if k == "k" else "W")

class Cv:
    def __init__(s, w, h, bg="2"):
        s.w, s.h = w, h; s.im = Image.new("RGBA", (w, h), C(bg)); s.p = s.im.load()
    def px(s, x, y, k):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h: s.p[x, y] = C(k)
    def get(s, x, y): return s.p[int(x), int(y)]
    def rect(s, x, y, w, h, k):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)): s.px(xx, yy, k)
    def frame(s, x, y, w, h, k):
        s.rect(x, y, w, 1, k); s.rect(x, y + h - 1, w, 1, k); s.rect(x, y, 1, h, k); s.rect(x + w - 1, y, 1, h, k)
    def paste(s, im, x, y): s.im.alpha_composite(im, (int(x), int(y))) if x >= 0 and y >= 0 and x + im.width <= s.w and y + im.height <= s.h else s._clip(im, int(x), int(y))
    def _clip(s, im, x, y):
        x0, y0 = max(0, -x), max(0, -y); x1, y1 = min(im.width, s.w - x), min(im.height, s.h - y)
        if x1 > x0 and y1 > y0: s.im.alpha_composite(im.crop((x0, y0, x1, y1)), (x + x0, y + y0))
    def line(s, x0, y0, x1, y1, k, dash=None):
        for i, (x, y) in enumerate(bres(int(x0), int(y0), int(x1), int(y1))):
            if dash is None or i % dash[0] < dash[1]: s.px(x, y, k)
    def ellipse(s, cx, cy, rx, ry, k, only=None):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x - cx) / max(rx, .5)) ** 2 + ((y - cy) / max(ry, .5)) ** 2 <= 1.0:
                    if 0 <= x < s.w and 0 <= y < s.h and (only is None or s.p[x, y][:3] in only): s.px(x, y, k)
    def ring(s, cx, cy, rx, ry, k, dash=None):
        n = int(8 * max(rx, ry)) + 8; seen = []
        for i in range(n):
            t = 2 * math.pi * i / n; p = (round(cx + rx * math.cos(t)), round(cy + ry * math.sin(t)))
            if not seen or seen[-1] != p: seen.append(p)
        for j, p in enumerate(seen):
            if dash is None or j % dash[0] < dash[1]: s.px(*p, k)
    def text(s, x, y, txt, k, font="3", outline="k"):
        g, adv = (F3, 4) if font == "3" else (F5, 6); pts = []; cx = x
        for ch in txt:
            for yy, r in enumerate(g.get(ch, g.get(ch.upper(), g[" "]))):
                for xx, c in enumerate(r):
                    if c in "1#": pts.append((cx + xx, y + yy))
            cx += adv
        if outline:
            S = set(pts)
            for (px_, py_) in pts:
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                    if (px_+dx, py_+dy) not in S: s.px(px_+dx, py_+dy, outline)
        for p in pts: s.px(*p, k)
        return cx - x - 1
    def save(s, name, scale):
        path = os.path.join(PREV, name)
        s.im.convert("RGB").resize((s.w * scale, s.h * scale), Image.NEAREST).save(path, optimize=True)
        return qc(path, scale, s)

def tw(txt, font="3"): return len(txt) * (4 if font == "3" else 6) - 1
def shadow(cv, cx, by, w):
    cv.ellipse(cx, by - 1, max(3, w * 0.42), max(1.5, w * 0.13), "1")
def put(cv, im, cx, by, shad=True, fl=False):
    if fl: im = flip(im)
    if shad: shadow(cv, cx, by, im.width)
    cv.paste(im, cx - im.width // 2, by - im.height); return im

def qc(path, scale, cv):
    im = Image.open(path).convert("RGB"); w, h = im.size
    small = im.resize((w // scale, h // scale), Image.NEAREST)
    blocks_ok = small.resize((w, h), Image.NEAREST).tobytes() == im.tobytes()
    cols = set(small.getdata()); pal = set(RGB.values()); off = cols - pal
    r = {"file": os.path.basename(path), "size": [w, h], "logical": [w // scale, h // scale], "scale": scale,
         "unique_colors": len(cols), "off_palette": len(off), "integer_blocks": blocks_ok}
    assert not off and blocks_ok, r
    return r
