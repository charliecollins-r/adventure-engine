#!/usr/bin/env python3
"""Write walkthrough.md from the playthrough route (route.json), in the order a person plays it, day by day.

    python3 scenarios/isolation/scripts/playthrough/walkthrough.py [log.md]

With a play.cjs log (log.md from `node .../play.cjs <dir>`), each step also quotes the first line it printed, so the
walkthrough reads like the game. The route is the source of truth: play.cjs proves it wins with 0 errors.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.join(HERE, '..', '..')
route = json.load(open(os.path.join(HERE, 'route.json')))
s = json.load(open(os.path.join(SCN, 'scenario.json')))
obj = {o['id']: o.get('name', o['id']) for o in s['objects']}
item = {i['id']: i.get('name', i['id']) for i in s['items']}
# people (drawn in the person colour) take no "the": "Talk to Shoes", not "Talk to the Shoes"
person = next((o.get('visual', {}).get('color') for o in s['objects'] if o['id'] == 'ruiz'), None)
people = {o['id'] for o in s['objects'] if person and o.get('visual', {}).get('color') == person}
the = lambda oid: '' if oid in people else 'the '
VERB = {'look': 'Look at', 'hand': 'Use your hand on', 'talk': 'Talk to', 'move': 'Walk to'}

said = {}
if len(sys.argv) > 1:   # step number -> first line it printed
    cur = None
    for line in open(sys.argv[1]):
        m = re.match(r'\*\*(\d+)\. ', line)
        if m:
            cur = int(m.group(1))
        elif cur and line.startswith('> ') and cur not in said and not line.startswith('> *') and not line[2:].lstrip().startswith('- ') and 'ROUTE ERROR' not in line:
            said[cur] = line[2:].strip()

def step_text(st):
    if st['do'] == 'interact':
        if st['verb'] == 'use_item':
            return f"Use the **{item.get(st['item'], st['item'])}** on {the(st['obj'])}**{obj.get(st['obj'], st['obj'])}**."
        return f"{VERB.get(st['verb'], st['verb'])} {the(st['obj'])}**{obj.get(st['obj'], st['obj'])}**."
    if st['do'] == 'choose':
        return f"Say: *\"{st['label']}\"*"
    if st['do'] == 'combine':
        return f"Combine the **{item.get(st['a'], st['a'])}** with the **{item.get(st['b'], st['b'])}**."
    if st['do'] == 'examine':
        return f"Look at the **{item.get(st['item'], st['item'])}** in your items."
    if st['do'] in ('wait_cycle', 'waitcycle'):
        return f"Wait until the camera turns to the wall."
    return ''

out = ['# Isolation: walkthrough', '',
       'Spoilers: the whole escape, in the order a person might play it (about four days). '
       'Generated from `scripts/playthrough/route.json` by `scripts/playthrough/walkthrough.py`; '
       '`play.cjs` plays the same route through the real game and wins with no errors. '
       'Hints in the game (the **?** button) give the same steps one at a time.', '']
n = 0
for st in route:
    n += 1
    if st['do'] == 'note':
        out += ['', f"## {st['text']}", '']
        continue
    t = step_text(st)
    if not t:
        continue
    line = said.get(n)
    if line and len(line) > 160:
        line = line[:157].rsplit(' ', 1)[0] + '…'
    out.append(f"- {t}" + (f" *{line}*" if line else ''))
open(os.path.join(SCN, 'walkthrough.md'), 'w').write('\n'.join(out).replace('\n\n\n', '\n\n') + '\n')
print('wrote walkthrough.md,', sum(1 for x in route if x['do'] != 'note'), 'steps')
