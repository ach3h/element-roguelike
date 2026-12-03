// HUD + modal UI, all drawn on the logical pixel canvas with bitmap fonts (3x5 / 5x7 from the art script) and
// hard-thresholded CJK (no anti-aliased text). Layout mirrors art_style_guide §6 / mockup 03_gameplay_mockup_20x9.png.
import { textCanvas, cjkCanvas, PixBuf } from '../render/pixel.js';
import { ELEM3 } from '../render/sprites.js';
import { inRect } from './layout.js';

const EL = ['fire', 'water', 'earth'];
const CAT_COL = { element: ['fire0', 'fire2'], reaction: ['foe0', 'mage1'], draw: ['water0', 'water1'], survival: ['mud1', 'moss'] };

export class UI {
  constructor(game, ctx) { this.g = game; this.ctx = ctx; this.hits = []; this.C = {}; for (const p of game.cfg.palette) this.C[p.key] = p.hex; this.focus = -1; this.touchUI = navigator.maxTouchPoints > 0 || new URLSearchParams(location.search).has('touchui'); }
  f(k) { this.ctx.fillStyle = this.C[k]; }
  rect(x, y, w, h, k) { this.f(k); this.ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
  t(s, x, y, k, font = '3', align = 'l') { const c = textCanvas(String(s), k, font); const dx = align === 'c' ? -((c.width) >> 1) : align === 'r' ? -c.width : 0; this.ctx.drawImage(c, Math.round(x + dx - 1), Math.round(y - 1)); return c.width; }
  cjk(s, x, y, k, size = 12, align = 'l', bold = false) { const c = cjkCanvas(String(s), k, size, 'outline', bold); const dx = align === 'c' ? -(c.width >> 1) : align === 'r' ? -c.width : 0; this.ctx.drawImage(c, Math.round(x + dx - 2), Math.round(y - 2)); return c.width - 4; }
  panel(x, y, w, h, fill = 'g1', edge = 'g3') { const c = this.g.sprites.panel(w, h, fill, edge); this.ctx.drawImage(c, Math.round(x) - 1, Math.round(y) - 1); }
  dim() { this.ctx.fillStyle = this.g.renderer.checkerDark; this.ctx.fillRect(0, 0, this.g.vp.logicalW, this.g.vp.logicalH); }
  button(label, x, y, w, h, action, sel = false) { this.panel(x, y, w, h, sel ? 'mage0' : 'g2', sel ? 'mage1' : 'g3'); this.cjk(label, x + w / 2, y + (h - 12) / 2, 'cream', 12, 'c', true); this.hits.push({ x0: x, y0: y, x1: x + w, y1: y + h, action }); }
  draw() {
    const g = this.g; this.hits.length = 0; const ctx = this.ctx; ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (g.state === 'title') { this.title(); return; }
    this.hud();
    if (g.state === 'levelup') this.levelUp();
    else if (g.state === 'paused') this.pauseMenu();
    else if (g.state === 'over' || g.state === 'victory') this.results();
  }
  // ---------------- in-game HUD ----------------
  // v0.2.0 HUD after previews/v3_1_sanctum_gameplay_20x9.png: thin XP line, LV box + HP/MP bars (top-left),
  // zone title + elite/Boss bar (top-centre), KILL/WAVE/TIME + pause (top-right), octagon element buttons with the
  // real hud.png icons (right), dithered joystick (bottom-left). Everything is ER-64 ('@' keys).
  octagon(el, sel, dim, r) {
    const key = `oct|${el}|${sel}|${dim}|${r}`; this.cache = this.cache || new Map(); let c = this.cache.get(key); if (c) return c;
    const S = r * 2 + 2; c = document.createElement('canvas'); c.width = c.height = S; const x = c.getContext('2d'); x.imageSmoothingEnabled = false;
    const cut = Math.round(r * 0.42); const inside = (px, py, R, k) => { const dx = Math.abs(px - r), dy = Math.abs(py - r); return dx <= R && dy <= R && dx + dy <= R * 2 - k; };
    const E = [['@a', '@c', '@d'], ['@g', '@h', '@i'], ['@l', '@n', '@o']][el];
    for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) {
      let k = null;
      if (inside(px, py, r, cut)) k = '@k';
      if (inside(px, py, r - 1, cut)) k = sel ? E[2] : '@4';
      if (inside(px, py, r - 2, cut)) k = sel ? E[1] : '@3';
      if (inside(px, py, r - 3, cut)) k = sel ? '@3' : '@2';
      if (inside(px, py, r - 4, cut) && py < r - 1 && sel) k = (px + py) % 4 === 0 ? E[0] : '@3';
      if (k) { x.fillStyle = this.C[k]; x.fillRect(px, py, 1, 1); }
    }
    const ic = this.g.atlas.get(`hud/icon_${EL[el]}`); x.drawImage(ic, Math.round(r + 1 - ic.width / 2), Math.round(r + 1 - ic.height / 2));
    if (dim) { x.fillStyle = this.C['@1']; const d = x.getImageData(0, 0, S, S).data; for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) if (d[(py * S + px) * 4 + 3] && (px + py) % 2 === 0) x.fillRect(px, py, 1, 1); }
    c.ox = r + 1; c.oy = r + 1; this.cache.set(key, c); return c;
  }
  bar(x, y, w, h, frac, bg, fg, hi) { this.rect(x - 1, y - 1, w + 2, h + 2, '@k'); this.rect(x, y, w, h, bg); const fw = Math.round(w * Math.max(0, Math.min(1, frac))); this.rect(x, y, fw, h, fg); if (hi) this.rect(x, y, fw, 1, hi); return fw; }
  hud() {
    const g = this.g, L = g.layout, W = L.W, H = L.H, s = L.safe, p = g.player, ctx = this.ctx; const now = performance.now();
    const xl = Math.round(s.l) + 4, xr = Math.round(W - s.r) - 4, st = Math.round(s.t);
    // XP line across the very top
    const need = g.progress.xpNeed(p.level); this.rect(0, st, W, 3, '@k'); const xpw = Math.round((W - 2) * Math.min(1, p.xp / need)); this.rect(1, st, xpw, 2, '@d'); this.rect(1, st, xpw, 1, '@e');
    const y0 = st + 6;
    // LV box
    this.rect(xl, y0, 20, 22, '@k'); this.rect(xl + 1, y0 + 1, 18, 20, '@2'); this.rect(xl + 1, y0 + 1, 18, 1, '@4');
    this.t('LV', xl + 4, y0 + 3, '@6'); this.t(p.level, xl + 10, y0 + 11, '@W', '5', 'c');
    // HP / MP bars
    const hx = xl + 24, hw = 120;
    const gw = Math.round(hw * Math.max(p.hp, p.hpGhost) / p.maxHp); this.bar(hx, y0 + 1, hw, 7, p.hp / p.maxHp, '@a', '@c', '@d'); const hpw = Math.round(hw * p.hp / p.maxHp); if (gw > hpw) this.rect(hx + hpw, y0 + 1, gw - hpw, 7, '@w');
    this.t('HP', hx + 2, y0 + 2, '@W'); this.t(`${Math.ceil(p.hp)}/${p.maxHp}`, hx + hw + 34, y0 + 2, '@w', '3', 'r');
    const my = y0 + 12, mw = 120; const red = now < g.fx.mpFlash; const fill = this.bar(hx, my, mw, 7, p.mp / p.maxMp, '@f', red ? '@c' : '@h', red ? '@d' : '@i');
    const sk = g.strokes.stroke; // current stroke spend: diagonal stripes right after the fill
    if (sk && sk.state === 'drawing') { const sw = Math.min(mw - fill, Math.round(mw * sk.mpSpent / p.maxMp)); this.f('@j'); for (let x = hx + fill; x < hx + fill + sw; x++) for (let y = my; y < my + 7; y++) if ((x + y) % 4 === 0) ctx.fillRect(x, y, 1, 1); }
    { // remaining-node ticks: one tick per 10 affordable nodes
      let mp = p.mp, n = sk && sk.state === 'drawing' ? sk.samples : 0; if (!(sk && sk.state === 'drawing')) mp -= g.strokes.startCost(); let cum = p.maxMp - mp;
      for (let k = 1; k <= 120; k++) { const c = g.strokes.sampleCost(n + k); if (mp < c) break; mp -= c; cum += c; if (k % 10 === 0) { const x = hx + Math.round(mw * (1 - cum / p.maxMp)); if (x > hx) this.rect(x, my + 5, 1, 2, '@k'); } }
    }
    this.t('MP', hx + 2, my + 1, '@W'); this.t(`${Math.floor(p.mp)}/${p.maxMp}`, hx + mw + 34, my + 1, '@j', '3', 'r');
    // right: pause, TIME, WAVE, KILL (small grey labels, big values)
    const rx = xr; this.rect(rx - 18, y0, 18, 18, '@k'); this.rect(rx - 17, y0 + 1, 16, 16, '@3'); this.rect(rx - 17, y0 + 1, 16, 1, '@5'); this.rect(rx - 12, y0 + 5, 2, 8, '@w'); this.rect(rx - 8, y0 + 5, 2, 8, '@w');
    const rt = g.spawner.runTime; const mm = Math.floor(rt / 60), ss = String(Math.floor(rt % 60)).padStart(2, '0'); const nw = g.cfg.waves.waves.length;
    const cols = [['TIME', `${mm}:${ss}`], ['WAVE', g.spawner.wave > nw ? 'BOSS' : `${Math.max(1, g.spawner.wave)}/${nw}`], ['KILL', String(g.stats.kills)]];
    let cx = rx - 26; for (const [lab, val] of cols) { const vw = val.length * 6 - 1; const w = Math.max(vw, 15); this.t(lab, cx, y0 + 1, '@5', '3', 'r'); this.t(val, cx, y0 + 9, '@w', '5', 'r'); cx -= w + 12; }
    // top-centre: zone name + elite / Boss bar
    const boss = g.enemies.list.find((e) => e.def.boss && e.hp > 0) || g.enemies.list.find((e) => e.def.elite && e.hp > 0);
    const bw = Math.min(250, Math.round(W * 0.34)), bx = Math.round(W / 2 - bw / 2);
    if (boss) {
      const nm = boss.def.boss ? 'BOSS: ELEMENTAL GOLEM' : 'ELITE: RUNE BOAR KING'; this.t(`SHADOW SANCTUM  ${nm}`, bx, y0, '@6');
      const col = boss.def.boss ? ['@c', '@h', '@o'][boss.core] : '@G'; this.bar(bx, y0 + 8, bw, 4, boss.hp / boss.maxHp, '@D', col, boss.def.boss ? '@w' : '@pk');
      if (boss.def.boss) { const ic = g.atlas.get(`hud/icon_${EL[boss.core]}`); ctx.drawImage(ic, bx + bw + 4, y0 + 2); }
      this.bossBar = { type: boss.type, name: nm, hp: Math.round(boss.hp), maxHp: Math.round(boss.maxHp), x: bx, y: y0 + 8, w: bw, core: boss.def.boss ? boss.core : null };
    } else { this.bossBar = null; this.t('SHADOW SANCTUM', W / 2, y0, '@5', '3', 'c'); }
    // joystick (touch UI): dithered base + knob
    if (this.touchUI || g.input.joy) { const j = g.input.joy; const c = g.sprites.joystickCanvas(L.joyR); const jx = j ? j.cx : L.joyRest.x, jy = j ? j.cy : L.joyRest.y; ctx.drawImage(c, Math.round(jx - c.ox), Math.round(jy - c.oy)); let kx = 0, ky = 0; if (j) { kx = j.x - j.cx; ky = j.y - j.cy; const m = Math.hypot(kx, ky); if (m > L.joyR) { kx *= L.joyR / m; ky *= L.joyR / m; } } const k = g.sprites.knobCanvas(13); ctx.drawImage(k, Math.round(jx + kx - k.ox), Math.round(jy + ky - k.oy)); }
    // element column: octagon buttons, selected one larger with element border
    const drawing = g.strokes.drawing;
    for (const b of L.buttons) { const sel = p.element === b.el; const dim = drawing && !sel; const shake = now < g.fx.btnShake[b.el] ? (Math.floor(now / 30) % 2 ? 1 : -1) : 0; const c = this.octagon(b.el, sel, dim, sel ? L.btnR : L.btnR - 3); ctx.drawImage(c, Math.round(b.cx - c.ox + shake), Math.round(b.cy - c.oy)); this.t(String(b.el + 1), b.cx + L.btnR - 4, b.cy + L.btnR - 5, sel ? '@w' : '@5'); }
    // pillar cooldown pips under the element column (subtle)
    // banner + toasts
    const bn = g.fx.banner; if (bn) { const a = (now - bn.t0) / 1000; if (a < 2.2 && (a > 0.3 || Math.floor(a * 20) % 2)) { this.cjk(bn.text, W / 2, 100, bn.col, 22, 'c', true); if (bn.sub) this.cjk(bn.sub, W / 2, 128, 'wind2', 11, 'c'); } else if (a >= 2.2) g.fx.banner = null; }
    let ty = L.topHudBottom + 16; g.fx.toasts = g.fx.toasts.filter((t) => now - t.t0 < 1400);
    for (const t of g.fx.toasts) { const a = (now - t.t0) / 1400; const size = t.big ? 16 : 12; this.cjk(t.text, W / 2, ty - (a > 0.8 ? Math.round((a - 0.8) * 30) : 0), t.col, size, 'c', true); ty += size + 6; }
    if (g.debug) this.debugText();
  }
  debugText() {
    const g = this.g; const lines = [`FPS ${g.fps.toFixed(0)}  W ${g.vp.logicalW}  DP ${g.vp.dp.toFixed(2)}`, `NODES ${g.strokes.nodes.length}  ENEMY ${g.enemies.count()}  PART ${g.fx.parts.length}`, `FIRE ${g.grid.countArmed(0)} WATER ${g.grid.countArmed(1)} EARTH ${g.grid.countSolid(1)} LAVA ${g.grid.countSolid(2)}`, `ZONES ${g.reactions.zones.size}  DRAW ${g.input.drawPointerId ?? '-'}  ${g.infiniteMp ? 'INF MP' : ''}`];
    lines.forEach((l, i) => this.t(l, g.layout.safe.l + 2, g.layout.topHudBottom + 4 + i * 7, 'wind2'));
  }
  // ---------------- title ----------------
  title() {
    const g = this.g, W = g.vp.logicalW, H = g.vp.logicalH; this.dim();
    const cx = W / 2; this.panel(cx - 170, 56, 340, 236, 'g1', 'g3');
    this.cjk('元素肉鸽', cx, 70, 'fire3', 30, 'c', true);
    this.t('ELEMENT ROGUELIKE', cx, 110, 'wind2', '5', 'c');
    const icons = ['icon_fire', 'icon_water', 'icon_earth']; const names = ['火', '水', '土'];
    for (let i = 0; i < 3; i++) { const x = cx - 70 + i * 70; const c = g.atlas.get(`hud/${icons[i]}`); this.ctx.drawImage(c, Math.round(x - c.width / 2), 126); this.cjk(names[i], x, 144, ['fire2', 'water1', 'earth2'][i], 12, 'c', true); }
    this.cjk('画线释放魔法 · 元素叠加触发反应', cx, 166, 'cream', 12, 'c');
    this.cjk('火+水=风旋  火+土=熔岩墙  水+土=泥沼  三元=混沌天灾', cx, 180, 'stone', 11, 'c'); this.cjk('异色线触碰共鸣柱：放大反应', cx, 194, 'wind2', 10, 'c');
    this.button('开始游戏', cx - 60, 210, 120, 26, 'start', true);
    const touch = this.touchUI; this.cjk(touch ? '左手摇杆移动 · 右手切换元素 · 中间画线' : 'WASD 移动 · 1/2/3 切换元素 · 鼠标拖拽画线', cx, 244, 'water2', 11, 'c');
    this.cjk(touch ? '按住元素键拖出可直接起笔' : 'Esc 暂停 · F1 调试 · F3 升级 · F8 重置共鸣柱', cx, 262, 'stone', 10, 'c');
  }
  // ---------------- level up (pause, 3 pick 1) ----------------
  levelUp() {
    const g = this.g, W = g.vp.logicalW, H = g.vp.logicalH, p = g.player, offer = g.progress.offer || []; this.dim();
    this.cjk(`升级！  LV ${p.level}`, W / 2, 46, 'fire3', 20, 'c', true);
    this.cjk(`HP 上限 ${p.maxHp}   MP 上限 ${p.maxMp}   选择一项强化`, W / 2, 74, 'wind2', 11, 'c');
    const cw = 150, chh = 176, gap = 14; const tot = offer.length * cw + (offer.length - 1) * gap; let x = Math.round(W / 2 - tot / 2); const y = 96;
    const U = g.cfg.upgrades;
    offer.forEach((c, i) => {
      const foc = this.focus === i; const [cd, cl] = CAT_COL[c.category];
      this.panel(x, y - (foc ? 3 : 0), cw, chh, 'g1', foc ? 'fire3' : 'g3'); const yy = y - (foc ? 3 : 0);
      const tag = U.categories[c.category]; const tw = this.measure(tag, 10) + 10; this.rect(x + 8, yy + 8, tw, 14, 'outline'); this.rect(x + 9, yy + 9, tw - 2, 12, cd); this.cjk(tag, x + 13, yy + 9, 'cream', 10);
      const n = g.progress.stacks[c.id] || 0; this.t(`${n}/${c.maxStack}`, x + cw - 8, yy + 11, 'fire3', '3', 'r');
      this.panel(x + cw / 2 - 13, yy + 30, 26, 26, cd, cl); const ic = g.sprites.get(`card_${c.icon}`) || g.sprites.get('xporb'); const icc = ic.frames[0]; this.ctx.drawImage(icc, Math.round(x + cw / 2 - icc.width / 2), Math.round(yy + 43 - icc.height / 2));
      this.cjk(c.name, x + cw / 2, yy + 64, 'cream', 14, 'c', true);
      this.wrap(c.desc, x + 10, yy + 88, cw - 20, 11, 'wind2', 15);
      this.t(`[${i + 1}]`, x + cw / 2, yy + chh - 12, 'stone', '3', 'c');
      this.hits.push({ x0: x, y0: y - 3, x1: x + cw, y1: y + chh, action: `card${i}` }); x += cw + gap;
    });
  }
  measure(s, size) { return cjkCanvas(s, 'cream', size).width - 4; }
  // word-aware wrap: numbers/latin runs ("+25%", "30%/50%") stay whole; closing punctuation never starts a line
  wrap(s, x, y, w, size, col, lh) {
    const toks = []; for (const m of s.matchAll(/[A-Za-z0-9.+\-%/×]+|\s+|./gu)) { const t = m[0]; if (toks.length && /^[，。、；：！？）%]/.test(t)) toks[toks.length - 1] += t; else toks.push(t); }
    let line = '', yy = y; for (const tk of toks) { const test = line + tk; if (this.measure(test, size) > w && line.trim()) { this.cjk(line.trim(), x + w / 2, yy, col, size, 'c'); line = tk.trimStart(); yy += lh; } else line = test; }
    if (line.trim()) this.cjk(line.trim(), x + w / 2, yy, col, size, 'c');
  }
  pauseMenu() { const g = this.g, W = g.vp.logicalW; this.dim(); this.panel(W / 2 - 100, 100, 200, 150, 'g1', 'g3'); this.cjk('暂停', W / 2, 114, 'cream', 20, 'c', true); this.button('继续', W / 2 - 60, 150, 120, 26, 'resume', true); this.button('重新开始', W / 2 - 60, 190, 120, 26, 'restart'); }
  results() {
    const g = this.g, W = g.vp.logicalW, s = g.stats, win = g.state === 'victory'; this.dim(); this.panel(W / 2 - 150, 50, 300, 268, 'g1', win ? 'fire3' : 'g3');
    this.cjk(win ? '胜利！元素巨像已击败' : '术士倒下了', W / 2, 62, win ? 'fire3' : 'fire1', 18, 'c', true);
    const rt = g.spawner.runTime; const ps = g.pillars.stats;
    const rows = [['存活时间', `${Math.floor(rt / 60)}:${String(Math.floor(rt % 60)).padStart(2, '0')}`], ['等级', `LV ${g.player.level}`], ['击杀', s.kills], ['风旋 / 熔岩墙 / 泥沼', `${s.reactions.wind} / ${s.reactions.lava} / ${s.reactions.mud}`], ['混沌天灾 α / β / 共鸣', `${s.cata.alpha} / ${s.cata.beta} / ${s.cata.pillar}`], ['共鸣柱 二元 / 三元', `${ps.binary} / ${ps.triple}`], ['火灵自爆 / 毒菇分裂', `${s.bomberBlasts} / ${s.shroomSplits}`], ['破墙次数', s.wallsBroken], ['断笔次数', g.strokes.fizzles]];
    rows.forEach(([k, v], i) => { this.cjk(k, W / 2 - 128, 92 + i * 18, 'stone', 11); this.cjk(String(v), W / 2 + 128, 92 + i * 18, 'cream', 11, 'r'); });
    this.button('再来一局', W / 2 - 60, 260, 120, 26, 'restart', true);
  }
  // ---------------- input from Input (UI role) ----------------
  tap(sx, sy, x, y) { for (const h of this.hits) if (inRect(h, sx, sy) && inRect(h, x, y)) { this.act(h.action); return true; } return false; }
  key(code) {
    const g = this.g;
    if (g.state === 'title' && (code === 'Enter' || code === 'Space')) this.act('start');
    else if (g.state === 'levelup') { const m = { Digit1: 0, Digit2: 1, Digit3: 2, Numpad1: 0, Numpad2: 1, Numpad3: 2 }[code]; if (m !== undefined) this.act(`card${m}`); }
    else if (g.state === 'paused') { if (code === 'Escape' || code === 'KeyP' || code === 'Enter') this.act('resume'); if (code === 'KeyR' || code === 'F5') this.act('restart'); }
    else if ((g.state === 'over' || g.state === 'victory') && (code === 'Enter' || code === 'Space' || code === 'F5')) this.act('restart');
  }
  act(a) { const g = this.g; g.sfx?.unlock(); if (a === 'start') g.start(); else if (a === 'resume') g.resume(); else if (a === 'restart') g.restart(); else if (a.startsWith('card')) g.pickCard(+a.slice(4)); }
}
