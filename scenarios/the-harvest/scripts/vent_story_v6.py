"""The story half of the vent maze v6 build: painted rooms, people, the Audience, items, the map and events.

Imported by build_vent_maze_v6.py, which passes in its helpers. Every text here follows the "Vent Maze v6: The Colony"
doc. Room geometry (exits, floors, people's hotspots) was read off the paintings on the 960x720 grid.
"""
import copy, json, os

def tele(text):
    """The Keth-Vari speaks into his head: a telepathic line (violet italic, the voice doubled with a long echo)."""
    return {'type': 'message', 'text': text, 'style': 'telepathic'}


def S(o):
    return o


# ── room data: painting, name, floor, character spot, scale, exit boxes, air ────────────────────────────
WARREN_FLOORS = [
    # H1 the ledge (foreground lip), H2 the sinew bridge, H3 the dwellings' ledge, H4 the throat's ledge
    {'floor': [[120, 610], [300, 615], [520, 625], [760, 612], [860, 605], [860, 700], [120, 700]], 'scale': 0.32, 'speed': 3.0},
    {'floor': [[80, 448], [880, 448], [880, 486], [80, 486]], 'scale': 0.26, 'speed': 3.4,
     'shadows': [[[285, 440], [345, 440], [345, 492], [285, 492]], [[712, 440], [772, 440], [772, 492], [712, 492]]]},
    {'floor': [[100, 640], [300, 652], [640, 652], [870, 632], [870, 700], [100, 700]], 'scale': 0.3, 'speed': 3.0,
     'shadows': [[[200, 630], [290, 630], [290, 700], [200, 700]], [[560, 630], [650, 630], [650, 700], [560, 700]]]},
    {'floor': [[120, 640], [400, 660], [700, 652], [800, 630], [800, 690], [120, 690]], 'scale': 0.3, 'speed': 3.0,
     'shadows': [[[60, 640], [160, 640], [160, 700], [60, 700]]]},
]
WARREN_CHAR = [(170, 660), (140, 470), (840, 660), (170, 670)]
# exits per Warren screen: direction -> (box, label)
WARREN_EXITS = [
    {'S': ((10, 380, 100, 160), '↓ Back to the gas door'), 'E': ((880, 560, 80, 140), 'Along the ledge (east) →'), 'N': ((330, 540, 190, 70), '↑ Down into the city (north)')},
    {'W': ((0, 400, 60, 110), '← Back to the ledge (west)'), 'N': ((900, 400, 60, 110), 'Across the bridge (north) →')},
    {'S': ((0, 560, 80, 150), '↓ Back to the ledge (south)'), 'E': ((890, 540, 70, 160), 'Along the dwellings (east) →')},
    {'E': ((820, 230, 140, 420), 'Into the throat (east) →'), 'S': ((300, 690, 400, 30), '↓ Back to the bridge (south)'), 'W': ((0, 380, 100, 160), '← The dwellings (west)')},
]

ROOMS = {
    'vera': [dict(bg='maze_vera', name="Vera's Alcove", floor=True, char=(560, 650))],
    'chapel': [dict(bg='maze_chapel', name='The Chapel', floor=True, char=(560, 650), north=(430, 190, 110, 200)),
               dict(bg='maze_confessional', name='The Confessional', floor=False)],
    'hollow': [dict(bg='maze_archivist_1', name="The Archivist's Hollow", floor=True, char=(560, 650), north=(410, 230, 130, 230)),
               dict(bg='maze_archivist_2', name='The Archivist', floor=False)],
    'camp': [dict(bg='maze_camp', name="The Escapee's Camp", floor=True, char=(480, 650), north=(380, 130, 200, 290)),
             dict(bg='maze_last_hide', name='Her Last Hide', floor=False)],
    'nursery': [dict(bg='maze_nursery', name='The Egg Sacs', floor=True, char=(480, 650), north=(460, 170, 160, 260), scale=1.0),
                dict(bg='maze_court_2', name='The Brood Chamber', floor=[[100, 560], [520, 560], [520, 700], [100, 700]], char=(220, 640),
                     north=(440, 40, 140, 260), scale=0.5, speed=1.3),
                dict(bg='maze_court_3', name='The Queen', floor=[[150, 600], [800, 600], [800, 652], [150, 652]], char=(480, 640),
                     north=(380, 20, 200, 120), scale=0.25, speed=2.0)],
    'cache': [dict(bg='maze_cache', name='The Cache', floor=True, char=(560, 650), north=(380, 270, 200, 260)),
              dict(bg='maze_cache_vault', name="The Cache's Vault", floor=True, char=(480, 660))],
    'seam': [dict(bg='maze_seam', name='The Hull Seam', floor=True, char=(560, 650))],
    'grate': [dict(bg='maze_grate_office', name="Over the Curator's Office", floor=False)],
    'lever': [dict(bg='maze_z1_deadend', name='The Lever', floor=True, char=(480, 650))],
}
MUSIC_ROOM = {'nursery': 'audio/music_court.mp3'}


def room(c, name, idx, vid, links, exit_obj, msg, obj, it, ZR, zone, BOX_S, ROOM_FLOOR, LIGHTS, MUSIC, REFILL, G, SPR):
    z = zone(c)
    objs = []
    if name == 'warren':
        f = WARREN_FLOORS[idx]
        view = {'id': vid(c), 'name': 'The Warren', 'background_key': vid(c), 'background_file': f'backgrounds/maze/maze_warren_{idx + 1}.webp',
                'objects': [], 'enter_sound': 'crawl', 'music': 'audio/music_gut.mp3', 'map_xy': [c[0], 14 - c[1]],
                'character': {'x': WARREN_CHAR[idx][0], 'y': WARREN_CHAR[idx][1], 'facing': 'right', 'sprite_set': 'idle'},
                'walk_area': {k: v for k, v in f.items()}, 'on_enter': list(REFILL),
                'ambient_lighting': {'lights': [{'x': 0.5, 'y': 0.4, 'radius': 0.55, 'color': [90, 220, 160], 'pulse_speed': 0.11, 'pulse_amount': 0.3, 'alpha': 0.12}], 'flicker': False},
                'lighting_variants': [{'when': [{'type': 'flag_is', 'flag': 'vesk_allied', 'value': 'true'}],
                                       'lighting': {'lights': [{'x': 0.5, 'y': 0.4, 'radius': 0.6, 'color': [255, 180, 80], 'pulse_speed': 0.15, 'pulse_amount': 0.2, 'alpha': 0.16}], 'flicker': False}}],
                'hints': [{'text': "This city sees by moving air. On the in-breath the wind masks you: walk. When the air goes still, stand still or in a shadow. Watch the Wardens' lanes first.", 'when': []},
                          {'text': 'The colony knows you now. Walk where you like.', 'when': [{'type': 'flag_is', 'flag': 'vesk_allied', 'value': 'true'}]}]}
        for d, (box, label) in WARREN_EXITS[idx].items():
            o = exit_obj(c, d, box)
            o['visual']['label'] = label
            objs.append(o)
    else:
        spec = ROOMS[name][idx]
        view = {'id': vid(c), 'name': spec['name'], 'background_key': vid(c), 'background_file': f"backgrounds/maze/{spec['bg']}.webp",
                'objects': [], 'enter_sound': 'crawl', 'music': MUSIC_ROOM.get(name, MUSIC[z]), 'map_xy': [c[0], 14 - c[1]],
                'ambient_lighting': {'lights': copy.deepcopy(LIGHTS[z]), 'flicker': False}, 'hints': [{'text': ROOM_HINT.get(name, 'Look around.'), 'when': []}]}
        if spec.get('floor'):
            fl = ROOM_FLOOR if spec['floor'] is True else spec['floor']
            view['walk_area'] = {'floor': fl}
            if spec.get('scale'): view['walk_area']['scale'] = spec['scale']
            if spec.get('speed'): view['walk_area']['speed'] = spec['speed']
            view['character'] = {'x': spec['char'][0], 'y': spec['char'][1], 'facing': 'up', 'sprite_set': 'idle'}
        if c in {tuple(x) for r in G['air_rooms'] for x in G['rooms'][r]}:
            view['on_enter'] = list(REFILL)
        for d, n in links(c):
            box = BOX_S if d == 'S' else spec.get('north', (400, 200, 160, 260))
            o = exit_obj(c, d, box)
            objs.append(o)
    view['objects'] = [o['id'] for o in objs]
    return view, objs


ROOM_HINT = {
    'vera': 'Vera has lived down here for thirty years. TALK to her.',
    'chapel': 'Someone keeps candles burning here. Go deeper.',
    'hollow': 'The walls are covered in ears. Something down here remembers.',
    'camp': 'Someone lived here once. Look at what she left.',
    'nursery': "The Queen's court. The royal guard wants the colony's greeting before it lets you deeper.",
    'cache': 'Choir trophies. Look for something you can use.',
    'seam': 'Cold air through a crack in the hull. Breathe.',
    'grate': 'Watch, and listen to what it hums.',
    'lever': 'A Choir maintenance lever. HAND it.',
}


HELMET = 'emergency_suit_helmet'   # the Keth-Vari's gift at the junction (if you were kind to it upstairs); the Warren's membrane tears it off


def build(s, O, V, G, vid, links, exit_obj, msg, flag, is_, not_, over, obj, it, REFILL, SPR, CELLS, step, zone, K):
    nv, no = K['new_views'], K['new_objs']
    NV = {v['id']: v for v in nv}
    NO = {o['id']: o for o in no}
    def add(o, view_id):
        no.append(o); NO[o['id']] = o
        v = NV.get(view_id) or V.get(view_id)
        v['objects'].append(o['id'])
        return o
    def setv(view, at=None, **kw):
        e = {'type': 'set_view', 'view': view}
        if at: e['at'] = at
        e.update(kw)
        return e
    def ckpt(cid, text):
        return {'type': 'set_checkpoint', 'id': cid, 'text': text, 'no_undo': True}
    sounds = s['setting'].setdefault('sounds', {})
    for k, f in {'lung_in': 'audio/vents/lung_in.mp3', 'lung_out': 'audio/vents/lung_out.mp3', 'throat_gulp': 'audio/vents/throat_gulp.mp3',
                 'vent_scald': 'audio/vents/vent_scald.mp3', 'cough': 'audio/vents/cough.mp3', 'heartbeat': 'audio/vents/heartbeat.mp3',
                 'warden_click': 'audio/vents/warden_click.mp3', 'warden_click_far': 'audio/vents/warden_click_far.mp3',
                 'surge_roar': 'audio/vents/surge_roar.mp3', 'surge_far': 'audio/vents/surge_far.mp3', 'curator_hum': 'audio/vents/curator_hum.mp3',
                 'colony_knock': 'audio/vents/colony_knock.mp3', 'breath_long': 'audio/vents/breath_long.mp3', 'breath_short': 'audio/vents/breath_short.mp3',
                 'listen': 'audio/vents/listen.mp3', 'lever': 'audio/vents/lever.mp3', 'membrane_tear': 'audio/vents/membrane_tear.mp3',
                 'bellows_stop': 'audio/vents/bellows_stop.mp3', 'queen': 'audio/vents/queen.mp3'}.items():
        sounds[k] = f
    vc = lambda c: vid(tuple(c))
    J, EXIT, GAS, DOOR = K['JUNCTION'], K['EXIT'], K['GAS'], K['GAS_DOOR']
    N3, CORE_IN = K['BORDER_N3'], K['BORDER_CORE']
    warren = [tuple(x) for x in G['rooms']['warren']]
    court = [tuple(x) for x in G['rooms']['nursery']]

    # ── items ─────────────────────────────────────────────────────────────────────────────────────────
    mine = ('lung_sac', 'call_stone', 'hollowed_tag', 'queen_egg', 'claw_ring', 'mission_patch', 'choir_multitool')
    s['items'] = [i for i in s['items'] if i['id'] not in mine]
    s['items'] += [
        {'id': 'lung_sac', 'name': 'Lung-sac', 'description': 'A living air bladder from the Queen. It holds four breaths and refills at folds and air rooms.', 'icon_file': 'items/lung_sac.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("A plump amber-veined sac tied off with sinew. It holds four breaths: squeeze it (the button up top) to breathe anywhere. Folds and air rooms refill it.")]},
                     {'verb': 'hand', 'when': [is_('in_thin_air')], 'then': [{'type': 'meter_transfer', 'meter': 'lungsac', 'to': 'breath'}, msg("I squeeze the lung-sac and breathe what it gives me.")]}]},
        {'id': 'call_stone', 'name': 'Call-stone', 'description': "A hollow shell with breathing holes. Tap it on a grate and the colony knocks on the walls far away.", 'icon_file': 'items/call_stone.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("Tapped on a grate in the Core, it sets the colony knocking far off and draws the Curator away. Two taps; they come back if I start the Core again.")]}]},
        {'id': 'hollowed_tag', 'name': 'Hollowed Tag', 'description': "My specimen tag, eaten hollow by the brood. The Choir have lost my trail.", 'icon_file': 'items/hollowed_tag.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("Riddled with bore holes, its display dark. The brood ate the signal and the countdown with it. It still says what I am, just not where.")]}]},
        {'id': 'queen_egg', 'name': "The Queen's Egg", 'description': "One of the colony's eggs, in a cradle of sinew. A gift for someone she calls kin.", 'icon_file': 'items/queen_egg.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("A hen's-egg-sized sac of glowing amber with a curled larva inside. It's warm, and now and then it breathes.")]}]},
        {'id': 'claw_ring', 'name': 'Claw Ring', 'description': 'A curved Keth-Vari claw bound into a ring with copper wire.', 'icon_file': 'items/claw_ring.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("One of the Keth-Vari's own claws, wired into a loop and scratched with tally marks. It fits. A promise in a language I'm still learning.")]}]},
        {'id': 'mission_patch', 'name': "Vera's Patch", 'description': "Vera Halloran's mission patch, torn from her flight suit. Her name, to take home.", 'icon_file': 'items/mission_patch.png',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("Faded orange, a rocket in a ring of stars. On the back in marker: V. HALLORAN, LIFE SUPPORT. I'll take her name home.")]}]},
        {'id': 'choir_multitool', 'name': 'Choir Multitool', 'description': 'A Choir maintenance tool, long and strong. It would jam almost anything.', 'icon': 'tool',
         'examine': [{'verb': 'look', 'when': [], 'then': [msg("From the Cache: a long bone-handled rod with a dozen folding prongs. Long and strong enough to jam a fan.")]}]},
    ]

    # ── player actions: listen, squeeze the lung-sac ─────────────────────────────────────────────────
    folds_air = [vid(tuple(c)) for c in G['folds']] + [vid(tuple(c)) for r in G['air_rooms'] for c in G['rooms'][r]]
    s['setting']['actions'] = [
        {'id': 'listen', 'label': 'Listen', 'title': 'Hold your breath and listen (costs a breath; you make no sound this move)',
         'when': [is_('in_thin_air')],
         'effects': [{'type': 'meter_add', 'meter': 'breath', 'amount': -1}, flag('held_breath'), {'type': 'play_sound', 'sound': 'listen'},
                     {'type': 'sense', 'radius': 2, 'bonus': {'when': [is_('vesk_allied')], 'radius': 3},
                      'text': "I hold my breath and listen. Only the ship breathing. Nothing near.",
                      'kinds': [{'label': 'Cold air', 'views': folds_air},
                                {'label': 'A duct breathing', 'views': [vid(tuple(c)) for c in G['breathing']]},
                                {'label': 'A scorched hiss (a purge duct opens off that screen)', 'views': sorted({vid(c) for c in CELLS if tuple(c) not in {tuple(p) for p in G['purge']} for d, n in links(c) if tuple(n) in {tuple(p) for p in G['purge']}})},
                                {'label': 'Dry clicking (a Warden)', 'patrol': 'v6_warden_w1'},
                                {'label': 'Dry clicking (a Warden)', 'patrol': 'v6_warden_w2'},
                                {'label': 'Cold light through a grate', 'views': [vid(tuple(c)) for c in G['grates']]}]}]},
        {'id': 'squeeze', 'label': 'Squeeze sac', 'title': 'Breathe from the lung-sac',
         'when': [is_('in_thin_air'), {'type': 'has_item', 'item': 'lung_sac'}, {'type': 'meter_above', 'meter': 'lungsac', 'threshold': 0}],
         'effects': [{'type': 'meter_transfer', 'meter': 'lungsac', 'to': 'breath'}, msg("I squeeze the lung-sac and breathe.")]},
    ]

    # ── 1. into the vent: the Choir eye, the Keth-Vari's path, the Outer Ducts checkpoint ────────────
    keth_ally = {'type': 'any_of', 'conditions': [is_('promised_freedom'), is_('prisoner_fed')]}
    keth_enemy = {'type': 'all_of', 'conditions': [not_('promised_freedom'), not_('prisoner_fed'),
                                                    {'type': 'any_of', 'conditions': [is_('prisoner_bond', 'pragmatic'), is_('prisoner_bond', 'silent')]}]}
    entry = O['nav_act1_vent_entry_to_act1_vent_junction']
    for x in entry['interactions']:
        if x['verb'] == 'move':
            x['then'] = [e for e in x['then'] if e.get('type') in ('set_view', 'message')] + [
                flag('in_vents'),
                {'type': 'conditional_effect', 'when': [keth_ally], 'then': [flag('keth_path', 'ally')],
                 'else': [{'type': 'conditional_effect', 'when': [keth_enemy], 'then': [flag('keth_path', 'enemy')], 'else': [flag('keth_path', 'none')]}]},
                # the Keth-Vari's gift, if you were kind upstairs: a breathing helmet for the gas (without it, the Gas Chamber's lulls)
                {'type': 'conditional_effect', 'when': [keth_ally, not_('keth_gave_helmet'), {'type': 'not_has_item', 'item': HELMET}],
                 'then': [msg('Something clatters down a side duct and rolls to my feet: a Choir breathing helmet, far too big, tied up in a strip of shed grey skin.'),
                          tele('For the bad air, small one. Your kind breathes so much.'),
                          {'type': 'add_item', 'item': HELMET}, flag('keth_gave_helmet'), flag('emergency_helmet_taken'),
                          {'type': 'add_score', 'id': 'emergency_helmet_taken', 'points': 2}, {'type': 'equip_item', 'item': HELMET}]},
                ckpt('outer', 'the vent junction')]
    V['act1_vent_junction']['map_xy'] = [J[0], 14 - J[1]]
    V['act1_vent_junction']['objects'] = [o for o in V['act1_vent_junction']['objects'] if o != 'junction_keth_vari']
    # the v3 Keth-Vari wave at the junction is replaced by the Warren's Keth-Vari
    s['objects'] = [o for o in s['objects'] if o['id'] != 'junction_keth_vari']
    s['events'] = [e for e in s['events'] if 'junction_keth' not in json.dumps(e)]
    for oid, d in (('nav_act1_vent_junction_to_act1_vent_gas_chamber', 'W'), ('nav_act1_vent_junction_to_act1_vent_collapsed', 'E')):
        n = step(J, d)
        for x in O[oid]['interactions']:
            for e in x.get('then', []):
                if e.get('type') == 'set_view': e['view'] = vid(n); e.pop('at', None)
        O[oid]['name'] = 'West Duct' if d == 'W' else 'East Duct'
    for h in V['act1_vent_junction'].get('hints', []):
        if not h.get('when'):
            h['text'] = "The Gut's door is far west, behind a Choir quarantine seal; the seal's lever is far east. Your map is north-up: count your turns."
    # the Choir eye at the grate, once, when you drop in during the alarm
    s['events'].append({'id': 'v6_choir_eye', 'one_shot': True,
                        'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'act1_ventilation_shaft'}, is_('alarm_hunters_out')]},
                        'effects': [{'type': 'show_closeup', 'image': 'closeups/maze_choir_eye.webp'}, {'type': 'play_sound', 'sound': 'curator'},
                                    # three beats, not one three-row subtitle (round 12): the eye, its words, the silence after
                                    {'type': 'sequence', 'in_view': True, 'beats': [
                                        {'effects': [msg('The grate above goes dark. A vast wet eye fills it.')]},
                                        {'wait': 3.0, 'effects': [msg('A voice like a chord answers from the grate.')]},
                                        # the Curator says its own words (round 13: not the narrator quoting it)
                                        {'wait': 3.0, 'effects': [dict(msg('Let the walls have it.'), speaker='Curator')]},
                                        {'wait': 3.0, 'effects': [msg("The clicking upstairs stops. They've left me to the vents.")]}]}]})   # waits: the reading time of unvoiced beats

    # ── 2. the Outer Ducts: the lever, the Gas Chamber and its door ─────────────────────────────────
    lever_c = tuple(G['rooms']['lever'][0])
    add(obj('v6_lever', 'Quarantine Lever', 'A heavy Choir lever on a corroded bronze plate.', (443, 210, 74, 264),
            [it('look', [msg('A heavy lever on a bronze plate, warning light dull red. Beside it, in Choir glyphs and scratched human letters: "GAS DOOR - WEST".')], when=[not_('lever_pulled')]),
             it('look', [msg("The lever is down, its light amber. Far to the west, the Gas Chamber's quarantine seal is open.")]),
             it('hand', [msg("I hang my weight on the lever. It grinds down, the light turns amber, and far to the west something heavy unlocks with a boom."),
                         flag('lever_pulled'), {'type': 'play_sound', 'sound': 'lever'}, {'type': 'add_score', 'points': 2, 'id': 'v6_lever'}], when=[not_('lever_pulled')]),
             it('hand', [msg('It\'s down. The seal is open.')])],
            sprite=SPR['lever']([{'when': [is_('lever_pulled')], 'frame': 1}, {'when': [], 'frame': 0}]), walk_to={'x': 480, 'y': 650}),
        vid(lever_c))
    # the Gas Chamber (existing room): new painting with the dead Vesk, exits re-wired, the scout
    gv = V['act1_vent_gas_chamber']
    gv['background_file'] = 'backgrounds/maze/maze_gas_chamber.webp'
    gv['map_xy'] = [GAS[0], 14 - GAS[1]]
    for oid, d in (('nav_act1_vent_gas_to_act1_vent_fan_room', 'W'), ('nav_act1_vent_gas_to_act1_vent_junction', 'E')):
        n = step(GAS, d)
        for x in O[oid]['interactions']:
            for e in x.get('then', []):
                if e.get('type') == 'set_view': e['view'] = vid(n); e.pop('at', None)
        O[oid]['name'] = 'Deeper into the gas (west)' if d == 'W' else 'Back to the ducts (east)'
    # through the gas: the helmet (the Keth-Vari's gift), or without it a dash in a lull of the pipe's pulse, holding your breath.
    # A run into the surge is refused once with a warning; only a second one kills. (The soft-lock search sees the lull: a cycle's first phase.)
    has_h, no_h = {'type': 'has_item', 'item': HELMET}, {'type': 'not_has_item', 'item': HELMET}
    s['cycles'].append({'id': 'v6_gas_pulse', 'when': [no_h], 'views': ['act1_vent_gas_chamber'],
                        'phases': [{'id': 'lull', 'seconds': 7, 'sound': 'throat_gulp', 'message': 'The pipe sucks back with a wet gasp. The haze thins.'},
                                   {'id': 'surge', 'seconds': 6, 'sound': 'vent_scald', 'message': 'The pipe heaves. The gas rolls out thick again.'}]})
    lull = {'type': 'cycle_is', 'cycle': 'v6_gas_pulse', 'phase': 'lull'}
    west = vid(step(GAS, 'W'))
    O['nav_act1_vent_gas_to_act1_vent_fan_room']['interactions'] = [
        it('look', [msg('The tunnel goes on through the gas. With the helmet, I could make it. Beyond the haze, a rhythmic grinding.')], when=[has_h]),
        it('look', [msg('The tunnel goes on through the thickest gas, toward a distant grinding. It comes in pulses: when the pipe sucks back, the haze thins. In a lull I could hold my breath and run for it.')]),
        it('move', [setv(west), msg('The visor seals and I push on through the gas, past the curled bodies, to the door at the far end.')], when=[has_h]),
        it('move', [setv(west), {'type': 'play_sound', 'sound': 'cough'},
                    msg('I gulp the last clean air, hold it, and run through the thinning haze, past the curled bodies, to the door at the far end. ...And breathe.')], when=[lull]),
        it('move', [msg('Not now: the pipe is heaving it out thick. I\'ll wait for it to suck back, then run.'), flag('gas_surge_warned')], when=[not_('gas_surge_warned')]),
        it('move', [msg('I hold my breath and plunge into the thick of it. My eyes stream. My throat closes...'),
                    dict(over('Toxic Death', 'You ran into the surge. A held breath lasts about nine seconds; the surge lasts longer. '
                                             'Wait until the pipe sucks back and the haze thins, then run.'), sound='audio/deaths/gas.mp3')]),
        it('hand', [msg('Air pushes against me from deeper in. Something ahead is moving a lot of it.')]),
        it('talk', [msg('Grinding echoes through the gas from up ahead.')])]
    gv['hints'] = [{'when': [], 'text': 'This section is full of toxic gas from a cracked bio-organic pipe. It comes in pulses.'},
                   {'when': [no_h], 'text': 'No helmet? Watch the pipe: when it sucks back and the haze thins, go west at once and hold your breath. Never go in a surge.'},
                   {'when': [has_h], 'text': 'The helmet should protect you from the gas. Press forward.'}]
    add(obj('v6_dead_vesk', 'Dead Vesk', 'Pale many-legged bodies curled on the floor.', (180, 600, 380, 110),
            [it('look', [msg("Three pale many-legged bodies, curled where the gas caught them, bigger nearer the door. Trying to get out, or get something in.")]),
             it('hand', [msg("Soft and cold through the glove. Whoever made this gas made it for them.")]),
             it('talk', [msg("Nothing answers. Far off behind the walls, something breathes in.")])]), 'act1_vent_gas_chamber')
    # the scout watches from the edge of the gas (the duct east of the Gas Chamber)
    east = vid(step(GAS, 'E'))
    add(obj('v6_scout', 'Pale shape', 'Something pale, crouched in a side duct.', (700, 400, 150, 120),
            [it('look', [msg("Something pale and many-legged at the edge of the haze, eyeless head raised, slits fluttering. It won't enter the gas. I blink: gone."), {'type': 'hide_object', 'object': 'v6_scout'}]),
             it('hand', [msg("It flinches back before I'm anywhere near, and is gone down the duct."), {'type': 'hide_object', 'object': 'v6_scout'}]),
             it('talk', [msg("Its breathing slits flutter at me: long, short, long. Then it flees."), {'type': 'hide_object', 'object': 'v6_scout'}])],
            sprite=SPR['scout'](0), layer='sorted'), east)
    # the gas door: the N exit into the Warren is the quarantine seal, then the colony's membrane
    dv = NV[vid(DOOR)]
    dv['name'] = 'The Gas Chamber Door'
    dv['ambient_lighting']['lights'].append({'x': 0.5, 'y': 0.5, 'radius': 0.7, 'color': [170, 220, 60], 'pulse_speed': 0.2, 'pulse_amount': 0.2, 'alpha': 0.22})
    gate = NO[f'nav_v6_{DOOR[0]}_{DOOR[1]}_north']
    gate['name'] = 'The quarantine seal'
    gate['visual']['label'] = '↑ The seal'
    gate['interactions'] = [
        it('look', [msg("A Choir quarantine seal, riveted bronze. Through a crack, something pale and wet stretches across the opening, breathing.")], when=[not_('lever_pulled')]),
        it('look', [msg("The seal stands open. Beyond it the colony has grown a taut, wet membrane across the opening to keep the gas out.")]),
        it('move', [msg("The seal won't budge. A Choir lock: the release must be somewhere else in the ducts, probably far from here.")], when=[not_('lever_pulled')]),
        it('move', [setv(vid(warren[0]), at={'x': 160, 'y': 660, 'facing': 'right'}),
                    {'type': 'conditional_effect', 'when': [{'type': 'has_item', 'item': HELMET}],
                     'then': [msg("The membrane clings, stretches, peels my helmet off like fruit skin and spits me out on a ledge. "
                                  "Above, a sky of breathing ribs. Below, a city."),
                              {'type': 'play_sound', 'sound': 'membrane_tear'}, {'type': 'set_character', 'sprite_set': 'idle'}, flag('helmet_torn'),
                              {'type': 'remove_item', 'item': HELMET}],
                     'else': [msg('The membrane clings, stretches, seals wet over my face, and spits me out on a ledge. Above, a sky of breathing ribs. Below, a city.'),
                              {'type': 'play_sound', 'sound': 'membrane_tear'}]},
                    flag('in_thin_air'),
                    {'type': 'meter_set', 'meter': 'breath', 'value': 'max'}, ckpt('gut', 'the Warren ledge')]),
        it('hand', [msg('Cold bronze, sweating gas.')]),
    ]
    # the Warren's way back out is one way
    h1 = NV[vid(warren[0])]
    back = NO[f'nav_v6_{warren[0][0]}_{warren[0][1]}_south']
    back['interactions'] = [it('look', [msg("The duct I came out of. The membrane has closed over it, gas behind. No going back.")]),
                            it('move', [msg("The membrane has sealed behind me. No going back through the gas now.")]),
                            it('hand', [msg('Warm, and it pushes back.')])]
    # the scout again, waiting on the far side of the gas
    add(obj('v6_scout_warren', 'The scout', 'The pale scout from the Outer Ducts.', (220, 560, 60, 50),
            [it('look', [msg("The pale scout from the Outer Ducts. It watched me cross the gas it couldn't, and now scuttles into the city to tell someone."), {'type': 'hide_object', 'object': 'v6_scout_warren'}]),
             it('talk', [msg('"I came through your gas. You\'re welcome." It flees.'), {'type': 'hide_object', 'object': 'v6_scout_warren'}])],
            sprite=dict(SPR['scout'](0), scale=0.09), look_range=False), vid(warren[0]))   # fleeing: seen from anywhere

    # ── 3. the Warren: sensing Wardens, the wind, the Keth-Vari ─────────────────────────────────────
    lanes = {1: ([[880, 470], [100, 470], [880, 470]], 24, 150), 2: ([[100, 668], [880, 650], [100, 668]], 28, 140), 3: ([[760, 650], [640, 655], [760, 650]], 10, 125)}
    for idx, (path, period, radius) in lanes.items():
        s['patrols'].append({'id': f'v6_warren_warden_{idx}', 'name': 'A Warden', 'when': [is_('in_thin_air'), not_('vesk_allied')], 'period': period, 'first_at': 0,
                             'warn_seconds': 0, 'notice_seconds': 0.5, 'enter_sound': '',
                             'sprite': dict(SPR['warden'], scale=0.34), 'shadow': {'width': 30, 'height': 5, 'opacity': 0.4},
                             'stops': [{'views': [vid(warren[idx])], 'enter': 0, 'leave': period, 'path': path,
                                        'sense': {'radius': radius, 'only_while_moving': True, 'masked_when': [{'type': 'cycle_is', 'cycle': 'v6_lung', 'phase': 'in'}]}}],
                             'on_caught': [{'type': 'play_sound', 'sound': 'warden_click'}, msg("It turns. A click, and the whole city answers."),
                                           over('Seen', "The Vesk feel moving air. On the in-breath the wind hides you; in the still, anything moving near a "
                                                "Warden is felt. Walk with the wind, freeze in the still, use the pillar and alcove shadows. You "
                                                "start again from the ledge.")]})
    # the Keth-Vari in the dwellings (ally), or seen once on a far perch (indifferent); the enemy has left false marks
    add(obj('v6_keth', 'The Keth-Vari', 'The long-limbed prisoner from upstairs, perched on a rib.', (800, 470, 90, 80),
            [it('look', [msg('The Keth-Vari, perched among the honeycomb homes, as at ease here as anywhere.'),
                         tele('Wall-mothers. They took me in. They will take you in too, if you are polite.')]),
             it('talk', [tele('You came down after all.'),
                         msg('Long hands scratch the torn half of the Gut onto my map: folds, ducts, a curl for the court.'),
                         tele('She wants three things. Speak her way. Give up the Choir\'s mark. A promise.'),
                         msg('It taps my tag.'), tele('That, first.'),
                         flag('keth_marks'), {'type': 'add_score', 'points': 2, 'id': 'v6_keth_marks'}]),
             it('hand', [msg('It clasps my hand in both of its long ones.'), tele('Go on. They are watching you.')])],
            visible=True, walk_to={'x': 820, 'y': 660}), vid(warren[2]))
    s['events'].append({'id': 'v6_keth_show', 'one_shot': False, 'trigger': {'type': 'view_is', 'view': vid(warren[2])},
                        'effects': [{'type': 'conditional_effect', 'when': [is_('keth_path', 'ally')], 'then': [{'type': 'show_object', 'object': 'v6_keth'}],
                                     'else': [{'type': 'hide_object', 'object': 'v6_keth'}]}]})
    s['events'].append({'id': 'v6_keth_false', 'one_shot': True,
                        'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': vid(warren[0])}, is_('keth_path', 'enemy')]},
                        'effects': [flag('keth_false_marks'), msg("Scratched into the ledge, fresh: a map of the torn half of the Gut, in four-fingered strokes. Someone wants me to have it. The Keth-Vari hasn't forgiven me.")]})
    # workers coming and going in the dwellings
    add(obj('v6_workers', 'Vesk workers', 'Cat-sized pale workers, coming and going.', (420, 610, 60, 40),
            [it('look', [msg("Cat-sized workers carry food and egg crust along the ledge, breathing at each other in passing. A whole city of them.")]),
             it('talk', [msg("They freeze at my voice, slits wide, then hurry on.")])],
            sprite=dict(SPR['worker'], scale=0.09), look_range=False), vid(warren[2]))   # a sensing Warden walks this room: a Look never walks him

    # ── 4. the people of the Gut ────────────────────────────────────────────────────────────────────
    greet = flag('vesk_greeting_known')
    vera = vid(tuple(G['rooms']['vera'][0]))
    add(obj('v6_vera', 'Vera Halloran', 'A woman grown into the wall, breathing slits in the flesh around her.', (330, 130, 300, 300),
            [it('look', [msg("A woman the colony grew into the wall, Vesk slits breathing round her face. Her old flight suit reads HALLORAN.")]),
             it('talk', [{'type': 'show_dialogue', 'prompt': "\"Thirty years,\" she says thinly; her lungs clean the colony's air. \"The Choir threw me down here to die. The Vesk grew me into the wall to live. They chose kindness.\"",
                          'choices': [
                              {'label': '"How do I talk to them?"', 'then': [greet, msg("\"Long, short, long: their greeting. It means I come to listen. Breathe it at the royal guard and it'll let you pass.\" She shows me: a long exhale, a short, a long.")]},
                              {'label': '"How do the Wardens hunt?"', 'then': [msg('"By moving air. They sweep the same loops on a rhythm, clicking a few seconds before they come. Get in a cold fold and hold still. In the Warren, move with the wind."')]},
                              {'label': '"What do they want?"', 'then': [msg('"To stop the burning. The Choir fire the Purge Core, scald the border ducts and gassed the door. The young die first. They need someone small who can turn a Choir valve. You."')]},
                              {'label': '"Can I do anything for you?"', 'when': [{'type': 'flag_not', 'flag': 'vera_fate', 'value': 'name'}, {'type': 'flag_not', 'flag': 'vera_fate', 'value': 'mercy'}],
                               'then': [{'type': 'show_dialogue', 'prompt': '"I could ask two things. Take my name home. Or..." She looks at the slits breathing for her. "Let me stop."',
                                         'choices': [{'label': 'Take her name home', 'then': [{'type': 'add_item', 'item': 'mission_patch'}, {'type': 'set_flag', 'flag': 'vera_fate', 'value': 'name'},
                                                                                              {'type': 'add_score', 'points': 3, 'id': 'v6_vera'}, msg('With stiff fingers she works the patch off her suit and gives it to me. "Halloran. Life support. Tell them I kept the air clean to the end."')]},
                                                     {'label': 'Mercy', 'then': [{'type': 'set_flag', 'flag': 'vera_fate', 'value': 'mercy'}, {'type': 'add_score', 'points': 3, 'id': 'v6_vera'},
                                                                                 msg("I hold her hand while her slits slow, and stop. Below, the Warren's lights dim and the colony breathes out.")]},
                                                     {'label': 'Not yet', 'then': [msg('"Not yet, then." She almost smiles.')]}]}]}]}]),
             it('hand', [msg('Her hand is cool and dry. She squeezes back, faintly.')])], walk_to={'x': 480, 'y': 640}), vera)
    chapel, conf = vid(tuple(G['rooms']['chapel'][0])), vid(tuple(G['rooms']['chapel'][1]))
    add(obj('v6_candles', 'Candles', 'Candles of rendered fat, burning in the ribs.', (130, 320, 140, 120),
            [it('look', [msg("Fat candles burn in the rib-niches. Scratched into the bone, over and over, one word in Choir glyphs. I can't read it. It looks like an apology.")])]), chapel)
    add(obj('v6_penitent', 'The Penitent', 'A Choir face grafted into the wall.', (380, 240, 200, 260),
            [it('look', [msg("A gaunt grey Choir face, grafted among bones and candles. Its eyes open, as big as the Curator's. It is weeping.")]),
             it('talk', [{'type': 'show_dialogue', 'prompt': '"Small one." A cracked chord of a voice. "I refused to fire a purge, so they grafted me here to hear every one. The Vesk keep me alive. I am the only Choir that ever spared them."',
                          'choices': [
                              {'label': '"What is the purge?"', 'then': [flag('purge_explained'), msg("\"The Core is a furnace. Every few minutes a hot wind rolls along the north ducts: hide in a fold when it roars. The Purge Heart drives it, the fan at the Core's far end, and it blows the gas. Jam it, and both stop.\"")]},
                              {'label': '"How do I jam the Heart?"', 'then': [msg("\"Something long and strong in its drive, where muscle meets axle. Your scalpel, or the Choir multitool the Collector keeps in the Cache, in the Core's east. Be quick: the Curator will guess.\"")]},
                              {'label': '"Is there a shorter way to the court?"', 'then': [flag('valve_known'), msg('"The Heart Valve, mid-Gut. It opens for stasis fluid. Or a song." It hums a long, low chord. "Go to the valve. I will sing it open for you."'), flag('valve_open')]},
                              {'label': '"Do you want anything?"', 'then': [flag('penitent_message'), msg('"Tell the Curator, if you live to: the Penitent still sings."')]}]}]),
             it('hand', [msg("Cold, smooth skin. The eyes close, as if the touch is more than it can bear.")])]), conf)
    hollow, arch = vid(tuple(G['rooms']['hollow'][0])), vid(tuple(G['rooms']['hollow'][1]))
    add(obj('v6_ears', 'Walls of ears', 'Thousands of small grown ears.', (100, 150, 220, 380),
            [it('look', [msg("Thousands of small soft ears cover the walls, every one turned toward the dark at the end of the hollow.")])]), hollow)
    add(obj('v6_archivist', 'The Archivist', 'An old, blind grub that remembers by sound.', (300, 120, 380, 380),
            [it('look', [msg("A vast blind grub half-sunk in a pool, ringed by ears. The colony's memory: it keeps everything it has heard.")]),
             it('talk', [{'type': 'show_dialogue', 'prompt': "The Archivist turns its blind head to me. Its whole body is a throat. What do I ask it to play?",
                          'choices': [
                              {'label': 'The homeworld', 'then': [msg("Rain on a warm wet world. Then the sky tearing, siphon beams, soil and larvae riding up into the dark. The Choir ate their world; the Vesk survived inside it.")]},
                              {'label': 'The greeting', 'then': [greet, msg('It breathes for me: long, short, long. "I come to listen." Again, slower, until I have it.')]},
                              {'label': 'The woman before you', 'then': [msg("A hoarse woman's voice: \"She won't take me while the Choir's mark is on me. It's the last thing that says where I came from.\" Crying, then footsteps going away down a duct.")]},
                              {'label': 'Anything else', 'then': [msg('Static, then, crisp and impossible: "Outrider, this is Mission Control, do you read?" Stolen from something that steals voices. Worth remembering.')]}]}]),
             it('hand', [msg("Soft and warm; the whole body hums under my palm like a held note.")])]), arch)
    camp, hide = vid(tuple(G['rooms']['camp'][0])), vid(tuple(G['rooms']['camp'][1]))
    add(obj('v6_camp_map', 'Map scrap', 'A scrap of map, pinned up by the lantern.', (820, 420, 120, 140),
            [it('look', [msg("A torn scrap of map: the torn half of the Gut, in a careful human hand. Folds circled, a curl in the north for the court.")]),
             it('hand', [msg("I copy her scrap onto my map, line for line. The torn half isn't blank any more."), flag('camp_map_piece'), {'type': 'add_score', 'points': 2, 'id': 'v6_camp_map'}])]), camp)
    add(obj('v6_camp_things', 'Her things', 'A rolled blanket, a book, a lantern.', (220, 440, 200, 100),
            [it('look', [msg("A thermal blanket, a coverless book, a lantern burning fat. Someone lived here a long time.")])]), camp)
    add(obj('v6_escapee', 'The escapee', 'A woman in an orange flight suit, curled on the floor.', (450, 450, 350, 220),
            [it('look', [msg("A woman in a burned orange flight suit, curled toward the wall, scorched down one side the way the Core burns. She tried it alone, came back, and lay down.")]),
             it('hand', [msg("I close her eyes. Her specimen tag is still on her wrist, counting down nothing.")])]), hide)
    add(obj('v6_journal', 'Journal', 'A journal by her hand.', (410, 600, 140, 90),
            [it('look', [greet, msg("Her journal: \"Their greeting: long, short, long. I come to listen. The Queen turned me away; the Choir's mark was still on me, and I couldn't give it up. I'll try the Core alone.\" The rest is blank.")]),
             it('hand', [greet, msg("I read it through. The greeting: long, short, long. And the Queen turned her away because of the tag.")])]), hide)
    # the valve: from its west and east sides
    vw, ve = K['VALVE_W'], K['VALVE_E']
    nv.append({'id': 'act1_v6_valve', 'name': 'The Heart Valve', 'background_key': 'act1_v6_valve', 'background_file': 'backgrounds/maze/maze_valve_closed.webp',
               'objects': [], 'enter_sound': 'crawl', 'music': 'audio/music_gut.mp3', 'walk_area': {'floor': [[336, 600], [336, 688], [624, 688], [624, 600]]},
               'character': {'x': 480, 'y': 660, 'facing': 'up', 'sprite_set': 'idle'}, 'hints': [{'text': 'The valve opens for stasis fluid, or for the Penitent\'s song.', 'when': []}]})
    NV['act1_v6_valve'] = nv[-1]
    nv.append({'id': 'act1_v6_valve_open', 'name': 'The Heart Valve', 'background_key': 'act1_v6_valve_open', 'background_file': 'backgrounds/maze/maze_valve_open.webp',
               'objects': [], 'enter_sound': 'crawl', 'music': 'audio/music_gut.mp3', 'walk_area': {'floor': [[336, 600], [336, 688], [624, 688], [624, 600]]},
               'character': {'x': 480, 'y': 660, 'facing': 'up', 'sprite_set': 'idle'}, 'hints': [{'text': 'The valve is open: straight through to the court\'s side of the Gut.', 'when': []}]})
    NV['act1_v6_valve_open'] = nv[-1]
    to_valve = lambda: {'type': 'conditional_effect', 'when': [is_('valve_open')], 'then': [setv('act1_v6_valve_open')], 'else': [setv('act1_v6_valve')]}
    add(obj('v6_valve_door_w', 'A fleshy valve', 'A ring of cartilage in the right wall.', (700, 230, 180, 300),
            [it('look', [msg("In the right wall, three closed leaflets of muscle in a ring of cartilage: a heart valve, big enough to crawl through if it opened.")]),
             it('move', [to_valve()])], label='The valve →', nav=True), vid(vw))
    add(obj('v6_valve_door_e', 'A fleshy valve', 'A ring of cartilage in the left wall.', (90, 230, 180, 300),
            [it('look', [msg("In the left wall, the back of the Heart Valve.")]), it('move', [to_valve()])], label='← The valve', nav=True), vid(ve))
    for v_id in ('act1_v6_valve', 'act1_v6_valve_open'):
        add(obj(f'v6_valve_back_{v_id[-4:]}', 'Back', "The way I came.", (150, 660, 300, 60),
                [it('move', [setv(vid(vw))])], label='↓ Back (west side)', nav=True), v_id)
    add(obj('v6_valve', 'The Heart Valve', 'Three leaflets of muscle in a ring of cartilage.', (320, 130, 300, 380),
            [it('look', [msg("The Heart Valve: three pink muscle leaflets clenched in cartilage. The Penitent said stasis fluid, or a song.")]),
             it('use_item', [{'type': 'remove_item', 'item': 'stasis_fluid_vial'}, flag('valve_open'), setv('act1_v6_valve_open'),
                             msg("I pour the stasis fluid over the leaflets. They shiver, slacken and fold open, and stay that way.")], item='stasis_fluid_vial'),
             it('hand', [msg('The leaflets are clenched tight. Pushing does nothing.')]),
             it('talk', [msg("I hum at it. It doesn't care for my singing.")])]), 'act1_v6_valve')
    add(obj('v6_valve_through', 'Through the valve', 'The open valve.', (320, 130, 300, 380),
            [it('look', [msg('The leaflets hang open. Beyond, the Gut\'s other half.')]), it('move', [setv(vid(ve)), msg("I crawl through the open valve.")])],
            label='↑ Through', nav=True), 'act1_v6_valve_open')
    add(obj('v6_valve_back_e', 'Back (east side)', 'Back to the east side.', (500, 660, 300, 60),
            [it('move', [setv(vid(ve))])], label='↓ East side', nav=True), 'act1_v6_valve_open')

    # ── 5. the Audience ─────────────────────────────────────────────────────────────────────────────
    eggs, brood, queen = (vid(c) for c in court)
    add(obj('v6_sacs', 'Egg sacs', 'Glowing amber egg sacs.', (40, 130, 260, 420),
            [it('look', [msg("Hundreds of egg sacs glow amber in the walls. The ones by the north wall are blackened. Burned.")]),
             it('hand', [msg("Warm. Something inside turns toward my hand.")])]), eggs)
    add(obj('v6_guard', 'The royal guard', 'A Warden twice the size of the others, coiled around the brood.', (320, 320, 320, 140),
            [it('look', [msg("A Warden twice the size of the rest, coiled round a basket of young. Nobody passes without the colony's greeting.")]),
             it('talk', [{'type': 'show_dialogue', 'prompt': "The guard lowers its head toward me, slits wide. Waiting for something.",
                          'choices': [{'label': 'Breathe long, short, long', 'when': [is_('vesk_greeting_known')],
                                       'then': [flag('guard_greeted'), {'type': 'play_sound', 'sound': 'breath_long'}, msg("Long. Short. Long. I come to listen. The guard lowers its head to the floor and uncoils from the way north."), {'type': 'add_score', 'points': 2, 'id': 'v6_guard'}]},
                                      {'label': 'Say hello', 'then': [msg("My voice means nothing to it. It hisses. I need their greeting; someone in the Gut must know it.")]},
                                      {'label': 'Back away', 'then': [msg("I back away slowly. It watches me all the way.")]}]}], when=[not_('guard_greeted')]),
             it('talk', [msg("It lowers its head as I pass.")]),
             it('hand', [msg("I reach toward it. It rises, and keeps rising. I put my hand down.")])]), brood)
    north_brood = NO[f"nav_v6_{court[1][0]}_{court[1][1]}_north"]
    north_brood['interactions'] = [it('look', [msg("The way north, deeper, to the Queen.")]),
                                   it('move', [msg('The guard\'s coils close across the way. Not without the greeting.')], when=[not_('guard_greeted')]),
                                   it('move', [setv(queen), msg("I go down into the Queen's chamber, feeling very small.")])]
    s['puzzle_widgets'].append({'id': 'v6_queen_audience', 'widget_type': 'rhythm', 'presentation': 'overlay',
                                'config': {'title': 'She Who Breathes For Us', 'prompt': 'She breathes a phrase. Answer it: hold for a long breath, tap for a short one (mouse or Space), in time.',
                                           'phrases': ['LSL', 'SLSS', 'LSSLS'], 'extra_phrases': [{'when': [is_('keth_path', 'enemy')], 'pattern': 'LLSSLS'}],
                                           'beat_ms': 650, 'long_ms': 300, 'max_errors': 3, 'slow_after': 3, 'slow_factor': 1.5,
                                           'hint_when': [is_('keth_path', 'ally')], 'long_sound': 'breath_long', 'short_sound': 'breath_short'},
                                'on_solve': [flag('queen_spoken'), {'type': 'add_score', 'points': 5, 'id': 'v6_queen_spoken'},
                                             msg("She's quiet. She heard me. Then the brood rustle, and the air fills with my smell, and under it something Choir.")],
                                'on_fail': [setv(brood), msg("The brood hiss and the guard shoulders me back up into the brood chamber. Nothing is lost. Go down and try again.")]})
    mark = {'type': 'show_dialogue', 'prompt': 'She smells the Choir on me: the tag, still counting down. "What are you to them?" breathes through the chamber.',
            'choices': [
                {'label': '"Let them take it." (offer your wrist)', 'when': [{'type': 'has_item', 'item': 'specimen_tag'}],
                 'then': [{'type': 'transform_item', 'item': 'specimen_tag', 'into': 'hollowed_tag'}, flag('tag_hollowed'), {'type': 'add_score', 'points': 3, 'id': 'v6_tag'},
                          msg("The brood swarm up my arm and eat the signal out of the tag. The countdown stops; the Choir have lost my trail. She knows that mark well.")]},
                {'label': '"Let them take it." (show her where it was)', 'when': [{'type': 'not_has_item', 'item': 'specimen_tag'}],
                 'then': [flag('tag_hollowed'), {'type': 'add_score', 'points': 3, 'id': 'v6_tag'}, msg("The brood strip the last Choir scent from where the tag was clipped. The chamber stops smelling of Choir.")]},
                {'label': '"It\'s nothing. Ignore it."', 'then': [msg("She knows a lie by my breath. The brood hiss. She asks again.")]},
                {'label': 'Attack her', 'then': [msg("I go for her. She is a queen in her own court."), over('Unwise', "Attacking the Queen in her own court was the Audience's one fatal answer. Every other wrong turn only sends you back a step.")]}]}
    vow = {'type': 'show_dialogue', 'prompt': '"They choke us from below and burn us from above, and both come from the Choir\'s heart. Will you stop it?"',
           'choices': [
               {'label': 'Swear it', 'then': [flag('vesk_allied'), flag('vesk_vow', 'swore'), {'type': 'add_item', 'item': 'lung_sac'}, {'type': 'add_item', 'item': 'call_stone'},
                                               {'type': 'add_item', 'item': 'queen_egg'}, {'type': 'meter_set', 'meter': 'lungsac', 'value': 'max'}, {'type': 'meter_set', 'meter': 'callstone', 'value': 'max'},
                                               {'type': 'add_score', 'points': 5, 'id': 'v6_vow'}, {'type': 'play_sound', 'sound': 'queen'},
                                               msg('I swear it. She gives me a lung-sac to carry air, a call-stone to make her people knock on the walls, and an egg "for wherever you go". Behind her, the border into the Purge Core unclenches.')]},
               {'label': 'Bargain: "Only if you get me out."', 'then': [flag('vesk_allied'), flag('vesk_vow', 'bargain'), {'type': 'add_item', 'item': 'lung_sac'},
                                                                         {'type': 'meter_set', 'meter': 'lungsac', 'value': 'max'}, {'type': 'add_score', 'points': 3, 'id': 'v6_vow'},
                                                                         msg('"A trade, then." A lung-sac, nothing else. Behind her, the border into the Purge Core unclenches.')]},
               {'label': 'Refuse', 'then': [setv(eggs), msg("I won't promise. The guard escorts me back to the egg sacs. \"Come back when you are ready,\" breathes after me. \"I will wait.\"")]}]}
    add(obj('v6_queen', 'She Who Breathes For Us', 'The Queen: vast and pale, fed by her brood.', (250, 180, 500, 350),
            [it('look', [msg("The Queen fills the chamber, vast and pale, amber slits glowing, brood crawling over her. For three hundred cycles she has watched the Choir burn her children.")]),
             it('talk', [{'type': 'open_widget', 'widget': 'v6_queen_audience'}], when=[not_('queen_spoken')]),
             it('talk', [mark], when=[is_('queen_spoken'), not_('tag_hollowed')]),
             it('talk', [vow], when=[is_('tag_hollowed'), not_('vesk_allied')]),
             it('talk', [msg('"Go, kin. Stop the heart." The wall behind her stands open.')], when=[is_('vesk_allied'), is_('vesk_vow', 'swore')]),
             it('talk', [msg('"Go, trader. We have our bargain." The wall behind her stands open.')]),
             it('hand', [msg("Her side is warm and vast. She breathes, and lifts me off my feet and sets me down.")]),
             it('use_item', [msg("She smells it and lets it go. She wants me, not my things.")], item='nutrient_paste_tube')],
            walk_to={'x': 480, 'y': 630}), queen)
    # the border: the Queen's wall into the Purge Core
    core_entry = lambda view, text, at=None: [setv(view, at=at), flag('in_core'), flag('in_thin_air'), {'type': 'meter_set', 'meter': 'breath', 'value': 'max'},
                                              {'type': 'conditional_effect', 'when': [is_('vesk_vow', 'swore')], 'then': [{'type': 'meter_set', 'meter': 'callstone', 'value': 'max'}]},
                                              {'type': 'pursuer_reset', 'pursuer': 'v6_curator'}, msg(text), ckpt('core', 'where you entered the Purge Core')]
    border = NO[f"nav_v6_{N3[0]}_{N3[1]}_north"]
    border['name'] = 'The border'
    border['visual']['label'] = '↑ The border'
    border['interactions'] = [
        it('look', [msg("Behind the Queen, clenched muscle and heat beyond: the border into the Purge Core.")], when=[not_('vesk_allied')]),
        it('look', [msg("The border stands open, a ring of relaxed muscle. Heat breathes through from the Core.")]),
        it('move', [msg('The wall won\'t open for a stranger.')], when=[not_('vesk_allied')]),
        it('move', [{'type': 'conditional_effect', 'when': [is_('keth_path', 'ally')], 'then': [{'type': 'add_item', 'item': 'claw_ring'},
                     msg('At the border the Keth-Vari catches up, bends one of its own claws into a ring and presses it onto my finger.'),
                     tele('I stay with the wall-mothers. We will fight them from in here. Go.')]}]
                    + core_entry(vid(CORE_IN), "The Queen's guard walks me to the border. No Vesk goes further. The heat hits like a hand. Now it's me, my breath, and her gifts.")),
        it('hand', [msg("Warm muscle, and heat on the far side.")])]
    # the drop-hole off the brood chamber, after the alliance
    nv.append({'id': 'act1_v6_drop_hole', 'name': 'The Drop-Hole', 'background_key': 'act1_v6_drop_hole', 'background_file': 'backgrounds/maze/maze_shaft.webp',
               'objects': [], 'enter_sound': 'crawl', 'music': 'audio/music_court.mp3', 'walk_area': {'floor': [[150, 640], [300, 640], [300, 700], [150, 700]]},
               'character': {'x': 220, 'y': 680, 'facing': 'right', 'sprite_set': 'idle'}, 'on_enter': list(REFILL),
               'hints': [{'text': 'A long drop into the Purge Core. The rope knuckle on the wall would hold a line.', 'when': []}]})
    NV['act1_v6_drop_hole'] = nv[-1]
    add(obj('v6_to_drop', 'The drop-hole', 'A hole the colony has opened in the floor.', (560, 470, 260, 160),
            [it('look', [msg("A hole ringed with chewed flesh, opened for me: a way down into the Purge Core, about halfway through.")], when=[is_('vesk_allied')]),
             it('look', [msg("A wide hole ringed with chewed flesh, guarded by the young. Not for strangers.")]),
             it('move', [setv('act1_v6_drop_hole'), msg("I climb down to the lip of the drop-hole.")], when=[is_('vesk_allied')]),
             it('move', [msg('The young in the basket hiss. Not for strangers.')])], label='↓ The drop-hole', nav=True), brood)
    add(obj('v6_drop_back', 'Back up', 'Back to the brood chamber.', (0, 560, 120, 160), [it('move', [setv(brood)])], label='← Back up', nav=True), 'act1_v6_drop_hole')
    add(obj('v6_drop', 'The hole', 'A long drop into the Core.', (300, 500, 330, 140),
            [it('look', [msg("A long way down to heat and orange seams. Too far to drop. The bone knuckle on the right wall would hold a line.")]),
             it('use_item', [{'type': 'remove_item', 'item': 'grappling_line'}] + core_entry(vid(K['SHAFT_TO']), "I tie the line to the bone knuckle and climb down into the heat, dropping the last few feet. The line stays, swinging."),
                item='grappling_line'),
             it('move', [msg("I lower myself over the edge and let go."), over('A long way down', "The drop-hole is a long fall. LOOK down first: the bone knuckle on the wall would hold your grappling line.")]),
             it('hand', [msg('Warm, chewed edges. A long way down.')])]), 'act1_v6_drop_hole')

    # ── 6. the Purge Core: the Cache, the seam, the office grate, the race, the Purge Heart ──────────
    vault = vid(tuple(G['rooms']['cache'][1]))
    add(obj('v6_multitool', 'Choir multitool', 'A long bone-handled tool on a pedestal.', (440, 300, 120, 200),
            [it('look', [msg("A Choir tool: a long bone-handled rod with folding prongs. Long and strong. It would jam a fan.")]),
             it('hand', [{'type': 'add_item', 'item': 'choir_multitool'}, {'type': 'hide_object', 'object': 'v6_multitool'}, {'type': 'add_score', 'points': 2, 'id': 'v6_multitool'},
                         msg("I lift the multitool. Heavy and warm, made for hands three times mine.")])]), vault)
    add(obj('v6_trophies', 'Trophies', 'Shelves of trophies from harvested worlds.', (20, 60, 260, 600),
            [it('look', [msg("Trophies of eaten worlds: masks, shells, a skull with too many eye sockets. On the right, a Vesk carving of a Vesk, from a world that's gone.")])]), vault)
    seam = vid(tuple(G['rooms']['seam'][0]))
    add(obj('v6_earth_crack', 'The crack', 'A crack in the hull, and through it, stars.', (400, 130, 180, 330),
            [it('look', [msg("Through a crack in the hull: cold air, stars, and the blue edge of Earth. Closer than I thought."), {'type': 'add_score', 'points': 2, 'id': 'v6_seam'}]),
             it('hand', [msg("Cold enough to burn. I breathe it in. Best air I've had in my life.")])]), seam)
    office = vid(tuple(G['rooms']['grate'][0]))
    add(obj('v6_office', 'The Curator\'s office', 'Through the grate, the Curator\'s office.', (260, 60, 450, 580),
            [it('look', [msg("Far below, the Curator plots the next purge on a map of the Core, the Purge Heart marked far north-west. It hums as it works, a low wandering note. I'll know that hum again."),
                         flag('curator_hum_known'), {'type': 'play_sound', 'sound': 'curator_hum'}, {'type': 'add_score', 'points': 2, 'id': 'v6_office'}]),
             it('talk', [{'type': 'conditional_effect', 'when': [is_('penitent_message')], 'then': [msg('"The Penitent still sings," I whisper. Far below, the Curator goes still, then works on, slower.'), flag('penitent_message_given'), {'type': 'add_score', 'points': 2, 'id': 'v6_penitent_msg'}],
                          'else': [msg("I keep very quiet.")]}])]), office)
    # the race: entering a Core screen close to the Heart for the first time turns the Curator toward the controls
    for c, d in K['TO_HEART'].items():
        if 0 < d <= 5 and vid(c) in NV:
            v = NV[vid(c)]
            v.setdefault('on_enter', []).append({'type': 'conditional_effect', 'when': [not_('heart_race'), not_('purge_stopped')], 'then': [
                flag('heart_race'), {'type': 'meter_set', 'meter': 'race', 'amount': d + 2}, {'type': 'play_sound', 'sound': 'curator_hum'},
                msg(f'The hum behind the walls stops, then starts again, moving fast, away from you. The Curator knows where you are going. It is heading for the Purge Heart\'s controls to fire a purge that will clear the whole Core. Every seam brightens. It needs {d + 2} of your moves. The Heart is {d} away.'),
                ckpt('heart', 'the race to the Purge Heart')]})
    # the Purge Heart (the fan room)
    fv = V['act1_vent_fan_room']
    fv['background_file'] = 'backgrounds/maze/maze_purge_heart.webp'
    fv['name'] = 'The Purge Heart'
    fv['music'] = 'audio/music_core.mp3'
    fv['map_xy'] = [EXIT[0], 14 - EXIT[1]]
    O['vent_fan']['name'] = 'The Purge Heart'
    O['vent_fan']['position'] = {'x': 300, 'y': 70}
    O['vent_fan']['size'] = {'width': 360, 'height': 500}
    O['fan_mechanism']['position'] = {'x': 830, 'y': 220}
    O['fan_mechanism']['size'] = {'width': 120, 'height': 200}
    O['fan_mechanism']['walk_to'] = {'x': 561, 'y': 619, 'facing': 'right'}   # the duct floor's right edge, facing the drive
    for x in O['vent_fan']['interactions']:
        if x['verb'] == 'look' and x['when'] and x['when'][0].get('state') == 'spinning':
            x['then'] = [msg("The Purge Heart: a duct-sized fan, five blades spinning, Choir gas canisters strapped to its hub. It drives the purges and blows the gas. Its drive is on the right wall, where muscle meets axle.")]
        if x['verb'] == 'move':
            for e in x['then']:
                if e.get('type') == 'set_view': e['view'] = 'act1_vent_exit'
    for x in O['fan_mechanism']['interactions']:
        if x['verb'] == 'use_item' and x.get('item') == 'surgical_probe':
            x['then'] = [e for e in x['then'] if e.get('type') != 'message' and e.get('flag') != 'purge_stopped' and e.get('sound') != 'bellows_stop'] + [flag('purge_stopped'), {'type': 'play_sound', 'sound': 'bellows_stop'},
                         msg("I ram the scalpel in where muscle meets axle. The Heart chokes and stops, the seams go dark, the gas "
                             "thins. Far behind me, the ducts fill with breathing: the colony, crossing the border for the first "
                             "time.")]
    O['fan_mechanism']['interactions'] = [x for x in O['fan_mechanism']['interactions'] if x.get('item') != 'choir_multitool']
    O['fan_mechanism']['interactions'].insert(0, it('use_item', [{'type': 'remove_item', 'item': 'choir_multitool'}, {'type': 'set_state', 'object': 'vent_fan', 'state': 'jammed'},
                                                                 flag('fan_jammed'), flag('purge_stopped'), {'type': 'add_score', 'points': 5, 'id': 'fan_jammed'}, {'type': 'play_sound', 'sound': 'bellows_stop'},
                                                                 msg("I jam the multitool into the drive and open its prongs. The Heart chokes and stops, the seams go "
                                                                     "dark, the gas thins. Far behind me, the ducts fill with breathing: the colony, crossing the border.")],
                                                    when=[{'type': 'has_item', 'item': 'choir_multitool'}, {'type': 'object_state', 'object': 'vent_fan', 'state': 'spinning'}], item='choir_multitool'))
    back_nav = O['nav_act1_vent_fan_to_act1_vent_gas_chamber']
    back_nav['name'] = 'Back (west)'
    back_nav['interactions'] = [it('look', [msg("The duct back the way I came.")]), it('move', [setv(vid(step(EXIT, 'W')))])]
    # out of the vents: the hatch into the Airlock Bay ends the zone system
    for x in O['exit_hatch']['interactions']:
        if x['verb'] == 'move':
            x['then'] = [e for e in x['then'] if e.get('type') != 'clear_checkpoint' and e.get('flag') not in ('in_thin_air', 'in_core')] + [{'type': 'clear_checkpoint'}, flag('in_thin_air', ''), flag('in_core', '')]
    # the collapsed section's way back
    coll = tuple(G['rooms']['collapsed'][0])
    V['act1_vent_collapsed']['map_xy'] = [coll[0], 14 - coll[1]]
    O['collapse_scratches']['walk_to'] = {'x': 429, 'y': 627, 'facing': 'left'}   # the floor's left edge, facing the wall
    cn = O['nav_act1_vent_collapsed_to_act1_vent_junction']
    for x in cn['interactions']:
        for e in x.get('then', []):
            if e.get('type') == 'set_view': e['view'] = vid(step(coll, 'S')); e.pop('at', None)

    # ── 7. the Keth-Vari and the cat in the Core ─────────────────────────────────────────────────────
    s['events'].append({'id': 'v6_keth_shriek', 'one_shot': True,
                        'trigger': {'type': 'all_of', 'conditions': [is_('keth_path', 'ally'), {'type': 'pursuer_near', 'pursuer': 'v6_curator', 'threshold': 1}]},
                        'effects': [{'type': 'pursuer_divert', 'pursuer': 'v6_curator', 'amount': 5},
                                    msg("Far down the Core, a shriek, furious and deliberate. The hum behind the walls swings toward it. The Keth-Vari has bought me some room.")]})
    s['events'].append({'id': 'v6_keth_betrayal', 'one_shot': True,
                        'trigger': {'type': 'all_of', 'conditions': [is_('keth_path', 'enemy'), is_('in_core'),
                                                                     {'type': 'any_of', 'conditions': [{'type': 'view_is', 'view': vid(c)} for c in sorted(K['GRATES'])]}]},
                        'effects': [{'type': 'pursuer_divert', 'pursuer': 'v6_curator', 'amount': -3},
                                    msg("A shriek from the duct behind me, right by the grate: the Keth-Vari, calling the Curator to me. The hum turns my way.")]})
    for c in sorted(K['BREATH_CORE']):
        add(obj(f'v6_cat_{c[0]}_{c[1]}', 'The black cat', 'The black cat from upstairs, sitting by the vent.', (560, 600, 70, 60),
                [it('look', [msg("The black cat from upstairs, sitting by the vent like it owns it. As the throat opens, it strolls through. Of course.")]),
                 it('hand', [msg("It allows one scratch behind the ears, then stares at the vent. On the in-breath, it's saying. Go when it opens.")])],
                visible=False), vid(c))
    s['events'].append({'id': 'v6_cat_core', 'one_shot': True, 'trigger': {'type': 'all_of', 'conditions': [is_('in_core'), is_('cat_petted')]},
                        'effects': [{'type': 'show_object', 'object': f'v6_cat_{c[0]}_{c[1]}'} for c in sorted(K['BREATH_CORE'])]})

    # ── 8. the alliance changes the Gut ──────────────────────────────────────────────────────────────
    s['events'].append({'id': 'v6_allied', 'one_shot': True, 'trigger': is_('vesk_allied'),
                        'effects': [msg("All across the Gut, the colony breathes in at once. The Wardens stop hunting, the membranes stay open, and new ducts appear on my map in four-fingered scratches.")]})

    # ── 8b. after the alliance: the Mimic's dead end, Wardens as guides, the cat, Vera's fate ──────────
    mim = vid(K['MIMIC'])
    add(obj('v6_mimic_skin', 'Shed skin', 'A shed skin, and a Warden standing over it.', (330, 470, 300, 140),
            [it('look', [msg("A torn shed skin, and a Warden over it. The Queen's guard dealt with the Mimic. The Warden lowers its head to me.")]),
             it('talk', [msg("\"Outrider, respond,\" I say, just to hear it. The Warden's slits flare. Nobody answers.")])], visible=False), mim)
    s['events'].append({'id': 'v6_mimic_gone', 'one_shot': True, 'trigger': is_('vesk_allied'), 'effects': [{'type': 'show_object', 'object': 'v6_mimic_skin'}]})
    NV[mim].setdefault('on_enter', []).append({'type': 'conditional_effect', 'when': [is_('vesk_allied')], 'then': list(REFILL)})
    # allied Wardens wait at the next turn toward the border: a hint in every Gut duct
    import collections
    gut = [c for c in CELLS if 3 <= c[1] <= 10]
    dist = {N3: 0}
    q = collections.deque([N3])
    while q:
        c = q.popleft()
        for d, n in links(c):
            if n in gut and n not in dist and n != K['MIMIC']:
                dist[n] = dist[c] + 1
                q.append(n)
    WORD = {'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west'}
    SCREEN = {'N': 'straight ahead', 'W': 'to your left', 'E': 'to your right', 'S': 'back the way you came'}
    for c, dd in dist.items():
        v = NV.get(vid(c))
        if not v or dd == 0:
            continue
        way = min((d for d, n in links(c) if n in dist), key=lambda d: dist[step(c, d)])
        v.setdefault('hints', []).append({'text': f'A Warden waits {SCREEN[way]} ({WORD[way]}), head low, and turns to lead you toward the border.', 'when': [is_('vesk_allied')]})
    # the cat, if you petted it, sits on a far rib in the Warren
    add(obj('v6_warren_cat', 'The black cat', 'A small black shape on a far rib.', (880, 300, 50, 50),
            [it('look', [msg("On a far rib, the cat from upstairs licks a paw. The Vesk find its breathing strange and leave it be.")])],
            visible=False, look_range=False), vid(warren[0]))   # on a far rib: seen from the ledge
    s['events'].append({'id': 'v6_warren_cat', 'one_shot': True, 'trigger': {'type': 'all_of', 'conditions': [is_('cat_petted'), {'type': 'view_is', 'view': vid(warren[0])}]},
                        'effects': [{'type': 'show_object', 'object': 'v6_warren_cat'}]})
    # mercy for Vera dims the Warren's lights
    for c in warren:
        NV[vid(c)]['lighting_variants'].insert(0, {'when': [is_('vera_fate', 'mercy'), not_('vesk_allied')],
                                                   'lighting': {'lights': [{'x': 0.5, 'y': 0.4, 'radius': 0.5, 'color': [40, 90, 80], 'pulse_speed': 0.05, 'pulse_amount': 0.1, 'alpha': 0.18}], 'flicker': False}})

    # ── 9. the map: the escapee's, north-up, with layers ─────────────────────────────────────────────
    I = {i['id']: i for i in s['items']}
    m = I['ventilation_map']
    m['description'] = 'The escapee\'s map of the vents, scratched on a metal plate, north at the top. The Gut\'s east half is torn off. Look at it to read it.'
    m['examine'] = [{'verb': 'look', 'when': [], 'then': [
        {'type': 'show_closeup', 'image': 'closeups/vent_map_v6.webp', 'layers': [
            {'image': 'closeups/vent_map_v6_camp.png', 'when': [is_('camp_map_piece')]},
            {'image': 'closeups/vent_map_v6_keth.png', 'when': [is_('keth_marks')]},
            {'image': 'closeups/vent_map_v6_false.png', 'when': [is_('keth_false_marks'), not_('keth_marks')]},
            {'image': 'closeups/vent_map_v6_tunnels.png', 'when': [is_('vesk_allied')]}]},
        msg("North at the top: the Outer Ducts along the bottom, the Gut in the middle (east half torn off), the Purge Core on top. Circles are cold folds, rings breathing ducts, skulls purge ducts, bars grates. Nothing marks where I am.")]}]

    # ── 10. the maze-era rooms' floors: traced from their floor masks (build_floor_masks.py → floors.json; rule 16) ──
    floors = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'floors.json')))
    for v in MAZE_ERA_FLOORS:
        V[v]['walk_area'] = {**{k: x for k, x in V[v].get('walk_area', {}).items() if k not in ('floor', 'blocked')},
                             **floors[v]}
    # their doors' arrival spots follow the floors: tools/arrival-spots.mjs (make.py maze, after this) puts each one where
    # he would stand to use the door back, so a floor change never strands a hand-typed spot off the floor
    def unpin(effects):
        for e in effects or []:
            if e.get('type') == 'set_view':
                e.pop('at', None)
            for k in ('then', 'else'):
                unpin(e.get(k))
    for v in MAZE_ERA_FLOORS:
        for oid in V[v]['objects']:
            for x in O.get(oid, {}).get('interactions', []):
                if x.get('verb') == 'move':
                    unpin(x.get('then'))
    V['act1_vent_gas_chamber']['character'].update(x=491, y=564)   # in the gap beside the dead Vesk, on the floor
    V['act1_airlock_bay']['character'].update(x=336, y=634)        # on the grating in front of the window
    return {}


# the walking rooms this script owns outside the v6 grid (their floors are in floors.json)
MAZE_ERA_FLOORS = ['act1_vent_junction', 'act1_vent_gas_chamber', 'act1_vent_fan_room', 'act1_vent_collapsed',
                   'act1_vent_exit', 'act1_airlock_bay']
