[![make.fun · u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/chuen4802-rgb/cutest-puppy-draw/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/chuen4802-rgb/cutest-puppy-draw/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

# Draw the Cutest Puppy

A program that draws one chibi puppy entirely with code and writes it to
`/output/entry.png`.

## How the picture is drawn

Only Pillow primitives are used — no photos, no copied artwork, no external
files:

- **Background** — a warm cream-to-peach vertical gradient, a soft blurred
  glow behind the puppy, and a gentle vignette that darkens the corners.
- **Puppy** — a big-head / small-body chibi sitting pose, drawn from
  ellipses, polygons, arcs and lines:
  - a huge round head with a tan patch over the left eye and a soft
    rounded hair tuft on top (overlapping cream puffs with a touch of
    tan, no sharp corners);
  - two long floppy ears, each drawn on its own layer and rotated outward;
  - oversized glossy eyes (white sclera ring, dark pupil, two white
    highlights, lash line and tiny outer lashes);
  - pink blush cheeks, a small pink triangle nose with a shine spot, a
    tiny open mouth with a peeking pink tongue;
  - a small sitting body with a chest patch, a tapered tail curling up
    from the body's right side with a cream tip, and two front paws
    with toe lines;
  - a little pink bow on the right ear.
- **Softness** — semi-transparent layers plus Gaussian blur give the ground
  shadow, the head highlight and the background glow their soft edges.

The program is fully deterministic: no randomness, no network, no clock.
Every run produces the same image.

## Run

```sh
python3 main.py
```

Requires Python 3 with Pillow (`pip install Pillow`). Writes
`/output/entry.png` (1024x1024 PNG, well under the 1 MiB limit).

## License

MIT — see `LICENSE`.
