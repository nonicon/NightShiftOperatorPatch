# NightShiftOperatorPatch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/nonicon/NightShiftOperatorPatch/rank.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/nonicon/NightShiftOperatorPatch/reward.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A retro-futuristic mission patch for the autonomous night-shift AI operator:
a cream-shelled robot with a glowing teal visor, cradled by a mustard crescent
moon, ringed by an orange orbit with its own little satellite, and posted at a
console that reads 03:00 — coffee steaming, waveform live, stars out. Bold
silhouettes, a stitched cream rim and curved NIGHT SHIFT / OPERATOR lettering
keep the emblem readable at sleeve-patch size, in the spirit of space-agency
emblems and mid-century screen print.

## Run it

```sh
OUTPUT_DIR=/output python3 -P -s main.py
```

Writes `/output/entry.png` (1024x1024). Pure Python standard library: a small
2x-supersampling rasteriser with polygon, circle, ring and thick-stroke
primitives plus a hand-built stroke font for the curved lettering. No
third-party packages and no network access are required.
