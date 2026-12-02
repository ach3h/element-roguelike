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
  hud() {
    const g = this.g, L = g.layout, W = L.W, H = L.H, s = L.safe, p = g.player, ctx = this.ctx; const now = performance.now();
    const xl = Math.round(s.l), xr = Math.round(W - s.r), st = Math.round(s.t);
    // XP bar
    this.rect(xl, st, xr - xl, 6, 'outline'); this.rect(xl + 1, st + 1, xr - xl - 2, 4, 'g1');
    const need = g.progress.xpNeed(p.level); const xpw = Math.round((xr - xl - 2) * Math.min(1, p.xp / need));
    this.rect(xl + 1, st + 1, xpw, 4, 'fire3'); this.rect(xl + 1, st + 1, xpw, 1, 'cream'); for (let x = xl + 1; x < xr - 1; x += 48) this.rect(x, st + 1, 1, 4, 'outline');
    const y0 = st + 10;
    this.panel(xl, y0, 28, 26, 'g2', 'g3'); this.t('LV', xl + 8, y0 + 3, 'fire3'); this.t(p.level, xl + 14, y0 + 12, 'cream', '5', 'c');
    const hx = xl + 32;
    this.rect(hx, y0, 136, 13, 'outline'); this.rect(hx + 1, y0 + 1, 134, 11, 'fire0');
    const hpw = Math.round(134 * p.hp / p.maxHp), gw = Math.round(134 * Math.max(p.hp, p.hpGhost) / p.maxHp);
    if (gw > hpw) this.rect(hx + 1 + hpw, y0 + 1, gw - hpw, 11, 'cream');
    this.rect(hx + 1, y0 + 1, hpw, 11, 'fire1'); this.rect(hx + 1, y0 + 1, hpw, 2, 'fire2');
    this.t('HP', hx + 4, y0 + 3, 'cream', '5'); this.t(`${Math.ceil(p.hp)}/${p.maxHp}`, hx + 133, y0 + 3, 'cream', '5', 'r');
    const my = y0 + 15, mw = 116; this.rect(hx, my, mw, 11, 'outline'); this.rect(hx + 1, my + 1, mw - 2, 9, 'water0');
    const red = now < g.fx.mpFlash; const fill = Math.round((mw - 2) * p.mp / p.maxMp);
    this.rect(hx + 1, my + 1, fill, 9, red ? 'fire1' : 'water1'); this.rect(hx + 1, my + 1, fill, 1, red ? 'fire2' : 'water2');
    const sk = g.strokes.stroke; // current stroke spend: cream diagonal stripes right after the fill
    if (sk && sk.state === 'drawing') { const sw = Math.min(mw - 2 - fill, Math.round((mw - 2) * sk.mpSpent / p.maxMp)); this.f('cream'); for (let x = hx + 1 + fill; x < hx + 1 + fill + sw; x++) for (let y = my + 1; y < my + 10; y++) if ((x + y) % 4 === 0) ctx.fillRect(x, y, 1, 1); }
    { // remaining-node ticks: one tick per 10 affordable nodes
      let mp = p.mp, n = sk && sk.state === 'drawing' ? sk.samples : 0; if (!(sk && sk.state === 'drawing')) mp -= g.strokes.startCost(); let cum = p.maxMp - mp;
      for (let k = 1; k <= 120; k++) { const c = g.strokes.sampleCost(n + k); if (mp < c) break; mp -= c; cum += c; if (k % 10 === 0) { const x = hx + 1 + Math.round((mw - 2) * (1 - cum / p.maxMp)); if (x > hx + 1) this.rect(x, my + 8, 1, 2, 'outline'); } }
    }
    this.t('MP', hx + 4, my + 2, 'cream', '5'); this.t(`${Math.floor(p.mp)}/${p.maxMp}`, hx + mw - 3, my + 2, 'cream', '5', 'r');
    // right: pause, time, wave, kill
    const rx = xr; this.panel(rx - 22, y0, 22, 22, 'g2', 'g3'); this.rect(rx - 15, y0 + 6, 3, 10, 'cream'); this.rect(rx - 10, y0 + 6, 3, 10, 'cream');
    const rt = g.spawner.runTime; const mm = Math.floor(rt / 60), ss = String(Math.floor(rt % 60)).padStart(2, '0');
    this.t('TIME', rx - 62, y0 + 1, 'stone'); this.t(`${mm}:${ss}`, rx - 62, y0 + 9, 'cream', '5');
    const nw = g.cfg.waves.waves.length; this.t('WAVE', rx - 100, y0 + 1, 'stone'); this.t(g.spawner.wave > nw ? 'BOSS' : `${Math.max(1, g.spawner.wave)}/${nw}`, rx - 100, y0 + 9, 'cream', '5');
    ctx.drawImage(g.sprites.get('skull').frames[0], rx - 141, y0); this.t('KILL', rx - 132, y0 + 2, 'stone'); this.t(g.stats.kills, rx - 140, y0 + 9, 'cream', '5');
    // boss bar
    const boss = g.enemies.list.find((e) => e.type === 'golem');
    if (boss) { const bw = Math.min(260, W * 0.36), bx = Math.round(W / 2 - bw / 2), by = y0 + 30; this.cjk('元素巨像', W / 2, by - 13, 'cream', 11, 'c', true); this.rect(bx, by, bw, 7, 'outline'); this.rect(bx + 1, by + 1, bw - 2, 5, 'fire0'); this.rect(bx + 1, by + 1, Math.round((bw - 2) * boss.hp / boss.maxHp), 5, ['fire2', 'water1', 'earth2'][boss.core]); this.rect(bx + 1, by + 1, Math.round((bw - 2) * boss.hp / boss.maxHp), 1, 'cream'); }
    // joystick (touch UI): dithered base + knob
    if (this.touchUI || g.input.joy) { const j = g.input.joy; const c = g.sprites.joystickCanvas(L.joyR); const cx = j ? j.cx : L.joyRest.x, cy = j ? j.cy : L.joyRest.y; ctx.drawImage(c, Math.round(cx - c.ox), Math.round(cy - c.oy)); let kx = 0, ky = 0; if (j) { kx = j.x - j.cx; ky = j.y - j.cy; const m = Math.hypot(kx, ky); if (m > L.joyR) { kx *= L.joyR / m; ky *= L.joyR / m; } } const k = g.sprites.knobCanvas(13); ctx.drawImage(k, Math.round(cx + kx - k.ox), Math.round(cy + ky - k.oy)); }
    // element column
    const drawing = g.strokes.drawing;
    for (const b of L.buttons) { const sel = p.element === b.el; const dim = drawing && !sel; const shake = now < g.fx.btnShake[b.el] ? (Math.floor(now / 30) % 2 ? 1 : -1) : 0; const c = g.sprites.buttonCanvas(EL[b.el], sel, dim, L.btnR); ctx.drawImage(c, Math.round(b.cx - c.ox + shake), Math.round(b.cy - c.oy)); this.t(String(b.el + 1), b.cx + L.btnR - 6, b.cy + L.btnR - 7, 'stone'); }
    // banner + toasts
    const bn = g.fx.banner; if (bn) { const a = (now - bn.t0) / 1000; if (a < 2.2 && (a > 0.3 || Math.floor(a * 20) % 2)) { this.cjk(bn.text, W / 2, 112, bn.col, 22, 'c', true); if (bn.sub) this.cjk(bn.sub, W / 2, 140, 'wind2', 11, 'c'); } else if (a >= 2.2) g.fx.banner = null; }
    let ty = L.topHudBottom + 16; g.fx.toasts = g.fx.toasts.filter((t) => now - t.t0 < 1400);
    for (const t of g.fx.toasts) { const a = (now - t.t0) / 1400; const size = t.big ? 18 : 13; this.cjk(t.text, W / 2, ty - (a > 0.8 ? Math.round((a - 0.8) * 30) : 0), t.col, size, 'c', true); ty += size + 6; }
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
    for (let i = 0; i < 3; i++) { const x = cx - 70 + i * 70; const c = g.sprites.get(icons[i]).frames[0]; this.ctx.drawImage(c, Math.round(x - c.width / 2), 126); this.cjk(names[i], x, 144, ['fire2', 'water1', 'earth2'][i], 12, 'c', true); }
    this.cjk('画线释放魔法 · 元素叠加触发反应', cx, 166, 'cream', 12, 'c');
    this.cjk('火+水=风旋  火+土=熔岩墙  水+土=泥沼  三元=混沌天灾', cx, 184, 'stone', 11, 'c');
    this.button('开始游戏', cx - 60, 206, 120, 26, 'start', true);
    const touch = this.touchUI; this.cjk(touch ? '左手摇杆移动 · 右手切换元素 · 中间画线' : 'WASD 移动 · 1/2/3 切换元素 · 鼠标拖拽画线', cx, 244, 'water2', 11, 'c');
    this.cjk(touch ? '按住元素键拖出可直接起笔' : 'Esc 暂停 · F1 调试 · F3 升级 · F7 切换宽度', cx, 262, 'stone', 10, 'c');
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
    const g = this.g, W = g.vp.logicalW, s = g.stats, win = g.state === 'victory'; this.dim(); this.panel(W / 2 - 150, 54, 300, 252, 'g1', win ? 'fire3' : 'g3');
    this.cjk(win ? '胜利！元素巨像已击败' : '法师倒下了', W / 2, 66, win ? 'fire3' : 'fire1', 18, 'c', true);
    const rt = g.spawner.runTime; const rows = [['存活时间', `${Math.floor(rt / 60)}:${String(Math.floor(rt % 60)).padStart(2, '0')}`], ['等级', `LV ${g.player.level}`], ['击杀', s.kills], ['风旋 / 熔岩墙 / 泥沼', `${s.reactions.wind} / ${s.reactions.lava} / ${s.reactions.mud}`], ['混沌天灾 α / β', `${s.cata.alpha} / ${s.cata.beta}`], ['破墙次数', s.wallsBroken], ['断笔次数', g.strokes.fizzles]];
    rows.forEach(([k, v], i) => { this.cjk(k, W / 2 - 128, 100 + i * 20, 'stone', 11); this.cjk(String(v), W / 2 + 128, 100 + i * 20, 'cream', 11, 'r'); });
    this.button('再来一局', W / 2 - 60, 254, 120, 26, 'restart', true);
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
