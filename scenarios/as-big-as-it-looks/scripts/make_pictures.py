#!/usr/bin/env python3
"""As Big as It Looks: every Gemini picture this game uses, made once each (a picture that exists is never re-made).

    python3 scripts/make_pictures.py [name ...]     make the named pictures (all missing ones when none named)

A room prompt is scripts/prompts/_style.txt + <room>.txt + _end.txt (lane.txt, the anchor, stands alone: it was
drawn from text with Blackmarsh's cell attached for its 480x270 pixel size only, the Follow the Water recipe); a
sheet prompt stands alone. Every call goes through tools/advkit/imagegen.py with the game's cap (--budget), and
scripts/prompts/pictures.json lists each picture: its prompt, references in order, model, cost and use.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.path.normpath(os.path.join(SCN, '..', '..'))
BUDGET = '3.00'
MODEL = 'gemini-3.1-flash-image'
LANE = 'backgrounds/raw/lane.png'

PICTURES = [
    # name, out, prompt parts, refs, aspect, use
    ('lane', LANE, ['lane'], ['backgrounds/raw/ref_grid_480_blackmarsh.png'], '16:9',
     'the lane, the hub and the style anchor (Blackmarsh cell attached for its 480x270 pixel size only)'),
    ('village', 'backgrounds/raw/village.png', ['_style', 'village', '_end'], [LANE], '16:9', 'the mouse village under the hedge'),
    ('valley', 'backgrounds/raw/valley.png', ['_style', 'valley', '_end'], [LANE], '16:9', 'the far side: the valley from the hillside path'),
    ('doorstep', 'backgrounds/raw/doorstep.png', ['_style', 'doorstep', '_end'], [LANE], '16:9', "Mr. Little's doorstep"),
    ('dot_model', 'sprites/raw/dot_model.png', ['dot_model'], [LANE], '16:9', 'Dot front, side and back standing: idle frames and the identity reference'),
    ('dot_side_walk', 'sprites/raw/dot_side_walk.png', ['dot_side_walk'], ['sprites/raw/dot_model.png', 'sprites/raw/ref_pose_guide.png'], '21:9',
     'the side walk: near stride, pass, stride with the near arm forward, pass'),
    ('dot_front_back', 'sprites/raw/dot_front_back.png', ['dot_front_back'], ['sprites/raw/dot_model.png'], '21:9', 'walking toward and away'),
    ('dot_poses', 'sprites/raw/dot_poses.png', ['dot_poses'], ['sprites/raw/dot_model.png'], '1:1', 'her poses: pinch, kneel, whistle, row, wave, knock'),
    ('dot_poses2', 'sprites/raw/dot_poses2.png', ['dot_poses2'], ['sprites/raw/dot_model.png', 'sprites/raw/dot_poses.png'], '16:9',
     'her later poses: crawl (two frames), rowing the walnut boat, tumbling, flat on her back, running with arms up'),
    ('little', 'sprites/raw/little.png', ['little'], [LANE], '16:9', 'Mr. Little: walking toward us, standing, reaching up, holding the kite, peeking'),
    ('cast', 'sprites/raw/cast.png', ['cast'], [LANE], '16:9', 'Mrs. Quill, the sheep, the kite'),
    ('items', 'items/raw/items.png', ['items'], [LANE], '4:3', 'the inventory icons'),
    ('village_hedge_door', 'backgrounds/raw/village_hedge_door.png', ['village_hedge_door'],
     ['backgrounds/edit_masks/village_hedge_door_masked.png', 'backgrounds/raw/village.png'], '16:9',
     "the hedge's tunnel mouth on the village's left edge, where Dot crawls in from the lane (a masked edit: build_rooms.py "
     'takes only the masked game pixels)'),
]


def prompt_text(parts):
    return '\n\n'.join(open(os.path.join(HERE, 'prompts', f'{p}.txt')).read().strip() for p in parts) + '\n'


def main(names):
    log_path = os.path.join(HERE, 'prompts', 'pictures.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {
        'about': 'Every picture in this game, in the order it was made: the prompt files joined in order, the reference '
                 'pictures attached (in order), the model and aspect, the estimated cost and what it is for. '
                 'Re-make one by deleting it and running scripts/make_pictures.py <name>.',
        'total_usd_est': 0, 'pictures': []}
    for name, out, parts, refs, aspect, use in PICTURES:
        if names and name not in names:
            continue
        if os.path.exists(os.path.join(SCN, out)):
            continue
        missing = [r for r in refs if not os.path.exists(os.path.join(SCN, r))]
        if missing:
            print(f'{name}: waiting for {", ".join(missing)}'); continue
        full = os.path.join(SCN, 'scripts', 'prompts', f'_full_{name}.txt')
        open(full, 'w').write(prompt_text(parts))
        cmd = [sys.executable, os.path.join(ROOT, 'tools/advkit/imagegen.py'), 'make', '@' + full, os.path.join(SCN, out),
               '--aspect', aspect, '--model', MODEL, '--budget', BUDGET]
        for r in refs:
            cmd += ['--ref', os.path.join(SCN, r)]
        print('making', name, flush=True)
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout[-600:], r.stderr[-600:])
        os.remove(full)
        ok = os.path.exists(os.path.join(SCN, out))
        log['pictures'].append({'out': out if ok else f'(failed) {out}', 'prompt': [f'scripts/prompts/{p}.txt' for p in parts],
                                'refs': refs, 'model': MODEL, 'aspect': aspect, 'usd_est': 0.067 if ok else 0.0, 'use': use})
        log['total_usd_est'] = round(sum(p['usd_est'] for p in log['pictures']), 3)
        json.dump(log, open(log_path, 'w'), indent=1)
        open(log_path, 'a').write('\n')


if __name__ == '__main__':
    main(sys.argv[1:])
