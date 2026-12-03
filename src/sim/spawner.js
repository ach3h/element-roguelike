// Waves (§6.3) + viewport-based spawn bands (§6.3.1): always strictly outside the current view, clamped to arena,
// sides fully outside the arena are dropped (player hugging a wall -> spawn from the other sides).
export class Spawner {
  constructor(game) { this.g = game; this.reset(); }
  reset() { this.runTime = 0; this.wave = 0; this.done = new Set(); this.queue = []; this.bossSpawned = false; this.enabled = true; this.log = []; }
  update(dt) {
    const g = this.g, W = g.cfg.waves; if (!this.enabled) return;
    this.runTime += dt; const wi = Math.floor(this.runTime / W.waveSec);
    if (wi < W.waves.length) {
      if (wi + 1 !== this.wave) { this.wave = wi + 1; g.onWaveStart(this.wave); }
      const tin = this.runTime - wi * W.waveSec;
      W.batchAt.forEach((at, bi) => { const key = `${wi}:${bi}`; if (tin >= at && !this.done.has(key)) { this.done.add(key); for (const [type, n] of Object.entries(W.waves[wi])) { const k = bi === 0 ? Math.ceil(n / 2) : Math.floor(n / 2); for (let i = 0; i < k; i++) this.queue.push({ type, wave: this.wave }); } } });
    } else if (!this.bossSpawned) { this.bossSpawned = true; this.wave = W.waves.length + 1; g.onWaveStart(this.wave, true); this.spawnAt(W.boss, this.wave, true); }
    // drain queue respecting enemy cap (60)
    let guard = 8; while (this.queue.length && g.enemies.count() < g.cfg.tuning.enemyCap && guard-- > 0) { const q = this.queue.shift(); this.spawnAt(q.type, q.wave); }
  }
  forceNextWave() { const W = this.g.cfg.waves; const wi = Math.floor(this.runTime / W.waveSec); this.runTime = Math.min(W.waves.length, wi + 1) * W.waveSec; }
  forceBoss() { this.runTime = this.g.cfg.waves.waves.length * this.g.cfg.waves.waveSec; }
  spawnAt(type, wave, boss = false) { const p = this.pick(); if (!p) return null; const e = this.g.enemies.spawn(type, p.x, p.y, wave); this.log.push({ t: +this.g.time.toFixed(2), type, x: Math.round(p.x), y: Math.round(p.y), side: p.side, inView: this.inView(p.x, p.y) }); if (this.log.length > 400) this.log.shift(); return e; }
  bossSummon(boss, n) { for (let i = 0; i < n; i++) { const p = this.pick(boss); if (p) this.g.enemies.spawn('slime', p.x, p.y, this.wave); } }
  inView(x, y) { const vp = this.g.vp; return x >= vp.viewL && x <= vp.viewR && y >= vp.viewT && y <= vp.viewB; }
  bands() {
    const vp = this.g.vp, t = this.g.cfg.tuning, m = t.spawnMargin, I = t.arenaInset, AW = t.arenaW, AH = t.arenaH;
    const L = vp.viewL, R = vp.viewR, T = vp.viewT, B = vp.viewB, j = 24;
    const out = [];
    // §6.3.1 bands clamped to the walkable sanctum floor (arena inset + thick walls)
    const P = this.g.cfg.arena.playable; const X0 = Math.max(I, P.x0 + 6), X1 = Math.min(AW - I, P.x1 - 6), Y0 = Math.max(I, P.y0 + 6), Y1 = Math.min(AH - I, P.y1 - 4);
    const add = (side, x0, x1, y0, y1) => { x0 = Math.max(x0, X0); x1 = Math.min(x1, X1); y0 = Math.max(y0, Y0); y1 = Math.min(y1, Y1); if (x1 >= x0 && y1 >= y0) out.push({ side, x0, x1, y0, y1 }); };
    if (L - m >= X0) add('left', L - m - j, L - m, T - j, B + j);
    if (R + m <= X1) add('right', R + m, R + m + j, T - j, B + j);
    if (T - m >= Y0) add('top', L - j, R + j, T - m - j, T - m);
    if (B + m <= Y1) add('bottom', L - j, R + j, B + m, B + m + j);
    return out;
  }
  pick(near) {
    const bands = this.bands(); if (!bands.length) return null; const rng = this.g.rng;
    for (let tries = 0; tries < 12; tries++) {
      const b = bands[Math.floor(rng() * bands.length)]; const x = b.x0 + rng() * (b.x1 - b.x0), y = b.y0 + rng() * (b.y1 - b.y0);
      if (this.inView(x, y)) continue; if (this.g.grid.isSolidAt(x, y) || this.g.pillars.blocksPoint(x, y, 12)) continue; return { x, y, side: b.side };
    }
    const b = bands[0]; return { x: (b.x0 + b.x1) / 2, y: (b.y0 + b.y1) / 2, side: b.side };
  }
}
