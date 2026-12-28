#!/usr/bin/env python3
"""Every picture of the game, made through the Gemini API (tools/advkit/imagegen.py) from scripts/prompts/<id>.txt.

    python3 scripts/make_pictures.py            # what is made and what is left
    python3 scripts/make_pictures.py green      # make that one (only if its raw file doesn't exist: every call is billed)

One at a time, each looked at before the next. The cap is scripts/caps.json's pictures_usd. A picture that is wrong gets
a rewritten prompt and its old raw is moved to raw/source/ first. Writes <folder>/raw/<id>.png and imagegen's log.
"""

import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from advkit import imagegen

P, F = 'gemini-3.1-flash-image', 'gemini-2.5-flash-image'
A, J = 'backgrounds/raw/green.png', 'sprites/raw/jory_model.png'
B = 'backgrounds/raw/'
S = 'sprites/raw/'
PICTURES = {  # id: (output, [references in order], model, aspect)
    'green_v1': (
        B + 'source/green_v1.png',
        ['backgrounds/raw/pixel_size_ref.png'],
        P,
        '16:9',
    ),  # the anchor from text: set the grid and the look
    'green': (
        B + 'source/green_v3.png',
        ['backgrounds/raw/pixel_size_ref.png', B + 'ref_green_layout.png'],
        P,
        '16:9',
    ),  # from text and a block-out: the scale
    'green_grass': (A, [B + 'source/green_v3.png'], P, '16:9'),  # its grass finished: the anchor
    **{r: (f'{B}{r}.png', [A, f'{B}ref_{r}_layout.png'], P, '16:9') for r in ('tower', 'loft', 'cross', 'garden')},
    'church': (f'{B}source/church_v1.png', [A, f'{B}ref_church_layout.png'], P, '16:9'),
    'church_finish': (f'{B}church.png', [f'{B}source/church_v1.png'], P, '16:9'),
    'bridge': (f'{B}source/bridge_v2.png', [A, f'{B}ref_bridge_layout.png'], P, '16:9'),
    'bridge_finish': (f'{B}bridge.png', [f'{B}source/bridge_v2.png'], P, '16:9'),
    'parlour': (f'{B}source/parlour_v1.png', [A, f'{B}ref_parlour_layout.png'], P, '16:9'),
    'parlour_finish': (f'{B}parlour.png', [f'{B}source/parlour_v1.png'], P, '16:9'),
    'intro_kingdom': (f'{B}intro_kingdom.png', [A], P, '16:9'),
    'win_card': (f'{B}win_card.png', [A], P, '16:9'),
    'garden_open': (f'{B}garden_open.png', [f'{B}garden.png'], P, '16:9'),
    'jory_model': (J, [A], P, '16:9'),
    'jory_walk': (f'{S}jory_walk.png', [J, f'{S}ref_pose_guide.png'], P, '21:9'),
    'jory_walk_b': (f'{S}jory_walk_b.png', [f'{S}jory_walk.png'], P, '21:9'),
    'jory_front_back': (f'{S}jory_front_back.png', [J], P, '21:9'),
    **{k: (f'{S}{k}.png', [J], P, '1:1') for k in ('jory_poses_a', 'jory_poses_b', 'jory_poses_c', 'jory_deaths_a')},
    'jory_deaths_b': (f'{S}jory_deaths_b.png', [J], P, '16:9'),
    'troll_arm': (f'{S}troll_arm.png', [f'{S}troll.png'], P, '1:1'),
    **{k: (f'{S}{k}.png', [A], P, '16:9') for k in ('witch', 'troll', 'wolf', 'folk_a', 'folk_b', 'wonders')},
    'animals': (f'{S}animals.png', [A], P, '4:3'),
    'portraits': (f'{S}portraits.png', [A], P, '16:9'),
    # round 1's fixes
    'tick_b': (f'{S}tick_b.png', [f'{S}wonders.png'], P, '16:9'),
    'portraits_b': (f'{S}portraits_b.png', [f'{S}portraits.png'], P, '16:9'),
    'folk_c': (f'{S}folk_c.png', [f'{S}folk_b.png', f'{S}folk_a.png'], P, '16:9'),
    'witch_b': (f'{S}witch_b.png', [f'{S}witch.png'], P, '16:9'),
    'troll_b': (f'{S}source/troll_b.png', [f'{S}troll.png'], P, '16:9'),
    **{
        f'{r}_ground': (f'{B}{r}_ground.png', [f'{B}{r}.png'], P, '16:9') for r in ('garden', 'cross', 'bridge')
    },  # only the ground is taken (build_rooms.py)
    'loft_beam': (f'{B}loft_beam.png', [f'{B}loft.png'], P, '16:9'),  # only where the beam was is taken (build_props.py)
    'church_clean': (f'{B}church_clean.png', [f'{B}church.png'], P, '16:9'),  # only the stone is taken (build_props.py)
    'green_dusk': (f'{B}green_dusk.png', [A], P, '16:9'),
    'stopped_fair': (f'{B}source/stopped_fair_v1.png', [A, f'{S}folk_a.png'], P, '16:9'),  # the card's cover, and a shot for the opening
    'stopped_fair_join': (f'{B}source/stopped_fair_v2.png', [f'{B}source/stopped_fair_v1.png'], P, '16:9'),
    'window_knitting': ('closeups/raw/window_knitting.png', [f'{B}parlour.png', f'{S}witch.png'], P, '16:9'),
    'window_empty': ('closeups/raw/window_empty.png', ['closeups/raw/window_knitting.png'], P, '16:9'),
    'troll_c': (
        f'{S}troll_c.png',
        [f'{S}ref_troll_mirrored.png'],
        P,
        '16:9',
    ),  # drawn mirrored (the arm he gives is the one on that side), read back mirrored
    'jory_poses_e': (f'{S}jory_poses_e.png', [J], P, '1:1'),
    'jory_poses_f': (f'{S}jory_poses_f.png', [J], P, '1:1'),
    'jory_poses_g': (f'{S}jory_poses_g.png', [J], P, '1:1'),
    'witch_c': (f'{S}witch_c.png', [f'{S}witch.png'], P, '16:9'),
    'jory_poses_d': (f'{S}jory_poses_d.png', [J], P, '1:1'),
    'items': ('items/raw/items.png', [A], P, '4:3'),
    # round 2's fixes
    'tick_c': (f'{S}tick_c.png', [f'{S}wonders.png'], P, '16:9'),
    **{k: (f'{S}{k}.png', [J], P, '1:1') for k in ('jory_poses_h', 'jory_poses_i')},
    'folk_d': (f'{S}folk_d.png', [f'{S}folk_b.png', f'{S}folk_c.png', f'{S}folk_a.png'], P, '16:9'),
    'portraits_c': (f'{S}portraits_c.png', [f'{S}portraits.png', f'{B}win_card.png'], P, '16:9'),
    'troll_d': (f'{S}troll_d.png', [f'{S}troll_c.png'], P, '16:9'),
    # round 3's fixes
    'pan_face': (
        f'{B}source/pan_face_v1.png',
        [f'{B}garden.png', f'{S}ref_appalled.png', J],
        P,
        '16:9',
    ),  # the climax: what she sees in his pan
    # round 4's fixes
    'birds_b': (f'{S}birds_b.png', [f'{S}animals.png'], P, '4:3'),  # Glint on the wing; Honoria about the fair
    'stopped_fair_clean': (
        f'{B}stopped_fair.png',
        [f'{B}source/stopped_fair_built.png'],
        P,
        '16:9',
    ),  # the balls and the hands are put in by build_rooms.py
    'window_after': ('closeups/raw/window_after.png', ['closeups/raw/window_empty.png'], P, '16:9'),  # the cat over, the dome empty
    # round 6's fixes
    'window_clean': ('closeups/raw/window_clean.png', ['closeups/raw/window_empty.png'], P, '16:9'),  # no smears, and the boards nailed up
    'window_clean_her': ('closeups/raw/window_clean_her.png', ['closeups/raw/window_knitting.png'], P, '16:9'),
    'church_glass': ('closeups/raw/church_glass.png', [f'{B}church.png'], P, '16:9'),  # the saint, and the better donkey
    'wolf_walk': (f'{S}wolf_walk.png', [f'{S}ref_wolf_napkin.png'], P, '16:9'),  # his after-dinner stroll, on real legs
    'troll_lean': (f'{S}troll_lean.png', [f'{S}troll.png'], P, '16:9'),  # down to the pliers, instead of along to them
    'jory_poses_j': (f'{S}jory_poses_j.png', [J], P, '16:9'),  # up on a stool, down off it, over a woodpile
    'cuckoo_flight': (f'{S}cuckoo_flight.png', [f'{S}ref_cuckoo.png'], P, '16:9'),  # round 9: in her shawl and needles at last, flying and perched
    'pan_face_b': (f'{B}pan_face.png', [f'{B}garden.png', f'{B}source/pan_face_v1.png', J], P, '16:9'),
}
if __name__ == '__main__':
    os.chdir(SCN)
    cap = json.load(open('scripts/caps.json'))['pictures_usd']
    if len(sys.argv) < 2:
        for k, v in PICTURES.items():
            print(('made  ' if os.path.exists(v[0]) else 'to do ') + k)
    for k in sys.argv[1:]:
        if k not in PICTURES:
            sys.exit(f'no picture {k!r}; run it with no name for the list')
        out, refs, model, aspect = PICTURES[k]
        if os.path.exists(out):
            print(f'{k}: already made ({out})')
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        imagegen.generate(open(f'scripts/prompts/{k}.txt', encoding='utf-8').read(), out, refs=refs, aspect=aspect, model=model, budget=cap)
    print('spent: $%.3f of $%.2f' % (imagegen.spent(SCN)[0], cap))
