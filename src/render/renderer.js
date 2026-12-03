// v0.2.0 world renderer — every sprite / VFX comes from the v3.1 true-pixel PNG atlases (src/render/atlas.js).
// Layer order (art_style_guide v3.0 §7): baked sanctum floor -> mud / water / aftershock ground -> fire walls (per-column
// slices of fire_wall) -> y-sorted earth & lava walls (walls.png, 16 px lattice) + pillars + units -> wind cyclones ->
// cataclysm / hits / rune flashes -> rune preview -> bolts -> particles -> numbers. imageSmoothing is always off,
// sprites are drawn 1:1 with their bottom-centre pivot at integer positions.
import { textCanvas, bres } from './pixel.js';
import { FIRE, WATER, EARTH, SOLID_EARTH, SOLID_LAVA } from '../core/util.js';

const EL = ['fire', 'water', 'earth'];
const ECOL = [['@b', '@c', '@d', '@e'], ['@g', '@h', '@i', '@j'], ['@m', '@n', '@o', '@p']];
const canvasOf = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').imageSmoothingEnabled = false; return c; };

export class Renderer {
  constructor(game, canvas) {
    this.g = game; this.cv = canvas; this.ctx = canvas.getContext('2d', { alpha: false }); this.A = game.atlas; this.S = game.sprites;
    this.C = {}; for (const p of game.cfg.palette) this.C[p.key] = p.hex;
    this.arena = this.A.get('img/arena'); this.shadows = {};
    this.buildGroundPatterns();
    this.heroIdle = game.cfg.player.sprite.idle.map((n) => this.A.get(`v3/${n}`));
    this.heroCast = game.cfg.player.sprite.cast.map((n) => (this.A.has(`v3/${n}`) ? this.A.get(`v3/${n}`) : this.A.get(`img/${n}`)));
    this.wallF = { intact: this.A.get('walls/earthwall_intact'), cracked: this.A.get('walls/earthwall_cracked'), broken: this.A.get('walls/earthwall_broken'), lava: this.A.get('walls/lavawall'), collapse: [1, 2, 3].map((k) => this.A.get(`walls/earthwall_collapse${k}`)) };
    this.hud = { gem: this.A.get('hud/xp_gem'), node: this.A.get('hud/rune_node'), bullet: this.A.get('hud/bullet') };
    this.stats = { lastSprites: 0 };
    const chk = canvasOf(2, 2), cx = chk.getContext('2d'); cx.fillStyle = this.C['@k']; cx.fillRect(0, 0, 1, 1); cx.fillRect(1, 1, 1, 1); this.checkerDark = this.ctx.createPattern(chk, 'repeat');
  }
  // opaque texture tiles cut from the centre of each water_pool / mud_bog frame (holes filled with the frame's main colour)
  buildGroundPatterns() {
    const mk = (anim, cw, ch) => this.A.anim(anim).frames.map((f) => {
      const c = canvasOf(cw, ch), x = c.getContext('2d'); const sx = ((f.width - cw) / 2) | 0, sy = ((f.height - ch) / 2) | 0;
      x.drawImage(f, sx, sy, cw, ch, 0, 0, cw, ch); const id = x.getImageData(0, 0, cw, ch), d = id.data; const cnt = new Map();
      for (let i = 0; i < d.length; i += 4) if (d[i + 3]) { const k = (d[i] << 16) | (d[i + 1] << 8) | d[i + 2]; cnt.set(k, (cnt.get(k) || 0) + 1); }
      let best = 0, bk = 0; for (const [k, n] of cnt) if (n > best) { best = n; bk = k; }
      for (let i = 0; i < d.length; i += 4) if (!d[i + 3]) { d[i] = bk >> 16; d[i + 1] = (bk >> 8) & 255; d[i + 2] = bk & 255; d[i + 3] = 255; }
      x.putImageData(id, 0, 0); return this.ctx.createPattern(c, 'repeat');
    });
    this.pat = { water: mk('water_pool/loop', 40, 16), mud: mk('mud_bog/loop', 48, 16) };
  }
  shadow(w) { w = Math.max(6, w | 0); let c = this.shadows[w]; if (!c) { c = canvasOf(w, 4); const x = c.getContext('2d'); x.fillStyle = this.C['@k']; const rx = w / 2, ry = 2; for (let yy = 0; yy < 4; yy++) for (let xx = 0; xx < w; xx++) { const dx = (xx + 0.5 - rx) / rx, dy = (yy + 0.5 - ry) / ry; if (dx * dx + dy * dy <= 1) x.fillRect(xx, yy, 1, 1); } this.shadows[w] = c; } return c; }
  px(x, y, k) { this.ctx.fillStyle = this.C[k]; this.ctx.fillRect(x | 0, y | 0, 1, 1); }
  // draw an atlas frame with its pivot at (x, y); face<0 mirrors; flash = white silhouette; cut = rows removed from the bottom
  spr(c, x, y, face = 1, flash = false, cut = 0) {
    if (face < 0) c = this.A.flipped(c); if (flash) c = this.A.flash(c);
    const dx = Math.round(x - c.ax), dy = Math.round(y - c.ay); const h = c.height - cut; if (h <= 0) return;
    this.ctx.drawImage(c, 0, 0, c.width, h, dx, dy, c.width, h); this.stats.lastSprites++;
  }
  anim(key, t, x, y, face = 1) { const c = this.A.at(key, t); if (c) this.spr(c, x, y, face); return !!c; }
  render() {
    const g = this.g, ctx = this.ctx, vp = g.vp, grid = g.grid, now = g.time, W = vp.logicalW, H = vp.logicalH; this.stats.lastSprites = 0;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.imageSmoothingEnabled = false;
    const [shx, shy] = g.fx.shakeOffset(); const vl = Math.round(vp.viewL), vt = Math.round(vp.viewT);
    ctx.fillStyle = this.C['@k']; ctx.fillRect(0, 0, W, H);
    ctx.setTransform(1, 0, 0, 1, -vl + shx, -vt + shy);
    ctx.drawImage(this.arena, vl, vt, W, H, vl, vt, W, H);
    const cx0 = Math.max(0, Math.floor(vl / 8) - 1), cx1 = Math.min(grid.W - 1, Math.ceil((vl + W) / 8) + 1), cy0 = Math.max(0, Math.floor(vt / 8) - 1), cy1 = Math.min(grid.H - 1, Math.ceil((vt + H) / 8) + 6);
    const R = g.reactions, tf = grid.ttl[FIRE], tw = grid.ttl[WATER]; const GW = grid.W;
    const zoneOf = (i) => (grid.reactZone[i] ? R.zones.get(grid.reactZone[i]) : null);
    const wf = Math.floor(now * 8), pw = this.pat.water[wf % this.pat.water.length], pm = this.pat.mud[Math.floor(now * 6) % this.pat.mud.length];
    // ---- ground: mud bog / water / aftershock
    for (let cy = cy0; cy <= cy1; cy++) for (let cx = cx0; cx <= cx1; cx++) {
      const i = cy * GW + cx, x = cx * 8, y = cy * 8; const z = zoneOf(i);
      if (z && z.kind === 'mud') { ctx.fillStyle = pm; ctx.fillRect(x, y, 8, 8); }
      else if (tw[i] > 0) { if (tw[i] < 1 && (wf + cx + cy) % 4 === 0) continue; ctx.fillStyle = pw; ctx.fillRect(x, y, 8, 8); }
      else if (z && z.kind === 'aftershock') { const k = (cx * 7 + cy * 13 + Math.floor(now * 10)) % 9; if (k < 3) this.px(x + ((cx * 5) & 7), y + ((cy * 3) & 7), ['@c', '@h', '@o'][k]); if (k === 4) this.px(x + 3, y + 4, '@e'); }
    }
    // 1px outlines on water / mud blobs (top edge lit, others dark) so they read on the dark floor
    for (let cy = cy0; cy <= cy1; cy++) for (let cx = cx0; cx <= cx1; cx++) {
      const i = cy * GW + cx; const z = zoneOf(i); const mud = z && z.kind === 'mud'; const wat = !mud && tw[i] > 0; if (!mud && !wat) continue;
      const same = (j) => { const zz = zoneOf(j); return mud ? !!zz && zz.kind === 'mud' : tw[j] > 0 && !(zz && zz.kind === 'mud'); };
      const x = cx * 8, y = cy * 8; ctx.fillStyle = this.C['@k'];
      if (cy > 0 && !same(i - GW)) { ctx.fillRect(x, y - 1, 8, 1); ctx.fillStyle = this.C[mud ? '@A' : '@i']; ctx.fillRect(x, y, 8, 1); ctx.fillStyle = this.C['@k']; }
      if (cy < grid.H - 1 && !same(i + GW)) ctx.fillRect(x, y + 8, 8, 1);
      if (cx > 0 && !same(i - 1)) ctx.fillRect(x - 1, y, 1, 8);
      if (cx < GW - 1 && !same(i + 1)) ctx.fillRect(x + 8, y, 1, 8);
    }
    // ---- fire: one fire_wall column slice (8 px) per vertical run of fire cells, anchored at the run's bottom
    const ff = this.A.at('fire_wall/loop', now); const runs = [];
    for (let cx = cx0; cx <= cx1; cx++) { let run = 0; for (let cy = cy0; cy <= cy1 + 1; cy++) { const on = cy <= cy1 && tf[cy * GW + cx] > 0; if (on) run++; else if (run) { runs.push(cx, cy, run); run = 0; } } }
    for (let k = 0; k < runs.length; k += 3) {
      const cx = runs[k], cyEnd = runs[k + 1], n = runs[k + 2]; const i = (cyEnd - 1) * GW + cx; if (tf[i] < 1 && Math.floor(now * 6 + cx) % 2) continue;
      const sx = 10 + ((cx * 8) % 80); const base = cyEnd * 8 + 6; const top = Math.max(0, ff.height - (n * 8 + 22));
      ctx.drawImage(ff, sx, top, 8, ff.height - top, cx * 8, base - (ff.height - top), 8, ff.height - top);
    }
    // ---- y-sorted: walls (16 px lattice), pillars, enemies, hero, orbs
    const items = []; const bx0 = cx0 >> 1, bx1 = cx1 >> 1, by0 = cy0 >> 1, by1 = cy1 >> 1;
    for (let by = by0; by <= by1; by++) for (let bx = bx0; bx <= bx1; bx++) {
      let lava = 0, earth = 0, frac = 1, hit = -9, ttl = 99, born = -9, any = -1;
      for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) { const cx = bx * 2 + dx, cy = by * 2 + dy; if (cx >= GW || cy >= grid.H) continue; const i = cy * GW + cx; const k = grid.solidKind[i]; if (!k || grid.staticBlock[i]) continue; any = i; if (k === SOLID_LAVA) lava++; else earth++; frac = Math.min(frac, grid.solidHp[i] / (grid.solidMaxHp[i] || 1)); hit = Math.max(hit, grid.solidHit[i]); ttl = Math.min(ttl, grid.solidTtl[i]); born = Math.max(born, grid.solidBorn[i]); }
      if (any >= 0) items.push({ y: by * 16 + 15, k: 0, w: { x: bx * 16 + 8, y: by * 16 + 15, lava: lava >= earth, frac, hit, ttl, born, i: any } });
    }
    for (const p of g.pillars.list) items.push({ y: p.y + 2, k: 1, p });
    for (const e of g.enemies.list) items.push({ y: e.y + 0.1, k: 2, e });
    items.push({ y: g.player.y + 0.2, k: 3 });
    items.sort((a, b) => a.y - b.y || a.k - b.k);
    for (const it of items) { if (it.k === 0) this.wall(it.w); else if (it.k === 1) this.pillar(it.p); else if (it.k === 2) this.enemy(it.e); else this.player(); }
    for (const c of g.fx.collapses) { const f = Math.min(2, Math.floor((now - c.t0) / 0.1)); this.spr(this.wallF.collapse[f], c.x, c.y); }
    for (const o of g.combat.orbs) if (o.life > 3 || Math.floor(o.life * 6) % 2) { const b = Math.floor(now * 4 + o.x) % 2; this.spr(this.hud.gem, o.x, o.y + 3 - b); }
    // ---- wind cyclones (xl for pillar resonance), lava warn rings, bursts
    for (const z of R.zones.values()) if (z.kind === 'wind') this.anim(z.xl ? 'wind_xl/loop' : 'wind/loop', now - z.born, z.cx, z.cy);
    for (const z of R.zones.values()) if (z.kind === 'lava' && z.ttl < (g.cfg.reactionById.lava.warnSec || 1.5) && Math.floor(now * 8) % 2) this.dashRing(z.cx, z.cy, z.r + 10, z.r * 0.6 + 6, '@e', [2, 2]);
    for (const b of g.fx.bursts) { const f = (now - b.t0) / b.dur; this.dashRing(b.x, b.y, b.R * (0.4 + f * 0.8), b.R * (0.4 + f * 0.8) * 0.6, f < 0.5 ? '@e' : '@d', [3, 1]); }
    for (const c of g.fx.catas) { const t = now - c.t0; const fr = this.A.at('cataclysm/burst', t); if (fr) { const hp = fr.points?.hit || { x: 64, y: 78 }; ctx.drawImage(fr, Math.round(c.x - hp.x), Math.round(c.y - hp.y)); if (c.R > 90 && t < 0.6) this.dashRing(c.x, c.y, c.R * (0.6 + t), c.R * (0.6 + t) * 0.55, t < 0.3 ? '@W' : '@G', [3, 2]); } }
    for (const h of g.fx.hits) this.anim('earth_hit/hit', now - h.t0, h.x, h.y + 24);
    for (const f of g.fx.runeFlashes) this.anim('rune_flash/flash', now - f.t0, f.x, f.y + 20);
    for (const r of g.fx.rings) { const f = (now - r.t0) / r.dur; this.dashRing(r.x, r.y, r.R * (0.5 + f * 0.6), r.R * (0.5 + f * 0.6) * 0.62, r.col, [2, 1]); }
    for (const e of g.enemies.list) if (e.stomp) { const pulse = Math.floor(now * 8) % 2; this.dashRing(e.stomp.x, e.stomp.y, e.stomp.r, e.stomp.r * 0.62, '@H', pulse ? [3, 2] : [2, 1]); }
    this.runes();
    // ---- enemy bolts (hud bullet + magenta trail)
    for (const b of g.combat.bolts) { const L = Math.hypot(b.vx, b.vy) || 1; const ux = b.vx / L, uy = b.vy / L; this.px(b.x - ux * 5, b.y - uy * 5, '@H'); this.px(b.x - ux * 8, b.y - uy * 8, '@E'); ctx.drawImage(this.hud.bullet, Math.round(b.x - 2.5), Math.round(b.y - 2.5)); }
    for (const q of g.fx.parts) { const x = Math.round(q.x), y = Math.round(q.y); if (q.outline) { ctx.fillStyle = this.C['@k']; ctx.fillRect(x - 1, y - 1, q.size + 2, q.size + 2); } ctx.fillStyle = q.col; ctx.fillRect(x, y, q.size, q.size); }
    for (const n of g.fx.nums) { const c = textCanvas(String(n.val), n.col, '3'); ctx.drawImage(c, Math.round(n.x - c.width / 2), Math.round(n.y)); }
    if (g.debug) this.debugOverlay(cx0, cx1, cy0, cy1);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (g.fx.white > 0) { ctx.fillStyle = this.C['@W']; ctx.fillRect(0, 0, W, H); }
  }
  wall(w) {
    const g = this.g, now = g.time; let c;
    if (w.lava) c = this.wallF.lava; else c = w.frac > 0.6 ? this.wallF.intact : w.frac > 0.3 ? this.wallF.cracked : this.wallF.broken;
    const warn = w.lava ? w.ttl < 1.5 : w.ttl < 1; const blink = warn && Math.floor(now * (w.frac <= 0.3 ? 12 : 8)) % 2;
    const jx = now - w.hit < 0.08 ? (Math.floor(now * 60) % 2 ? 1 : -1) : 0;
    const age = now - w.born; const ctx = this.ctx;
    this.spr(this.shadow(18), w.x + 2, w.y + 2); // foot shadow (k)
    if (age < 0.15) { const dy = Math.round((1 - age / 0.15) * 20); ctx.save(); ctx.beginPath(); ctx.rect(w.x - 12, w.y - 30, 24, 31); ctx.clip(); this.spr(c, w.x + jx, w.y + 1 + dy); ctx.restore(); }
    else this.spr(c, w.x + jx, w.y + 1, 1, blink && !w.lava);
    if (w.lava) { const fx = this.A.at('lava_fx/loop', now + w.x * 0.01); const sx = (w.x * 3) % 84; ctx.drawImage(fx, sx, 20, 16, 14, Math.round(w.x - 8), Math.round(w.y - 13), 16, 14); if (blink) this.px(w.x, w.y - 22, '@W'); }
  }
  pillar(p) {
    const g = this.g, now = g.time, P = g.cfg.pillars; const ready = p.state === 'ready';
    const c = this.A.get(`img/${ready ? p.sprite.ready : p.sprite.cooldown}`);
    this.spr(this.shadow(30), p.x, p.y + 4);
    this.spr(c, p.x, p.y + (P.spriteFootOffset || 6));
    const top = p.y + (P.spriteFootOffset || 6) - c.height;
    if (ready) { const k = Math.floor(now * 3 + p.x) % 6; const col = ECOL[p.element][3]; if (k < 2) this.px(p.x - 6 + k * 12, top + 8 + k * 3, col); }
    else { const w = 20, x = Math.round(p.x - w / 2), y = Math.round(top - 5); const f = 1 - p.cooldownLeft / (p.cooldownMax || 1); const ctx = this.ctx; ctx.fillStyle = this.C['@k']; ctx.fillRect(x - 1, y - 1, w + 2, 4); ctx.fillStyle = this.C['@3']; ctx.fillRect(x, y, w, 2); ctx.fillStyle = this.C[ECOL[p.element][1]]; ctx.fillRect(x, y, Math.round(w * f), 2); }
  }
  player() {
    const g = this.g, p = g.player, now = g.time; if (now < p.invulnUntil && Math.floor(now * 16) % 2) return;
    const casting = g.strokes.drawing || now - (g.strokes.lastReleaseAt ?? -9) < 0.25;
    const c = (casting ? this.heroCast : this.heroIdle)[p.element]; const flash = now - p.hurtFlash < 0.08 || now - p.lastSwitch.t < 0.05;
    const bob = p.moving ? (Math.floor(p.anim * 8) % 2) : (Math.floor(now * 2) % 2);
    // element foot ring (dithered ellipse in the element's mid tone)
    const ctx = this.ctx; ctx.fillStyle = this.C[ECOL[p.element][2]];
    for (let a = 0; a < 20; a++) if (a % 2 === Math.floor(now * 4) % 2) { const t = (a / 20) * Math.PI * 2; ctx.fillRect(Math.round(p.x + Math.cos(t) * 11), Math.round(p.y + 1 + Math.sin(t) * 4), 1, 1); }
    this.spr(this.shadow(20), p.x, p.y + 3);
    this.spr(c, p.x, p.y + 2 - bob, p.face, flash);
    if (Math.floor(now * 10) % 3 === 0) g.fx.p(p.x - p.face * 6 + (Math.random() - 0.5) * 6, p.y - 10, 0, p.element === 0 ? -14 : 10, 0.3, ECOL[p.element][3], 1, 0, false, 0);
  }
  enemy(e) {
    const g = this.g, now = g.time, d = e.def, ctx = this.ctx;
    let name = d.sprite[e.variant % d.sprite.length];
    if (e.ai === 'arming' && d.spriteArming && Math.floor((now - (e.armStart || 0)) * (d.flashHz || 4) * 2) % 2 === 0) name = d.spriteArming;
    const c = this.A.get(`v3/${name}`);
    const sinking = e.rootUntil > now || e.env?.mud; const cut = sinking ? 3 : 0;
    const flash = (now < e.flashUntil && (e.type !== 'gargoyle' || now > e.flashUntil - 0.05)) || (e.ai === 'arming' && Math.floor(now * (d.flashHz || 4) * 2) % 2 === 1);
    const moving = Math.hypot(e.vx, e.vy) > 3; const hover = d.hover ? Math.round(d.hover + Math.sin(now * 4 + e.id) * 1.5) : 0;
    const bob = !d.hover && moving ? Math.floor(e.anim * 6) % 2 : 0; const lift = Math.round(e.lift || 0);
    const face = (e.face || 1) * (d.face || 1) < 0 ? -1 : 1;
    if (!sinking) this.spr(this.shadow(Math.max(8, c.width * 0.6)), e.x, e.y + 3);
    if (e.ai === 'arming') { const wr = d.warnRadius || 48; this.dashRing(e.x, e.y, wr, wr * 0.55, Math.floor(now * 8) % 2 ? '@e' : '@c', [3, 3]); }
    this.spr(c, e.x, e.y + 2 + (sinking ? 2 : 0) - hover - bob - lift, face, flash, cut);
    const topY = e.y - c.height - hover - lift;
    if (e.type === 'golem') { const col = ECOL[e.core][Math.floor(now * 6) % 2 ? 3 : 2]; ctx.fillStyle = this.C['@k']; ctx.fillRect(Math.round(e.x) - 3, Math.round(e.y - c.height * 0.55) - 3, 7, 7); ctx.fillStyle = this.C[col]; ctx.fillRect(Math.round(e.x) - 2, Math.round(e.y - c.height * 0.55) - 2, 5, 5); this.px(e.x - 1, e.y - c.height * 0.55 - 1, '@W'); }
    if (e.burnUntil > now) for (let k = 0; k < 3; k++) this.px(e.x + ((Math.random() * 8) | 0) - 4, topY + 4 - ((Math.random() * 5) | 0), ['@c', '@d', '@e'][k]);
    if (e.wetUntil > now) { this.px(e.x - 3, topY + 5, '@i'); this.px(e.x + 2, topY + 4, '@h'); }
    if (e.rootUntil > now) { this.px(e.x, topY, '@e'); this.px(e.x - 1, topY + 1, '@e'); this.px(e.x + 1, topY + 1, '@e'); this.px(e.x, topY + 2, '@e'); }
    if (e.charge && (e.charge.phase === 'windup' || e.charge.phase === 'gap')) { const L = e.def.charge.speed * e.def.charge.maxSec; for (let k = 10; k < L; k++) if (k % 4 !== 3) this.px(e.x + e.charge.dx * k, e.y - 3 + e.charge.dy * k, '@H'); this.px(e.x, topY - 4, '@e'); this.px(e.x, topY - 3, '@e'); this.px(e.x, topY - 1, '@e'); }
    if (e.type === 'hexer' && e.windup > 0 && Math.floor(now * 12) % 2) { this.px(e.x - 5, e.y - 22, '@W'); this.px(e.x - 4, e.y - 22, '@W'); }
    if (e.ai === 'attack_wall' && e.wallTarget >= 0 && Math.floor(now * 6) % 2) { const gx = (e.wallTarget % g.grid.W) * 8 + 4, gy = ((e.wallTarget / g.grid.W) | 0) * 8 - 2; this.px(gx, gy, '@W'); this.px(gx - 1, gy, '@w'); this.px(gx, gy - 1, '@w'); this.px(gx + 1, gy + 1, '@w'); }
    if (!d.elite && !d.boss && e.hp < e.maxHp && e.hp > 0) { const w = Math.max(10, Math.min(20, c.width - 8)), x = Math.round(e.x - w / 2), y = Math.round(topY - 2); ctx.fillStyle = this.C['@k']; ctx.fillRect(x - 1, y - 1, w + 2, 3); ctx.fillStyle = this.C['@a']; ctx.fillRect(x, y, w, 1); ctx.fillStyle = this.C['@c']; ctx.fillRect(x, y, Math.max(1, Math.round(w * e.hp / e.maxHp)), 1); }
    if (d.elite || d.boss) { const w = 26, x = Math.round(e.x - w / 2), y = Math.round(topY - 3); ctx.fillStyle = this.C['@k']; ctx.fillRect(x - 1, y - 1, w + 2, 4); ctx.fillStyle = this.C['@a']; ctx.fillRect(x, y, w, 2); ctx.fillStyle = this.C[d.boss ? ECOL[e.core][2] : '@g3']; ctx.fillRect(x, y, Math.round(w * Math.max(0, e.hp) / e.maxHp), 2); }
  }
  dashRing(cx, cy, rx, ry, k, dash) { const ctx = this.ctx; ctx.fillStyle = this.C[k] || k; const steps = Math.floor(8 * Math.max(rx, ry)) + 8; let lx = 1e9, ly = 1e9, j = 0; for (let i = 0; i < steps; i++) { const t = (2 * Math.PI * i) / steps; const x = Math.round(cx + rx * Math.cos(t)), y = Math.round(cy + ry * Math.sin(t)); if (x === lx && y === ly) continue; lx = x; ly = y; if (!dash[1] || j % (dash[0] + dash[1]) < dash[0]) ctx.fillRect(x, y, 1, 1); j++; } }
  runes() {
    const g = this.g, S = g.strokes, ctx = this.ctx, now = g.time; const p = g.player;
    for (const s of S.strokes) {
      const col = ECOL[s.element]; const live = s.state === 'drawing';
      const pend = s.nodes.filter((n) => !n.armed); if (!pend.length && !live) continue;
      const pts = pend.map((n) => [n.x, n.y]); if (live) pts.push([S.pen.x, S.pen.y]);
      const path = []; for (let k = 1; k < pts.length; k++) bres(Math.round(pts[k - 1][0]), Math.round(pts[k - 1][1]), Math.round(pts[k][0]), Math.round(pts[k][1]), path);
      const fz = s.fizzleAt && now - s.fizzleAt < 0.2; const lc = fz ? '@6' : col[3], mc = fz ? '@4' : col[1];
      for (let k = 0; k < path.length; k += 2) if ((k >> 1) % 6 < 4) { this.px(path[k], path[k + 1], lc); this.px(path[k], path[k + 1] + 1, mc); }
      for (const n of pend) { if (Math.floor((now - n.bornAt) / 0.1) % 2 && !fz) continue; ctx.drawImage(this.hud.node, Math.round(n.x - 2.5), Math.round(n.y - 2.5)); if (n.idx % 2 === 0) { this.px(n.x - 3, n.y, col[2]); this.px(n.x + 3, n.y, col[2]); this.px(n.x, n.y - 3, col[2]); this.px(n.x, n.y + 3, col[2]); } }
      if (live) {
        const tc = s.outOfRange ? '@H' : col[3]; const x = Math.round(S.pen.x), y = Math.round(S.pen.y); ctx.fillStyle = this.C['@k']; ctx.fillRect(x - 2, y - 2, 5, 5); ctx.fillStyle = this.C[tc]; ctx.fillRect(x - 1, y - 1, 3, 3); this.px(x, y, '@W');
        this.dashRing(p.x, p.y, g.cfg.tuning.castRange, g.cfg.tuning.castRange, s.outOfRange ? '@c' : '@5', [1, 5]);
        const [cx, cy] = g.grid.cellOf(S.pen.x, S.pen.y); if (g.grid.inb(cx, cy)) { const i = cy * g.grid.W + cx; let other = false; for (let el = 0; el < 3; el++) if (el !== s.element && g.grid.ttl[el][i] > 0) other = true; const z = g.reactions.zoneAt(i); if (z && z.kind !== 'aftershock') other = true; if (other && Math.floor(now * 12) % 2) { for (let k = 3; k < 7; k++) { this.px(x + k, y, '@W'); this.px(x - k, y, '@W'); this.px(x, y + k, '@W'); this.px(x, y - k, '@W'); } } }
      }
    }
  }
  debugOverlay(cx0, cx1, cy0, cy1) {
    const g = this.g, ctx = this.ctx;
    ctx.fillStyle = 'rgba(255,255,255,0.06)'; for (let cx = cx0; cx <= cx1; cx++) ctx.fillRect(cx * 8, cy0 * 8, 1, (cy1 - cy0) * 8); for (let cy = cy0; cy <= cy1; cy++) ctx.fillRect(cx0 * 8, cy * 8, (cx1 - cx0) * 8, 1);
    for (const e of g.enemies.list) { ctx.fillStyle = e.ai === 'attack_wall' ? this.C['@H'] : this.C['@s']; ctx.fillRect(Math.round(e.x) - 1, Math.round(e.y) - 1, 2, 2); const c = textCanvas(e.ai.toUpperCase().replace('_', ' '), 'cream', '3'); ctx.drawImage(c, Math.round(e.x - c.width / 2), Math.round(e.y + 4)); }
    for (const p of g.pillars.list) this.dashRing(p.x, p.y, p.r, p.r, '@G', [1, 1]);
    for (const b of g.spawner.bands()) { ctx.fillStyle = 'rgba(255,62,165,0.25)'; ctx.fillRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0); }
  }
}
