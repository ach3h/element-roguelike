// Elemental resonance pillars (mvp_spec v0.2.0 §4.5.2, C15). Indestructible scene props with their own collision circle
// (blocks player / enemies / enemy bolts, never blocks drawing, never written into solidKind).
// A stroke sample circle touching a READY pillar resolves ONCE per stroke & pillar, priority: triple -> binary -> same-colour ignore.
//   binary : pillar element != line element  -> enlarged 2-element reaction (radius 80 x 1.45 = 116) at the pillar, 10 s cooldown
//   triple : the third element is already near (armed cells or a binary zone that contains it, within senseRadius 80)
//            -> enlarged Cataclysm at the pillar, 15 s cooldown. The pillar counts as its own element.
//   same   : same colour and no triple condition -> nothing, no cooldown.
import { FIRE, WATER, EARTH } from '../core/util.js';

const PAIR = { 3: 'wind', 5: 'lava', 6: 'mud' };
const ZONE_ELEMS = { wind: [FIRE, WATER], lava: [FIRE, EARTH], mud: [WATER, EARTH] };

export class PillarSystem {
  constructor(game) { this.g = game; this.P = game.cfg.pillars; this.list = []; this.build(); this.reset(); }
  build() {
    const P = this.P, t = this.g.cfg.tuning; let defs = P.pillars;
    if (P.pillarCount === 2) defs = P.twoPillarLayout.map((o) => ({ ...P.pillars.find((p) => p.id === o.id), x: o.x, y: o.y }));
    this.list = defs.map((d) => ({ id: d.id, name: d.name, element: d.element, x: d.x, y: d.y, r: t.pillarRadius ?? P.radius, sprite: d.sprite, state: 'ready', cooldownLeft: 0, cooldownMax: 0, lastTrigger: -99, lastKind: null }));
  }
  reset() { for (const p of this.list) { p.state = 'ready'; p.cooldownLeft = 0; p.cooldownMax = 0; p.lastTrigger = -99; p.lastKind = null; } this.log = []; this.stats = { binary: 0, triple: 0, sameIgnored: 0, cooldownIgnored: 0, byKind: { wind: 0, lava: 0, mud: 0, cataclysm: 0 } }; }
  resetAll() { for (const p of this.list) { p.state = 'ready'; p.cooldownLeft = 0; } } // F8
  update(dt) {
    for (const p of this.list) if (p.state === 'cooldown') { p.cooldownLeft -= dt; if (p.cooldownLeft <= 0) { p.state = 'ready'; p.cooldownLeft = 0; this.g.fx.pillarReady(p); } }
  }
  // collision helper: push a circle (x,y,r) out of every pillar base; returns the pillar hit or null
  pushOut(o, r) {
    let hit = null;
    for (const p of this.list) { const dx = o.x - p.x, dy = o.y - p.y, d = Math.hypot(dx, dy), m = p.r + r; if (d < m) { const ux = d > 1e-3 ? dx / d : 0, uy = d > 1e-3 ? dy / d : 1; o.x = p.x + ux * m; o.y = p.y + uy * m; hit = p; } }
    return hit;
  }
  blocksPoint(x, y, pad = 0) { for (const p of this.list) if (Math.hypot(x - p.x, y - p.y) < p.r + pad) return p; return null; }
  // StrokeSystem calls this for every sample it places (in cast range), before warm-up
  onSample(stroke, x, y) {
    const br = this.g.cfg.tuning.brushRadius;
    for (const p of this.list) {
      if (Math.hypot(x - p.x, y - p.y) >= br + p.r) continue;
      stroke.pillarTouched = stroke.pillarTouched || new Set(); if (stroke.pillarTouched.has(p.id)) continue; stroke.pillarTouched.add(p.id);
      this.touch(p, stroke.element, stroke, x, y);
    }
  }
  nearElements(p) {
    const g = this.g, grid = g.grid, R = this.P.senseRadius; const have = new Set();
    for (const i of grid.circleCells(p.x, p.y, R)) {
      for (let e = 0; e < 3; e++) if (grid.ttl[e][i] > 0) have.add(e);
      const z = g.reactions.zoneAt(i); if (z && ZONE_ELEMS[z.kind]) for (const e of ZONE_ELEMS[z.kind]) have.add(e);
    }
    return have;
  }
  touch(p, L, stroke, sx, sy) {
    const g = this.g, P = this.P;
    const entry = { t: +g.time.toFixed(2), pillar: p.id, line: L, result: null };
    if (p.state !== 'ready') { this.stats.cooldownIgnored++; entry.result = 'cooldown'; this.push(entry); return; }
    const all = new Set([p.element, L, ...this.nearElements(p)]);
    const triple = P.tripleResonance && all.has(FIRE) && all.has(WATER) && all.has(EARTH);
    const R = P.baseReactRadius * (g.cfg.tuning.pillarRangeMul ?? P.rangeMul);
    if (triple) {
      g.reactions.forceCataclysm(p.x, p.y, R, R * P.aftershockRadiusFrac, { pillar: p.id });
      this.cool(p, g.cfg.tuning.pillarTripleCooldown ?? P.tripleCooldown, 'cataclysm'); this.stats.triple++; this.stats.byKind.cataclysm++; entry.result = 'triple';
    } else if (L !== p.element) {
      const kind = PAIR[(1 << L) | (1 << p.element)];
      g.reactions.forceBinary(kind, p.x, p.y, R, { pillar: p.id, inner: kind === 'lava' ? p.r + P.lavaRingInnerPad : 0 });
      this.cool(p, g.cfg.tuning.pillarBinaryCooldown ?? P.binaryCooldown, kind); this.stats.binary++; this.stats.byKind[kind]++; entry.result = kind;
    } else { this.stats.sameIgnored++; entry.result = 'same'; }
    this.push(entry);
  }
  cool(p, sec, kind) { p.state = 'cooldown'; p.cooldownLeft = sec; p.cooldownMax = sec; p.lastTrigger = this.g.time; p.lastKind = kind; this.g.onPillar(p, kind); }
  push(e) { this.log.push(e); if (this.log.length > 60) this.log.shift(); }
}
