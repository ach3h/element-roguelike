// Input (mvp_spec §2.3): every pointerId gets ONE role at pointerdown (JOYSTICK / ELEMENT_BTN / DRAW / PAUSE / UI / IGNORED)
// and keeps it until up/cancel. Single active draw pointer; 2nd finger in draw zone is ignored. Keyboard+mouse share InputState.
import { inRect } from '../ui/layout.js';

export class Input {
  constructor(game, canvas) {
    this.g = game; this.cv = canvas; this.roles = new Map(); this.keys = new Set(); this.joy = null; this.drawPointerId = null;
    this.state = { moveVec: { x: 0, y: 0 } }; this.lockUntil = 0; this.trace = []; this.hover = null;
    const o = { passive: false };
    canvas.addEventListener('pointerdown', (e) => this.down(e), o);
    canvas.addEventListener('pointermove', (e) => { this.hover = this.pt(e); this.move(e); }, o);
    canvas.addEventListener('pointerup', (e) => this.up(e, false), o);
    canvas.addEventListener('pointercancel', (e) => this.up(e, true), o);
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (this.g.state === 'play' && !this.g.strokes.drawing) this.cycle(e.deltaY > 0 ? 1 : -1); }, o);
    addEventListener('keydown', (e) => this.keydown(e)); addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.clearAll('blur'));
    document.addEventListener('visibilitychange', () => { if (document.hidden) { this.clearAll('hidden'); if (this.g.state === 'play') this.g.pause(); } });
    document.addEventListener('touchstart', (e) => { if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, o);
    document.addEventListener('gesturestart', (e) => e.preventDefault());
  }
  log(type, id, role) { this.trace.push({ t: +this.g.time.toFixed(3), type, id, role }); if (this.trace.length > 200) this.trace.shift(); }
  pt(e) { return this.g.vp.logicalFromClient(e.clientX, e.clientY); }
  clearAll(why) {
    for (const [id, r] of this.roles) { if (r.role === 'DRAW') this.g.strokes.release(); try { this.cv.releasePointerCapture(id); } catch { /* not captured */ } }
    this.roles.clear(); this.joy = null; this.drawPointerId = null; this.g.strokes.release(); this.log('clear', -1, why);
  }
  down(e) {
    e.preventDefault(); const g = this.g, { x, y } = this.pt(e), L = g.layout, dp = L.dp, t = g.cfg.tuning;
    try { this.cv.setPointerCapture(e.pointerId); } catch { /* synthetic */ }
    g.sfx?.unlock();
    const set = (role, extra = {}) => { this.roles.set(e.pointerId, { role, sx: x, sy: y, x, y, type: e.pointerType, ...extra }); this.log('down', e.pointerId, role); };
    if (g.state !== 'play') { set('UI'); return; }
    if (performance.now() < this.lockUntil) { set('IGNORED'); return; }
    if (e.pointerType === 'mouse' && e.button !== 0) { set('IGNORED'); return; }
    if ((e.width || 0) / g.vp.scale > t.palmRadiusDp * 2 * dp && e.pointerType === 'touch') { set('IGNORED'); return; }
    if (inRect(L.pause, x, y, (L.pause.hit - 22) / 2)) { set('PAUSE'); return; }
    for (const b of L.buttons) if (inRect(b, x, y)) {
      if (this.drawPointerId != null) { set('IGNORED'); g.fx.buttonShake(b.el, 0.1); return; }
      g.player.setElement(b.el); set('ELEMENT_BTN', { el: b.el }); return;
    }
    if (y < L.topHudBottom) { set('IGNORED'); return; }
    const isMouse = e.pointerType === 'mouse';
    if (!isMouse && inRect(L.joyZone, x, y)) { if (this.joy) { set('IGNORED'); return; } this.joy = { id: e.pointerId, cx: x, cy: y, x, y }; set('JOYSTICK'); return; }
    const eg = L.edgeGuard; const edge = !isMouse && (x < eg || y > L.H - eg || x > L.W - eg);
    if (inRect(L.elemCol, x, y) || edge) { set('IGNORED'); return; }
    if (this.drawPointerId != null) { set('IGNORED'); return; } // single stroke (C6)
    this.drawPointerId = e.pointerId; set('DRAW_PENDING');
  }
  move(e) {
    const r = this.roles.get(e.pointerId); if (!r) return; e.preventDefault();
    const g = this.g, { x, y } = this.pt(e), dp = g.layout.dp, t = g.cfg.tuning; r.x = x; r.y = y;
    if (r.role === 'JOYSTICK' && this.joy) { this.joy.x = x; this.joy.y = y; }
    else if (r.role === 'DRAW_PENDING') { if (Math.hypot(x - r.sx, y - r.sy) >= t.minStrokeStartDp * dp) { if (g.strokes.begin(g.player.element, x, y, e.pointerId)) { r.role = 'DRAW'; this.log('promote', e.pointerId, 'DRAW'); } else r.role = 'DRAW_DENIED'; } }
    else if (r.role === 'DRAW') { if (g.strokes.stroke && g.strokes.stroke.pointerId === e.pointerId) g.strokes.move(x, y); }
    else if (r.role === 'ELEMENT_BTN') {
      if (this.drawPointerId == null && Math.hypot(x - r.sx, y - r.sy) >= t.btnDragOutDp * dp) { // button drag-out starts a stroke
        if (g.strokes.begin(r.el, x, y, e.pointerId)) { this.drawPointerId = e.pointerId; r.role = 'DRAW'; this.log('dragout', e.pointerId, 'DRAW'); } else r.role = 'IGNORED';
      }
    }
  }
  up(e, cancel) {
    const r = this.roles.get(e.pointerId); if (!r) return; e.preventDefault(); const g = this.g; const { x, y } = this.pt(e);
    if (r.role === 'UI') g.ui.tap(r.sx, r.sy, x, y);
    if (r.role === 'PAUSE' && inRect(g.layout.pause, x, y, (g.layout.pause.hit - 22) / 2) && !cancel) g.pause();
    if (r.role === 'JOYSTICK') this.joy = null;
    if (r.role === 'DRAW' || r.role === 'DRAW_PENDING' || r.role === 'DRAW_DENIED') { if (r.role === 'DRAW') g.strokes.release(); }
    if (this.drawPointerId === e.pointerId) this.drawPointerId = null;
    this.roles.delete(e.pointerId); this.log(cancel ? 'cancel' : 'up', e.pointerId, r.role);
    if (cancel) { if (this.drawPointerId == null) g.strokes.release(); }
  }
  cycle(d) { const p = this.g.player; p.setElement((p.element + d + 3) % 3); }
  keydown(e) {
    const g = this.g; const c = e.code;
    if (/^F\d+$/.test(c) || c === 'Space') e.preventDefault();
    if (g.state !== 'play') { g.ui.key(c, e); return; }
    this.keys.add(c);
    if (c === 'Digit1' || c === 'Numpad1') this.pick(0); if (c === 'Digit2' || c === 'Numpad2') this.pick(1); if (c === 'Digit3' || c === 'Numpad3') this.pick(2);
    if (c === 'KeyQ') this.cyclePick(-1); if (c === 'KeyE') this.cyclePick(1);
    if (c === 'Escape' || c === 'KeyP') g.pause();
    g.debugKey(c, e);
  }
  pick(el) { if (this.g.strokes.drawing) { this.g.fx.buttonShake(el, 0.1); return; } this.g.player.setElement(el); }
  cyclePick(d) { if (!this.g.strokes.drawing) this.cycle(d); }
  update() {
    let kx = 0, ky = 0; const k = this.keys;
    if (k.has('KeyA') || k.has('ArrowLeft')) kx -= 1; if (k.has('KeyD') || k.has('ArrowRight')) kx += 1;
    if (k.has('KeyW') || k.has('ArrowUp')) ky -= 1; if (k.has('KeyS') || k.has('ArrowDown')) ky += 1;
    const mv = this.state.moveVec; mv.x = 0; mv.y = 0;
    if (this.joy) { const R = this.g.layout.joyR; let dx = (this.joy.x - this.joy.cx) / R, dy = (this.joy.y - this.joy.cy) / R; let m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; m = 1; } if (m > this.g.cfg.tuning.joystickDeadzone) { mv.x = dx; mv.y = dy; } }
    else if (kx || ky) { const m = Math.hypot(kx, ky); mv.x = kx / m; mv.y = ky / m; }
    return this.state;
  }
  rolesSnapshot() { return [...this.roles].map(([id, r]) => ({ id, role: r.role, type: r.type })); }
}
