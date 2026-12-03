"""pxsculpt — a tiny 'sculpt then light' pixel-art renderer for v3 sprites.
Every sprite is a stack of PARTS (mask + height field + 5-step hue-shifted ramp). Rendering:
  1. top-most part per pixel;  2. normal from the part's height field -> 4 lit steps (ramp[1..4]);
  3. 1px inner structure lines (ramp[0]) where a part touches a part in front of it;
  4. 1px pure outer outline #141019;  5. hand details (carves, bevels, glow pixels) on top.
Output is a 1x RGBA image using ONLY ER-64 colours (see palette64.py), hard alpha, no AA."""
import math, numpy as np
from PIL import Image
from palette64 import RGB64

LIGHT = np.array([-0.62, -0.72, 0.62]); LIGHT = LIGHT / np.linalg.norm(LIGHT)

def _grid(w, h):
    y, x = np.mgrid[0:h, 0:w]; return x + 0.5, y + 0.5
def ell(w, h, cx, cy, rx, ry, rot=0):
    X, Y = _grid(w, h); c, s = math.cos(rot), math.sin(rot)
    u = ((X - cx) * c + (Y - cy) * s) / rx; v = (-(X - cx) * s + (Y - cy) * c) / ry
    return u * u + v * v <= 1.0
def poly(w, h, pts):
    X, Y = _grid(w, h); m = np.zeros((h, w), bool); n = len(pts); j = n - 1
    for i in range(n):
        xi, yi = pts[i]; xj, yj = pts[j]
        cond = ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / ((yj - yi) + 1e-9) + xi)
        m ^= cond; j = i
    return m
def capsule(w, h, p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1; X, Y = _grid(w, h)
    (x0, y0), (x1, y1) = p0, p1; dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy + 1e-9
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
    d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy)); return d <= r0 + (r1 - r0) * t
def rect(w, h, x, y, rw, rh):
    m = np.zeros((h, w), bool); m[max(0, y):y + rh, max(0, x):x + rw] = True; return m
def ascii_mask(w, h, x, y, rows, ch="#"):
    m = np.zeros((h, w), bool)
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c == ch and 0 <= y + j < h and 0 <= x + i < w: m[y + j, x + i] = True
    return m

def dist_inside(m):
    """chamfer distance to the outside (8-connected, 1 / 1.4)."""
    h, w = m.shape; INF = 1e6; d = np.where(m, INF, 0.0)
    for y in range(h):
        for x in range(w):
            if d[y, x]:
                v = d[y, x]
                if y: v = min(v, d[y-1, x] + 1, d[y-1, x-1] + 1.41 if x else INF, d[y-1, x+1] + 1.41 if x < w-1 else INF)
                else: v = 1
                if x: v = min(v, d[y, x-1] + 1)
                else: v = min(v, 1)
                d[y, x] = v
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            if d[y, x]:
                v = d[y, x]
                v = min(v, d[y+1, x] + 1 if y < h-1 else 1, d[y+1, x+1] + 1.41 if (y < h-1 and x < w-1) else 1.41,
                        d[y+1, x-1] + 1.41 if (y < h-1 and x) else 1.41)
                v = min(v, d[y, x+1] + 1 if x < w-1 else 1); d[y, x] = v
    return d
def blur(a, n=1):
    for _ in range(n):
        p = np.pad(a, 1, mode="edge")
        a = (p[:-2, :-2] + p[:-2, 1:-1] * 2 + p[:-2, 2:] + p[1:-1, :-2] * 2 + p[1:-1, 1:-1] * 4 + p[1:-1, 2:] * 2 + p[2:, :-2] + p[2:, 1:-1] * 2 + p[2:, 2:]) / 16
    return a

class Part:
    def __init__(s, name, mask, ramp, z, shape="dome", bulge=1.0, folds=None, facets=None, emissive=False,
                 line=True, bias=0.0, flat=None):
        s.__dict__.update(locals()); del s.__dict__["s"]

class Sprite:
    def __init__(s, w, h, outline="OL"):
        s.w, s.h, s.outline = w, h, outline; s.parts = []; s.ops = []; s.post = []
    # mask helpers bound to this canvas
    def ell(s, *a, **k): return ell(s.w, s.h, *a, **k)
    def poly(s, pts): return poly(s.w, s.h, pts)
    def cap(s, *a): return capsule(s.w, s.h, *a)
    def rect(s, *a): return rect(s.w, s.h, *a)
    def asc(s, x, y, rows): return ascii_mask(s.w, s.h, x, y, rows)
    def part(s, *a, **k): p = Part(*a, **k); s.parts.append(p); return p
    def carve(s, name, pts, d=1, bevel=True, key=None):   # crease / crack / fold line inside a part
        s.ops.append(("carve", name, pts, d, bevel, key))
    def px(s, x, y, key): s.post.append((int(x), int(y), key))
    def pxs(s, pts, key):
        for x, y in pts: s.px(x, y, key)
    def line(s, x0, y0, x1, y1, key):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1): s.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), key)

    def render(s):
        w, h = s.w, s.h; pid = -np.ones((h, w), int); zbuf = np.full((h, w), -999)
        for i, p in enumerate(s.parts):
            m = p.mask & (p.z >= zbuf); pid[m] = i; zbuf[m] = p.z
        idx = np.zeros((h, w), int)
        X, Y = _grid(w, h)
        for i, p in enumerate(s.parts):
            sel = pid == i
            if not sel.any(): continue
            if p.flat is not None: idx[sel] = p.flat; continue
            d = dist_inside(p.mask)
            if p.shape == "dome": H = np.sqrt(np.minimum(d, 8)) * 2.2 * p.bulge
            elif p.shape == "cylx":   # cylinder lying along x (rounded top/bottom)
                H = np.sqrt(np.minimum(d, 6)) * 2.4 * p.bulge
            else: H = np.minimum(d, 3) * p.bulge
            if p.folds:              # (freq, amp, angle): cloth folds
                f, a, ang = p.folds; c, sn = math.cos(ang), math.sin(ang)
                H = H + a * np.sin((X * c + Y * sn) * f) * np.minimum(d, 3) / 3
            if p.facets:             # (cell, depth): chunky rock faces
                cell, dep = p.facets; rng = np.random.RandomState(hash(p.name) % 2**31)
                pts = [(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(int(w * h / cell**2) + 4)]
                D = np.stack([np.hypot(X - px_, Y - py_) for px_, py_, _, _ in pts]); nearest = D.argmin(0)
                gx = np.array([q[2] for q in pts])[nearest]; gy = np.array([q[3] for q in pts])[nearest]
                H = H + dep * (gx * (X - np.array([q[0] for q in pts])[nearest]) + gy * (Y - np.array([q[1] for q in pts])[nearest])) * 0.35
                srt = np.sort(D, 0); p._seams = (srt[1] - srt[0] < 0.9) & p.mask
            Hs = blur(np.where(p.mask, H, 0.0), 1)
            gy_, gx_ = np.gradient(Hs)
            n = np.stack([-gx_, -gy_, np.ones_like(Hs)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
            I = n @ LIGHT + p.bias
            if p.emissive: I = np.sqrt(np.minimum(d, 6) / 6) * 1.2 - 0.1 + p.bias
            q = np.digitize(I, [0.30, 0.55, 0.80]) + 1          # 1..4
            idx[sel] = q[sel]
            if p.facets is not None and hasattr(p, "_seams"):
                idx[sel & p._seams & (idx > 1)] = 1
        # clean single-pixel islands of shade
        for _ in range(2):
            pad_i = np.pad(idx, 1, mode="edge"); pad_p = np.pad(pid, 1, mode="edge")
            for y in range(h):
                for x in range(w):
                    if pid[y, x] < 0: continue
                    nb = [(pad_i[y + 1 + dy, x + 1 + dx]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if pad_p[y + 1 + dy, x + 1 + dx] == pid[y, x]]
                    if len(nb) >= 3 and all(v != idx[y, x] for v in nb):
                        idx[y, x] = max(set(nb), key=nb.count)
        # carves (creases) before structure lines
        for op in s.ops:
            _, name, pts, dd, bevel, key = op
            pi = [i for i, p in enumerate(s.parts) if p.name == name][0]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                n_ = max(abs(x1 - x0), abs(y1 - y0), 1)
                for t in range(n_ + 1):
                    x = round(x0 + (x1 - x0) * t / n_); y = round(y0 + (y1 - y0) * t / n_)
                    if 0 <= x < w and 0 <= y < h and pid[y, x] == pi:
                        idx[y, x] = min(4, max(0, idx[y, x] - dd)) if key is None else idx[y, x]
                        if key: s.post.append((x, y, key))
                        if bevel and y + 1 < h and x + 1 < w and pid[y + 1, x + 1] == pi and idx[y + 1, x + 1] > 0:
                            idx[y + 1, x + 1] = min(4, idx[y + 1, x + 1] + 1)
        # structure lines: back part pixel touching a front part
        line = np.zeros((h, w), bool)
        for y in range(h):
            for x in range(w):
                i = pid[y, x]
                if i < 0 or not s.parts[i].line: continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h:
                        j = pid[yy, xx]
                        if j >= 0 and j != i and s.parts[j].z > s.parts[i].z and s.parts[j].line: line[y, x] = True
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); P = img.load()
        for y in range(h):
            for x in range(w):
                i = pid[y, x]
                if i < 0: continue
                k = s.parts[i].ramp[0 if line[y, x] else max(0, idx[y, x])]
                P[x, y] = RGB64[k] + (255,)
        # outer outline
        sil = pid >= 0
        for y in range(h):
            for x in range(w):
                if sil[y, x]: continue
                if any(0 <= x + dx < w and 0 <= y + dy < h and sil[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    P[x, y] = RGB64[s.outline] + (255,)
        for x, y, k in s.post:
            if 0 <= x < w and 0 <= y < h: P[x, y] = RGB64[k] + (255,)
        s.pid = pid
        return img
