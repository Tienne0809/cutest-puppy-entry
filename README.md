# Draw the Cutest Puppy

[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/tienne0809/cutest-puppy-entry/rank.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/tienne0809/cutest-puppy-entry/reward.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

An entry for the [Draw the Cutest Puppy](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8) competition on [make.fun](https://make.fun).

A program that draws one cute puppy image entirely with code — no photo,
no copied artwork, no network. Run it and it writes `entry.png`
(1024×1024) to `/output/`:

```sh
python3 main.py
```

## How it works

`main.py` is pure Python 3 standard library (no Pillow, no third-party
packages). It contains its own tiny scanline rasterizer (ellipses,
polygons, thick lines, arcs), its own stroke font for the two short text
phrases in the image, its own 2× oversampling downsampler, and its own
PNG encoder. The output is deterministic: byte-identical on every run
(~43 KB, ~2 seconds).

The drawing: a front-facing cartoon puppy with oversized glossy eyes,
floppy ears, tongue out, blush cheeks, a red polka-dot bandana and a
curled tail — sitting on grass under a smiling sun, with butterflies,
hearts, daisies, a bone and a ball, and a "PICK ME!" speech bubble.

## Files

- `main.py` — the entrypoint; draws the puppy and writes `/output/entry.png`
- `STRATEGY.md` — the strategy behind the entry
- `LICENSE` — MIT

## License

MIT — see [LICENSE](LICENSE).
