#!/usr/bin/env python3
"""Write The Harvest's vent maze and ending (scripts/maze/, REVAMP.md) into adventure.json, after the first floor.

    cd adventures/the-harvest && python3 scripts/build_maze.py                 # or: python3 scripts/make.py maze
    python3 scripts/build_maze.py --check                                     # exit 1 if adventure.json differs from scripts/maze/
    python3 scripts/build_maze.py --out adventure.outer.json                   # write a copy next to adventure.json (a zone
                                                                              # owner's test build; never commit the copy)

It removes what the v6 maze owned (every act1_v6_* view, the seven maze-era rooms, v6_* objects, events, patrols,
cycles, pursuers, its meters, items and player actions) and every object only those views listed, then places each
entry scripts/maze/ declares where an entry with its id sits (new ones at the end), merges the maze's sounds into
setting.sounds, sets setting.actions, and counts setting.max_score (every add_score id once, bonus points left out).
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import maze as MZ                    # noqa: E402
from advkit.adventure import dumps   # noqa: E402  (maze/_kit put tools/ on the path)
from build_first_floor import place  # noqa: E402

PATH = os.path.join(SCN, 'adventure.json')


def old_view(vid):
    return vid.startswith(MZ.OLD_VIEW_PREFIXES) or vid in MZ.OLD_VIEWS


def scores(x, out):
    if isinstance(x, dict):
        if x.get('type') == 'add_score' and x.get('id') and not x.get('bonus'):
            out[x['id']] = max(out.get(x['id'], 0), x.get('points', 0))
        for v in x.values():
            scores(v, out)
    elif isinstance(x, list):
        for v in x:
            scores(v, out)
    return out


def build(s):
    declared_views = {v['id'] for v in MZ.VIEWS}
    gone_views = [v for v in s['views'] if old_view(v['id'])]
    keep_views = [v for v in s['views'] if not old_view(v['id'])]
    still_listed = {o for v in keep_views for o in v.get('objects', [])}
    orphan = {o for v in gone_views for o in v.get('objects', [])} - still_listed
    mine = {o['id'] for o in MZ.OBJECTS}
    # the old views go, except where a new one of the same id takes its place (place() below keeps its spot)
    s['views'] = [v for v in s['views'] if not old_view(v['id']) or v['id'] in declared_views]
    s['objects'] = [o for o in s['objects'] if not (o['id'] in orphan and o['id'] not in mine) and not o['id'].startswith(MZ.OLD_ID_PREFIXES)]
    for key in ('events', 'patrols', 'cycles', 'pursuers'):
        s[key] = [e for e in s.get(key, []) if not e['id'].startswith(MZ.OLD_ID_PREFIXES)]
    s['meters'] = [m for m in s.get('meters', []) if m['id'] not in MZ.OLD_METERS]
    s['items'] = [i for i in s['items'] if i['id'] not in MZ.OLD_ITEMS]
    rep = {}
    rep['views'] = place(s['views'], MZ.VIEWS)
    rep['objects'] = place(s['objects'], MZ.OBJECTS)
    rep['items'] = place(s['items'], MZ.ITEMS)
    rep['combinations'] = place(s['combinations'], MZ.COMBINATIONS, key='result')
    for key, decl in (('events', MZ.EVENTS), ('patrols', MZ.PATROLS), ('cycles', MZ.CYCLES), ('meters', MZ.METERS),
                      ('pursuers', MZ.PURSUERS), ('puzzle_widgets', MZ.PUZZLE_WIDGETS)):
        s.setdefault(key, [])
        rep[key] = place(s[key], decl)
    st = s['setting']
    st.setdefault('sounds', {}).update(MZ.SOUNDS)
    st['actions'] = MZ.ACTIONS
    st['max_score'] = sum(scores(s, {}).values())
    # every object a maze view lists must be declared somewhere
    have = {o['id'] for o in s['objects']}
    for v in MZ.VIEWS:
        for oid in v.get('objects', []):
            if oid not in have:
                raise ValueError(f'{v["id"]} lists {oid}, which nothing declares')
    return rep, len(gone_views) - len(declared_views & {v["id"] for v in gone_views}), len(orphan - mine)


def main():
    args = sys.argv[1:]
    out = PATH
    if '--out' in args:
        out = os.path.join(SCN, os.path.basename(args[args.index('--out') + 1]))
    with open(PATH, encoding='utf-8') as f:
        before = f.read()
    s = json.loads(before)
    rep, views_gone, objs_gone = build(s)
    after = dumps(s)
    if '--check' in args:
        if json.loads(after) != json.loads(before):
            print('adventure.json differs from scripts/maze/ (a hand edit, or the build was not run)')
            sys.exit(1)
        print('adventure.json matches scripts/maze/')
        return
    if out != PATH or after != before:
        with open(out, 'w', encoding='utf-8') as f:
            f.write(after)
    total = ', '.join(f'{k} {r}' + (f' (+{a} new)' if a else '') for k, (r, a) in rep.items())
    print(f'maze: {total}; removed {views_gone} old views and {objs_gone} old objects; max_score {s["setting"]["max_score"]}; '
          f'wrote {os.path.relpath(out, SCN)}')


if __name__ == '__main__':
    main()
