"""The Light at Halfmoon Ledge: the lines Amos says out loud, by clip. build_adventure.py says them, make_audio.py makes a
stand-in murmur for any that has no recording yet (audio/voice/standin/<clip>.mp3, so the opening and the win are
paced the same either way), and scripts/voice_takes.json holds the recorded takes. Reword a line here and its
recording (attached by exact text, audio/voice/voices.json) goes silent until a new take is installed.

These are the lines staged by clip name. Since Dec 20 2026 every one of Amos's lines is voiced (recast as "Grampa
Werthers - Old & Cranky", scripts/voice_takes.json), not only these; the catch-alls with {item}/{object} in them stay
captions.
"""
STANDIN_DIR = 'audio/voice/standin'

# the opening: said beat by beat as the room fades in (a sequence whose beats wait for each voice). It sets the
# stakes (a ship steering for a dark light) and the clock (that ship); what the lamp needs is found upstairs.
OPENING = [
    ("intro_1", "Mm. Dozed off over my letter to the Board."),
    ("intro_2", "And the light's out up top. Wick burned to a stub, the can run dry."),
    ("intro_3", "There's a schooner out past the ledge, steering for a light that isn't there."),
]
# (intro_4, "New wick, full can, dry match. Then ninety-one steps.", was cut on Dec 17 2026 when the lamp room was
# added: what the lamp needs is now found upstairs, from the lamp and the log, not told. Its raw take stays in
# audio/voice/source/intro_4.mp3.)

# the payoffs
KEY_FOUND = ("Page fourteen. And sealed inside it, a brass key. "
             "Haskell hid the key in the very rule that says where it's kept.")
CAT_JUMPS = "Eighteen pounds of cat hits the floor like a dropped sea bag."

# the win card's line, in his own words (Ground Rule 15: titled, voiced, first person)
WIN_LINE = ("The lamp caught on the first match. Out past the ledge, the schooner's lantern swung hard to port, and "
            "away. In the morning I finished my letter to the Board. I left out the part about the key.")

STANDIN = dict(OPENING + [('key_found', KEY_FOUND), ('cat_jumps', CAT_JUMPS), ('win', WIN_LINE)])

# Everyone who speaks, by the `speaker` their lines carry ("hero": the hero's lines, which carry none), and how they
# sound. runbook.json has a voice step for each (its "speaker"); make.py check lists any speaker with silent lines and
# no step (tools/advkit/runbook.py --coverage).
SPEAKERS = {
    "hero": "an old Maine lighthouse keeper in his sixties: gravelly, dry, unhurried, a Down East drawl, wry under pressure"
}
