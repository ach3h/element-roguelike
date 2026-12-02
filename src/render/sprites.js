// SpriteBank: every visual is addressed by name. Default = procedural pixel matrices exported from
// @魔法-美术's assets/generate_pixel_previews.py (exact rows + 32-color palette). Any name listed in
// assets/sprites/manifest.json is replaced by the PNG sheet (frames sliced horizontally) — drop-in swap.
import { PixBuf, sprite, indexedRows, initPalette, setCharMap, setFonts, K, T, bres } from './pixel.js';
import { makeRng, hash2 } from '../core/util.js';

const ELEM_KEYS = ['fire', 'water', 'earth'];
export const ELEM3 = { fire: ['fire1', 'fire2', 'fire3'], water: ['water0', 'water1', 'water2'], earth: ['earth0', 'earth1', 'earth2'], wind: ['wind0', 'wind1', 'wind2'] };

export class SpriteBank {
  constructor(cfg) {
    this.cfg = cfg; this.sheets = {}; this.cache = new Map(); this.overrides = {};
    initPalette(cfg.palette); setCharMap(cfg.matrices.charMap); setFonts(cfg.matrices.font3, cfg.matrices.font5);
    this.paletteSize = new Set(cfg.palette.map((p) => p.hex)).size;
  }
  async load() {
    const m = this.cfg.manifest?.sprites || {};
    await Promise.all(Object.entries(m).map(([name, d]) => new Promise((res) => {
      const img = new Image(); img.onload = () => { const frames = []; for (let i = 0; i < (d.frames || 1); i++) { const c = document.createElement('canvas'); c.width = d.frameW; c.height = d.frameH; const x = c.getContext('2d'); x.imageSmoothingEnabled = false; x.drawImage(img, i * d.frameW, 0, d.frameW, d.frameH, 0, 0, d.frameW, d.frameH); frames.push(c); } this.overrides[name] = frames; res(); };
      img.onerror = () => { console.warn('sprite override failed, using procedural:', name); res(); }; img.src = d.src;
    })));
    this.buildActors(); this.buildIcons(); this.buildMisc();
    this.source = Object.keys(this.overrides).length ? 'manifest+procedural' : 'procedural(pixel_matrices.json)';
  }
  put(name, bufs) { // bufs: PixBuf[] -> {frames, flash}
    const ov = this.overrides[name];
    const frames = ov || bufs.map((b) => b.toCanvas());
    const flash = ov ? ov : bufs.map((b) => b.flashWhite().toCanvas());
    this.sheets[name] = { frames, flash, w: frames[0].width, h: frames[0].height };
  }
  get(name) { return this.sheets[name]; }

  buildActors() {
    const R = this.cfg.matrices.rows;
    // mage: staff gem recolored per element (art: fire2 / water2 / earth2); 2 walk frames by alternating feet row
    const feetA = '..bb....bb..b.', feetB = '....bb.bb...b.';
    for (const e of ELEM_KEYS) {
      const core = { fire: 'fire2', water: 'water2', earth: 'earth2' }[e];
      const mk = (rows) => { const s = sprite(rows); return e === 'water' ? s : s.recolor({ water2: core }); };
      const idle = mk(R.MAGE);
      const w1 = mk([...R.MAGE.slice(0, -1), feetA]), w2 = mk([...R.MAGE.slice(0, -1), feetB]);
      this.put(`mage_${e}`, [idle, w1, idle, w2]);
    }
    const two = (rows) => { const a = sprite(rows); const b = new PixBuf(a.w, a.h); b.blit(a, 0, 1); for (let x = 0; x < a.w; x++) if (a.get(x, a.h - 1) !== T) b.px(x, a.h - 1, a.get(x, a.h - 1)); return [a, b]; };
    this.put('slime', two(R.SLIME)); this.put('boar', two(R.BOAR)); this.put('hexer', two(R.HEXER));
    this.put('gargoyle', two(R.GARGOYLE)); this.put('boarKing', two(R.BOARKING));
    for (const c of ELEM_KEYS) this.put(`golem_${c}`, [indexedRows(this.cfg.matrices.golem[c])]);
    this.put('bullet', [sprite(R.BULLET)]); this.put('xporb', [sprite(R.XPORB)]);
    this.put('skull', [sprite(['.ccc.', 'cOcOc', 'ccccc', '.c.c.'])]);
  }
  buildIcons() {
    const R = this.cfg.matrices.rows;
    const icons = { fire: R.ICON_FIRE, water: R.ICON_WATER, earth: R.ICON_EARTH };
    for (const [k, rows] of Object.entries(icons)) {
      const s = sprite(rows); this.put(`icon_${k}`, [s]);
      const dim = s.copy(); for (let y = 0; y < dim.h; y++) for (let x = 0; x < dim.w; x++) { const v = dim.get(x, y); if (v !== T && v !== K('outline') && (x + y) % 2 === 0) dim.px(x, y, 'g3'); }
      this.put(`icon_${k}_dim`, [dim]);
    }
    // upgrade card icons: small 12x12 matrices in palette chars
    const C = {
      resonance: ['....HH....', '..HmmmmH..', '.HmHHHHmH.', 'HmH.oo.HmH', 'HmH.BL.HmH', 'HmH.yy.HmH', '.HmHHHHmH.', '..HmmmmH..', '....HH....'],
      wind: ['..mmmm....', '.m....m...', 'm..GG..m..', 'm.G..G.m..', 'm.G.G..m..', '.m..G.m...', '..mm..m...', '.....m....', '...mm.....'],
      lava: ['.kkkkkkkk.', 'kkoYkkkokk', 'kkkoYkkokk', 'kkkkoykYkk', 'kkokkkoYkk', 'kkYokkkokk', 'kkkYokkkok', 'rrrrrrrrrr'],
      mud: ['..........', '..UUUUUU..', '.UVvUUUVU.', 'UUuVUUVuUU', 'UvUUUUUUvU', 'UUUUVvUUUU', '.UUUUUUUU.', '..uuuuuu..'],
      cataclysm: ['....W.....', '...oWB....', '...oWB....', '..yoWBy...', '.YyoWByY..', 'HoBWWWyoH.', '..yoWBy...', '.y.oWB.y..', 'H..oWB..H.'],
      catalyst: ['...cccc...', '...c..c...', '...c..c...', '..co..Bc..', '.coo.BBBc.', 'cooooyBBBc', 'cooyyyyBBc', '.cccccccc.'],
      mana: ['....L.....', '...LBL....', '..LBBBL...', '.LBBWBBL..', '.LBBBBBL..', '.LBBBBBL..', '..LBBBL...', '...ddd....'],
      ink: ['......cc..', '.....cxc..', '....cxc...', '...cxc....', '..cxc.....', '.BBc......', 'BBB.......', '.B........'],
      scroll: ['.yyyyyyyy.', 'ynccccccny', '.cc.c.c.c.', '.cBBBBBBc.', '.cc.c.c.c.', '.cBBBBBBc.', 'ynccccccny', '.yyyyyyyy.'],
      siphon: ['.B......B.', '..B....B..', '...B..B...', '....LL....', '...LWWL...', '...LWWL...', '....LL....', '...dddd...'],
      heart: ['.RR..RR..', 'RooRRooR.', 'RoYoooooR', 'RoooooooR', '.RoooooR.', '..RoooR..', '...RoR...', '....R....'],
      boots: ['..mm......', '.m..nnn...', '...nyyn...', 'mm.nyyn...', '...nyynn..', '..nyyyyynn', '.nnnnnnnnn', '.bbbbbbbbb'],
      ward: ['..HHHHHH..', '.HLLLLLLH.', '.HLBBBBLH.', '.HLBWBBLH.', '.HLBBBBLH.', '..HLBBLH..', '...HLLH...', '....HH....'],
      spring: ['....L.....', '...L.L....', '..L.B.L...', '...BBB....', '..BBWBB...', '.dBBBBBd..', 'ddddddddd.', '.mmmmmmm..'],
    };
    for (const [k, rows] of Object.entries(C)) this.put(`card_${k}`, [sprite(rows)]);
    this.sheets.card_fire = this.sheets.icon_fire; this.sheets.card_water = this.sheets.icon_water; this.sheets.card_earth = this.sheets.icon_earth;
  }
  buildMisc() {
    // rune nodes / tip per element (art_style_guide §5.1): even = 5x5 diamond, odd = 3x3 cross, both outlined
    for (const e of ELEM_KEYS) {
      const [, m, l] = ELEM3[e];
      const d = new PixBuf(7, 7); for (const [dx, dy] of [[0, -2], [-1, -1], [0, -1], [1, -1], [-2, 0], [-1, 0], [1, 0], [2, 0], [-1, 1], [0, 1], [1, 1], [0, 2]]) d.px(3 + dx, 3 + dy, m);
      d.px(3, 2, l); d.px(2, 3, l); d.px(3, 3, 'white'); d.outline();
      const c = new PixBuf(5, 5); for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1]]) c.px(2 + dx, 2 + dy, m); c.px(2, 2, 'white'); c.outline();
      const t = new PixBuf(6, 6); t.rect(1, 1, 4, 4, m); t.rect(2, 1, 2, 1, l); t.rect(1, 2, 1, 2, l); t.rect(2, 2, 2, 2, 'white'); t.outline();
      const g = new PixBuf(6, 6); g.rect(1, 1, 4, 4, 'g3'); g.rect(2, 2, 2, 2, 'stone'); g.outline();
      this.put(`rune_diamond_${e}`, [d]); this.put(`rune_cross_${e}`, [c]); this.put(`rune_tip_${e}`, [t]); this.put('rune_tip_fizzle', [g]);
      const gd = d.recolor({ [m]: 'g3', [l]: 'stone', white: 'stone' }); this.put(`rune_diamond_${e}_dim`, [gd]);
    }
    // cross flash (融合提示)
    const cf = new PixBuf(23, 23); const X = 11, Y = 11, L = 7;
    for (let i = -L; i <= L; i++) { const col = Math.abs(i) <= L - 3 ? 'white' : 'wind2'; cf.px(X + i, Y, col); cf.px(X, Y + i, col); }
    for (let i = 1; i < 4; i++) for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) cf.px(X + sx * i, Y + sy * i, i > 1 ? 'wind1' : 'white');
    cf.ring(X, Y, 10, 10, 'wind2', [2, 1]); this.put('cross_flash', [cf]);
    // warn "!" (foe1) and root star (cream)
    const ex = new PixBuf(5, 9); ex.rect(2, 1, 1, 4, 'foe1'); ex.rect(1, 1, 3, 1, 'foe1'); ex.rect(2, 6, 1, 1, 'foe1'); ex.rect(1, 2, 3, 2, 'foe1'); ex.outline(); this.put('warn', [ex]);
    const st = new PixBuf(5, 5); for (const [dx, dy] of [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]]) st.px(2 + dx, 2 + dy, 'cream'); this.put('star', [st]);
  }

  // ---------------- ground (port of draw_ground + pillar + top arena wall) ----------------
  buildGround(W, H, pillars) {
    const b = new PixBuf(W, H, 'g1'); const rnd = makeRng(42);
    for (let ty = 0; ty < H; ty += 16) for (let tx = 0; tx < W; tx += 16) {
      const r = rnd();
      b.rect(tx, ty, 16, 1, 'g2'); b.rect(tx, ty, 1, 16, 'g2'); b.rect(tx, ty + 15, 16, 1, 'g0'); b.rect(tx + 15, ty, 1, 16, 'g0');
      if (r < 0.3) { b.rect(tx + 1, ty + 7, 14, 1, 'g0'); b.rect(tx + 1, ty + 8, 14, 1, 'g2'); }
      if (r >= 0.3 && r < 0.45) { let x = tx + rnd.int(3, 10), y = ty + rnd.int(3, 8); for (let i = rnd.int(4, 7); i > 0; i--) { b.px(x, y, 'g0'); x += rnd.pick([0, 1, 1]); y += 1; } }
      if (rnd() < 0.35) { const x = tx + rnd.int(2, 12), y = ty + rnd.int(2, 12); b.px(x, y, 'g3'); b.px(x, y + 1, 'g0'); }
      if (r > 0.92) { const x = tx + rnd.int(1, 10), y = ty + rnd.int(9, 13); for (const [dx, dy] of [[0, 0], [1, 0], [2, 0], [1, -1], [3, 1]]) b.px(x + dx, y + dy, 'mud1'); }
    }
    // arena rim: top wall band (as mockup), side/bottom ledges
    for (let x = 0; x < W; x += 16) { b.rect(x, 0, 16, 20, 'g2'); b.rect(x, 20, 16, 12, 'g3'); b.rect(x, 0, 1, 32, 'g0'); b.rect(x + ((x / 16) % 2 ? 8 : 0), 26, 1, 6, 'g2'); b.rect(x, 25, 16, 1, 'g2'); }
    b.rect(0, 32, W, 2, 'outline');
    for (let y = 34; y < H; y += 16) { b.rect(0, y, 6, 16, 'g3'); b.rect(0, y, 6, 1, 'g2'); b.rect(6, y, 1, 16, 'outline'); b.rect(W - 6, y, 6, 16, 'g3'); b.rect(W - 6, y, 6, 1, 'g2'); b.rect(W - 7, y, 1, 16, 'outline'); }
    b.rect(0, H - 6, W, 6, 'g3'); b.rect(0, H - 7, W, 1, 'outline'); for (let x = 0; x < W; x += 16) b.rect(x, H - 6, 1, 6, 'g2');
    this.groundCanvas = b.toCanvas();
    // pillar sprite (16x32 + outline) baked once; drawn y-sorted with units
    const p = new PixBuf(18, 34); const x = 1, y = 1;
    p.rect(x + 2, y + 6, 12, 24, 'g3'); p.rect(x + 2, y + 6, 3, 24, 'stone'); p.rect(x + 11, y + 6, 3, 24, 'g2');
    for (let yy = y + 10; yy < y + 30; yy += 6) p.rect(x + 2, yy, 12, 1, 'g2');
    p.rect(x, y, 16, 6, 'stone'); p.rect(x, y + 4, 16, 2, 'g3'); p.rect(x + 1, y + 1, 6, 1, 'cream');
    p.rect(x, y + 28, 16, 4, 'g3'); p.rect(x, y + 28, 16, 1, 'stone'); p.px(x + 8, y + 14, 'g2'); p.px(x + 9, y + 15, 'g2'); p.px(x + 9, y + 16, 'g2'); p.rect(x + 3, y + 26, 2, 2, 'mud1');
    p.outline(); this.put('pillar', [p]);
    return this.groundCanvas;
  }

  // ---------------- periodic zone textures (used via createPattern, aligned to world coords) ----------------
  buildPatterns(ctx) {
    const mk = (w, h, fn) => { const b = new PixBuf(w, h); fn(b); return ctx.createPattern(b.toCanvas(), 'repeat'); };
    const rnd = makeRng(7);
    this.pat = {};
    this.pat.scorch = mk(40, 40, (b) => { for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) { const r = rnd(); b.px(x, y, r < 0.8 ? 'g0' : r < 0.93 ? 'fire0' : 'obsid'); } });
    // water: python rule (y + (x//3)%2) % 5 == 0 -> water1, else water0; period 6x5 -> 60x60 tile with highlights
    this.pat.water = [0, 1].map((f) => mk(60, 60, (b) => {
      for (let y = 0; y < 60; y++) for (let x = 0; x < 60; x++) b.px(x, y, ((y + f * 2 + (Math.floor(x / 3) % 2)) % 5 === 0) ? 'water1' : 'water0');
      const r2 = makeRng(11 + f); for (let i = 0; i < 14; i++) { const x = r2.int(0, 56), y = r2.int(1, 58); for (let k = 0; k < r2.int(3, 5); k++) b.px(x + k, y - (k % 2), 'water2'); }
      for (let i = 0; i < 9; i++) b.px(r2.int(0, 59), r2.int(0, 59), 'white');
    }));
    // mud: python mud_zone noise + bubbles
    this.pat.mud = [0, 1].map((f) => mk(48, 48, (b) => {
      for (let y = 0; y < 48; y++) for (let x = 0; x < 48; x++) { const n = Math.sin(x * 0.45 * (48 / 48) + 4) + Math.sin(y * 0.9 + x * 0.2); b.px(x, y, n > 1.0 ? 'mud0' : 'mud1'); }
      const big = sprite(['.VVV.', 'Vv.vV', 'V.u.V', '.VVV.'], null), small = sprite(['.V.', 'VuV', '.V.'], null), pop = sprite(['V...V', '.v.v.', '..V..'], null);
      const r2 = makeRng(5); for (let i = 0; i < 7; i++) { const s = [big, small, small, pop][(i + f) % 4]; const x = r2.int(0, 40), y = r2.int(0, 42); b.blit(s, x, y); if (s === big) b.px(x + 2, y + 2, 'white'); }
    }));
    this.pat.after = [0, 1].map((f) => mk(32, 32, (b) => { const r2 = makeRng(21 + f); for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) { const r = r2(); b.px(x, y, r < 0.86 ? 'g0' : r < 0.92 ? 'obsid' : r < 0.95 ? 'fire0' : r < 0.97 ? 'fire2' : r < 0.985 ? 'water1' : 'earth2'); } }));
    this.pat.wind = mk(16, 16, (b) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) if ((x + y) % 2 === 0 && (x * 3 + y * 5) % 7 === 0) b.px(x, y, 'wind0'); });
  }

  // fire column tile for one cell: 8 wide, 24 tall, cell occupies rows 16..23 (no outline: layer outline fire0 applied later)
  fireTile(cx, cy, frame) {
    const key = `fire|${(cx * 7 + cy * 3) % 6}|${cy % 4}|${frame}`; let c = this.cache.get(key); if (c) return c;
    const b = new PixBuf(8, 24); const rnd = makeRng((cx * 131 + cy * 17 + frame * 7919) >>> 0);
    for (let xx = 0; xx < 8; xx++) {
      const x = cx * 8 + xx;
      let hgt = 4 + Math.floor(6 * Math.abs(Math.sin(x * 0.55 + cy * 8 * 0.37 + frame * 1.7))) + rnd.int(0, 3);
      if (x % 5 === 0) hgt += 3;
      for (let k = 0; k < hgt; k++) { const f = k / hgt; b.px(xx, 23 - k, f < 0.3 ? 'fire1' : f < 0.72 ? 'fire2' : 'fire3'); }
      if (hgt >= 7) { b.px(xx, 23 - (hgt >> 1), 'fire3'); b.px(xx, 22 - (hgt >> 1), rnd() < 0.25 ? 'white' : 'fire3'); }
    }
    c = b.toCanvas(); this.cache.set(key, c); return c;
  }
  // 2.5D wall tile (earth hgt 9 / lava hgt 12). Returned canvas: 8 x (hgt+9); ground cell = bottom 8 rows.
  wallTile(kind, state, cx, frame = 0) {
    const key = `wall|${kind}|${state}|${cx % 6}|${frame}`; let c = this.cache.get(key); if (c) return c;
    const hgt = kind === 'earth' ? 9 : 12; const H = hgt + 9; const b = new PixBuf(8, H);
    const y = H - 8; const x = 0; const top = y - hgt, front = y + 8 - hgt; const par = cx % 2;
    if (kind === 'earth') {
      b.rect(x, top, 8, 8, 'earth2'); b.rect(x + 7, top, 1, 8, 'earth1'); b.rect(x, top + 7, 8, 1, 'earth1');
      b.px(x + 2, top + 2, 'cream'); b.px(x + 5, top + 4, 'earth1');
      b.rect(x, front, 8, hgt, 'earth1'); b.rect(x, front + 3, 8, 1, 'earth0'); b.rect(x, front + 6, 8, 1, 'earth0');
      b.px(x + (par ? 5 : 2), front + 7, 'earth0'); b.rect(x, front, 8, 1, 'earth0');
      b.px(x + (par ? 3 : 6), front + 1, 'earth0'); b.px(x + (par ? 3 : 6), front + 2, 'earth0');
      b.px(x + (par ? 1 : 4), front + 4, 'earth0'); b.px(x + (par ? 1 : 4), front + 5, 'earth0');
      b.rect(x, front + hgt - 1, 8, 1, 'earth0');
    } else {
      b.rect(x, top - 1, 8, 9, 'obsid'); b.rect(x, top - 1, 8, 1, 'g3'); b.rect(x, front, 8, hgt, 'obsid'); b.rect(x, front + hgt - 1, 8, 1, 'fire0');
      const k = cx % 3; const glowA = frame % 2 ? 'fire3' : 'fire2';
      for (const [dx, dy] of [[1 + k, 1], [2 + k, 2], [2 + k, 3], [3 + k, 4], [4 + (k % 2), 5], [4, 6]]) b.px(x + dx, top + dy, 'fire2');
      b.px(x + 2 + k, top + 2, glowA);
      for (let yy = 0; yy < hgt - 1; yy++) { const xx = 3 + Math.trunc(1.5 * Math.sin(yy * 1.3 + cx * 8 + frame * 0.9)); b.px(x + xx, front + yy, yy % 3 ? 'fire2' : 'fire3'); if (yy % 3 === 1) b.px(x + xx + 1, front + yy, 'fire1'); }
      b.px(x + 3, front + (hgt >> 1), frame === 2 ? 'fire3' : 'white');
    }
    const crack = kind === 'earth' ? 'outline' : 'fire3', chip = kind === 'earth' ? 'earth0' : 'outline';
    if (state >= 1) { const ccx = x + 2 + (cx % 3); for (const [px, py] of [[ccx, top + 1], [ccx + 1, top + 2], [ccx + 1, top + 3], [ccx, top + 4], [ccx + 1, top + 5], [ccx + 2, top + 6], [ccx + 2, front], [ccx + 1, front + 1], [ccx + 2, front + 2], [ccx + 3, front + 3]]) b.px(px, py, crack); b.px(ccx + 3, top + 3, chip); }
    if (state >= 2) { for (let yy = 0; yy < 4; yy++) for (let xx = 0; xx < 4 - yy; xx++) b.clear(x + 7 - xx, top + yy); b.px(x + 5, front + 2, crack); b.px(x + 6, front + 3, crack); b.px(x + 5, front + 4, crack); b.px(x + 1, front + hgt - 3, chip); b.px(x + 6, front + hgt - 2, chip); }
    c = b.toCanvas(); c.hgt = hgt; this.cache.set(key, c); return c;
  }
  // wind spiral (port of wind_zone), 4 rotation frames, cached per radius bucket
  windCanvas(R, frame) {
    R = Math.max(10, Math.round(R / 4) * 4); const key = `wind|${R}|${frame}`; let c = this.cache.get(key); if (c) return c;
    const S = Math.ceil(R * 2.4 + 20), cx = S / 2, cy = S / 2; const b = new PixBuf(S, S); const rnd = makeRng(R * 13 + frame);
    const arms = 3, steps = Math.max(120, Math.floor(R * 6.5)); const rot = -frame * (Math.PI / 6);
    for (let k = 0; k < arms; k++) {
      const off = (2 * Math.PI * k) / arms + rot;
      for (let i = 0; i < steps; i++) {
        const f = i / steps, th = off + f * 3.4 * Math.PI, r = 3 + R * f; const x = cx + r * Math.cos(th), y = cy + r * 0.62 * Math.sin(th);
        if (Math.floor(i / 7) % 4 === 3) continue;
        const col = f < 0.18 ? 'white' : f < 0.45 ? 'wind2' : f < 0.75 ? 'wind1' : 'wind0'; b.px(x, y, col);
        if (f > 0.15 && f < 0.9) b.px(x, y + 1, f < 0.4 ? 'wind2' : f < 0.7 ? 'wind1' : 'wind0');
        if (f > 0.3 && f < 0.8 && i % 2) b.px(x + 1, y, col);
      }
    }
    for (let i = 0; i < Math.floor(R * 1.6); i++) { const th = rnd() * 6.28, r = rnd() * R * 1.1; b.px(cx + r * Math.cos(th), cy + r * 0.62 * Math.sin(th) - rnd.int(0, 6), rnd.pick(['wind2', 'wind1', 'white'])); }
    const d = new PixBuf(S, S); for (let i = 0; i < Math.floor(R / 4); i++) { const th = rnd() * 6.28, r = R * (0.35 + rnd() * 0.6); const x = cx + r * Math.cos(th), y = cy + r * 0.62 * Math.sin(th) - rnd.int(2, 10); const cc = rnd.pick(['earth1', 'stone', 'earth2', 'fire2']); d.px(x, y, cc); d.px(x + 1, y, cc); }
    d.outline(); b.blit(d, 0, 0);
    c = b.toCanvas(); c.ox = cx; c.oy = cy; this.cache.set(key, c); if (this.cache.size > 900) this.trimCache(); return c;
  }
  // cataclysm burst frames (port of cataclysm()), p = 0..1 progress over 8 frames
  cataclysmCanvas(R, frame) {
    R = Math.max(16, Math.round(R / 4) * 4); const key = `cata|${R}|${frame}`; let c = this.cache.get(key); if (c) return c;
    const p = (frame + 1) / 8; const S = Math.ceil(R * 2.8 + 24), cx = Math.floor(S / 2), cy = Math.floor(S * 0.62); const b = new PixBuf(S, S); const rnd = makeRng(R * 7 + 3);
    b.ellipse(cx, cy, R * 0.55, R * 0.33, 'g0');
    for (let k = 0; k < 9; k++) { let th = (2 * Math.PI * k) / 9 + rnd() * 0.3, x = cx, y = cy; for (let i = 0; i < Math.floor(R * 0.95 * Math.min(1, p * 1.6)); i++) { th += rnd.range(-0.35, 0.35); x += Math.cos(th); y += Math.sin(th) * 0.6; b.px(x, y, 'outline'); if (i % 3 === 1 && i < R * 0.6) b.px(x, y - 1, 'fire2'); } }
    const RR = R * Math.min(1, 0.35 + p * 0.8); const seg = ['white', 'fire2', 'white', 'water1', 'white', 'earth2', 'white', 'mage1']; const steps = Math.floor(RR * 8);
    for (let i = 0; i < steps; i++) { const t = (2 * Math.PI * i) / steps; const col = seg[Math.floor((i * seg.length) / steps)]; if (i % 3) { b.px(cx + RR * Math.cos(t), cy + RR * 0.6 * Math.sin(t), col); b.px(cx + (RR - 2) * Math.cos(t), cy + (RR - 2) * 0.6 * Math.sin(t), i % 2 ? 'wind2' : col); } }
    const lay = new PixBuf(S, S); const rays = ['fire2', 'water1', 'earth2', 'mage1'];
    if (frame < 7) for (let k = 0; k < 8; k++) { const t = (2 * Math.PI * k) / 8 + Math.PI / 8; const L = R * (k % 2 === 0 ? 1.15 : 0.75) * Math.min(1, p * 1.5); for (let i = 0; i < Math.floor(L); i++) { const f = i / L; const x = cx + i * Math.cos(t), y = cy + i * 0.6 * Math.sin(t) - 6; const w = f < 0.35 ? 2 : f < 0.7 ? 1 : 0; for (let o = -w; o <= w; o++) lay.px(x + o * -Math.sin(t), y + o * Math.cos(t) * 0.6, o === 0 && f < 0.6 ? 'white' : rays[k % 4]); } }
    const top = Math.floor(cy - R * 1.5 * Math.min(1, p * 1.4));
    const fade = frame >= 6 ? 2 : 0;
    for (let y = top; y < cy - 2; y++) { const f = (y - top) / Math.max(1, cy - top); const half = 3 + Math.floor(3 * f) - fade; for (let x = cx - half; x <= cx + half; x++) { const band = (((Math.floor((y + (x - cx) * 2 + frame * 2) / 2)) % 3) + 3) % 3; let col = ['fire2', 'water1', 'earth2'][band]; if (Math.abs(x - cx) <= 1) col = 'white'; lay.px(x, y, col); } }
    for (let i = 0; i < 5; i++) { lay.px(cx - 2 + i, top - 1, 'white'); lay.px(cx, top - 3 + i, 'white'); } lay.px(cx, top - 4, 'white');
    lay.outline(); b.blit(lay, 0, 0);
    const fr = new PixBuf(S, S); for (let i = 0; i < Math.floor(R * 0.9); i++) { const th = rnd() * 6.28, r = R * rnd.range(0.4, 1.25) * (0.6 + p * 0.5); const x = cx + r * Math.cos(th), y = cy + r * 0.6 * Math.sin(th) - rnd.int(0, Math.floor(R * 0.6)); const cc = rnd.pick(['fire1', 'fire2', 'water1', 'water2', 'earth1', 'earth2', 'mage1', 'fire3']); const w = rnd.pick([1, 2, 2]); fr.rect(Math.floor(x), Math.floor(y), w, w > 1 ? 2 : 1, cc); }
    fr.outline(); b.blit(fr, 0, 0);
    for (let i = 0; i < Math.floor(R); i++) { const th = rnd() * 6.28, r = R * rnd.range(0.2, 1.3); b.px(cx + r * Math.cos(th), cy + r * 0.6 * Math.sin(th) - rnd.int(0, 20), rnd.pick(['white', 'fire3', 'water2', 'wind2'])); }
    b.ellipse(cx, cy - 6, 2, 2, 'white');
    c = b.toCanvas(); c.ox = cx; c.oy = cy; this.cache.set(key, c); return c;
  }
  // element button (port of element_button) – octagon r=20 + icon + selected halo
  buttonCanvas(elem, selected, dim, r = 20) {
    const key = `btn|${elem}|${selected}|${dim}|${r}`; let c = this.cache.get(key); if (c) return c;
    const S = 2 * r + 10, cx = S >> 1, cy = S >> 1; const b = new PixBuf(S, S); const [, m, l] = ELEM3[elem]; const cut = Math.floor(r * 0.42);
    const lay = new PixBuf(S, S);
    for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (Math.abs(x) + Math.abs(y) <= 2 * r - cut) {
      const edge = Math.abs(x) + Math.abs(y) >= 2 * r - cut - 1 || Math.abs(x) >= r - 1 || Math.abs(y) >= r - 1; let col;
      if (selected) { col = edge ? l : (elem === 'water' ? 'water0' : elem === 'fire' ? 'fire0' : 'earth0'); if (edge && Math.abs(x) + Math.abs(y) >= 2 * r - cut - 1 && y > 0) col = m; }
      else col = edge ? 'g3' : 'g1';
      lay.px(cx + x, cy + y, col);
    }
    lay.outline(); b.blit(lay, 0, 0);
    const icon = this.sheets[`icon_${elem}${dim ? '_dim' : ''}`].frames[0].buf; b.blit(icon, cx - (icon.w >> 1), cy - (icon.h >> 1));
    if (selected) { const R2 = r + 3; for (let y = -R2; y <= R2; y++) for (let x = -R2; x <= R2; x++) { const s = Math.abs(x) + Math.abs(y); if ((s === 2 * R2 - cut && Math.abs(x) <= R2 && Math.abs(y) <= R2) || ((Math.abs(x) === R2 || Math.abs(y) === R2) && s <= 2 * R2 - cut)) if ((x + y) % 2 === 0) b.px(cx + x, cy + y, m); }
      for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) b.px(cx + sx * (r - 3) + sx * 4, cy + sy * (r - 3) + sy * 4, 'white'); }
    c = b.toCanvas(); c.ox = cx; c.oy = cy; this.cache.set(key, c); return c;
  }
  joystickCanvas(jr) {
    const key = `joy|${jr}`; let c = this.cache.get(key); if (c) return c;
    const S = 2 * jr + 6, j = S >> 1; const b = new PixBuf(S, S);
    for (let y = -jr; y <= jr; y++) for (let x = -jr; x <= jr; x++) if (x * x + y * y <= jr * jr && (x + y + 1000) % 2 === 0) b.px(j + x, j + y, 'outline');
    b.ring(j, j, jr, jr, 'stone', [3, 2]); b.ring(j, j, jr - 2, jr - 2, 'g3', [2, 1]);
    for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) { const tx = j + dx * (jr - 7), ty = j + dy * (jr - 7); for (let i = 0; i < 3; i++) for (let k = -i; k <= i; k++) b.px(tx + (dy ? k : -dx * i), ty + (dx ? k : -dy * i), 'stone'); }
    c = b.toCanvas(); c.ox = j; c.oy = j; this.cache.set(key, c); return c;
  }
  knobCanvas(r = 13) {
    const key = `knob|${r}`; let c = this.cache.get(key); if (c) return c;
    const S = 2 * r + 4, k = S >> 1; const b = new PixBuf(S, S);
    for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y <= r * r) { b.px(k + x, k + y, (x + y + 100) % 2 === 0 ? 'stone' : 'g3'); if (x * x + y * y > (r - 2) * (r - 2)) b.px(k + x, k + y, x + y < 0 ? 'cream' : 'stone'); }
    b.outline(); c = b.toCanvas(); c.ox = k; c.oy = k; this.cache.set(key, c); return c;
  }
  panel(w, h, fill = 'g1', edge = 'g3') { // generic pixel panel with outline + top highlight
    const key = `panel|${w}|${h}|${fill}|${edge}`; let c = this.cache.get(key); if (c) return c;
    const b = new PixBuf(w + 2, h + 2); b.rect(1, 1, w, h, fill); b.rect(1, 1, w, 1, edge); b.rect(1, 1, 1, h, edge); b.rect(1, h, w, 1, 'outline'); b.outline();
    c = b.toCanvas(); this.cache.set(key, c); return c;
  }
  trimCache() { let n = 0; for (const k of this.cache.keys()) { if (k.startsWith('wind|') || k.startsWith('cata|')) { this.cache.delete(k); if (++n > 300) break; } } }
}
