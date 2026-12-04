#!/usr/bin/env python3
"""Every sound in a scenario, where it plays, its length and measured loudness, plus every voice clip with the line it
speaks and every line with no clip: what the review panel judges audio from (a persona can't listen).

    python3 tools/playthrough/audio_facts.py <scenario-id> <out.md>

Needs NumPy and ffmpeg (tools/sfx.py measures the files)."""
import math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import _scn
import sfx

def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    S, scn, title = _scn.load(argv[0])
    where = {}       # sound path -> where it plays
    voices = {}      # voice path -> (where, line text)
    unvoiced = []    # (where, text)

    def note(path, what):
        for p in _scn.files(path): where.setdefault(p, []).append(what)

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
            elif t == 'play_pose': walk(e.get('then'), w)
            elif t == 'sequence':
                for b in e.get('beats', []): walk(b.get('effects'), w)

    st = scn.get('setting', {})
    sounds = st.get('sounds', {})
    if st.get('music'): note(st['music'], f'default music (volume {st.get("music_volume", 1)})')
    note(st.get('ambient_audio'), 'room bed (whole game)')
    for k, v in sounds.items(): note(v, f'sound "{k}"')
    fs = (scn.get('character') or {}).get('footsteps')
    if isinstance(fs, dict):
        for f in fs.get('sounds', []): note(f, f'footstep (volume {fs.get("volume", 1)})')
    for v in scn.get('views', []):
        note(v.get('ambient_audio'), f'room bed in {v["id"]}')
        note(v.get('music'), f'music in {v["id"]}')
        walk(v.get('on_enter'), v['id'] + '.on_enter')
        for h in v.get('hints', []) or []:        # hints can speak too (voice on the answer, nudge_voice on the nudge)
            for key, vkey in (('text', 'voice'), ('nudge', 'nudge_voice')):
                if h.get(vkey): voices.setdefault(h[vkey], (v['id'] + ' hint', h.get(key, '')))
    for o in scn.get('objects', []):
        for it in o.get('interactions', []):
            w = f"{o['id']}.{it['verb']}" + (f"[{it['item']}]" if it.get('item') else '')
            if it.get('response'): unvoiced.append((w, it['response']))
            walk(it.get('then'), w)
    for i in scn.get('items', []):
        for it in i.get('examine', []) + i.get('interactions', []): walk(it.get('then'), f"{i['id']}.examine")
    for c in scn.get('combinations', []):
        w = 'combine ' + ' + '.join(c.get('items', []))
        if c.get('voice'): voices.setdefault(c['voice'], (w, c.get('message', '')))
        elif c.get('message'): unvoiced.append((w, c['message']))
        walk(c.get('then'), w)
    for pw in scn.get('puzzle_widgets', []):
        for k in ('on_solve', 'on_fail', 'on_max_fail'): walk(pw.get(k), f"{pw['id']}.{k}")
    for ph in scn.get('phases', []): walk(ph.get('on_enter'), f"opening (phase {ph['id']})")
    for ev in scn.get('events', []): walk(ev.get('effects') or ev.get('then'), f"event {ev.get('id', '')}")
    # a play_sound may name a setting.sounds key instead of a file: list it under the file
    for k in list(where):
        if k in sounds and not os.path.splitext(k)[1]:
            for f in _scn.files(sounds[k]): where.setdefault(f, []).extend(where[k])
            del where[k]

    def row(path, what):
        f = os.path.join(S, path)
        if not os.path.exists(f): return f'| {path} | MISSING | | | {what} |'
        x = sfx.load(f)
        secs = len(x) / sfx.SR
        lufs = sfx.loudness(f)
        # the peak of the file's own channels (a mono fold-down of a stereo song adds up to 3 dB that never plays)
        raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ar', str(sfx.SR), '-f', 'f32le', '-'],
                             capture_output=True, check=True).stdout
        y = np.frombuffer(raw, '<f4')
        peak = 20 * math.log10(max(float(abs(y).max()) if len(y) else 0.0, 1e-9))
        l = f'{lufs:.1f}' if math.isfinite(lufs) else 'too short'
        return f'| {path} | {secs:.1f} | {l} | {peak:.1f} | {what} |'

    rows = [f'# {title}: audio', '', '## Music, room sound and effects', '',
            '| File | Seconds | LUFS | Peak dBFS | Plays as |', '| --- | --- | --- | --- | --- |']
    for path in sorted(where): rows.append(row(path, ', '.join(sorted(set(where[path]))).replace('|', '/')))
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
    vdir = os.path.join(S, 'audio', 'voice')
    on_disk = sorted(f for f in os.listdir(vdir) if f.endswith('.mp3')) if os.path.isdir(vdir) else []
    unused = [f for f in on_disk if f'audio/voice/{f}' not in voices]
    rows += ['', f'Voice clips on disk not used by any line: {", ".join(unused) if unused else "none"}.', '']
    credits = os.path.join(S, 'audio', 'CREDITS.md')
    rows.append('Credits: see audio/CREDITS.md.' if os.path.exists(credits) else 'No audio/CREDITS.md: every recording that is not made by a script needs one.')
    rows.append('LUFS needs 0.4 s of sound, so very short clips (a footstep) show only their peak. Volumes set in the JSON play on top of these levels.')
    rows.append('Targets: the loudness table in tools/advkit/audio.py (TARGETS; the agent guide, Sound and Voices), stated as heard '
                '(file LUFS + 20 log10 of the playback volume). `python3 tools/advkit/audio.py --check scenario.json` measures every sound against it.')
    mv = st.get('music_volume', 0.3)
    rows.append(f'The LUFS above are the files. The player plays room beds at 35% volume (-9.1 dB) and music at music_volume '
                f'({mv}: {20 * math.log10(mv) if mv > 0 else float("-inf"):.1f} dB); cutscenes also duck them under a voice. A bed file '
                f'at -20 LUFS is heard at about -29, 12 dB under a -16 voice (heard -17). Voices play at 90%, effects at 50%.')
    open(argv[1], 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print(f'{len(where)} sounds, {len(voices)} voice clips, {len(uniq_unvoiced)} unvoiced lines -> {argv[1]}')

if __name__ == '__main__':
    main(sys.argv[1:])
