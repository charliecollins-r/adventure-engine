"""The winning route, written short: python3 scripts/playthrough/make_route.py -> route.json (tools/playthrough/README.md)."""

import json, os

R = []


def note(t):
    R.append({'do': 'note', 'text': t})


def do(obj, verb='hand', item=None):
    R.append({'do': 'interact', 'obj': obj, 'verb': verb, **({'item': item} if item else {})})


def use(item, obj):
    do(obj, 'use_item', item)


def say(obj, *choices, leave=None):
    do(obj, 'talk')
    for c in choices:
        R.append({'do': 'choose', 'label': c})
    if leave:
        R.append({'do': 'choose', 'label': leave})


def go(obj):
    do(obj, 'move')


note('The Fair Green: one minute to seven')
do('low_ball', 'look')
do('low_ball')
do('goose', 'look')
note('The clock tower: Tock and the job')
go('to_tower')
say('tock_new')
say('tock', '"How do I carry a tick?"', '"What happens if I just open her jar?"', '"And the winding key?"', leave='"I\'ll fetch him home."')
note('Back on the green: borrowing')
go('tower_out')
use('snips', 'goose')
do('sign', 'look')
do('bowl')
do('jar_stall')
do('wax_slab')
note('The crossroads: Grisle')
go('to_cross')
do('grisle', 'look')
say('grisle')
use('ball', 'grisle')
note('The bridge: Mossback')
go('cross_east')
do('troll', 'look')
say('troll')
use('cloves', 'troll')
use('pliers', 'troll_numb')
note('PASSWORD bridge')
do('beach', 'look')
do('beach')
note('The loft: Glint')
go('bridge_west')
go('cross_west')
go('to_tower')
go('ladder')
do('glint', 'look')
say('glint')
use('gold_tooth', 'glint')
go('hatch')
go('tower_out')
note('The churchyard: Absalom')
go('to_church')
do('stone', 'look')
say('ghost_sulk')
use('sand', 'stone')
say(
    'ghost',
    '"How do you get a witch out of her house?"',
    '"What is a witch afraid of?"',
    '"Does she live alone?"',
    leave='"Rest well, Mister Quill."',
)
note('The jar of seeds and the clean pan')
go('church_out')
use('jar', 'seed_clock')
R.append({'do': 'combine', 'a': 'skillet', 'b': 'sand'})
note("The witch's garden")
go('to_cross')
go('cross_east')
go('span')
do('window', 'look')
do('heap', 'look')
use('snips', 'catmint')
use('jar_seeds', 'path')
do('bell')
note('PASSWORD counting')
note('The parlour')
go('door')
do('mirrors', 'look')
use('catmint', 'cat')
do('bell_jar', 'look')
use('wax', 'bell_jar')
use('jar', 'tick')
note('The standoff')
go('parlour_out')
say('witch_hold')
use('skillet_bright', 'witch_hold')
note('PASSWORD homeward')
note('Home')
go('garden_west')
go('bridge_west')
go('cross_west')
go('to_tower')
use('jar_tick', 'tock')
use('winding_key', 'keyhole')
if __name__ == '__main__':
    json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(R), 'steps')
