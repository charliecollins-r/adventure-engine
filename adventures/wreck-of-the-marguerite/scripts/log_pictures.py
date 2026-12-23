#!/usr/bin/env python3
"""Write scripts/prompts/pictures.json from the imagegen logs in every raw folder.

Reads:  backgrounds/raw, backgrounds/edit_raw, sprites/raw, items/raw, closeups/raw imagegen-log.jsonl
Writes: scripts/prompts/pictures.json (every picture: prompt file, refs, model,
        aspect, cost, use), so any one can be re-made with the command in "about".
"""
import json
from pathlib import Path

SCN = Path(__file__).resolve().parents[1]
USE = {
    "bow": "the bow on the sand (Dec 22 2026: drawn afresh with the room as it stood attached as the layout, its corners left grey for its own edges; the first, the style anchor, is raw/v1/bow.png)",
    "bow_try1": "a try at the bow, not used: an old cargo barrel and staghorn stood across the way on at the right edge (re-prompted)",
    "launch": "the salvage launch on the surface: the first room and the hub up top",
    "descent": "the shot line down through blue water",
    "promenade": "Amidships, her hull side and the netted porthole (Dec 22 2026: drawn afresh, the room as it stood attached as the layout and its own edges: a fallen lifebuoy, a red sea fan and a giant clam; v1/ is the first, with its three edits)",
    "funnel": "the fallen funnel (Dec 22 2026: drawn afresh, its own edges: spilled coal and a funnel stay, barrel sponges; v1/ is the first)",
    "stern": "the stern, the screws and the charge (Dec 22 2026: drawn afresh, its own edges: volcanic rock and an elephant-ear sponge, the moray's hollow and coral rubble; v1/ is the first)",
    "staircase": "the grand staircase (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a gilt chair and a toppled jardiniere, the fallen chandelier and a frame; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "ballroom": "the ballroom", "dining": "the dining saloon (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a plate rack and a tablecloth, a wine cooler and bottles; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "galley": "the galley (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a stockpot and mugs, tins and a cleaver; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "music": "the music salon and the dictating machine (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a music stand and a violin case, a cello and a stool; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "purser": "the purser's office and the safe (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a ticket drawer, a basket and an inkstand, a mail sack and a desk lamp; v1/ is the first)",
    "cabin14": "cabin 14 (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a hatbox and buttoned boots, a steamer trunk; v1/ is the first)", "wireless": "the wireless room",
    "bridge": "the bridge (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: the bell and a lantern, charts and a sextant box; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "hold": "the cargo hold and the motor car (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: mail sacks, a cargo net and crates; v1/ is the first). Drawn again the same day with its coral motifs greyed in the layout (no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on the floor, no ripples indoors); v2/ is the first redraw)",
    "engine": "the engine room (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a toolbox and an oil can, pipes and a valve wheel; v1/ is the first)",
    "boiler": "the boiler room and the air pocket (Dec 22 2026: drawn afresh whole with the room as it stood attached as the layout, its copied corner corals left grey for its own things: a fire rake and an ash bucket, a gauge and a pipe; v1/ is the first). Drawn again the same day: the catwalk on brackets and posts, the lamp dead, no coral; v2/ is the first redraw, tries/boiler_try1 a try with no supports drawn and a lit lamp", "intro_sea": "the opening: the sea over the wreck",
    "win": "the ending: the launch at sunset",
    "ida_model": "Ida's model sheet in the diving dress", "ida_side_walk": "Ida's side walk",
    "ida_front_back": "Ida's walk toward and away", "ida_poses": "Ida's poses (kneel, pry, hammer, reach, rope, spanner, float, swim)",
    "launch_people": "Teo and Odile, with portraits", "sea_life": "Sully the shark, the grouper, turtle, ray, the lamp",
    "boats": "the liner and the launches for the opening", "items_a": "item icons, sheet A", "items_b": "item icons, sheet B",
    "photo_closeup": "the photograph close-up",
    "promenade_net": "edit: the porthole with the ghost net cut away (net_cleared, net_drift)",
    "wireless_card": "edit: the wireless room wall without its Morse card (card_gone); redone Dec 22 2026 on the redrawn room (the first in edit_raw/v7/), its pin drawn a little above the card and cut with it",
    "engine_open": "edit: the engineer's store and the boiler-room hatch open (store_open, hatch_open; Dec 22 2026: made again on the redrawn room, v1/ the first)",
    "purser_safe": "edit: the purser's safe open (safe_open; Dec 22 2026: made again on the redrawn room, v1/ the first)",
    "staircase_porthole": "edit: the stair hall's dome repainted as one open porthole in its back wall onto the lit sea she came in from (merged in game pixels by build_rooms.py; tries: a horizon, re-prompted; two portholes, redone as one at the owner's word)",
    "boiler_ledge": "edit: the boiler room's one way up: an iron ladder between the boilers through the silver to a catwalk ledge with a handrail in the trapped air (merged in game pixels by build_rooms.py)",
    "ida_float": "Ida afloat, side-on (Dec 20 2026: floating is always the prone swim): the tip forward from upright to the glide (two frames, the lift and the settle), and prone the hands to the hose coupling (the leak clamp), fouled in the net and yanked ahead (her deaths afloat), read by build_sprites.py",
    "ida_grab": "Dec 22 2026: Ida taking a thing in her hand (her near arm straight out at belt and at shoulder height standing, forward and up past the helmet afloat), laid out by layout_guide.py grab and read by build_sprites.py into her grab_high and grab_float sets: the launch bench's tools, the spanner on the store's door and Pomme off the top bunk",
    "ida_strike": "round 9: Ida side-on with the hammer (raised behind her helmet, half-way, the blow straight out), laid out by layout_guide.py strike and read by build_sprites.py into her strike_up/mid/hit sets: the climax's answer struck in Morse on the stern's plating",
    "ida_deaths": "Ida's death sheet: twelve one-off poses (clutching the cut hose, fouled in the net, blown back, the moray's recoil, the falling rail, the grouper's yank, the scorpionfish sting, the last gasp, up like a cork, hauled up) cut into her die_* sets by build_sprites.py",
    "tenants": "round 7: the interiors' tenants on one sheet (a hermit crab in a teacup, a cuttlefish, a red crab, a conger eel, a seahorse, a puffer, each with its reaction) and the two keepsakes (Anton's brass button, Sully's cap badge), cut by build_tenants.py; the lobster and turtle are the reef sheets' own (the octopus is drawn in code since round 8)",
    "stokehold": "the stokehold behind the boiler room (Dec 22 2026: drawn afresh whole with its edited room as the layout, its corner corals and the coral up high greyed for its own things: a tipped wheelbarrow and a water can, a fire rake and the ash; raw/v1/ is round 7's, drawn with the boiler room attached, with its two edits in edit_raw/v1/)",
    "stokehold_own": "edit, round 8 (retired Dec 22 2026, the room drawn whole): the stokehold made its own room: the boiler room's porthole repainted as a square bulkhead doorway with its door open, the grating as a coal chute down to the bunkers (merged in game pixels by build_rooms.py; first try)",
    "boiler_try1": "a try at the boiler room's second redraw, not used: the catwalk still floated with nothing under it and the lamp glowed (re-prompted)",
    "stokehold_lamp": "edit (retired Dec 22 2026, the room drawn whole): the stokehold's wall lamp dead",
    "staircase_try3": "a try at the stair hall's third drawing, not used: the stair still ran up into a blank wall (re-prompted with the landing described as a gallery)",
    "sea_life2": "the reef's second cast: moray, scorpionfish, angelfish, parrotfish, barracuda, jack, lobster, jellyfish, octopus (build_sea_life.py)",
}
# the third whole drawing (Dec 22 2026, the harsh review's must-fix list in each prompt: no reef indoors, no weed on
# ceilings, no sunbeams, no rust icicles, a crisp foot; raw/v3/ holds the second drawing)
for _r in ("staircase", "dining", "galley", "music", "bridge", "hold", "boiler"):
    USE[_r] += "; drawn a third time whole on Dec 22 2026 with its own room greyed where the review found reef indoors (v3/ the second)"
for _r in ("staircase", "hold", "dining"):
    USE[_r] += ("; and a fourth time the same day (the third review: the stair hall's beam and blind flight, rust drips and "
                "weed on the hold's car, the dining saloon's cloths and ceiling too white; v4/ the third)")
USE["stokehold"] += ("; drawn a third time on Dec 22 2026 from text with only the bow attached for pixel size, so it is its own "
                     "room: a coal bunker behind its doorway, the chute, shovels, trimmers' barrows, its own girders and brick "
                     "furnaces (v3/ the second)")
# the fifth whole drawing (Dec 22 2026, the fourth review: rust drips and streaks in every interior; each room's own open
# items in the same call: one stair with a half-landing, the hold's silted windscreen and dim hatch, the dining saloon's
# oak panelling and chairs on the floor; the ballroom and wireless room drawn whole for the first time, their sunbeams,
# indoor reef and skylight gone; v5/ the fourth or the first)
for _r in ("staircase", "ballroom", "cabin14", "dining", "galley", "music", "wireless", "bridge", "hold", "boiler"):
    USE[_r] += "; drawn whole again on Dec 22 2026 with no drips, streaks or icicles under beams, cornices or portholes (v5/ the one before)"
USE["dining_try5"] = "a try at the dining saloon's fifth drawing, not used: two chairs still leaned at an angle against the tables (re-prompted)"
USE["cabin14_try5"] = "a try at cabin 14's fifth drawing, not used: a cone of light still fell from the deck light (re-prompted)"
USE["wireless_card"] += "; made again on Dec 22 2026 on the wireless room's fifth drawing (v1/ the first)"
# the sixth (Dec 22 2026, the fifth review still found faint drips): the walls described positively ("clean, uniformly
# silted ... no vertical marks, streaks, runs, drips or stains of any kind") with the galley attached as the clean
# example, each room's layout with its walls smoothed of streaks outside the hotspots (v6/ the fifth)
for _r in ("wireless", "cabin14", "boiler", "ballroom", "dining"):
    USE[_r] += "; drawn whole a sixth time on Dec 22 2026, walls described as evenly silted, the galley attached as the clean example (v6/ the one before)"
for _r in ("hold", "stokehold", "music", "bridge"):
    USE[_r + "_pass6"] = ("the room's sixth drawing, not used: its layout reference had been smoothed with a horizontal median, "
                          "and the picture copied the smears and broken outlines; the fifth drawing is kept")
# from Dec 22 2026 one room at a time (the owner): one call, judged at 300%, reviewed alone, then installed or set aside
USE["ballroom_try7"] = ("a try at the ballroom on its own, not used: its layout (the room unfiltered, the lit back wall and the "
                        "floor greyed) came back with the same pale wedge and a cream floor")
USE["ballroom"] += ("; drawn alone a seventh time on Dec 22 2026, its own picture attached unfiltered with the back wall left of "
                    "the doorway and the floor greyed, the wall in soft shadow and the marble a deep grey-green (reviewed alone, "
                    "installed; v7/ the one before; the first try is in tries/)")
USE["music_try7"] = ("the music salon's try on its own: its own picture unfiltered, the upper walls, the stair hall opening, the "
                     "piano and the palm greyed, the piano described as dulled black lacquer; not used: it fixed the piano, the palm and "
                     "the stair hall but drew two new rust runs (reviewed alone)")
USE["wireless_try7"] = ("the wireless room on its own: its drawing attached with the left wall (its slanting shaft of light and "
                       "the blank white card) and the ceiling's light patches greyed and described plain; reviewed alone, installed")
USE["hold_try7"] = ("the hold on its own: its fifth drawing attached with two back-wall patches, the right wall and the open "
                   "deck greyed; not used: the rust came back inside the patches and the deck's grey patch was drawn back")
USE["hold_try7b"] = ("the hold's second try: the whole bays, the right wall and the open deck greyed, the rust wording dropped; "
                    "not used: the deck came back as one big flat darker rectangle, and rust stayed round the doorway")
USE["bridge_try7"] = ("the bridge on its own: its fifth drawing attached as the layout with the five window panes, the header, the "
                     "left and right walls, the lower wall by the wheel, the hatch wells and the coaming's foot greyed, each "
                     "described: every window different, plain panelling, closed planked hatch covers")
USE["music_try7b"] = ("the music salon's second try on its own: the first try attached as the layout with its two rust runs "
                      "greyed and the wall there described plain and unmarked; not used: the runs gone, but the panel behind the dictating "
                      "machine came back with an olive moulding and an olive tongue by the office door, which a tone grade could not "
                      "clean without leaving patches (reviewed alone; kept as the start for a later masked fix)")
USE["cabin14_try6"] = "a try at cabin 14's sixth drawing, not used: a slanting band of light still crossed the wall by the bunks (re-prompted)"
USE["ballroom_try6"] = "a try at the ballroom's sixth drawing, not used: pale wedges of light across the marble (re-prompted)"
USE["ballroom_try6b"] = "a second try at the ballroom's sixth drawing, not used: a little coral grew by the left mirror (re-prompted)"
USE["wireless_card"] += "; and again on the sixth drawing (v5/ the second)"
pics, total = [], 0.0
USE["death_grouper"] = ("the grouper's death card: Bartholomew with a helmet in his lips, in the ballroom (Dec 23 2026, round 12: "
                         "drawn again with the redrawn ballroom and his own sheet attached, so the card is the room the "
                         "player was in; v1/ is the first, drawn on the ballroom as it was)")
USE["death_grouper_try1"] = ("a try at the grouper's card, not used: a green fish, the helmet floating outside its mouth and "
                             "a second glove adrift (re-prompted with his own sheet attached)")

for folder in ["backgrounds/raw", "backgrounds/edit_raw", "sprites/raw", "items/raw", "closeups/raw"]:
    log = SCN / folder / "imagegen-log.jsonl"
    if not log.exists():
        continue
    for line in log.read_text().splitlines():
        e = json.loads(line)
        stem = Path(e["out"]).stem
        sub = next((d for d in ("v1", "v2", "v3", "v4", "v5", "v6", "v7", "tries") if f"/{d}/" in e["out"]), "")   # an older or rejected picture's own prompt
        p = SCN / "scripts/prompts" / sub / f"{stem}.txt"
        if not p.exists() and (SCN / "scripts/prompts" / sub / f"edit_{stem}.txt").exists():
            p = SCN / "scripts/prompts" / sub / f"edit_{stem}.txt"
        pics.append({
            "at": e.get("at"), "out": e['out'] if e['out'].startswith(folder + '/') else f"{folder}/{e['out']}",   # newer logs say the folder
            "prompt": str(p.relative_to(SCN)) if p.exists() else e["prompt"][:400],
            "refs": [f"{folder}/refs/{r}" if not r.startswith(("backgrounds", "sprites")) else r for r in e.get("refs", [])],
            "model": e["model"], "aspect": e.get("aspect"), "usd_est": e.get("usd_est", 0),
            "use": USE.get(stem, stem)})
        total += e.get("usd_est", 0)
pics.sort(key=lambda p: p["at"] or "")
out = {"about": "Every picture in this game, in the order it was made: the prompt, the reference pictures attached (in order), the model and aspect, the estimated cost and what it is for. Re-make one with: python3 tools/advkit/imagegen.py make @<prompt> <out> --ref <refs...> --model <model> --aspect <aspect> --budget 9.50",
       "total_usd_est": round(total, 3), "count": len(pics), "pictures": pics}
(SCN / "scripts/prompts/pictures.json").write_text(json.dumps(out, indent=1) + "\n")
print(f"pictures.json: {len(pics)} pictures, ${total:.2f}")
