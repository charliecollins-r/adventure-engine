"""The Troll Bridge: Mossback's tooth, the toll, the sand, and a river as hard as a road."""
from .shared import *

RAMP = [(52, 178), (82, 158), (118, 126), (150, 98), (172, 90)]
CROSS = [*RAMP, (430, 90), (480, 116), (504, 130)]
GO = [TRAVERSE([G(*p) for p in CROSS], 5.6, 'walk', facing='right', then=[VIEW('garden', at=G(40, 214)[:2])])]
HANG = (204, 194)                                                                    # where he dangles from the troll's fist, over the bank
ARM = (241, 150)
def SNATCHED(at, line, held, *then):
    """The arm comes up out of the arch and over; he is off the bridge and upside down before he can say so."""
    return [BEAT(*RUN('troll_hand', (ARM[0], ARM[1] + 26), [ARM], 0.22), *SFX('slap'), CUE('shake', shake=3), POSE(STEP('startle', 0.35), facing='right', then=[
                TRAVERSE([G(*at), G(*HANG)], 0.45, 'dangle', facing='right', then=[BY(TROLL, line), POSE(STEP('dangle', held), facing='right', then=list(then))])]), wait=0.6)]
GRAB = SEQ(
    BEAT(TRAVERSE([G(*p) for p in RAMP] + [G(196, 90)], 2.3, 'walk', facing='right')),
    *[{**b, 'wait': 2.3} for b in SNATCHED((196, 90), "Toll.", 2.2, HIDE('troll_hand'), *SFX('flop'), POSE(STEP('sit_up', 1.2), facing='right', then=[FACE_US, SAY("He put me down like a hat. He didn't even get up.")]))], locked=True)
FLICK = SEQ(
    BEAT(TRAVERSE([G(*p) for p in RAMP] + [G(214, 90)], 2.4, 'walk', facing='right')),
    *[{**b, 'wait': 2.4} for b in SNATCHED((214, 90), "I said. Toll.", 1.9, HIDE('troll_hand'), *SFX('flick'), TRAVERSE([G(*HANG), G(250, 120), G(320, 96), G(372, 150), G(392, 226)], 1.0, 'fall', facing='right', then=[
        *SFX('hard_smack'), CUE('shake', shake=6), POSE(STEP('flat', 1.8), facing='right', then=[DIE('Hard Water', "He flicked you off the bridge like a crumb off a cloth. The river had stopped, and a stopped river is exactly as hard as a road. Pay the toll. Or mend whatever is making him so cross about it.")])]))], locked=True)

PULL_AT = G(232, 202, 'right')
PULL = SEQ(
    BEAT(POSE(STEP('pull', 1.5, sound='tooth_creak'), STEP('pull', 1.2, sound='tooth_creak'), STEP('pull', 0.5, HIDE('troll_numb'), SHOW('troll_free'), ADD('gold_tooth'), SF('toll_paid'), CUE('shake', shake=3), sound='tooth_pop'), STEP('sit_up', 0.9), facing='right'), BY(TROLL, "It's gone all numb. Do your worst.")),
    BEAT(BY(TROLL, "Oh. Oh, that's... it's stopped."), wait=4.3), BEAT(FACE_US, SAY("Most things have. You're the first that's glad of it."), after_voice=True, wait=0.4),
    BEAT(BY(TROLL, "That's toll. That's toll for life, that is. Mossback's word on it. Keep the tooth. Go over."), after_voice=True, wait=0.4), locked=True)

T_ASK = DLG('"What."', [
    CH('"What\'s the toll?"', [BY(TROLL, "Dunno. Gold, it used to be. Now I can't think for this tooth. Whatever it is, you haven't got it.")], words="What's the toll?"),
    CH('"Does it hurt?"', [BY(TROLL, "No. I sit under here with my face in my hands for the fun of it.")], words="Does it hurt?"),
    CH('"I could pull it for you."', [SF('offered_pull'), BY(TROLL, "You come at me with those pliers, I'll bite 'em. And whatever's on the end of 'em. Not while I can feel it.")], words="I could pull it for you."),
    CH('"Why haven\'t you stopped, like everyone else?"', [BY(TROLL, "Time? Never had the use of it. There's toll, and there's not toll.")], words="Why haven't you stopped, like everyone else?"),
], return_=True, speaker=TROLL, leave_label='"I\'ll come back."')

tk = lambda frames, **k: {'speaker': TROLL, 'talk': talk_sheet('troll'), **k}
troll_kw = dict(size=(130, 200), look_range=False, talk_range=False, walk_to=PULL_AT)
bridge = [
    obj('willows', 'Willows', "Willows trailing over the far bank.", *BOX(284, 10, 432, 88), [
        I('look', SAY("Weeping willows. They've stopped too, so at least they've cheered up.")), I('hand', SAY("They're over there. I'm over here. There's a troll in between.")), I('talk', SAY("There, there."))], walk_to=False, look_range=False),
    way_out('bridge_west', 'Road to the Wood', "The road back into the Wending Wood.", (0, 60, 40, 196), (22, 176, 'left'), [(22, 176), (2, 168), (-20, 164)], 'cross', (440, 196), arrow='left', talk="Back I go."),
    obj('span', 'Bridge', "The troll's bridge, up and over to the fen.", *BOX(96, 78, 480, 112), [
        I('look', SAY("Good old stone, broad enough for a cart, and no rail on this side. You'd only fall off it once."), [NF('toll_paid')]), I('look', SAY("Over the top, and on to the fen. There's a green light in the mist over there. It's not a friendly green.")),
        *[I(v, GO, [F('toll_paid')]) for v in ('move', 'hand')], *WARNED('span_warned', [SF('met_troll'), GRAB], [FLICK], verb='move'), *WARNED('span_warned', [SF('met_troll'), GRAB], [FLICK], verb='hand'), I('talk', SAY("Bridges don't answer. It's what's under them."))],
        color=NAV_COLOR, walk_to=G(64, 186, 'right'), look_range=False, exit_arrow='right', exit_known=True),
    obj('river', 'Stopped River', "A river, stopped in mid-tumble, like green glass.", *BOX(292, 186, 480, 268), [
        I('look', SAY("The river's stopped with all its waves up. Every drop's hanging where it was thrown. I've never seen water look surprised.")), I('hand', SAY("I rap on it. It rings. I'd not care to fall on that.")), I('talk', SAY("You were saying?")),
        I('use_item', SAY("I can't fill a jar from that. I could chip one."), item='jar'), I('use_item', SAY("It bounces. Three times. I fetch it back before anyone in a waistcoat hears."), item='ball')], walk_to=G(276, 218, 'right'), look_range=False),
    obj('beach', 'Sandy Beach', "A little beach of fine, sparkling sand.", *BOX(164, 214, 316, 266), [
        I('look', SAY("Sand, fine as sugar and sharp as a landlord. It sparkles. You could scour the bottom out of a pot with that.")),
        I('hand', SAY("I've a bagful. Any more and I'd be stealing the beach."), [HAS('sand')]),
        I('hand', [POSE(STEP('kneel', 0.6), STEP('kneel', 0.9, ADD('sand'), SCORE('sand', 1), sound='scoop'), facing='right', then=[FACE_US, SAY("A bag of river sand. Gritty. It'd take the skin off a turnip.")])]), I('talk', SAY("Don't shift on my account.")),
        I('use_item', SAY("In the jar, it'd be a jar of sand. I've a bag for that, and the bag's not glass."), item='jar')], walk_to=G(212, 238, 'right'), look_range=False),
    obj('ferns', 'Ferns', "Ferns at the foot of the bridge.", *BOX(118, 136, 188, 178), [
        I('look', SAY("Ferns, and behind them a neat row of bones, sorted by size. He's tidy, I'll give him that.")), I('hand', SAY("I'd only disturb the filing.")), I('talk', SAY("Nobody home. Nobody left, anyway."))], walk_to=G(156, 204, 'up')),
    obj('rushes', 'Bulrushes', "Bulrushes, stiff as pokers.", *BOX(6, 164, 96, 262), [
        I('look', SAY("Bulrushes. There's a frog in there with a lot to say.")), I('hand', SAY("They come off all over you. I've been a cushion before.")), I('talk', [SAY("Evening. \"Croak,\" it says. If you say so."), *SFX('frog')])], walk_to=G(120, 214, 'left')),
    who('troll', 'Troll', "An enormous mossy troll under the arch, holding his jaw.", (306, 190), 'troll', [
        I('look', ADVANCE('troll_look', [PLAY_ANIM('troll', [1, 1, 0], 1.5), SAY("A troll, sat under the arch with his chin in his hand. He keeps poking one gold tooth with his tongue, wincing, and doing it again.")], SAY("There's moss on him older than Brindlemarch. And one gold tooth, and it's killing him."))),
        I('hand', [POSE(STEP('startle', 0.7), facing='right'), PLAY_ANIM('troll', [1, 0], 1.5), BY(TROLL, "Touch me and I'll have your arm for a toothpick. I need a toothpick.")]),
        I('talk', T_ASK, [F('met_troll')]), I('talk', [SF('met_troll'), TALK(BY(TROLL, "Toll."), SAY("Good evening. What is it?"), BY(TROLL, "It's toll. And it's not a good evening. It's this tooth."))]),
        I('use_item', [SF('met_troll'), POSE(STEP('offer', 0.5), STEP('offer', 0.8, REM('cloves'), SF('troll_numb'), sound='paper'), facing='right', then=[
            PLAY_ANIM('troll', [2, 3, 2, 3, 2, 3], 3), HIDE('troll'), SHOW('troll_chew'), *SFX('munch'), DELAY(2.6, [HIDE('troll_chew'), SHOW('troll_numb'), TALK(BY(TROLL, "Tastes like Christmath."), BY(TROLL, "I can't feel my face. Whose face is this?"), SAY("That's the idea. Say \"ah\"."))])])], item='cloves'),
        I('use_item', BY(TROLL, "You come at me with those pliers, I'll bite 'em. Not while I can feel it."), item='pliers'), I('use_item', BY(TROLL, "Pan. What's in it? Nothing? Then why're you showing me a pan."), item='skillet'), I('use_item', BY(TROLL, "Is that me? No wonder nobody visits."), item='skillet_bright'),
        I('use_item', BY(TROLL, "I'm a TROLL. I've got sand. I've got sand in places you haven't got."), item='sand'), I('use_item', SAY("Stop up a tooth that sore with wax, and he'd stop me up with a bridge."), item='wax')],
        sprite_kw=tk(0, sequence=[0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0], frame_rate=1.2), fallbacks={'use_item': [{'text': "\"That's not toll,\" says the troll.", 'react': {'frames': [1, 0], 'fps': 1.5}}, "He'd eat it, but it'd be on the wrong side.", "\"Does it stop teeth?\" It doesn't. \"Then no.\""]}, **troll_kw),
    who('troll_chew', 'Troll', "Mossback, chewing.", (306, 190), 'troll', [I('look', SAY("He's thinking about it with his whole face."))], visible=False, sprite_kw=tk(0, sequence=[2, 3], frame_rate=3), **troll_kw),
    who('troll_numb', 'Troll', "Mossback, numb and dreamy, with his mouth hanging open.", (306, 190), 'troll', [
        I('look', SAY("His eyes have gone two different ways, and his mouth's wide open. There's the tooth. There's my moment.")), I('hand', REACH('right', SAY("Not with my fingers. That's what pliers are for."))), I('talk', BY(TROLL, "Hullo, tinker. You're nice. You've got a nice hat.")),
        I('use_item', [SCORE('tooth', 4), PULL], item='pliers'), I('use_item', BY(TROLL, "Snip, snip. Hee hee."), item='snips')], visible=False, sprite_kw=tk(0, frame_when=[{'when': [], 'frame': 4}]),
        fallbacks={'use_item': ["He's too happy to care. It's the pliers I want.", "\"Pretty,\" says the troll, to the thing next to it.", "One job at a time. That tooth won't be numb for ever. Well, it might."]}, **troll_kw),
    who('troll_free', 'Mossback', "Mossback, a troll without a care.", (306, 190), 'troll', [
        I('look', SAY("Mossback. There's a gap where that tooth was, and he's whistling through it.")), I('hand', [REACH('right', SAY("We shake on it. I get my hand back, and all the fingers.")), PLAY_ANIM('troll_free', [6, 6, 5], 1.5)]),
        I('talk', [PLAY_ANIM('troll_free', [6, 6, 5], 1.5), BY(TROLL, "Something flew over. Shouting the time. Had the time WRONG. Off you go, tinker. Mind the step.")], [F('witch_gone')]),
        I('talk', ADVANCE('troll_after', BY(TROLL, "Go on over. Mind the step."), BY(TROLL, "She's not a neighbour. She borrowed a cup of children once. Didn't bring it back."), BY(TROLL, "I ate a pear. I ate a pear on BOTH sides."))),
        I('use_item', BY(TROLL, "I don't want it back. I'll be sick."), item='gold_tooth')], visible=False, sprite_kw=tk(0, sequence=[6, 5, 5, 5, 5, 5, 5, 5], frame_rate=0.7),
        fallbacks={'use_item': ["\"Keep it,\" says Mossback. \"You've paid.\"", "He holds it up to the gap in his teeth to see if it fits.", "\"Is that for me? You've done enough.\""]}, **troll_kw),
    still('troll_hand', "Troll's Hand", 'troll_hand', at=ARM, visible=False, layer='front', fade_in=0.1, filter='brightness(0.9)'),
    *creature('bridge_frog', 'Frog', "A frog on the bank.", G(140, 226), "A frog on the bank, looking at the river. It's jumped once already. You can tell by the look on its face.", "It leaps, and thinks better of the river halfway.", [SAY("\"Croak.\" That's more than I got from the mayor."), *SFX('frog')],
              sheet('sprites/frog.png', root=SCN, sequence=IDLE_SEQ['frog'], pass_through=False, hit_min=34, flip=True), stateless=True, flee=([G(116, 210), G(80, 232)], 0.8, 'right'), fly=sheet('sprites/frog_leap.png', root=SCN), size=(26, 24)),
]
bridge_hints = [
    H("Somebody large lives under that bridge. I should pass the time of day before I walk on his roof.", nudge="There's a bridge, and there's always somebody under a bridge."),
    H("It's his tooth that's the trouble. The cider-wife's sign says cloves are for the toothache.", [F('met_troll'), NHAS('cloves'), NF('troll_numb')], nudge="I read something about toothache, not an hour ago. Or no time at all ago."),
    H("The cloves, for his tooth.", [HAS('cloves'), NF('troll_numb')], nudge="I've a twist of something in my pocket that stops a tooth from minding."),
    H("He's numb. The pliers, now, before he can feel it.", [F('troll_numb'), NF('toll_paid')], nudge="He said not while he could feel it."),
    H("That sand's gritty enough for a gravestone, or a very sooty pan.", [F('toll_paid'), NHAS('sand')], nudge="There's something on that beach I'd be glad of later."),
    H("A gold tooth. There's a thief up in the bell loft who likes things that shine. And I should ask in the churchyard about witches.", [F('toll_paid'), HAS('gold_tooth'), HAS('sand')], nudge="One gold tooth. Who do I know with standards?"),
    H("Over the bridge to the fen, with a jar of seeds and a clean pan.", [F('toll_paid'), NHAS('gold_tooth'), HAS('sand'), NF('witch_gone')], nudge="The way's open. Have I got everything Absalom said?"),
    H("West, and home, before he frets himself out of the jar.", [HAS('jar_tick')], nudge="He wants his sister."),
]
