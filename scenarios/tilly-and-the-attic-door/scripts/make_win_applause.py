#!/usr/bin/env python3
"""The win sound: the scenario's own win sting with applause under it.

Reads the bare sting (audio/<base>, moved to audio/source/<base>) and audio/source/applause_jppi_stu.flac ("SW_DHBP_Applause_3" by jppi_Stu,
freesound.org/s/33564, CC BY 4.0; credited in metadata.credits and audio/CREDITS.md).
Writes audio/win_applause.mp3: the applause trimmed to 7 s with a 2.5 s fade, starting 0.3 s in,
levelled to sit under the sting, the mix mastered to about -18 LUFS. Run from the scenario folder.
Usage: python3 scripts/make_win_applause.py [base]   (default win.mp3)
"""
import subprocess, sys
from pathlib import Path

base = sys.argv[1] if len(sys.argv) > 1 else "win.mp3"
root = Path(__file__).resolve().parent.parent
src, out = root / "audio/source/applause_jppi_stu.flac", root / "audio/win_applause.mp3"
graph = ("[1:a]atrim=0:7,afade=t=in:d=0.4,afade=t=out:st=4.5:d=2.5,volume=-8dB,adelay=300|300[ap];"
         "[0:a][ap]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-18:TP=-1.5:LRA=11[out]")
# the bare sting is only an ingredient: it is kept in audio/source/ (the audio step writes it to audio/, this moves it)
sting = root / "audio" / base
kept = root / "audio/source" / base
if sting.exists():
    sting.replace(kept)
subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(kept), "-i", str(src),
                "-filter_complex", graph, "-map", "[out]", "-ar", "44100", "-b:a", "160k", str(out)], check=True)
print("wrote", out.relative_to(root))
