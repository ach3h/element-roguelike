// Data-driven config loader: every gameplay number lives in /data/*.json (mvp_spec §7.5/7.6).
const FILES = ['tuning', 'player', 'elements', 'reactions', 'enemies', 'waves', 'upgrades', 'pillars', 'arena', 'art'];
// art assets owned by @魔法-美术 (single source of truth, never duplicated in /data)
// legacyPalette: v1 key names (UI code) -> remapped onto ER-64 at load; matrices: bitmap fonts + card icons only
const ART = { legacyPalette: 'assets/palettes/palette_32.json', matrices: 'assets/sprites/pixel_matrices.json' };
const LS_KEY = 'element-roguelike.tuning.override';

export async function loadConfig(base = './data/') {
  const out = {};
  await Promise.all(FILES.map(async (f) => {
    const r = await fetch(`${base}${f}.json`, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`config ${f}.json HTTP ${r.status}`);
    out[f] = await r.json();
  }));
  await Promise.all(Object.entries(ART).map(async ([k, path]) => {
    const r = await fetch(path, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`art ${path} HTTP ${r.status}`);
    out[k] = await r.json();
  }));
  { const r = await fetch(out.art.palette, { cache: 'no-cache' }); if (!r.ok) throw new Error(`art ${out.art.palette} HTTP ${r.status}`); out.er64 = await r.json(); }
  out.palette = buildPalette(out.er64, out.legacyPalette);
  out.tuningDefaults = JSON.parse(JSON.stringify(out.tuning));
  try {
    const ov = JSON.parse(localStorage.getItem(LS_KEY) || 'null');
    if (ov && typeof ov === 'object') Object.assign(out.tuning, ov);
  } catch { /* ignore broken override */ }
  out.reactionById = Object.fromEntries(out.reactions.map((r) => [r.id, r]));
  return out;
}

export function saveTuningOverride(tuning, defaults) {
  const diff = {};
  for (const k of Object.keys(tuning)) if (JSON.stringify(tuning[k]) !== JSON.stringify(defaults[k])) diff[k] = tuning[k];
  localStorage.setItem(LS_KEY, JSON.stringify(diff));
}
export function clearTuningOverride() { localStorage.removeItem(LS_KEY); }

// v0.2.0: ER-64 is the only on-screen palette. Legacy v1 keys (outline, g0..g3, fire0..3, ...) used by the UI code are
// re-pointed to their nearest ER-64 colour; ER-64 keys are exposed as '@k', '@1', '@c', '@OL', ...
export function buildPalette(er64, legacy) {
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const ent = Object.entries(er64); const out = []; let idx = 0;
  const near = (hex) => { const a = rgb(hex); let best = null, bd = 1e9; for (const [, h] of ent) { const b = rgb(h); const d = (a[0] - b[0]) ** 2 * 2 + (a[1] - b[1]) ** 2 * 4 + (a[2] - b[2]) ** 2 * 3; if (d < bd) { bd = d; best = h; } } return best; };
  for (const p of legacy) out.push({ index: idx++, key: p.key, hex: near(p.hex) });
  for (const [k, h] of ent) out.push({ index: idx++, key: '@' + k, hex: h });
  return out;
}
