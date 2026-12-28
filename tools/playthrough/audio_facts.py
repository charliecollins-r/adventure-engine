#!/usr/bin/env python3
"""Every sound in an adventure, where it plays, its length and measured loudness, plus every voice clip with the line it
speaks and every line with no clip: what the review panel judges audio from (a persona can't listen).

    python3 tools/playthrough/audio_facts.py <adventure-id | path/to/adventure.json> <out.md>

A clip shorter than advkit.audio.SHORT_SECS (1.2 s: a footstep, a click) is also measured looped, as the validator's
loudness pass does, and the louder reading counts (marked "(looped)"), so no clip reads "too short". Each footstep set
(the character's and each room's floor) gets its loudness as heard: the set's mean file LUFS plus its playback volume.

Needs NumPy and ffmpeg (tools/sfx.py and tools/advkit/audio.py measure the files)."""
import math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import _scn
import sfx
from advkit import audio as akaudio

def collect(scn):
    """Where each sound plays, each voice clip's line and every line with no clip: (where, voices, unvoiced).
    Effects are walked however deep they sit (a sequence beat inside a delay inside a traverse's `then`, a
    start_hiding's steps, a dialogue choice, a game_over's epilogue parts): every nested list and object is opened,
    so a clip played only from a beat of a branch is never reported unused (the panel's round 12 caught seven)."""
    where = {}       # sound path -> where it plays
    voices = {}      # voice path -> (where, line text)
    unvoiced = []    # (where, text)

    def note(path, what):
        for p in _scn.files(path): where.setdefault(p, []).append(what)

    def walk(x, w):
        if isinstance(x, list):
            for y in x: walk(y, w)
            return
        if not isinstance(x, dict):
            return
        t = x.get('type')
        if t == 'message' and isinstance(x.get('text'), str):
            if x.get('voice'): voices.setdefault(x['voice'], (w, x['text']))
            else: unvoiced.append((w, x['text']))
        elif t == 'random_message' and isinstance(x.get('messages'), list):
            # one line at random; `voices` is a clip per line, in the same order (None or missing: that line is silent)
            vs = x.get('voices') if isinstance(x.get('voices'), list) else []
            for i, m in enumerate(x['messages']):
                text = m if isinstance(m, str) else (m or {}).get('text', '')
                clip = vs[i] if i < len(vs) else None
                if clip: voices.setdefault(clip, (w + ' [random]', text))
                elif text: unvoiced.append((w + ' [random]', text))
        elif t == 'play_sound': note(x.get('sound'), f'play_sound in {w}')
        elif t in ('play_pose', 'traverse', 'start_hiding') and isinstance(x.get('sound'), str):
            note(x['sound'], f'{t} sound in {w}')
        elif t is None and isinstance(x.get('sound'), str) and 'seconds' in x and ('sprite_set' in x or 'object' in x):
            # a play_pose step's sound, as that step shows (the chain as the crank comes up the tube)
            note(x['sound'], f"pose step ({x.get('sprite_set') or x.get('object')}) in {w}")
        elif t == 'game_over':
            if x.get('sound'): note(x['sound'], f'game over sound ({w})')
            if x.get('voice'): voices.setdefault(x['voice'], (w + ' [end screen]', x.get('reason', '')))
            for part in x.get('epilogue') or []:   # a card part can carry its own voice
                if isinstance(part, dict) and part.get('voice'): voices.setdefault(part['voice'], (w + ' [end screen]', part.get('text', '')))
        for k, v in x.items():
            if isinstance(v, (list, dict)) and k not in ('when', 'trigger', 'conditions', 'epilogue'):
                walk(v, w)
            elif isinstance(v, str) and (k == 'voice' or k.endswith('_voice')) and v not in voices:
                # a cutscene line, a patrol's warn_voice / nearby_voice, a hint's nudge_voice: the words beside it
                said = x.get(k[:-len('_voice')]) if k != 'voice' else None
                voices[v] = (w, said if isinstance(said, str) else x.get('text', '') if isinstance(x.get('text'), str) else '')

    def fallbacks(x, w):
        # catch-all lines (setting, view and object `fallbacks`, an item's `fallback`): a plain string, a list of
        # them, a {verb: …} map, or {text, voice} once recorded (FallbackLine)
        if isinstance(x, str):
            unvoiced.append((w, x))
        elif isinstance(x, list):
            for y in x: fallbacks(y, w)
        elif isinstance(x, dict) and isinstance(x.get('text'), str):
            if x.get('voice'): voices.setdefault(x['voice'], (w, x['text']))
            else: unvoiced.append((w, x['text']))
        elif isinstance(x, dict):
            for k, y in x.items(): fallbacks(y, f'{w}.{k}')

    st = scn.get('setting', {})
    fallbacks(st.get('fallbacks'), 'setting.fallbacks')
    for v in scn.get('views', []): fallbacks(v.get('fallbacks'), f"{v['id']}.fallbacks")
    for o in scn.get('objects', []): fallbacks(o.get('fallbacks'), f"{o['id']}.fallbacks")
    for i in scn.get('items', []): fallbacks(i.get('fallback'), f"{i['id']}.fallback")
    sounds = st.get('sounds', {})
    if st.get('music'): note(st['music'], f'default music (volume {st.get("music_volume", 1)})')
    for k, mv in enumerate(st.get('music_variants') or [], 1):   # another piece while a condition holds
        if isinstance(mv, dict) and mv.get('music'):
            note(mv['music'], f'music variant {k} (while its condition holds)')
    tip = st.get('item_tip')                     # the voiced item tip ({text, voice}) is a line like any other
    if isinstance(tip, dict) and isinstance(tip.get('text'), str):
        if tip.get('voice'): voices.setdefault(tip['voice'], ('setting.item_tip', tip['text']))
        else: unvoiced.append(('setting.item_tip', tip['text']))
    elif isinstance(tip, str):
        unvoiced.append(('setting.item_tip', tip))
    note(st.get('ambient_audio'), 'room bed (whole game)')
    for k, v in sounds.items(): note(v, f'sound "{k}"')
    fs = (scn.get('character') or {}).get('footsteps')
    if isinstance(fs, dict):
        for f in fs.get('sounds', []): note(f, f'footstep (volume {fs.get("volume", 1)})')
    for v in scn.get('views', []):
        # a room's own footsteps (walk_area.footsteps, and each walk_area_variants floor's) replace the character's
        # there: iron up the tower, wood below (the panel's round 12 was told every floor sounded like wood)
        floors = [('', v.get('walk_area'))] + [(' (variant floor)', fv.get('walk_area'))
                                              for fv in v.get('walk_area_variants') or [] if isinstance(fv, dict)]
        for tag, wa in floors:
            vfs = wa.get('footsteps') if isinstance(wa, dict) else None
            if isinstance(vfs, dict):
                for f in vfs.get('sounds', []):
                    note(f, f'footstep in {v["id"]}{tag} (volume {vfs.get("volume", 1)})')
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
    for pt in scn.get('patrols', []) or []: walk(pt, f"patrol {pt.get('id', '')}")
    for m in scn.get('meters', []) or []: walk(m, f"meter {m.get('id', '')}")   # on_empty, on_low: the air running out
    for k in ('cutscenes', 'intro_scenes', 'prologue', 'wake', 'dev_skip', 'passwords'):
        walk(st.get(k), f'setting.{k}')
    # a play_sound may name a setting.sounds key instead of a file: list it under the file
    for k in list(where):
        if k in sounds and not os.path.splitext(k)[1]:
            for f in _scn.files(sounds[k]): where.setdefault(f, []).extend(where[k])
            del where[k]
    return where, voices, unvoiced

def footstep_sets(scn):
    """Every footstep set that plays: [(label, [files], volume)]: the character's (where no floor has its own), then
    each room's walk_area and walk_area_variants floors (`footsteps: false` and empty sets left out)."""
    out = []
    def add(label, fs):
        if isinstance(fs, dict) and fs.get('sounds'):
            out.append((label, _scn.files(fs['sounds']), fs.get('volume', 1)))
    add('the character (floors without their own)', (scn.get('character') or {}).get('footsteps'))
    for v in scn.get('views', []):
        add(v['id'], (v.get('walk_area') or {}).get('footsteps') if isinstance(v.get('walk_area'), dict) else None)
        for k, fv in enumerate(v.get('walk_area_variants') or [], 1):
            wa = fv.get('walk_area') if isinstance(fv, dict) else None
            add(f"{v['id']} (variant floor {k})", wa.get('footsteps') if isinstance(wa, dict) else None)
    return out

def measure(f):
    """(seconds, LUFS, looped, peak dBFS) of one file. A clip under akaudio.SHORT_SECS is measured looped as well
    (R128's 400 ms gating reads a 0.2 s footstep as -inf) and the louder reading counts, as advkit.audio.lufs does
    for the validator; `looped` says the looped reading was the one used."""
    x = sfx.load(f)
    secs = len(x) / sfx.SR
    lufs, looped = sfx.loudness(f), False
    if secs < akaudio.SHORT_SECS:
        lp = akaudio.lufs(f, short=True)
        if math.isfinite(lp) and not (math.isfinite(lufs) and lufs >= lp):
            lufs, looped = lp, True
    # the peak of the file's own channels (a mono fold-down of a stereo song adds up to 3 dB that never plays)
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ar', str(sfx.SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, '<f4')
    peak = 20 * math.log10(max(float(abs(y).max()) if len(y) else 0.0, 1e-9))
    return secs, lufs, looped, peak

def heard(lufs_values, volume):
    """A set's loudness as heard: the mean of its files' LUFS plus 20 log10 of its playback volume (None if
    nothing measured or the volume is 0)."""
    vals = [v for v in lufs_values if v is not None and math.isfinite(v)]
    if not vals or not volume or volume <= 0:
        return None
    return sum(vals) / len(vals) + 20 * math.log10(volume)

def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    _scn.out_path(argv[1])
    S, scn, title = _scn.load(argv[0])
    st = scn.get('setting', {})
    where, voices, unvoiced = collect(scn)
    measured = {}    # path -> measure() (each file measured once)

    def row(path, what):
        f = os.path.join(S, path)
        if not os.path.exists(f): return f'| {path} | MISSING | | | {what} |'
        if path not in measured:
            measured[path] = measure(f)
        secs, lufs, looped, peak = measured[path]
        l = (f'{lufs:.1f}' + (' (looped)' if looped else '')) if math.isfinite(lufs) else 'silent'
        return f'| {path} | {secs:.1f} | {l} | {peak:.1f} | {what} |'

    rows = [f'# {title}: audio', '', '## Music, room sound and effects', '',
            '| File | Seconds | LUFS | Peak dBFS | Plays as |', '| --- | --- | --- | --- | --- |']
    for path in sorted(where): rows.append(row(path, ', '.join(sorted(set(where[path]))).replace('|', '/')))
    sets = footstep_sets(scn)
    if sets:
        rows += ['', '## Footsteps as heard', '',
                 'Each set: its files\' mean LUFS (short clips measured looped) plus 20 log10 of its volume, the figure '
                 'advkit.audio\'s footsteps target is stated in.', '',
                 '| Floor | Files | Volume | Mean file LUFS | Heard LUFS |', '| --- | --- | --- | --- | --- |']
        for label, fs, vol in sets:
            vals = []
            for p in fs:
                f = os.path.join(S, p)
                if os.path.exists(f):
                    if p not in measured:
                        measured[p] = measure(f)
                    vals.append(measured[p][1])
            got = [v for v in vals if math.isfinite(v)]
            mean = f'{sum(got) / len(got):.1f}' if got else '-'
            h = heard(vals, vol)
            missing = len(fs) - len(vals)
            rows.append(f'| {label} | {len(fs)}{f" ({missing} missing)" if missing else ""} | {vol} | {mean} | '
                        f'{f"{h:.1f}" if h is not None else "-"} |')
    rows += ['', f'## Voiced lines ({len(voices)} clips)', '', '| File | Seconds | LUFS | Peak dBFS | Line (where) |', '| --- | --- | --- | --- | --- |']
    for path in sorted(voices):
        w, text = voices[path]
        rows.append(row(path, f'"{text}" ({w})'.replace('|', '/')))
    uniq_unvoiced = sorted({t for _, t in unvoiced})
    rows += ['', f'## Lines with no voice clip ({len(uniq_unvoiced)} unique, catch-all fallbacks included)', '']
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
    rows.append(f'LUFS needs 0.4 s of sound, so clips under {akaudio.SHORT_SECS} s (a footstep) are also measured looped and the louder reading counts, '
                '"(looped)" where that was the looped one, as the validator\'s loudness pass measures them. Volumes set in the JSON play on top of these levels.')
    rows.append('Targets: the loudness table in tools/advkit/audio.py (TARGETS; the agent guide, Sound and Voices), stated as heard '
                '(file LUFS + 20 log10 of the playback volume). `python3 tools/advkit/audio.py --check adventure.json` measures every sound against it.')
    mv = st.get('music_volume', 0.3)
    rows.append(f'The LUFS above are the files. The player plays room beds at 35% volume (-9.1 dB) and music at music_volume '
                f'({mv}: {20 * math.log10(mv) if mv > 0 else float("-inf"):.1f} dB); cutscenes also duck them under a voice. A bed file '
                f'at -20 LUFS is heard at about -29, 12 dB under a -16 voice (heard -17). Voices play at 90%, effects at 50%.')
    open(argv[1], 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print(f'{len(where)} sounds, {len(voices)} voice clips, {len(uniq_unvoiced)} unvoiced lines -> {argv[1]}')

if __name__ == '__main__':
    main(sys.argv[1:])
