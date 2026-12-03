"""ER-64 = ER-48 + 16 v3 colours (outline, presentation board, cloak / gold / ivory / obsidian ramps, glow tip)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "palettes"))
from palette_v2 import PAL as PAL48
EXTRA = {
 "OL": "#141019",                       # v3 pure dark outline
 "BG": "#5a5860", "BGS": "#403e46",     # neutral presentation board + its cast-shadow ellipse
 "c1": "#2c1a35", "c2": "#45264d", "c3": "#6a3a68", "c4": "#94597f",   # plum cloak ramp (u -> c4)
 "g1": "#5c3a1e", "g2": "#a8701e", "g3": "#e0a83a",                    # gold ramp (g1 -> e -> w)
 "iv": "#d8d2c4",                                                      # ivory mid (R S iv w W)
 "o1": "#2f2433", "o2": "#463a4c", "o3": "#6b6070", "o4": "#8f8597",  # obsidian / black-stone ramp (u -> o4)
 "pk": "#ffc2e8",                                                      # magenta glow tip
}
PAL64 = dict(PAL48); PAL64.update(EXTRA)
RGB64 = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL64.items()}
assert len(set(PAL64.values())) == 64, len(set(PAL64.values()))
