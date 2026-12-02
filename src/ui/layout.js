// HUD layout in logical px, anchored to safe-area insets (mvp_spec §2.2, art_style_guide §6). Recomputed on resize.
export function computeLayout(vp, t) {
  const W = vp.logicalW, H = vp.logicalH, dp = vp.dp, s = vp.safe;
  const L = { W, H, dp, safe: s };
  L.topHudBottom = s.t + Math.round(0.12 * H);
  const jzW = Math.min(t.joystickZoneMaxFrac * W, t.joystickZoneMaxDp * dp);
  L.joyZone = { x0: s.l, x1: s.l + jzW, y0: Math.max(0.3 * H, L.topHudBottom), y1: H - s.b };
  L.joyR = Math.max(34, Math.min(50, Math.round(t.joystickRadiusDp * dp)));
  L.joyRest = { x: Math.round(s.l + Math.max(L.joyR + 10, jzW * 0.42)), y: Math.round(H - s.b - L.joyR - 26) };
  const btn = t.elementBtnDp * dp, gap = t.elementBtnGapDp * dp;
  const right = W - s.r - 8 * dp; const cx = Math.round(right - Math.max(24, btn / 2));
  const cy = Math.round(0.62 * H); const step = btn + gap;
  L.btnR = 20; L.btnHit = btn;
  L.buttons = [0, 1, 2].map((i) => { const y = Math.round(cy + (i - 1) * step); return { el: i, cx, cy: y, x0: cx - btn / 2, x1: cx + btn / 2, y0: y - btn / 2, y1: y + btn / 2 }; });
  const bot = L.buttons[2].y1; if (bot > H - s.b - 2) { const sh = bot - (H - s.b - 2); for (const b of L.buttons) { b.cy -= sh; b.y0 -= sh; b.y1 -= sh; } }
  L.elemCol = { x0: L.buttons[0].x0 - 8 * dp, x1: W, y0: L.buttons[0].y0 - 8 * dp, y1: L.buttons[2].y1 + 8 * dp };
  const py = s.t + 10; L.pause = { x0: W - s.r - 22, y0: py, x1: W - s.r, y1: py + 22, hit: 40 * dp };
  L.edgeGuard = 12 * dp;
  return L;
}
export const inRect = (r, x, y, pad = 0) => x >= r.x0 - pad && x <= r.x1 + pad && y >= r.y0 - pad && y <= r.y1 + pad;
