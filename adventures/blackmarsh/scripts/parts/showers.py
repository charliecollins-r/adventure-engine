"""The showers: the stall, the mirror on its last screw, the soap and the hair, the two guards' talk about money.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .yard import *  # noqa: F401,F403  (everything the parts before this one define)

# ── THE SHOWERS ──────────────────────────────────────────────────────────
def overhear(first):
    """The guards' talk about Dunleavy's debt, heard through the bars (once)."""
    top = {"position": "top"}   # the talk box stays off the drain and the stall floor (round 16)
    return [M(first, **top),
            M("\"...three hundred, Dunleavy? To RUIZ? You know what Ruiz does to people who are late?\"", speaker="Kroll", **top),
            DELAY(0.1, [M("\"Friday. I'll have it Friday. I'll have it somehow.\"", speaker="Dunleavy", **top)]),
            M("Three hundred dollars by Friday. A tired man who needs money is a man who might look the other way.", **top),
            SF("knows_debt"), SCORE("debt", 2)]

add(obj("shower_bars", "Bars", "The stall's barred door, and the guards outside.", 788, 20, 172, 680, [
    I("look", overhear("Through the bars, Dunleavy and Kroll, too busy with each other to look my way. I keep my head down and my ears open."), [NF("knows_debt")]),
    I("talk", overhear("I keep my mouth shut and my ears open. Through the bars, Dunleavy and Kroll aren't looking my way."), [NF("knows_debt")]),
    I("look", M("\"You look rested, Dunleavy. Pay somebody off?\"", speaker="Kroll"), [F("bribed")]),
    I("look", M("Dunleavy, staring at his phone like it owes him money. Kroll, staring at me like I do.")),
    *same_as(I("hand", DLG("\"Done, Mulvaney? Or are you growing gills?\"", [
        walk_back("Done. Take me back.", TO_EVENING,
                  [ARRIVE("cell", IN_CELL, **DOOR), M("Cuffs through the bars, the walk back down the tier, and the door bangs shut behind me.", sfx="door_slam"), *BACK_IN]),
        CH("Not yet.", [M("\"Two minutes. Wash, don't talk.\"", speaker="Kroll")]),
    ])), "talk", "move"),
    *[I("use_item", M("With Kroll standing right beside him? Not a chance."), item=x) for x in ("stamp_book", "ruiz_marker")],
    # the fold's own words at each edge (the panel's round 12: one sentence answered eight objects); here, not with Kroll watching
    I("use_item", M("Bend cutlery against the bars, with Kroll on the other side of them? I'll find an edge he can't see."), item="spork"),
    *[I("use_item", M("Kroll's on the other side of these, swinging his baton. Not here. Not ever here."), item=x) for x in ("hacksaw_blade", "wrapped_blade")],
], color=NAV, label="Bars (back)"))

add(obj("shower_head", "Shower", "A push-button shower head.", 430, 80, 100, 300, [
    I("look", M("A push-button shower: thirty seconds of water per push, either boiling or freezing, never anything in between. Steam rolls off the tiles.")),
    I("hand", M("I push the button. Thirty seconds of scalding rain. I'm cleaner than I've been in a week, and twice as pink.")),
    I("talk", M("I sing in the shower. \"Jailhouse Rock.\" Kroll bangs the bars. Critics.")),
]))

# squatting beside the drain, his fingertips on its grate (build_floor.py crouch_reach, polish round 5)
DRAIN_SPOT = take_spot("crouch_reach", (483, 626), "right")
add(obj("shower_drain", "Drain", "A round floor drain.", 446, 606, 74, 44, [
    I("use_item", [M("I wedge the scoop under the drain grate and step on the handle. It folds flat with a crack I feel in my teeth: stiff enough to turn a screw."),
                   REM("spork"), ADD("bent_spork")], item="spork"),
    I("look", M("A floor drain, and caught in its grate, a big clump of dark hair from a hundred men's showers. Disgusting. Also exactly the color of mine."), [NF("hair_taken")]),
    I("look", M("A drain. Clean, now. You're welcome, Blackmarsh.")),
    # before Preacher's answer Gus has no plan, so he leaves the shower block's makings where they are (it keeps the
    # start → plan sent proof in reach: no head, dummy or mirror shakedown before there is a reason for them)
    I("hand", M("A clump of a hundred men's hair. I'm not touching that without a very good reason, and I haven't got one. Yet."), [NF("reply_read")]),
    # crouched over the grate, his hands on it as it comes away (the panel's round 24: told over him standing idle)
    # polish round 3: one crouch, then 8 s of the line over him standing; now crouched for the line, then up to us
    # polish round 5: a hands-on-knees crouch with nothing seen; now his fingers down on the grate, then the dripping
    # clump held up at his knees for the line (build_floor.py crouch_reach), halfway up, and turned to us
    I("hand", FLOOR_SAID("I peel the clump of hair out of the grate. It comes away in one horrible piece. I hold my breath and pocket it. Ugh. Ugh. Necessary. Ugh.",
                         "crouch_reach", "right", ADD("hair_clump"), SF("hair_taken")), [NF("hair_taken")]),
    I("hand", M("Once was enough. Once was more than enough.")),
    I("talk", M("I am not talking to a drain. I have standards. They're low, but I have them.")),
], color=ITEMC, walk_to=DRAIN_SPOT))

NO_PLAN_SOAP = M("Shoes leaves a bar in every stall. I don't need soap. I need a plan, and Preacher's working on that.")
def take_soap():
    return [TAKE("take_up", "up", ADD("soap_bar"), HIDE("soap_on_dish"), SF("soap_taken"),   # his back to us: the line after
                 then=[M("I take the soap. Shoes stocks these by the case. One bar won't be missed, and one is all a head needs.")])]

SOAP_SPOT = take_spot("take_up_fist", (595, 330), "up")   # below the dish, his hand on the bar (shared.py TAKE)

add(obj("soap_on_dish", "Soap", "A fresh bar of white soap in the dish.", 595, 340, 30, 30, [
    I("look", M("A fresh bar of soap, white and brick-shaped, the kind Shoes leaves in every stall.")),
    I("hand", NO_PLAN_SOAP, [NF("reply_read")]),
    I("hand", take_soap()),
    I("talk", M("\"Don't drop the... no. Not doing that joke.\"", speaker="Gus")),
], color=ITEMC, sprite=sp("dish_soap", 12, 9), walk_to=SOAP_SPOT))

add(obj("soap_dish", "Soap Dish", "A small steel soap dish.", 567, 315, 56, 40, [
    I("look", M("A steel soap dish, and in it a fresh bar of soap."), [NF("soap_taken")]),
    I("hand", NO_PLAN_SOAP, [NF("soap_taken"), NF("reply_read")]),
    I("hand", take_soap(), [NF("soap_taken")]),
    I("look", M("An empty soap dish. Shoes will fill it again on Thursday.")),
    I("hand", M("Empty. Even the soap got out.")),
    I("talk", M("I've got nothing to say to a dish. It's got nothing to say back. We understand each other.")),
], walk_to=SOAP_SPOT))

# polish round 5: from the floor's front his open hand stopped ~25 game px under the mirror, no spork in it. Now he
# stands at the floor's back edge under it, up on his toes with the folded spork in his fist and then a hop (the Lights
# Out jab's sheet, reach_jab: on his toes the tip reached only the mirror's middle, filmed; the hop puts it at the
# painted screw, about (720, 165)), twice, a quarter turn each; then take_up's open hand catches it mid-mirror
# Polish round 6 (the independent panel: the hop held for two turns floated him 104 px up the tiles): the mirror hangs
# build_backgrounds.py MIRROR_DROP game px lower (MOVES), so from here, up on his toes (reach_up's second frame), the
# spork in his fist meets its screw with his sandals on the floor; no hop
MIRROR_SPOT = (662, 624, "up")
TAKE_MIRROR_AT = 0.5                      # take_mirror's frame 1 (2 fps): the fist down with the mirror in it
MIRROR_SAID = "Polished steel, the size of a paperback, and it throws the light like a signal lamp. Into the jumpsuit it goes."
SILENT_TURNS = (0.7, 0.9, 0.9)            # the reach and the two turns without his line (polish round 12)
def mirror_held(line):
    """How long he holds the mirror up to us: both lines, recorded (else their reading time), rounded to 0.1 s."""
    root = os.path.join(HERE, "..")
    return round(voicekit.say_seconds(line, VOICES, root) + voicekit.say_seconds(MIRROR_SAID, VOICES, root) + 0.4, 1)
def mirror_steps(line, silent=False):
    """The mirror's turns, timed from the marks in `line`'s take (the reach as the line starts, a turn with its
    squeak on "A quarter turn", another on "another", the fist down with the mirror on "drops"), rounded to 0.1 s;
    an unrecorded line keeps the reading pace the marks give the recorded one."""
    clip = os.path.splitext(os.path.basename(VOICES.get(line, "audio/voice/r_shower_mirror_2.mp3")))[0]
    mark = voicekit.marks(os.path.join(HERE, "../audio/voice"))
    turn, again, drops = (mark(clip, w) for w in ("A quarter turn", "another", "drops"))
    t = [round(turn, 1), round(again - turn, 1), round(drops - TAKE_MIRROR_AT - again, 1)]
    if silent:
        t = list(SILENT_TURNS)
    return [{"sprite_set": "reach_up", "seconds": t[0]},
            {"sprite_set": "reach_up", "seconds": t[1], "sound": "mirror_rattle"},
            {"sprite_set": "reach_up", "seconds": t[2], "sound": "mirror_rattle"},
            {"sprite_set": "take_mirror", "seconds": 1.1, "at_frame": 1,
             "effects": [ADD("steel_mirror"), HIDE("shower_mirror"), SHOW("mirror_gone"), SF("mirror_taken"), SCORE("mirror", 2)]}]
MIRROR_DROP_Y = 14 * 720 / 270          # build_backgrounds.py MIRROR_DROP, in 960x720 units
add(obj("shower_mirror", "Loose Mirror", "A small steel mirror hanging by one screw.", 701, round(159 + MIRROR_DROP_Y, 1), 59, 164, [
    I("look", M("A little steel mirror, hanging crooked by its last screw. Somebody got three out with their fingernails. The fourth won the argument.")),
    I("hand", M("One screw holds it. My fingernails won't turn it. I need something flat and stiff.")),
    I("talk", M("\"Mirror, mirror, on the wall...\" It wobbles. That's as far as it gets.", sfx="mirror_rattle")),
    I("use_item", M("The spork's too flimsy straight. If it were folded double, it'd make a decent screwdriver."), item="spork"),
    *[I("use_item", [M("That would turn the screw. But a mirror down my jumpsuit is thirty more days if they find it, and I've got no use for one. Yet."),
                     M("Once Preacher's told me what he has in mind, it'll still be hanging here next shower day.")],
        [NF("reply_read")], item=x) for x in ("bent_spork", "hook_line")],
    # a quarter turn, another, and it drops into his open hand: two reaches up to it, the deed as his hand closes
    # Polish round 7 (the independent panel: the mirror left the wall with his fist still up, never seen in his hand,
    # and "drops into my hand" came once he was back at idle): the line starts with the reach, and the steps are timed
    # from marks in the take (audio/voice/marks.json: the spork into the slot, "A quarter turn" with its squeak,
    # "another", and "drops"), the mirror leaving the wall on the frame his fist comes down with it (take_mirror,
    # build_deeds.py); the next line after the pose, turned to us
    # Polish round 12 (the panel: both lines said with his back to us, his mouth shut): the reach is played silent,
    # the screw's squeaks on the turns, and once the mirror is down he turns to us holding it up at his belt (work_mirror,
    # build_work.py, his drawn mouth) for both lines (MIRROR_HELD)
    *[I("use_item", [{"type": "play_pose", "facing": "up", "steps": mirror_steps(line, silent=True),
                      "then": [M(line), M(MIRROR_SAID), {"type": "play_pose", "facing": "down", "steps": [
                          {"sprite_set": "work_mirror", "seconds": mirror_held(line)}],
                          "then": [{"type": "set_character", "facing": "down"}]}]}], item=x)
      for x, line in (("bent_spork", "The folded spork handle fits the screw slot. A quarter turn, a squeak, another, and the mirror drops into my hand."),
                      ("hook_line", "The spork on the end of my line fits the screw slot. A quarter turn, a squeak, another, and the mirror drops into my hand."))],
], color=ITEMC, walk_to=MIRROR_SPOT))

# the wall it leaves, drawn where it hung by build_backgrounds.py move_down (bottom centre of its box)
add(obj("mirror_gone", "Screw Holes", "Where the mirror used to hang.", 733, round((123 + 14) * 720 / 270, 1), 66, 138, [
    I("look", M("A pale square of tile and four screw holes where the mirror used to hang. Guards watch men in a shower, not walls. I'm counting on it.")),
    I("hand", M("Nothing left to unscrew.")),
    I("talk", M("\"You won't be missed.\" The tiles agree.")),
], visible=False, sprite=sp("mirror_gone", 33, 69, filter="none")))

add(obj("mop_cart", "Mop Bucket", "Shoes's mop bucket on wheels.", 150, 262, 153, 399, [
    I("look", M("Shoes's mop bucket, with a mop that has seen things. The water's gray and has seen things too.")),
    I("hand", M("I give it a push. It squeaks across the tiles and bumps the wall. Kroll looks round. I look innocent. I'm very good at looking innocent; I had a whole trial's practice.", sfx="cart_squeak")),
    I("talk", M("\"Long day?\" The mop drips. Yes.")),
], walk_to=(380, 672, "left")))   # beside the cart, not the floor's front corner

add(obj("shower_fan", "Extractor Fan", "A fan behind bars, high on the wall.", 61, 28, 101, 158, [
    I("look", M("A barred window with an extractor fan, turning slow, sucking steam out into the sky. Even the steam gets out of here before I do.")),
    I("hand", M("Twelve feet up, barred and spinning. No.")),
    I("talk", M("\"Take me with you.\" The fan hums. It's heard that one before.")),
]))

V["showers"] = view("showers", "Shower Block", None, (560, 650),
    ["shower_fan_blades", "shower_drips", "shower_bars", "shower_head", "shower_drain", "soap_dish", "soap_on_dish",
     "shower_mirror", "mirror_gone", "mop_cart", "shower_fan", "shower_dunleavy", "shower_kroll"],
    # the first shower walk, Kroll has a word for him on the way in (the panel's round 11; a first-time line: the
    # proof folds its flag), then the guards' talk
    on_enter=[IF([NF("heard_old_cell")], [SF("heard_old_cell"), M("\"Preacher's old cell, Mulvaney. Four years he scratched at that grille. I watched him do it. I'll watch you.\"", speaker="Kroll")]),
              IF([NF("knows_debt")], [M("Outside the bars, Dunleavy and Kroll are talking in low voices. Something about money.", position="top")])],
    hints=[
    H("Ten minutes alone in a stall, with the guards talking outside. Listen, and look around."),
    H("That mirror has one screw left. Something flat and stiff would turn it: a spork, folded double.", [NF("mirror_taken")],
      "One screw, no screwdriver. What have you got that could be made flat and stiff?"),
    H("Soap and hair: everything a head needs.", [F("mirror_taken"), ANY(NF("hair_taken"), NF("soap_taken"))], nudge="A face needs something pale and something hair-colored."),
    H("Listen in: look at the guards through the bars.", [NF("knows_debt")], "Guards talk like nobody's listening. Somebody is."),
])
