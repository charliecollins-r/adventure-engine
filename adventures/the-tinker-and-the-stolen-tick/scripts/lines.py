"""The Tinker and the Stolen Tick: every voiced line, by clip, in one place. build_adventure.py says them, make_audio.py makes a stand-in
murmur for each (audio/voice/standin/<clip>.mp3, so the opening, the deaths and the win are paced and heard before the
real takes exist), and build_adventure.py checks that scripts/runbook.json's voice steps ask for exactly these words.
Reword a line here AND in that step; its recording (audio/voice/<clip>.mp3, by exact text) then goes silent until the
new take is recorded (make.py voices) and installed (make.py audio).
"""
STANDIN_DIR = 'audio/voice/standin'

# the hero's first words, said beat by beat as the opening lands in the study (a sequence whose beats wait for each voice)
OPENING = [
    ("intro_1", "Right. The study, the hall, the garden and the gate. And me, locked in the wrong end of it."),
    ("intro_2", "Somebody turned the key on me. There has to be another one in here somewhere."),
]

# the payoffs: the lines said where points are scored
DRAWER_KEY = "I slide the drawer open. A small brass key! Mine now."
DOOR_OPENS = "The key turns with a clunk, and the door swings open."
GATE_KEY = "Under the blue pot, just like the portrait said. A big iron key, cold as a fish."
GATE_OPENS = "The old lock grinds, gives, and the gate swings out onto the lane."

# the win card's line, in the hero's own words (Ground Rule 15: titled, voiced, first person)
WIN_LINE = "I'm out! Fresh air at last, and two keys heavier than when I started."

# the card's epilogue: one part by what the player did (clip, the flag that shows it or None for the other, words)
EPILOGUE = [
    ("win_rattled", "tried_door", "Next time I check the drawer before I rattle the door."),
    ("win_straight", None, "Straight to the drawer, like I had done it a hundred times."),
]

# the platform narrator: the opening's back story (setting.intro_scenes), the death card, the win card's last word
NARRATION = [
    ("intro_narr_01", "A house at the end of a lane, one grey afternoon."),
    ("intro_narr_02", "A young man of about twenty came to look round it. Nobody mentioned the locks."),
    ("intro_narr_03", "Then a door shut, a key turned, and footsteps went away down the lane."),
    ("intro_narr_04", "Which left the study, and one way out of it."),
]
DEATH_HATCH = "You went down the cellar steps in the dark. There were fewer of them than you thought. Look before you leap, and light before you look."
WIN_NARR = "And the house went back to waiting for the next visitor. It has a lot of keys."

HERO_LINES = dict(OPENING + [('drawer_key', DRAWER_KEY), ('door_opens', DOOR_OPENS), ('gate_key', GATE_KEY),
                             ('gate_opens', GATE_OPENS), ('win', WIN_LINE)] + [(c, t) for c, _, t in EPILOGUE])
NARRATOR_LINES = dict(NARRATION + [('death_hatch', DEATH_HATCH), ('win_narr', WIN_NARR)])
STANDIN = {**HERO_LINES, **NARRATOR_LINES}

# Everyone who speaks, by the `speaker` their lines carry ("hero": the hero's lines, which carry none; "narrator": the
# opening, the death cards and the win card's last word), and how they sound. runbook.json needs a voice step for each
# (build_adventure.py refuses one without), and make.py check lists any speaker with silent lines and no step
# (tools/advkit/runbook.py --coverage). Add a character here and a step there together.
SPEAKERS = {
    "hero": "the hero, a young man of about twenty: warm and curious, quietly wry, speaking to himself",
    "narrator": "the platform narrator, David: measured, unhurried, dry, warm and a little wry"
}
