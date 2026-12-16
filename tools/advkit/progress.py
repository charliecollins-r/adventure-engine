"""advkit.progress: the status file behind a scenario's one-page progress dashboard.

While an agent builds a scenario, the owner follows it on one page that fits a screen with no scrolling: the rooms,
the runbook's steps and where it is now, the spend against its caps, the game's counts, the latest check results,
the open issues and what it would cost to finish (the voices still to record). The page is a template
(`.claude/skills/scenario-builder/progress/index.html`, the agent guide's "Progress Dashboard"); this module writes
the one JSON file it reads.

Half of it is counted from the scenario itself, so it can't drift: rooms, items, points, voiced and unvoiced lines
(`advkit.voice`), and the cost to finish, split into the payoff lines to record first, the hints and nudges, and
every other line. The other half is the agent's own notes, a small JSON file it keeps as it works
(`scripts/progress.json`):

    {"phase": "Panel round 1",                           # what it is doing now, one line
     "steps": [{"name": "Design", "state": "done", "note": "design.md"}, ...],   # state: done, doing, todo, blocked
     "checks": {"validator": "0 errors", "proof": "465 k states, 0 soft-locked"},
     "issues": ["The rhythm overlay is small on 1080p"],
     "spend": {"gemini_usd": 1.9, "gemini_cap_usd": 5, "gemini_calls": 30,
               "voice_credits": 1238, "voice_cap_credits": 1313},
     "credits_per_char": 0.6,                             # what this game's takes cost (credits / characters read)
     "grid": "480x270",
     "images": {"crash": "/_blob/<id>", ...},             # each room's picture, uploaded to the dashboard
     "panel": [{"round": 1, "average": 7.4}, ...]}

    python3 tools/advkit/progress.py scenarios/<id> [--notes scripts/progress.json] [--out status.json]

Nothing else is needed: upload the status file to the dashboard and point its dataset at it (the agent guide says how).
"""
import datetime
import json
import os
import sys

try:
    from .voice import _lines, payoff
except ImportError:                                     # run as a script
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from advkit.voice import _lines, payoff

CREDITS_PER_CHAR = 0.6   # Eleven v4 takes as measured on Follow the Water (1,143 credits for 1,897 characters)


def _hint_texts(node, out):
    """The text of every view hint and its nudge (the lines a stuck player hears)."""
    if isinstance(node, dict):
        for h in node.get("hints") or []:
            if isinstance(h, dict):
                for k in ("text", "nudge"):
                    if isinstance(h.get(k), str):
                        out.add(h[k])
        for v in node.values():
            _hint_texts(v, out)
    elif isinstance(node, list):
        for v in node:
            _hint_texts(v, out)
    return out


def lines(scenario):
    """Every spoken line once: {text: voiced?}. A line voiced anywhere counts as voiced; templated lines
    ({item}, {object}) are left out, since they can't be recorded."""
    out = {}
    for tk, vk, n in _lines(scenario, []):
        t = n.get(tk)
        if not isinstance(t, str) or not t.strip() or "{" in t:
            continue
        out[t] = out.get(t, False) or bool(n.get(vk))
    return out


def finish(scenario, credits_per_char=CREDITS_PER_CHAR):
    """The voices still to record, cheapest-to-matter first: [{part, lines, chars, credits}] for the payoff lines,
    the hints and nudges, and every other line (each unvoiced line in exactly one part)."""
    todo = [t for t, v in lines(scenario).items() if not v]
    pay = {p["text"] for p in payoff(scenario)}
    hints = _hint_texts(scenario, set())
    parts = [("Payoff lines (scores, deaths, the win)", [t for t in todo if t in pay]),
             ("Hints and nudges", [t for t in todo if t not in pay and t in hints]),
             ("Every other line", [t for t in todo if t not in pay and t not in hints])]
    return [{"part": name, "lines": len(ts), "chars": sum(len(t) for t in ts),
             "credits": round(sum(len(t) for t in ts) * credits_per_char / 10) * 10} for name, ts in parts]


def rooms(scenario, images=None):
    """The rooms a player walks through (close-ups with a back_label left out), in file order:
    [{id, name, image, start}]; image is the uploaded picture from `images` (view id -> url), else None."""
    start = (scenario.get("setting") or {}).get("initial_view") or scenario.get("initial_view")
    views = [v for v in scenario.get("views", []) if not v.get("back_label")]
    start = start or (views[0]["id"] if views else None)
    return [{"id": v["id"], "name": v.get("name") or v["id"], "image": (images or {}).get(v["id"]),
             "start": v["id"] == start} for v in views]


def status(scenario, notes=None, now=None):
    """The dashboard's status file: {title, now, steps, metrics, checks, issues, finish, rooms, panel}."""
    notes = notes or {}
    meta = scenario.get("metadata") or {}
    spend = notes.get("spend") or {}
    ls = lines(scenario)
    steps = [{"n": i + 1, "step": s.get("name", ""), "state": s.get("state", "todo"), "note": s.get("note") or ""}
             for i, s in enumerate(notes.get("steps") or [])]
    metric = lambda name, value, cap=None, unit="": {"metric": name, "value": value, "cap": cap, "unit": unit}
    metrics = [
        metric("Picture spend", spend.get("gemini_usd"), spend.get("gemini_cap_usd"), "USD"),
        metric("Pictures made", spend.get("gemini_calls"), None, "calls"),
        metric("Voice credits", spend.get("voice_credits"), spend.get("voice_cap_credits"), "credits"),
        metric("Voiced lines", sum(ls.values()), len(ls), "lines"),
        metric("Rooms", len(rooms(scenario))),
        metric("Items", len(scenario.get("items") or [])),
        metric("Points", (scenario.get("setting") or {}).get("max_score")),
    ]
    stamp = now or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    return {
        "title": meta.get("title") or scenario.get("title") or "",
        "now": {"phase": notes.get("phase") or "", "updated": stamp, "grid": notes.get("grid") or "",
                "done": sum(s["state"] == "done" for s in steps), "total": len(steps)},
        "steps": steps,
        "metrics": metrics,
        "checks": [{"check": k, "result": v if v is not None else "not run yet"}
                   for k, v in (notes.get("checks") or {}).items()],
        "issues": [{"issue": i} for i in notes.get("issues") or []],
        "finish": finish(scenario, notes.get("credits_per_char") or CREDITS_PER_CHAR),
        "rooms": rooms(scenario, notes.get("images")),
        "panel": notes.get("panel") or [],
    }


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 else 2
    folder = argv[1]
    opt = lambda name, d=None: argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else d
    with open(os.path.join(folder, "scenario.json"), encoding="utf-8") as f:
        scenario = json.load(f)
    notes_path = opt("--notes", os.path.join(folder, "scripts", "progress.json"))
    notes = {}
    if os.path.exists(notes_path):
        with open(notes_path, encoding="utf-8") as f:
            notes = json.load(f)
    out = opt("--out", "status.json")
    s = status(scenario, notes)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1, ensure_ascii=False)
    left = sum(p["credits"] for p in s["finish"])
    print(f"wrote {out}: {s['now']['done']} of {s['now']['total']} steps, "
          f"{s['metrics'][3]['value']} of {s['metrics'][3]['cap']} lines voiced, about {left:,} credits to voice the rest")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
