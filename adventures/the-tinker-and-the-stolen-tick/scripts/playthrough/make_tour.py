#!/usr/bin/env python3
"""tour.json: a shot of every room, deed, danger, death and the win, each from a state a player really reaches (the passwords'
own states, replayed from the route), played through his own clicks. Run after build_adventure.py whenever the route changes:

    python3 scripts/playthrough/make_tour.py
"""

import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, '../../adventure.json'), encoding='utf-8'))
AT = {p['id']: p['effects'] for p in A['setting']['passwords']}
START, BRIDGE, COUNTING, HOME = [], AT['over_the_bridge'], AT['witch_counting'], AT['homeward']
view = lambda v: {'type': 'set_view', 'view': v}
flag = lambda f: {'type': 'set_flag', 'flag': f, 'value': 'true'}
add = lambda i: {'type': 'add_item', 'item': i}
lose = lambda i: {'type': 'remove_item', 'item': i}
show = lambda o: {'type': 'show_object', 'object': o}
hide = lambda o: {'type': 'hide_object', 'object': o}
do = lambda o, v='hand', **k: {'do': 'interact', 'obj': o, 'verb': v, **k}
use = lambda i, o: do(o, 'use_item', item=i)
T = []


def stop(name, state, room, *steps, extra=(), **kw):
    T.append(
        {
            'name': name,
            'effects': [*state, *([view(room)] if room else []), *extra],
            **({'steps': list(steps), 'clicks': True} if steps else {}),
            'wait': 1200,
            **kw,
        }
    )


def shown(o, **kw):
    """Wait until `o` is on screen, then check it is (a filmed stop runs to rest by itself, and a wait would eat the film)."""
    return {**({} if kw.pop('filmed', False) else {'wait_for': f'sprite:{o}', 'wait_for_ms': 40000}), 'expect': {'visible': [o]}, **kw}


def death(name, state, room, *steps, reason, extra=()):
    stop(
        f'death-{name}',
        state,
        room,
        *steps,
        extra=extra,
        kind='death',
        film={'every': 1, 'max': 16},
        until_end_card=True,
        expect={'game_over': 'lose', 'reason': reason},
    )


NO_CAT = [flag('cat_happy'), hide('cat'), show('cat_happy')]
OUT_OF_JAR = [*NO_CAT, flag('jar_open'), hide('bell_jar'), show('bell_jar_empty'), show('tick')]
GOT_HIM = [*NO_CAT, flag('jar_open'), flag('have_tick'), hide('bell_jar'), show('bell_jar_empty'), lose('jar'), add('jar_tick')]
SOOTY = [lose('skillet_bright'), add('skillet')]

T.append({'name': 'opening-wake', 'opening': True, 'settle': 0, 'wait': 900})
for r in ('green', 'tower', 'loft', 'church', 'cross', 'bridge', 'garden'):
    stop(f'{r}-start', START, r)
# the fair
stop('green-ball', START, 'green', do('low_ball'), wait=600)
stop('green-goose-free', START, 'green', use('snips', 'goose'), wait=1500)
stop('green-sign', START, 'green', do('sign', 'look'), wait=800)
stop('green-sign-phone', START, 'green', do('sign', 'look'), wait=800, viewport='844x390')
for o in ('bowl', 'wax_slab', 'jar_stall'):
    stop(f'green-take-{o}', START, 'green', do(o), film={'every': 0.5, 'max': 5}, wait=300)
# the tower and the loft
stop('ladder-up', START, 'tower', do('ladder', 'move'), film={'every': 0.6, 'max': 9})
stop('ladder-down', START, 'loft', do('hatch', 'move'), film={'every': 0.6, 'max': 9})
stop('loft-trade', START, 'loft', use('gold_tooth', 'glint'), extra=[add('gold_tooth')], film={'every': 0.6, 'max': 14}, **shown('glint_near', filmed=True))
# the churchyard, the crossroads, the bridge
stop('bridge-numb-seeds', START, 'bridge', use('pliers', 'troll_numb'), extra=[flag('met_troll'), flag('troll_numb'), hide('troll'), show('troll_numb'), add('jar_seeds')], film={'every': 0.8, 'max': 14}, **shown('troll_free', filmed=True))
stop('church-read', START, 'church', use('sand', 'stone'), extra=[add('sand')], film={'every': 0.8, 'max': 26}, **shown('ghost', filmed=True, expect={'visible': ['ghost', 'stone_clean']}))
stop('cross-fetched', START, 'cross', use('ball', 'grisle'), extra=[add('ball')], film={'every': 0.6, 'max': 22}, **shown('grisle_sulk', filmed=True))
stop('bridge-grab', START, 'bridge', do('span', 'move'), film={'every': 0.5, 'max': 9})
stop('bridge-numb', START, 'bridge', use('cloves', 'troll'), extra=[add('cloves')], film={'every': 0.7, 'max': 16}, **shown('troll_numb', filmed=True))
stop(
    'bridge-tooth',
    START,
    'bridge',
    use('pliers', 'troll_numb'),
    extra=[flag('met_troll'), flag('troll_numb'), hide('troll'), show('troll_numb')],
    film={'every': 0.6, 'max': 20},
    **shown('troll_free', filmed=True),
)
stop('bridge-over', BRIDGE, 'bridge', do('span', 'move'), film={'every': 0.8, 'max': 7})
# the garden and the parlour
stop('garden-window', BRIDGE, 'garden', do('window', 'look'), wait=900)
stop('garden-window-phone', BRIDGE, 'garden', do('window', 'look'), wait=900, viewport='844x390')
stop(
    'garden-lure',
    BRIDGE,
    'garden',
    do('bell'),
    extra=[flag('seeds_down'), show('seeds_spilled')],
    film={'every': 1, 'max': 20},
    **shown('witch_count', filmed=True),
)
stop('garden-counting', COUNTING, None)
stop('parlour', COUNTING, 'parlour')
stop('parlour-jar-phone', COUNTING, 'parlour', do('bell_jar', 'look'), viewport='844x390')
stop('parlour-cat', COUNTING, 'parlour', use('catmint', 'cat'), film={'every': 0.5, 'max': 7}, **shown('cat_happy', filmed=True))
stop('parlour-tick', COUNTING, 'parlour', use('wax', 'bell_jar'), extra=NO_CAT, film={'every': 0.7, 'max': 20}, **shown('tick', filmed=True))
stop('parlour-catch', COUNTING, 'parlour', use('jar', 'tick'), extra=OUT_OF_JAR, film={'every': 0.5, 'max': 11}, wait=300)
stop('garden-standoff', COUNTING, 'parlour', do('parlour_out', 'move'), extra=GOT_HIM, **shown('witch_hold'))
stop(
    'garden-standoff-runs',
    COUNTING,
    'parlour',
    do('parlour_out', 'move'),
    do('garden_west', 'move'),
    extra=GOT_HIM,
    **shown('witch_hold', expect={'visible': ['witch_hold'], 'hero_near': [680, 603, 30]}),
)
stop(
    'garden-curse-home',
    COUNTING,
    'parlour',
    do('parlour_out', 'move'),
    do('garden_west', 'move'),
    use('skillet_bright', 'witch_hold'),
    extra=GOT_HIM,
    film={'every': 0.6, 'max': 34},
    expect={'hidden': ['witch_hold', 'witch_horror']},
)
# the walk home
for r, o in (('bridge', 'troll_free'), ('cross', 'grisle_sulk'), ('green', 'goose_proud')):
    stop(f'home-{r}', HOME, r, film={'every': 1.5, 'max': 9}, expect={'visible': [o]})
# in by the east road, as every player comes: her portrait comes up on the other side from the stop above
stop('home-green-east', HOME, 'cross', do('cross_west', 'move'), film={'every': 1.0, 'max': 9}, expect={'visible': ['goose_proud']})
# every way to go
death('beam', START, 'loft', do('beam'), extra=[flag('beam_warned')], reason='waiting to be asked')
death('brambles', START, 'cross', do('brambles'), extra=[flag('bramble_warned')], reason='still a wolf')
death('river', START, 'bridge', do('span'), extra=[flag('span_warned')], reason='hard as a road')
death('mandrake', BRIDGE, 'garden', do('mandrakes'), extra=[flag('mandrake_warned')], reason='over like a plank')
death('gnome', BRIDGE, 'garden', do('bell'), extra=[flag('bell_warned')], reason='next to the piper')
death('jar', COUNTING, 'parlour', do('bell_jar'), extra=[*NO_CAT, flag('jar_warned')], reason='Then you were tidy')
death('sip', COUNTING, 'parlour', do('cauldron'), extra=[flag('sip_warned')], reason='mixed reviews')
death('cuckoo', COUNTING, 'parlour', do('parlour_out', 'move'), extra=[*GOT_HIM, *SOOTY, flag('door_warned')], reason='surprised cuckoo')
stop(
    'win',
    HOME,
    'tower',
    use('jar_tick', 'tock'),
    use('winding_key', 'keyhole'),
   
    kind='win',
    film={'every': 1.5, 'max': 60},
    until_end_card=True,
    expect={'game_over': 'win'},
)

if __name__ == '__main__':
    out = os.path.join(HERE, 'tour.json')
    json.dump(T, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(len(T), 'stops')
