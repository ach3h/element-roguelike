// 16px coarse flow field (mvp_spec §6.1.1): magic walls & static blocks impassable. A second field that ignores
// magic walls measures the detour; if the detour is too long (or no path) enemies go straight and must break the wall.
export class FlowField {
  constructor(grid, t) {
    this.g = grid; this.t = t; this.S = t.flowCell / grid.CELL; this.W = Math.ceil(grid.W / this.S); this.H = Math.ceil(grid.H / this.S);
    const N = this.N = this.W * this.H; this.blocked = new Uint8Array(N); this.staticB = new Uint8Array(N);
    this.dist = new Int32Array(N); this.open = new Int32Array(N); this.q = new Int32Array(N); this.acc = 0; this.ver = -1; this.target = -1;
    this.extra = new Uint8Array(N); // resonance pillar bases (pathing only; never written into SpellGrid so drawing is unaffected)
  }
  setExtraBlocks(circles) { this.extra.fill(0); const F = this.t.flowCell; for (const c of circles) for (let cy = 0; cy < this.H; cy++) for (let cx = 0; cx < this.W; cx++) { const x = (cx + 0.5) * F, y = (cy + 0.5) * F; if (Math.hypot(x - c.x, y - c.y) < c.r + 4) this.extra[cy * this.W + cx] = 1; } this.ver = -1; }
  rebuildBlocked() {
    const g = this.g, S = this.S;
    for (let cy = 0; cy < this.H; cy++) for (let cx = 0; cx < this.W; cx++) {
      let b = 0, sb = 0; for (let y = cy * S; y < cy * S + S; y++) for (let x = cx * S; x < cx * S + S; x++) { if (!g.inb(x, y)) { sb = 1; continue; } const i = y * g.W + x; if (g.staticBlock[i]) sb = 1; if (g.solidKind[i]) b = 1; }
      const c = cy * this.W + cx; sb |= this.extra[c]; this.staticB[c] = sb; this.blocked[c] = b | sb;
    }
  }
  bfs(out, blocked, start) {
    out.fill(-1); if (start < 0) return; const q = this.q; let h = 0, tl = 0; out[start] = 0; q[tl++] = start; const W = this.W;
    while (h < tl) { const c = q[h++]; const x = c % W, d = out[c] + 1;
      if (x > 0 && out[c - 1] < 0 && !blocked[c - 1]) { out[c - 1] = d; q[tl++] = c - 1; }
      if (x < W - 1 && out[c + 1] < 0 && !blocked[c + 1]) { out[c + 1] = d; q[tl++] = c + 1; }
      if (c >= W && out[c - W] < 0 && !blocked[c - W]) { out[c - W] = d; q[tl++] = c - W; }
      if (c < this.N - W && out[c + W] < 0 && !blocked[c + W]) { out[c + W] = d; q[tl++] = c + W; } }
  }
  cellAt(x, y) { const cx = Math.floor(x / this.t.flowCell), cy = Math.floor(y / this.t.flowCell); if (cx < 0 || cy < 0 || cx >= this.W || cy >= this.H) return -1; return cy * this.W + cx; }
  update(dt, px, py) {
    this.acc += dt; const dirty = this.ver !== this.g.wallVersion; const tc = this.cellAt(px, py);
    if (this.acc < 1 / this.t.flowFieldHz && !(dirty && this.acc > 0.05) && tc === this.target) return;
    this.acc = 0; this.ver = this.g.wallVersion; this.target = tc;
    this.rebuildBlocked(); this.bfs(this.dist, this.blocked, tc); this.bfs(this.open, this.staticB, tc);
  }
  // returns {x,y} unit dir or null (go direct), and whether enemy should bash (path blocked / long detour)
  steer(x, y, out) {
    const c = this.cellAt(x, y); out.direct = true; out.bash = false; out.x = 0; out.y = 0;
    if (c < 0) return out;
    const d = this.dist[c], o = this.open[c];
    if (d < 0 || (o >= 0 && d > o * this.t.detourRatio + this.t.detourSlackCells)) { out.bash = d < 0 || true; return out; }
    if (d <= 1) return out;
    const W = this.W, cx = c % W, cy = (c / W) | 0; let best = d, bx = 0, by = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue; const nx = cx + dx, ny = cy + dy; if (nx < 0 || ny < 0 || nx >= W || ny >= this.H) continue;
      const n = ny * W + nx; const v = this.dist[n]; if (v < 0) continue;
      if (dx && dy && (this.dist[cy * W + nx] < 0 || this.dist[ny * W + cx] < 0)) continue; // no corner cutting
      const score = v + (dx && dy ? 0.4 : 0); if (score < best) { best = score; bx = dx; by = dy; }
    }
    if (best >= d) return out;
    const tx = (cx + bx + 0.5) * this.t.flowCell, ty = (cy + by + 0.5) * this.t.flowCell; const L = Math.hypot(tx - x, ty - y) || 1;
    out.direct = false; out.x = (tx - x) / L; out.y = (ty - y) / L; return out;
  }
}
