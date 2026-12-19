#!/usr/bin/env python3
"""Write an adventure's walkthrough.md from its playthrough route (route.json), in the order a person plays it.

    python3 tools/playthrough/walkthrough.py <adventure-id> [log.md] [options]

      --route FILE        the route (default adventures/<id>/scripts/playthrough/route.json)
      --out FILE          where to write (default adventures/<id>/walkthrough.md; - for stdout)
      --intro TEXT        the paragraph under the title (default: a generic spoiler note)
      --people-like ID    objects drawn in the same visual.color as this one are people: "Talk to Ruiz", not "the Ruiz"
      --wait-text TEXT    how a waitcycle step reads (default "Wait until the <cycle> is <phase>.")

With a play.cjs log (log.md from `node tools/playthrough/play.cjs <id> <dir>`), each step also quotes the first line
it printed, so the walkthrough reads like the game. The route is the source of truth: play.cjs proves it wins.
A step may carry "say": "..." to override its walkthrough wording, or "say": "" to leave it out.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _scn

VERB = {'look': 'Look at', 'hand': 'Use your hand on', 'talk': 'Talk to', 'move': 'Walk to'}


def build(adventure_id, log=None, route_file=None, intro=None, people_like=None, wait_text=None):
    S, s, title = _scn.load(adventure_id)
    route = json.load(open(route_file or os.path.join(S, 'scripts', 'playthrough', 'route.json'), encoding='utf-8'))
    obj = {o['id']: o.get('name', o['id']) for o in s.get('objects', [])}
    item = {i['id']: i.get('name', i['id']) for i in s.get('items', [])}
    person = next((o.get('visual', {}).get('color') for o in s.get('objects', []) if o['id'] == people_like), None)
    people = {o['id'] for o in s.get('objects', []) if person and o.get('visual', {}).get('color') == person}
    # no article before a person, or a name that has its own ("The gate", "A ladder"): never "the **The gate**"
    the = lambda oid: '' if oid in people or re.match(r'(the|a|an) ', str(obj.get(oid, oid)), re.I) else 'the '

    said = {}
    if log:   # step number -> first line it printed
        cur = None
        for line in open(log, encoding='utf-8'):
            m = re.match(r'\*\*(\d+)\. ', line)
            if m:
                cur = int(m.group(1))
            elif cur and line.startswith('> ') and cur not in said and not line.startswith('> *') \
                    and not line[2:].lstrip().startswith('- ') and 'ROUTE ERROR' not in line:
                said[cur] = line[2:].strip()

    def step_text(st):
        if 'say' in st:
            return st['say']
        d = st['do']
        if d == 'interact':
            if st['verb'] == 'use_item':
                return f"Use the **{item.get(st['item'], st['item'])}** on {the(st['obj'])}**{obj.get(st['obj'], st['obj'])}**."
            return f"{VERB.get(st['verb'], st['verb'])} {the(st['obj'])}**{obj.get(st['obj'], st['obj'])}**."
        if d == 'choose':
            return f"Say: *\"{st['label']}\"*"
        if d == 'combine':
            return f"Combine the **{item.get(st['a'], st['a'])}** with the **{item.get(st['b'], st['b'])}**."
        if d == 'examine':
            return f"Look at the **{item.get(st['item'], st['item'])}** in your items."
        if d in ('wait_cycle', 'waitcycle'):
            return wait_text or f"Wait until the {st['cycle'].replace('_', ' ')} is {st['phase'].replace('_', ' ')}."
        if d == 'keypad':
            return f"On the keypad, press **{', '.join(st['keys'])}**."
        if d == 'back':
            return 'Step back from the close-up.'
        return ''   # wait: nothing for the reader to do

    out = [f'# {title}: walkthrough', '',
           intro or ('Spoilers: the whole adventure, in the order a person might play it. Generated from '
                     '`scripts/playthrough/route.json` by `tools/playthrough/walkthrough.py`; `tools/playthrough/play.cjs` '
                     'plays the same route through the real game and wins with no errors.'), '']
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
    steps = sum(1 for x in route if x['do'] != 'note')
    return '\n'.join(out).replace('\n\n\n', '\n\n') + '\n', steps, S


def main(argv):
    p = argparse.ArgumentParser(description='Write walkthrough.md from a playthrough route.')
    p.add_argument('adventure'); p.add_argument('log', nargs='?')
    p.add_argument('--route'); p.add_argument('--out'); p.add_argument('--intro')
    p.add_argument('--people-like'); p.add_argument('--wait-text')
    a = p.parse_args(argv)
    text, steps, S = build(a.adventure, a.log, a.route, a.intro, a.people_like, a.wait_text)
    if a.out == '-':
        sys.stdout.write(text); return
    dest = a.out or os.path.join(S, 'walkthrough.md')
    open(dest, 'w', encoding='utf-8').write(text)
    print(f'wrote {os.path.relpath(dest)}, {steps} steps')


if __name__ == '__main__':
    main(sys.argv[1:])
