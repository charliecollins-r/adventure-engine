"""Generate the opening's pilot lines with the ElevenLabs API, then master them like master_intro_audio.py does.

    cd adventures/the-harvest && python3 scripts/tts_intro_lines.py                 # every pilot line
    python3 scripts/tts_intro_lines.py s05 p3 --voice <voice_id>                   # just these lines
    python3 scripts/tts_intro_lines.py --install <dir>                              # takes made elsewhere (the ElevenLabs
                                                                                    # connector), named <line id>.mp3
    python3 scripts/build_first_floor.py                                            # then wire the new clips in

Needs ELEVENLABS_API_KEY in the environment (never in a file in the repo). The texts come from first_floor/opening.py, so
a rewritten line is regenerated as written: P0-P6 (spoken to Relay, and in the cutscene) and LINES s01-s25 (his
thoughts), w01 (waking up) and t01-t10 (the tips). Relay Control (r*, c*) is a different voice and is not touched.
Originals go to intro/audio/v2/source/ and intro/audio/v2/voice/source/; the game's copies are mastered to -16 LUFS.
The default voice is "Brian - Deep, Resonant and Comforting" (a free-plan voice; library voices such as Silas need a
paid plan through the API). The earlier Silas takes are in git history (intro/audio/source/retired_silas/, deleted Dec 7 2026).
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request

BRIAN = 'nPczCjzI2devNBz1zQrb'
args = sys.argv[1:]
install = None
if '--install' in args:
    i = args.index('--install'); install = args[i + 1]; del args[i:i + 2]
voice = BRIAN
if '--voice' in args:
    i = args.index('--voice'); voice = args[i + 1]; del args[i:i + 2]

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from first_floor import opening as intro   # noqa: E402
A = 'intro/audio/v2/'
lines = {k.lower(): (getattr(intro, k), A + 'source/', A) for k in ('P0', 'P1', 'P3', 'P4', 'P5', 'P6')}
lines.update({k: (t, A + 'voice/source/', A + 'voice/') for k, t in intro.LINES.items()})
ids = args or list(lines)
todo = [(i, *lines[i]) for i in ids if i in lines]
missing = [i for i in ids if i not in lines]
if missing: sys.exit(f'unknown line ids: {missing}')
if install:
    import shutil
    ids = args or [os.path.basename(f)[:-4] for f in sorted(os.listdir(install)) if f.endswith('.mp3')]
    todo = [(i, *lines[i]) for i in ids if i in lines]
else:
    print(f'{len(todo)} line(s), {sum(len(t) for _, t, _, _ in todo)} characters, voice {voice}')


def speak(text):
    body = json.dumps({'text': text, 'model_id': 'eleven_multilingual_v2',
                       'voice_settings': {'stability': 0.5, 'similarity_boost': 0.75}}).encode()
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128', data=body,
                                 headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
    for attempt in range(4):                       # the API now and then refuses a request; wait and try again
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if attempt == 3 or e.code not in (401, 429, 500, 502, 503):
                raise
            time.sleep(3 * (attempt + 1))


def master(src, dst, target=-16):
    out = subprocess.run(['ffmpeg', '-nostats', '-i', src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    gain = target - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false', '-b:a', '160k', dst], check=True)


for lid, text, src_dir, dst_dir in todo:
    os.makedirs(src_dir, exist_ok=True)
    src = f'{src_dir}{lid}.mp3'
    if install:
        shutil.copy(os.path.join(install, lid + '.mp3'), src)
    else:
        open(src, 'wb').write(speak(text))
    master(src, f'{dst_dir}{lid}.mp3')
    print(f'  {lid}: {text[:70]}')
