#!/usr/bin/env python3
"""The opening's second scene (Dec 28 2026, the owner's go): Grandpa setting the colour lock on the round door, a mug
of cocoa in his hand. One Gemini picture made by the agent (scripts/prompts/pictures.json: the prompt, the attic
painting and the win card's painting attached), kept as it came in backgrounds/raw/intro_grandpa_lock.png and written
here, unchanged but for the format, to backgrounds/intro_grandpa_lock.webp, which setting.intro_scenes shows."""
import os
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(SCN, 'backgrounds', 'raw', 'intro_grandpa_lock.png')
out = os.path.join(SCN, 'backgrounds', 'intro_grandpa_lock.webp')
Image.open(src).convert('RGB').save(out, 'WEBP', quality=90, method=6)
print(os.path.relpath(out, SCN), Image.open(out).size)
