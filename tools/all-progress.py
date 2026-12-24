"""The all-adventures progress board: one row per adventure in adventures/manifest.json.

Reads each adventure's adventure.json (rooms and the doors between them, distinct death cards, points), its latest
panel (reviews/<id>/latest.json: the row's phase line starts from it, so it never goes stale) and its
progress status (tools/advkit/progress.py: panel scores from reviews/<id>/latest.json, voiced lines, build steps,
open issues; the cost to finish: voice credits from the silent lines, Gemini dollars and the summary of what it takes
to reach 9.0 from `to_nine` in scripts/progress.json), and writes one JSON file of rows for the owner's "All adventures progress" dashboard.

    python3 tools/all-progress.py <out-dir> [--thumbs] [--blobs blobs.json]
        # writes <out-dir>/all_adventures.json (and per-adventure status files); --thumbs also writes each room's
        # 192x108 thumbnail to <out-dir>/thumbs/<adventure>__<view>.webp; --blobs maps those names to their uploaded urls

Then upload the file to the dashboard and point its `adv` dataset at the new /_blob/ url (CLAUDE.md → Links).
"""
import os, subprocess
import json, sys, re, collections
S = sys.argv[1]
BLOBS = {}
if '--blobs' in sys.argv:
    BLOBS = json.load(open(sys.argv[sys.argv.index('--blobs') + 1]))
THUMBS = '--thumbs' in sys.argv

def thumb(a, view):
    """A 192x108 WebP of the room's painting under <out-dir>/thumbs/<adventure>__<view>.webp; its uploaded url if known."""
    key = f'{a}__{view["id"]}'
    if THUMBS and view.get('background_file'):
        from PIL import Image
        src = f'adventures/{a}/{view["background_file"]}'
        if os.path.exists(src):
            os.makedirs(f'{S}/thumbs', exist_ok=True)
            im = Image.open(src).convert('RGB'); im.thumbnail((192, 108), Image.NEAREST if im.width <= 960 else Image.LANCZOS)
            im.save(f'{S}/thumbs/{key}.webp', quality=80)
    return BLOBS.get(key)
os.makedirs(f'{S}/allprog', exist_ok=True)
for _a in json.load(open('adventures/manifest.json')):
    subprocess.run([sys.executable, 'tools/advkit/progress.py', f'adventures/{_a}', '--out', f'{S}/allprog/{_a}.json'],
                   check=True, stdout=subprocess.DEVNULL)
ids = json.load(open('adventures/manifest.json'))
SHORT = {'follow-the-water':'Follow the Water','wreck-of-the-marguerite':'The Wreck of the Marguerite','blackmarsh':'Blackmarsh Supermax',
 'as-big-as-it-looks':'As Big as It Looks','halfmoon-ledge':'The Light at Halfmoon Ledge','tilly-and-the-attic-door':'Tilly and the Attic Door',
 'moon-in-the-millpond':'The Moon Fell in the Millpond','the-harvest':'The Harvest','wren-and-the-frozen-flame':'Wren and the Frozen Flame'}

PANEL_TALK = re.compile(r'\b\d\.\d\d\b|panel round|\bround \d+\s*[:(]|\bround \d+ (done|running)', re.I)

def phase_line(rv, note):
    """The row's phase: the panel line read from reviews/<id>/latest.json (its round, date, average, colour and how
    many reviewers are ready), so it can never go stale; then the sentences of the status file's own `phase` that say
    no panel result (what is being done, what is on hold), since a score written there by hand goes stale the next
    round (round 16: Follow the Water's said "Panel round 10 done" six rounds on)."""
    parts = []
    if rv.get('round') is not None and rv.get('average') is not None:
        ps = rv.get('personas') or []
        ready = sum(1 for x in ps if x.get('ready'))
        parts.append(f"Panel round {rv['round']} ({rv.get('date', '?')}): {rv['average']:.2f}, {rv.get('status', '?')}, "
                     f"{ready} of {len(ps)} ready")
    keep = [x for x in re.split(r'(?<=[.;])\s+', re.sub(r'\s+', ' ', note or '').strip())
            if x and not PANEL_TALK.search(x)]
    if keep:
        text = ' '.join(keep).rstrip(' ;,')
        parts.append(text[:1].upper() + text[1:])
    return '. '.join(p.rstrip('.') for p in parts) + ('.' if parts else '')

def targets(node, out):
    if isinstance(node, dict):
        if node.get('type') == 'set_view' and isinstance(node.get('view'), str): out.append(node['view'])
        for v in node.values(): targets(v, out)
    elif isinstance(node, list):
        for v in node: targets(v, out)

def death_titles(node, out):
    if isinstance(node, dict):
        if node.get('type') == 'game_over' and node.get('result') != 'win' and not node.get('celebrate'):
            out.add(node.get('title') or node.get('reason', '')[:40])
        for v in node.values(): death_titles(v, out)
    elif isinstance(node, list):
        for v in node: death_titles(v, out)
    return out

def count_type(node, t):
    n = 0
    if isinstance(node, dict):
        if node.get('type') == t: n += 1
        for v in node.values(): n += count_type(v, t)
    elif isinstance(node, list):
        for v in node: n += count_type(v, t)
    return n

DIRS = {'W':(-1,0),'E':(1,0),'N':(0,-1),'S':(0,1)}
def build_map(adv, adv_id=''):
    views = {v['id']: v for v in adv['views']}
    objs = {o['id']: o for o in adv.get('objects', [])}
    rooms = [v for v in adv['views'] if not v.get('back_label') and v.get('walk_area') is not None]
    if not rooms: rooms = [v for v in adv['views'] if not v.get('back_label')]
    rid = {v['id'] for v in rooms}
    edges = {}
    for v in rooms:
        for oid in v.get('objects', []):
            o = objs.get(oid) if isinstance(oid, str) else oid
            if not o: continue
            t = []; targets(o.get('interactions', []), t)
            for to in t:
                if to in rid and to != v['id']:
                    p = o.get('position', {}); s = o.get('size', {})
                    cx = p.get('x', 480) + s.get('width', 0)/2; cy = p.get('y', 360) + s.get('height', 0)/2
                    d = 'W' if cx < 200 else 'E' if cx > 760 else 'N' if cy < 300 else 'S'
                    edges.setdefault((v['id'], to), d)
    start = adv.get('setting', {}).get('start_view') or adv.get('setting', {}).get('initial_view')
    if start not in rid: start = rooms[0]['id']
    pos = {start: (0, 0)}; taken = {(0, 0)}; q = collections.deque([start])
    adj = collections.defaultdict(list)
    for (a, b), d in edges.items(): adj[a].append((b, d))
    for (a, b), d in edges.items():
        inv = {'W':'E','E':'W','N':'S','S':'N'}[d]
        if (b, a) not in edges: adj[b].append((a, inv))
    def place(n, x, y):
        best = None
        for r in range(0, 6):
            for dx in range(-r, r+1):
                for dy in range(-r, r+1):
                    if max(abs(dx), abs(dy)) != r: continue
                    if (x+dx, y+dy) not in taken:
                        best = (x+dx, y+dy); break
                if best: break
            if best: break
        pos[n] = best; taken.add(best)
    while True:
        while q:
            a = q.popleft(); ax, ay = pos[a]
            for b, d in adj[a]:
                if b in pos: continue
                dx, dy = DIRS[d]; place(b, ax+dx, ay+dy); q.append(b)
        rest = [v['id'] for v in rooms if v['id'] not in pos]
        if not rest: break
        mx = max(x for x, y in taken) + 2; place(rest[0], mx, 0); q.append(rest[0])
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    nodes = [{'id': k, 'name': views[k].get('name', k), 'x': x-min(xs), 'y': y-min(ys), 'start': k == start, 'thumb': thumb(adv_id, views[k])} for k, (x, y) in pos.items()]
    links = sorted({tuple(sorted(e)) for e in edges})
    return {'nodes': nodes, 'links': [list(l) for l in links], 'w': max(xs)-min(xs)+1, 'h': max(ys)-min(ys)+1}

rows = []
for i, a in enumerate(ids):
    adv = json.load(open(f'adventures/{a}/adventure.json'))
    st = json.load(open(f'{S}/allprog/{a}.json'))
    notes = json.load(open(f'adventures/{a}/scripts/progress.json'))
    met = {m['metric']: m for m in st['metrics']}
    vl = met.get('Voiced lines', {})
    pn = st.get('panel_now') or {}
    pl = st.get('panel_latest') or []
    low = min(pl, key=lambda p: p['score']) if pl else None
    steps = st.get('steps', [])
    done = sum(1 for s in steps if s['state'] == 'done')
    issues = [re.sub(r'\s+', ' ', x['issue']) for x in st.get('issues', []) if not x['issue'].startswith('Spend on record')][:3]
    deaths = len(death_titles(adv, set()))
    hist = [p['average'] for p in st.get('panel', [])]
    m = build_map(adv, a)
    rv = json.load(open(f'reviews/{a}/latest.json')) if os.path.exists(f'reviews/{a}/latest.json') else {}
    rows.append({
        'order': i+1, 'id': a, 'title': SHORT.get(a, st['title']),
        'phase': phase_line(rv, st['now']['phase']),
        'rooms': len(m['nodes']), 'items': len(adv.get('items', [])), 'points': adv.get('setting', {}).get('max_score') or met.get('Points', {}).get('value'),
        'deaths': deaths,
        'panel_round': pn.get('round'), 'panel_date': pn.get('date'), 'panel_avg': pn.get('average'),
        'ready': pn.get('ready'), 'personas': pn.get('personas'),
        'at9': sum(1 for p in pl if p['score'] >= 9), 'low_persona': low and low['persona'], 'low_score': low and low['score'],
        'gap_to_9': round(9 - pn['average'], 2) if pn.get('average') else None,
        'voiced': vl.get('value'), 'voice_total': vl.get('cap'),
        'voice_pct': round(100*vl['value']/vl['cap']) if vl.get('cap') else None,
        'steps_done': done, 'steps_total': len(steps), 'completion_pct': round(100*done/len(steps)) if steps else None,
        'voice_credits': sum(f.get('credits', 0) for f in st.get('finish', [])),
        'voice_payoff_credits': sum(f.get('credits', 0) for f in st.get('finish', []) if f['part'].startswith('Payoff')),
        'gemini_usd': (notes.get('to_nine') or {}).get('gemini_usd', 0),
        'owner_music': any('Music' in (o.get('item') or o.get('what') or '') for o in st.get('other_cost', [])),
        'to_nine': (notes.get('to_nine') or {}).get('text', ''),
        'issues': json.dumps(issues),
        'detail': json.dumps({
            'why': rv.get('why', ''), 'next': [str(n) for n in (rv.get('next') or [])][:6],
            'personas': [{'persona': p.get('persona'), 'score': p.get('score'), 'potential': p.get('potential'), 'ready': bool(p.get('ready')),
                          'verdict': p.get('verdict', ''), 'top': [i.get('title') for i in sorted(p.get('improvements') or [], key=lambda i: -(i.get('gain') or 0))][:2]}
                         for p in rv.get('personas', [])],
            'steps': [[s['step'], s['state']] for s in steps],
            'checks': [[c['check'], c['result']] for c in st.get('checks', [])],
            'finish': [[f['part'], f.get('lines'), f.get('credits')] for f in st.get('finish', [])],
            'issues': [re.sub(r'\s+', ' ', x['issue']) for x in st.get('issues', [])],
        }), 'scores': json.dumps([[p['persona'], p['score'], bool(p.get('ready'))] for p in pl]), 'history': json.dumps(hist), 'map': json.dumps(m),
    })
json.dump({'rows': rows, 'meta': [{'label': 'Built from', 'value': 'adventures/<id>/adventure.json, tools/advkit/progress.py per adventure (scripts/progress.json + reviews/<id>/latest.json)'}]}, open(f'{S}/all_adventures.json', 'w'), indent=1)
for r in rows: print(r['title'], r['rooms'], r['deaths'], r['panel_avg'], r['voice_pct'], r['completion_pct'], json.loads(r['map'])['w'], json.loads(r['map'])['h'], len(json.loads(r['map'])['links']))
