// Combat: zone effects (0.25s tick, per-type dedupe §4.1), statuses, damage pipeline (vulnerable -> armor -> boss resist),
// enemy bolts, XP orbs, reaction end events (wind spread / lava rock-burst / cataclysm burst).
import { clamp, FIRE, WATER, EARTH, SOLID_LAVA } from '../core/util.js';

export class Combat {
  constructor(game) { this.g = game; this.bolts = []; this.orbs = []; this.tickAcc = 0; this.cellsTmp = []; }
  reset() { this.bolts.length = 0; this.orbs.length = 0; this.tickAcc = 0; }
  resonance(e) { const m = this.g.mods; return m.resonance && this.g.player.lastSwitch.el === e && this.g.time - this.g.player.lastSwitch.t < 4 ? 1 + m.resonance : 1; }
  // ---------- per-frame environment & tick damage ----------
  update(dt) {
    const g = this.g, grid = g.grid, R = g.reactions, cfg = g.cfg, m = g.mods, now = g.time;
    this.tickAcc += dt; const tick = this.tickAcc >= cfg.tuning.zoneTick; if (tick) this.tickAcc -= cfg.tuning.zoneTick;
    const lavaR = cfg.tuning.lavaContactRange;
    for (const e of g.enemies.list) {
      if (e.hp <= 0) continue;
      const env = { fire: false, water: false, mud: false, wind: null, after: false, lava: false, pushX: 0, pushY: 0, pullX: 0, pullY: 0 };
      const cells = grid.overlapCells(e.x, e.y, e.r + lavaR, (this.cellsTmp.length = 0, this.cellsTmp));
      let wx = 0, wy = 0, wn = 0;
      for (const i of cells) {
        // contact range cells only count for lava; other zones need body overlap
        const cx = (i % grid.W) * 8, cy = ((i / grid.W) | 0) * 8; const nx = clamp(e.x, cx, cx + 8), ny = clamp(e.y, cy, cy + 8); const body = (nx - e.x) ** 2 + (ny - e.y) ** 2 < e.r * e.r;
        if (grid.solidKind[i] === SOLID_LAVA) env.lava = true;
        if (!body) continue;
        if (grid.ttl[FIRE][i] > 0) env.fire = true;
        if (grid.ttl[WATER][i] > 0) { env.water = true; wx += grid.wdx[i]; wy += grid.wdy[i]; wn++; }
        const z = R.zoneAt(i);
        if (z) { if (z.kind === 'mud') env.mud = true; else if (z.kind === 'wind') env.wind = z; else if (z.kind === 'aftershock') env.after = true; }
      }
      if (wn) { const L = Math.hypot(wx, wy) || 1; const push = (cfg.elements[WATER].push + (m.waterPushAdd || 0)) * this.resonance(WATER); env.pushX = (wx / L) * push; env.pushY = (wy / L) * push; }
      if (env.wind) { const z = env.wind; const dx = z.cx - e.x, dy = z.cy - e.y, d = Math.hypot(dx, dy) || 1; const pull = cfg.reactionById.wind.pull * (1 + (m.windPullMul || 0)) * clamp(d / 20, 0.25, 1); env.pullX = (dx / d) * pull; env.pullY = (dy / d) * pull; }
      // mud root (continuous 1.2s -> rooted 1.0s, 3s immunity), vulnerable linger 2s
      if (env.mud) { const md = cfg.reactionById.mud; e.mudTime += dt; e.vulnUntil = now + md.vulnerable.lingerSec;
        if (!e.def.rootImmune && e.mudTime >= md.rootAfterSec && now > e.rootImmuneUntil && e.rootUntil < now) { e.rootUntil = now + md.rootSec + (m.rootAdd || 0); e.rootImmuneUntil = e.rootUntil + md.rootImmuneSec; e.mudTime = 0; g.stats.roots++; if (e.charge) e.charge = null; } }
      else e.mudTime = 0;
      e.env = env;
      if (!tick) continue;
      const tk = cfg.tuning.zoneTick;
      if (env.fire) { this.damage(e, cfg.elements[FIRE].dps * tk * (1 + (m.fireDmgMul || 0)) * this.resonance(FIRE), [FIRE], 'fire'); this.setBurn(e); }
      if (env.water) { this.damage(e, cfg.elements[WATER].dps * tk * this.resonance(WATER), [WATER], 'water'); e.wetUntil = now + cfg.elements[WATER].wet.sec; e.burnUntil = 0; }
      if (env.wind) { this.damage(e, cfg.reactionById.wind.dps * tk, [FIRE, WATER], 'wind'); e.burnUntil = 0; e.wetUntil = 0; }
      if (env.lava) { this.damage(e, cfg.reactionById.lava.contactDps * tk * (1 + (m.lavaDpsMul || 0)), [FIRE, EARTH], 'lava'); this.setBurn(e); g.stats.lavaContactTicks++; }
      if (env.after) this.damage(e, cfg.reactionById.cataclysm.dps * tk * (1 + (m.aftershockDpsMul || 0)), [FIRE, WATER, EARTH], 'aftershock');
    }
    this.updateBolts(dt); this.updateOrbs(dt);
  }
  setBurn(e) { const b = this.g.cfg.elements[FIRE].burn; if (this.g.time > e.burnUntil) e.burnTick = b.tick; e.burnUntil = this.g.time + b.sec + (this.g.mods.burnSecAdd || 0); e.wetUntil = 0; }
  // ---------- damage pipeline ----------
  damage(e, amount, tags, src, opts = {}) {
    const g = this.g; if (e.hp <= 0 || amount <= 0) return 0;
    let a = amount;
    if (e.vulnUntil > g.time) a *= g.cfg.reactionById.mud.vulnerable.mult + (g.mods.vulnAdd || 0);
    if (e.def.armor) a = Math.max(a - e.def.armor, a * 0.2);
    if (e.type === 'golem' && tags.length) { const core = e.core; const beat = { 0: 1, 1: 2, 2: 0 }; // core X: tag X x0.25; element that beats X x1.5 (水克火, 土克水, 火克土)
      let s = 0; for (const t of tags) s += t === core ? 0.25 : t === beat[core] ? 1.5 : 1.0; a *= s / tags.length; }
    e.hp -= a; e.lastHitSrc = src;
    if (g.time - (e.lastFlashAt ?? -9) > 0.25) { e.flashUntil = g.time + 0.06; e.lastFlashAt = g.time; } // visual: DoT ticks must not keep the sprite white
    g.stats.damage[src] = (g.stats.damage[src] || 0) + a;
    if (!opts.silent && (a >= 2 || opts.reflect)) g.fx.damageNumber(e.x, e.y - e.def.h, a, opts.reflect ? 'foe1' : 'cream');
    if (e.hp <= 0) this.kill(e, src);
    return a;
  }
  kill(e, src) {
    const g = this.g; g.stats.kills++; g.stats.killsBy[src] = (g.stats.killsBy[src] || 0) + 1;
    if (e.def.xp) this.orbs.push({ x: e.x, y: e.y, val: e.def.xp, life: g.cfg.tuning.xpOrbLife, vx: (Math.random() - 0.5) * 30, vy: -20 });
    const magic = !['contact', 'wallCrash'].includes(src); if (magic && g.mods.siphon) g.player.mp = Math.min(g.player.maxMp, g.player.mp + g.mods.siphon);
    if (e.type === 'ember_bomber' && e.ai === 'arming' && !e.exploded) g.enemies.bomberExplode(e, false); // killed mid-arming: spark only
    if (e.def.splitInto) g.enemies.queueSplit(e);
    g.stats.killsByType[e.type] = (g.stats.killsByType[e.type] || 0) + 1; if (e.def.xp) g.stats.xpDropped += e.def.xp;
    g.fx.death(e); if (e.type === 'golem') g.onBossKilled();
  }
  knock(e, fromX, fromY, dist, dur = 0.25) {
    const dr = 1 - (e.def.displaceResist || 0); const dx = e.x - fromX, dy = e.y - fromY, L = Math.hypot(dx, dy) || 1;
    e.kbx = (dx / L) * (dist * dr) / dur; e.kby = (dy / L) * (dist * dr) / dur; e.knockUntil = this.g.time + dur;
  }
  // earth node arming: uplift 8 dmg + 0.4s stun, once per enemy per node
  uplift(node) {
    const g = this.g, el = g.cfg.elements[EARTH]; const r = g.cfg.tuning.brushRadius;
    for (const e of g.enemies.list) if (Math.hypot(e.x - node.x, e.y - node.y) < r + e.r) { this.damage(e, (el.spawnDamage + (g.mods.upliftDmgAdd || 0)) * this.resonance(EARTH), [EARTH], 'uplift'); e.stunUntil = Math.max(e.stunUntil, g.time + el.spawnStunSec); }
  }
  areaHit(x, y, R, dmg, tags, src, kb) { let n = 0; for (const e of this.g.enemies.list) { if (e.hp <= 0) continue; if (Math.hypot(e.x - x, e.y - y) <= R + e.r) { this.damage(e, dmg, tags, src); if (kb) this.knock(e, x, y, kb); n++; } } return n; }
  windEnd(z) { const d = this.g.cfg.reactionById.wind.onEnd; const n = this.areaHit(z.cx, z.cy, z.r + d.radiusPad, d.damage + (this.g.mods.windEndDmgAdd || 0), [FIRE, WATER], 'windBurst', d.knockback); this.g.fx.ring(z.cx, z.cy, z.r + d.radiusPad, 'wind2'); return n; }
  lavaEnd(z) { const d = this.g.cfg.reactionById.lava.onEnd, m = this.g.mods; const R = z.r + d.radiusPad + (m.lavaBurstRadiusAdd || 0); const n = this.areaHit(z.cx, z.cy, R, d.damage * (1 + (m.lavaBurstMul || 0)), [FIRE, EARTH], 'lavaBurst', d.knockback); this.g.fx.lavaBurst(z.cx, z.cy, R); this.g.stats.lavaBursts++; return n; }
  lavaBreak(x, y) { const d = this.g.cfg.reactionById.lava.onBreak, m = this.g.mods; this.areaHit(x, y, d.radiusPad + (m.lavaBurstRadiusAdd || 0), d.damage * (1 + (m.lavaBurstMul || 0)), [FIRE, EARTH], 'lavaBreak', d.knockback); this.g.fx.lavaBurst(x, y, 16); this.g.stats.lavaBreakBursts++; }
  cataclysmBurst(ev) {
    const g = this.g, b = g.cfg.reactionById.cataclysm.onBurst, m = g.mods; let n = 0;
    for (const e of g.enemies.list) { if (e.hp <= 0) continue; if (Math.hypot(e.x - ev.cx, e.y - ev.cy) <= ev.r + e.r) {
      this.damage(e, b.damage * (1 + (m.cataDmgMul || 0)), [FIRE, WATER, EARTH], 'cataclysm'); n++;
      if (e.hp > 0) { const ku = e.def.knockupSec ?? b.knockupSec; e.knockupDur = ku; e.knockupUntil = g.time + ku; e.knockupLand = b.knockupLandDamage + (m.landDmgAdd || 0); this.knock(e, ev.cx, ev.cy, b.knockback, ku); e.charge = null; e.ai = 'chase'; }
    } }
    return n;
  }
  // ---------- enemy bolts ----------
  bolt(x, y, vx, vy, r, owner) { this.bolts.push({ x, y, vx, vy, life: r.boltLife, r: r.boltRadius, dmg: r.boltDmg, wallDmg: r.wallDmg, owner: owner.id }); }
  updateBolts(dt) {
    const g = this.g, grid = g.grid, p = g.player;
    for (const b of this.bolts) {
      const [cx, cy] = grid.cellOf(b.x, b.y); const z = grid.inb(cx, cy) ? g.reactions.zoneAt(cy * grid.W + cx) : null; const sm = z && z.kind === 'wind' ? g.cfg.reactionById.wind.projectileSlow : 1;
      b.x += b.vx * dt * sm; b.y += b.vy * dt * sm; b.life -= dt;
      const [nx, ny] = grid.cellOf(b.x, b.y);
      if (g.pillars.blocksPoint(b.x, b.y, b.r)) { b.life = 0; g.stats.boltsOnPillar++; g.fx.boltPop(b.x, b.y); continue; }
      if (grid.isSolidC(nx, ny)) { if (grid.isWallC(nx, ny)) { const i = ny * grid.W + nx; const r = grid.damageSolid(i, b.wallDmg, g.time); g.stats.boltsBlocked++; g.fx.wallSpark(b.x, b.y, grid.solidKind[i] === SOLID_LAVA); if (r && r.type === 'break') r.by = 'bolt'; } b.life = 0; g.fx.boltPop(b.x, b.y); continue; }
      if (Math.hypot(p.x - b.x, p.y - 6 - b.y) < b.r + p.r + 1) { p.hurt(b.dmg, 'bolt'); b.life = 0; g.fx.boltPop(b.x, b.y); }
    }
    if (this.bolts.some((b) => b.life <= 0)) this.bolts = this.bolts.filter((b) => b.life > 0);
  }
  // ---------- xp orbs ----------
  updateOrbs(dt) {
    const g = this.g, p = g.player, t = g.cfg.tuning;
    for (const o of this.orbs) {
      o.life -= dt; const dx = p.x - o.x, dy = p.y - 4 - o.y, d = Math.hypot(dx, dy) || 1;
      if (d < t.xpMagnetRadius) { o.x += (dx / d) * t.xpMagnetSpeed * dt; o.y += (dy / d) * t.xpMagnetSpeed * dt; }
      else { o.x += o.vx * dt; o.y += o.vy * dt; o.vx *= 0.9; o.vy *= 0.9; }
      if (d < 10) { o.life = 0; g.progress.addXp(o.val); g.sfx?.play('xp'); }
    }
    if (this.orbs.some((o) => o.life <= 0)) this.orbs = this.orbs.filter((o) => o.life > 0);
  }
}
