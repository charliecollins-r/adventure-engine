"""Follow the Water: the lines that matter most, by clip: the opening, the climax and the win. build_adventure.py says
them, make_audio.py makes a stand-in murmur for each (audio/voice/standin/<clip>.mp3, so the opening and the climax are
paced and heard before the real takes exist), and VOICE_PLAN ranks every line worth recording for the owner's credit
budget. Reword a line here; its recording (audio/voice/voices.json, by exact text) then goes silent until re-recorded.
"""
STANDIN_DIR = 'audio/voice/standin'

# the opening: under the Cub's wing, said beat by beat as the clearing fades in
OPENING = [
    ("intro_1", "Still here. The Cub's up in the trees, I'm under her wing... and nothing's broken that I can feel."),
    ("intro_2", "Nobody knows where I came down. The mail isn't missed till Thursday."),
    ("intro_3", "Pruitt's rules, then. Water, fire, get found. And when you're lost, follow the water downhill."),
]

# the climax, on the gravel bar
SMOKE_LINE = "Green leaves on a hot fire. White smoke, straight up. Somebody look this way."
LAUNCH_LINE = "An engine. A launch, coming round the bend. He's slowing. He's looking at the smoke, not at me."
FLASH_LINE = "Arm out, two fingers in a V, the launch between them. Tilt the mirror till the spot of light sits on him."
BOATMAN_LINE = "¡Ey! ¡La señora del humo! Hold on, I'm coming in!"

# the win card's line, in her own words
WIN_LINE = ("Water, fire, get found. Sergeant Pruitt would have given me a passing grade, and a lecture about the "
            "lighter.")

# the narrator's closing line under hers on the win card (David, the platform narrator, Follow the Water first: owner, Dec 19 2026)
WIN_NARRATOR = "And that is how Nell Ferris followed the water out of the Maya Mountains. Thank you for flying with her."

STANDIN = dict(OPENING + [('smoke', SMOKE_LINE), ('launch', LAUNCH_LINE), ('flash', FLASH_LINE), ('win', WIN_LINE)])

SPEAKERS = {
    "hero": "Nell Ferris, a 1950s bush pilot in her thirties: clear, warm, dry-humoured American, neutral diction",
    "tito": "Don Tito, an old chiclero in his sixties: warm, slow, clear English with a light Central American "
            "Spanish accent",
    "boatman": "the launch's boatman: one line shouted across the water, a man in his fifties, Central American",
}

# What to record first, ranked (characters counted when the generator runs: build_adventure.py prints the plan).
# (rank, speaker, clip, text)
VOICE_PLAN = [
    *[(1, 'hero', c, t) for c, t in OPENING],
    (2, 'hero', 'smoke', SMOKE_LINE), (2, 'hero', 'launch', LAUNCH_LINE), (2, 'hero', 'flash', FLASH_LINE),
    (3, 'hero', 'win', WIN_LINE),
    (4, 'boatman', 'boatman', BOATMAN_LINE),
]
