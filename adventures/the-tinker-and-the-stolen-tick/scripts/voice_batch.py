#!/usr/bin/env python3
"""Every line in adventure.json that has no take yet, written into voice_takes.json in the order to record it: the payoffs
first, then the people, then Jory's looks and tries, his hints last. Spends nothing; then:

    python3 ../../tools/advkit/voicegen.py scripts/voice_takes.json --budget 22195      # records what is missing
    python3 ../../tools/advkit/voice.py scripts/voice_takes.json                        # trims, masters, installs
"""

import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.dirname(HERE))
CAST = {
    'Jory': ('TWc7ep5mednt9BzWOs2Q', 'Arthur - Clear, Unhurried, British'),
    'Tock': ('HXOwtW4XU7Ne6iOiDHTl', 'Leanne - Gentle, Clear and Calm'),
    'Mother Nettlebone': ('aAsWcN5jdLdiYG7Hq0YL', 'Harriet - British Actress'),
    'Mossback': ('M5E055lOUxMi0kJpGyE9', 'Gravel Midnight - Deep Grit Character'),
    'Grisle': ('agL69Vji082CshT65Tcy', 'Lance Blackwood - Sinister, Posh & British'),
    'Absalom': ('8JCUMl9Ev0c6NwL19LvI', 'Alistair - Wizened Storyteller'),
    'Glint': ('rBkiq5ZQ43ogwd6i4uIQ', 'Peanut - Tiny & Peppy'),
    'Honoria': ('QMSGabqYzk8YAneQYYvR', 'Natalie - Posh British'),
    'Narrator': ('ppLqTilh7rH7fbUVlXsf', 'David'),
    'Mayor': ('erjfZbWOeOlXoejyglLN', 'Lord Alistair - British Aristocrat'),
}
SLUG = {
    'Mother Nettlebone': 'witch',
    'Mossback': 'troll',
    'Grisle': 'wolf',
    'Absalom': 'ghost',
    'Glint': 'glint',
    'Honoria': 'goose',
    'Tock': 'tock',
    'Jory': 'jory',
    'Narrator': 'narr',
    'Mayor': 'mayor',
}
TAG = {
    'Mother Nettlebone': '[sweetly menacing]',
    'Mossback': '[slow, grumbling]',
    'Grisle': '[silky]',
    'Absalom': '[kindly, quavery]',
    'Glint': '[fast]',
    'Honoria': '[indignant]',
    'Narrator': '[dry, warm]',
    'Mayor': '[booming]',
}
OWN = json.load(open('scripts/voice_tags.json', encoding='utf-8')) if os.path.exists('scripts/voice_tags.json') else {}
# lines shortened since they were recorded: the take they are the start of, cut in the pause after them
CUTS = {
    "I heard it. I'm BUSY.": ('witch_026', 2.6),
    "Put that filthy thing away, I'm counting.": ('witch_034', 3.2),
    "Sand. I'll have a broom to that. After.": ('witch_036', 4.25),
    "That's MY catmint.": ('witch_037', 2.02),
    "What's all this on my nice clean... seeds.": ('witch_002', 3.3, 0.0, 'witch_002_a'),  # one take in two halves:
    "Dame Honoria. First prize, nine years running, and they tie me up like a common duck.": ('goose_005', 5.95),
    "I saw a green thread come in off the fen, thin as spite, and go up the tower.": ('goose_008', 5.0),  # a band stops in the take:
    "And the mayor stopped, and I thought: well, that's an improvement.": ('goose_008', None, 6.27, 'goose_008_b'),  # the fair has none
    "That's a woman who knows her customers.": ('jory_786', None, 3.42, 'jory_786_b'),
    "The clock's stopped, too. Now that I could take a look at.": ('jory_002', None, 5.4, 'jory_002_b'),
    "Whatever I pick up goes in my pack. Choose a thing, then choose what to try it on.": ('jory_751', 5.35),
    "Or try two things on each other: that's how you get soup.": ('jory_751', None, 5.45, 'jory_751_b'),
    "It isn't stuck. It just hasn't been told.": ('jory_914', None, 4.5, 'jory_914_b'),
    "Got you! In you go, and on with the lid.": ('jory_027', 3.85),
    "He looks at me through the glass, and he's grinning. I think that's his only face.": ('jory_027', None, 3.95, 'jory_027_b'),
    "Out it all goes, up the chimney.": ('jory_026', 2.35),
    "I take the wax out. Tick, tick, tick, tick. Is that all you are?": ('jory_026', None, 2.45, 'jory_026_b'),
    "SEEDS. Oh, no. Oh, you horrible little... no, no, no.": ('witch_002', None, 3.3, 'witch_002_b'),  # her portrait turns between them
}
S = json.load(open('adventure.json', encoding='utf-8'))
lines = {}


ALIAS = {
    'The witch': 'Mother Nettlebone',
    'The cuckoo': 'Mother Nettlebone',
    'Tock, winding': 'Tock',
    'Dame Honoria, waiting': 'Dame Honoria',
}  # the same voices, spoken with no portrait up


def add(text, who, rank):
    who = ALIAS.get(who, who)
    if not text or '{' in text or not re.search('[A-Za-z]', text):
        return
    if text not in lines or rank < lines[text][1]:
        lines[text] = (who, rank)


def walk(n, rank, who='Jory'):
    if isinstance(n, dict):
        t = n.get('type')
        r = rank
        if t in ('add_score',) or n.get('win'):
            r = 0
        if t == 'message':
            add(n['text'], n.get('speaker', who), rank)
        elif t == 'show_dialogue':
            add(n.get('prompt'), n.get('speaker', who), rank)
        elif t == 'game_over':
            won = n.get('win') or n.get('won') or n.get('celebrate')
            add(n.get('reason'), 'Jory' if won else 'Narrator', 0)
            for e in n.get('epilogue', []):
                add(e['text'], 'Narrator' if e.get('narrator') else 'Jory', 0)
        kids = [v for k, v in n.items() if k not in ('epilogue',)]
        if 'then' in n and '"add_score"' in json.dumps(n['then']):
            rank = min(rank, 0)
        for v in kids:
            walk(v, rank, who)
    elif isinstance(n, list):
        if any(isinstance(x, dict) and x.get('type') == 'add_score' for x in n):
            rank = 0
        for v in n:
            walk(v, rank, who)


st = S['setting']
for sc in st['intro_scenes']:
    [add(l['text'], 'Narrator', 0) for l in sc.get('lines', [])]
for c in st['cutscenes'].values():
    [add(l['text'], 'Mayor', 0) for sc in (c if isinstance(c, list) else c['scenes']) for l in sc.get('lines', [])]
walk(S['phases'], 0)
isinstance(st.get('item_tip'), dict) and add(st['item_tip']['text'], 'Jory', 1)
walk(S['events'], 0)


def pool(p, who='Jory'):
    for v in (p.values() if isinstance(p, dict) else p):
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, dict) and 'text' in x:
                add(x['text'], x.get('speaker', who), 4)
            elif isinstance(x, dict):
                pool(x)
            elif isinstance(x, str):
                add(x, who, 4)


for o in S['objects']:
    walk(o.get('interactions', []), 2)
    pool(o.get('fallbacks', {}))
walk(S['combinations'], 2)
walk(S['items'], 3)
pool(st['fallbacks'])
for c in S['combinations']:
    add(c.get('message'), 'Jory', 2)
for i in S['items']:
    add(i.get('examine') if isinstance(i.get('examine'), str) else None, 'Jory', 3)
    f = i.get('fallback')
    pool([f] if isinstance(f, (str, dict)) else f or [])
for v in S['views']:
    pool(v.get('fallbacks', {}))  # a room's own catch-alls (the wall, the fog, the nettles)
    for h in v.get('hints', []):
        add(h.get('text') or h.get('message'), 'Jory', 5)
        add(h.get('nudge'), 'Jory', 5)
for r in json.load(open('scripts/retakes.json', encoding='utf-8')):  # better words than the take in play (parts/shared.py RETAKE)
    add(r['new'], r['who'], 0)
P = 'scripts/voice_takes.json'
old = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {'takes': []}
for text, (clip, end, *more) in CUTS.items():
    start, name = more or (0.0, f'{clip}_cut')
    if text not in [t['text'] for t in old['takes']]:
        old['takes'].append(
            {
                'take': f'audio/voice/source/{clip.split("_")[0]}/{clip}.mp3',
                'clip': name,
                'text': text,
                'voice_id': CAST[{'goose': 'Honoria', 'jory': 'Jory'}.get(clip.split('_')[0], 'Mother Nettlebone')][0],
                **({'end': end} if end else {}),
                **({'start': start} if start else {}),
            }
        )
have = {t['text']: t for t in old['takes'] if os.path.exists(t['take'])}
count = {}
for t in have.values():
    m = re.match(r'([a-z]+)_(\d+)$', t['clip'])
    if m:
        count[m[1]] = max(count.get(m[1], 0), int(m[2]))
takes = [t for t in old['takes'] if t['text'] in have and t['text'] in lines]
gone = [t for t in have.values() if t['text'] not in lines]
order = {
    'Narrator': 0,
    'Mayor': 0,
    'Mother Nettlebone': 1,
    'Mossback': 1,
    'Grisle': 1,
    'Absalom': 1,
    'Tock': 1,
    'Glint': 1,
    'Honoria': 1,
    'Jory': 2,
}
new = sorted(((min(r, 1) if w != 'Jory' else r, order[w], w, t) for t, (w, r) in lines.items() if t not in have), key=lambda x: x[:2])
for p_, _, w, t in new:
    s = SLUG[w]
    count[s] = count.get(s, 0) + 1
    c = f'{s}_{count[s]:03d}'
    tag = OWN.get(t, TAG.get(w))
    sayas = OWN.get('say:' + t)
    takes.append(
        {'take': f'audio/voice/source/{s}/{c}.mp3', 'clip': c, 'text': t, 'voice_id': CAST[w][0], 'p': p_, **({'tag': tag} if tag else {})}
    )
json.dump(
    {
        '_note': 'ElevenLabs Eleven v4, one take a line, never retried. Cast: ' + '; '.join(f'{k} = {v[1]}' for k, v in CAST.items()),
        'target_lufs': -16,
        'takes': takes,
    },
    open(P, 'w', encoding='utf-8'),
    indent=1,
    ensure_ascii=False,
)
ch = sum(len(t['text']) + len(t.get('tag', '')) + 1 for t in takes if t['text'] not in have)
print(f'{len(takes)} takes, {len(new)} to record: {ch} characters, about {ch * .44:.0f} credits; {len(gone)} takes no line uses now')
r = {}
for a, _, w, t in new:
    r[a] = r.get(a, 0) + len(t) * 0.44
print({k: round(v) for k, v in sorted(r.items())})
