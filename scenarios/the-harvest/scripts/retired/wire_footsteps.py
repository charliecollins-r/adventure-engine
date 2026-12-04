"""Soft footsteps in the Gut: the maze's organic middle zone (zone 2 in vent_maze_v6_grid.json, grid rows 3-10, slimy
floor under green growth) gets the soft steps (audio/steps/soft_step_1..6.mp3, "Rug Doll Footsteps" by IENBA, CC0,
the same six steps Tilly and the Attic Door uses); the metal Outer Ducts, the Purge Core and the ship keep the metal
steps (character.footsteps). Writes walk_area.footsteps on those views.

Re-run after build_vent_maze_v6.py (it rewrites the maze views):
  cd scenarios/the-harvest && python3 scripts/wire_footsteps.py
"""
import json, re

s = json.load(open('scenario.json'))
grid = json.load(open('scripts/vent_maze_v6_grid.json'))
y0, y1 = grid['zones']['2']
SOFT = {'sounds': [f'audio/steps/soft_step_{i}.mp3' for i in range(1, 7)], 'volume': 0.5}
n = 0
for v in s['views']:
    wa = v.get('walk_area')
    if not wa or not v.get('map_xy') or not v['id'].startswith('act1_v6'):
        continue
    gy = 14 - v['map_xy'][1]
    if y0 <= gy <= y1:
        wa['footsteps'] = SOFT; n += 1
    elif wa.get('footsteps') == SOFT:
        del wa['footsteps']
out = json.dumps(s, indent=2, ensure_ascii=False)
out = re.sub(r'\[\n\s+(-?[\d.]+),\n\s+(-?[\d.]+)\n\s+\]', r'[\1, \2]', out)
open('scenario.json', 'w').write(out + '\n')
print(f'soft footsteps on {n} Gut views')
