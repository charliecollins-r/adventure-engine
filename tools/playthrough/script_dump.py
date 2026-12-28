#!/usr/bin/env python3
"""Every player-facing line in an adventure, with where it lives and when it shows: what the review panel and the script
audits read. A Facts section groups, per item, every sentence that names it with a side, a colour or a number (for
the script audit: contradictions such as a tag's marks on its back in one line and its front in another). It ends with
the item x object matrix (tools/lint/item-coverage.mjs): per room, which held item each
thing answers with a line of its own (Y) and which get only the generic fallback (.).

    python3 tools/playthrough/script_dump.py <adventure-id | path/to/adventure.json> <out.md>
"""
import collections, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _scn

def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    _scn.out_path(argv[1])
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
                vs = e.get('voices') or []
                for k, m in enumerate(e.get('messages', [])):
                    rows.append(('line', where + ' [random]' + (' [voiced]' if k < len(vs) and vs[k] else ''), c, m))
            elif t == 'game_over':
                kind = 'win' if e.get('result') == 'win' else 'death'
                rows.append((kind, where + (' [voiced]' if e.get('voice') else ''), c, f"{e.get('title', '')}: {e.get('reason', '')}"))
                for part in e.get('epilogue') or []:   # the card's parts, each shown when its conditions hold
                    rows.append((kind, where + ' [epilogue]' + (' [voiced]' if part.get('voice') else ''), cond(part.get('when')), part.get('text', '')))
            elif t == 'show_dialogue':
                if e.get('prompt'): rows.append(('line', where + ' [dialogue prompt]' + (' [voiced]' if e.get('voice') else ''), c, e['prompt']))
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
            else:   # effects that carry others (play_pose, traverse, move_object, start_hiding, delay chains): their lines too
                for key in ('then', 'else', 'effects', 'chain'):
                    if isinstance(e.get(key), list): walk(e[key], where + f" [{t} {key}]", c)
                for k, st in enumerate(e.get('steps') or [], 1):   # a play_pose step's deeds, as it shows
                    if isinstance(st, dict) and isinstance(st.get('effects'), list): walk(st['effects'], where + f" [{t} step {k}]", c)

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
    for pt in s.get('patrols', []):
        pid = 'patrol ' + pt.get('id', '')
        if pt.get('warn_message'): rows.append(('line', pid + ' [warning]' + (' [voiced]' if pt.get('warn_voice') else ''), '', pt['warn_message']))
        walk(pt.get('on_caught'), pid + '.on_caught', '')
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
    fx = facts(s, rows)
    if fx:
        out += ['', '## Facts', '',
                'Every sentence that says where or what colour or how many about the same item (front, back, left, '
                'right, a colour, a number), side by side: read each group for a contradiction (the tag\'s marks on '
                'its back in one line and its front in another).', '']
        for name, sents in fx:
            out.append(f'### {name}')
            out += [f'- {t} ({w})' for w, t in sents] + ['']
    cv = item_matrix(_scn.locate(argv[0])[1])
    if cv:
        out += ['', '## Items × objects', '',
                f"{cv['covered']} of {cv['pairs']} pairs answer use_item ({round(100 * cv['covered'] / max(1, cv['pairs']))}%). "
                'Per room: Y = the thing has a use_item line for the item, . = only the generic fallback. '
                'Rows are the items that can be held there; exits and the thing an item came from are left out.', '']
        by_view = collections.defaultdict(dict)   # view -> item -> {object: covered}
        for r in cv['items']:
            for p in r['pairs']:
                by_view[p['view']].setdefault(r['item'], {})[p['object']] = p['covered']
        for v, its in by_view.items():
            objs = list(dict.fromkeys(o for m in its.values() for o in m))
            out += [f'### {v}', '', '| item | ' + ' | '.join(objs) + ' | answered |', '| --- |' + ' :-: |' * len(objs) + ' --- |']
            for it, m in its.items():
                cells = ['Y' if m.get(o) else ('.' if o in m else '') for o in objs]
                out.append(f'| {it} | ' + ' | '.join(cells) + f" | {sum(m.values())}/{len(m)} |")
            out.append('')
    open(argv[1], 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(f"{len(rows)} entries, {len(uniq)} unique -> {argv[1]}")
    if cv:
        print(f"item x object: {cv['covered']} of {cv['pairs']} pairs answer use_item")

FACT_WORDS = re.compile(r"\b(front|back|left|right|top|bottom|upper|lower|inside|outside|red|green|blue|yellow|amber|gold(?:en)?|"
                        r"silver|black|white|gr[ae]y|purple|violet|orange|pink|brown|one|two|three|four|five|six|seven|"
                        r"eight|nine|ten|eleven|twelve|dozens?|hundreds?|first|second|third|last|\d+)\b", re.I)
WORD_STOP = {'line', 'item', 'thing', 'piece', 'bit', 'part', 'kit'}

def facts(s, rows, per_item=14):
    """The fact sentences per item: [(item name, [(where, sentence)])] for items with two or more distinct sentences
    that carry a fact word (a side, a colour, a number) in a line about the item: one that names it (its full name,
    or the last word of it) or its own examine line."""
    out = []
    for i in s.get('items', []):
        name = i.get('name') or i['id']
        last = name.lower().split()[-1]
        keys = [name.lower()] + ([last] if len(last) >= 3 and last not in WORD_STOP else [])
        pat = re.compile(r'\b(' + '|'.join(re.escape(k) for k in keys) + r')s?\b', re.I)
        seen, got = set(), []
        for k, w, _, t in rows:
            if k not in ('line', 'item', 'death', 'win', 'hint'):
                continue
            # a line about the item (it names it, or it is the item's own examine line): its fact sentences
            if not (pat.search(t) or w.startswith(i['id'] + '.') or w == i['id']):
                continue
            for sent in re.split(r'(?<=[.!?])\s+', t):
                if FACT_WORDS.search(sent) and sent not in seen:
                    seen.add(sent); got.append((w, sent))
        if len(got) >= 2:
            out.append((name, got[:per_item]))
    return out

def item_matrix(path):
    """The item-coverage lint's picture as JSON (None if node is missing)."""
    tool = os.path.join(_scn.ROOT, 'tools', 'lint', 'item-coverage.mjs')
    try:
        r = subprocess.run(['node', tool, path, '--json'], capture_output=True, text=True, timeout=120)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None

if __name__ == '__main__':
    main(sys.argv[1:])
