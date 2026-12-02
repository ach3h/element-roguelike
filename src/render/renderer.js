// World renderer. Layer order (art_style_guide §7): ground -> mud/water/aftershock -> fire scorch -> fire (outlined layer)
// -> walls + units y-sorted -> wind -> rune preview & cross flash -> enemy bolts -> particles -> numbers -> HUD.
import { HEX, PixBuf, textCanvas, bres } from './pixel.js';
import { ELEM3 } from './sprites.js';
import { FIRE, WATER, EARTH, SOLID_EARTH, SOLID_LAVA } from '../core/util.js';

const EL = ['fire', 'water', 'earth'];
const DEFAULT_FACE = { mage: 1, slime: 1, boar: -1, boarKing: -1, hexer: -1, gargoyle: 1, golem: 1 };

export class Renderer {
  constructor(game, canvas) {
    this.g = game; this.cv = canvas; this.ctx = canvas.getContext('2d', { alpha: false }); this.S = game.sprites;
    this.layer = document.createElement('canvas'); this.lctx = this.layer.getContext('2d');
    this.sil = document.createElement('canvas'); this.sctx = this.sil.getContext('2d');
    this.shadows = {}; this.C = {}; for (const p of game.cfg.palette) this.C[p.key] = p.hex;
    const t = game.cfg.tuning; this.ground = this.S.buildGround(t.arenaW, t.arenaH, game.pillars); this.S.buildPatterns(this.ctx);
    const chk = new PixBuf(2, 2); chk.px(0, 0, 'g1'); chk.px(1, 1, 'g1'); this.checker = this.ctx.createPattern(chk.toCanvas(), 'repeat');
    const chk2 = new PixBuf(2, 2); chk2.px(0, 0, 'outline'); chk2.px(1, 1, 'outline'); this.checkerDark = this.ctx.createPattern(chk2.toCanvas(), 'repeat');
  }
  shadow(w) { w = Math.max(4, w | 0); let c = this.shadows[w]; if (!c) { const b = new PixBuf(w + 4, 5); b.ellipse((w + 4) / 2 - 0.5, 2, Math.max(2, w * 0.42), 1.6, 'outline'); c = this.shadows[w] = b.toCanvas(); } return c; }
  fill(k) { this.ctx.fillStyle = this.C[k] || k; }
  px(x, y, k) { this.ctx.fillStyle = this.C[k]; this.ctx.fillRect(x | 0, y | 0, 1, 1); }
  resizeLayers(W, H) { if (this.layer.width !== W || this.layer.height !== H + 32) { this.layer.width = this.sil.width = W; this.layer.height = this.sil.height = H + 32; } }
  // compose an offscreen layer with a 1px outline (python add_outline on a whole layer -> no internal seams)
  outlined(colorKey) {
    const s = this.sctx, ctx = this.ctx; s.globalCompositeOperation = 'copy'; s.drawImage(this.layer, 0, 0); s.globalCompositeOperation = 'source-in'; s.fillStyle = this.C[colorKey]; s.fillRect(0, 0, this.sil.width, this.sil.height); s.globalCompositeOperation = 'source-over';
    const ox = this.lox, oy = this.loy;
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) ctx.drawImage(this.sil, ox + dx, oy + dy);
    ctx.drawImage(this.layer, ox, oy);
  }
  render(alpha) {
    const g = this.g, ctx = this.ctx, vp = g.vp, grid = g.grid, now = g.time, W = vp.logicalW, H = vp.logicalH;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.imageSmoothingEnabled = false; this.resizeLayers(W, H);
    const [shx, shy] = g.fx.shakeOffset(); const vl = Math.round(vp.viewL), vt = Math.round(vp.viewT);
    ctx.fillStyle = this.C.g0; ctx.fillRect(0, 0, W, H);
    ctx.setTransform(1, 0, 0, 1, -vl + shx, -vt + shy);
    ctx.drawImage(this.ground, vl, vt, W, H, vl, vt, W, H);
    const cx0 = Math.max(0, Math.floor(vl / 8) - 1), cx1 = Math.min(grid.W - 1, Math.ceil((vl + W) / 8) + 1), cy0 = Math.max(0, Math.floor(vt / 8) - 1), cy1 = Math.min(grid.H - 1, Math.ceil((vt + H) / 8) + 3);
    const R = g.reactions; const wf = Math.floor(now * 6) % 2; const tf = grid.ttl[FIRE], tw = grid.ttl[WATER];
    const walls = []; const fireCells = [];
    // ---- ground-level zones
    for (let cy = cy0; cy <= cy1; cy++) for (let cx = cx0; cx <= cx1; cx++) {
      const i = cy * grid.W + cx, x = cx * 8, y = cy * 8; const z = grid.reactZone[i] ? R.zones.get(grid.reactZone[i]) : null;
      if (z && z.kind === 'mud') { ctx.fillStyle = this.S.pat.mud[Math.floor(now * 4) % 2]; ctx.fillRect(x, y, 8, 8); }
      else if (z && z.kind === 'aftershock') { ctx.fillStyle = this.S.pat.after[Math.floor(now * 8) % 2]; ctx.fillRect(x, y, 8, 8); }
      if (tw[i] > 0) { ctx.fillStyle = this.S.pat.water[wf]; ctx.fillRect(x, y, 8, 8); }
      if (z && z.kind === 'wind') { ctx.fillStyle = this.S.pat.wind; ctx.fillRect(x, y, 8, 8); }
      if (tf[i] > 0) { ctx.fillStyle = this.S.pat.scorch; ctx.fillRect(x, y, 8, 8); fireCells.push(cx, cy); }
      if (grid.solidKind[i]) walls.push(i);
    }
    // edges: water foam + outline, mud lit rim + outline (neighbor aware)
    for (let cy = cy0; cy <= cy1; cy++) for (let cx = cx0; cx <= cx1; cx++) {
      const i = cy * grid.W + cx, x = cx * 8, y = cy * 8;
      if (tw[i] > 0) this.edges(cx, cy, (j) => tw[j] > 0, 'water2', true, tw[i] < 1 && Math.floor(now * 4) % 2);
      const z = grid.reactZone[i] ? R.zones.get(grid.reactZone[i]) : null;
      if (z && z.kind === 'mud') this.edges(cx, cy, (j) => { const zz = grid.reactZone[j] && R.zones.get(grid.reactZone[j]); return !!zz && zz.kind === 'mud'; }, 'mud2', false, false);
    }
    // ---- fire flames as one outlined layer (fire0 outline per art guide)
    if (fireCells.length) {
      const l = this.lctx; l.setTransform(1, 0, 0, 1, 0, 0); l.clearRect(0, 0, this.layer.width, this.layer.height); const fr = Math.floor(now * 10) % 3;
      for (let k = 0; k < fireCells.length; k += 2) { const cx = fireCells[k], cy = fireCells[k + 1]; const i = cy * grid.W + cx; if (tf[i] < 1 && Math.floor(now * 4) % 2 && (cx + cy) % 2) continue; l.drawImage(this.S.fireTile(cx, cy, fr), cx * 8 - vl, cy * 8 - vt + 32 - 16); }
      this.lox = vl; this.loy = vt - 32; this.outlined('fire0');
    }
    // ---- y-sorted: walls, actors, pillars, orbs
    const items = [];
    for (const i of walls) items.push({ y: ((i / grid.W) | 0) * 8 + 8, k: 0, i });
    for (const p of g.pillars) if (p.x > vl - 24 && p.x < vl + W + 24 && p.y > vt - 8 && p.y < vt + H + 40) items.push({ y: p.y + 32, k: 1, p });
    for (const e of g.enemies.list) items.push({ y: e.y + 0.1, k: 2, e });
    items.push({ y: g.player.y + 0.2, k: 3 });
    items.sort((a, b) => a.y - b.y || a.k - b.k);
    for (const it of items) { if (it.k === 0) this.wall(it.i); else if (it.k === 1) this.drawSheet('pillar', it.p.x, it.p.y + 32, 1, false, 0, 0, false); else if (it.k === 2) this.enemy(it.e); else this.player(); }
    for (const d of g.fx.debris) this.rubble(d);
    for (const o of g.combat.orbs) if (o.life > 3 || Math.floor(o.life * 6) % 2) this.drawSheet('xporb', o.x, o.y + 2, 1, false, 0, 0, false);
    // ---- wind spirals, bursts, cataclysm
    for (const z of R.zones.values()) if (z.kind === 'wind') { const c = this.S.windCanvas(z.r * 1.05, Math.floor(now * 12) % 4); ctx.drawImage(c, Math.round(z.cx - c.ox), Math.round(z.cy - c.oy)); }
    for (const z of R.zones.values()) if (z.kind === 'lava' && z.ttl < (g.cfg.reactionById.lava.warnSec || 1.5) && Math.floor(now * 8) % 2) this.dashRing(z.cx, z.cy, z.r + 10, z.r * 0.6 + 6, 'fire3', [2, 2]);
    for (const b of g.fx.bursts) { const f = (now - b.t0) / b.dur; this.dashRing(b.x, b.y, b.R * (0.4 + f * 0.8), b.R * (0.4 + f * 0.8) * 0.6, f < 0.5 ? 'fire3' : 'fire2', [3, 1]); if (f < 0.25) this.dashRing(b.x, b.y, b.R * 0.5, b.R * 0.3, 'white', [1, 0]); }
    for (const c of g.fx.catas) { const fr = Math.min(7, Math.floor(((now - c.t0) / 0.8) * 8)); const cc = this.S.cataclysmCanvas(c.R, fr); ctx.drawImage(cc, Math.round(c.x - cc.ox), Math.round(c.y - cc.oy)); }
    for (const r of g.fx.rings) { const f = (now - r.t0) / r.dur; this.dashRing(r.x, r.y, r.R * (0.5 + f * 0.6), r.R * (0.5 + f * 0.6) * 0.62, r.col, [2, 1]); }
    for (const e of g.enemies.list) if (e.stomp) { const pulse = Math.floor(now * 8) % 2; this.dashRing(e.stomp.x, e.stomp.y, e.stomp.r, e.stomp.r * 0.62, 'foe1', pulse ? [3, 2] : [2, 1]); }
    // ---- rune preview, tips, cross flash
    this.runes();
    for (const f of g.fx.flashes) { const c = this.S.get('cross_flash').frames[0]; ctx.drawImage(c, Math.round(f.x - 11), Math.round(f.y - 11)); }
    // ---- bolts (white core + magenta ring, trail foe2/foe0)
    const bs = this.S.get('bullet').frames[0];
    for (const b of g.combat.bolts) { const L = Math.hypot(b.vx, b.vy) || 1; const ux = b.vx / L, uy = b.vy / L; this.px(b.x - ux * 5, b.y - uy * 5, 'foe2'); this.px(b.x - ux * 7, b.y - uy * 7, 'foe2'); this.px(b.x - ux * 10, b.y - uy * 10, 'foe0'); ctx.drawImage(bs, Math.round(b.x - 3.5), Math.round(b.y - 3.5)); }
    // ---- particles (hard 1-2px squares, optional outline)
    for (const q of g.fx.parts) { const x = Math.round(q.x), y = Math.round(q.y); if (q.outline) { ctx.fillStyle = this.C.outline; ctx.fillRect(x - 1, y - 1, q.size + 2, q.size + 2); } ctx.fillStyle = q.col; ctx.fillRect(x, y, q.size, q.size); }
    // ---- numbers (3x5 cream with outline; reflect in foe1)
    for (const n of g.fx.nums) { const c = textCanvas(String(n.val), n.col, '3'); ctx.drawImage(c, Math.round(n.x - c.width / 2), Math.round(n.y)); }
    if (g.debug) this.debugOverlay(cx0, cx1, cy0, cy1);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (g.fx.white > 0) { ctx.fillStyle = this.C.white; ctx.fillRect(0, 0, W, H); }
  }
  edges(cx, cy, same, lit, foam, blink) {
    const g = this.g.grid, ctx = this.ctx, x = cx * 8, y = cy * 8; const has = (dx, dy) => g.inb(cx + dx, cy + dy) && same((cy + dy) * g.W + cx + dx);
    const sides = [[0, -1], [0, 1], [-1, 0], [1, 0]];
    for (let s = 0; s < 4; s++) { const [dx, dy] = sides[s]; if (has(dx, dy)) continue;
      const inner = s === 0 ? [x, y, 8, 1] : s === 1 ? [x, y + 7, 8, 1] : s === 2 ? [x, y, 1, 8] : [x + 7, y, 1, 8];
      const outer = s === 0 ? [x, y - 1, 8, 1] : s === 1 ? [x, y + 8, 8, 1] : s === 2 ? [x - 1, y, 1, 8] : [x + 8, y, 1, 8];
      if (!blink && (foam || s === 0)) { ctx.fillStyle = this.C[lit]; ctx.fillRect(...inner); if (foam) { ctx.fillStyle = this.C.white; for (let k = 0; k < 8; k++) { const px = inner[2] > 1 ? inner[0] + k : inner[0], py = inner[2] > 1 ? inner[1] : inner[1] + k; if ((px + py) % 5 === 0) ctx.fillRect(px, py, 1, 1); } } }
      ctx.fillStyle = this.C.outline; ctx.fillRect(...outer); }
  }
  wall(i) {
    const g = this.g, grid = g.grid, ctx = this.ctx, now = g.time; const cx = i % grid.W, cy = (i / grid.W) | 0; const kind = grid.solidKind[i] === SOLID_LAVA ? 'lava' : 'earth';
    const st = grid.wallVisual(i); const fr = kind === 'lava' ? Math.floor(now * 5 + cx) % 3 : 0;
    const warn = kind === 'lava' ? grid.solidTtl[i] < 1.5 : grid.solidTtl[i] < 1;
    const tile = this.S.wallTile(kind, st, cx, warn && kind === 'lava' && Math.floor(now * (st === 2 ? 12 : 8)) % 2 ? 2 : fr);
    const hgt = tile.hgt, x = cx * 8, base = cy * 8 + 8; let top = base - tile.height; let jx = now - grid.solidHit[i] < 0.08 ? 1 : 0;
    if (st === 2 && Math.floor(now * 2) % 2 && kind === 'earth') jx = jx || 0;
    const age = now - grid.solidBorn[i]; const same = (j) => grid.solidKind[j] !== 0;
    const nL = cx > 0 && same(i - 1), nR = cx < grid.W - 1 && same(i + 1), nU = cy > 0 && same(i - grid.W);
    ctx.fillStyle = this.C.outline; ctx.fillRect(x, base, 8, 1); // wall foot shadow
    if (age < 0.15) { const dy = Math.round((1 - age / 0.15) * hgt); ctx.save(); ctx.beginPath(); ctx.rect(x - 1, top - 2, 10, tile.height + 2); ctx.clip(); ctx.drawImage(tile, x + jx, top + dy); ctx.restore(); top += dy; }
    else ctx.drawImage(tile, x + jx, top);
    const tt = kind === 'lava' ? top - 1 : top; ctx.fillStyle = this.C.outline;
    if (!nL) ctx.fillRect(x - 1 + jx, tt, 1, base - tt); if (!nR) ctx.fillRect(x + 8 + jx, tt, 1, base - tt);
    if (!nU) ctx.fillRect(x + jx, tt - 1, 8, 1);
    if (warn && kind === 'earth' && Math.floor(now * 4) % 2) { ctx.fillStyle = this.checker; ctx.fillRect(x, top, 8, tile.height); }
  }
  rubble(d) {
    const ctx = this.ctx; const a = d.lava ? 'obsid' : 'earth1', b = d.lava ? 'fire2' : 'earth2'; let s = d.seed * 9301 + 49297;
    const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
    for (let k = 0; k < 3; k++) { const px = Math.round(d.x + rnd() * 10), py = Math.round(d.y + rnd() * 4 - 1), w = [1, 2, 2, 3][Math.floor(rnd() * 4)]; ctx.fillStyle = this.C.outline; ctx.fillRect(px - 1, py - 1, w + 2, 4); ctx.fillStyle = this.C[a]; ctx.fillRect(px, py, w, 2); this.px(px, py, b); }
  }
  drawSheet(name, x, footY, face, flash, lift, frame, shadow = true, cut = 0) {
    const sh = this.S.get(name); if (!sh) return; const c = (flash ? sh.flash : sh.frames)[frame % sh.frames.length]; const ctx = this.ctx;
    const w = c.width, h = c.height; const dx = Math.round(x - w / 2), dy = Math.round(footY - h + 1 - lift);
    if (shadow) { const s = this.shadow(lift ? Math.max(4, w - 6) : w - 2); ctx.drawImage(s, Math.round(x - s.width / 2), Math.round(footY - 2)); }
    const ch = h - cut;
    if (face < 0) { ctx.save(); ctx.translate(dx + w, dy); ctx.scale(-1, 1); ctx.drawImage(c, 0, 0, w, ch, 0, 0, w, ch); ctx.restore(); }
    else ctx.drawImage(c, 0, 0, w, ch, dx, dy, w, ch);
  }
  player() {
    const g = this.g, p = g.player, now = g.time; const blink = now < p.invulnUntil && Math.floor(now * 16) % 2;
    if (blink) return;
    const fr = p.moving ? Math.floor(p.anim * 8) % 4 : 0; const flash = now - p.hurtFlash < 0.08 || now - p.lastSwitch.t < 0.05;
    const name = `mage_${EL[p.element]}`;
    // foot ring (element dithered ellipse) + cloak particles
    const [, m] = ELEM3[EL[p.element]]; const ctx = this.ctx; ctx.fillStyle = this.C[m];
    for (let a = 0; a < 16; a++) if (a % 2 === Math.floor(now * 4) % 2) { const t = (a / 16) * Math.PI * 2; ctx.fillRect(Math.round(p.x + Math.cos(t) * 7), Math.round(p.y + Math.sin(t) * 3), 1, 1); }
    this.drawSheet(name, p.x, p.y + 1, p.face, flash, 0, fr);
    if (Math.floor(now * 10) % 3 === 0) g.fx.p(p.x - p.face * 4 + (Math.random() - 0.5) * 6, p.y - 4, 0, p.element === 0 ? -14 : 10, 0.3, ELEM3[EL[p.element]][2], 1, 0, false, 0);
  }
  enemy(e) {
    const g = this.g, now = g.time, ctx = this.ctx; const d = e.def;
    const name = e.type === 'golem' ? `golem_${EL[e.core]}` : e.type;
    const sinking = e.rootUntil > now || e.env?.mud; const cut = sinking ? 3 : 0;
    const flash = now < e.flashUntil && (e.type !== 'gargoyle' || now > e.flashUntil - 0.05);
    const moving = Math.hypot(e.vx, e.vy) > 3; const fr = moving ? Math.floor(e.anim * (sinking ? 3 : 6)) % 2 : 0;
    const face = e.face * (DEFAULT_FACE[e.type] || 1) < 0 ? -1 : 1;
    const lift = Math.round(e.lift || 0);
    this.drawSheet(name, e.x, e.y + 1 + (sinking ? 2 : 0), face, flash, lift, fr, !sinking, cut);
    const topY = e.y - d.h - lift - 2;
    if (e.burnUntil > now) for (let k = 0; k < 3; k++) this.px(e.x + ((Math.random() * 8) | 0) - 4, topY - ((Math.random() * 5) | 0), ['fire1', 'fire2', 'fire3'][k]);
    if (e.wetUntil > now) { this.px(e.x - 3, topY + 1, 'water2'); this.px(e.x + 2, topY, 'water1'); }
    if (e.rootUntil > now) ctx.drawImage(this.S.get('star').frames[0], Math.round(e.x - 2), Math.round(topY - 4));
    if (e.charge && (e.charge.phase === 'windup' || e.charge.phase === 'gap')) { const w = this.S.get('warn').frames[0]; ctx.drawImage(w, Math.round(e.x - 2), Math.round(topY - 9)); const L = e.def.charge.speed * e.def.charge.maxSec; for (let k = 6; k < L; k++) if (k % 4 !== 3) this.px(e.x + e.charge.dx * k, e.y - 3 + e.charge.dy * k, 'foe1'); }
    if (e.type === 'hexer' && e.windup > 0 && Math.floor(now * 12) % 2) { this.px(e.x - 5, e.y - 8, 'white'); this.px(e.x - 4, e.y - 8, 'white'); }
    if (e.ai === 'attack_wall' && e.wallTarget >= 0 && Math.floor(now * 6) % 2) { const gx = (e.wallTarget % g.grid.W) * 8 + 4, gy = ((e.wallTarget / g.grid.W) | 0) * 8 - 2; this.px(gx, gy, 'white'); this.px(gx - 1, gy, 'cream'); this.px(gx, gy - 1, 'cream'); this.px(gx + 1, gy + 1, 'cream'); }
    if ((d.elite) && e.hp < e.maxHp) { const w = 18, x = Math.round(e.x - w / 2), y = Math.round(topY - 3); ctx.fillStyle = this.C.outline; ctx.fillRect(x - 1, y - 1, w + 2, 4); ctx.fillStyle = this.C.fire0; ctx.fillRect(x, y, w, 2); ctx.fillStyle = this.C.fire1; ctx.fillRect(x, y, Math.round(w * e.hp / e.maxHp), 2); }
  }
  dashRing(cx, cy, rx, ry, k, dash) { const ctx = this.ctx; ctx.fillStyle = this.C[k]; const steps = Math.floor(8 * Math.max(rx, ry)) + 8; let lx = 1e9, ly = 1e9, j = 0; for (let i = 0; i < steps; i++) { const t = (2 * Math.PI * i) / steps; const x = Math.round(cx + rx * Math.cos(t)), y = Math.round(cy + ry * Math.sin(t)); if (x === lx && y === ly) continue; lx = x; ly = y; if (!dash[1] || j % (dash[0] + dash[1]) < dash[0]) ctx.fillRect(x, y, 1, 1); j++; } }
  runes() {
    const g = this.g, S = g.strokes, ctx = this.ctx, now = g.time; const p = g.player;
    for (const s of S.strokes) {
      const e = EL[s.element]; const [, m, l] = ELEM3[e]; const live = s.state === 'drawing';
      const pend = s.nodes.filter((n) => !n.armed); if (!pend.length && !live) continue;
      // dashed line through pending nodes (+ to tip): 4 lit / 2 gap, lit row + mid row
      const pts = pend.map((n) => [n.x, n.y]); if (live) pts.push([S.pen.x, S.pen.y]);
      const path = []; for (let k = 1; k < pts.length; k++) bres(Math.round(pts[k - 1][0]), Math.round(pts[k - 1][1]), Math.round(pts[k][0]), Math.round(pts[k][1]), path);
      const fz = s.fizzleAt && now - s.fizzleAt < 0.2; const lc = fz ? 'g3' : l, mc = fz ? 'stone' : m;
      for (let k = 0; k < path.length; k += 2) if ((k >> 1) % 6 < 4) { this.px(path[k], path[k + 1], lc); this.px(path[k], path[k + 1] + 1, mc); }
      for (const n of pend) { if (Math.floor((now - n.bornAt) / 0.1) % 2 && !fz) continue; const nm = n.idx % 2 === 0 ? `rune_diamond_${e}${fz ? '_dim' : ''}` : `rune_cross_${e}`; const c = this.S.get(nm).frames[0]; ctx.drawImage(c, Math.round(n.x - (c.width >> 1)), Math.round(n.y - (c.height >> 1))); }
      if (live) {
        const tip = this.S.get(s.outOfRange ? 'rune_tip_fizzle' : `rune_tip_${e}`).frames[0]; ctx.drawImage(tip, Math.round(S.pen.x - 3), Math.round(S.pen.y - 3));
        const tr = s.path; for (let k = 0; k < 3; k++) { const q = tr[tr.length - 2 - k]; if (q) this.px(q.x + [0, 2, -3][k], q.y + [-3, 2, 1][k], l); }
        // cast range ring (dotted) and fusion cross-flash when crossing another element / reaction zone
        this.dashRing(p.x, p.y, g.cfg.tuning.castRange, g.cfg.tuning.castRange, s.outOfRange ? 'fire1' : 'g3', [1, 5]);
        const [cx, cy] = g.grid.cellOf(S.pen.x, S.pen.y); if (g.grid.inb(cx, cy)) { const i = cy * g.grid.W + cx; let other = false; for (let el = 0; el < 3; el++) if (el !== s.element && g.grid.ttl[el][i] > 0) other = true; const z = g.reactions.zoneAt(i); if (z && z.kind !== 'aftershock') other = true; if (other && Math.floor(now * 12) % 2) ctx.drawImage(this.S.get('cross_flash').frames[0], Math.round(S.pen.x - 11), Math.round(S.pen.y - 11)); }
      }
    }
  }
  debugOverlay(cx0, cx1, cy0, cy1) {
    const g = this.g, grid = g.grid, ctx = this.ctx;
    ctx.fillStyle = 'rgba(255,255,255,0.06)'; for (let cx = cx0; cx <= cx1; cx++) ctx.fillRect(cx * 8, cy0 * 8, 1, (cy1 - cy0) * 8); for (let cy = cy0; cy <= cy1; cy++) ctx.fillRect(cx0 * 8, cy * 8, (cx1 - cx0) * 8, 1);
    for (const e of g.enemies.list) { ctx.fillStyle = e.ai === 'attack_wall' ? this.C.foe1 : this.C.wind1; ctx.fillRect(Math.round(e.x) - 1, Math.round(e.y) - 1, 2, 2); const c = textCanvas(e.ai.toUpperCase().replace('_', ' '), 'cream', '3'); ctx.drawImage(c, Math.round(e.x - c.width / 2), Math.round(e.y + 4)); }
    const vp = g.vp; for (const b of g.spawner.bands()) { ctx.fillStyle = 'rgba(255,62,165,0.25)'; ctx.fillRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0); }
  }
}
