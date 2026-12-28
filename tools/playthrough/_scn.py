"""Shared by the playthrough's Python tools: find an adventure from its id or its path, wherever the tool is run from."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# an adventure id is a folder name under adventures/: no separators, never '.' or '..' (it can't climb out)
_ID = re.compile(r'^(?!\.{1,2}$)[A-Za-z0-9._-]+$')

def locate(arg):
    """The adventure a tool was given, as (its folder, its adventure.json): an id (`halfmoon-ledge`, looked up under
    adventures/), a path to an adventure.json (any name ending .json, as the validator takes), or a path to the
    adventure's folder. Exits with a message when there is none."""
    if arg.endswith('.json') or os.sep in arg or (os.altsep and os.altsep in arg):
        f = os.path.abspath(arg)
        if os.path.isdir(f):
            f = os.path.join(f, 'adventure.json')
        if not os.path.isfile(f):
            sys.exit(f'no adventure at {arg}')
        return os.path.dirname(f), f
    if not _ID.match(arg):
        sys.exit(f'not an adventure id or path: {arg!r}')
    d = os.path.join(ROOT, 'adventures', arg)
    f = os.path.join(d, 'adventure.json')
    if not os.path.exists(f):
        sys.exit(f'no adventure at adventures/{arg}/adventure.json')
    return d, f

def out_path(path):
    """A report's output path, refused when it would overwrite an adventure.json (Dec 28 2026: a wrapper that put its
    adventure first was given the shared tool's arguments, and the report replaced the game's adventure.json)."""
    if os.path.basename(os.path.normpath(path)).lower() == 'adventure.json' or os.path.isdir(path):
        sys.exit(f'refusing to write the report over {path}: give a report path (e.g. out.md)')
    return path

def load(adventure):
    """(folder, the parsed adventure, its title) for an adventure id or path (locate())."""
    d, f = locate(adventure)
    s = json.load(open(f, encoding='utf-8'))
    return d, s, (s.get('metadata') or {}).get('title') or os.path.basename(d)

def files(x):
    """A sound field may be a path, a list of paths, or {file: ...} objects."""
    if not x: return []
    if isinstance(x, str): return [x]
    if isinstance(x, dict): return [x.get('file') or x.get('path')] if (x.get('file') or x.get('path')) else []
    return [p for y in x for p in files(y)]
