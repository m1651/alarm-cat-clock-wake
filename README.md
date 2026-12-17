# World's Worst Alarm Clock: Wake the Cat

[![make.fun competition](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/m1651/alarm-cat-clock-wake/rank.svg)](https://make.fun/leaderboard)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/m1651/alarm-cat-clock-wake/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A caption-free cartoon, drawn entirely in code: a frantic alarm clock
rings its bells, clashes cymbals and blasts a trumpet straight at a
huge orange cat — which sleeps on in total bliss, one paw clamped over
its ear, dreaming of a fish. No text, letters or numbers anywhere in
the picture.

## How to run

```sh
python3 main.py
```

Pure Python standard library only (a hand-rolled rasteriser plus a
`zlib`/`struct` PNG writer — no Pillow or numpy). The scene is rendered
at twice the final size and downsampled for smooth edges. It writes a
1024×1024 PNG to `/output/entry.png`, falling back to `entry.png`
beside the script when `/output` is unavailable.
