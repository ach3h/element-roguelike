// Player: movement (passes through own walls), MP regen (§3.3), damage intake (invuln, mana_ward), level stats.
import { clamp, WATER } from '../core/util.js';

export class Player {
  constructor(game) { this.g = game; this.reset(); }
  reset() {
    const pc = this.g.cfg.player, t = this.g.cfg.tuning;
    const sp = this.g.cfg.arena.playerSpawn; this.x = sp.x; this.y = sp.y; this.r = pc.radius; this.level = 1; this.xp = 0;
    this.baseMaxHp = pc.baseHp; this.maxHp = pc.baseHp; this.hp = pc.baseHp; this.maxMp = pc.baseMp; this.mp = pc.baseMp;
    this.element = 0; this.lastSwitch = { el: 0, t: -99 }; this.invulnUntil = 0; this.face = 1; this.moving = false; this.anim = 0;
    this.kbx = 0; this.kby = 0; this.kbUntil = 0; this.hurtFlash = 0; this.dead = false; this.lastHurtSrc = ''; this.regenLog = [];
    this.hpGhost = this.hp; this.mpFlashUntil = 0;
  }
  setElement(e) { if (e === this.element) return; this.element = e; this.lastSwitch = { el: e, t: this.g.time }; this.g.fx.switchFlash(this); this.g.sfx?.play('switch', e); }
  recomputeMax() { const pc = this.g.cfg.player, L = this.level, m = this.g.mods;
    this.maxHp = pc.baseHp + pc.hpPerLevel * (L - 1) + (m.maxHpAdd || 0); this.maxMp = pc.baseMp + pc.mpPerLevel * (L - 1); this.hp = Math.min(this.hp, this.maxHp); this.mp = Math.min(this.mp, this.maxMp); }
  update(dt, moveVec) {
    const g = this.g, t = g.cfg.tuning, m = g.mods; this.anim += dt;
    let spd = g.cfg.player.moveSpeed * (1 + (m.moveSpeedMul || 0));
    if (g.strokes.drawing) spd *= Math.min(1, t.drawMoveSpeedMul + (m.drawMoveAdd || 0));
    let vx = moveVec.x * spd, vy = moveVec.y * spd; this.moving = Math.hypot(vx, vy) > 2; if (Math.abs(vx) > 2) this.face = vx < 0 ? -1 : 1;
    if (this.kbUntil > g.time) { vx += this.kbx; vy += this.kby; }
    this.x += vx * dt; this.y += vy * dt; this.collideStatic(); g.pillars.pushOut(this, this.r);
    const A = g.cfg.arena.playable; this.x = clamp(this.x, A.x0 + this.r, A.x1 - this.r); this.y = clamp(this.y, A.y0 + 4, A.y1 - 2);
    // MP regen: none while drawing, delay after stroke / fizzle, calm bonus
    if (!g.strokes.regenBlocked()) {
      let calm = true; for (const e of g.enemies.list) if (Math.hypot(e.x - this.x, e.y - this.y) < t.calmRadius) { calm = false; break; }
      const rate = (t.regenBase + t.regenPerMaxMP * this.maxMp) * (1 + (m.regenMul || 0)) * (calm ? t.calmBonus : 1);
      this.mp = Math.min(this.maxMp, this.mp + rate * dt); this.regenRate = rate;
    } else this.regenRate = 0;
    if (g.infiniteMp) this.mp = this.maxMp;
    // healing_spring: standing in own water
    if (m.healSpring) { const [cx, cy] = g.grid.cellOf(this.x, this.y); if (g.grid.inb(cx, cy) && g.grid.ttl[WATER][cy * g.grid.W + cx] > 0) this.hp = Math.min(this.maxHp, this.hp + m.healSpring * dt); }
    this.hpGhost += (this.hp - this.hpGhost) * Math.min(1, dt * 3);
  }
  collideStatic() { // player passes own earth/lava walls; only static rocks/pillars block
    const grid = this.g.grid, C = grid.CELL;
    for (let cy = Math.floor((this.y - this.r) / C); cy <= Math.floor((this.y + this.r) / C); cy++) for (let cx = Math.floor((this.x - this.r) / C); cx <= Math.floor((this.x + this.r) / C); cx++) {
      if (!grid.inb(cx, cy) || !grid.staticBlock[cy * grid.W + cx]) continue;
      const nx = clamp(this.x, cx * C, cx * C + C), ny = clamp(this.y, cy * C, cy * C + C); const dx = this.x - nx, dy = this.y - ny, d = Math.hypot(dx, dy);
      if (d < this.r && d > 0.001) { this.x += (dx / d) * (this.r - d); this.y += (dy / d) * (this.r - d); } else if (d <= 0.001) this.y = cy * C + C + this.r;
    }
  }
  knock(vx, vy, dur) { this.kbx = vx; this.kby = vy; this.kbUntil = this.g.time + dur; }
  hurt(dmg, src) {
    const g = this.g; if (this.dead || g.time < this.invulnUntil || g.godMode) return 0;
    let d = dmg; const w = g.mods.wardFrac || 0;
    if (w > 0) { const want = d * w; const can = Math.min(want, this.mp / 2); this.mp -= can * 2; d -= can; }
    this.hp -= d; this.invulnUntil = g.time + g.cfg.player.invulnSec; this.hurtFlash = g.time; this.lastHurtSrc = src; g.stats.damageTaken += d;
    g.fx.damageNumber(this.x, this.y - 22, d, 'fire1'); g.fx.shake(0.12, 1.5); g.sfx?.play('hurt');
    if (this.hp <= 0) { this.hp = 0; this.dead = true; g.onPlayerDead(); }
    return d;
  }
}
