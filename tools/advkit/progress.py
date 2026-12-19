"""advkit.progress: the status file behind an adventure's one-page progress dashboard.

While an agent builds an adventure, the owner follows it on one page that fits a screen with no scrolling: the rooms,
the runbook's steps and where it is now, the spend against its caps, the game's counts, the latest check results,
the open issues and what it would cost to finish (the voices still to record). The page is a template
(`.claude/skills/adventure-builder/progress/index.html`, the agent guide's "Progress Dashboard"); this module writes
the one JSON file it reads.

Half of it is counted from the adventure itself, so it can't drift: rooms, items, points, voiced and unvoiced lines
(`advkit.voice`), and the cost to finish, split into the payoff lines to record first, the hints and nudges, and
every other line. The other half is the agent's own notes, a small JSON file it keeps as it works
(`scripts/progress.json`):

    {"phase": "Panel round 1",                           # what it is doing now, one line
     "steps": [{"name": "Design", "state": "done", "note": "design.md"}, ...],   # state: done, doing, todo, blocked
     "checks": {"validator": "0 errors", "proof": "465 k states, 0 soft-locked"},
     "issues": ["The rhythm overlay is small on 1080p"],
     "spend": {"gemini_usd": 1.9, "gemini_cap_usd": 5, "gemini_calls": 30,
               "voice_credits": 1238, "voice_cap_credits": 1313},
     "credits_per_char": 0.65,                            # what this game's takes cost (credits / characters read)
     "voice_rate": {"likely": 0.65, "cautious": 2.2, "note": "..."},   # or both rates: finish rows get credits_high
     "finish_extra": [{"part": "Re-records", "lines": 5, "chars": 500, "note": "..."}],  # more voice work to price
     "other_cost": [{"item": "Pictures: ...", "count": 4, "usd": 0.26, "note": "..."},  # ("what" works for "item")
                    {"item": "Music: a theme", "count": 1, "cost": "owner's recording"}],
     "spend_note": "Pictures made in the Gemini app",     # shown as an issue: "Spend on record: ..."
     "grid": "480x270",
     "images": {"crash": "/_blob/<id>", ...},             # each room's picture, uploaded to the dashboard
     "panel": [{"round": 1, "average": 7.4}, ...]}        # else read from reviews/<id>/round-*.json

    python3 tools/advkit/progress.py adventures/<id> [--notes scripts/progress.json] [--out status.json]
                                     [--reviews reviews/<id>] [--route-voice route_voice.json]

The latest panel (`panel_now`, `panel_latest`) is read from `reviews/<id>/latest.json`, and the averages by round
from its `round-*.json` when the notes have no `panel`. `--route-voice` takes route-check's `--voice-json` output
(`node tools/playthrough/route-check.mjs <id> --voice-json f.json`): the finish note then prices the silent lines on
the winning path, the smallest batch that makes the route sound finished.

Voice rates (Eleven v4): the Dec 16 2026 batches billed about 0.65 credits a character with library voices
(Halfmoon 382 for 606 characters, the Millpond 292 for 473, Follow the Water 1,143 for 1,897); older batches billed
up to 2.2 (a library narrator, Dec 5 2026) and about 1.0 for a default voice, so 2.2 is the cautious upper bound.

Nothing else is needed: upload the status file to the dashboard and point its dataset at it (the agent guide says how).
"""
import datetime
import json
import os
import re
import sys

try:
    from .voice import _lines, payoff
except ImportError:                                     # run as a script
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from advkit.voice import _lines, payoff

CREDITS_PER_CHAR = 0.65  # Eleven v4 library voices as billed on Dec 16 2026 (Halfmoon, the Millpond, Follow the Water)
CAUTIOUS_PER_CHAR = 2.2  # the most a take has cost: a library narrator, Dec 5 2026 (a default voice: about 1.0)
NAMES = {"critic": "Critic", "veteran": "Veteran", "casual": "Casual player", "builder": "Builder",
         "art_sound": "Art and sound", "agent": "AI agent", "ai_agent": "AI agent", "skeptic": "AI skeptic",
         "ai_skeptic": "AI skeptic", "designer": "Game designer", "game_designer": "Game designer",
         "director": "Film director", "film_director": "Film director"}


def _r10(x):
    return int(round(x / 10.0)) * 10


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


def lines(adventure):
    """Every spoken line once: {text: voiced?}. A line voiced anywhere counts as voiced; templated lines
    ({item}, {object}) are left out, since they can't be recorded."""
    out = {}
    for tk, vk, n in _lines(adventure, []):
        t = n.get(tk)
        if not isinstance(t, str) or not t.strip() or "{" in t:
            continue
        out[t] = out.get(t, False) or bool(n.get(vk))
    return out


def finish(adventure, credits_per_char=CREDITS_PER_CHAR, cautious=None, extra=None):
    """The voices still to record, cheapest-to-matter first: [{part, lines, chars, credits}] for the payoff lines,
    the hints and nudges, and every other line (each unvoiced line in exactly one part), then the `extra` rows
    (re-records and the like: their `credits` from `chars` unless given). With a `cautious` rate each row also
    gets `credits_high`."""
    todo = [t for t, v in lines(adventure).items() if not v]
    pay = {p["text"] for p in payoff(adventure)}
    hints = _hint_texts(adventure, set())
    parts = [("Payoff lines (scores, deaths, the win)", [t for t in todo if t in pay]),
             ("Hints and nudges", [t for t in todo if t not in pay and t in hints]),
             ("Every other line", [t for t in todo if t not in pay and t not in hints])]
    rows = [{"part": name, "lines": len(ts), "chars": sum(len(t) for t in ts)} for name, ts in parts]
    rows += [dict(x) for x in extra or []]
    for r in rows:
        chars = r.get("chars") or 0
        if r.get("credits") is None:
            r["credits"] = _r10(chars * credits_per_char)
        if cautious is not None and r.get("credits_high") is None:
            r["credits_high"] = _r10(chars * cautious)
    return rows


def rate(notes):
    """The voice rates from the notes: {likely, cautious, note}; cautious is None when the notes give one rate."""
    vr = (notes or {}).get("voice_rate") or {}
    likely = vr.get("likely") or (notes or {}).get("credits_per_char") or CREDITS_PER_CHAR
    return {"likely": likely, "cautious": vr.get("cautious"), "note": vr.get("note") or ""}


def route_batch(route_lines, likely, cautious=None):
    """The silent lines on the winning path (route-check --voice-json's `lines`), each once:
    {lines, chars, credits[, credits_high]}."""
    ts = {l["text"] for l in route_lines or [] if isinstance(l.get("text"), str) and not l.get("voice")
          and l["text"].strip() and "{" not in l["text"]}
    out = {"lines": len(ts), "chars": sum(len(t) for t in ts)}
    out["credits"] = _r10(out["chars"] * likely)
    if cautious is not None:
        out["credits_high"] = _r10(out["chars"] * cautious)
    return out


def finish_note(rows, r, route=None):
    """One sentence for the page: the payoff batch first, the route-only batch, the rates used."""
    pay = rows[0] if rows else {"credits": 0}
    bits = [f"Payoff first: ~{pay['credits']:,} credits."]
    if route is not None:
        bits.append(f"Route only (the silent lines on the winning path): {route['lines']} lines, "
                    f"~{route['credits']:,} credits.")
    rates = f"Rates: {r['likely']} credits a character likely"
    if r.get("cautious") is not None:
        rates += f", {r['cautious']} cautious"
    bits.append(rates + (f" ({r['note'].rstrip('.')})" if r.get("note") else "") + ".")
    return " ".join(bits)


def panel_now(latest):
    """The latest panel round from reviews/<id>/latest.json: (panel_now, panel_latest)."""
    if not latest:
        return None, []
    ps = latest.get("personas") or []
    avg = round(sum(p["score"] for p in ps) / len(ps), 2) if ps else latest.get("average")
    scores = [{"persona": NAMES.get(p.get("persona"), p.get("persona")), "score": p["score"],
               "ready": bool(p.get("ready"))} for p in ps]
    now = {"round": latest.get("round"), "date": latest.get("date"), "status": latest.get("status") or "red",
           "average": avg, "ready": sum(bool(p.get("ready")) for p in ps), "personas": len(ps)}
    return now, scores


def panel_rounds(rounds, latest=None, keep=8):
    """Averages by round from the round files' contents ({n: data}); the latest round's from its own scores."""
    out = []
    for n, d in rounds.items():
        pp = d.get("personas") or []
        a = d.get("average") or (round(sum(p["score"] for p in pp) / len(pp), 2) if pp else None)
        if latest and n == latest.get("round"):
            a = panel_now(latest)[0]["average"] or a
        if a:
            out.append({"round": n, "average": a})
    return sorted(out, key=lambda r: r["round"])[-keep:]


def rooms(adventure, images=None):
    """The rooms a player walks through (close-ups with a back_label left out), in file order:
    [{id, name, image, start}]; image is the uploaded picture from `images` (view id -> url), else None."""
    start = (adventure.get("setting") or {}).get("initial_view") or adventure.get("initial_view")
    views = [v for v in adventure.get("views", []) if not v.get("back_label")]
    start = start or (views[0]["id"] if views else None)
    return [{"id": v["id"], "name": v.get("name") or v["id"], "image": (images or {}).get(v["id"]),
             "start": v["id"] == start} for v in views]


def status(adventure, notes=None, now=None, latest=None, rounds=None, route_lines=None):
    """The dashboard's status file: {title, now, steps, metrics, checks, issues, finish, finish_note, other_cost,
    rooms, panel, panel_now, panel_latest}. `latest` is reviews/<id>/latest.json, `rounds` the round files
    ({n: data}), `route_lines` route-check's --voice-json lines; each optional."""
    notes = notes or {}
    r = rate(notes)
    meta = adventure.get("metadata") or {}
    spend = notes.get("spend") or {}
    ls = lines(adventure)
    steps = [{"n": i + 1, "step": s.get("name", ""), "state": s.get("state", "todo"), "note": s.get("note") or ""}
             for i, s in enumerate(notes.get("steps") or [])]
    metric = lambda name, value, cap=None, unit="": {"metric": name, "value": value, "cap": cap, "unit": unit}
    metrics = [
        metric("Picture spend", spend.get("gemini_usd"), spend.get("gemini_cap_usd"), "USD"),
        metric("Pictures made", spend.get("gemini_calls"), None, "calls"),
        metric("Voice credits", spend.get("voice_credits"), spend.get("voice_cap_credits"), "credits"),
        metric("Voiced lines", sum(ls.values()), len(ls), "lines"),
        metric("Rooms", len(rooms(adventure))),
        metric("Items", len(adventure.get("items") or [])),
        metric("Points", (adventure.get("setting") or {}).get("max_score")),
    ]
    fin = finish(adventure, r["likely"], r["cautious"], notes.get("finish_extra"))
    route = route_batch(route_lines, r["likely"], r["cautious"]) if route_lines is not None else None
    pnow, pscores = panel_now(latest)
    issues = [{"issue": i} for i in notes.get("issues") or []]
    if notes.get("spend_note"):
        issues.append({"issue": "Spend on record: " + notes["spend_note"]})
    other = [dict(x, item=x.get("item") or x.get("what") or "") for x in notes.get("other_cost") or []]
    for x in other:
        x.pop("what", None)
    stamp = now or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    return {
        "title": meta.get("title") or adventure.get("title") or "",
        "now": {"phase": notes.get("phase") or "", "updated": stamp, "grid": notes.get("grid") or "",
                "done": sum(s["state"] == "done" for s in steps), "total": len(steps)},
        "steps": steps,
        "metrics": metrics,
        "checks": [{"check": k, "result": v if v is not None else "not run yet"}
                   for k, v in (notes.get("checks") or {}).items()],
        "issues": issues,
        "finish": fin,
        "finish_note": finish_note(fin, r, route),
        "other_cost": other,
        "rooms": rooms(adventure, notes.get("images")),
        "panel": notes.get("panel") or panel_rounds(rounds or {}, latest),
        "panel_now": pnow,
        "panel_latest": pscores,
    }


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 else 2
    folder = argv[1]
    opt = lambda name, d=None: argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else d
    with open(os.path.join(folder, "adventure.json"), encoding="utf-8") as f:
        adventure = json.load(f)
    notes_path = opt("--notes", os.path.join(folder, "scripts", "progress.json"))
    notes = {}
    if os.path.exists(notes_path):
        with open(notes_path, encoding="utf-8") as f:
            notes = json.load(f)
    out = opt("--out", "status.json")
    sid = os.path.basename(os.path.normpath(folder))
    reviews = opt("--reviews", os.path.join(folder, "..", "..", "reviews", sid))
    latest, rounds = None, {}
    if os.path.isdir(reviews):
        for name in os.listdir(reviews):
            m = re.fullmatch(r"round-(\d+)\.json", name)
            if m:
                with open(os.path.join(reviews, name), encoding="utf-8") as f:
                    rounds[int(m.group(1))] = json.load(f)
        if os.path.exists(os.path.join(reviews, "latest.json")):
            with open(os.path.join(reviews, "latest.json"), encoding="utf-8") as f:
                latest = json.load(f)
    route_lines = None
    if opt("--route-voice"):
        with open(opt("--route-voice"), encoding="utf-8") as f:
            rv = json.load(f)
        route_lines = rv.get("lines") if isinstance(rv, dict) else rv
    s = status(adventure, notes, latest=latest, rounds=rounds, route_lines=route_lines)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1, ensure_ascii=False)
    left = sum(p["credits"] for p in s["finish"])
    high = sum(p.get("credits_high") or 0 for p in s["finish"])
    print(f"wrote {out}: {s['now']['done']} of {s['now']['total']} steps, "
          f"{s['metrics'][3]['value']} of {s['metrics'][3]['cap']} lines voiced, about {left:,} credits to voice the rest"
          + (f" (cautious {high:,})" if high else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
