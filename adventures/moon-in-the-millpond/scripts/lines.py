"""The Moon Fell in the Millpond: the lines said out loud, by clip. build_adventure.py says them, make_audio.py makes a
stand-in murmur for any that has no recording yet (audio/voice/standin/<clip>.mp3, so the opening and the win are
paced the same either way), and scripts/voice_takes.json holds the recorded takes. Reword a line here and its
recording (attached by exact text, audio/voice/voices.json) goes silent until a new take is installed.

Only these lines are voiced (a budget of 500 ElevenLabs credits, casting included): the opening, the heron's receipt,
the Moon's thanks for the honey, and the win. Every other line is read on screen.
"""
STANDIN_DIR = 'audio/voice/standin'

# the opening: said beat by beat as the pond fades in. It sets the stakes (the Moon is in the pond, not the sky) and
# the goal (get her back up before morning), never the method.
OPENING = [
    ("intro_1", "Mister Hob's snoring like a millstone, and I've only come out for kettle water."),
    ("intro_2", "Oh my stars. That's the Moon. She's sitting in our millpond."),
]

# the payoffs, each in the voice of whoever says it
RECEIPT = "Toll received: one fish. Your receipt, madam. The Moon is released from salvage."
HONEY_CURED = "Mm. Sweet as a summer hive. The hiccups are gone, dear, every one of them."
WIN_LINE = ("Up she went, smiling all the way, and the stars came back to keep her company. Mister Hob slept through "
            "the whole thing. In the morning he wanted to know who had been at his honey.")

STANDIN = dict(OPENING + [('receipt', RECEIPT), ('honey_cured', HONEY_CURED), ('win', WIN_LINE)])
SPEAKER_OF = {'receipt': 'heron', 'honey_cured': 'moon'}

# Everyone who speaks, by the `speaker` their lines carry ("hero": Tamsin's lines, which carry none), and how they
# sound. runbook.json has a voice step for each; make.py check lists any speaker with silent lines and no step.
SPEAKERS = {
    "hero": "Tamsin, a miller's apprentice of fourteen: bright, quick, warm, a little breathless, a soft country accent",
    "Moon": "the Moon: an old, sleepy, kindly grandmother, slow and warm, faintly grand",
    "Sir Gideon": "Sir Gideon the heron: a pompous, precise old gentleman clerk, dry and nasal",
    "Mister Hob": "the miller, asleep: an old man mumbling in his sleep",
    "Frog": "a pond frog: only croaks",
}
