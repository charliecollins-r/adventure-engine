#!/usr/bin/env python3
"""Update progress/status.json (the owner's dashboard reads it): status.py "<phase>" "<next>" [blocker ...]. The spend is
read from the logs (advkit.imagegen and every credits.log), never typed."""
import datetime, glob, json, os, re, sys
SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SCN, '../../tools'))
from advkit import imagegen
p = os.path.join(SCN, 'progress', 'status.json'); d = json.load(open(p))
cr = 0
for f in glob.glob(os.path.join(SCN, '**', 'credits.log'), recursive=True):
    for l in open(f):
        c = l.rstrip('\n').split('\t'); m = re.search(r'~?(\d+(?:\.\d+)?)', c[3] if len(c) > 3 else ''); cr += float(m.group(1)) if m else 0
d.update(phase=sys.argv[1], next=sys.argv[2], blockers=sys.argv[3:], updated=datetime.datetime.now(datetime.timezone.utc).strftime('%FT%TZ'))
d['spend'] = {'gemini_usd': round(imagegen.spent(SCN)[0], 3), 'elevenlabs_credits': round(cr)}
T = json.load(open(os.path.join(SCN, 'scripts/voice_takes.json'), encoding='utf-8'))['takes']
d['voice_waiting'] = {'count': 0, 'lines': [{'clip': t['clip'], 'text': t['text']} for t in T if not os.path.exists(os.path.join(SCN, t['take']))]}; d['voice_waiting']['count'] = len(d['voice_waiting']['lines'])
json.dump(d, open(p, 'w'), indent=1, ensure_ascii=False); print(d['spend'])
