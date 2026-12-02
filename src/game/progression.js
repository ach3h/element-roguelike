// XP / level-up (§5.1) and 3-pick-1 cards (§5.2): no duplicates, >=2 categories, pity for reaction category.
export class Progression {
  constructor(game) { this.g = game; this.reset(); }
  reset() { this.stacks = {}; this.pending = 0; this.sinceReaction = 0; this.offer = null; this.history = []; this.levelLog = []; }
  xpNeed(L) { const x = this.g.cfg.player.xpNeed; return x.a + x.b * (L - 1) + x.c * (L - 1) ** 2; }
  addXp(v) {
    const p = this.g.player, pc = this.g.cfg.player; p.xp += v;
    while (p.level < pc.maxLevel && p.xp >= this.xpNeed(p.level)) {
      p.xp -= this.xpNeed(p.level); const oldHp = p.maxHp, oldMp = p.maxMp; p.level++; p.recomputeMax();
      p.hp = Math.min(p.maxHp, p.hp + (p.maxHp - oldHp) + pc.levelHealHpFrac * p.maxHp); p.mp = Math.min(p.maxMp, p.mp + (p.maxMp - oldMp) + pc.levelHealMpFrac * p.maxMp);
      this.levelLog.push({ level: p.level, t: +this.g.time.toFixed(2), maxHp: p.maxHp, maxMp: p.maxMp }); this.pending++;
    }
    if (this.pending && !this.offer) this.g.openLevelUp();
  }
  computeMods() {
    const mods = {}; const cards = this.g.cfg.upgrades.cards;
    for (const c of cards) { const n = this.stacks[c.id] || 0; if (!n) continue;
      for (const ps of c.perStack || []) mods[ps.stat] = (mods[ps.stat] || 0) + ps.value * n;
      for (const as of c.atStack || []) if (n >= as.stack) mods[as.stat] = as.value; }
    return mods;
  }
  roll() {
    const g = this.g, U = g.cfg.upgrades, rng = g.rng; const avail = U.cards.filter((c) => (this.stacks[c.id] || 0) < c.maxStack);
    const cats = Object.keys(U.categories); const pick = [];
    const needReaction = this.sinceReaction >= U.pityAfter && avail.some((c) => c.category === 'reaction');
    if (needReaction) { const pool = avail.filter((c) => c.category === 'reaction'); pick.push(pool[Math.floor(rng() * pool.length)]); }
    let guard = 0;
    while (pick.length < Math.min(3, avail.length) && guard++ < 200) {
      const cat = cats[Math.floor(rng() * cats.length)]; const pool = avail.filter((c) => c.category === cat && !pick.includes(c)); if (!pool.length) continue;
      const c = pool[Math.floor(rng() * pool.length)];
      if (pick.length === 2 && new Set(pick.map((x) => x.category)).size === 1 && c.category === pick[0].category && avail.some((x) => x.category !== pick[0].category && !pick.includes(x))) continue;
      pick.push(c);
    }
    return pick;
  }
  choose(idx) {
    const c = this.offer?.[idx]; if (!c) return false; const g = this.g;
    this.stacks[c.id] = (this.stacks[c.id] || 0) + 1; this.history.push({ id: c.id, level: g.player.level, t: +g.time.toFixed(2) });
    this.sinceReaction = c.category === 'reaction' ? 0 : this.sinceReaction + 1;
    g.mods = this.computeMods(); g.player.recomputeMax();
    if (c.onPick?.healHp) g.player.hp = Math.min(g.player.maxHp, g.player.hp + c.onPick.healHp);
    this.offer = null; this.pending--; return c;
  }
}
