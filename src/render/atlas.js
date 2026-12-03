// v3.1 true-pixel asset loader (art pack: sprites_v3 / sprites_pxl / vfx_pixelbolt / runtime bakes).
// Preloads every atlas JSON + PNG listed in data/art.json before the game starts; any non-200 or decode error is fatal
// (console.error + throw) so a missing file can never silently fall back. Frames are cut 1:1 into their own canvases
// (NEAREST, no scaling); bottom-centre pivot from the TexturePacker JSON is kept on each frame (ax, ay).
// Hit-flash (white silhouette) and horizontal flips are built lazily from the original pixels (palette-exact).

const canvasOf = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.imageSmoothingEnabled = false; return c; };

export class Atlas {
  constructor(cfg) { this.cfg = cfg; this.frames = new Map(); this.anims = new Map(); this.images = new Map(); this.requests = []; this.flipCache = new Map(); this.flashCache = new Map(); }
  async fetchJson(url) {
    const r = await fetch(url, { cache: 'no-cache' }); this.requests.push({ url, status: r.status });
    if (!r.ok) { const m = `[atlas] ${url} HTTP ${r.status}`; console.error(m); throw new Error(m); }
    return r.json();
  }
  loadImage(url) {
    return new Promise((res, rej) => {
      const img = new Image();
      img.onload = () => { this.requests.push({ url, status: 200, w: img.width, h: img.height }); res(img); };
      img.onerror = () => { const m = `[atlas] image failed ${url}`; console.error(m); rej(new Error(m)); };
      img.src = url;
    });
  }
  async load() {
    const A = this.cfg.art; const jobs = [];
    for (const [name, d] of Object.entries(A.atlases)) jobs.push((async () => {
      const [json, img] = await Promise.all([this.fetchJson(d.json), this.loadImage(d.image)]);
      this.images.set(name, img);
      for (const [fname, f] of Object.entries(json.frames)) {
        const r = f.frame; const c = canvasOf(r.w, r.h); c.getContext('2d').drawImage(img, r.x, r.y, r.w, r.h, 0, 0, r.w, r.h);
        const pv = f.pivot || (d.pivot === 'bottom' ? { x: 0.5, y: 1 } : { x: 0.5, y: 0.5 });
        c.ax = Math.round(r.w * pv.x); c.ay = Math.round(r.h * pv.y); c.dur = f.duration || 100; c.points = f.points || null; c.key = `${name}/${fname}`;
        this.frames.set(`${name}/${fname}`, c);
      }
      if (json.animations) for (const [an, a] of Object.entries(json.animations)) {
        const fr = a.frames.map((n) => this.frames.get(`${name}/${n}`));
        let t = 0; const at = fr.map((c) => (t += c.dur) - c.dur);
        this.anims.set(`${name}/${an}`, { frames: fr, loop: !!a.loop, total: t, at });
      }
    })());
    for (const [name, url] of Object.entries(A.images)) jobs.push((async () => {
      const img = await this.loadImage(url); const c = canvasOf(img.width, img.height); c.getContext('2d').drawImage(img, 0, 0);
      c.ax = Math.round(img.width / 2); c.ay = img.height; c.key = `img/${name}`; this.frames.set(`img/${name}`, c);
    })());
    await Promise.all(jobs);
    this.checkPalette();
    return this;
  }
  // QC: every opaque pixel of every frame must be an ER-64 colour with alpha 255 (no soft edges / mixels)
  checkPalette() {
    const pal = new Set(Object.values(this.cfg.er64).map((h) => parseInt(h.slice(1), 16)));
    let bad = 0, semi = 0, total = 0; const offenders = new Set();
    for (const [k, c] of this.frames) {
      if (k === 'img/arena') continue; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      for (let i = 0; i < d.length; i += 4) { if (!d[i + 3]) continue; total++; if (d[i + 3] !== 255) semi++; const v = (d[i] << 16) | (d[i + 1] << 8) | d[i + 2]; if (!pal.has(v)) { bad++; if (offenders.size < 6) offenders.add(k.split('/')[0]); } }
    }
    this.qc = { frames: this.frames.size, opaquePixels: total, offPalette: bad, semiAlpha: semi, offenders: [...offenders] };
  }
  get(key) { const c = this.frames.get(key); if (!c) throw new Error(`[atlas] missing frame ${key}`); return c; }
  has(key) { return this.frames.has(key); }
  anim(key) { const a = this.anims.get(key); if (!a) throw new Error(`[atlas] missing anim ${key}`); return a; }
  // frame of an animation at time t (seconds); loop or clamp
  at(key, t) {
    const a = this.anim(key); let ms = t * 1000; if (a.loop) ms = ((ms % a.total) + a.total) % a.total; else if (ms >= a.total) return null;
    let i = a.frames.length - 1; while (i > 0 && a.at[i] > ms) i--; return a.frames[i];
  }
  flipped(c) {
    let f = this.flipCache.get(c.key); if (f) return f;
    f = canvasOf(c.width, c.height); const x = f.getContext('2d'); x.translate(c.width, 0); x.scale(-1, 1); x.drawImage(c, 0, 0);
    f.ax = c.width - c.ax; f.ay = c.ay; f.key = c.key + '#flip'; this.flipCache.set(c.key, f); return f;
  }
  flash(c) { // white silhouette, ER-64 'W'
    let f = this.flashCache.get(c.key); if (f) return f;
    f = canvasOf(c.width, c.height); const x = f.getContext('2d'); x.drawImage(c, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = '#ffffff'; x.fillRect(0, 0, c.width, c.height);
    f.ax = c.ax; f.ay = c.ay; f.key = c.key + '#flash'; this.flashCache.set(c.key, f); return f;
  }
}
