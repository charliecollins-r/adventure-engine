"""Shared by the playthrough's Python tools: find an adventure from its id, wherever the tool is run from."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def load(adventure_id):
    d = os.path.join(ROOT, 'adventures', adventure_id)
    f = os.path.join(d, 'adventure.json')
    if not os.path.exists(f):
        sys.exit(f'no adventure at adventures/{adventure_id}/adventure.json')
    s = json.load(open(f, encoding='utf-8'))
    return d, s, (s.get('metadata') or {}).get('title') or adventure_id

def files(x):
    """A sound field may be a path, a list of paths, or {file: ...} objects."""
    if not x: return []
    if isinstance(x, str): return [x]
    if isinstance(x, dict): return [x.get('file') or x.get('path')] if (x.get('file') or x.get('path')) else []
    return [p for y in x for p in files(y)]
