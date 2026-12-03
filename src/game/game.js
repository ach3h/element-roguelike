// Game orchestrator: fixed 60 Hz step (accumulator, max 5 catch-up steps, TIME_SCALE = 1 always — C6),
// state machine title -> play <-> levelup / paused -> over | victory. System order per mvp_spec §7.4.
import { Viewport } from '../render/viewport.js';
import { SpriteBank } from '../render/sprites.js';
import { Renderer } from '../render/renderer.js';
import { Fx } from '../render/fx.js';
import { SpellGrid } from '../sim/grid.js';
import { ReactionSystem } from '../sim/reactions.js';
import { StrokeSystem } from '../sim/stroke.js';
import { Combat } from '../sim/combat.js';
import { EnemySystem } from '../sim/enemies.js';
import { FlowField } from '../sim/pathing.js';
import { Player } from '../sim/player.js';
import { Spawner } from '../sim/spawner.js';
import { PillarSystem } from '../sim/pillars.js';
import { Atlas } from '../render/atlas.js';
import { Progression } from './progression.js';
import { Input } from '../input/input.js';
import { UI } from '../ui/hud.js';
import { computeLayout } from '../ui/layout.js';
import { Sfx } from '../audio/sfx.js';
import { makeRng } from '../core/util.js';
import { saveTuningOverride, clearTuningOverride } from '../core/config.js';

export const TIME_SCALE = 1; // C6: never changes; only level-up/pause screens stop the simulation
const DT = 1 / 60;
const REACT_NAME = { wind: '风旋！', lava: '熔岩墙！', mud: '泥沼！' };
const REACT_COL = { wind: 'wind2', lava: 'fire2', mud: 'moss' };

export class Game {
  constructor(cfg, canvas, stage, uiRoot) {
    this.cfg = cfg; this.canvas = canvas; this.q = new URLSearchParams(location.search);
    this.rng = makeRng(this.q.has('seed') ? +this.q.get('seed') : undefined);
    this.vp = new Viewport(cfg, canvas, stage, uiRoot); this.layout = computeLayout(this.vp, cfg.tuning);
    this.vp.onResize = (vp) => { this.layout = computeLayout(vp, cfg.tuning); };
    this.sprites = new SpriteBank(cfg); this.grid = new SpellGrid(cfg.tuning); this.flow = new FlowField(this.grid, cfg.tuning);
    this.mods = {}; this.time = 0; this.frame = 0; this.state = 'title'; this.debug = false; this.infiniteMp = false; this.godMode = false; this.fps = 60;
    this.atlas = new Atlas(cfg); this.pillars = new PillarSystem(this); this.bomberLog = [];
    this.reactions = new ReactionSystem(this); this.strokes = new StrokeSystem(this); this.combat = new Combat(this); this.enemies = new EnemySystem(this);
    this.player = new Player(this); this.spawner = new Spawner(this); this.progress = new Progression(this); this.fx = new Fx(this); this.sfx = new Sfx();
    this.acc = 0; this.last = 0; this.simSteps = 0; this.frameLog = [];
  }
  async init() {
    await this.atlas.load(); await this.sprites.load();
    this.buildArena(); this.renderer = new Renderer(this, this.canvas);
    this.input = new Input(this, this.canvas); this.ui = new UI(this, this.renderer.ctx);
    this.newRun(); this.vp.follow(this.player.x, this.player.y);
    if (this.q.has('autostart')) this.start();
    requestAnimationFrame((t) => { this.last = t; this.loop(t); });
  }
  // v0.2.0 sanctum (§4.5.1 / art v3.1): thick baked walls are static blocks; pillars are circles (pathing only)
  buildArena() {
    const g = this.grid, A = this.cfg.arena, C = g.CELL;
    const top = Math.floor((A.walls.top - 4) / C), side = Math.ceil(A.walls.side / C) - 1, bot = Math.floor(A.walls.bottom / C);
    for (let cy = 0; cy < g.H; cy++) for (let cx = 0; cx < g.W; cx++) if (cy < top || cx < side || cx >= g.W - side || cy >= g.H - bot) g.staticBlock[cy * g.W + cx] = 1;
    this.flow.setExtraBlocks(this.pillars.list);
  }
  newRun() {
    this.time = 0; this.frame = 0; this.mods = {};
    this.grid.reset(); this.reactions.reset(); this.strokes.reset(); this.combat.reset(); this.enemies.reset(); this.player.reset(); this.spawner.reset(); this.progress.reset(); this.fx.reset(); this.pillars.reset(); this.bomberLog = [];
    this.stats = { kills: 0, killsBy: {}, damage: {}, reactions: { wind: 0, lava: 0, mud: 0 }, wallsBroken: 0, wallHits: 0, wallAttackStarts: 0, chargeCrashes: 0, lavaReflects: 0, lavaBursts: 0, lavaBreakBursts: 0, lavaContactTicks: 0, boltsBlocked: 0, hexerWallShots: 0, roots: 0, damageTaken: 0, levelUps: 0, waves: [],
      cata: { alpha: 0, beta: 0, pillar: 0 }, pillarReactions: 0, bomberArms: 0, bomberBlasts: 0, bomberFizzles: 0, bomberWallTargets: 0, bomberWallCellsHit: 0,
      shroomSplits: 0, sporelingsSpawned: 0, splitCapped: 0, killsByType: {}, xpDropped: 0, boltsOnPillar: 0, eliteSeen: 0, bossSeen: 0 };
    this.reactionLog = [];
    if (this.q.has('nospawn')) this.spawner.enabled = false;
  }
  // ---------------- state transitions ----------------
  start() { if (this.state !== 'title') return; this.state = 'play'; this.resetClock(); this.input.lockUntil = performance.now() + 150; }
  restart() { this.newRun(); this.state = 'play'; this.input.clearAll('restart'); this.resetClock(); }
  pause() { if (this.state !== 'play') return; this.state = 'paused'; this.input.clearAll('pause'); }
  resume() { if (this.state !== 'paused') return; this.state = 'play'; this.resetClock(); this.input.lockUntil = performance.now() + 150; }
  openLevelUp() { if (this.state !== 'play' && this.state !== 'levelup') return; this.progress.offer = this.progress.roll(); this.state = 'levelup'; this.input.clearAll('levelup'); this.stats.levelUps++; this.sfx.play('level'); this.ui.focus = -1; this.levelOpenedAt = { sim: this.time, real: performance.now() }; }
  pickCard(i) {
    if (this.state !== 'levelup') return; const c = this.progress.choose(i); if (!c) return; this.fx.toast(`获得：${c.name}`, 'fire3'); this.sfx.play('pick');
    if (this.progress.pending > 0) { this.progress.offer = this.progress.roll(); return; }
    this.state = 'play'; this.resetClock(); this.input.lockUntil = performance.now() + this.cfg.tuning.levelUpInputLockSec * 1000;
    this.levelResumedAt = { sim: this.time, real: performance.now() };
  }
  resetClock() { this.acc = 0; this.last = performance.now(); this.clockReset = true; } // no frame jump after pause/level-up
  // ---------------- main loop ----------------
  loop(ts) {
    let dtr = (ts - this.last) / 1000; this.last = ts; if (this.clockReset) { dtr = 0; this.clockReset = false; } if (dtr < 0) dtr = 0;
    this.fps += ((dtr > 0 ? 1 / dtr : 60) - this.fps) * 0.05;
    if (this.state === 'play' && !this.vp.portrait) {
      this.acc += dtr; let n = 0; while (this.acc >= DT && n < 5) { this.step(DT * TIME_SCALE); this.acc -= DT; n++; }
      if (n === 5) this.acc = 0; this.frameLog.push(n); if (this.frameLog.length > 240) this.frameLog.shift();
    }
    this.vp.follow(this.player.x, this.player.y);
    this.renderer.render(); this.ui.draw();
    requestAnimationFrame((t) => this.loop(t));
  }
  step(dt) {
    const mv = this.input.update().moveVec;
    this.player.update(dt, mv);
    this.strokes.update(dt);
    this.grid.update(dt); this.drainGridEvents();
    this.reactions.update(dt);
    this.combat.update(dt);
    this.enemies.update(dt); this.enemies.flushPending();
    this.pillars.update(dt);
    this.spawner.update(dt);
    this.drainGridEvents();
    this.fx.update(dt);
    this.vp.follow(this.player.x, this.player.y);
    this.time += dt; this.frame++; this.simSteps++;
  }
  drainGridEvents() {
    const ev = this.grid.events; if (!ev.length) return;
    for (const e of ev) if (e.type === 'break') { this.stats.wallsBroken++; this.fx.wallBreak(e); this.sfx.play('wall'); if (e.kind === 2) this.combat.lavaBreak(e.x, e.y); }
    ev.length = 0;
  }
  // ---------------- events from systems ----------------
  onReaction(kind, z, src) { this.stats.reactions[kind]++; if (src === 'pillar') this.stats.pillarReactions++; this.reactionLog.push({ kind, src: src || 'line', t: +this.time.toFixed(2), cells: z.cells.length, cx: Math.round(z.cx), cy: Math.round(z.cy), xl: !!z.xl }); this.fx.reaction(kind, z); this.fx.toast((src === 'pillar' ? '共鸣·' : '') + REACT_NAME[kind], REACT_COL[kind], src === 'pillar'); this.sfx.play('reaction'); }
  onPillar(p, kind) { this.fx.pillarTrigger(p, kind); this.sfx.play('cataclysm'); }
  onCataclysm(ev) { this.stats.cata[ev.path]++; ev.hits = this.combat.cataclysmBurst(ev); this.reactionLog.push({ kind: 'cataclysm', path: ev.path, t: +this.time.toFixed(2), cells: ev.cells, hits: ev.hits, r: Math.round(ev.r), cx: Math.round(ev.cx), cy: Math.round(ev.cy) }); this.fx.cataclysm(ev); this.fx.toast(ev.path === 'pillar' ? '共鸣·混沌天灾！' : '混沌天灾！', 'fire3', true); this.sfx.play('cataclysm'); }
  onZoneEnd(z) { if (z.kind === 'wind') this.combat.windEnd(z); else if (z.kind === 'lava') this.combat.lavaEnd(z); }
  onFizzle(s) { this.fx.fizzle(s); this.fx.toast('MP 耗尽 · 断笔', 'stone'); this.sfx.play('fizzle'); }
  onStartDenied() { this.fx.mpFlash = performance.now() + 300; this.fx.buttonShake(this.player.element, 0.2); }
  onWaveStart(n, boss) { this.stats.waves.push({ n, t: +this.time.toFixed(1) }); if (boss) this.fx.bannerShow('BOSS · 元素巨像', '切换元素克制它的核心', 'fire1'); else this.fx.bannerShow(`第 ${n} 波`, (this.cfg.waves.tips || [])[n - 1] || '', 'fire3'); }
  onPlayerDead() { this.state = 'over'; this.input.clearAll('dead'); }
  onBossKilled() { this.state = 'victory'; this.input.clearAll('victory'); }
  // ---------------- debug keys (§2.5) ----------------
  debugKey(c, e) {
    if (c === 'F1') this.debug = !this.debug;
    if (c === 'F2') { if (e.shiftKey) this.spawner.forceBoss(); else this.spawner.forceNextWave(); }
    if (c === 'F3') this.progress.addXp(this.progress.xpNeed(this.player.level) - this.player.xp);
    if (c === 'F4') this.infiniteMp = !this.infiniteMp;
    if (c === 'F5') this.restart();
    if (c === 'F6') this.toggleTuning();
    if (c === 'F8') { this.pillars.resetAll(); this.fx.toast('共鸣柱已重置', 'wind2'); }
    if (c === 'F9') { const h = this.input.hover; const w = h ? this.vp.worldFromScreen(h.x, h.y) : { x: this.player.x + 60, y: this.player.y }; this.enemies.spawn(e.shiftKey ? 'spore_shroom' : 'ember_bomber', w.x, w.y, this.spawner.wave || 1); }
    if (c === 'F7') { const w = this.vp.cycleForcedWidth(); this.fx.toast(`预览宽度 ${w}`, 'wind2'); }
  }
  toggleTuning() {
    let el = document.getElementById('tuning'); if (el) { el.remove(); return; }
    el = document.createElement('div'); el.id = 'tuning'; el.className = 'tuning px-panel';
    const t = this.cfg.tuning; el.innerHTML = '<b>tuning.json (F6)</b> <button id="tn-reset">reset</button>';
    for (const k of Object.keys(t)) { if (typeof t[k] !== 'number') continue; const l = document.createElement('label'); l.innerHTML = `<span>${k}</span>`; const inp = document.createElement('input'); inp.type = 'number'; inp.step = 'any'; inp.value = t[k]; inp.onchange = () => { t[k] = +inp.value; saveTuningOverride(t, this.cfg.tuningDefaults); this.layout = computeLayout(this.vp, t); }; l.appendChild(inp); el.appendChild(l); }
    document.getElementById('ui').appendChild(el); el.querySelector('#tn-reset').onclick = () => { clearTuningOverride(); location.reload(); };
  }
}
