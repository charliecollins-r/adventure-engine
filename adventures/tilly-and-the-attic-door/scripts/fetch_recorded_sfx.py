"""Fetch Tilly's recorded sounds from ElevenLabs sound generation, one take each, as declared in
scripts/recorded_sfx.json: raw takes to audio/source/sfx/<name>.mp3, credits to audio/source/sfx/credits.log
(tools/advkit/soundgen.py does the work; a sound with a take is never fetched again). Spends credits, so it is not
part of `make.py audio`: run it by hand from the adventure folder, then `make.py audio` masters the takes.

    python3 scripts/fetch_recorded_sfx.py [name ...]     # no names = every missing take
    python3 scripts/fetch_recorded_sfx.py --redo name    # a plainly wrong take: fetch it again (counted)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import soundgen

if __name__ == '__main__':
    soundgen.main(['--spec', 'scripts/recorded_sfx.json', '--raw', 'audio/source/sfx', *sys.argv[1:]])
