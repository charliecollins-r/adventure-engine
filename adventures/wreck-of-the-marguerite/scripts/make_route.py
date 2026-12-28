#!/usr/bin/env python3
"""Write scripts/playthrough/route.json: the winning route, in the order a person plays it (route-check.mjs replays it
through the engine; play.cjs through the player's clicks). Edit the plan here, never the JSON.

    python3 adventures/wreck-of-the-marguerite/scripts/make_route.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morse
HERE = os.path.dirname(os.path.abspath(__file__))


def N(text): return {'do': 'note', 'text': text}
def L(o): return {'do': 'interact', 'obj': o, 'verb': 'look'}
def H(o): return {'do': 'interact', 'obj': o, 'verb': 'hand'}
def T(o): return {'do': 'interact', 'obj': o, 'verb': 'talk'}
def MV(o): return {'do': 'interact', 'obj': o, 'verb': 'move'}
def U(o, item): return {'do': 'interact', 'obj': o, 'verb': 'use_item', 'item': item}
def C(label): return {'do': 'choose', 'label': label}
BACK = {'do': 'back'}
OFF = ON = H('ida')     # a Hand on herself: the boots come off (she floats) or go back on
# (round 7: the portholes take her through in either mode, the boots played as part of the way: unclipped on the way
# in, clipped back on as she lands on the promenade, so a basket run is one click each way)

ROUTE = [
    N("The launch: tools from Teo, a word with Odile"),
    {'do': 'wait', 'ms': 12000},
    T('teo'), C('Give me the tools.'),   # ends the talk: she walks to the bench and takes them (first-room round 9)
    T('odile'), C('What did your mother remember?'), C('Can I take the photograph?'), C("I'll be careful."),
    MV('ladder'),
    N("The reef and the bow: the leaking hose, the builder's plate"),
    MV('descent_to_bow'),
    H('basket_line'), U('ida', 'clamp'),
    L('bow_plate'),
    MV('bow_to_promenade'),
    N("The promenade: boots off where she stands (off to the left, not the middle), the ghost net, the porthole"),
    {'do': 'walk', 'to': [300, 650]}, OFF, U('ghost_net', 'knife'), H('porthole'),
    N("The ballroom: Bartholomew in the doorway; back out to ring the funnel"),
    MV('to_ballroom'), L('grouper'), MV('ballroom_to_staircase'),
    H('hall_porthole'), MV('promenade_to_funnel'), U('funnel_obj', 'hammer'),
    MV('funnel_to_promenade'), H('porthole'),
    N("Cabin 14: Pomme on the top bunk; the galley's black hatch"),
    MV('to_ballroom'), MV('to_cabin14'), H('bunk'), MV('cabin14_out'), MV('ballroom_to_staircase'),
    MV('to_dining'), MV('dining_to_galley'), L('hatch'), H('crock'),
    MV('galley_to_dining'), MV('dining_to_staircase'),
    N("The bow: Pomme goes up the basket line, a key and the lamp come down"),
    H('hall_porthole'), MV('promenade_to_bow'), U('basket_line', 'pomme'), H('basket_line'),
    MV('bow_to_promenade'), H('porthole'),
    N("Up the ventilator: the wireless room's Morse card, the Master's door"),
    H('shaft'), H('morse_chart'), MV('to_bridge'), L('master_door'),
    MV('bridge_to_wireless'), MV('down_shaft'),
    N("The purser's office: the ledger's note, the safe"),
    MV('to_music'), MV('music_to_purser'), L('ledger'), H('ledger'),
    H('safe'), {'do': 'keypad', 'keys': ['7', '1', '8', '8', '8']}, H('safe_open'),
    MV('purser_to_music'), MV('music_to_staircase'),
    N("Down the provisions hatch: the hold, the engine room"),
    MV('to_dining'), MV('dining_to_galley'), ON, MV('hatch'),
    H('motor_car'), MV('hold_to_engine'),
    U('store', 'store_key'), H('store'), U('boiler_hatch', 'lard'), U('boiler_hatch', 'spanner'), MV('boiler_hatch'),
    N("The boiler room: where the fire lived and the sea couldn't reach"),
    MV('boiler_ladder'), H('air_pocket'), U('grating', 'crowbar'), U('tin_obj', 'knife'), U('tin_obj', 'oilskin'),
    MV('ledge_down'),
    N("Dusk: out of the ship, to the stern and the Corbetts' charge"),
    MV('boiler_to_engine'), MV('engine_to_hold'), MV('hold_ladder'), MV('galley_to_dining'), MV('dining_to_staircase'),
    H('hall_porthole'), MV('promenade_to_funnel'), MV('funnel_to_stern'),
    U('stern_hull', 'morse_card'), {'do': 'keypad', 'keys': list('/'.join(morse.CODE[c] for c in 'STOP')),   # S-T-O-P off the card
                                    # round 16: an impatient player clicks the way out every 1.5 s from STOP to
                                    # "I'm coming up"; play.cjs fails if a click takes her off mid-climax
                                    'walk_away': {'exit': 'stern_to_funnel', 'until': "I'm coming up", 'every': 1500}},
    N("Up the shot line, into the gold"),
    MV('stern_to_funnel'), MV('funnel_to_promenade'), MV('promenade_to_bow'), MV('bow_to_descent'),
    # round 20 (the builder: play.cjs logged 'still busy after 45 s'): the finale is one locked sequence of about 75 s
    # from the climb to the win card, no looping timer, so this step's rest is allowed two minutes
    {**MV('shot_line'), 'maxWait': 120000},
    {'do': 'wait', 'ms': 60000},
]
out = os.path.join(HERE, 'playthrough', 'route.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8') as f:
    json.dump(ROUTE, f, indent=2)
    f.write('\n')
print(f'wrote {os.path.relpath(out)}: {len(ROUTE)} steps')
