#!/usr/bin/env python3
"""A listener for takes nobody has heard: Gemini writes down what each clip says and how it sounds, so a slurred word, a
read-out tag or the wrong age is caught before the batch. python3 scripts/hear.py clip.mp3 ... (a fraction of a cent each)"""
import base64, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
def hear(p):
    b = {'contents': [{'parts': [{'text': 'Transcribe this clip exactly (every word actually spoken, nothing added). Then judge the voice: apparent age, accent, sex, mood, pace, any lisp, artefact, glitch or noise. JSON only: {"words": "...", "voice": "...", "faults": "none or what"}'}, {'inline_data': {'mime_type': 'audio/mp3', 'data': base64.b64encode(open(p, 'rb').read()).decode()}}]}], 'generationConfig': {'responseMimeType': 'application/json'}}
    k = os.environ.get('GEMINI_API_KEY', 'x')
    r = subprocess.run(['curl', '-sS', '-K', '-', '-X', 'POST', f'https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get("HEAR_MODEL", "gemini-3.5-flash")}:generateContent', '-H', 'Content-Type: application/json', '--data-binary', '@-' if False else json.dumps(b)] if len(json.dumps(b)) < 100000 else ['true'], input=f'header = "x-goog-api-key: {k}"\n', capture_output=True, text=True)
    if not r.stdout:
        f = p + '.json'; open(f, 'w').write(json.dumps(b)); r = subprocess.run(['curl', '-sS', '-K', '-', '-X', 'POST', f'https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get("HEAR_MODEL", "gemini-3.5-flash")}:generateContent', '-H', 'Content-Type: application/json', '--data-binary', '@' + f], input=f'header = "x-goog-api-key: {k}"\n', capture_output=True, text=True); os.remove(f)
    try: return p, json.loads(json.loads(r.stdout)['candidates'][0]['content']['parts'][0]['text'])
    except Exception: return p, r.stdout[:300]
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for p, j in ex.map(hear, sys.argv[1:]): print(os.path.basename(p), json.dumps(j, ensure_ascii=False))
