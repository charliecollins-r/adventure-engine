"""The Witch's Parlour: the one place where time never stopped. Sootkin, the bell jar, the Stillwater."""
from .shared import *

MANTEL = lambda x: SPOT('pluck', x, 116, 'left', floor_y=220)
JAR_AT = MANTEL(192)
def LEAVE(*then): return [TRAVERSE([G(56, 218), G(52, 206)], 0.6, 'walk', facing='left', fade_out=0.35, hide_at_end=True, then=list(then))]
OUT = LEAVE(VIEW('garden', at=G(372, 214)[:2]))
from .garden import STANDOFF, UNARMED
DOORSTEP = TALK(SAY("She'd not look up for me. She'll look up for that ticking."), SAY("If she sees me, I'll want something better than a sooty pan between us."), deeds=[SF('door_warned'), FACE_US])
READY = TALK(SAY("She'd not look up for me. She'll look up for that ticking."), SAY("Let her. I've a clean pan on my back, and it's aching to be looked in."), deeds=[SF('door_ready'), FACE_US])

AGE = SEQ(BEAT(HIDE('bell_jar'), SHOW('bell_jar_empty'), CUE('flash', color=[255, 226, 130]), CUE('shake', shake=6), POSE(STEP('aging', 3.9, sound='tick_roar'), facing='right', then=[
    DIE('Old Before His Time', "A whole kingdom's worth of ticking, all at once. You were twenty. Then you were ninety. Then you were tidy. Tock did say: not with your ears open. Stop them up with something first.")])), locked=True)
SNATCH = SEQ(BEAT(POSE(STEP('pluck', 0.6, sound='tick_swell'), STEP('startle', 0.5), STEP('grey', 1.4, CUE('shake', shake=3)), facing='left')), BEAT(FACE_US, SAY("I only touched it. The noise went through me like a cold spoon, and I've gone grey at the edges. It's gone off now. Not with my ears open, she said."), wait=2.1), locked=True)
LIFT = SEQ(
    BEAT(POSE(STEP('ears', 1.3, sound='squish'), facing='left'), SAY("A thumb of wax in each ear first.")),
    BEAT(POSE(STEP('pluck', 0.7), STEP('pluck', 1.3, HIDE('bell_jar'), SHOW('bell_jar_empty'), SF('jar_open'), SCORE('lift', 2), CUE('flash', color=[255, 226, 130]), CUE('shake', shake=4), sound='tick_roar'), facing='left'), after_voice=True, wait=0.3),
    BEAT(*RUN('tick_run', (189, 100), [(250, 60), (360, 90), (420, 200), (300, 210), (190, 150), (226, 86)], 3.0, facing='right', then=[HIDE('tick_run'), SHOW('tick')]), *SFX('tick_zip'), wait=1.4),
    BEAT(FACE_US, SAY("Out it all goes, up the chimney. I take the wax out. Tick, tick, tick, tick. Is that all you are?"), wait=3.3), locked=True)
HISS = [PLAY_ANIM('cat', [2, 2, 2], 1.6), *SFX('hiss')]
NO_CAT = [SF('cat_met'), *HISS, TALK(BY(WITCH, "Sootkin? What is it, precious?"), SAY("I stand very still, and try to look like a hat stand. That cat's got to be seen to first."))]

parlour = [
    obj('parlour_out', 'Way Out', "The door, and the garden.", *BOX(16, 54, 82, 206), [
        I('look', SAY("She's out there with her back to the house, counting. Four thousand and something."), [F('witch_counting')]), I('look', SAY("Sunset, a white fence, and nobody in the path.")),
        *[I(v, [*LEAVE(VIEW('garden', at=G(373, 208)[:2], walk_in=False), *STANDOFF)], [HAS('jar_tick'), F('witch_counting'), HAS('skillet_bright'), F('door_ready')]) for v in ('move', 'hand')],
        *[I(v, READY, [HAS('jar_tick'), F('witch_counting'), HAS('skillet_bright')]) for v in ('move', 'hand')],
        *[I(v, [*LEAVE(VIEW('garden', at=G(373, 208)[:2], walk_in=False), *UNARMED)], [HAS('jar_tick'), F('witch_counting'), F('door_warned')]) for v in ('move', 'hand')],
        *[I(v, DOORSTEP, [HAS('jar_tick'), F('witch_counting')]) for v in ('move', 'hand')],
        *[I(v, OUT) for v in ('move', 'hand')], I('talk', SAY("Still counting? ...Still counting."))], color=NAV_COLOR, walk_to=G(58, 220, 'left'), look_range=False, exit_arrow='left'),
    obj('gilt', 'Gilt Frame', "A big gilt frame, hung back to front.", *BOX(130, 14, 212, 74), [
        I('look', [SF('saw_mirrors'), SAY("A great gold frame with its face to the wall. It isn't a painting. You don't nail a painting in.")]), I('hand', SAY("Too high, and nailed every inch.")), I('talk', SAY("I know you're a mirror. It's all right. I shan't tell her."))], walk_to=G(176, 222, 'up'), look_range=False),
    obj('mirrors', 'Nailed Mirrors', "Three mirrors, nailed up back to front.", *BOX(256, 40, 356, 94), [
        I('look', [SF('saw_mirrors'), SAY("Three mirrors, nailed to the wall back to front. She'll have the frames in the house, but not the faces.")]),
        *[x for v, it in (('hand', None), ('use_item', 'pliers')) for x in (I(v, SAY("She's painted the glass black, and then nailed it up for good measure. Three hundred years of not looking. Still, anything'll do for a mirror, if it takes a shine."), [F('lore_mirror'), NHAS('skillet_bright')], item=it), I(v, SAY("She's painted the glass black, then nailed it up for good measure. Three hundred years of not looking."), item=it))],
        I('talk', SAY("What did you say to her, the last time she asked?"))], walk_to=G(306, 236, 'up'), look_range=False),
    obj('fireplace', 'Fireplace', "A bright fire in a brick hearth.", *BOX(134, 118, 212, 210), [
        I('look', SAY("A fire that's actually burning. I'd forgotten how much they move about.")), I('hand', SAY("Warm. Properly warm, and getting warmer. I've missed things getting anything.")), I('talk', SAY("Crackle, it says. First sensible word I've had all evening.")),
        I('use_item', [POSE(STEP('scatter', 0.7), STEP('scatter', 0.7, {'type': 'transform_item', 'item': 'jar_seeds', 'into': 'jar'}, sound='fizz'), facing='left', then=[FACE_US, SAY("Up they go, fizz, all in gold. She'll never miss that lot. And I've my jar back.")])], item='jar_seeds'), I('use_item', SAY("Iron's never minded a fire. It's the soot I'm trying to be rid of."), item='skillet')], walk_to=G(222, 222, 'left'), look_range=False),
    still('fire', 'Fire', 'fire', layer='floor'),
    obj('pail', 'Ash Pail', "A tin pail of ash and a scrubbing brush.", *BOX(82, 164, 136, 210), [
        I('look', SAY("Ash. Every hearth has one. Gritty, too."), [F('door_warned'), HAS('skillet'), NHAS('sand')]), I('look', SAY("Ash. Every hearth has one.")), I('hand', SAY("I've cleaned enough hearths to leave this one alone.")), I('talk', SAY("Ashes. We all come to it. Not yet, though.")),
        I('use_item', [POSE(STEP('scour', 2.4, sound='scour'), STEP('scour', 1.2, REM('skillet'), ADD('skillet_bright'), SCORE('skillet', 3), sound='scour'), facing='right', then=[FACE_US, SAY("Ash and elbow. Gran used to say you could see your face in this pan. You can. It's got soot on it, but it's mine.")])], item='skillet')], walk_to=G(98, 226, 'up')),
    obj('clock', 'Mantel Clock', "A small wooden clock on the mantel, ticking.", *BOX(212, 80, 240, 108), [
        I('look', SAY("A mantel clock, and it's going. Nothing in this house ever stopped. She's kept a bit of time back for herself.")), I('hand', SAY("It's in good order. I've no quarrel with it.")), I('talk', SAY("Tick, says the clock. The big jar talks right over it."))], walk_to=G(236, 224, 'left')),
    who('cat', 'Sootkin', "A black cat on the mantel, watching.", (140, 109), 'sootkin', [
        I('look', SAY("A cat as black as a boot, lying along the mantel right by that jar. He hasn't blinked since I came in, and it's not because he's stopped.")), I('hand', NO_CAT), I('talk', [SAY("Puss, puss. His ears go flat. He knows what I am."), *HISS]),
        I('use_item', [POSE(STEP('pluck', 0.6), STEP('pluck', 0.8, REM('catmint'), HIDE('cat'), SHOW('cat_happy'), SF('cat_happy'), SCORE('cat', 2), sound='purr'), facing='left', then=[FACE_US, SAY("One sniff, and over he goes, all four feet in the air. There's nobody guarding anything now but me.")])], item='catmint'),
        I('use_item', [SAY("Wax a cat? I've got ears to keep."), *HISS], item='wax')], size=(80, 70), sprite_kw={'sequence': [0, 0, 0, 0, 1, 0, 0], 'frame_rate': 1.2, 'hit_min': 50}, walk_to=MANTEL(150), look_range=False,
        fallbacks={'use_item': [{'text': "He looks at it until I put it away.", 'react': {'frames': [1, 0], 'fps': 2}}, "He isn't a cat who takes things from strangers. Not things like that.", "His tail says no."]}),
    who('cat_happy', 'Sootkin', "Sootkin, upside down and purring.", (140, 109), 'sootkin', [I('look', SAY("Upside down, eyes shut, with a sprig of catmint on his nose. If she asks, he saw nothing.")), I('hand', [SAY("I tickle his stomach. Nobody loses a finger. It's that good, catmint."), *SFX('purr')]), I('talk', SAY("Not for Sootkin, it said. Our secret."))],
        size=(80, 60), visible=False, sprite_kw={'sequence': [3, 3, 4, 4], 'frame_rate': 1.4, 'hit_min': 46}, walk_to=MANTEL(150), look_range=False, fallbacks={'use_item': ["He's got everything he's ever wanted.", "He purrs at it. He'd purr at a brick.", "I think he's asleep. I think he's asleep and enjoying it."]}),
    who('bell_jar', 'Bell Jar', "A glass bell jar with something bright rushing round inside it.", (189, 109), 'bell_jar', [
        I('look', SAY("There he is. A bright little spark going round and round the glass, and a roar coming off it like hail on a tin roof. That's a whole kingdom's evening in there.")),
        I('hand', NO_CAT, [NF('cat_happy')]), *WARNED('jar_warned', [SNATCH], [AGE], when=[F('cat_happy')], verb='hand'),
        I('talk', SAY("Hold on, small friend. Your sister sent me. He goes faster.")), I('use_item', NO_CAT, [NF('cat_happy')], item='wax'), I('use_item', LIFT, item='wax'), I('use_item', SAY("One jar at a time. I've to get him out of hers before he goes in mine."), item='jar'),
        I('use_item', SAY("Crack the glass, and it'd all come out at once. No."), item='pliers')], size=(54, 90), sprite_kw={'hit_min': 50, 'filter': 'none'}, walk_to=JAR_AT, look_range=False),
    who('bell_jar_empty', 'Empty Bell Jar', "The bell jar, empty.", (189, 109), 'bell_jar_empty', [I('look', SAY("Empty. It rings a bit, if you listen.")), I('hand', SAY("I set it straight. No sense being rude about it.")), I('talk', SAY("Nobody in."))], size=(54, 90), visible=False, sprite_kw={'hit_min': 40}, walk_to=JAR_AT, look_range=False),
    still('tick_run', 'The Tick', 'tick', at=(189, 100), visible=False, layer='front', filter='none'),
    who('tick', 'The Tick', "The Tick, dancing on top of the mantel clock.", (226, 86), 'tick', [
        I('look', SAY("A bright brass spark with legs, dancing on top of the clock. He's no bigger than a button, and he can't keep still. Well, no. He wouldn't be much use if he could.")), I('hand', SAY("Quick! He's through my fingers and back before I've shut them. Something with a lid, Tock said.")), I('talk', SAY("Your sister wants you. He stops. For one tick. Then he's off again, twice as fast.")),
        I('use_item', [POSE(STEP('jar_up', 0.7), STEP('jar_up', 0.3, HIDE('tick'), {'type': 'transform_item', 'item': 'jar', 'into': 'jar_tick'}, SF('have_tick'), SCORE('tick', 1), sound='cork'), STEP('jar_on', 1.6), facing='left', then=[FACE_US, SAY("Got you! In you go, and on with the lid. He looks at me through the glass, and he's grinning. I think that's his only face.")])], item='jar'),
        I('use_item', SAY("It's full of dandelion. He'd sneeze. I'd best tip them out first: there's a good fire."), item='jar_seeds'), I('use_item', SAY("He'd be round the ball and off it before it landed."), item='ball'), I('use_item', SAY("I'm not pliering a person."), item='pliers')],
        size=(40, 50), visible=False, sprite_kw={'hit_min': 52, 'filter': 'none', 'frame_rate': 8}, walk_to=G(252, 224, 'left'), look_range=False),
    obj('cauldron', 'Cauldron', "A cauldron of something green and very still, with a tag on it.", *BOX(260, 118, 324, 216), [
        I('look', [SF('read_stillwater'), CLOSEUP('closeups/label_stillwater.png'), SAY("\"Stillwater. One sip stops a body.\" It's a well-labelled house, for a wicked one.")]),
        *WARNED('sip_warned', [SEQ(BEAT(POSE(STEP('lift', 0.8, sound='bubble'), STEP('startle', 0.7), facing='right')), BEAT(FACE_US, SAY("One sniff, and my eyelids stick. I have to push them up with a finger. I step back a good long way."), wait=1.5), locked=True)],
                [SEQ(BEAT(POSE(STEP('sip', 1.6, sound='slurp'), facing='down'), SAY("Well. Just a drop.")), BEAT(POSE(STEP('stone', 2.4, CUE('flash', color=[170, 230, 190]), sound='freeze'), facing='down', then=[DIE("A Moment's Refreshment", "\"The Tinker, Thirsty.\" Artist unknown. Pigeons have since given it mixed reviews. The label said one sip, and the label was right. Do leave the green ones alone.")]), after_voice=True, wait=0.3), locked=True)], verb='hand'),
        I('talk', SAY("Hubble. It doesn't bubble back. No, there it goes.")), I('use_item', SAY("One jar, and I've better plans for it."), item='jar'), I('use_item', SAY("That pan's for my face, not my supper."), item='skillet_bright'), I('use_item', SAY("I'd have a pan that never burns, and never does anything else."), item='skillet')], walk_to=G(252, 226, 'right'), look_range=240),
    still('bubbles', 'Bubbles', 'cauldron_bubbles', layer='floor'),
    obj('armchair', 'Armchair', "A high-backed plum armchair.", *BOX(332, 116, 424, 228), [
        I('look', SAY("Her chair. The cushion's still warm. Three hundred years in the one seat, and not a spring gone.")), I('hand', SAY("I'll stand. I've read stories.")), I('talk', SAY("Don't get up. It doesn't."))], walk_to=G(348, 246, 'up'), look_range=False),
    obj('knitting', 'Knitting', "A basket of green wool, and something half knitted.", *BOX(402, 170, 452, 244), [
        I('look', SAY("It's a shroud, or it's a jumper. It's got four sleeves. I don't want to meet who it's for.")), I('hand', SAY("I'd only drop a stitch, and somewhere she'd feel it.")), I('talk', SAY("Knit one, hex one.")), I('use_item', SAY("One snip and it's all undone. It'd take her a hundred years to find out who."), item='snips')], walk_to=G(420, 256, 'up')),
    obj('dresser', 'Dresser', "A dresser of plates and labelled bottles.", *BOX(424, 22, 480, 166), [
        I('look', SAY("\"Eyes, newt.\" \"Eyes, other.\" \"Marmalade.\" I'd not trust the marmalade.")), I('hand', SAY("I've a rule about bottles in witches' houses. It's a short rule.")), I('talk', SAY("Newt? Sorry. Force of habit."))], walk_to=G(430, 256, 'up'), look_range=260),
    obj('rug', 'Rug', "A braided rug.", *BOX(150, 226, 330, 268), [I('look', SAY("Braided out of old waistcoats. There's a red velvet stripe I think I know.")), I('hand', SAY("I lift a corner. Floor. Good.")), I('talk', SAY("You must be tired."))], walk_to=G(240, 238, 'down'), look_range=False),
]
parlour_hints = [
    H("The glass jar on the mantel. That's him. There's a cat on guard, though.", nudge="I can hear him from here. So could anybody."),
    H("That cat wants catmint. There's a bed of it outside, and it'll need snipping.", [NF('cat_happy'), NHAS('catmint')], nudge="He'd sell his soul, Absalom said. Did."),
    H("The catmint, for Sootkin.", [HAS('catmint'), NF('cat_happy')], nudge="I've something in my pocket he isn't allowed."),
    H("Not with my ears open. There's a slab of beeswax on the chandler's stall, back at the fair.", [F('cat_happy'), NHAS('wax'), NF('jar_open')], nudge="Tock warned me about that jar. What stops an ear?"),
    H("Wax in my ears, and then the jar.", [F('cat_happy'), HAS('wax'), NF('jar_open')], nudge="Don't open her jar with your ears open."),
    H("The jam jar, over the Tick, and on with the lid.", [F('jar_open'), NF('have_tick')], nudge="Something with a lid. He's quick."),
    H("I want that pan bright before I go out there. Sand would do it, or anything gritty.", [F('have_tick'), HAS('skillet')], nudge="She'll look up for the ticking. What'll she see?"),
    H("Out of the door, with the pan where I can reach it.", [F('have_tick'), HAS('skillet_bright')], nudge="I'm as ready as I'm going to be."),
]
