#!/usr/bin/env python3
"""A listener for takes nobody has heard: Gemini writes down what each clip says and how it sounds, so a slurred word, a
read-out tag or the wrong age is caught before the batch.

    python3 scripts/hear.py audio/voice/jory_001.mp3 ...     (a fraction of a cent each)

Prints only the clips that differ from their line as written (audio/voice/voices.json) or have a fault.
"""

import base64, difflib, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

MODEL = os.environ.get('HEAR_MODEL', 'gemini-3.5-flash')
URL = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent'
ASK = (
    'Transcribe this clip exactly (every word actually spoken, nothing added). Then judge the voice: apparent age, accent, sex, '
    'mood, pace, any lisp, artefact, glitch or noise. JSON only: {"words": "...", "voice": "...", "faults": "none or what"}'
)


def hear(path):
    """(path, {words, voice, faults}), or the raw answer when it isn't JSON."""
    clip = base64.b64encode(open(path, 'rb').read()).decode()
    body = {
        'contents': [{'parts': [{'text': ASK}, {'inline_data': {'mime_type': 'audio/mp3', 'data': clip}}]}],
        'generationConfig': {'responseMimeType': 'application/json'},
    }
    with tempfile.NamedTemporaryFile('w', suffix='.json') as f:
        json.dump(body, f)
        f.flush()
        key = os.environ.get('GEMINI_API_KEY', 'x')  # on stdin, so it never shows in a process list
        r = subprocess.run(
            ['curl', '-sS', '-K', '-', '-X', 'POST', URL, '-H', 'Content-Type: application/json', '--data-binary', '@' + f.name],
            input=f'header = "x-goog-api-key: {key}"\n',
            capture_output=True,
            text=True,
        )
    try:
        return path, json.loads(json.loads(r.stdout)['candidates'][0]['content']['parts'][0]['text'])
    except (KeyError, ValueError):
        return path, r.stdout[:300]


def plain(text):
    return re.sub(r'[^a-z ]', '', text.lower().replace('-', ' ')).split()


if __name__ == '__main__':
    written = {v: k for k, v in json.load(open('audio/voice/voices.json', encoding='utf-8')).items()}
    with ThreadPoolExecutor(4) as pool:
        for path, heard in pool.map(hear, sys.argv[1:]):
            ok = isinstance(heard, dict)
            line = written.get(path)
            near = difflib.SequenceMatcher(None, plain(line), plain(heard.get('words', '') if ok else '')).ratio() if line else None
            fault = ok and str(heard.get('faults', 'none')).lower().rstrip('.') not in ('none', '')
            if near is None or near < 0.86 or fault:
                print(os.path.basename(path), near and round(near, 2), json.dumps(heard, ensure_ascii=False), '| written:', line)
    print(len(sys.argv) - 1, 'heard')
