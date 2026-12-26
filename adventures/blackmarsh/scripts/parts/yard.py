"""The yard: Dunleavy at the gate, the camera on its pole, the mirror flash, the drone drop and fishing the sock off the roof.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .cell import *  # noqa: F401,F403  (everything the parts before this one define)

# ── THE YARD ─────────────────────────────────────────────────────────────
add(obj("yard_gate", "Cage Gate", "The cage's gate, and Dunleavy outside it.", 35, 155, 132, 515, [
    I("look", M("The gate. Dunleavy's outside it, leaning on the fence, smoking slow. He's not looking at me. That's the point."), [F("bribed")]),
    I("look", M("The gate, and Dunleavy beyond it, smoking, with one eye on me the way you'd watch a dog you've been told bites.")),
    # every guarded way out works the same: knock (Hand), ask the guard (Talk) or walk up (Move), and the guard asks
    *same_as(I("hand", DLG("\"Done, Mulvaney?\"", [
        walk_back("Done. Take me back in.", TO_EVENING,
                  [ARRIVE("cell", IN_CELL, **DOOR),
                   IF([F("sock_got")], [M("At the gate Dunleavy pats me down like he's dusting a shelf. He doesn't look at my socks. He doesn't look at anything.", sfx="door_slam")],
                                       [M("Dunleavy pats me down and walks me back to the Hole.", sfx="door_slam")]),
                   *BACK_IN]),
        CH("Not yet.", [M("\"Clock's running.\"", speaker="Dunleavy")]),
    ])), "talk", "move"),
    *[I("use_item", M("Not out here, with the camera on us. Mornings, through the slot."), item=x) for x in ("stamp_book", "ruiz_marker")],
    *copy.deepcopy(SAW_THE_CAGE),
], color=NAV, label="Gate (back)"))

# the near misses with the signal (the panel's round 11): what else is shiny, or bright, in his pockets out here
FOIL_IN_THE_SUN = "A crumpled square of butter foil. It winks at the sun and the sun ignores it. I need something flat and polished."
add(obj("yard_camera", "Camera", "A security camera on a pole.", 555, 117, 69, 342, [
    I("look", M("Right now it's pointed straight at me. Whatever I do next, I don't do it now."), [WATCHING]),
    I("look", [M("A camera on a pole. It swings toward me, holds, then swings away to the wall, then back, all day long. I'd hate to be on the wrong end of it when I'm doing something interesting."), SF("camera_seen")], [NF("camera_seen")]),
    I("look", M("Toward me, hold, away to the wall. All day.")),
    I("hand", M("It's outside the cage and up a pole. Which is the whole idea.")),
    I("talk", M("\"Morning, camera.\" It whirs. That's either hello or a report.", sfx="camera_servo")),
    I("use_item", M("Flash the camera? That's how you lose a yard. The pines are where the mirror talks."), item="steel_mirror"),
    I("use_item", M(FOIL_IN_THE_SUN), item="butter_foil"),
], color="rgba(220,90,90,0.40)"))

add(obj("treeline", "Treeline", "Pines and marsh beyond the wall.", 202, 183, 586, 126, [
    I("use_item", M(FOIL_IN_THE_SUN), item="butter_foil"),
    I("use_item", M("A penlight against the sun? Birdie answers daylight. I need a mirror."), item="penlight"),
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Somewhere in there, if Preacher's right, Birdie is waiting."), [F("order_sent")]),
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Freedom, a quarter mile off, with a wall in the way.")),
    I("hand", M("It's a quarter mile away and there's a wall in between. I can wave.")),
    I("talk", M("I whistle. A heron takes off. That's not who I meant.")),
    I("use_item", M("Not with Dunleavy watching me like a dog he's been told bites. He's got to be looking somewhere else."), [NF("bribed")], item="steel_mirror"),
    I("use_item", M("Flash at who? Out past the wire, they don't know to look. Not yet. I need to get word out first."), [NF("order_sent")], item="steel_mirror"),
    I("use_item", M("Preacher's answer is still a strip of numbers in my pocket. Read it first, then start flashing things at trees."), [NF("reply_read")], item="steel_mirror"),
    I("use_item", M("Birdie's done his part. No sense lighting up the yard twice."), [F("sock_got")], item="steel_mirror"),
    I("use_item", M("I've signaled. Now the sock's up there on the roof, waiting."), [F("drone_dropped")], item="steel_mirror"),
    I("use_item", M("Something flashed back from the pines. Now I wait."), [F("signal_sent"), NF("drone_dropped")], item="steel_mirror"),
    # one warning, then the death: never flash with the camera watching
    I("use_item", [M("I raise the mirror, and the camera's lens swings round onto me. I drop my hand and scratch my ear like a man with nothing to hide. Wait for it to look at the wall."), SF("cam_warned"),
                    zoom_on((606, 175), 1.6, 0.8), DELAY(2.5, [zoom_on((480, 360), 1, 1.2)])],
      [WATCHING, NF("cam_warned")], item="steel_mirror"),
    # shown (round 21): the flash (his mirror pose), the camera pushed in on as its servo whirs, the red pulse and siren
    I("use_item", CAUGHT(DIE("Lights, Camera, Lockdown", "You flashed a signal mirror straight down the lens of a security camera. Somewhere a monitor lit up like the Fourth of July. The yard closed, and so did the plan. Watch the camera: it looks at you, then it looks away."),
                         STEP_(1.2, CUE("flash"), obj="gus_mirror"),
                         STEP_(1.4, zoom_on((606, 175), 1.6, 0.8), sound="camera_servo"),
                         STEP_(1.6, CUE("red_pulse"), sound="siren_distant", set_="surrender")), [WATCHING], item="steel_mirror"),
    # the signal: the drone flies in from the trees, drops the sock on the roof and leaves
    # the mirror held up for the whole flashing line (panel polish round 1: it came down 3 s in), then the drone: its
    # beats timed from his line's end, not from the click, so the drone never arrives while he is still flashing
    I("use_item", kit.hero_pose("gus_mirror") + [SEQ(
        BEAT_(M("The camera's facing the wall. I catch the sun in the mirror and flick it at the pines. Once. Twice. Three times. Nothing. Then, from the trees: a tiny flash, back."),
              zoom_on((520, 245), 1.7, 1.4), SF("signal_sent"), SCORE("signal", 3), SF("drone_dropped")),
        BEAT_(HIDE("gus_mirror"), dict(STOP_HIDING), after_voice=True, wait=0.2),
        BEAT_(M("A buzz like an angry wasp. A black drone skims the razor wire, hangs over the cage, and lets go of something. Thump: a knotted gray sock lands on the mesh roof.", sfx="drone_buzz",
                position="bottom"),   # polish round 5: the drone hovers at the frame's top edge, over the cage roof, so
              # the camera eases back out to the whole yard for it (pushed in, the drone was cut off at the top and under a
              # top caption); at full width the box at the foot only crosses his boots
              SHOW("drone_flyin"), zoom_on((480, 360), 1, 0.8),
              MOVE_OBJ("yard_crow", [(780, 260), (900, 150), (1010, 80)], 1.1, facing="right"), wait=0.6),   # the drone puts the crow up
        BEAT_(HIDE("drone_flyin"), SHOW("sock_on_roof"), wait=4.2),
        BEAT_(zoom_on((480, 360), 1, 1.4), wait=1.2), in_view=False)], item="steel_mirror"),
], walk_to=AT_PINES))

HOOK_LINE = M("I thread the hook up through the mesh, snag the knot, and work it to the edge. The sock flops through a gap into my hands: two hacksaw blades, a penlight and a folded map, hand-drawn. I stuff it all down my jumpsuit leg.")
# "flops", measured from the take (audio/voice/marks.json): the sock drops through the mesh into his raised hand
_HOOK_CLIP = os.path.splitext(os.path.basename(VOICES.get(HOOK_LINE["text"], "")))[0]
_FLOPS_AT = voicekit.marks(os.path.join(HERE, "../audio/voice"))(_HOOK_CLIP, "flops") if _HOOK_CLIP else None
SOCK_TO_HAND = [(491, 150), (497, 372)]   # through the mesh's gap, down the line, to his raised fist (the thread's foot)
SOCK_FALL = 1.2   # polish round 6: at 0.7 s it read as a jump from the roof to his hand; slow enough to see it come down the line


def hook_the_sock():
    """The line runs from his raised hand up to the sock's knot while he works it (the thread baked into gus_hook.png
    stops short of the roof; the panel's round 16); on "flops" the sock drops through the mesh down the line into his
    hand (polish round 2: it stayed on the roof while he said it flopped into his hands). Polish round 5 ("the line
    vanishes mid-drag and the sock never comes down"): the line stays up until the sock is in his fist, then the sock
    is in his raised hand (gus_hook_sock, build_deeds.py) and he brings it down; the haul is his once the line is said."""
    drop = [MOVE_OBJ("sock_on_roof", SOCK_TO_HAND, SOCK_FALL, hide_at_end=True),
            DELAY(SOCK_FALL, [HIDE("hook_thread"), HIDE("gus_hook"), *kit.hero_pose("gus_hook_sock")])]
    beats = [BEAT_(HOOK_LINE, SF("sock_got"), SCORE("sock", 3)),
             (BEAT_(*drop, at_voice=_FLOPS_AT) if _FLOPS_AT is not None else BEAT_(*drop, after_voice=True, wait=0.1)),
             BEAT_(HIDE("gus_hook_sock"), dict(STOP_HIDING), ADD("hacksaw_blade"), ADD("penlight"), ADD("tunnel_map"),
                   after_voice=True, wait=0.2)]
    return [SHOW("hook_thread")] + kit.hero_pose("gus_hook") + [SEQ(*beats, in_view=False)]

# the fishing line from his fist to the knot (polish round 4: Gemini's rod, two pixels thick and set off from this line,
# is taken off the sheet, build_gus.py unrod): gus_hook.png's fist top is game px (52.5, 34) of a 73 x 181 frame drawn
# at scale 2 from (465, 600), so screen (497, 306); the knot sits at the sock's top. One game pixel wide, the thread's
# own dark, no sag (it is pulled taut).
_THREAD = obj("hook_thread", "Fishing Line", "My line, up through the mesh.", 486, 60, 14, 250, [], visible=False, color=PERSON)
_THREAD["line"] = {"from": [497, 306], "to": [488, 66], "sag": 0, "width": 2, "color": [40, 34, 40], "outline": None}
add(_THREAD)

add(obj("cage_roof", "Mesh Roof", "Chain-link across the top of the cage.", 0, 0, 960, 85, [
    I("look", M("Chain-link across the top of the cage, so nobody climbs out. Or so nothing drops in. Thanks, architects."), [NF("drone_dropped")]),
    I("look", M("Chain-link and pigeons. Birdie's delivery is down my jumpsuit leg."), [F("sock_got")]),
    I("look", M("A gray sock lies on the mesh, knotted at the top and bulging. Just out of reach.")),
    I("hand", M("I jump. I miss. I'm forty.")),
    I("talk", M("\"Down here.\" The roof does not oblige.")),
    I("use_item", hook_the_sock(), [F("drone_dropped"), NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), [F("drone_dropped"), NF("sock_got")], item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), [F("drone_dropped"), NF("sock_got")], item="bent_spork"),
    *[I("use_item", M("Nothing up there but sky and pigeons."), item=x) for x in ("hook_line", "fishing_line")],
    I("use_item", M("I angle it up through the mesh. Sky, pigeon, sky. It's the trees that need talking to."), item="steel_mirror"),
    *copy.deepcopy(SAW_THE_CAGE),
], color="rgba(200,200,200,0.25)", walk_to=UNDER_ROOF))

add(obj("sock_on_roof", "Sock", "A knotted gray sock on the mesh roof.", 465, 77.3, 55, 70, [
    I("look", M("A gray tube sock, knotted and bulging, lying on the mesh. Birdie's delivery.")),
    I("hand", M("I jump. I miss. Forty-year-old knees file a complaint.")),
    I("talk", M("\"Come to Papa.\" It does not.")),
    I("use_item", hook_the_sock(), [NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), item="bent_spork"),
], visible=False, color=ITEMC, walk_to=UNDER_ROOF, sprite=sp("sock_on_roof", 29, 27)))

# far over the treeline, right to left, dipping behind the pines (bottom centre, 960x720); the marsh ending's drone sheet
DRONE_GLIMPSE = [(560, 196), (330, 206), (240, 226)]
add(obj("yard_drone", "Drone", "Something small and black, far over the pines.", 790, 200, 84, 35, [], visible=False, color=PERSON,
        sprite=sp("marsh_drone", 42, 13, 2, 8, pass_through=True)))

def yard_preacher_dlg(prompt):
    return DLG(prompt, speaker="Preacher", choices=[
        CH("Tell me about the camera.", [M("\"That camera's got a lazy eye, son. Spend a minute watching it, you'll see.\"")]),
        CH("Where's Birdie?", [M("\"In there. Patient boy. Gets it from his uncle.\"")], [F("order_sent")]),
        CH("How do I get Dunleavy to look away?", [M("\"Every guard in this place wants something, son. Dunleavy wants it worse. And guards talk like we're furniture.\"")], [F("kite_read"), NF("bribed")]),
        CH("Nice day.", [M("\"Every day's a nice day you're still breathing, son.\"", speaker="Preacher")]),
    ])
# 30 units left of where he stood (panel polish round 1: the item strip's tiles sat on his shoulder and arm)
PALM_SPOT = (736, 608, "right")   # his palm flat on the wire against Preacher's (polish round 7, filmed: 732 left two game px between them; round 6: 770)
add(obj("preacher_yard", "Preacher", "An old man in the next cage.", 851, 586.7, 150, 400, [
    I("look", M("Preacher, in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war."), [F("met_preacher")]),
    I("look", M("An old man in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war.")),
    I("hand", M("I put my hand to the fence. He puts his to the other side. Neither of us says anything about it.", sfx="fence_rattle")),
    I("talk", M("\"New man in D-14? Bail your bowl, son. Pipes carry. We'll talk proper.\"", speaker="Preacher"), [NF("met_preacher")]),
    I("talk", [SF("yard_met"), yard_preacher_dlg("\"So that's the face that goes with the voice.\"")], [NF("yard_met")]),
    I("talk", yard_preacher_dlg("\"Son.\"")),
    I("use_item", M("\"Not at me, son. At the trees. And not while that thing's looking.\"", speaker="Preacher"), item="steel_mirror"),
    I("use_item", M("\"That's my own hand. You've got the Good Book. Count.\"", speaker="Preacher"), [F("met_preacher")], item="kite"),
    I("use_item", M("\"Where does any book start, Mulvaney? Count from there.\"", speaker="Preacher"), [F("met_preacher")], item="reply_kite"),
    I("use_item", M("\"Not yet. Hold it up when you're out.\"", speaker="Preacher"), [F("met_preacher")], item="white_king"),
    I("use_item", M("\"Pretty. That's Shoes's, ain't it?\"", speaker="Preacher"), [F("met_preacher")], item="fixed_radio"),
    # the drop's contents: he ordered them, so he answers them (round 17)
    *[I("use_item", M("\"Not in front of that camera. Down your leg, and keep it there.\"", speaker="Preacher"), item=x) for x in ("hacksaw_blade", "penlight", "wrapped_blade")],
    I("use_item", M("\"Birdie drew that from the county records. Left. Always left.\"", speaker="Preacher"), item="tunnel_map"),
    I("use_item", M("\"Those are for a scared man. I'm past scared.\"", speaker="Preacher"), item="stamp_book"),
], color=PERSON, sprite=sp("preacher", 41, 108, 13, 1.5, **mouth("preacher", "Preacher")),
   walk_to=PALM_SPOT))
# Polish round 6 (his reach still lay over Preacher's body, the hand curled, and Preacher's fingers stayed hooked): at
# the corner post, side-on, his flat palm on the wire at the height of Preacher's hands, a hand's width clear of him,
# and Preacher's own palm lifted onto the wire to meet it (build_hands.py preacher_palm), shown in his place for the
# beat (parts/reactions.py: the palm pose's `also` and `instead_of`)
add(obj("preacher_palm", "", "", 851, 586.7, 82, 288, [], visible=False, color=PERSON,
        sprite=sp("preacher_palm", 41, 108, 1, 0, 2.0, pass_through=True)))

add(obj("yard_drain", "Drain Grate", "A small iron drain in the cage floor.", 440, 606, 87, 52, [
    I("look", M("A drain. Four-inch holes. Don't think it. I'm not that thin, and neither is anyone.")),
    I("hand", M("Welded shut. And full of cigarette butts.")),
    I("talk", M("\"Anybody down there?\" A rat's echo says no.")),
]))

add(obj("dandelion", "Dandelion", "A dandelion in a crack.", 255, 480, 62, 85, [
    I("look", M("A dandelion, growing out of a crack in the concrete. Doing time like the rest of us, and blooming anyway.")),
    I("hand", M("I leave it be. It's the only other thing up here that grew where it wasn't supposed to.")),
    I("talk", M("\"Keep going, kid.\"", speaker="Gus")),
], color="rgba(240,220,60,0.45)"))

BALL_SPOT = take_spot("crouch_down", (789, 533), "right")   # the hands on top of the flat ball (its top at y 531)
BALL_BACK = (BALL_SPOT[0] - 70, BALL_SPOT[1], "right")      # a step back to its left: beside the ball, not in front
# the flat ball (round 27: "flat as a pancake", and the painting's ball was round and full; round 26's bounce lifted it
# off the floor): build_reactions.py ball_bounce, the painted ball squashed to a flat dome on its own floor line, frame 0
# as it lies (always shown, over yard_ball_floor, the yard with the round one taken out), frames 1-4 and 5-8 a push
# each, flattening and sagging back, never off the floor. Drawn by depth, behind his crouch: his hands rest on top of it.
add(obj("yard_ball", "", "", 787, 581.3, 76, 68, [],
        sprite=sp("yard_ball", 38, 34, 9, 8, pass_through=True, filter="none", sequence=[0])))
add(obj("yard_ball_floor", "", "", 787, 581.3, 76, 68, [],
        sprite=sp("yard_ball_floor", 38, 34, pass_through=True, filter="none")))
BALL_PUSH, BALL_PUSH2 = [1, 2, 3, 4], [5, 6, 7, 8]
add(obj("basketball", "Basketball", "A deflated basketball.", 760, 500, 58, 76, [
    I("look", M("A basketball, flat as a pancake. There's no hoop. There's never been a hoop. Somebody's idea of a joke, or of rehabilitation.")),
    # shown (the independent panel's round 25: told over him standing still): his hands down on the ball, twice
    # (the crouch over it, from where take_spot puts the hands on it), then the line turned to us
    # Round 26: the ball never moved and he stood up in front of it; he steps back beside it (BALL_BACK, left of it)
    # before the line. Round 27: it squashes under each push (frame 1 of the crouch, a pixel lower) and stays flat
    I("hand", {"type": "traverse", "from_here": True, "path": [list(BALL_SPOT[:2])], "sprite_set": "walk", "facing": "right",
               # polish round 3: the line on the pushes ("I dribble it" was said after he stood up)
               "then": [M("I dribble it. It goes \"fwump\" and stays on the floor."), {"type": "play_pose", "facing": "right",
                         "steps": [{"sprite_set": "crouch_down", "seconds": 1.1, "effects": [kit.PLAY_ANIM("yard_ball", BALL_PUSH, 8)], "at_frame": 1},
                                   {"sprite_set": "crouch_down", "seconds": 1.1, "effects": [kit.PLAY_ANIM("yard_ball", BALL_PUSH2, 8)], "at_frame": 1}],
                         "then": [{"type": "traverse", "path": [list(BALL_BACK[:2])], "sprite_set": "walk", "facing": "right",
                                  "then": [dict(FACE_US)]}]}]}),
    I("talk", M("\"Nice dribble,\" I tell it. It does not dribble.")),
], color="rgba(220,120,60,0.40)", walk_to=(int(BALL_SPOT[0]), int(BALL_SPOT[1]), "right")))   # where the crouch puts his hands on it: one walk there (panel polish round 1: a walk to BALL_BACK, then a 70-unit sidestep, the tray's shuffle again); he steps back to BALL_BACK after

# Dunleavy's smoke once he is paid to look away (polish round 6: "smoking slow" with no smoke): a thin wisp of small
# grey puffs rising off the cigarette at his lips (build_props.py draws its ember)
# (in front of him: it rises off the lit end, left of his face, and drifts up past his brow; the cigarette's tip is
# about (72, 352) at his lips. The region is the wisp's whole path, a wedge from the tip widening upward: a drift fades
# out at its region's edges, so a box round the tip alone shows nothing)
DUN_SMOKE = {"kind": "drift", "region": [[66, 360], [78, 360], [122, 220], [22, 220]], "count": 8, "angle": -100, "spread": 12,
             "speed": 16, "sway": 5, "period": [3, 5], "size": [4, 6], "grow": 2.2, "opacity": 0.75, "shape": "puff",
             "layer": "front", "color": [214, 214, 218], "when": [F("bribed")]}
V["yard"] = view("yard", "Yard Cage", None, AT_PINES[:2],
    ["dunleavy_smoke", "camera_head", "cage_roof", "yard_gate", "treeline", "yard_camera", "preacher_yard", "preacher_palm", "yard_drain",
     "dandelion", "basketball", "yard_ball_floor", "yard_ball", "sock_on_roof", "hook_thread", "gus_mirror", "gus_hook", "gus_hook_sock", "drone_flyin", "yard_drone"],
    on_enter=[IF([F("bribed"), F("order_sent"), NF("sock_got")], [SOUND("padlock_snap"), DELAY(0.6, [SOUND("lighter")]), DELAY(1.6, [M("\"Twenty minutes. I smoke slow.\"", speaker="Dunleavy")])],
                 [M("Dunleavy locks the gate behind me and leans on the fence outside, watching.")]),
              # the first visit, about 20 s in: Birdie's drone crosses far over the treeline (foreshadowing the drop)
              # (a plain delay, not a chained one: it only ever shows and moves the drone, and only if he's still out here;
              # the flag is read nowhere else, so the proof folds it: a first-time line)
              IF([NF("drone_glimpsed")], [SF("drone_glimpsed"), DELAY(20, [IF([INV("yard")], [
                  SHOW("yard_drone"), MOVE_OBJ("yard_drone", DRONE_GLIMPSE, 6.5, facing="left", hide_at_end=True, fade_out=0.8),
                  M("A buzz past the wire, like a wasp the size of a dinner plate. Gone behind the pines before the tower turns.", sfx="drone_buzz"),
                  M("\"Hear that? Patient boy.\"", speaker="Preacher")])])])],
    particles=[DUN_SMOKE],
    hints=[
    H("Fresh air. Preacher's in the next cage; talk to him. And watch that camera."),
    H("No one outside knows to look for you yet. Get word to Preacher first.", [NF("order_sent")], nudge="Your signal has no one to see it yet."),
    H("Dunleavy has to look away. In the showers you'll learn what he needs.", [F("order_sent"), NF("bribed"), NF("knows_debt")], "Dunleavy's money trouble is no secret in the showers. The tiles carry every word."),
    H("Dunleavy owes three hundred. On a yard-day morning he comes to your door window himself: pay him with Shoes's stamps, or Ruiz's marker.", [F("order_sent"), NF("bribed"), F("knows_debt")], nudge="You know his price. Mornings, he's at your door."),
    H("You need a mirror for the signal. There's a loose one in the showers.", [F("bribed"), NHAS("steel_mirror"), NF("drone_dropped"), NF("mirror_taken")], nudge="The pines are waiting for a flash. You need something shiny."),
    H("Your mirror's behind the toilet in your cell. Bring it next yard day.", [F("bribed"), NHAS("steel_mirror"), NF("drone_dropped"), F("mirror_stashed")], nudge="Your signal lamp is back in the cell, hidden."),
    H("Preacher's reply is still in numbers. Read it at the Bible first.", [F("order_sent"), NF("reply_read")], nudge="That strip of numbers is still unread."),
    H("Watch the camera. When it turns to the wall (listen for its motor), use the mirror on the treeline.", [F("bribed"), HAS("steel_mirror"), NF("drone_dropped")],
      "A man with a mirror only flashes while somebody's looking the other way. Including machines."),
    H("The sock's on the roof. Tie the bent spork to the fishing line for a hook, then use it on the sock.", [F("drone_dropped"), NF("sock_got")],
      "It's out of reach. Your line goes under doors; could it go up through mesh, with something to grab?"),
])
# the lines stay at the foot of the yard (polish round 2: lifted over Gus by subtitle_avoid, the top band and
# Preacher's portrait covered the camera head on its pole, the thing a player must watch here)
V["yard"]["subtitle_position"] = "bottom"
