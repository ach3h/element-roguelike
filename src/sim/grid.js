// SpellGrid (mvp_spec §4.4 / §7.3): 1280x640 arena, 8px cells (160x80). Per-element ttl, solid walls, reaction locks.
import { SOLID_NONE, SOLID_EARTH, SOLID_LAVA, FIRE, WATER, EARTH } from '../core/util.js';

export class SpellGrid {
  constructor(t) {
    this.CELL = t.cell; this.W = Math.floor(t.arenaW / t.cell); this.H = Math.floor(t.arenaH / t.cell); const N = this.N = this.W * this.H;
    this.ttl = [new Float32Array(N), new Float32Array(N), new Float32Array(N)];
    this.owner = [new Int32Array(N), new Int32Array(N), new Int32Array(N)];
    this.wdx = new Float32Array(N); this.wdy = new Float32Array(N);
    this.solidKind = new Uint8Array(N); this.solidHp = new Float32Array(N); this.solidMaxHp = new Float32Array(N); this.solidTtl = new Float32Array(N);
    this.solidBorn = new Float32Array(N); this.solidHit = new Float32Array(N).fill(-9);
    this.reactLock = new Float32Array(N); this.reactZone = new Uint16Array(N);
    this.staticBlock = new Uint8Array(N);
    this.wallVersion = 0; // bump when solids change -> flow field dirty
    this.events = []; // {type:'expire'|'break', ...}
  }
  reset() {
    for (let e = 0; e < 3; e++) { this.ttl[e].fill(0); this.owner[e].fill(0); }
    this.solidKind.fill(0); this.solidHp.fill(0); this.solidMaxHp.fill(0); this.solidTtl.fill(0); this.reactLock.fill(0); this.reactZone.fill(0); this.solidHit.fill(-9);
    this.wallVersion++; this.events.length = 0;
  }
  idx(cx, cy) { return cy * this.W + cx; }
  inb(cx, cy) { return cx >= 0 && cy >= 0 && cx < this.W && cy < this.H; }
  cellOf(x, y) { return [Math.floor(x / this.CELL), Math.floor(y / this.CELL)]; }
  isSolidC(cx, cy) { if (!this.inb(cx, cy)) return true; const i = cy * this.W + cx; return this.solidKind[i] !== 0 || this.staticBlock[i] !== 0; }
  isWallC(cx, cy) { return this.inb(cx, cy) && this.solidKind[cy * this.W + cx] !== 0; } // breakable magic wall
  isSolidAt(x, y) { return this.isSolidC(Math.floor(x / this.CELL), Math.floor(y / this.CELL)); }
  armed(i, e) { return this.ttl[e][i] > 0; }
  // cells whose center falls inside circle
  circleCells(x, y, r, out = []) {
    const C = this.CELL; const x0 = Math.max(0, Math.floor((x - r) / C)), x1 = Math.min(this.W - 1, Math.floor((x + r) / C));
    const y0 = Math.max(0, Math.floor((y - r) / C)), y1 = Math.min(this.H - 1, Math.floor((y + r) / C));
    for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++) { const dx = cx * C + C / 2 - x, dy = cy * C + C / 2 - y; if (dx * dx + dy * dy <= r * r) out.push(cy * this.W + cx); }
    return out;
  }
  // cells overlapped by a circle (circle vs cell AABB), used for "enemy is in zone"
  overlapCells(x, y, r, out = []) {
    const C = this.CELL; const x0 = Math.max(0, Math.floor((x - r) / C)), x1 = Math.min(this.W - 1, Math.floor((x + r) / C));
    const y0 = Math.max(0, Math.floor((y - r) / C)), y1 = Math.min(this.H - 1, Math.floor((y + r) / C));
    for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++) { const nx = Math.max(cx * C, Math.min(x, cx * C + C)), ny = Math.max(cy * C, Math.min(y, cy * C + C)); const dx = nx - x, dy = ny - y; if (dx * dx + dy * dy < r * r) out.push(cy * this.W + cx); }
    return out;
  }
  // write an armed node into the grid; returns covered cell indices
  stampNode(node, dur, opts, now) {
    const e = node.element; const cells = this.circleCells(node.x, node.y, opts.brushRadius);
    for (const i of cells) {
      if (this.staticBlock[i]) continue;
      this.ttl[e][i] = Math.max(this.ttl[e][i], dur); this.owner[e][i] = node.id;
      if (e === WATER) { this.wdx[i] = node.dir.x; this.wdy[i] = node.dir.y; }
      if (e === EARTH && this.solidKind[i] !== SOLID_LAVA) {
        const hp = opts.earthHp;
        if (this.solidKind[i] !== SOLID_EARTH) { this.solidKind[i] = SOLID_EARTH; this.solidHp[i] = hp; this.solidMaxHp[i] = hp; this.solidBorn[i] = now; this.wallVersion++; }
        else { this.solidMaxHp[i] = Math.max(this.solidMaxHp[i], hp); this.solidHp[i] = Math.max(this.solidHp[i], hp); }
        this.solidTtl[i] = Math.max(this.solidTtl[i], dur);
      }
    }
    return cells;
  }
  clearOwned(nodeId, e) { // FIFO node eviction (§3.4)
    const o = this.owner[e], t = this.ttl[e];
    for (let i = 0; i < this.N; i++) if (o[i] === nodeId && t[i] > 0) { t[i] = 0; if (e === EARTH && this.solidKind[i] === SOLID_EARTH) this.removeSolid(i); }
  }
  removeSolid(i) { this.solidKind[i] = SOLID_NONE; this.solidHp[i] = 0; this.solidTtl[i] = 0; this.wallVersion++; }
  convertToLava(cells, hp, ttl, now) { // C9: keep & strengthen blocking
    for (const i of cells) { if (this.staticBlock[i]) continue; this.solidKind[i] = SOLID_LAVA; this.solidMaxHp[i] = hp; this.solidHp[i] = hp; this.solidTtl[i] = ttl; if (!this.solidBorn[i] || now - this.solidBorn[i] > 0.3) this.solidBorn[i] = now - 0.2; }
    this.wallVersion++;
  }
  damageSolid(i, dmg, now) {
    if (!this.solidKind[i]) return null;
    this.solidHp[i] -= dmg; this.solidHit[i] = now;
    if (this.solidHp[i] <= 0) {
      const kind = this.solidKind[i]; this.removeSolid(i); if (kind === SOLID_EARTH) this.ttl[EARTH][i] = 0;
      const cx = i % this.W, cy = (i / this.W) | 0; const ev = { type: 'break', kind, i, x: cx * this.CELL + 4, y: cy * this.CELL + 4, zone: this.reactZone[i] };
      this.events.push(ev); return ev;
    }
    return { type: 'hit', kind: this.solidKind[i], i };
  }
  wallVisual(i) { const f = this.solidHp[i] / Math.max(1, this.solidMaxHp[i]); return f > 0.66 ? 0 : f > 0.33 ? 1 : 2; }
  update(dt) {
    const N = this.N;
    for (let e = 0; e < 3; e++) { const t = this.ttl[e]; for (let i = 0; i < N; i++) if (t[i] > 0) { t[i] -= dt; if (t[i] < 0) t[i] = 0; } }
    const sk = this.solidKind, st = this.solidTtl, rl = this.reactLock;
    for (let i = 0; i < N; i++) {
      if (rl[i] > 0) rl[i] -= dt;
      if (sk[i]) { st[i] -= dt; if (st[i] <= 0) { const kind = sk[i]; this.removeSolid(i); if (kind === SOLID_EARTH) this.ttl[EARTH][i] = 0; this.events.push({ type: 'expire', kind, i }); } }
      else if (this.ttl[EARTH][i] > 0 && sk[i] === 0 && false) { /* earth ground without wall never occurs */ }
    }
  }
  countSolid(kind) { let n = 0; for (let i = 0; i < this.N; i++) if (this.solidKind[i] === kind) n++; return n; }
  countArmed(e) { let n = 0; const t = this.ttl[e]; for (let i = 0; i < this.N; i++) if (t[i] > 0) n++; return n; }
}
