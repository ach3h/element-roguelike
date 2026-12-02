// Tiny WebAudio synth placeholder SFX (mvp_spec §1.3: synthesized placeholder audio). Silent until first user gesture.
export class Sfx {
  constructor() { this.ctx = null; this.muted = new URLSearchParams(location.search).has('mute'); this.last = {}; }
  unlock() { if (this.ctx || this.muted) return; try { const AC = window.AudioContext || window.webkitAudioContext; if (AC) { this.ctx = new AC(); this.master = this.ctx.createGain(); this.master.gain.value = 0.18; this.master.connect(this.ctx.destination); } } catch { this.ctx = null; } }
  tone(freq, dur, type = 'square', slide = 0, vol = 1, noise = false) {
    const c = this.ctx; if (!c) return; const t = c.currentTime; const g = c.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur); g.connect(this.master);
    if (noise) { const len = Math.floor(c.sampleRate * dur); const b = c.createBuffer(1, len, c.sampleRate); const d = b.getChannelData(0); for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1; const s = c.createBufferSource(); s.buffer = b; const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = freq; s.connect(f); f.connect(g); s.start(t); return; }
    const o = c.createOscillator(); o.type = type; o.frequency.setValueAtTime(freq, t); if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t + dur); o.connect(g); o.start(t); o.stop(t + dur);
  }
  play(name, arg) {
    if (!this.ctx) return; const now = performance.now(); if (now - (this.last[name] || 0) < 40) return; this.last[name] = now;
    switch (name) {
      case 'switch': this.tone([660, 520, 330][arg] || 500, 0.06, 'square', 120, 0.5); break;
      case 'draw_start': this.tone([440, 380, 220][arg] || 400, 0.05, 'triangle', 80, 0.5); break;
      case 'fizzle': this.tone(900, 0.12, 'square', -700, 0.4, true); break;
      case 'reaction': this.tone(520, 0.18, 'square', 400, 0.6); break;
      case 'cataclysm': this.tone(90, 0.6, 'sawtooth', -50, 1); this.tone(400, 0.5, 'square', 0, 0.6, true); break;
      case 'hurt': this.tone(200, 0.1, 'square', -120, 0.6); break;
      case 'xp': this.tone(1200, 0.04, 'square', 300, 0.25); break;
      case 'level': this.tone(523, 0.1, 'square', 0, 0.5); setTimeout(() => this.tone(784, 0.15, 'square', 0, 0.5), 90); break;
      case 'wall': this.tone(160, 0.08, 'square', -60, 0.4, true); break;
      case 'charge': this.tone(140, 0.2, 'sawtooth', 80, 0.4); break;
      case 'pick': this.tone(880, 0.08, 'square', 200, 0.5); break;
      default: break;
    }
  }
}
