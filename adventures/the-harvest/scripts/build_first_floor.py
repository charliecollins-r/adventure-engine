#!/usr/bin/env python3
"""Write The Harvest's first floor (Act 1 upstairs, with the opening) into adventure.json from scripts/first_floor/.

    cd adventures/the-harvest && python3 scripts/build_first_floor.py            # or: python3 scripts/make.py first_floor
    python3 scripts/build_first_floor.py --check                                # exit 1 if adventure.json differs from the declarations

scripts/first_floor/<room>.py declares each room's views and objects; opening.py the spacewalk, the panel, the abduction
cutscene, the tutorial and the wake-up; shared.py the first floor's items, the
grappling-line combination, its events (the atmosphere beats, the Curator sighting, the alarm escape), its two patrols
and the lab keypad. They are plain dicts built with tools/advkit's helpers (M, I, F, SF, ...), so every field is the
schema's (docs/ADVENTURE_SCHEMA.md).

Each declared entry replaces the entry with the same id where it already sits in adventure.json (a new one is added at
the end of its list), so the rest of the file never moves: the maze and the ending are build_maze.py's, and everything
else (the metadata it doesn't write, the drafts of later acts) is hand-owned. Run it first: make.py's `adventure` step runs it
before the maze, and `idempotence` proves the whole chain changes nothing on a second run.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import first_floor as FF             # noqa: E402  (its _kit puts tools/ on the path)
from advkit.adventure import dumps   # noqa: E402

PATH = os.path.join(SCN, 'adventure.json') if len(sys.argv) < 2 or sys.argv[1].startswith('--') else sys.argv[1]


def place(lst, entries, key='id'):
    """Put each entry where the entry with its key sits now; add new ones at the end. Returns (replaced, added)."""
    where = {e.get(key): i for i, e in enumerate(lst)}
    seen, rep, add = set(), 0, 0
    for e in entries:
        k = e[key]
        if k in seen:
            raise ValueError(f'{k} is declared twice in scripts/first_floor/')
        seen.add(k)
        if k in where:
            lst[where[k]] = e; rep += 1
        else:
            lst.append(e); add += 1
    return rep, add


def game(s):
    """The whole-game parts (first_floor/game.py) and the opening's (first_floor/opening.py): setting keys, sounds and
    cutscenes merged in place; character (the opening's eva sprite sets added), flags and phases replaced; retired
    keys removed."""
    G, O = FF.game, FF.opening
    st = s['setting']
    for k in G.RETIRED_SETTING + O.RETIRED_SETTING:
        st.pop(k, None)
    for k in G.RETIRED_TOP:
        s.pop(k, None)
    st.update(G.SETTING)
    st.update(O.SETTING)
    st.setdefault('sounds', {}).update(G.SOUNDS)
    st['sounds'].update(O.SOUNDS)
    st.setdefault('cutscenes', {}).update(G.CUTSCENES)
    st['cutscenes'].update(O.CUTSCENES)
    st['dev_skip'] = G.DEV_SKIP
    st['passwords'] = G.passwords()
    sets = {**G.CHARACTER['sprite_sets'], **O.SPRITE_SETS}
    # a sprite set nobody declares stays (none today); retired ones go
    others = {k: v for k, v in s.get('character', {}).get('sprite_sets', {}).items()
              if k not in sets and k not in getattr(G, 'RETIRED_SPRITE_SETS', ())}
    s['character'] = {**G.CHARACTER, 'sprite_sets': {**sets, **others}}
    s['flags'] = G.FLAGS
    s['phases'] = G.PHASES
    lint = s.setdefault('metadata', {}).setdefault('lint', {})
    lint['characters'] = G.LINT_CHARACTERS
    lint['stand_spot'] = G.STAND_SPOT
    lint['pose_fit'] = G.POSE_FIT
    lint['words_picture'] = G.WORDS_PICTURE
    lint['locale'] = G.LOCALE
    lint.pop('reactions', None)   # none needed: the lint reads the growth's glow flag (5675fc2)
    # the old "goblin_self" placeholder the hand-owned maze views still named (no such object exists)
    for v in s['views']:
        if (v.get('character') or {}).get('object_id') == 'goblin_self':
            del v['character']['object_id']
    return len(G.SETTING) + len(O.SETTING) + 3, 0


def build(s):
    report = {}
    # ids the first floor no longer declares (renamed or retired): removed, so no orphan stays behind
    gone = set(getattr(FF, 'RETIRED', ()))
    for key in ('views', 'objects', 'items', 'events', 'patrols', 'puzzle_widgets'):
        s[key] = [e for e in s.get(key, []) if e.get('id') not in gone]
    report['views'] = place(s['views'], FF.VIEWS)
    report['objects'] = place(s['objects'], FF.OBJECTS)
    report['items'] = place(s['items'], FF.ITEMS)
    report['combinations'] = place(s['combinations'], FF.COMBINATIONS, key='result')
    report['events'] = place(s['events'], FF.EVENTS)
    report['patrols'] = place(s['patrols'], FF.PATROLS)
    report['puzzle_widgets'] = place(s['puzzle_widgets'], FF.PUZZLE_WIDGETS)
    report['setting'] = game(s)
    # the card's numbers, counted from the file as built (the maze's views are the last build's: make.py's idempotence
    # run builds twice, so a maze change shows up there)
    s['metadata']['rooms'], s['metadata']['made_stats'], s['metadata']['made_note'] = FF.game.card_stats(s)
    s['metadata']['tagline'], s['metadata']['status_note'] = FF.game.TAGLINE, FF.game.STATUS_NOTE
    s['metadata'].update(FF.game.CARD)
    # every object a declared view lists must be declared (or be someone else's on purpose)
    declared = {o['id'] for o in FF.OBJECTS}
    have = {o['id'] for o in s['objects']}
    for v in FF.VIEWS:
        for oid in v.get('objects', []):
            if oid not in declared and oid not in have:
                raise ValueError(f'{v["id"]} lists {oid}, which nothing declares')
    return report


def main():
    with open(PATH, encoding='utf-8') as f:
        before = f.read()
    s = json.loads(before)
    report = build(s)
    after = dumps(s)
    if '--check' in sys.argv:
        # compared as data: the later steps write JSON from node, which spells 172.0 as 172
        if json.loads(after) != json.loads(before):
            print('adventure.json differs from scripts/first_floor/ (a hand edit, or the build was not run)')
            sys.exit(1)
        print('adventure.json matches scripts/first_floor/')
        return
    if after != before:
        with open(PATH, 'w', encoding='utf-8') as f:
            f.write(after)
    total = ', '.join(f'{k} {r}' + (f' (+{a} new)' if a else '') for k, (r, a) in report.items())
    print(f'first floor: {total}; adventure.json {"rewritten" if after != before else "unchanged"}')


if __name__ == '__main__':
    main()
