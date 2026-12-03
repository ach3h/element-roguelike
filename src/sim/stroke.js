// StrokeSystem (mvp_spec §3): single active stroke (C6), 8px world-space sampling, live MP cost,
// fizzle on MP exhaustion keeps placed nodes, 0.2s warmup preview, FIFO node budget. No gesture recognition (C11).
import { FIRE, WATER, EARTH } from '../core/util.js';

export class StrokeSystem {
  constructor(game) { this.g = game; this.t = game.cfg.tuning; this.reset(); }
  reset() { this.stroke = null; this.strokes = []; this.nodes = []; this.pending = []; this.nextNode = 1; this.nextStroke = 1; this.pen = null; this.lastEnd = -99; this.lastFizzle = -99; this.fizzles = 0; this.log = []; }
  get drawing() { return !!(this.stroke && this.stroke.state === 'drawing'); }
  tierThresholds() { const s = this.g.mods.tierShift || 0; return [this.t.tierThresholds[0] + s, this.t.tierThresholds[1] + 2 * s]; }
  maxNodes() { return this.t.maxNodes + (this.g.mods.maxNodesAdd || 0); }
  thrift() { return Math.min(0.36, this.g.mods.thrift || 0); }
  startCost() { return this.t.startCost * (1 - this.thrift()); }
  sampleCost(n, redundant = false) {
    const [a, b] = this.tierThresholds(); const tier = n <= a ? this.t.tierMul[0] : n <= b ? this.t.tierMul[1] : this.t.tierMul[2];
    return this.t.unitBase * tier * (redundant ? this.t.redundantMul : 1) * (1 - this.thrift());
  }
  duration(e) { const m = this.g.mods; const d = this.g.cfg.elements[e].duration; return e === WATER ? d + (m.waterDurAdd || 0) : e === EARTH ? d + (m.earthDurAdd || 0) : d; }
  canStart() { const p = this.g.player; return this.g.infiniteMp || p.mp >= this.startCost() + this.sampleCost(1); }
  // called by input when DRAW pointer moved >= minStrokeStart
  begin(element, sx, sy, pointerId) {
    if (this.stroke && this.stroke.state === 'drawing') return false;
    if (!this.canStart()) { this.g.onStartDenied(); return false; }
    const p = this.g.player; const w = this.g.vp.worldFromScreen(sx, sy);
    const cost = this.startCost(); if (!this.g.infiniteMp) p.mp -= cost;
    const s = { id: this.nextStroke++, element, nodes: [], samples: 0, mpSpent: cost, state: 'drawing', pointerId, finger: { x: sx, y: sy }, last: { x: w.x, y: w.y }, outOfRange: false, path: [{ x: w.x, y: w.y }], born: this.g.time };
    this.pen = { x: w.x, y: w.y }; this.stroke = s; this.strokes.push(s);
    while (this.strokes.length > this.t.maxLiveStrokes) this.strokes.shift();
    this.g.sfx?.play('draw_start', element);
    return true;
  }
  move(sx, sy) { if (this.stroke) { this.stroke.finger.x = sx; this.stroke.finger.y = sy; } }
  end(reason = 'up') {
    const s = this.stroke; if (!s) return;
    if (s.state === 'drawing') { s.state = reason === 'fizzle' ? 'fizzled' : 'ended'; s.endReason = reason; this.lastEnd = this.g.time; this.log.push({ id: s.id, element: s.element, samples: s.samples, nodes: s.nodes.length, mp: +s.mpSpent.toFixed(2), reason }); if (this.log.length > 50) this.log.shift(); }
    if (reason === 'up' || reason === 'cancel') this.stroke = null; // pointer released
  }
  release() { if (this.stroke) { if (this.stroke.state === 'drawing') this.end('up'); this.stroke = null; this.lastReleaseAt = this.g.time; } }
  regenBlocked() { // no regen while drawing; regenDelay after end, regenDelayOnFizzle after fizzle
    if (this.drawing) return true; const m = this.g.mods; const t = this.g.time;
    if (t - this.lastFizzle < this.t.regenDelayOnFizzle + (m.regenDelayAdd || 0)) return true;
    return t - this.lastEnd < this.t.regenDelay + (m.regenDelayAdd || 0);
  }
  update(dt) {
    const g = this.g, p = g.player, t = this.t;
    const s = this.stroke;
    if (s && s.state === 'drawing') {
      const target = g.vp.worldFromScreen(s.finger.x, s.finger.y);
      this.pen.x += (target.x - this.pen.x) * t.penSmoothing; this.pen.y += (target.y - this.pen.y) * t.penSmoothing;
      let budget = t.maxSamplesPerFrame;
      while (budget-- > 0 && s.state === 'drawing') {
        const dx = this.pen.x - s.last.x, dy = this.pen.y - s.last.y, d = Math.hypot(dx, dy);
        if (d < t.sampleSpacing) break;
        const ux = dx / d, uy = dy / d; const x = s.last.x + ux * t.sampleSpacing, y = s.last.y + uy * t.sampleSpacing;
        s.last.x = x; s.last.y = y; s.path.push({ x, y }); if (s.path.length > 200) s.path.shift();
        const A = g.cfg.arena.playable; const inRange = Math.hypot(x - p.x, y - p.y) <= t.castRange && x > A.x0 - 6 && y > A.y0 - 6 && x < A.x1 + 6 && y < A.y1 + 6;
        s.outOfRange = !inRange; if (!inRange) continue;
        this.sample(s, x, y, ux, uy);
      }
    }
    // warmup -> armed
    for (let i = this.pending.length - 1; i >= 0; i--) { const n = this.pending[i]; if (g.time >= n.armedAt) { this.pending.splice(i, 1); this.arm(n); } }
    for (const n of this.nodes) if (n.armed) n.ttl -= dt;
    if ((g.frame & 31) === 0) this.nodes = this.nodes.filter((n) => !n.armed || n.ttl > 0);
  }
  sample(s, x, y, ux, uy) {
    const g = this.g, p = g.player, t = this.t; const e = s.element; const grid = g.grid;
    const n = s.samples + 1;
    if (n > this.maxNodes()) { this.end('maxNodes'); return; }
    const cells = grid.circleCells(x, y, t.brushRadius); let same = 0; for (const i of cells) if (grid.ttl[e][i] > 0) same++;
    const redundant = cells.length > 0 && same / cells.length >= t.redundantFrac;
    const cost = this.sampleCost(n, redundant);
    if (!g.infiniteMp && p.mp < cost) { this.fizzle(s); return; }
    if (!g.infiniteMp) p.mp -= cost; s.mpSpent += cost; s.samples = n;
    g.pillars.onSample(s, x, y); // §4.5.2: sample circle vs pillar circle (drawing is never blocked by pillars)
    // same-element merge (<5px from a live node): refresh instead of new node
    const dur = this.duration(e);
    for (const o of this.nodes) if (o.element === e && o.armed && o.ttl > 0 && Math.hypot(o.x - x, o.y - y) < t.mergeRadius) { o.ttl = Math.max(o.ttl, 0.5 * dur); grid.stampNode(o, o.ttl, this.stampOpts(), g.time); return; }
    const node = { id: this.nextNode++, strokeId: s.id, element: e, x, y, dir: { x: ux, y: uy }, bornAt: g.time, armedAt: g.time + t.warmupSec, ttl: dur, cost, armed: false, idx: n };
    s.nodes.push(node); this.pending.push(node); this.nodes.push(node);
    const live = this.nodes.filter((o) => !o.armed || o.ttl > 0);
    if (live.length > t.maxLiveNodes) { const old = live[0]; old.ttl = 0; if (old.armed) grid.clearOwned(old.id, old.element); else { const k = this.pending.indexOf(old); if (k >= 0) this.pending.splice(k, 1); } this.nodes = this.nodes.filter((o) => o !== old); }
    if (n >= this.maxNodes()) this.end('maxNodes');
  }
  stampOpts() { const m = this.g.mods; return { brushRadius: this.t.brushRadius, earthHp: this.t.earthCellHp * (1 + (m.earthHpMul || 0)) }; }
  arm(n) {
    const g = this.g; n.armed = true; n.ttl = this.duration(n.element);
    const cells = g.grid.stampNode(n, n.ttl, this.stampOpts(), g.time);
    if (n.element === EARTH) g.combat.uplift(n);
    g.fx.nodeArmed(n, cells);
  }
  fizzle(s) {
    this.end('fizzle'); this.lastFizzle = this.g.time; this.fizzles++; s.fizzleAt = this.g.time;
    this.g.onFizzle(s);
  }
  // estimated MP of the active stroke for HUD stripes, and how many nodes remain affordable
  affordableNodes() {
    const p = this.g.player; let mp = p.mp, n = (this.stroke && this.stroke.state === 'drawing') ? this.stroke.samples : 0, k = 0;
    if (!this.drawing) mp -= this.startCost();
    while (k < 200) { const c = this.sampleCost(n + k + 1); if (mp < c || n + k + 1 > this.maxNodes()) break; mp -= c; k++; }
    return k;
  }
}
