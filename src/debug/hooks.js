// window.__ELEMENT_GAME__: read-only snapshot + thin test helpers for automated acceptance.
// Helpers only set up scenarios (positions / spawning / MP); all mechanics still run through real input + real systems.
export function installHooks(game) {
  const g = game;
  const api = {
    version: '0.2.1',
    get game() { return g; },
    snapshot() {
      const p = g.player, gr = g.grid;
      return { state: g.state, time: +g.time.toFixed(3), simSteps: g.simSteps, logicalW: g.vp.logicalW, logicalH: g.vp.logicalH, scale: +g.vp.scale.toFixed(4), dp: +g.vp.dp.toFixed(3), safe: g.vp.safe,
        cam: { x: g.vp.camX, y: g.vp.camY }, player: { x: +p.x.toFixed(1), y: +p.y.toFixed(1), hp: +p.hp.toFixed(2), maxHp: p.maxHp, mp: +p.mp.toFixed(3), maxMp: p.maxMp, level: p.level, xp: p.xp, element: p.element },
        stroke: g.strokes.stroke ? { state: g.strokes.stroke.state, samples: g.strokes.stroke.samples, nodes: g.strokes.stroke.nodes.length, mpSpent: +g.strokes.stroke.mpSpent.toFixed(3), endReason: g.strokes.stroke.endReason || null } : null,
        strokeLog: g.strokes.log.slice(-10), fizzles: g.strokes.fizzles, regenBlocked: g.strokes.regenBlocked(), regenRate: g.player.regenRate,
        cells: { fire: gr.countArmed(0), water: gr.countArmed(1), earthArmed: gr.countArmed(2), earthWall: gr.countSolid(1), lavaWall: gr.countSolid(2) },
        zones: [...g.reactions.zones.values()].map((z) => ({ id: z.id, kind: z.kind, cells: z.cells.length, ttl: +z.ttl.toFixed(2), cx: Math.round(z.cx), cy: Math.round(z.cy) })),
        reactions: g.reactionLog.slice(-20), stats: g.stats, enemies: g.enemies.list.map((e) => ({ id: e.id, type: e.type, x: +e.x.toFixed(1), y: +e.y.toFixed(1), hp: +e.hp.toFixed(1), ai: e.ai, wallTarget: e.wallTarget, wallHits: e.wallHits, rooted: e.rootUntil > g.time, arming: e.ai === 'arming', armLeft: e.ai === 'arming' ? +e.armTimer.toFixed(2) : null, elite: !!e.def.elite, boss: !!e.def.boss, core: e.core ?? null, splitFrom: e.splitFrom ?? null, variant: e.variant })),
        pillars: g.pillars.list.map((p) => ({ id: p.id, element: p.element, x: p.x, y: p.y, r: p.r, state: p.state, cooldownLeft: +p.cooldownLeft.toFixed(2), lastKind: p.lastKind })), pillarStats: g.pillars.stats, pillarLog: g.pillars.log.slice(-20), bomberLog: g.bomberLog.slice(-20), bossBar: g.ui.bossBar || null,
        atlas: { requests: g.atlas.requests.length, failed: g.atlas.requests.filter((r) => r.status !== 200).length, frames: g.atlas.frames.size, anims: g.atlas.anims.size, qc: g.atlas.qc }, sprites: g.renderer.stats.lastSprites, portrait: g.vp.portrait,
        levelUp: g.state === 'levelup' ? { offer: (g.progress.offer || []).map((c) => c.id), opened: g.levelOpenedAt } : null, levelLog: g.progress.levelLog, cards: g.progress.history, resumed: g.levelResumedAt || null,
        roles: g.input.rolesSnapshot(), drawPointerId: g.input.drawPointerId, layout: { joyZone: g.layout.joyZone, buttons: g.layout.buttons, pause: g.layout.pause, topHudBottom: g.layout.topHudBottom, elemCol: g.layout.elemCol }, uiHits: g.ui.hits.map((h) => ({ ...h })), frameLog: g.frameLog.slice(-60), spawnLog: g.spawner.log.slice(-40), palette: Object.keys(g.cfg.er64).length, spriteSource: 'atlas(v3.1 png)' };
    },
    wallCells() { const gr = g.grid, out = []; for (let i = 0; i < gr.N; i++) if (gr.solidKind[i]) out.push({ i, kind: gr.solidKind[i], hp: +gr.solidHp[i].toFixed(1), max: gr.solidMaxHp[i], vis: gr.wallVisual(i) }); return out; },
    cellAt(x, y) { const gr = g.grid; const [cx, cy] = gr.cellOf(x, y); const i = cy * gr.W + cx; return { i, fire: gr.ttl[0][i], water: gr.ttl[1][i], earth: gr.ttl[2][i], solid: gr.solidKind[i], hp: gr.solidHp[i], zone: g.reactions.zoneAt(i)?.kind || null }; },
    worldToClient(x, y) { const s = g.vp.screenFromWorld(x, y); return g.vp.clientFromLogical(s.x, s.y); },
    logicalToClient(x, y) { return g.vp.clientFromLogical(x, y); },
    setSpawning(on) { g.spawner.enabled = !!on; },
    clearEnemies() { g.enemies.list.length = 0; g.combat.bolts.length = 0; },
    spawn(type, x, y, wave = 1) { const e = g.enemies.spawn(type, x, y, wave); return e.id; },
    resetPillars() { g.pillars.resetAll(); }, setPillarCooldown(id, sec) { const p = g.pillars.list.find((q) => q.id === id); if (p) { p.state = sec > 0 ? 'cooldown' : 'ready'; p.cooldownLeft = sec; p.cooldownMax = Math.max(sec, 1); } },
    killEnemy(id, by = 'test') { const e = g.enemies.list.find((q) => q.id === id); if (e && e.hp > 0) g.combat.damage(e, e.hp + 999, [0], by); },
    debugKey(code, shift = false) { g.debugKey(code, { shiftKey: shift }); },
    pumpSplits() { g.enemies.flushPending(); },
    setEnemy(id, patch) { const e = g.enemies.list.find((q) => q.id === id); if (e) Object.assign(e, patch); },
    setPlayer(x, y) { g.player.x = x; g.player.y = y; g.vp.follow(x, y); },
    setMp(v) { g.player.mp = v; }, setHp(v) { g.player.hp = v; },
    setGod(v) { g.godMode = !!v; },
    clearMagic() { g.grid.reset(); g.reactions.reset(); g.strokes.reset(); g.fx.reset(); },
    costTable(ns) { return ns.map((N) => { let c = g.strokes.startCost(); for (let n = 1; n <= N; n++) c += g.strokes.sampleCost(n); return [N, +c.toFixed(3)]; }); },
  };
  Object.defineProperty(window, '__ELEMENT_GAME__', { value: api, writable: false, configurable: false });
  return api;
}
