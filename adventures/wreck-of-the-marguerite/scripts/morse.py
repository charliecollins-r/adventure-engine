"""Morse on the hull, shared by the generator (build_adventure.py: the climax's hammer poses and Sully's tapping
sprite) and the sound (make_audio.py: tap_name.mp3), so the picture and the taps always spell the same letters.

International timing: a dot one unit, a dash three, one unit between the parts of a letter, three between letters.
"""
CODE = {'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....', 'I': '..',
        'J': '.---', 'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
        'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--', 'Z': '--..'}


def timeline(word):
    """[(kind, units)] in order: 'dot' (1), 'dash' (3), 'gap' (1, inside a letter) and 'space' (3, between letters).
    Nothing trails the last mark."""
    out = []
    for i, letter in enumerate(word.upper()):
        if i:
            out.append(('space', 3))
        for j, mark in enumerate(CODE[letter]):
            if j:
                out.append(('gap', 1))
            out.append(('dot', 1) if mark == '.' else ('dash', 3))
    return out


def units(word):
    return sum(n for _, n in timeline(word))
