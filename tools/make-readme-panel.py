#!/usr/bin/env python3
"""README.md's review-panel picture: every round of the panel for each of the eight adventures on the Play page
(adventures/manifest.json's order), from reviews/.

One small chart per game, two rows of four: the average score by round (the line), the spread from the lowest
reviewer to the highest (the band), and the bar every reviewer has to reach (9, dashed). Over
each chart, its rounds and findings; under all eight, the six reviewers. A round's line point is its
recorded `average` when the file has one (the five-reviewer games keep the polish lead's score apart), else the
mean of its personas; a round saved with its average alone (no per-reviewer scores) has no band there. The panel changed size over
the month (five personas, then up to twelve, six reviewers since Dec 20 2026): each round is drawn
with the reviewers it had, and a thin tick marks the first six-reviewer round. A round that reviewed
only some personas (a `"panel"` note in words, e.g. new personas joining) is drawn with every other
persona's latest score carried in; `"panel": 6` is a full round.

    python3 tools/make-readme-panel.py        # writes docs/images/readme-panel.svg

An SVG so it stays sharp and follows GitHub's light or dark theme. Rerun after a panel round.
"""
import glob
import json
import os
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images", "readme-panel.svg")

GAMES = [("follow-the-water", "Follow the Water"), ("wreck-of-the-marguerite", "The Wreck of the Marguerite"),
         ("halfmoon-ledge", "The Light at Halfmoon Ledge"), ("blackmarsh", "Blackmarsh Supermax"),
         ("tilly-and-the-attic-door", "Tilly and the Attic Door"), ("as-big-as-it-looks", "As Big as It Looks"),
         ("moon-in-the-millpond", "The Moon Fell in the Millpond"), ("wren-and-the-frozen-flame", "Wren and the Frozen Flame")]
PER_ROW = 4
PANELISTS = [  # (id, name, what they judge): the six reviewers, each with the older personas it folded in
    ("critic", "Critic", "is it good, is it human?"),
    ("player", "Player", "first minutes, fair puzzles"),
    ("designer", "Designer", "setup, payoff, the world"),
    ("director", "Director", "staging, one look, sound"),
    ("polish", "Polish lead", "every frame at 200%"),
    ("builder", "Builder", "could you build this?"),
]
BAR = 9.0
Y0, Y1 = 5.5, 10.0          # the score axis

W, H = 1200, 748
PW, PH = 226, 170           # one chart's plot area
LEFT, TOP, GAP = 62, 92, 56
ROW_H = PH + 116            # one row of charts, its titles and round numbers


def rounds(game):
    out, latest = [], {}
    files = [json.load(open(f)) for f in glob.glob(os.path.join(ROOT, "reviews", game, "round-*.json"))]
    for d in sorted(files, key=lambda d: d["round"]):
        if not isinstance(d.get("panel"), str):   # a full round (no note, or the panel's size): only its own count
            latest = {}
        latest.update({p["persona"]: p["score"] for p in d["personas"]})
        scores = list(latest.values())
        findings = sum(len(p.get("improvements") or []) for p in d["personas"])
        avg = d["average"] if isinstance(d.get("average"), (int, float)) else sum(scores) / len(scores)
        lo, hi = (min(scores), max(scores)) if scores else (avg, avg)   # an average-only round: no band
        out.append((d["round"], avg, lo, hi, len(scores), findings, d.get("panel") == len(PANELISTS)))
    return out


def latest_average(game):
    """The newest round's average as drawn (two decimals): what README.md's alt text quotes."""
    return round(rounds(game)[-1][1], 2)


def chart(x0, top, game, title):
    rs = rounds(game)
    n = len(rs)
    TOP = top
    def X(r): return x0 + (r - 1) / max(1, n - 1) * PW if n > 1 else x0 + PW / 2
    def Y(s): return TOP + (Y1 - s) / (Y1 - Y0) * PH
    g = [f'<text class="t" x="{x0}" y="{TOP - 54}">{escape(title)}</text>']
    for s in (6, 7, 8, 9, 10):  # recessive grid
        g.append(f'<line class="grid" x1="{x0}" x2="{x0 + PW}" y1="{Y(s):.1f}" y2="{Y(s):.1f}"/>')
        g.append(f'<text class="ax" x="{x0 - 10}" y="{Y(s) + 4:.1f}" text-anchor="end">{s}</text>')
    six = next((r for r, *_, s in rs if s), None)   # the first six-reviewer round
    if six:
        g.append(f'<line class="six" x1="{X(six):.1f}" x2="{X(six):.1f}" y1="{TOP}" y2="{TOP + PH}"/>')
    band = [(X(r), Y(hi)) for r, _, _, hi, *_ in rs] + [(X(r), Y(lo)) for r, _, lo, *_ in reversed(rs)]
    g.append('<polygon class="band" points="%s"/>' % " ".join(f"{x:.1f},{y:.1f}" for x, y in band))
    g.append(f'<line class="bar" x1="{x0}" x2="{x0 + PW}" y1="{Y(BAR):.1f}" y2="{Y(BAR):.1f}"/>')
    g.append('<polyline class="avg" points="%s"/>' % " ".join(f"{X(r):.1f},{Y(a):.1f}" for r, a, *_ in rs))
    r, a, lo, hi, k, *_ = rs[-1]
    g.append(f'<circle class="dot" cx="{X(r):.1f}" cy="{Y(a):.1f}" r="5"/>')
    g.append(f'<text class="v" x="{X(r) - 8:.1f}" y="{Y(a) + (-12 if a >= 9.15 or a < 8.4 else 22):.1f}" text-anchor="end">{a:.2f}</text>')
    first = rs[0][1]
    if n > 1:
        g.append(f'<circle class="dot" cx="{X(1):.1f}" cy="{Y(first):.1f}" r="4"/>')
        g.append(f'<text class="v" x="{X(1) + 8:.1f}" y="{Y(first) + 20:.1f}">{first:.2f}</text>')
    for t in sorted({1, n} | {x for x in range(5, n - 1, 5)}):   # no tick crowding the last round
        g.append(f'<text class="ax" x="{X(t):.1f}" y="{TOP + PH + 18}" text-anchor="middle">{t}</text>')
    total = sum(f for *_, f, _ in rs)
    g.append(f'<text class="s" x="{x0}" y="{TOP - 34}">{n} round{"s" if n != 1 else ""} · {total:,} findings raised</text>')
    g.append(f'<text class="s" x="{x0}" y="{TOP - 16}">lowest reviewer now {lo:g}</text>')
    return "\n".join(g)


def main():
    parts = []
    for i, (game, title) in enumerate(GAMES):
        parts.append(chart(LEFT + (i % PER_ROW) * (PW + GAP), TOP + (i // PER_ROW) * ROW_H, game, title))
    ly = TOP + (len(GAMES) - 1) // PER_ROW * ROW_H + PH + 34
    parts.append(f'<text class="ax" x="{LEFT}" y="{ly}">round</text>')
    # the key
    kx, ky = LEFT, ly + 30
    parts.append(f'<line class="avg" x1="{kx}" x2="{kx + 26}" y1="{ky - 4}" y2="{ky - 4}"/>'
                 f'<text class="k" x="{kx + 34}" y="{ky}">average of the panel</text>')
    parts.append(f'<rect class="band" x="{kx + 230}" y="{ky - 12}" width="26" height="14" rx="2"/>'
                 f'<text class="k" x="{kx + 264}" y="{ky}">lowest to highest reviewer</text>')
    parts.append(f'<line class="bar" x1="{kx + 490}" x2="{kx + 516}" y1="{ky - 4}" y2="{ky - 4}"/>'
                 f'<text class="k" x="{kx + 524}" y="{ky}">the bar: every reviewer at 9 or more</text>')
    parts.append(f'<line class="six" x1="{kx + 803}" x2="{kx + 803}" y1="{ky - 14}" y2="{ky + 4}"/>'
                 f'<text class="k" x="{kx + 814}" y="{ky}">the first six-reviewer round</text>')
    # the panelists
    py = ky + 46
    parts.append(f'<text class="t2" x="{LEFT}" y="{py}">The panel: {len(PANELISTS)} reviewers (five since Dec 22, the polish lead folded into the director) play each build and score it out of 10</text>')
    per_row = 6             # one row of six
    cw = (W - 2 * LEFT + 10) / per_row
    for i, (_, name, what) in enumerate(PANELISTS):
        x = LEFT + (i % per_row) * cw
        y = py + (i // per_row) * 64
        parts.append(f'<rect class="chip" x="{x:.1f}" y="{y + 14}" width="{cw - 10:.1f}" height="54" rx="8"/>'
                     f'<text class="cn" x="{x + 12:.1f}" y="{y + 36}">{escape(name)}</text>'
                     f'<text class="cw" x="{x + 12:.1f}" y="{y + 56}">{escape(what)}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="The review panel's scores for the eight adventures, round by round">
<style>
  .bg {{ fill: #ffffff; }}
  text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  .t {{ font-size: 18px; font-weight: 600; fill: #191919; }}
  .t2 {{ font-size: 15px; font-weight: 600; fill: #191919; }}
  .k, .cw {{ font-size: 13px; fill: #666666; }}
  .s {{ font-size: 14.5px; fill: #666666; }}
  .ax {{ font-size: 13.5px; fill: #666666; }}
  .v {{ font-size: 15px; font-weight: 600; fill: #191919; }}
  .cn {{ font-size: 14px; font-weight: 600; fill: #191919; }}
  .grid {{ stroke: #e6e6e6; stroke-width: 1; }}
  .band {{ fill: #257de0; fill-opacity: 0.16; stroke: none; }}
  .avg {{ fill: none; stroke: #257de0; stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }}
  .dot {{ fill: #257de0; stroke: #ffffff; stroke-width: 2; }}
  .bar {{ stroke: #f47230; stroke-width: 2; stroke-dasharray: 6 5; }}
  .six {{ stroke: #9c9c9c; stroke-width: 1; stroke-dasharray: 2 3; }}
  .chip {{ fill: #f4f4f4; stroke: #e2e2e2; }}
  @media (prefers-color-scheme: dark) {{
    .bg {{ fill: #191919; }}
    .t, .t2, .v, .cn {{ fill: #efefef; }}
    .s, .k, .cw, .ax {{ fill: #9c9c9c; }}
    .grid {{ stroke: #333333; }}
    .band {{ fill: #338ced; fill-opacity: 0.22; }}
    .avg {{ stroke: #338ced; }}
    .dot {{ fill: #338ced; stroke: #191919; }}
    .bar {{ stroke: #e76624; }}
    .chip {{ fill: #242424; stroke: #383838; }}
  }}
</style>
<rect class="bg" width="{W}" height="{H}" rx="12"/>
{chr(10).join(parts)}
</svg>
'''
    open(OUT, "w").write(svg)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
