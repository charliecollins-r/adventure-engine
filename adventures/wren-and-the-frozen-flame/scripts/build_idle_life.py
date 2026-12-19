#!/usr/bin/env python3
"""Wren and the Frozen Flame: the small things that move in the three rooms, drawn by code on the game's grid.

    den        cinder_smoke   frost breath curling off the cold dragon's nose (advkit.sprites.steam, pale blue)
               den_dust       dust turning in the shaft of light from the roof window (motes)
               hoard_frost    frost glinting on the frozen hoard (motes, white, tight orbits)
    workshop   firefly_glow   the jar of fireflies on the table breathing (glow, yellow)
               loose_firefly  one firefly that got out, circling over the almanac (orbit)
    warmhouse  spring_steam   steam off the hot spring (steam)
               hive_bee       a bee circling the hive (orbit)

Boxes are in game pixels of backgrounds/source/<room>_low.png (build_rooms.py), read off the paintings, so one sheet
pixel is one game pixel at scale 2.0. Writes sprites/idle/*.png and scripts/idle_life.json ({id: {sprite,
position}}), which apply_art.py lays on the objects of the same id.

    python3 adventures/wren-and-the-frozen-flame/scripts/build_idle_life.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import sprites as S

SIZE = (480, 270)
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}


def save(key, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = S.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel, pass_through=True)
    out[key] = {'sprite': spr, 'position': {'x': pos[0], 'y': pos[1]}}
    print(f'  {key}: {spr["frame_width"]}x{spr["frame_height"]} x {spr["columns"]} at {pos}')


def size(box):
    return box[2] - box[0], box[3] - box[1]


# den: Cinder's nose is at about (184, 190) while she lies cold in the nest (build_sprites.py places her)
B = (172, 160, 200, 194)
save('cinder_smoke', S.steam(size(B), [(12, 0.0), (16, 0.5)], frames=12, colour=(214, 232, 255), alpha=150,
                             bottom=4, top=6, radius=(1, 3), sway=3), B, 5)
B = (56, 22, 134, 112)
save('den_dust', S.motes(size(B), count=9, frames=16, colour=(255, 240, 200), alpha=170, seed=3, orbit=(4, 3)), B, 4)
B = (190, 192, 244, 214)
save('hoard_frost', S.motes(size(B), count=6, frames=12, colour=(240, 250, 255), alpha=230, seed=5, orbit=(1, 1)),
     B, 5)
# workshop: the firefly jar stands on the table at about x 363-380, y 135-157
B = (356, 128, 388, 162)
save('firefly_glow', S.glow(size(B), frames=12, colour=(255, 236, 120), centre=(0.5, 0.55), spread=(0.5, 0.5),
                            base=30, swing=50), B, 6)
B = (104, 104, 156, 140)
save('loose_firefly', S.orbit(size(B), centre=(26, 18), radius=(20, 12), frames=12, body=(255, 240, 120),
                              wing=(190, 170, 80)), B, 8)
# warm house: the pool's water at about x 75-210, y 205-245; the hive's entrance at about (183, 178)
B = (78, 170, 214, 222)
save('spring_steam', S.steam(size(B), [(24, 0.0), (62, 0.33), (100, 0.66), (118, 0.15)], frames=12,
                             colour=(236, 246, 255), alpha=130, bottom=6, top=8, radius=(3, 5), sway=4), B, 6)
B = (146, 146, 222, 196)
save('hive_bee', S.orbit(size(B), centre=(38, 28), radius=(30, 14), frames=12, body=(40, 32, 16),
                         wing=(250, 214, 80)), B, 9)

with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print('wrote scripts/idle_life.json')
