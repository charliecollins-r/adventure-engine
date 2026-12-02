#!/usr/bin/env python3
"""Every sound in the game, where it plays, its length and measured loudness: what the review panel judges audio from
(a persona can't listen). Voice clips are listed with the line they speak, and lines with no clip are counted.
Run from the repo root: python3 scenarios/tilly-and-the-attic-door/scripts/playthrough/audio_facts.py <out.md>"""
import json, math, os, sys
sys.path.insert(0, 'tools')
import sfx

S = 'scenarios/tilly-and-the-attic-door'
scn = json.load(open(f'{S}/scenario.json'))
where = {}       # sound path -> where it plays
voices = {}      # voice path -> line text
unvoiced = []    # (where, text)
def note(path, what):
    where.setdefault(path, []).append(what)

def walk(effs, w):
    for e in effs or []:
        t = e.get('type')
        if t == 'message':
            if e.get('voice'): voices.setdefault(e['voice'], (w, e['text']))
            else: unvoiced.append((w, e['text']))
        elif t == 'play_sound': note(e.get('sound'), f'play_sound in {w}')
        elif t == 'game_over':
            if e.get('sound'): note(e['sound'], f'game over sound ({w})')
            if e.get('voice'): voices.setdefault(e['voice'], (w + ' [end screen]', e.get('reason', '')))
        elif t == 'show_dialogue':
            for ch in e.get('choices', []): walk(ch.get('then'), w)
        elif t == 'conditional_effect': walk(e.get('then'), w); walk(e.get('else'), w)
        elif t == 'delay_then': walk(e.get('effects'), w)

st = scn['setting']
if st.get('music'): note(st['music'], f'default music (volume {st.get("music_volume", 1)})')
if st.get('ambient_audio'):
    for a in (st['ambient_audio'] if isinstance(st['ambient_audio'], list) else [st['ambient_audio']]):
        note(a if isinstance(a, str) else a.get('file'), 'room bed (whole game)')
for k, v in st.get('sounds', {}).items(): note(v, f'sound "{k}"')
for f in scn.get('character', {}).get('footsteps', {}).get('sounds', []): note(f, f'footstep (volume {scn["character"]["footsteps"].get("volume", 1)})')
for v in scn['views']:
    if v.get('ambient_audio'): note(v['ambient_audio'], f'room bed in {v["id"]}')
    if v.get('music'): note(v['music'], f'music in {v["id"]}')
    walk(v.get('on_enter'), v['id'] + '.on_enter')
for o in scn['objects']:
    for it in o.get('interactions', []):
        w = f"{o['id']}.{it['verb']}" + (f"[{it['item']}]" if it.get('item') else '')
        if it.get('response'): unvoiced.append((w, it['response']))
        walk(it.get('then'), w)
for i in scn['items']:
    for it in i.get('examine', []): walk(it.get('then'), f"{i['id']}.examine")
for c in scn.get('combinations', []):
    w = 'combine ' + ' + '.join(c['items'])
    if c.get('voice'): voices.setdefault(c['voice'], (w, c.get('message', '')))
    elif c.get('message'): unvoiced.append((w, c['message']))
    walk(c.get('then'), w)
for pw in scn.get('puzzle_widgets', []):
    for k in ('on_solve', 'on_fail', 'on_max_fail'): walk(pw.get(k), f"{pw['id']}.{k}")
for ph in scn.get('phases', []): walk(ph.get('on_enter'), f"opening (phase {ph['id']})")

def row(path, what):
    f = f'{S}/{path}'
    if not os.path.exists(f): return f'| {path} | MISSING | | | {what} |'
    x = sfx.load(f)
    secs = len(x) / sfx.SR
    lufs = sfx.loudness(f)
    peak = 20 * math.log10(max(float(abs(x).max()), 1e-9))
    l = f'{lufs:.1f}' if math.isfinite(lufs) else 'too short'
    return f'| {path} | {secs:.1f} | {l} | {peak:.1f} | {what} |'

rows = ['# Tilly and the Attic Door: audio', '', '## Music, room sound and effects', '',
        '| File | Seconds | LUFS | Peak dBFS | Plays as |', '| --- | --- | --- | --- | --- |']
for path in sorted(where): rows.append(row(path, ', '.join(sorted(set(where[path])))))
rows += ['', f'## Voiced lines ({len(voices)} clips)', '', '| File | Seconds | LUFS | Peak dBFS | Line (where) |', '| --- | --- | --- | --- | --- |']
for path in sorted(voices):
    w, text = voices[path]
    rows.append(row(path, f'"{text}" ({w})'.replace('|', '/')))
uniq_unvoiced = sorted({t for _, t in unvoiced})
rows += ['', f'## Lines with no voice clip ({len(uniq_unvoiced)} unique; the fallbacks in setting.fallbacks are also unvoiced)', '']
seen = set()
for w, t in unvoiced:
    if t in seen: continue
    seen.add(t); rows.append(f'- {w}: "{t}"')
on_disk = sorted(f for f in os.listdir(f'{S}/audio/voice') if f.endswith('.mp3')) if os.path.isdir(f'{S}/audio/voice') else []
unused = [f for f in on_disk if f'audio/voice/{f}' not in voices]
rows += ['', f'Voice clips on disk not used by any line: {", ".join(unused) if unused else "none"}.', '',
         'Credits (audio/CREDITS.md): voice ElevenLabs "Aspyn" (Eleven v4); music "Nursery Rhyme" by PMBROWNE (CC BY 4.0);',
         'footsteps "Rug Doll Footsteps" by IENBA (CC0); rain, chimes, creak, chest and sad trombone synthesised by scripts/make_ambience.py.',
         'LUFS needs 0.4 s of sound, so the 0.3 s footsteps show only their peak. Footsteps play at volume 0.35 and music at 0.35 on top of these levels.',
         'Targets used elsewhere in the project: voices -16 LUFS, room beds about -30, effects -18, music -20 to -26.']
open(sys.argv[1], 'w').write('\n'.join(rows) + '\n')
print(f'{len(where)} sounds, {len(voices)} voice clips, {len(uniq_unvoiced)} unvoiced lines')
