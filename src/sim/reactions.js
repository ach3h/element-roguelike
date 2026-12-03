// ReactionSystem (mvp_spec §4.3/§4.4): 10 Hz connected-component detection on the SpellGrid.
// Priority: Cataclysm (path α: F+W+E armed; path β: binary zone + missing element) -> binary reactions.
// No gesture recognition (C11): only cell overlap matters.
import { FIRE, WATER, EARTH, SOLID_EARTH, SOLID_LAVA } from '../core/util.js';

const MASK_TO_REACTION = { 3: 'wind', 5: 'lava', 6: 'mud' };
const THIRD = { wind: EARTH, lava: WATER, mud: FIRE };
const GROW_SEC = 1.5; // window in which a fresh binary zone absorbs adjacent new overlap

export class ReactionSystem {
  constructor(game) {
    this.g = game; this.grid = game.grid; this.cfg = game.cfg; this.zones = new Map(); this.nextId = 1; this.acc = 0;
    const N = this.grid.N; this.cand = new Uint8Array(N); this.mark = new Int32Array(N); this.cataLock = new Float32Array(N); this.stack = new Int32Array(N);
  }
  reset() { this.zones.clear(); this.nextId = 1; this.cataLock.fill(0); this.acc = 0; }
  update(dt) {
    for (let i = 0; i < this.grid.N; i++) if (this.cataLock[i] > 0) this.cataLock[i] -= dt;
    this.updateZones(dt);
    this.acc += dt; const step = 1 / this.cfg.tuning.reactHz;
    if (this.acc >= step) { this.acc -= step; if (this.acc > step) this.acc = 0; this.detect(); }
  }
  // ---------- detection ----------
  detect() {
    const G = this.grid, W = G.W, H = G.H, N = G.N, m = this.g.mods, t = this.cfg.tuning;
    const tf = G.ttl[FIRE], tw = G.ttl[WATER], te = G.ttl[EARTH];
    const cand = this.cand; cand.fill(0);
    let anyCata = false;
    const armedNear = (i, arr) => { if (arr[i] > 0) return true; const x = i % W; return (x > 0 && arr[i - 1] > 0) || (x < W - 1 && arr[i + 1] > 0) || (i >= W && arr[i - W] > 0) || (i < N - W && arr[i + W] > 0); };
    for (let i = 0; i < N; i++) {
      if (this.cataLock[i] > 0) continue;
      if (tf[i] > 0 && tw[i] > 0 && te[i] > 0) { cand[i] = 1; anyCata = true; continue; } // α
      const zid = G.reactZone[i]; if (!zid) continue; const z = this.zones.get(zid); if (!z || z.kind === 'aftershock') continue;
      if (z.kind === 'lava' && G.solidKind[i] !== SOLID_LAVA) continue;
      const third = THIRD[z.kind]; if (armedNear(i, G.ttl[third])) { cand[i] = 2; anyCata = true; } // β
    }
    const minCata = m.minCataCells ?? t.minCataclysmCells;
    if (anyCata) for (const comp of this.components((i) => cand[i] !== 0, () => true)) {
      if (comp.length < minCata) continue;
      const path = comp.some((i) => cand[i] === 1) && !comp.some((i) => cand[i] === 2) ? 'alpha' : 'beta';
      this.cataclysm(comp, path);
    }
    // binary
    const lockOk = (i) => G.reactLock[i] <= 0 && this.cataLock[i] <= 0;
    const maskOf = (i) => (tf[i] > 0 ? 1 : 0) | (tw[i] > 0 ? 2 : 0) | (te[i] > 0 ? 4 : 0);
    cand.fill(0); let anyBin = false;
    // a cell locked by a still-growing zone of the SAME kind may extend that zone (a stroke drawn across an
    // existing element keeps feeding one continuous reaction instead of leaving chopped leftovers)
    const growOk = (i, mk) => { if (this.cataLock[i] > 0) return false; const z = this.zoneAt(i); return !!z && z.kind === MASK_TO_REACTION[mk] && this.g.time - z.born < GROW_SEC; };
    const KIND_MASK = { wind: 3, lava: 5, mud: 6 };
    for (let i = 0; i < N; i++) {
      if (G.staticBlock[i]) continue; const mk = maskOf(i);
      if ((mk === 3 || mk === 5 || mk === 6) && (lockOk(i) || growOk(i, mk))) { cand[i] = mk; anyBin = true; continue; }
      // one element of the pair painted into a fresh zone of that kind (its partner was consumed by the zone) also extends it
      if (mk === 1 || mk === 2 || mk === 4) { const z = this.zoneAt(i); if (z && KIND_MASK[z.kind] && (KIND_MASK[z.kind] & mk) && !(z.kind === 'lava' && mk !== 4) && growOk(i, KIND_MASK[z.kind])) { cand[i] = KIND_MASK[z.kind]; anyBin = true; } }
    }
    const minReact = m.minReactCells ?? t.minReactCells;
    if (anyBin) for (const comp of this.components((i) => cand[i] !== 0, (a, b) => cand[a] === cand[b])) {
      if (comp.length < minReact) continue; this.binary(MASK_TO_REACTION[cand[comp[0]]], comp);
    }
  }
  components(pred, same) {
    const G = this.grid, W = G.W, N = G.N, mark = this.mark, st = this.stack; mark.fill(0); const out = []; let label = 0;
    for (let s = 0; s < N; s++) {
      if (mark[s] || !pred(s)) continue; label++; const comp = []; let sp = 0; st[sp++] = s; mark[s] = label;
      while (sp) { const i = st[--sp]; comp.push(i); const x = i % W;
        const nb = [x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i - W, i + W];
        for (const j of nb) if (j >= 0 && j < N && !mark[j] && pred(j) && same(i, j)) { mark[j] = label; st[sp++] = j; } }
      out.push(comp);
    }
    return out;
  }
  dilate(cells, d) {
    const G = this.grid, W = G.W, H = G.H; const set = new Set(cells);
    if (d <= 0) return [...set];
    for (const i of cells) { const x = i % W, y = (i / W) | 0; for (let dy = -d; dy <= d; dy++) for (let dx = -d; dx <= d; dx++) { if (Math.abs(dx) + Math.abs(dy) > d + (d > 1 ? 1 : 0)) continue; const nx = x + dx, ny = y + dy; if (nx >= 0 && ny >= 0 && nx < W && ny < H && !G.staticBlock[ny * W + nx]) set.add(ny * W + nx); } }
    return [...set];
  }
  geom(cells) {
    const C = this.grid.CELL, W = this.grid.W; let sx = 0, sy = 0; for (const i of cells) { sx += (i % W) * C + C / 2; sy += ((i / W) | 0) * C + C / 2; }
    const cx = sx / cells.length, cy = sy / cells.length; let r = 0; for (const i of cells) { const dx = (i % W) * C + C / 2 - cx, dy = ((i / W) | 0) * C + C / 2 - cy; r = Math.max(r, Math.hypot(dx, dy)); }
    return { cx, cy, r: r + C / 2 };
  }
  binary(kind, comp) {
    const G = this.grid, def = this.cfg.reactionById[kind], m = this.g.mods, now = this.g.time;
    const D = this.dilate(comp, m.binaryDilate ?? def.dilateCells);
    const [a, b] = { wind: [FIRE, WATER], lava: [FIRE, EARTH], mud: [WATER, EARTH] }[kind];
    // merge into an adjacent growing zone of the same kind (no second reaction event / toast)
    let host = null; const W = G.W;
    for (const i of D) { const x = i % W; for (const j of [i, x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i - W, i + W]) { if (j < 0 || j >= G.N) continue; const z = this.zoneAt(j); if (z && z.kind === kind && now - z.born < GROW_SEC) { host = z; break; } } if (host) break; }
    const id = host ? host.id : this.nextId++; if (this.nextId > 65000) this.nextId = 1;
    let dur = def.duration * (m.reactionDurMul || 1);
    if (kind === 'wind') dur += m.windDurAdd || 0; if (kind === 'lava') dur += m.lavaDurAdd || 0; if (kind === 'mud') dur += m.mudDurAdd || 0;
    for (const i of D) { G.ttl[a][i] = 0; G.ttl[b][i] = 0; G.reactLock[i] = Math.max(0, def.lockSec - (m.lockReduce || 0)); G.reactZone[i] = id; }
    if (kind === 'mud') for (const i of D) if (G.solidKind[i] === SOLID_EARTH) G.removeSolid(i);
    if (kind === 'lava') G.convertToLava(D, this.cfg.tuning.earthCellHp * def.cellHpMul * (m.lavaHpMul || 1), dur + 0.1, now);
    if (host) {
      const set = new Set(host.cells); for (const i of D) set.add(i); host.cells = [...set];
      const g = this.geom(host.cells); host.cx = g.cx; host.cy = g.cy; host.r = g.r; host.ttl = Math.max(host.ttl, dur * 0.9); host.grown = (host.grown || 0) + 1;
      if (kind === 'lava') { for (const i of host.cells) if (G.solidKind[i] === SOLID_LAVA) G.solidTtl[i] = Math.max(G.solidTtl[i], host.ttl + 0.1); }
      this.g.fx.reactionGrow?.(kind, this.geom(D)); return host;
    }
    const g = this.geom(D);
    const z = { id, kind, cells: D, ttl: dur, dur, cx: g.cx, cy: g.cy, r: g.r, born: now };
    this.zones.set(id, z);
    this.g.onReaction(kind, z, 'binary');
    return z;
  }
  cataclysm(comp, path) {
    const def = this.cfg.reactionById.cataclysm, m = this.g.mods, burst = def.onBurst;
    const dil = burst.dilateCells + (m.cataDilateAdd || 0);
    const B = this.dilate(comp, dil), A = this.dilate(comp, burst.aftershockDilate);
    const gc = this.geom(comp);
    this.burst(B, A, gc.cx, gc.cy, this.geom(B).r, path, comp.length, null);
  }
  // shared Cataclysm resolution: consume elements / walls (the only path that eats lava walls) / involved zones,
  // lock cells, lay the aftershock zone, then let Game resolve burst damage + knock-up.
  burst(B, A, cx, cy, r, path, cells, extra) {
    const G = this.grid, def = this.cfg.reactionById.cataclysm, m = this.g.mods, now = this.g.time;
    const involved = new Set();
    for (const i of B) { G.ttl[FIRE][i] = 0; G.ttl[WATER][i] = 0; G.ttl[EARTH][i] = 0; if (G.reactZone[i]) involved.add(G.reactZone[i]); if (G.solidKind[i]) G.removeSolid(i); this.cataLock[i] = def.lockSec; G.reactLock[i] = def.lockSec; }
    // consume only the blasted part of involved zones; the rest of a long zone stays alive and can chain further
    const eaten = new Set(B); for (const i of A) eaten.add(i);
    for (const zid of involved) {
      const z = this.zones.get(zid); if (!z || z.kind === 'aftershock') continue;
      const keep = z.cells.filter((i) => !eaten.has(i) && G.reactZone[i] === z.id);
      if (keep.length < (m.minReactCells ?? this.cfg.tuning.minReactCells)) this.removeZone(z, true);
      else { for (const i of z.cells) if (eaten.has(i) && G.reactZone[i] === z.id) G.reactZone[i] = 0; z.cells = keep; const gk = this.geom(keep); z.cx = gk.cx; z.cy = gk.cy; z.r = gk.r; }
    }
    const id = this.nextId++; if (this.nextId > 65000) this.nextId = 1; const dur = def.duration * (m.reactionDurMul || 1);
    for (const i of A) { G.reactZone[i] = id; this.cataLock[i] = Math.max(this.cataLock[i], def.lockSec); }
    const z = { id, kind: 'aftershock', cells: A, ttl: dur, dur, cx, cy, r: this.geom(A).r, born: now, xl: !!extra };
    this.zones.set(id, z);
    this.g.onCataclysm({ cx, cy, r, path, cells, zone: z, ...(extra || {}) });
    return z;
  }
  // ---------- resonance pillars (§4.5.2): enlarged reactions centred on a pillar ----------
  discCells(cx, cy, R, inner = 0) { const G = this.grid; return G.circleCells(cx, cy, R).filter((i) => !G.staticBlock[i] && (inner <= 0 || Math.hypot((i % G.W) * G.CELL + 4 - cx, ((i / G.W) | 0) * G.CELL + 4 - cy) >= inner)); }
  forceBinary(kind, cx, cy, R, opts = {}) {
    const G = this.grid, def = this.cfg.reactionById[kind], m = this.g.mods, now = this.g.time;
    const D = this.discCells(cx, cy, R, opts.inner || 0);
    const [a, b] = { wind: [FIRE, WATER], lava: [FIRE, EARTH], mud: [WATER, EARTH] }[kind];
    let dur = def.duration * (m.reactionDurMul || 1);
    if (kind === 'wind') dur += m.windDurAdd || 0; if (kind === 'lava') dur += m.lavaDurAdd || 0; if (kind === 'mud') dur += m.mudDurAdd || 0;
    const id = this.nextId++; if (this.nextId > 65000) this.nextId = 1;
    for (const i of D) { G.ttl[a][i] = 0; G.ttl[b][i] = 0; G.reactLock[i] = Math.max(0, def.lockSec - (m.lockReduce || 0)); G.reactZone[i] = id; }
    if (kind === 'mud') for (const i of D) if (G.solidKind[i] === SOLID_EARTH) G.removeSolid(i);
    if (kind === 'lava') G.convertToLava(D, this.cfg.tuning.earthCellHp * def.cellHpMul * (m.lavaHpMul || 1), dur + 0.1, now);
    const z = { id, kind, cells: D, ttl: dur, dur, cx, cy, r: R, born: now, xl: true, pillar: opts.pillar, inner: opts.inner || 0 };
    this.zones.set(id, z);
    this.g.onReaction(kind, z, 'pillar');
    return z;
  }
  forceCataclysm(cx, cy, R, Rafter, opts = {}) {
    const B = this.discCells(cx, cy, R), A = this.discCells(cx, cy, Rafter);
    return this.burst(B, A, cx, cy, R, 'pillar', B.length, { pillar: opts.pillar || true });
  }
  removeZone(z, silent) {
    const G = this.grid;
    for (const i of z.cells) if (G.reactZone[i] === z.id) { G.reactZone[i] = 0; if (z.kind === 'lava' && G.solidKind[i] === SOLID_LAVA) G.removeSolid(i); }
    this.zones.delete(z.id); if (!silent) this.g.onZoneEnd(z);
  }
  updateZones(dt) {
    for (const z of [...this.zones.values()]) {
      z.ttl -= dt;
      if (z.kind === 'lava') { // zone keeps only cells still lava; if all broken -> end without big burst
        if (((this.g.frame + z.id) & 15) === 0) { let alive = 0; for (const i of z.cells) if (this.grid.reactZone[i] === z.id && this.grid.solidKind[i] === SOLID_LAVA) alive++; z.alive = alive; if (!alive) { this.removeZone(z, true); continue; } }
      }
      if (z.ttl <= 0) this.removeZone(z, false);
    }
  }
  zoneAt(i) { const id = this.grid.reactZone[i]; return id ? this.zones.get(id) : null; }
  count(kind) { let n = 0; for (const z of this.zones.values()) if (z.kind === kind) n++; return n; }
}
