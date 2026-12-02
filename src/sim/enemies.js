// Enemies + wall-breaking AI (mvp_spec §6.1 / §6.1.1 / §6.2).
// CHASE -> (blockedTimer >= 0.15s) -> ATTACK_WALL -> (gap) -> CHASE; CHARGE hits wall -> STUN -> ATTACK_WALL/CHASE;
// HEXER: KITE -> (LOS or move blocked by wall) -> ATTACK_WALL (shoots wall cell) -> KITE.
import { clamp, SOLID_LAVA, FIRE, WATER, EARTH } from '../core/util.js';

let NEXT_ID = 1;
const steerOut = { x: 0, y: 0, direct: true, bash: false };

export class EnemySystem {
  constructor(game) { this.g = game; this.list = []; this.defs = game.cfg.enemies.types; }
  reset() { this.list.length = 0; }
  spawn(type, x, y, wave = 1) {
    const d = this.defs[type]; const hpMul = 1 + this.g.cfg.enemies.hpMulPerWave * (Math.max(1, wave) - 1);
    const e = { id: NEXT_ID++, type, def: d, x, y, r: d.radius, hp: d.hp * hpMul, maxHp: d.hp * hpMul, vx: 0, vy: 0, face: -1,
      ai: 'chase', blockedTimer: 0, wallTarget: -1, wallTimer: 0.2, contactTimer: 0, stunUntil: 0, knockUntil: 0, kbx: 0, kby: 0,
      knockupUntil: 0, knockupLand: 0, burnUntil: 0, burnTick: 0, wetUntil: 0, vulnUntil: 0, rootUntil: 0, rootImmuneUntil: 0, mudTime: 0,
      flashUntil: 0, hitTint: null, lastHitSrc: null, charge: null, chargeCd: 1 + Math.random(), shootTimer: 1.2 + Math.random(), windup: 0,
      env: null, lift: 0, anim: Math.random() * 10, spawnedAt: this.g.time, reflectTick: 0, wallHits: 0, lastReason: '' };
    if (type === 'golem') { e.core = 0; e.coreTimer = d.coreCycle; e.stompTimer = d.stomp.interval; e.summonTimer = d.summon.interval; e.bornAt = this.g.time; e.stomp = null; }
    this.list.push(e); return e;
  }
  count() { return this.list.length; }
  update(dt) {
    const g = this.g, p = g.player, grid = g.grid, ff = g.flow; const now = g.time;
    ff.update(dt, p.x, p.y);
    for (const e of this.list) {
      const d = e.def; e.anim += dt;
      e.contactTimer -= dt;
      // statuses
      if (e.burnUntil > now) { e.burnTick -= dt; if (e.burnTick <= 0) { e.burnTick += 0.5; g.combat.damage(e, g.cfg.elements[FIRE].burn.dps * 0.5, [FIRE], 'burn', { status: true }); } }
      if (e.hp <= 0) continue;
      // knockup (cataclysm): no move/attack; land damage
      if (e.knockupUntil > now) { e.lift = Math.sin(clamp((e.knockupUntil - now) / e.knockupDur, 0, 1) * Math.PI) * 18; this.applyKnock(e, dt); continue; }
      if (e.knockupLand) { const dmg = e.knockupLand; e.knockupLand = 0; e.lift = 0; g.combat.damage(e, dmg, [FIRE, WATER, EARTH], 'cataclysm'); if (e.hp <= 0) continue; }
      const env = e.env || {}; e.lift = env.wind ? 6 + Math.sin(e.anim * 6) * 3 : 0;
      if (e.knockUntil > now) { this.applyKnock(e, dt); }
      const stunned = e.stunUntil > now || e.rootUntil > now;
      // speed modifiers: max of slows (mud vs wet take max, no multiplication)
      let slow = 0; if (e.wetUntil > now) slow = Math.max(slow, g.cfg.elements[WATER].wet.slow + (g.mods.wetSlowAdd || 0));
      if (env.mud) slow = Math.max(slow, g.cfg.reactionById.mud.slow); if (env.lava) slow = Math.max(slow, g.cfg.reactionById.lava.contactSlow);
      if (env.after) slow = Math.max(slow, g.cfg.reactionById.cataclysm.slow); if (d.slowCap) slow = Math.min(slow, d.slowCap);
      const spd = d.speed * (1 - slow);
      const dx = p.x - e.x, dy = p.y - e.y, dist = Math.hypot(dx, dy) || 1;
      let mvx = 0, mvy = 0;
      if (!stunned) {
        if (e.type === 'golem') this.bossLogic(e, dt, dist);
        if ((e.type === 'boar' || e.type === 'boarKing') && this.chargeLogic(e, dt, dx, dy, dist)) { this.integrate(e, dt, e.charge.vx, e.charge.vy, env, true); continue; }
        if (e.type === 'hexer') { const r = this.hexerLogic(e, dt, dx, dy, dist); mvx = r.x * spd; mvy = r.y * spd; }
        else if (e.ai === 'attack_wall') { this.attackWall(e, dt); }
        else {
          ff.steer(e.x, e.y, steerOut);
          let ux, uy; if (steerOut.direct) { ux = dx / dist; uy = dy / dist; } else { ux = steerOut.x; uy = steerOut.y; }
          e.bashMode = steerOut.bash; mvx = ux * spd; mvy = uy * spd;
        }
      }
      // separation (slimes cluster) — cheap O(n^2) capped by enemyCap
      if (d.separation) for (const o of this.list) { if (o === e) continue; const sx = e.x - o.x, sy = e.y - o.y, s2 = sx * sx + sy * sy, rr = (e.r + o.r) * (e.r + o.r); if (s2 < rr && s2 > 0.01) { const s = Math.sqrt(s2); mvx += (sx / s) * 30 * (1 - s / Math.sqrt(rr)); mvy += (sy / s) * 30 * (1 - s / Math.sqrt(rr)); } }
      const dr = 1 - (d.displaceResist || 0);
      if (env.pushX || env.pushY) { mvx += env.pushX * dr; mvy += env.pushY * dr; }
      if (env.pullX || env.pullY) { mvx += env.pullX * dr; mvy += env.pullY * dr; }
      if (stunned && !(env.pushX || env.pullX || env.pushY || env.pullY)) { mvx = 0; mvy = 0; }
      if (e.rootUntil > now) { mvx = 0; mvy = 0; }
      this.integrate(e, dt, mvx, mvy, env, false);
      // contact damage to player
      if (!stunned && e.type !== 'hexer' && dist < e.r + p.r + 2 && e.contactTimer <= 0) { e.contactTimer = d.contactInterval; g.player.hurt(d.contactDmg * this.dmgMul(e), e.type); }
    }
    // cleanup dead
    if (this.list.some((e) => e.hp <= 0)) this.list = this.list.filter((e) => e.hp > 0);
  }
  dmgMul(e) { return e.type === 'golem' && this.g.time - e.bornAt > e.def.enrageSec ? e.def.enrageDmgMul : 1; }
  applyKnock(e, dt) { if (e.knockUntil > this.g.time) { e.x += e.kbx * dt; e.y += e.kby * dt; this.resolve(e); } }
  integrate(e, dt, vx, vy, env, charging) {
    const ox = e.x, oy = e.y; e.vx = vx; e.vy = vy; if (Math.abs(vx) > 1) e.face = vx < 0 ? -1 : 1;
    e.x += vx * dt; e.y += vy * dt; const hitWall = this.resolve(e);
    if (charging) return hitWall;
    // blocked detection (§6.1.1): forward speed < 8 px/s while a wall is ahead within r+4
    const sp = Math.hypot(vx, vy);
    if (sp > 1 && e.ai !== 'attack_wall' && e.type !== 'hexer') {
      const ux = vx / sp, uy = vy / sp; const fwd = ((e.x - ox) * ux + (e.y - oy) * uy) / dt;
      const ahead = this.wallAhead(e, ux, uy);
      if (ahead >= 0 && fwd < Math.max(8, e.def.speed * 0.35)) e.blockedTimer += dt; else e.blockedTimer = Math.max(0, e.blockedTimer - dt);
      if (e.blockedTimer >= this.g.cfg.tuning.wallBlockTimer) { const tgt = this.pickWallTarget(e, ux, uy); if (tgt >= 0) { e.ai = 'attack_wall'; e.wallTarget = tgt; e.wallTimer = Math.min(e.wallTimer, 0.25); e.blockedTimer = 0; this.g.stats.wallAttackStarts++; } }
    }
    return hitWall;
  }
  // circle vs solid cell AABB push-out; enemies cannot pass magic walls or static blocks
  resolve(e) {
    const grid = this.g.grid, C = grid.CELL; let hit = -1;
    for (let it = 0; it < 3; it++) {
      let moved = false;
      const x0 = Math.floor((e.x - e.r) / C), x1 = Math.floor((e.x + e.r) / C), y0 = Math.floor((e.y - e.r) / C), y1 = Math.floor((e.y + e.r) / C);
      for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++) {
        if (!grid.isSolidC(cx, cy)) continue;
        const nx = clamp(e.x, cx * C, cx * C + C), ny = clamp(e.y, cy * C, cy * C + C); let ddx = e.x - nx, ddy = e.y - ny; const d2 = ddx * ddx + ddy * ddy;
        if (d2 >= e.r * e.r) continue;
        if (grid.isWallC(cx, cy)) hit = cy * grid.W + cx;
        if (d2 < 1e-6) { // center inside cell: push to nearest free side
          const opts = [[cx * C - e.r - 0.1 - e.x, 0, !grid.isSolidC(cx - 1, cy)], [cx * C + C + e.r + 0.1 - e.x, 0, !grid.isSolidC(cx + 1, cy)], [0, cy * C - e.r - 0.1 - e.y, !grid.isSolidC(cx, cy - 1)], [0, cy * C + C + e.r + 0.1 - e.y, !grid.isSolidC(cx, cy + 1)]];
          opts.sort((a, b) => (b[2] - a[2]) || (Math.abs(a[0] + a[1]) - Math.abs(b[0] + b[1]))); e.x += opts[0][0]; e.y += opts[0][1];
        } else { const d = Math.sqrt(d2); const push = e.r - d; e.x += (ddx / d) * push; e.y += (ddy / d) * push; }
        moved = true;
      }
      if (!moved) break;
    }
    const t = this.g.cfg.tuning; e.x = clamp(e.x, 8, t.arenaW - 8); e.y = clamp(e.y, 36, t.arenaH - 8);
    return hit;
  }
  wallAhead(e, ux, uy) {
    const grid = this.g.grid; const reach = e.r + 4;
    for (const a of [0, -0.6, 0.6]) { const c = Math.cos(a), s = Math.sin(a); const vx = ux * c - uy * s, vy = ux * s + uy * c; const [cx, cy] = grid.cellOf(e.x + vx * reach, e.y + vy * reach); if (grid.isWallC(cx, cy)) return cy * grid.W + cx; }
    return -1;
  }
  // nearest wall cell in a 90° cone; ties prefer lava (AI never dodges lava reflect)
  pickWallTarget(e, ux, uy) {
    const grid = this.g.grid, C = grid.CELL; let best = -1, bd = 1e9, bl = false; const R = e.r + 10;
    const x0 = Math.floor((e.x - R) / C), x1 = Math.floor((e.x + R) / C), y0 = Math.floor((e.y - R) / C), y1 = Math.floor((e.y + R) / C);
    for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++) {
      if (!grid.isWallC(cx, cy)) continue; const wx = cx * C + 4 - e.x, wy = cy * C + 4 - e.y; const d = Math.hypot(wx, wy); if (d > R) continue;
      if ((wx * ux + wy * uy) / (d || 1) < Math.cos(Math.PI / 4) && d > e.r + 2) continue;
      const i = cy * grid.W + cx; const lava = grid.solidKind[i] === SOLID_LAVA;
      if (d < bd - 1 || (Math.abs(d - bd) <= 1 && lava && !bl)) { bd = d; best = i; bl = lava; }
    }
    return best;
  }
  attackWall(e, dt) {
    const g = this.g, grid = g.grid, d = e.def;
    const tgt = e.wallTarget;
    if (tgt < 0 || !grid.solidKind[tgt]) { this.exitWall(e, 'gap'); return; }
    // gap check: if steering no longer requires bashing and a free path exists -> chase through the gap
    g.flow.steer(e.x, e.y, steerOut); if (!steerOut.bash && !steerOut.direct) { this.exitWall(e, 'path'); return; }
    const tx = (tgt % grid.W) * grid.CELL + 4, ty = ((tgt / grid.W) | 0) * grid.CELL + 4; e.face = tx < e.x ? -1 : 1;
    if (Math.hypot(tx - e.x, ty - e.y) > e.r + 9) { // drift toward target cell
      const L = Math.hypot(tx - e.x, ty - e.y); this.integrate(e, dt, ((tx - e.x) / L) * d.speed * 0.6, ((ty - e.y) / L) * d.speed * 0.6, e.env || {}, true);
    }
    e.wallTimer -= dt;
    if (e.wallTimer <= 0) { e.wallTimer = d.wallInterval; this.hitWallCell(e, tgt, d.wallDmg, 'melee'); }
  }
  exitWall(e, why) { e.ai = 'chase'; e.wallTarget = -1; e.blockedTimer = 0; e.lastReason = why; }
  hitWallCell(e, i, dmg, src) {
    const g = this.g, grid = g.grid; const wasLava = grid.solidKind[i] === SOLID_LAVA;
    const r = grid.damageSolid(i, dmg, g.time); e.wallHits++; g.stats.wallHits++;
    const x = (i % grid.W) * grid.CELL + 4, y = ((i / grid.W) | 0) * grid.CELL + 4; g.fx.wallSpark(x, y, wasLava);
    if (wasLava && src !== 'ranged') { // attack reflect (§4.3, C9)
      const refl = g.cfg.tuning.lavaReflectDamage + (g.mods.reflectAdd || 0); g.combat.damage(e, refl, [FIRE, EARTH], 'lavaReflect', { reflect: true }); e.burnUntil = g.time + g.cfg.elements[FIRE].burn.sec + (g.mods.burnSecAdd || 0); g.stats.lavaReflects++;
    }
    if (r && r.type === 'break') r.by = e.type;
    return r;
  }
  // ---- boar / boar king charge ----
  chargeLogic(e, dt, dx, dy, dist) {
    const g = this.g, c = e.def.charge; const now = g.time;
    if (!e.charge) {
      e.chargeCd -= dt;
      if (e.chargeCd <= 0 && dist < c.range && this.los(e.x, e.y, g.player.x, g.player.y) && e.ai !== 'attack_wall') { e.charge = { phase: 'windup', t: c.windup, dx: dx / dist, dy: dy / dist, left: c.count, vx: 0, vy: 0 }; }
      return false;
    }
    const ch = e.charge;
    if (ch.phase === 'windup') { ch.t -= dt; if (ch.t <= 0) { ch.phase = 'run'; ch.t = c.maxSec; ch.vx = ch.dx * c.speed; ch.vy = ch.dy * c.speed; g.sfx?.play('charge'); } return true; }
    if (ch.phase === 'run') {
      ch.t -= dt;
      // wall ahead -> crash
      const ahead = this.wallAhead(e, ch.dx, ch.dy);
      if (ahead >= 0) {
        const lava = g.grid.solidKind[ahead] === SOLID_LAVA; this.hitWallCell(e, ahead, c.wallDmg, 'charge');
        if (c.selfDmg) g.combat.damage(e, c.selfDmg, [], 'wallCrash');
        if (lava) { e.burnUntil = now + 3; }
        e.stunUntil = now + c.selfStun; g.stats.chargeCrashes++; g.fx.shake(0.1, 1);
        this.nextCharge(e, true); e.blockedTimer = g.cfg.tuning.wallBlockTimer; // after stun: if still blocked -> ATTACK_WALL
        const tgt = this.pickWallTarget(e, ch.dx, ch.dy); if (tgt >= 0) { e.ai = 'attack_wall'; e.wallTarget = tgt; e.wallTimer = c.selfStun + 0.1; }
        return false;
      }
      const p = g.player; if (Math.hypot(p.x - e.x, p.y - e.y) < e.r + p.r + 2) { p.hurt(e.def.contactDmg * this.dmgMul(e), e.type); this.nextCharge(e, false); return false; }
      if (e.env?.mud && e.rootUntil > now) { this.nextCharge(e, false); return false; }
      if (ch.t <= 0) { this.nextCharge(e, false); return false; }
      return true;
    }
    if (ch.phase === 'gap') { ch.t -= dt; if (ch.t <= 0) { const p = g.player; const L = Math.hypot(p.x - e.x, p.y - e.y) || 1; ch.phase = 'windup'; ch.t = c.windup; ch.dx = (p.x - e.x) / L; ch.dy = (p.y - e.y) / L; } return true; }
    return false;
  }
  nextCharge(e, crashed) {
    const c = e.def.charge; e.charge.left--;
    if (!crashed && e.charge.left > 0) { e.charge.phase = 'gap'; e.charge.t = c.gap; e.charge.vx = 0; e.charge.vy = 0; return; }
    e.charge = null; e.chargeCd = c.cooldown; if (!crashed) e.stunUntil = this.g.time + c.recover;
  }
  // ---- hexer ----
  hexerLogic(e, dt, dx, dy, dist) {
    const g = this.g, r = e.def.ranged, grid = g.grid; let mx = 0, my = 0;
    const losCell = this.losBlocker(e.x, e.y, g.player.x, g.player.y);
    ff: {
      g.flow.steer(e.x, e.y, steerOut);
      if (dist > r.maxDist) { if (steerOut.direct) { mx = dx / dist; my = dy / dist; } else { mx = steerOut.x; my = steerOut.y; } }
      else if (dist < r.minDist) { mx = -dx / dist; my = -dy / dist; }
      else { mx = (-dy / dist) * 0.4 * Math.sign(Math.sin(e.id + g.time * 0.3)); my = (dx / dist) * 0.4 * Math.sign(Math.sin(e.id + g.time * 0.3)); }
    }
    // LOS blocked by magic wall (or movement fully blocked) -> shoot the wall cell
    if (losCell >= 0 && grid.solidKind[losCell]) { e.ai = 'attack_wall'; e.wallTarget = losCell; } else if (e.ai === 'attack_wall') { e.ai = 'chase'; e.wallTarget = -1; }
    if (e.windup > 0) { e.windup -= dt; if (e.windup <= 0) this.shoot(e); return { x: 0, y: 0 }; }
    e.shootTimer -= dt;
    if (e.shootTimer <= 0 && dist < r.maxDist + 70) { e.shootTimer = r.interval; e.windup = r.windup; }
    return { x: mx, y: my };
  }
  shoot(e) {
    const g = this.g, r = e.def.ranged, grid = g.grid; let tx = g.player.x, ty = g.player.y;
    if (e.ai === 'attack_wall' && e.wallTarget >= 0 && grid.solidKind[e.wallTarget]) { tx = (e.wallTarget % grid.W) * grid.CELL + 4; ty = ((e.wallTarget / grid.W) | 0) * grid.CELL + 4; g.stats.hexerWallShots++; }
    const L = Math.hypot(tx - e.x, ty - e.y) || 1; g.combat.bolt(e.x, e.y - 6, ((tx - e.x) / L) * r.boltSpeed, ((ty - e.y) / L) * r.boltSpeed, r, e);
  }
  los(x0, y0, x1, y1) { return this.losBlocker(x0, y0, x1, y1) < 0; }
  losBlocker(x0, y0, x1, y1) { const grid = this.g.grid; const L = Math.hypot(x1 - x0, y1 - y0); const n = Math.ceil(L / 4); for (let k = 1; k < n; k++) { const x = x0 + ((x1 - x0) * k) / n, y = y0 + ((y1 - y0) * k) / n; const [cx, cy] = grid.cellOf(x, y); if (grid.isSolidC(cx, cy)) return grid.inb(cx, cy) ? cy * grid.W + cx : -2; } return -1; }
  // ---- boss: core rotation, stomp, summon, enrage ----
  bossLogic(e, dt, dist) {
    const g = this.g, d = e.def; const enr = g.time - e.bornAt > d.enrageSec; const im = enr ? d.enrageIntervalMul : 1;
    e.coreTimer -= dt; if (e.coreTimer <= 0) { e.core = (e.core + 1) % 3; e.coreTimer = e.hp / e.maxHp < 0.4 ? d.coreCycleLow : d.coreCycle; g.fx.toast(['火核', '水核', '土核'][e.core], ['fire2', 'water1', 'earth2'][e.core]); }
    if (e.stomp) { e.stomp.t -= dt; if (e.stomp.t <= 0) { this.doStomp(e); e.stomp = null; } }
    else { e.stompTimer -= dt; if (e.stompTimer <= 0) { e.stompTimer = d.stomp.interval * im; e.stomp = { x: g.player.x, y: g.player.y, t: d.stomp.warn, r: d.stomp.radius }; } }
    e.summonTimer -= dt; if (e.summonTimer <= 0) { e.summonTimer = d.summon.interval * im; g.spawner.bossSummon(e, d.summon.count); }
  }
  doStomp(e) {
    const g = this.g, s = e.def.stomp, st = e.stomp, grid = g.grid, p = g.player;
    if (Math.hypot(p.x - st.x, p.y - st.y) < st.r) { p.hurt(s.dmg * this.dmgMul(e), 'stomp'); const L = Math.hypot(p.x - st.x, p.y - st.y) || 1; p.knock((p.x - st.x) / L * s.knockback / 0.2, (p.y - st.y) / L * s.knockback / 0.2, 0.2); }
    for (const i of grid.circleCells(st.x, st.y, st.r)) if (grid.solidKind[i]) this.hitWallCell(e, i, s.wallDmg, 'stomp');
    g.fx.stomp(st.x, st.y, st.r); g.fx.shake(0.2, 2);
  }
}
