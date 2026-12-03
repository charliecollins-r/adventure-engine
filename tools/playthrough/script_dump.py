#!/usr/bin/env python3
"""Every player-facing line in a scenario, with where it lives and when it shows: what the review panel and the script
audits read.

    python3 tools/playthrough/script_dump.py <scenario-id> <out.md>
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _scn

def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    _, s, title = _scn.load(argv[0])
    rows = []   # (kind, where, condition, text)


    def cond(w):
        out = []
        for c in w or []:
            t = c.get('type')
            if t in ('flag_is', 'flag_not'): out.append(f"{'!' if t == 'flag_not' else ''}{c['flag']}={c.get('value', 'true')}")
            elif t == 'object_state': out.append(f"{c['object']}:{c['state']}")
            elif t in ('has_item', 'not_has_item'): out.append(f"{'!' if t == 'not_has_item' else ''}has {c['item']}")
            elif t == 'view_is': out.append(f"view={c['view']}")
            elif t == 'cycle_is': out.append(f"{c['cycle']}={c['phase']}")
            elif t in ('any_of', 'all_of'): out.append(t + '(' + cond(c.get('conditions', [])) + ')')
            else: out.append(t)
        return ', '.join(out)

    def walk(effs, where, c):
        for e in effs or []:
            t = e.get('type')
            if t == 'message': rows.append(('line', where + (' [voiced]' if e.get('voice') else ''), c, e['text']))
            elif t == 'random_message':
                for m in e.get('messages', []): rows.append(('line', where + ' [random]', c, m))
            elif t == 'game_over': rows.append(('win' if e.get('result') == 'win' else 'death', where + (' [voiced]' if e.get('voice') else ''), c, f"{e.get('title', '')}: {e.get('reason', '')}"))
            elif t == 'show_dialogue':
                if e.get('prompt'): rows.append(('line', where + ' [dialogue prompt]', c, e['prompt']))
                for ch in e.get('choices', []):
                    cc = cond(ch.get('when'))
                    rows.append(('choice', where, cc, ch.get('label', '')))
                    walk(ch.get('then'), f"{where} > {ch.get('label', '')[:50]}", cc)
            elif t == 'conditional_effect':
                walk(e.get('then'), where, (c + '; ' if c else '') + 'if ' + cond(e.get('when')))
                walk(e.get('else'), where, (c + '; ' if c else '') + 'unless ' + cond(e.get('when')))
            elif t == 'delay_then':
                walk(e.get('effects'), where + f" [after {e.get('seconds')} s]", c)
            elif t == 'sequence':
                for k, b in enumerate(e.get('beats', []), 1):
                    walk(b.get('effects'), where + f" [beat {k}]", c)

    for o in s['objects']:
        for it in o.get('interactions', []):
            w = f"{o['id']}.{it['verb']}" + (f"[{it['item']}]" if it.get('item') else '')
            if it.get('response'): rows.append(('line', w, cond(it.get('when')), it['response']))
            walk(it.get('then'), w, cond(it.get('when')))
    for i in s['items']:
        rows.append(('item', i['id'], '', f"{i.get('name', '')}: {i.get('description', '')}"))
        for it in i.get('examine', []) + i.get('interactions', []):
            walk(it.get('then'), f"{i['id']}.examine", cond(it.get('when')))
    for cmb in s.get('combinations', []):
        w = 'combine ' + ' + '.join(cmb.get('items', []))
        if cmb.get('message'): rows.append(('line', w + (' [voiced]' if cmb.get('voice') else ''), '', cmb['message']))
        walk(cmb.get('then'), w, '')
    for pw in s.get('puzzle_widgets', []):
        cfg = pw.get('config', {})
        if cfg.get('prompt'): rows.append(('line', pw['id'] + ' [widget prompt]', '', cfg['prompt']))
        for f in cfg.get('fail_text', []): rows.append(('line', pw['id'] + ' [widget fail text]', '', f))
        for k in ('on_solve', 'on_fail', 'on_max_fail'): walk(pw.get(k), f"{pw['id']}.{k}", '')
    for v in s['views']:
        for h in v.get('hints', []): rows.append(('hint', v['id'], cond(h.get('when')), h['text']))
        if v.get('ambient_text'): rows.append(('line', v['id'] + '.ambient', '', v['ambient_text']))
        walk(v.get('on_enter'), v['id'] + '.on_enter', '')
    for ph in s.get('phases', []): walk(ph.get('on_enter'), 'opening (phase ' + ph['id'] + ')', '')
    for cy in s.get('cycles', []):
        for ph in cy['phases']:
            if ph.get('message'): rows.append(('line', f"cycle {cy['id']}.{ph['id']}", '', ph['message']))
    if s['setting'].get('ambient_text'): rows.append(('line', 'setting.ambient_text', '', s['setting']['ambient_text']))
    def fb(x, p):
        if isinstance(x, str): rows.append(('fallback', p, '', x))
        elif isinstance(x, list):
            for y in x: fb(y, p)
        elif isinstance(x, dict):
            for k, v in x.items(): fb(v, p + '.' + k)
    fb(s['setting'].get('fallbacks', {}), 'fallbacks')
    for ev in s.get('events', []): walk(ev.get('effects') or ev.get('then'), 'event ' + ev.get('id', ''), cond(ev.get('trigger', {}).get('conditions') if isinstance(ev.get('trigger'), dict) else None))

    kinds = collections.Counter(k for k, *_ in rows)
    uniq = {(k, t) for k, _, _, t in rows}
    chars = collections.Counter()
    for k, t in uniq: chars[k] += len(t)
    out = [f'# {title}: every player-facing line', '',
           'Each entry: `[kind] where {when}` then the text. Kinds: line (what the hero says or narrates; [voiced] = has a recorded clip; other speakers in quotes), choice (a dialogue option), death, win, item (name: description), hint, fallback (catch-alls, incl. failed combinations).', '',
           '| Kind | Entries | Unique | Characters (unique) |', '| --- | --- | --- | --- |']
    for k in ('line', 'choice', 'death', 'win', 'item', 'hint', 'fallback'):
        out.append(f"| {k} | {kinds[k]} | {sum(1 for kk, _ in uniq if kk == k)} | {chars[k]:,} |")
    out.append('')
    for k, w, c, t in rows:
        out.append(f"[{k}] {w}{' {' + c + '}' if c else ''}")
        out.append(f"    {t}")
    open(argv[1], 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(f"{len(rows)} entries, {len(uniq)} unique -> {argv[1]}")

if __name__ == '__main__':
    main(sys.argv[1:])
