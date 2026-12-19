# The vent maze: stand-in sounds

Made from code by `scripts/make_maze_audio.py` (tools/sfx.py recipes, mastered with `advkit.audio.master_array`).
Run `python3 adventures/the-harvest/scripts/make_maze_audio.py` to regenerate every file and this table; it is
deterministic and ends with a loudness check (exit 1 if a file is more than 1 LU off). No music, no paid services.
A real recording replaces any file at the same path (then take its row out of the script).

Beds are seamless loops for a view's `ambient_audio` (mono 96 kbps, -20 LUFS: about -29 heard at the player's bed
gain 0.35); effects are one-shots for `play_sound` (mono 128 kbps, -18 LUFS: about -24 heard at gain 0.5).

| File | Kind | Purpose | Length | LUFS |
|------|------|---------|-------:|-----:|
| `maze_duct_bed.mp3` | bed | Outer Ducts room bed: metal duct, distant airflow, the hull ticking, a far groan | 48.0 s | -20.4 |
| `maze_gut_bed.mp3` | bed | The Gut room bed: slow wet pulse, gurgles, drips, a breath in the walls | 48.0 s | -20.3 |
| `maze_core_bed.mp3` | bed | Purge Core room bed: deep hum, heartbeat-like double throb, nerve crackle | 40.0 s | -20.4 |
| `maze_heart_bed.mp3` | bed | The Purge Heart chamber: the fan blades sweeping past over a roar of gas | 24.0 s | -20.0 |
| `maze_purge_warning.mp3` | effect | Purge warning: a hiss building through the ducts over a rising moan | 3.6 s | -18.4 |
| `maze_purge_roar.mp3` | effect | Purge: scalding gas roaring through the duct, dying away (also a death sound) | 5.7 s | -18.4 |
| `maze_valve_squelch.mp3` | effect | A fleshy valve turned: wet suck, gristle creak, pop | 1.3 s | -18.0 |
| `maze_vesk_chitter_1.mp3` | effect | The Vesk chitters (variant 1: clicks and a rising chirp) | 0.7 s | -18.4 |
| `maze_vesk_chitter_2.mp3` | effect | The Vesk chitters (variant 2: lower, falling chirp) | 1.0 s | -18.0 |
| `maze_vesk_chitter_3.mp3` | effect | The Vesk chitters (variant 3: higher, longer) | 1.2 s | -18.0 |
| `maze_pod_clamps.mp3` | effect | Drop pod clamps release: three heavy bolts and a hydraulic sigh | 3.2 s | -18.1 |
| `maze_pod_launch.mp3` | effect | Drop pod launch: a thump, a rising roar, falling away | 5.0 s | -18.3 |
| `maze_siphon_die.mp3` | effect | Siphon beams dying: a falling electric whine that stutters out | 3.2 s | -18.4 |
