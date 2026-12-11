[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/ddd121982/fridge-at-3am-one-image/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/ddd121982/fridge-at-3am-one-image/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

# One Image: The Fridge at 3 A.M.

A program that draws one picture of a fridge's secret 3 a.m. night life —
pure Python standard library, no assets, no network. The program itself
draws every pixel: a small rasterizer (rects, circles, ellipses, polygons,
lines, gradients) plus a PNG encoder built on `zlib` + `struct`.

## The joke

Three pickles are playing poker around a tiny table on the middle shelf —
cards on the felt, chip stacks at the elbows, one smug dealer, one happy
player, one worried player losing. Beside them a milk carton stands guard,
arms crossed, badge on, unimpressed. Up on the top shelf, a cake with one
big bite taken out of it stares back with wide innocent eyes, pretending
it was never touched. A jam jar watches from the corner; a little pickle
jar peeks from the bottom shelf. Warm fridge-bulb glow against dark blue
night edges. No words in the image — the food tells the story.

## Run it

```sh
python3 main.py
```

Writes one PNG to `/output/entry.png` (falls back to `./output/entry.png`
when `/output` is not writable): 1024×1024, well under the 1 MiB cap.
