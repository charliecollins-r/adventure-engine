#!/usr/bin/env python3
"""Blackmarsh: every way through the first chow's day reaches the chow hall (owner, Dec 17 2026: "it's letting me just
not go to chow"). Builds route variants from route.json's opening (to the pencil, day 2 morning) and replays each with
tools/playthrough/route-check.mjs to a closing `reach` of the chow hall; exit 1 if one doesn't get there.

The request is written in the morning (approved by that evening), the evening or the night (approved at the next wake);
then the day is slept away ("Sleep till chow"), refused at the door ("Not today."), spent in the yard, or dawdled in the
cell; Dunleavy's call is answered "Coming." or "Not yet." (both take him). route-check runs delays at once, as the soft-lock search does: the real-time windows (a click while he lies there
after "Sleep till chow") are closed in the generator (cell.py, chow_now()) and played in the browser by hand.

    python3 adventures/blackmarsh/scripts/playthrough/chow_paths.py [--keep DIR]   (make.py check runs it)"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '../../../..'))
ROUTE = json.load(open(os.path.join(HERE, 'route.json')))
assert ROUTE[60] == {"do": "examine", "item": "broken_radio"}, "route.json's opening changed: re-cut BASE"
BASE = ROUTE[:61]   # day 1, then day 2 morning (a shower day) up to the pencil and the radio


def I(o, v, **k): return {"do": "interact", "obj": o, "verb": v, **k}
def C(label, **k): return {"do": "choose", "label": label, **k}


REACH = {"do": "reach", "view": "chow_hall"}
# round 29: Dunleavy's call is a question ("Coming." / "Not yet."); both answers take him, so the dawdling days say no
COMING, NOT_YET = C("Coming.", wait=9000), C("Not yet.", wait=9000)
SHOWERS = [I("cell_door", "hand", wait=10500), I("shower_bars", "hand"), C("Done. Take me back.")]   # day 2: Kroll comes, straight back
WRITE = [I("request_form", "use_item", item="pencil_stub"), C("On the front"), C("Nothing more.")]
TO_MORNING = [I("bunk", "hand", wait=600), C("Sleep right through to morning.", wait=5500)]
VIA_NIGHT = [I("bunk", "hand", wait=600), C("Sleep, and wake up in the night.", wait=4800)]
NIGHT_TO_MORNING = [I("bunk", "hand", wait=600), C("Sleep till morning", wait=5500)]
DAY = {   # the chow day (a yard day), from its morning
    "sleep": [I("bunk", "hand", wait=600), C("Sleep till chow.", wait=9000)],
    "not-today": [I("cell_door", "hand"), C("Not today.")],
    "yard": [I("cell_door", "hand"), C("Yard. Yes."), I("yard_gate", "hand"), C("Done. Take me back in.")],
    # Preacher's talk comes back after each answer (return: true) until "That's all for now."
    "dawdle": [I("bible", "look"), I("chess_set", "look"), I("toilet", "talk"), C("Tell me about this cell", wait=12000),
               C("That's all for now."), I("cell_door", "hand"), C("Not today.")],
}
ROUTES = {"written-morning-shower-day": BASE + WRITE + SHOWERS + [COMING, REACH]}
for how, day in DAY.items():
    answer = NOT_YET if how in ("dawdle", "not-today") else COMING
    ROUTES[f"written-evening-{how}"] = BASE + SHOWERS + WRITE + TO_MORNING + day + [answer, REACH]
    ROUTES[f"written-night-{how}"] = BASE + SHOWERS + VIA_NIGHT + WRITE + NIGHT_TO_MORNING + day + [answer, REACH]
    ROUTES[f"written-morning-yard-day-{how}"] = BASE + SHOWERS + TO_MORNING + WRITE + day + [answer, REACH]


def main():
    keep = sys.argv[sys.argv.index('--keep') + 1] if '--keep' in sys.argv else None
    out = keep or tempfile.mkdtemp(prefix='chow-paths-')
    os.makedirs(out, exist_ok=True)
    bad = 0
    for name, steps in ROUTES.items():
        path = os.path.join(out, name + '.json')
        json.dump(steps, open(path, 'w'), indent=1)
        r = subprocess.run(['node', 'tools/playthrough/route-check.mjs', 'blackmarsh', path], cwd=ROOT, capture_output=True, text=True)
        lines = [l for l in (r.stdout + r.stderr).strip().splitlines() if 'note:' not in l]
        bad += r.returncode != 0
        print(f"  {'ok  ' if r.returncode == 0 else 'FAIL'} {name}" + ('' if r.returncode == 0 else ': ' + ' | '.join(lines)[:500]))
    print(f"chow paths: {len(ROUTES) - bad} of {len(ROUTES)} reach the chow hall")
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
