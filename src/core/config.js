// Data-driven config loader: every gameplay number lives in /data/*.json (mvp_spec §7.5/7.6).
const FILES = ['tuning', 'player', 'elements', 'reactions', 'enemies', 'waves', 'upgrades'];
// art assets owned by @魔法-美术 (single source of truth, never duplicated in /data)
const ART = { palette: 'assets/palettes/palette_32.json', matrices: 'assets/sprites/pixel_matrices.json', manifest: 'assets/sprites/manifest.json' };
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
