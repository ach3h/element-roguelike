// Input (mvp_spec §2.3): every pointer (finger / mouse / pen) gets ONE role at down (JOYSTICK / ELEMENT_BTN / DRAW / PAUSE / UI / IGNORED)
// and keeps it until up/cancel. Single active draw pointer. Keyboard+mouse share InputState.
// v0.2.1 multi-touch: on touch devices fingers are tracked with native TouchEvents (touch.identifier, key 't<id>') and resynced
// against event.touches on every start/end/cancel so no finger can stick or get wiped by another finger's up/cancel.
// PointerEvents are used only for mouse / pen (and as a fallback for browsers without TouchEvent). Never both for the same finger.
import { inRect } from '../ui/layout.js';

export class Input {
  constructor(game, canvas) {
    this.g = game; this.cv = canvas; this.roles = new Map(); this.keys = new Set(); this.joy = null; this.drawPointerId = null;
    this.state = { moveVec: { x: 0, y: 0 } }; this.lockUntil = 0; this.trace = []; this.hover = null;
    const o = { passive: false };
    this.useTouchEvents = 'ontouchstart' in window; // touch -> TouchEvent path; PointerEvent touch is then ignored (no double handling)
    canvas.addEventListener('pointerdown', (e) => { if (this.skipPointer(e)) return; this.down(this.fromPointer(e), e); }, o);
    canvas.addEventListener('pointermove', (e) => { if (this.skipPointer(e)) return; const p = this.fromPointer(e); this.hover = p; this.move(p, e); }, o);
    canvas.addEventListener('pointerup', (e) => { if (this.skipPointer(e)) return; this.up(this.fromPointer(e), false, e); }, o);
    canvas.addEventListener('pointercancel', (e) => { if (this.skipPointer(e)) return; this.up(this.fromPointer(e), true, e); }, o);
    canvas.addEventListener('lostpointercapture', (e) => { if (!this.skipPointer(e) && e.pointerType !== 'touch') this.up(this.fromPointer(e), true, e); });
    canvas.addEventListener('touchstart', (e) => this.tStart(e), o);
    window.addEventListener('touchmove', (e) => this.tMove(e), o);
    window.addEventListener('touchend', (e) => this.tEnd(e, false), o);
    window.addEventListener('touchcancel', (e) => this.tEnd(e, true), o);
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (this.g.state === 'play' && !this.g.strokes.drawing) this.cycle(e.deltaY > 0 ? 1 : -1); }, o);
    addEventListener('keydown', (e) => this.keydown(e)); addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.clearAll('blur'));
    document.addEventListener('visibilitychange', () => { if (document.hidden) { this.clearAll('hidden'); if (this.g.state === 'play') this.g.pause(); } });
    // block page scroll / pinch-zoom / double-tap zoom / system gestures that could steal the 2nd finger (iOS Safari, WeChat, Android)
    const stop = (e) => { if (e.cancelable && !(e.target.closest && e.target.closest('.tuning'))) e.preventDefault(); };
    document.addEventListener('touchstart', stop, o); document.addEventListener('touchmove', stop, o);
    for (const n of ['gesturestart', 'gesturechange', 'gestureend']) document.addEventListener(n, (e) => e.preventDefault());
    document.addEventListener('dblclick', (e) => e.preventDefault());
  }
  // ---- source adapters -> normalized pointer {id,type,cx,cy,x,y,button,diam} ----
  skipPointer(e) { return e.pointerType === 'touch' && this.useTouchEvents; }
  fromPointer(e) { const q = this.pt(e); return { id: e.pointerId, type: e.pointerType, cx: e.clientX, cy: e.clientY, x: q.x, y: q.y, button: e.button, diam: e.pointerType === 'touch' ? (e.width || 0) : 0 }; }
  fromTouch(t) { const q = this.g.vp.logicalFromClient(t.clientX, t.clientY); return { id: 't' + t.identifier, type: 'touch', cx: t.clientX, cy: t.clientY, x: q.x, y: q.y, button: 0, diam: 2 * Math.max(t.radiusX || 0, t.radiusY || 0) }; }
  // release every touch role whose finger is no longer in e.touches (prevents stuck fingers after missed end/cancel)
  syncTouches(e) {
    const live = new Set(); for (const t of e.touches) live.add('t' + t.identifier);
    for (const [id, r] of [...this.roles]) if (r.type === 'touch' && !live.has(id)) this.up({ id, type: 'touch', x: r.x, y: r.y }, true, e, 'sync');
  }
  tStart(e) {
    if (e.cancelable) e.preventDefault(); this.syncTouches({ touches: [...e.touches].filter((t) => ![...e.changedTouches].some((c) => c.identifier === t.identifier)) });
    for (const t of e.changedTouches) this.down(this.fromTouch(t), e);
  }
  tMove(e) {
    if (e.cancelable && this.roles.size) e.preventDefault();
    for (const t of e.changedTouches) { const p = this.fromTouch(t); if (this.roles.has(p.id)) { this.hover = p; this.move(p, e); } }
  }
  tEnd(e, cancel) {
    if (e.cancelable && this.roles.size) e.preventDefault();
    for (const t of e.changedTouches) { const p = this.fromTouch(t); if (this.roles.has(p.id)) this.up(p, cancel, e); }
    this.syncTouches(e); // fingers still down stay untouched; any finger missing from e.touches is released
  }
  log(type, id, role) { this.trace.push({ t: +this.g.time.toFixed(3), type, id, role }); if (this.trace.length > 200) this.trace.shift(); }
  pt(e) { return this.g.vp.logicalFromClient(e.clientX, e.clientY); }
  capture(id, on) { if (typeof id !== 'number') return; try { on ? this.cv.setPointerCapture(id) : this.cv.releasePointerCapture(id); } catch { /* not captured / synthetic */ } }
  clearAll(why) {
    for (const [id, r] of this.roles) { if (r.role === 'DRAW') this.g.strokes.release(); this.capture(id, false); }
    this.roles.clear(); this.joy = null; this.drawPointerId = null; this.g.strokes.release(); this.log('clear', -1, why);
  }
  down(e, raw) {
    if (raw?.cancelable) raw.preventDefault(); const g = this.g, { x, y } = e, L = g.layout, dp = L.dp, t = g.cfg.tuning;
    if (this.roles.has(e.id)) this.up(e, true, raw, 'dup'); // stale role with the same id (missed up) -> drop it first
    this.capture(e.id, e.type !== 'touch');
    g.sfx?.unlock();
    const set = (role, extra = {}) => { this.roles.set(e.id, { role, sx: x, sy: y, x, y, type: e.type, ...extra }); this.log('down', e.id, role); };
    if (g.state !== 'play') { set('UI'); return; }
    if (performance.now() < this.lockUntil) { set('IGNORED'); return; }
    if (e.type === 'mouse' && e.button !== 0) { set('IGNORED'); return; }
    if (e.type === 'touch' && e.diam > t.palmRadiusDp * 2 * dp * g.vp.scale * 2.5) { set('IGNORED'); return; } // only gross palms (many phones report inflated contact sizes)
    if (inRect(L.pause, x, y, (L.pause.hit - 22) / 2)) { set('PAUSE'); return; }
    for (const b of L.buttons) if (inRect(b, x, y)) {
      if (this.drawPointerId != null) { set('IGNORED'); g.fx.buttonShake(b.el, 0.1); return; } // C6: no element switch mid-stroke
      g.player.setElement(b.el); set('ELEMENT_BTN', { el: b.el }); return;
    }
    if (y < L.topHudBottom) { set('IGNORED'); return; }
    const isMouse = e.type === 'mouse';
    if (!isMouse && !this.joy && inRect(L.joyZone, x, y)) { this.joy = { id: e.id, cx: x, cy: y, x, y }; set('JOYSTICK'); return; } // joystick busy -> a 2nd finger in the left zone just draws
    const eg = L.edgeGuard; const edge = !isMouse && (x < eg || y > L.H - eg || x > L.W - eg);
    if (inRect(L.elemCol, x, y) || edge) { set('IGNORED'); return; }
    if (this.drawPointerId != null) { set('IGNORED'); return; } // single stroke (C6)
    this.drawPointerId = e.id; set('DRAW_PENDING');
  }
  move(e, raw) {
    const r = this.roles.get(e.id); if (!r) return; if (raw?.cancelable) raw.preventDefault();
    const g = this.g, { x, y } = e, dp = g.layout.dp, t = g.cfg.tuning; r.x = x; r.y = y;
    if (r.role === 'JOYSTICK' && this.joy) { this.joy.x = x; this.joy.y = y; }
    else if (r.role === 'DRAW_PENDING') { if (Math.hypot(x - r.sx, y - r.sy) >= t.minStrokeStartDp * dp) { if (g.strokes.begin(g.player.element, x, y, e.id)) { r.role = 'DRAW'; this.log('promote', e.id, 'DRAW'); } else r.role = 'DRAW_DENIED'; } }
    else if (r.role === 'DRAW') { if (g.strokes.stroke && g.strokes.stroke.pointerId === e.id) g.strokes.move(x, y); }
    else if (r.role === 'ELEMENT_BTN') {
      if (this.drawPointerId == null && Math.hypot(x - r.sx, y - r.sy) >= t.btnDragOutDp * dp) { // button drag-out starts a stroke
        if (g.strokes.begin(r.el, x, y, e.id)) { this.drawPointerId = e.id; r.role = 'DRAW'; this.log('dragout', e.id, 'DRAW'); } else r.role = 'IGNORED';
      }
    }
  }
  up(e, cancel, raw, why) {
    const r = this.roles.get(e.id); if (!r) return; if (raw?.cancelable && raw.type !== 'lostpointercapture') raw.preventDefault(); const g = this.g; const { x, y } = e;
    if (r.role === 'UI') g.ui.tap(r.sx, r.sy, x, y);
    if (r.role === 'PAUSE' && inRect(g.layout.pause, x, y, (g.layout.pause.hit - 22) / 2) && !cancel) g.pause();
    if (r.role === 'JOYSTICK' || (this.joy && this.joy.id === e.id)) this.joy = null;
    if (r.role === 'DRAW' || r.role === 'DRAW_PENDING' || r.role === 'DRAW_DENIED') { if (r.role === 'DRAW') g.strokes.release(); }
    if (this.drawPointerId === e.id) this.drawPointerId = null;
    this.capture(e.id, false); this.roles.delete(e.id); this.log(why || (cancel ? 'cancel' : 'up'), e.id, r.role);
    if (cancel && this.drawPointerId == null) g.strokes.release();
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
