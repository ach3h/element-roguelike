// FX state: hard-edged palette particles (Noita-like grain), damage numbers, rings, bursts, screen shake, toasts, banners.
// Visual only — gameplay never reads from here.
import { HEX } from './pixel.js';
import { FIRE, WATER, EARTH } from '../core/util.js';

export class Fx {
  constructor(game) { this.g = game; this.reset(); }
  reset() { this.parts = []; this.nums = []; this.toasts = []; this.banner = null; this.rings = []; this.catas = []; this.bursts = []; this.flashes = []; this.shakeT = 0; this.shakeA = 0; this.white = 0; this.btnShake = [0, 0, 0]; this.mpFlash = 0; this.debris = []; this.switchT = -9; this.collapses = []; this.hits = []; this.runeFlashes = []; }
  now() { return this.g.time; }
  p(x, y, vx, vy, life, col, size = 1, grav = 0, outline = false, prio = 1) {
    const max = this.g.cfg.tuning.maxParticles; if (this.parts.length >= max) { if (prio < 2) return; this.parts.shift(); }
    this.parts.push({ x, y, vx, vy, life, max: life, col: HEX(col), size, grav, outline });
  }
  update(dt) {
    for (const q of this.parts) { q.life -= dt; q.vy += q.grav * dt; q.x += q.vx * dt; q.y += q.vy * dt; }
    if (this.parts.length && (this.g.frame & 7) === 0) this.parts = this.parts.filter((q) => q.life > 0);
    for (const n of this.nums) { n.t += dt; n.y -= 20 * dt; } this.nums = this.nums.filter((n) => n.t < 0.6);
    const keep = (a, d) => a.filter((r) => this.now() - r.t0 < (r.dur ?? d));
    this.rings = keep(this.rings, 0.35); this.catas = keep(this.catas, 1.2); this.bursts = keep(this.bursts, 0.5); this.flashes = keep(this.flashes, 0.3); this.debris = keep(this.debris, 2); this.collapses = keep(this.collapses, 0.3); this.hits = keep(this.hits, 0.5); this.runeFlashes = keep(this.runeFlashes, 0.36);
    if (this.shakeT > 0) this.shakeT -= dt;
    if (this.white > 0) this.white--;
    // ambient zone grain (Noita style): embers above fire, bubbles in water, dust off cracked walls
    const grid = this.g.grid, vp = this.g.vp, rng = this.g.rng;
    if ((this.g.frame & 1) === 0) for (let k = 0; k < 24; k++) {
      const x = vp.viewL + rng() * vp.logicalW, y = vp.viewT + rng() * vp.logicalH; const [cx, cy] = grid.cellOf(x, y); if (!grid.inb(cx, cy)) continue; const i = cy * grid.W + cx;
      if (grid.ttl[FIRE][i] > 0) this.p(x, y - 10, (rng() - 0.5) * 10, -18 - rng() * 22, 0.5 + rng() * 0.4, rng() < 0.2 ? 'white' : rng() < 0.6 ? 'fire3' : 'fire2', 1, 0, false, 0);
      else if (grid.ttl[WATER][i] > 0 && rng() < 0.3) this.p(x, y, grid.wdx[i] * 12, grid.wdy[i] * 12, 0.5, 'white', 1, 0, false, 0);
      else if (grid.solidKind[i] === 2 && rng() < 0.5) this.p(x, y - 14, (rng() - 0.5) * 8, -20 - rng() * 20, 0.6, rng() < 0.5 ? 'fire3' : 'fire2', 1, 0, false, 0);
      else if (grid.solidKind[i] === 1 && grid.wallVisual(i) === 2 && rng() < 0.3) this.p(x, y - 4, (rng() - 0.5) * 10, 10, 0.4, 'earth2', 1, 60, false, 0);
    }
  }
  shake(t, a) { this.shakeT = Math.max(this.shakeT, t); this.shakeA = Math.max(this.shakeT > 0 ? this.shakeA : 0, a); }
  shakeOffset() { if (this.shakeT <= 0) return [0, 0]; const a = Math.round(this.shakeA); return [Math.round((Math.random() * 2 - 1) * a), Math.round((Math.random() * 2 - 1) * a)]; }
  damageNumber(x, y, v, col) { this.nums.push({ x: x + (Math.random() * 6 - 3), y, val: Math.max(1, Math.round(v)), col, t: 0 }); if (this.nums.length > 80) this.nums.shift(); }
  toast(text, col = 'cream', big = false) { this.toasts.push({ text, col, big, t0: performance.now() }); if (this.toasts.length > 4) this.toasts.shift(); }
  bannerShow(text, sub, col = 'fire3') { this.banner = { text, sub, col, t0: performance.now() }; }
  ring(x, y, R, col) { this.rings.push({ x, y, R, col, t0: this.now(), dur: 0.35 }); }
  nodeArmed(n, cells) {
    const r = this.g.rng;
    if (n.element === EARTH) for (let k = 0; k < 3; k++) this.p(n.x + (r() - 0.5) * 14, n.y + 3, (r() - 0.5) * 20, -10 - r() * 10, 0.35, r() < 0.5 ? 'earth2' : 'g3', 1, 40, false, 0);
    else if (n.element === FIRE) this.p(n.x, n.y - 6, (r() - 0.5) * 10, -30, 0.4, 'fire3', 1, 0, false, 0);
  }
  wallSpark(x, y, lava) { const r = this.g.rng; if (!this.hits.some((h) => Math.abs(h.x - x) < 10 && Math.abs(h.y - y) < 10 && this.now() - h.t0 < 0.2)) this.hits.push({ x, y: y - 4, t0: this.now(), dur: 0.5 }); if (this.hits.length > 12) this.hits.shift(); for (let k = 0; k < 5; k++) this.p(x + (r() - 0.5) * 4, y - 6, (r() - 0.5) * 60, -20 - r() * 40, 0.25, k === 0 ? 'white' : lava ? 'fire3' : 'cream', 1, 120, false, 2); for (let k = 0; k < 2; k++) this.p(x, y - 4, (r() - 0.5) * 50, -30, 0.5, lava ? 'obsid' : 'earth1', 2, 160, true, 2); }
  wallBreak(ev) { const r = this.g.rng, lava = ev.kind === 2; for (let k = 0; k < 10; k++) this.p(ev.x + (r() - 0.5) * 8, ev.y - 8, (r() - 0.5) * 90, -40 - r() * 60, 0.6, lava ? (k % 2 ? 'obsid' : 'fire2') : (k % 2 ? 'earth1' : 'earth2'), 2, 200, true, 2); this.debris.push({ x: ev.x - 6, y: ev.y + 2, lava, t0: this.now(), dur: 2, seed: ev.i }); if (!this.collapses.some((c) => Math.abs(c.x - ev.x) < 12 && Math.abs(c.y - ev.y) < 12 && this.now() - c.t0 < 0.15)) this.collapses.push({ x: ev.x, y: ev.y + 4, t0: this.now(), dur: 0.3 }); this.flashes.push({ x: ev.x, y: ev.y - 6, t0: this.now(), dur: 0.08, small: true }); }
  death(e) { const r = this.g.rng; const cols = e.def.deathCols || ['earth1', 'earth2']; const n = e.def.boss ? 40 : e.def.elite ? 20 : 8; const hy = Math.min(24, (e.def.h || 10) * 1.2); for (let k = 0; k < n; k++) this.p(e.x, e.y - hy, (r() - 0.5) * 80, -30 - r() * 50, 0.5 + r() * 0.3, k === 0 ? 'white' : cols[k % cols.length], 2, 160, true, 2); if (e.def.boss || e.def.elite) this.cataclysm({ cx: e.x, cy: e.y, r: 40, visualOnly: true }); }
  pillarReady(p) { this.runeFlashes.push({ x: p.x, y: p.y - 30, t0: this.now(), dur: 0.36 }); const cols = [['fire2', 'fire3'], ['water1', 'water2'], ['earth1', 'earth2']][p.element]; for (let k = 0; k < 8; k++) this.p(p.x + (Math.random() - 0.5) * 16, p.y - 20 - Math.random() * 20, 0, -20 - Math.random() * 20, 0.5, cols[k % 2], 1, 0, false, 1); }
  pillarTrigger(p, kind) { this.runeFlashes.push({ x: p.x, y: p.y - 30, t0: this.now(), dur: 0.36 }); this.runeFlashes.push({ x: p.x, y: p.y - 4, t0: this.now() + 0.05, dur: 0.36 }); this.shake(0.2, kind === 'cataclysm' ? 3 : 2); this.rings.push({ x: p.x, y: p.y, R: 116, col: { wind: '@s', lava: '@d', mud: '@B', cataclysm: '@G' }[kind] || '@W', t0: this.now(), dur: 0.35 }); }
  emberBlast(x, y, R, full) { this.hits.push({ x, y: y - 6, t0: this.now(), dur: 0.5 }); this.rings.push({ x, y, R, col: full ? '@e' : '@d', t0: this.now(), dur: 0.3 }); const r = this.g.rng; for (let k = 0; k < (full ? 26 : 8); k++) { const a = r() * 6.28, s = 30 + r() * (full ? 110 : 50); this.p(x, y - 6, Math.cos(a) * s, Math.sin(a) * s * 0.6 - 30, 0.45, ['@c', '@d', '@e', 'white'][k % 4], k % 3 ? 1 : 2, 120, k % 3 === 0, 2); } if (full) this.shake(0.18, 2); }
  split(e) { const r = this.g.rng; for (let k = 0; k < 12; k++) this.p(e.x + (r() - 0.5) * 10, e.y - 8, (r() - 0.5) * 60, -20 - r() * 30, 0.5, ['@r', '@s', '@B'][k % 3], 1, 60, false, 2); }
  switchFlash(p) { this.switchT = this.now(); }
  buttonShake(el, t) { this.btnShake[el] = performance.now() + t * 1000; }
  lavaBurst(x, y, R) { this.bursts.push({ x, y, R, t0: this.now(), dur: 0.5 }); const r = this.g.rng; for (let k = 0; k < 18; k++) { const a = r() * 6.28; this.p(x, y, Math.cos(a) * (40 + r() * 60), Math.sin(a) * 30 - 30, 0.5, k % 3 ? 'fire2' : 'fire3', k % 4 ? 1 : 2, 80, k % 4 === 0, 2); } this.shake(0.15, 1.5); }
  stomp(x, y, R) { this.rings.push({ x, y, R, col: 'foe1', t0: this.now(), dur: 0.3 }); }
  boltPop(x, y) { for (let k = 0; k < 4; k++) this.p(x, y, (Math.random() - 0.5) * 40, (Math.random() - 0.5) * 40, 0.2, k ? 'foe2' : 'white', 1, 0, false, 1); }
  reaction(kind, z) { this.flashes.push({ x: z.cx, y: z.cy, t0: this.now(), dur: 0.3 }); const col = { wind: 'wind2', lava: 'fire3', mud: 'moss' }[kind]; const r = this.g.rng; for (let k = 0; k < 14; k++) this.p(z.cx + (r() - 0.5) * z.r, z.cy + (r() - 0.5) * z.r * 0.6, (r() - 0.5) * 30, -20 - r() * 30, 0.5, k % 3 ? col : 'white', 1, 0, false, 2); if (kind === 'wind') for (let k = 0; k < 10; k++) this.p(z.cx + (r() - 0.5) * 16, z.cy, (r() - 0.5) * 10, -20 - r() * 20, 0.35, 'wind2', 2, 0, false, 2); }
  reactionGrow(kind, g) { const col = { wind: 'wind2', lava: 'fire3', mud: 'moss' }[kind]; const r = this.g.rng; for (let k = 0; k < 5; k++) this.p(g.cx + (r() - 0.5) * g.r, g.cy + (r() - 0.5) * g.r * 0.6, (r() - 0.5) * 20, -15 - r() * 20, 0.4, col, 1, 0, false, 2); }
  cataclysm(ev) { this.catas.push({ x: ev.cx, y: ev.cy, R: ev.r, t0: this.now(), dur: 1.2 }); if (ev.visualOnly) return; this.white = 2; this.shake(this.g.cfg.tuning.shakeCataclysm, 3); const r = this.g.rng; const cols = ['fire2', 'water1', 'earth2', 'mage1', 'fire3', 'water2']; for (let k = 0; k < 60; k++) { const a = r() * 6.28, s = 40 + r() * 120; this.p(ev.cx, ev.cy - 8, Math.cos(a) * s, Math.sin(a) * s * 0.6 - 60, 0.7 + r() * 0.5, cols[k % cols.length], k % 3 ? 1 : 2, 160, k % 3 === 0, 2); } }
  fizzle(s) { this.mpFlash = performance.now() + 300; this.fizzleNodes = { ids: s.nodes.slice(-3).map((n) => n.id), until: this.now() + 0.2 }; }
}
