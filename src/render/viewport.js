// C12: fixed logicalH=360, dynamic logicalW = clamp(round(aspect*360), 640, 840); no letterbox on 16:9..21:9.
import { clamp } from '../core/util.js';

export class Viewport {
  constructor(cfg, canvas, stage, ui) {
    this.t = cfg.tuning; this.canvas = canvas; this.stage = stage; this.ui = ui;
    this.logicalH = this.t.logicalH; this.logicalW = this.t.logicalWMin;
    this.scale = 1; this.offX = 0; this.offY = 0; this.camX = 0; this.camY = 0;
    this.safe = { l: 0, r: 0, t: 0, b: 0 }; this.dp = 1; this.forcedW = 0; this.fakeInset = null;
    this.portrait = false; this.onResize = null;
    const q = new URLSearchParams(location.search);
    if (q.get('inset')) { const a = q.get('inset').split(',').map(Number); this.fakeInset = { t: a[0] || 0, r: a[1] || 0, b: a[2] || 0, l: a[3] || 0 }; }
    const re = () => this.resize();
    addEventListener('resize', re); window.visualViewport?.addEventListener('resize', re);
    addEventListener('orientationchange', () => setTimeout(re, 50));
    this.resize();
  }
  screenSize() { const vv = window.visualViewport; return { w: vv ? vv.width : innerWidth, h: vv ? vv.height : innerHeight }; }
  resize() {
    const { w, h } = this.screenSize();
    const t = this.t; const H = this.logicalH;
    this.portrait = h > w * 1.05;
    const aspect = w / h;
    let LW = clamp(Math.round(aspect * H), t.logicalWMin, t.logicalWMax);
    if (this.forcedW) LW = this.forcedW;
    this.logicalW = LW;
    // uniform scale: fill height; if screen narrower than 16:9, fit width (only then tiny top/bottom margin)
    let scale = h / H;
    if (LW * scale > w + 0.5 && aspect < t.logicalWMin / H) scale = w / LW;
    if (this.forcedW) scale = Math.min(h / H, w / LW);
    this.scale = scale;
    const cssW = LW * scale, cssH = H * scale;
    this.offX = Math.round((w - cssW) / 2); this.offY = Math.round((h - cssH) / 2);
    Object.assign(this.stage.style, { left: this.offX + 'px', top: this.offY + 'px', width: cssW + 'px', height: cssH + 'px' });
    if (this.canvas.width !== LW || this.canvas.height !== H) { this.canvas.width = LW; this.canvas.height = H; }
    Object.assign(this.ui.style, { width: LW + 'px', height: H + 'px', transform: `scale(${scale})` });
    // safe area in logical px
    let ins = this.fakeInset;
    if (!ins) {
      const cs = getComputedStyle(document.getElementById('safe-probe'));
      ins = { t: parseFloat(cs.paddingTop) || 0, r: parseFloat(cs.paddingRight) || 0, b: parseFloat(cs.paddingBottom) || 0, l: parseFloat(cs.paddingLeft) || 0 };
    }
    // insets are measured from the physical screen edge; part of the stage may be cropped (ultra-wide)
    const cropL = Math.max(0, -this.offX), cropT = Math.max(0, -this.offY);
    this.safe = { l: (ins.l + cropL) / scale, r: (ins.r + cropL) / scale, t: (ins.t + cropT) / scale, b: (ins.b + cropT) / scale };
    // dp -> logical: 1 CSS px ≈ 1 dp on phones. Clamp so desktop windows keep thumb-sized controls readable.
    this.dp = clamp(H / h, 0.62, 1.2);
    const ctx = this.canvas.getContext('2d'); ctx.imageSmoothingEnabled = false;
    document.getElementById('rotate-hint').hidden = !this.portrait;
    this.onResize && this.onResize(this);
  }
  cycleForcedWidth() {
    const opts = [0, 640, 780, 800, 840];
    const i = opts.indexOf(this.forcedW); this.forcedW = opts[(i + 1) % opts.length]; this.resize(); return this.forcedW || this.logicalW;
  }
  follow(x, y) {
    const t = this.t, W = this.logicalW, H = this.logicalH;
    this.camX = clamp(x, W / 2, t.arenaW - W / 2);
    this.camY = clamp(y, H / 2, t.arenaH - H / 2);
  }
  get viewL() { return this.camX - this.logicalW / 2; } get viewT() { return this.camY - this.logicalH / 2; }
  get viewR() { return this.camX + this.logicalW / 2; } get viewB() { return this.camY + this.logicalH / 2; }
  worldFromScreen(sx, sy) { return { x: this.camX + sx - this.logicalW / 2, y: this.camY + sy - this.logicalH / 2 }; }
  screenFromWorld(wx, wy) { return { x: wx - this.camX + this.logicalW / 2, y: wy - this.camY + this.logicalH / 2 }; }
  logicalFromClient(cx, cy) { return { x: (cx - this.offX) / this.scale, y: (cy - this.offY) / this.scale }; }
  clientFromLogical(lx, ly) { return { x: lx * this.scale + this.offX, y: ly * this.scale + this.offY }; }
}
