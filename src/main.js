import { loadConfig } from './core/config.js';
import { Game } from './game/game.js';
import { installHooks } from './debug/hooks.js';

async function boot() {
  const cfg = await loadConfig('./data/');
  const canvas = document.getElementById('game');
  const game = new Game(cfg, canvas, document.getElementById('stage'), document.getElementById('ui'));
  installHooks(game);
  await game.init();
  try { screen.orientation?.lock?.('landscape')?.catch?.(() => {}); } catch { /* not supported on desktop */ }
}
boot();
