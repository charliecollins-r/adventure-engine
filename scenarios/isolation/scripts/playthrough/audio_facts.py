#!/usr/bin/env python3
"""Every sound in the game, where it plays, its length and measured loudness: what the review panel judges audio from
(a persona can't listen). Run from the repo root: python3 scenarios/isolation/scripts/playthrough/audio_facts.py <out.md>"""
import json, os, sys
sys.path.insert(0, 'tools')
import sfx

S = 'scenarios/isolation'
scn = json.load(open(f'{S}/scenario.json'))
where = {}
def note(path, what):
    where.setdefault(path, []).append(what)
st = scn['setting']
if st.get('music'): note(st['music'], 'default music')
for k, v in st.get('sounds', {}).items(): note(v, f'sound "{k}"')
for v in scn['views']:
    if v.get('ambient_audio'): note(v['ambient_audio'], f'room bed in {v["id"]}')
    if v.get('music'): note(v['music'], f'music in {v["id"]}')
rows = ['# Isolation audio', '', '| File | Seconds | LUFS | Plays as |', '| --- | --- | --- | --- |']
for path in sorted(where):
    f = f'{S}/{path}'
    if not os.path.exists(f):
        rows.append(f'| {path} | MISSING | | {", ".join(sorted(set(where[path])))} |'); continue
    secs = len(sfx.load(f)) / sfx.SR
    rows.append(f'| {path} | {secs:.1f} | {sfx.loudness(f):.1f} | {", ".join(sorted(set(where[path])))} |')
rows += ['', 'All synthesised by scripts/make_audio.py except the coughs (OwlStorm, CC0) and the fence rattle (FartMuffin, CC0). No voices yet.',
         'Targets: room beds -30 LUFS, effects -18, stings -16, music -22 to -26 (the win jingle -16).']
open(sys.argv[1], 'w').write('\n'.join(rows) + '\n')
print('\n'.join(rows))
