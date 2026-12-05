"""Master the intro's audio (and the in-game narration in audio/voice/) to consistent loudness, so voices sit
clearly above effects, ambience and music.

    cd scenarios/the-harvest && python3 scripts/master_intro_audio.py     # needs ffmpeg

The untouched originals live in intro/audio/source/ (copied there on the first run); the mastered files
in intro/audio/ are rebuilt from them every run, so this is safe to repeat after replacing a source clip.
Each clip is measured (EBU R128 integrated loudness) and gained to its target, with a limiter on peaks.
In the player, voices then play at full volume, music and loops are ducked further while a voice speaks.
"""
import glob, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio


def level(src, dst, target, af='', bitrate='160k'):
    """`src` (through the filters `af`, if any) gained to exactly `target` LUFS under the -1 dBTP limiter, written to
    `dst` with its channels. advkit.audio.master measures again after the limiter until it lands (the one-pass gain
    this script used fell 1-2 dB short on voices, under the loudness table). Returns the source's loudness."""
    ch = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels',
                             '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip() or 1)
    with tempfile.TemporaryDirectory() as tmp:
        if af:
            pre = os.path.join(tmp, 'pre.wav')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, pre], check=True)
            src = pre
        measured = audio.lufs(src)
        audio.master(src, dst, target, limit=0.89, channels=ch, bitrate=bitrate)
    return measured


# integrated loudness targets (LUFS): voices on top, events below, beds well below
TARGETS = {
    'narr_': -16, 'radio_': -20,          # the radio sits a little under the narrator
    'sfx_taken': -20, 'sfx_swell': -21, 'sfx_glass_crack': -21,
    'sfx_heartbeat_fast': -24, 'sfx_scan': -25, 'sfx_tool': -26,
    'sfx_underwater': -27, 'sfx_breath_loop': -30,
    'music_intro': -22, 'music_dread': -24, 'sting_dread': -19,
    'title_hit': -20, 'rumble_deep': -21, 'rumble_hold': -21, 'rumble': -24, 'blast': -16,   # specific names before their prefix
}
os.makedirs('intro/audio/source', exist_ok=True)

# The intro's ambient bed: "Stargazer" (audio/source/ambient_vastness.wav, credits in the README), made seamlessly loopable
# (the last 6 s crossfaded into the start) and mastered quiet, well under the voices.
BED_SRC, BED = 'audio/source/ambient_vastness.wav', 'intro/audio/bed_stargazer.mp3'
import numpy as np, wave
raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', BED_SRC, '-f', 's16le', '-ac', '2', '-ar', '44100', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32)
n = 6 * 44100                                   # crossfade the last 6 s into the first 6 s
ramp = np.linspace(0, 1, n)[:, None]
loop = x[:-n].copy(); loop[:n] = x[:n] * ramp + x[-n:] * (1 - ramp)
tmp = 'intro/audio/source/_bed.wav'
w = wave.open(tmp, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes(np.clip(loop, -32768, 32767).astype(np.int16).tobytes()); w.close()
out = subprocess.run(['ffmpeg', '-nostats', '-i', tmp, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
g = -27 - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={g:.2f}dB,alimiter=limit=0.89:level=false', '-b:a', '160k', BED], check=True)
os.remove(tmp); print(f'{BED}: looped, -27 LUFS')
# written and levelled by other scripts (left alone here, or this would undo them): the helmet radio's song, its outro and
# squelch (make_radio_rock.py, -28.5 by the owner's ear) and the spacewalk bed (match() below)
OWNED_ELSEWHERE = {'bed_stargazer.mp3', 'radio_rock.mp3', 'radio_rock_out.mp3', 'radio_squelch.mp3', 'bed_space_ambience.mp3'}
for f in sorted(x for x in glob.glob('intro/audio/*.mp3') if os.path.basename(x) not in OWNED_ELSEWHERE):
    name = os.path.basename(f)
    src = f'intro/audio/source/{name}'
    if not os.path.exists(src): shutil.copy(f, src)
    target = next((v for k, v in TARGETS.items() if name.startswith(k)), None)
    if target is None: print(f'{name}: no target, left as is'); continue
    measured = level(src, f, target)
    print(f'{name}: {measured:6.1f} -> {target} LUFS ({target - measured:+.1f} dB)')

# In-game narration (audio/voice/*.mp3): the same treatment, originals kept in audio/voice/source/.
os.makedirs('audio/voice/source', exist_ok=True)
for f in sorted(glob.glob('audio/voice/*.mp3')):
    name = os.path.basename(f); src = f'audio/voice/source/{name}'
    if not os.path.exists(src): shutil.copy(f, src)
    measured = level(src, f, -16)
    print(f'voice/{name}: {measured:6.1f} -> -16 LUFS ({-16 - measured:+.1f} dB)')

# The new intro's voice lines (intro/audio/v2/, script in the "First Impression" doc): originals in intro/audio/v2/source/,
# named by line id (sound effects by name). Relay Control (c*) sits 9.5 dB under the pilot (owner: two thirds as loud, twice) (p*, n*: the Silas voice, -16 like the room narration).
# the new intro's sound effects, under the voices (same scale as TARGETS above)
V2_SFX = {'breath_loop': -30.5, 'panel': -26, 'stars_out': -22, 'harvest': -20, 'scan': -25, 'pod': -27, 'heartbeat': -24, 'glass': -21, 'crash': -19}
# clips cut short (seconds kept, with a fade over the last 0.8 s): the crash download holds the same crash twice, the
# second 3.9 s after the first, which played as a stray, half-faded second crash before the wake-up
V2_TRIM = {'crash': 4.2}
for src in sorted(glob.glob('intro/audio/v2/source/*.mp3')):
    name = os.path.basename(src)
    target = V2_SFX.get(name[:-4], -25.5 if name[0] in 'cr' else -16)
    if name == 'breath_loop.mp3':
        # seamless loop: the last 1.5 s crossfaded into the start
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 's16le', '-ac', '2', '-ar', '44100', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(r, np.int16).reshape(-1, 2).astype(np.float32); n = int(1.5 * 44100); ramp = np.linspace(0, 1, n)[:, None]
        lp = x[:-n].copy(); lp[:n] = x[:n] * ramp + x[-n:] * (1 - ramp)
        src = 'intro/audio/v2/source/_loop.wav'
        w = wave.open(src, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes(np.clip(lp, -32768, 32767).astype(np.int16).tobytes()); w.close()
        # softened (owner: too harsh and a bit metallic against the ambient bed): the ring at 1.73 kHz (and its
        # octave) notched out, everything above ~1.4 kHz rolled off steeply and each breath's swell evened out, so it
        # sits far back under the scene as a presence, not a pulse (at -42 LUFS the review panel couldn't hear it; -34
        # was heard at -43.6 as a room bed at 0.35, under the loudness table's floor of -40, so -30.5: heard at -39.6)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af',
                        'highpass=f=150,equalizer=f=1730:t=q:w=4:g=-18,equalizer=f=3460:t=q:w=4:g=-10,lowpass=f=1400,lowpass=f=1400,acompressor=threshold=-32dB:ratio=4:attack=250:release=1200', src + '.soft.wav'], check=True)
        os.replace(src + '.soft.wav', src)
    cut = V2_TRIM.get(name[:-4])
    measured = level(src, f'intro/audio/v2/{name}', target, f'atrim=0:{cut},afade=t=out:st={cut - 0.8}:d=0.8' if cut else '')
    if src.endswith('_loop.wav'): os.remove(src)
    print(f'v2/{name}: {measured:6.1f} -> {target} LUFS ({target - measured:+.1f} dB)')

# Death sounds (audio/deaths/, one per kind of death; prompts in the "First Impression" doc): originals in
# audio/deaths/source/, mastered to -18 LUFS, a little over the room ambience, with a short fade at the end.
os.makedirs('audio/deaths/source', exist_ok=True)
for src in sorted(glob.glob('audio/deaths/source/*.mp3')):
    name = os.path.basename(src)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    measured = level(src, f'audio/deaths/{name}', -18, f'afade=t=out:st={max(0, dur - 0.4):.2f}:d=0.4')
    print(f'deaths/{name}: {measured:6.1f} -> -18 LUFS ({-18 - measured:+.1f} dB)')

# The opening's voiced lines (intro/audio/v2/voice/: s* the pilot, w01 waking up, t* the tips; ids in first_floor/opening.py
# LINES): originals in intro/audio/v2/voice/source/, mastered to -16 LUFS like the room narration.
os.makedirs('intro/audio/v2/voice/source', exist_ok=True)
for src in sorted(glob.glob('intro/audio/v2/voice/source/*.mp3')):
    name = os.path.basename(src)
    if os.path.getsize(src) == 0:   # an empty placeholder (t01: no source kept): level the installed clip in place
        dst = f'intro/audio/v2/voice/{name}'
        if os.path.exists(dst) and abs(audio.lufs(dst) + 16) > 0.5:
            with tempfile.TemporaryDirectory() as tmp:
                keep = os.path.join(tmp, name)
                shutil.copy(dst, keep)
                level(keep, dst, -16)
        print(f'v2/voice/{name}: empty source, the installed clip levelled in place'); continue
    level(src, f'intro/audio/v2/voice/{name}', -16)
print(f'v2/voice: {len(glob.glob("intro/audio/v2/voice/source/*.mp3"))} line(s) mastered to -16 LUFS')

# Menu ambience (audio/menu/, the owner's ElevenLabs clips, ~10 s each): originals in audio/menu/source/, made into
# seamless loops (the last 2 s crossfaded into the start) and mastered to -21 LUFS, a quiet bed under the title screen.
os.makedirs('audio/menu/source', exist_ok=True)
for src in sorted(glob.glob('audio/menu/source/*.mp3')):
    name = os.path.basename(src)
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 's16le', '-ac', '2', '-ar', '44100', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.int16).reshape(-1, 2).astype(np.float32); n = int(2.0 * 44100); ramp = np.linspace(0, 1, n)[:, None]
    lp = x[:-n].copy(); lp[:n] = x[:n] * ramp + x[-n:] * (1 - ramp)
    tmp = 'audio/menu/source/_loop.wav'
    w = wave.open(tmp, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes(np.clip(lp, -32768, 32767).astype(np.int16).tobytes()); w.close()
    out = subprocess.run(['ffmpeg', '-nostats', '-i', tmp, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    measured = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); gain = -21 - measured
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false', '-b:a', '160k', f'audio/menu/{name}'], check=True)
    os.remove(tmp)
    print(f'menu/{name}: {measured:6.1f} -> -21 LUFS ({gain:+.1f} dB), looped')

# The swap (owner's call): the title screen plays the Stargazer bed and the spacewalk plays menu clip 2, each matched to
# the loudness of the track it replaced (the menu bed at -21.4 LUFS, the spacewalk's at -27.5, played at music volume 0.28).
def match(src, dst, target):
    out = subprocess.run(['ffmpeg', '-nostats', '-i', src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    measured = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); gain = target - measured
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false', '-b:a', '160k', dst], check=True)
    print(f'{dst}: {measured:6.1f} -> {target} LUFS ({gain:+.1f} dB)')
match('intro/audio/bed_stargazer.mp3', 'audio/menu/menu_stargazer.mp3', -21.4)
match('audio/menu/menu_ambience_2.mp3', 'intro/audio/bed_space_ambience.mp3', -27.5)
