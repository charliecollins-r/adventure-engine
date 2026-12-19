"""Stasis Hold: Where he wakes: the broken pod, the tag, the gap, the grappling line and the cataloguer across it (and its close-up, where the code is read and scratched onto the tag). The Curator stands on the far ledge once, after the sighting.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_stasis_hold ───────────────────────────────────────────────────────────────────────────────────────────
STASIS_HOLD_LIGHTS = {
    "lights": [
        light(0.72, 0.42, 0.45, [40, 200, 120], 0.4, 0.35, 0.45, 0),
        light(0.68, 0.2, 0.25, [60, 220, 140], 0.55, 0.3, 0.3, 1.2),
        light(0.75, 0.65, 0.2, [50, 180, 100], 0.5, 0.25, 0.25, 2.4),
        light(0.58, 0.35, 0.18, [30, 160, 90], 0.65, 0.4, 0.22, 0.8),
        light(0.12, 0.35, 0.2, [200, 150, 50], 0.25, 0.15, 0.18, 3),
        light(0.88, 0.35, 0.18, [180, 140, 40], 0.3, 0.12, 0.15, 1.5),
        light(0.22, 0.8, 0.15, [200, 160, 60], 0.15, 0.1, 0.15, 0.5),
    ],
    "flicker": True,
}

act1_stasis_hold = {
    "id": "act1_stasis_hold",
    "name": "Stasis Hold",
    "objects": [
        "broken_pod",
        "pod_shard",
        "pod_drainage_channel",
        "occupied_pods",
        "platform_gap",
        "gap_grappling_line",
        "cataloguer_robot",
        "specimen_tag_hook",
        "walkway_railing",
        "nav_act1_stasis_hold_to_act1_containment_corridor",
        "alarm_hunter_stasis_hold",
        "stasis_curator",
    ],
    "background_key": "act1_stasis_hold",
    "background_file": "backgrounds/act1_stasis_hold.webp",
    "sprite_filter": "brightness(0.84) saturate(0.85)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF)
    "character": {"x": 159, "y": 687, "facing": "right", "sprite_set": "idle"},
    "hints": [
        H("The archway leads out to the rest of the deck, and holding Tab (or Space) shows me everything I can click.", voice=VO("st_hint_archway"),
          nudge="Somewhere on this ship is a way off it. Everything in here is worth a second look.", nudge_voice=VO("st_nudge_look")),
        H("The tag hanging by my pod has my identification on it, and a Hand on it takes it.", voice=VO("st_hint_tag"), when=[NHAS("specimen_tag")],
          nudge="Something's dangling by my pod. Labelled. Like luggage.", nudge_voice=VO("st_nudge_tag")),
        H("A Hand on my shattered pod gets me a shard of its glass, a rough blade.", voice=VO("st_hint_shard"), when=[NHAS("pod_glass_shard")],
          nudge="My pod's in pieces. Pieces can be useful.", nudge_voice=VO("st_nudge_shard")),
        H("Jumping that gap would kill me, but a hook on a long, strong line could catch the far railing.", voice=VO("st_hint_gap"), when=[
            HAS("pod_glass_shard"),
            NF("gap_crossed"),
        ], nudge="Jumping is out. But that railing over there looks like it could take a lot of weight. What could reach it from here?", nudge_voice=VO("st_nudge_gap")),
        H("A line won't catch and a hook won't hold on their own, so I select one in my items and click the other to tie them together.", voice=VO("st_hint_combine"), when=[NF("gap_crossed"), NHAS("grappling_line"), ANY(HAS("restraint_strap"), HAS("carcass_hook"))],
          nudge="Half a way across is no way across. What goes with what I've got?", nudge_voice=VO("st_nudge_combine")),
        H("My grappling line is ready: I select it in my items and use it on the gap.", voice=VO("st_hint_use_line"), when=[NF("gap_crossed"), HAS("grappling_line")],
          nudge="I made something for exactly this gap.", nudge_voice=VO("st_nudge_use_line")),
        H("My line is rigged across the pit, and a Hand on it climbs me over to the cataloguer.", voice=VO("st_hint_climb"), when=[F("gap_crossed"), NF("on_far_ledge"), NF("lab_code_known")],
          nudge="The line's rigged. Whatever the cataloguer was guarding is waiting.", nudge_voice=VO("st_nudge_climb")),
        H("I'm across, so a close Look at the cataloguer and its specimen jars is next.", voice=VO("st_hint_jars"), when=[F("gap_crossed"), NF("lab_code_known"), F("on_far_ledge")],
          nudge="Up close, those jars have little screens. Screens have words on them.", nudge_voice=VO("st_nudge_jars")),
        H("The amber fluid in the drainage channel will matter later, and the sample jars in the Processing Lab could carry it.", voice=VO("st_hint_fluid"), when=[F("lab_code_known"), F("keth_sleep_water_told"), NHAS("empty_sample_jar"), NF("stasis_fluid_collected")],
          nudge="This room's still leaking amber goo, and I've got nothing to carry it in.", nudge_voice=VO("st_nudge_fluid")),
        H("I use my empty sample jar on the drainage channel to collect some amber stasis fluid.", voice=VO("st_hint_jar"), when=[HAS("empty_sample_jar"), F("keth_sleep_water_told"), NF("stasis_fluid_collected")],
          nudge="An empty jar, and a room that's leaking. Hm.", nudge_voice=VO("st_nudge_jar")),
        # the fluid only once the Keth-Vari has said why (the vial is optional on the first floor: a Heart Valve shortcut in the maze)
        H("I have everything this room can give me (the shard, my tag and the code), so the archway it is.", when=[HAS("pod_glass_shard"), HAS("specimen_tag"), F("lab_code_known"), ANY(NF("keth_sleep_water_told"), F("stasis_fluid_collected"))]),
        H("Don't move. It's leaving.", when=[F("curator_on_ledge")]),
        H("The drone is coming: back into my pod (Hand on it) or out through the archway, now.", when=[NEAR("hunter_patrol")]),
    ],
    "ambient_lighting": STASIS_HOLD_LIGHTS,
    "ambient_audio": "audio/ambient_stasis_hold.mp3",
    "walk_area": {
        "footsteps": SOFT_STEPS,   # the organic floor: soft, wet steps (metal elsewhere)
        **FLOOR("act1_stasis_hold"),   # traced from its floor mask (scripts/build_floor_masks.py)
        "depth_scale": {"far_y": 470, "far": 0.62, "near_y": 627, "near": 1},
    },
    "music": "audio/music/the_hold.mp3",
    "walk_area_variants": [
        {
            "when": [F("on_far_ledge")],
            "walk_area": {
                "footsteps": SOFT_STEPS,
                **FLOOR("act1_stasis_hold", "on_far_ledge"),
                "depth_scale": {"far_y": 470, "far": 0.62, "near_y": 627, "near": 1},
            },
        },
    ],
    "lighting_variants": deck_lighting(STASIS_HOLD_LIGHTS, alarm=False),
    # a few green motes rising out of the dark of the gap, and now and then a soft glow travelling the veins in the back
    # wall (behind him; still under reduced motion)
    "particles": [
        {"kind": "drift", "region": [[560, 480], [740, 480], [760, 720], [545, 720]], "count": 7, "angle": -90,
         "spread": 15, "speed": 5, "sway": 4, "size": [1, 2.5], "period": [7, 12], "color": [150, 255, 200], "opacity": 0.28},
        {"kind": "flash", "region": [[575, 90], [705, 90], [705, 290], [575, 290]], "anchor": "bright", "threshold": 150,
         "every": [9, 16], "first": 6, "period": [0.6, 1.0], "size": [26, 40], "color": [120, 255, 190], "opacity": 0.14},
    ],
}

# ── the view act1_cataloguer_closeup ────────────────────────────────────────────────────────────────────────────────────
act1_cataloguer_closeup = {
    "id": "act1_cataloguer_closeup",
    "name": "Specimen Jars — Close-up",
    "objects": ["specimen_tank_left", "specimen_tank_center", "specimen_tank_right", "specimen_data_plates"],
    "background_key": "act1_cataloguer_closeup",
    "background_file": "closeups/cataloguer_specimens.webp",
    "back_label": "Stasis Hold",
    "hints": [
        H("Every tank's screen shows the same four characters, in the same order. That's no name, that's a code.", when=[NF("lab_code_known")],
          nudge="Three tanks, three little screens. The same squiggles keep turning up."),
        H("I've memorised the four characters in order, and the ship's keypads use the same script.", when=[F("lab_code_known")]),
    ],
    "ambient_audio": "audio/ambient_stasis_hold.mp3",
    "music": "audio/music/the_hold.mp3",
    "enter_sound": None,
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

SHARD_TAKE = [
    M("I snap a curved shard off the broken edge: some alien composite, light and razor-sharp. A crude tool, but a tool.", voice="audio/voice/pod_shard_hand.mp3"),
    ADD("pod_glass_shard"),
    SF("pod_glass_taken"),
    ANIM("broken_pod"),
]

broken_pod = obj("broken_pod", "Your Broken Pod",
    "The pod I woke in. Cracked glass, amber fluid pooling beneath.",
    110, 470, 100, 150, state="open", visual={"color": "#2a4a3a", "label": "Pod", "animation": "glimmer"},
    hiding_spot=True,
    interactions=[
        I("hand", [
            M("I climb back into my pod, knees up, and go limp: just another specimen. Hold still.", voice="audio/voice/pod_hide_hand.mp3"),
            START_HIDING,
        ], when=[NEAR("hunter_patrol")]),
        I("look", M("The pod hangs open and drained, my outline pressed into the residue, arms crossed like a pharaoh. A specimen tag dangles from the frame.", voice="audio/voice/your_pod_look.mp3"), when=[ST("broken_pod", "open")]),
        I("hand", SHARD_TAKE, when=[ST("broken_pod", "open"), NHAS("pod_glass_shard")]),
        I("talk", M("\"How long was I in there?\" The pod answers with a drip.", voice="audio/voice/pod_talk.mp3")),
        I("move", M("I give the pod a shove. It's fused to the wall, which is more than can be said for my nerves.", voice="audio/voice/pod_move.mp3")),
        I("use_item", M("Pour it back? It took me long enough to get out of the stuff.", voice=VO("st_pod_use_vial")), item="stasis_fluid_vial"),
    ])

# The shard itself, hanging from the pod's upper lip where the glass broke: the first thing worth taking, shown as a
# glinting pickup (owner, Dec 19 2026: the first must-have item is a sprite that plainly reads as one, never only a
# Hand on something bigger). The item's own icon turned point-down (build_pod_shard.py); a Hand on it or on the pod
# snaps it off (the same voiced line), and it is gone once taken (visible_when, so no new state for the proof).
pod_shard = obj("pod_shard", "Shard of Pod Glass",
    "A curved shard of my pod's glass, cracked half off the broken rim.",
    141, 519, 27, 24, visual={"color": "#6ac0b8", "label": "Shard", "animation": "glimmer"},
    walk_to=(170, 684, "left"),
    sprite=sprite_file("sprites/pod_shard.png", columns=4, frame_rate=1.2, scale=0.115, hit_min=40),
    visible_when=[NF("pod_glass_taken")],
    interactions=[
        I("look", M("A curved fang of my pod's glass, cracked half off the rim and catching the light. That edge would cut.")),
        I("hand", SHARD_TAKE, when=[NHAS("pod_glass_shard")]),
        I("talk", M("\"How long was I in there?\" The pod answers with a drip.", voice="audio/voice/pod_talk.mp3")),
    ], look_range=135)

pod_drainage_channel = obj("pod_drainage_channel", "Drainage Channel",
    "A channel beneath the pods where spilled stasis fluid collects.",
    216, 647, 159, 73, visual={"color": "#1a2a1a", "label": "Drain", "animation": "glimmer"},
    interactions=[
        I("look", M("A shallow floor channel draining slowly to the ship's recyclers. Amber stasis fluid pools here.", voice="audio/voice/drainage_look.mp3")),
        I("hand", SEQ(   # the jar line waits for the first one's voice
            BEAT(M("The fluid is too thick to scoop and slips through my fingers. I need something to carry it in.", voice="audio/voice/drainage_hand.mp3")),
            BEAT(IF([F("lab_visited")], [
                M("Those sample jars in the lab would do.", voice="audio/voice/drainage_hand_jars.mp3"),
            ]), after_voice=True),
        ), when=[NF("stasis_fluid_collected")]),
        I("hand", M("The channel is mostly drained now. Just an amber film, nothing worth collecting.", voice="audio/voice/drainage_hand_dry.mp3")),
        I("use_item", [
            M("I dip the jar into the amber fluid. It fills fast and seals itself with a soft click.", voice="audio/voice/drainage_jar_use.mp3"),
            REM("empty_sample_jar"),
            ADD("stasis_fluid_vial"),
            SF("stasis_fluid_collected"),
            ANIM("pod_drainage_channel"),
        ], when=[HAS("empty_sample_jar"), NF("stasis_fluid_collected")], item="empty_sample_jar"),
        I("talk", M("The fluid gurgles into the drain in a slow pulse, like breathing.", voice="audio/voice/drainage_talk.mp3")),
        I("move", M("It's a channel in the floor. I can't pick up a channel. I checked.", voice="audio/voice/drainage_move.mp3")),
    ])

occupied_pods = obj("occupied_pods", "Occupied Stasis Pods",
    "Rows of intact pods rising into the shadows. A few still glow.",
    1, 0, 203, 513, color="#1a3a2a", label="Pods",
    interactions=[
        I("look", M("Pods climb into the dark, specimens from dozens of worlds in amber. A few still pulse with life. All too high to reach.", voice="audio/voice/pods_look.mp3"), noise=0),
        I("hand", M("I reach up for the nearest pod. Too high and too slick. Probably for the best.", voice="audio/voice/pods_hand.mp3")),
        I("talk", M("\"Can you hear me?\" The creature inside doesn't stir. Maybe that's a mercy.", voice="audio/voice/pods_talk.mp3")),
        I("use_item", M("Break another pod? I'd be letting out who-knows-what, and it might not be grateful.", voice=VO("st_pods_use_shard")), item="pod_glass_shard"),
    ])

platform_gap = obj("platform_gap", "Torn Railing",
    "A stretch of railing is torn away over the drainage pit. The cataloguer's platform has a solid railing on the far side.",
    528, 460, 253, 260, color="rgba(80, 30, 30, 0.2)", label="Gap", walk_to=(500, 717, "right"),
    interactions=[
        I("hand", [
            M("I grip the torn railing and look across. Four metres, maybe five, and nothing below but amber dark. A run-up wouldn't hurt... the landing would.", voice=VO("st_gap_eye")),
            SF("gap_eyed"),
        ], when=[NF("gap_crossed"), NF("gap_eyed")]),
        I("look", M("Twisted railing over a gap, the pit dark below. Too wide to jump. The far side's railing is still bolted on solid. Lucky railing.", voice=VO("st_gap_look")), when=[NF("gap_crossed")]),
        I("look", M("My grappling line spans the gap, hook bitten into the far railing. I can cross whenever I like.", voice="audio/voice/gap_look_rigged.mp3"), when=[F("gap_crossed")]),
        I("hand", SEQ(   # the leap is staged by the traverses' own ends (then), so it never races the voice
            BEAT(M("I back up, take a run at it and leap. For one glorious moment I'm flying.", voice="audio/voice/gap_jump.mp3", lock_input=True),
                 # crouched at the edge through "I back up, take a run at it and leap"
                 TRAVERSE([[500, 714], [506, 714]], 2.9, "crouch", then=[
                     # the leap through "For one glorious moment I'm flying" (hands-up sets: points are the frame's top, feet - 142)
                     TRAVERSE([[506, 572], [535, 520], [575, 484], [615, 468], [660, 474]], 3.0, "leap", then=[
                         M("Then I'm not.", voice="audio/voice/gap_jump_fall.mp3"),
                         TRAVERSE([[660, 474], [662, 560], [666, 680], [670, 800]], 1.0, "fall", hide_at_end=True, then=[
                             SEQ(BEAT(SOUND("drop")),
                                 BEAT(M("I tumble into the pit. The last thing I see is amber fluid closing over my face.", voice="audio/voice/gap_jump_death.mp3"),
                                      DIE("Look Before You Leap", "The Choir thank you for returning yourself to the recycling system. Next time, bring something to hold on to.", sound="audio/deaths/fall_gap.mp3", **NARRATED("death_look_before_you_leap")),
                                      wait=1.2), in_view=False),
                         ]),
                     ]),
                 ])),
        ), when=[NF("gap_crossed")]),
        I("hand", M("Hand over hand above the pit. No easier the second time, but I know it holds.", voice="audio/voice/gap_cross_again.mp3"), when=[F("gap_crossed")]),
        I("use_item", [
            M("I swing the hook and let it fly. It clangs, slides, and bites the far railing. I lash my end to the stump here. It sags in the middle. It'll hold. Probably.", voice="audio/voice/gap_rig.mp3"),
            REM("grappling_line"),
            SF("gap_crossed"),
            SCORE("gap_crossed", 5),
            SHOW("gap_grappling_line"),
            SOUND("discovery"),
        ], when=[NF("gap_crossed")], item="grappling_line"),
        I("use_item", M("I could tie one end here, but the far end needs something to catch on. Thrown loose, the strap would just flop into the pit.", voice="audio/voice/gap_use_strap.mp3"), when=[NF("gap_crossed")], item="restraint_strap"),
        I("use_item", M("I could throw the hook across, but with nothing tied to it I'd just be throwing away a good hook.", voice="audio/voice/gap_use_hook.mp3"), when=[NF("gap_crossed")], item="carcass_hook"),
        I("use_item", M("Sharp won't get me across. I need something that reaches the far railing and holds on.", voice="audio/voice/gap_use_shard.mp3"), item="pod_glass_shard"),
        I("use_item", M("The surgical scalpel is a delicate instrument, not a grappling hook.", voice=VO("st_gap_use_scalpel")), item="surgical_probe"),
        I("move", M("The gap is too wide to walk across. I need a safe way to the other side.", voice="audio/voice/gap_move.mp3")),
        I("talk", M("\"Any tips?\" I ask the pit. It has none, which is honest of it.", voice="audio/voice/gap_talk.mp3")),
    ])

# The line: the engine draws the strap (object.line, ends and colours from scripts/draw_line_ends.py's sidecar) and
# sinks it under him while traverse.along carries him over (the rope pose hangs from its frame top, `grip` above the
# line, so his fists ride on it); the sprite is only the two ends: the knot on this side, the hook on the far railing.
_LINE = sidecar("grappling_line.json")
_SP = _LINE["sprite"]
CLIMB = dict(seconds=4.2, sprite_set="rope", grip=24)
gap_grappling_line = obj("gap_grappling_line", "Your Grappling Line",
    "My grappling line, hooked onto the far railing and spanning the gap.",
    _SP["x"], _SP["y"], 256, 171, visible=False, color="#6a5a3a", label="Line", walk_to=(500, 717, "right"),
    sprite=sprite("sprites/grappling_line_ends.png", _SP["frame_width"], _SP["frame_height"], scale=_SP["scale"]),
    line={k: _LINE[k] for k in ("from", "to", "sag", "width", "color", "twist", "outline")} | {"dip": 29},
    interactions=[
        I("look", M("My line, hooked on the far railing and lashed on this side. Hand over hand, I could climb across.", voice="audio/voice/line_look.mp3")),
        I("hand", [
            M("Legs over the line, hand over hand above the pit. It creaks and dips. Don't look down. I look down. Then there's metal under my boots.", voice="audio/voice/line_climb_across.mp3"),
            TRAVERSE_ALONG("gap_grappling_line", get_on=[(500, 525)], get_off=[(761, 436)], at={"x": 742, "y": 486, "facing": "right"}, **CLIMB),
            SF("on_far_ledge"),
            SCORE("rope_crossed", 2),
            DELAY(4.6, [
                IF([F("curator_seen_in_hold"), NF("ledge_warm_seen")], [
                    M("It was standing right here. The railing's still warm where its hand was. I'm not thinking about that. I'm reading jars.", voice=VO("st_ledge_warm")),
                    SF("ledge_warm_seen"),
                ]),
            ]),
        ], when=[NF("on_far_ledge")]),
        I("hand", [
            M("Back over the pit, hand over hand. No easier, but at least I know the line holds.", voice="audio/voice/line_climb_back.mp3"),
            TRAVERSE_ALONG("gap_grappling_line", get_on=[(761, 436)], get_off=[(500, 525)], at={"x": 500, "y": 717, "facing": "left"}, **CLIMB),
            SF("on_far_ledge", "false"),
        ], when=[F("on_far_ledge")]),
        I("talk", M("\"Good hook,\" I tell it. It's the nicest thing anyone's said on this ship.", voice="audio/voice/line_talk.mp3")),
    ])

# ── Tally, the cataloguer that counts (REVAMP.md section 2): one in the hold, one in the Specimen Archive after the
# lab, one in the Security Hub after the Curator glimpse ("All cataloguers are Tally"). Its words are subtitles with
# its name over them, and every line plays its counting chirp, so the player hears it answer; a wrong count in front
# of it makes it recount, stall (audio/tally_stall.mp3) and shudder on the spot (move_object there and back), for a
# bonus point per room. Its flags (tally_*) are read only by Tally's own lines and its own visibility: it gates nothing.
# Sounds: scripts/make_tally_sfx.py.
TALLY_CHIRP = "audio/tally_chirp.mp3"
TALLY_STALL_SOUND = "audio/tally_stall.mp3"
TALLY_FILTER = "saturate(0.6) sepia(0.3) hue-rotate(25deg) brightness(0.88) contrast(1.05)"
TALLY_INTRO = "I am Tally. I count. You are specimen four hundred and twelve, and you are not in your pod, which makes the hold one short."
TALLY_PROMPT = "Tally waits, jars bubbling. What do I ask it?"


def TALLY(text):
    """One line from Tally: its words under its name, with its chirp."""
    return [M(text, speaker="Tally"), SOUND(TALLY_CHIRP)]


def READ_S(text):
    """An unvoiced line's reading time, as the engine counts it (advkit.voice.reading_seconds): the next Tally beat
    waits it out by `wait` (no take is recorded, so nothing for after_voice to wait on)."""
    return round(min(14.0, 1.2 + len(text) * 0.07), 1)


def ASK_TALLY(label, then, when=None):
    """A question to Tally: the choice is what he says; Tally's answer (state first, then its lines) comes at once."""
    return CH(label, then, when=when)


def TALLY_WRONG(label, oid, x, y, room, recount, after, when):
    """The bonus choice: the pilot says a wrong number in front of Tally. It recounts out loud, stalls (the stall
    sound; the sprite shudders where it stands, a move_object there and back), then gets it right and says so."""
    jitter = [(x - 4, y), (x + 4, y), (x - 3, y), (x + 3, y), (x - 4, y), (x + 3, y), (x - 2, y), (x + 2, y), (x, y)]
    return ASK_TALLY(label, [
        SCORE(f"tally_stall_{room}", 1, bonus=True),
        MOVE_OBJ(oid, jitter, seconds=1.8),
        SEQ(BEAT(M(recount, speaker="Tally"), SOUND(TALLY_STALL_SOUND)),
            BEAT(*TALLY(after), wait=READ_S(recount))),
    ], when=when)


def TALLY_TALK(room, oid, x, y, choices, first=None, met=None):
    """Talk to one of the Tallys: the first time in this room it opens with `first` (lines; `met` instead once it has
    named itself somewhere else), then the questions; later Talks go straight to them."""
    dlg = DLG(TALLY_PROMPT, [*choices, CH("Never mind.", [], leave=True)], return_=True)   # a conversation: back after each answer
    seen = f"tally_{room}_met"
    def opener(lines):   # one beat a line, each once the last has been read, then the questions
        beats, wait = [], None
        for ln in lines:
            beats.append(BEAT(*TALLY(ln), wait=wait))
            wait = READ_S(ln)
        return SEQ(*beats, BEAT(dlg, wait=wait))
    first_time = [SF(seen), SF("tally_named"), opener(first or [TALLY_INTRO])]
    if met:
        first_time = [IF([F("tally_named")], [SF(seen), opener(met)], first_time)]
    return [IF([NF(seen)], first_time, [dlg])]


TALLY_HOLD_CHOICES = [
    ASK_TALLY("What are you counting?", TALLY("Pods: two hundred and twelve. Specimens: two hundred and eleven. The missing one is talking to me. Very irregular.")),
    ASK_TALLY("Where did you learn English?", TALLY("From the last ones of your kind. They talked all the time. I counted forty thousand words. Eleven thousand of them were \"no\".")),
    ASK_TALLY("Count my fingers.", [SF("tally_fingers_counted"), *TALLY("Ten. Acceptable.")]),
    TALLY_WRONG("Eleven, actually. Look again.", "cataloguer_robot", 795, 480, "hold",
                "Recounting. One, two, three, four, five, six, seven, eight, nine, ten. Ten. Te. T.",
                "Ten. Ten is correct. Please do not do that to me.", when=[F("tally_fingers_counted")]),
]

cataloguer_robot = obj("cataloguer_robot", "Cataloguer Robot",
    "A spider-legged machine among the pods, cataloguing specimens.",
    795, 480, 68, 150, state="scanning", walk_to=(436, 704, "right"), visual={"color": "#4a6a3a", "label": "Cataloguer", "animation": "glimmer"},
    shadow={"offset_x": 0, "offset_y": 4, "opacity": 1, "width": 86, "height": 23},
    sprite=sprite_file("sprites/cataloguer_robot.png", columns=4, frame_rate=2, scale=0.2, filter="saturate(0.6) sepia(0.3) hue-rotate(25deg) brightness(0.88) contrast(1.05)"),
    interactions=[
        I("look", M("The cataloguer is across the pit, too far to read its displays. My line is rigged: I can climb across to it.", voice="audio/voice/robot_look_rigged.mp3"), when=[ALL(F("gap_crossed"), NF("on_far_ledge"))]),
        I("hand", M("I can't reach it from this side. The line is rigged, though. I can climb across.", voice="audio/voice/robot_hand_rigged.mp3"), when=[ALL(F("gap_crossed"), NF("on_far_ledge"))]),
        I("look", M("A spider-drone on the far wall, scanning specimens. Its jars' data plates show alien script beside numbers, but it's across the gap, too far to read.", voice="audio/voice/robot_look_far.mp3"), when=[NF("gap_crossed")]),
        I("look", [
            M("Up close, the displays under the jars all show the same four alien characters, always in the same order. I learn their shapes by heart. A section code, probably.", voice="audio/voice/robot_look_first.mp3"),
            SOUND("discovery"),
            SF("lab_code_known"),
            SCORE("lab_code_known", 3),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), NF("lab_code_known"))]),
        I("look", [
            M("I've already memorized the four characters on the specimen displays. No harm in looking again.", voice="audio/voice/robot_look_again.mp3"),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), F("lab_code_known"))]),
        I("hand", M("The cataloguer is across the gap. Out of reach until I find a way over.", voice="audio/voice/robot_hand_far.mp3"), when=[NF("gap_crossed")]),
        I("hand", [
            M("Up close, the displays under the jars all show the same four alien characters, always in the same order. I learn their shapes by heart. A section code, probably.", voice="audio/voice/robot_look_first.mp3"),
            SOUND("discovery"),
            SF("lab_code_known"),
            SCORE("lab_code_known", 3),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), NF("lab_code_known"))]),
        I("hand", [
            M("I've already memorized the four characters on the specimen displays. No harm in looking again.", voice="audio/voice/robot_look_again.mp3"),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), F("lab_code_known"))]),
        # Tally: the first Talk is filed under background noise (voiced); the second gets an answer, and from then on a
        # conversation (TALLY_TALK). The Hold's Tally is across the pit, so he calls over to it from where he stands.
        I("talk", [M("\"Excuse me?\" The cataloguer files my voice under background noise and carries on sorting.", voice="audio/voice/robot_talk.mp3"),
                   SF("tally_hailed")], when=[NF("tally_hailed")]),
        I("talk", TALLY_TALK("hold", "cataloguer_robot", 795, 480, TALLY_HOLD_CHOICES,
                             first=["Background noise does not usually say excuse me. Correction filed.", TALLY_INTRO])),
        I("use_item", [M("I hold up my tag across the pit."), *TALLY("Four hundred and twelve. I know. I gave you that number.")],
          item="specimen_tag", when=[F("tally_named")]),
        I("use_item", M("I hold up my tag. The cataloguer's lens flicks over it, files me, and goes back to its jars. Rude.", voice=VO("st_robot_use_tag")), item="specimen_tag"),
    ], look_range=160, talk_range=False,
    fallbacks={"use_item": [
        "I hold up the {item} across the pit. The cataloguer says \"One,\" and that's the end of that.",
        "The cataloguer counts the {item} from over there. One. It doesn't ask what it's for.",
    ]})

specimen_tag_hook = obj("specimen_tag_hook", "Specimen Tag",
    "A small tag hanging from my pod's frame, etched with alien notation.",
    206, 563, 11, 36, state="attached", visual={"color": "#8a6a2a", "label": "Tag", "animation": "glimmer"},
    walk_to=(222, 668, "left"),
    sprite=sprite_file("sprites/specimen_tag.png", columns=4, frame_rate=1.5, scale=0.05, hit_min=44),
    interactions=[
        I("look", M("A bio-organic tag like a leaf of cartilage, etched with alien notation. A serial number for a collected specimen. Me.", voice="audio/voice/specimen_tag_look.mp3")),
        I("hand", [
            M("I snap the tag free. On the back, seven alien marks in a ring, six already dark. I don't need a translator to read a countdown. I pocket it anyway.", voice="audio/voice/specimen_tag_hand.mp3"),
            ADD("specimen_tag"),
            HIDE("specimen_tag_hook"),
            SF("specimen_tag_taken"),
        ], when=[NHAS("specimen_tag")]),
        I("talk", M("I try mouthing the alien numerals on the tag. Human throats weren't built for this.", voice="audio/voice/tag_talk.mp3")),
        I("move", M("The hook bends a little, then springs back. It's had a lot of practice holding on to things.", voice="audio/voice/tag_move.mp3")),
    ], look_range=135)

walkway_railing = obj("walkway_railing", "Metal Walkway",
    "A walkway between the pod racks. The metal is warm and slightly flexible.",
    364, 4, 185, 475, color="#3a3a3a", label="Walkway",
    interactions=[
        I("look", M("The walkway feels like warm tree bark: grown, not forged. Drainage channels on both sides catch the fluid from damaged pods.", voice="audio/voice/walkway_look.mp3")),
        I("hand", M("The railing flexes under my grip like a thick branch. Sturdy, and a little too warm.", voice="audio/voice/railing_hand.mp3")),
    ])

nav_act1_stasis_hold_to_act1_containment_corridor = obj("nav_act1_stasis_hold_to_act1_containment_corridor", "Dark Archway",
    "A passage leading to the Containment Corridor.",
    205, 106, 139, 334, color="rgba(70, 130, 180, 0.25)", label="Archway",
    interactions=[
        I("move", M("The doorway is on the other side of the pit. I'll have to climb back across the line first.", voice="audio/voice/door_from_ledge.mp3"), when=[F("on_far_ledge")]),
        I("look", M("A dark archway between the pod racks, faint orange light flickering beyond.", voice="audio/voice/door_look.mp3")),
        I("move", [
            IF([F("corridor_visited"), NF("cat_petted")], [SHOW("black_cat"), SF("cat_seen")]),
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 467, "y": 585, "facing": "down"}),
            IF([NF("choir_named")], [
                M("I slip into the corridor. The whole ship hums in low, overlapping chords, like a choir that never stops for breath. Whoever runs this place, that's what I'm calling them. The Choir.", voice="audio/voice/door_first.mp3"),
                SF("choir_named"),
            ], [M("I slip through the archway into the humming corridor.", voice="audio/voice/door_again.mp3")]),
        ], when=[NF("on_far_ledge")]),
        I("hand", M("The archway's edge is warm and damp, like the inside of a mouth. I wipe my hand on my tunic.", voice="audio/voice/door_hand.mp3")),
        I("talk", M("I call into the corridor. My voice comes back flat, as if something swallowed it.", voice="audio/voice/door_talk.mp3")),
    ])

alarm_hunter_stasis_hold = obj("alarm_hunter_stasis_hold", "Hunter Drone",
    "A hunter drone, answering the alarm.",
    300, 665, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("It's already looking at me.", voice="audio/voice/drone_look.mp3")),
    ])

stasis_curator = obj("stasis_curator", "The Curator",
    "Tall, thin and patient, across the gap. It hasn't seen me. I hope.",
    752, 482, 60, 150, visible=False, color="#2a2a3a", label="Curator", walk_to=False,
    shadow={"offset_x": 0, "offset_y": 2, "opacity": 0.6, "width": 40, "height": 8},
    sprite=sprite_file("sprites/curator.png", columns=13, frame_rate=2, scale=0.22, flip=True, filter="brightness(0.82) sepia(0.25) hue-rotate(60deg) saturate(0.85)", fade_in=1.2, fade_out=1),   # it steps out of the dark (pop-in lint)
    interactions=[
        I("look", M("Don't look at it. Don't look at it. ...I looked at it.", voice=VO("st_curator_look"))),
        I("talk", M("Absolutely not.", voice=VO("st_curator_talk"))),
        I("hand", [M("It's across the gap, and I'd like to keep it that way. My heart is going hard enough to hear.", voice=VO("st_curator_hand")), SOUND("heartbeat")]),
    ])

specimen_tank_left = obj("specimen_tank_left", "Tentacled Shell-Thing",
    "Specimen 7319-101: something with a coiled shell and dozens of tentacles, floating in fluid.",
    248, 56, 133, 417, state="sealed", color="rgba(180, 140, 60, 0.15)",
    interactions=[
        I("look", M("Part octopus, part nautilus, its skin still shifting colour. The green display below scrolls glyphs beside a specimen number.")),
        I("hand", M("The glass is warm, with a deep vibration under my palm, like an engine two decks down. The shell inside couldn't care less.")),
        I("talk", M("I mutter at the shell. Its chambers glow one after another, like a sequence trying to answer.")),
    ])

specimen_tank_center = obj("specimen_tank_center", "Giant Weaver-Spider",
    "Specimen 7319-102: eight legs, an armoured shell and mandibles bigger than my hands.",
    413, 57, 140, 418, state="sealed", color="rgba(180, 140, 60, 0.15)",
    interactions=[
        I("look", M("The centre tank holds a thing taller than me, folded up like a deckchair: all legs and mandibles. The green display scrolls glyphs beside a specimen number. I check the glass for cracks. Twice.")),
        I("hand", M("I press my palm to the glass. This close, each mandible is as long as my forearm. I take my palm back.")),
        I("talk", M("\"What happened to you?\" Hundreds of dark facets stare back, each holding a tiny copy of my face.")),
    ])

specimen_tank_right = obj("specimen_tank_right", "Red Orchid",
    "Specimen 7319-103: a plant with burgundy petals and thick root tendrils, in golden fluid.",
    576, 57, 146, 418, state="sealed", color="rgba(180, 140, 60, 0.15)",
    interactions=[
        I("look", M("Burgundy petals, and roots curling through the fluid like searching fingers. The green display scrolls a specimen number. The petals seem to open as I watch.")),
        I("hand", M("I tap the glass. The roots drift toward my finger and the petals spread, almost hungrily. It would collect me back if it could.")),
        I("talk", [
            M("\"You're beautiful,\" I whisper. The outer petals open, very slightly, toward my voice."),
            SF("orchid_stirring"),
        ], when=[NF("orchid_stirring")]),
        I("talk", [
            M("I keep talking, low and kind, like to a nervous dog. The petals unfurl further. Something golden glows in its throat."),
            SF("orchid_open"),
        ], when=[F("orchid_stirring"), NF("orchid_open")]),
        I("talk", [
            M("\"Go on.\" It breathes out one glowing spore, which drifts through the glass and sinks into my hand, warm as a coal. I feel, absurdly, encouraged."),
            SF("orchid_spore"),
            SCORE("orchid_spore", 2),
        ], when=[F("orchid_open"), NF("orchid_spore")]),
        I("talk", M("The orchid has folded itself closed again. I could swear it looks pleased with itself."), when=[F("orchid_spore")]),
    ])

specimen_data_plates = obj("specimen_data_plates", "Specimen Displays",
    "Three glowing teal screens below the tanks, scrolling alien glyphs and specimen numbers.",
    237, 471, 494, 137, state="unread", color="rgba(200, 180, 80, 0.2)", label="Data Plates",
    interactions=[
        I("look", [
            M("The names change from tank to tank, but these four characters never do, always in the same order. A code, probably. I commit the shapes to memory."),
            SF("lab_code_known"),
            SCORE("lab_code_known", 3),
            IF([HAS("specimen_tag"), NF("tag_code_scratched")], [
                M("I scratch the four characters onto the blank front of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                SF("tag_code_scratched"),
            ]),
        ], when=[NF("lab_code_known")]),
        I("look", [
            M("The same four characters, in the same order. I have them by heart."),
            IF([HAS("specimen_tag"), NF("tag_code_scratched")], [
                M("I scratch the four characters onto the blank front of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                SF("tag_code_scratched"),
            ]),
        ], when=[F("lab_code_known")]),
        I("hand", [
            M("The same four characters on every tank, in the same order. They must unlock something on this ship."),
            SOUND("discovery"),
            SF("lab_code_known"),
            SCORE("lab_code_known", 3),
            IF([HAS("specimen_tag"), NF("tag_code_scratched")], [
                M("I scratch the four characters onto the blank front of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                SF("tag_code_scratched"),
            ]),
        ], when=[NF("lab_code_known")]),
        I("hand", [
            M("The same four characters, in the same order. I have them by heart now."),
            IF([HAS("specimen_tag"), NF("tag_code_scratched")], [
                M("I scratch the four characters onto the blank front of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                SF("tag_code_scratched"),
            ]),
        ], when=[F("lab_code_known")]),
        I("talk", M("I try to sound out the four characters. My mouth doesn't make those shapes.")),
    ])

VIEWS = [act1_stasis_hold, act1_cataloguer_closeup]
OBJECTS = [
    broken_pod,
    pod_shard,
    pod_drainage_channel,
    occupied_pods,
    platform_gap,
    gap_grappling_line,
    cataloguer_robot,
    specimen_tag_hook,
    walkway_railing,
    nav_act1_stasis_hold_to_act1_containment_corridor,
    alarm_hunter_stasis_hold,
    stasis_curator,
    specimen_tank_left,
    specimen_tank_center,
    specimen_tank_right,
    specimen_data_plates,
]
