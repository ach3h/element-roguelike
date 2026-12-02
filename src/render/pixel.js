// Indexed-color pixel buffers — a 1:1 port of assets/generate_pixel_previews.py primitives
// (Canvas.px/rect/ring/ellipse/text, sprite(), add_outline(), recolor(), flash_white()).
// Every pixel written is a palette index from assets/palettes/palette_32.json (32 colors, no alpha blending).
export const T = 255;
export const PAL = { hex: [], key: {}, rgb: [] };

export function initPalette(list) {
  list.forEach((p) => { PAL.hex[p.index] = p.hex; PAL.key[p.key] = p.index; PAL.rgb[p.index] = [1, 3, 5].map((i) => parseInt(p.hex.slice(i, i + 2), 16)); });
}
export const K = (k) => (typeof k === 'number' ? k : PAL.key[k]);
export const HEX = (k) => PAL.hex[K(k)];

export class PixBuf {
  constructor(w, h, fill = null) { this.w = w; this.h = h; this.a = new Uint8Array(w * h).fill(fill == null ? T : K(fill)); }
  px(x, y, k) { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < this.w && y < this.h) this.a[y * this.w + x] = K(k); }
  get(x, y) { x |= 0; y |= 0; return x >= 0 && y >= 0 && x < this.w && y < this.h ? this.a[y * this.w + x] : T; }
  clear(x, y) { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < this.w && y < this.h) this.a[y * this.w + x] = T; }
  rect(x, y, w, h, k) { const c = K(k); for (let j = Math.max(0, y | 0); j < Math.min(this.h, (y + h) | 0); j++) for (let i = Math.max(0, x | 0); i < Math.min(this.w, (x + w) | 0); i++) this.a[j * this.w + i] = c; }
  ellipse(cx, cy, rx, ry, k, checker = null) {
    for (let y = Math.floor(cy - ry - 1); y < cy + ry + 2; y++) for (let x = Math.floor(cx - rx - 1); x < cx + rx + 2; x++) {
      if (((x - cx) / Math.max(rx, 0.5)) ** 2 + ((y - cy) / Math.max(ry, 0.5)) ** 2 <= 1 && (checker == null || (x + y) % 2 === checker)) this.px(x, y, k);
    }
  }
  ring(cx, cy, rx, ry, k, dash = null, steps = 0) {
    steps = steps || Math.floor(8 * Math.max(rx, ry)) + 8; const seen = [];
    for (let i = 0; i < steps; i++) { const t = (2 * Math.PI * i) / steps; const p = [Math.round(cx + rx * Math.cos(t)), Math.round(cy + ry * Math.sin(t))]; const l = seen[seen.length - 1]; if (!l || l[0] !== p[0] || l[1] !== p[1]) seen.push(p); }
    seen.forEach((p, j) => { if (!dash || j % dash[0] < dash[1]) this.px(p[0], p[1], k); });
  }
  blit(src, x, y, flip = false) {
    x |= 0; y |= 0;
    for (let j = 0; j < src.h; j++) for (let i = 0; i < src.w; i++) { const v = src.a[j * src.w + (flip ? src.w - 1 - i : i)]; if (v !== T) this.px(x + i, y + j, v); }
  }
  outline(k = 'outline', diag = false) {
    const c = K(k), w = this.w, h = this.h, a = this.a, b = a.slice();
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (a[y * w + x] !== T) continue;
      const on = (xx, yy) => xx >= 0 && yy >= 0 && xx < w && yy < h && a[yy * w + xx] !== T;
      if (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1) || (diag && (on(x - 1, y - 1) || on(x + 1, y + 1) || on(x + 1, y - 1) || on(x - 1, y + 1)))) b[y * w + x] = c;
    }
    this.a = b; return this;
  }
  recolor(map) { const b = this.copy(); const m = {}; for (const [s, d] of Object.entries(map)) m[K(s)] = K(d); for (let i = 0; i < b.a.length; i++) if (m[b.a[i]] !== undefined) b.a[i] = m[b.a[i]]; return b; }
  flashWhite() { const b = this.copy(), o = K('outline'), w = K('white'); for (let i = 0; i < b.a.length; i++) if (b.a[i] !== T && b.a[i] !== o) b.a[i] = w; return b; }
  copy() { const b = new PixBuf(this.w, this.h); b.a.set(this.a); return b; }
  toCanvas() {
    const cv = document.createElement('canvas'); cv.width = this.w; cv.height = this.h;
    const ctx = cv.getContext('2d'); const img = ctx.createImageData(this.w, this.h); const d = img.data;
    for (let i = 0; i < this.a.length; i++) { const v = this.a[i]; if (v === T) continue; const c = PAL.rgb[v]; d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255; }
    ctx.putImageData(img, 0, 0); cv.buf = this; return cv;
  }
}

let CHMAP = {};
export function setCharMap(m) { CHMAP = m; }
// python sprite(): rows of chars -> PixBuf with 1px padding + outline
export function sprite(rows, outline = 'outline') {
  const w = Math.max(...rows.map((r) => r.length)), h = rows.length; const b = new PixBuf(w + 2, h + 2);
  rows.forEach((r, y) => [...r].forEach((ch, x) => { if (ch !== '.' && ch !== ' ') b.px(x + 1, y + 1, CHMAP[ch]); }));
  return outline ? b.outline(outline) : b;
}
// exported pre-indexed rows ('.' transparent, base32 index chars)
export function indexedRows(rows) {
  const al = '0123456789abcdefghijklmnopqrstuv'; const b = new PixBuf(rows[0].length, rows.length);
  rows.forEach((r, y) => [...r].forEach((ch, x) => { if (ch !== '.') b.px(x, y, al.indexOf(ch)); }));
  return b;
}

// ---------------- bitmap text (3x5 / 5x7 fonts from the art script) ----------------
let F3 = {}, F5 = {};
export function setFonts(f3, f5) { F3 = f3; F5 = f5; }
const textCache = new Map();
export function textWidth(s, font = '3') { return s.length * (font === '3' ? 4 : 6) - 1; }
export function textCanvas(s, k, font = '3', outline = 'outline') {
  const key = `${s}|${k}|${font}|${outline}`; let c = textCache.get(key); if (c) return c;
  const g = font === '3' ? F3 : F5, adv = font === '3' ? 4 : 6, gh = font === '3' ? 5 : 7;
  const b = new PixBuf(Math.max(1, s.length * adv + 2), gh + 2);
  let cx = 1;
  for (const ch of s) {
    let rows = g[ch] || g[ch.toUpperCase()] || F3[ch] || F3[ch.toUpperCase()] || g[' '];
    const sc = rows === F3[ch] && font === '5'; // fallback 3x5 glyph inside 5x7 text
    rows.forEach((r, yy) => [...r].forEach((c2, xx) => { if (c2 === '1' || c2 === '#') b.px(cx + xx + (sc ? 1 : 0), 1 + yy + (sc ? 1 : 0), k); }));
    cx += adv;
  }
  if (outline) b.outline(outline);
  c = b.toCanvas(); if (textCache.size > 2000) textCache.clear(); textCache.set(key, c); return c;
}

// ---------------- CJK: rasterize then hard-threshold to 1-bit palette pixels (no anti-aliasing kept) -------------
// Placeholder until a licensed 12x12 bitmap CJK font is supplied (art_style_guide §1.2 #6).
const cjkCache = new Map();
const FONT_STACK = '"Noto Sans Mono CJK SC","Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif';
export function cjkCanvas(s, k, size = 12, outline = 'outline', bold = false) {
  const key = `${s}|${k}|${size}|${outline}|${bold}`; let c = cjkCache.get(key); if (c) return c;
  const tmp = document.createElement('canvas'); const ctx = tmp.getContext('2d');
  const font = `${bold ? 'bold ' : ''}${size}px ${FONT_STACK}`; ctx.font = font;
  const w = Math.ceil(ctx.measureText(s).width) + 4, h = size + 6; tmp.width = w; tmp.height = h;
  ctx.font = font; ctx.textBaseline = 'top'; ctx.fillStyle = '#fff'; ctx.fillText(s, 2, 2);
  const d = ctx.getImageData(0, 0, w, h).data; const b = new PixBuf(w, h);
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] > 120) b.a[i] = K(k);
  if (outline) b.outline(outline);
  c = b.toCanvas(); if (cjkCache.size > 600) cjkCache.clear(); cjkCache.set(key, c); return c;
}
export function bres(x0, y0, x1, y1, out = []) {
  x0 |= 0; y0 |= 0; x1 |= 0; y1 |= 0; const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0); const sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1; let err = dx + dy;
  for (let n = 0; n < 4000; n++) { out.push(x0, y0); if (x0 === x1 && y0 === y1) break; const e2 = 2 * err; if (e2 >= dy) { err += dy; x0 += sx; } if (e2 <= dx) { err += dx; y0 += sy; } }
  return out;
}
