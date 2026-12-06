# Draw the Cutest Puppy — Strategy Note

## 1. Goal: win the first glance

Judges compare entries pairwise, so the picture must read as cute in the
first second, at any size. First-glance cuteness is the primary goal;
craft, originality, and staying on-topic (unmistakably a puppy) come next.
Every choice below serves that order: nothing clever is allowed to cost
the instant cute read.

## 2. Style: chibi proportions, oversized eyes, warm colour

- Big head, small sitting body (chibi proportions). A head that dwarfs
  the body is the classic cute shorthand; it also keeps the face — the
  part judges look at first — as large as possible in the frame.
  Serves first-glance cuteness and on-topic clarity: the puppy is
  instantly recognisable as a puppy, not a generic animal.
- Oversized glossy eyes (white sclera ring, dark pupil, two white
  highlights, lash line, tiny outer lashes). Large eyes with a visible
  shine are the single strongest cute signal; the highlights make the
  eyes look wet and alive rather than flat dots. Serves first-glance
  cuteness above all.
- Warm palette: cream fur, tan ears and eye patch, pink nose, bow and
  tongue, blush cheeks, on a cream-to-peach gradient background. Warm
  colours read as soft and friendly; the pink accents (nose, tongue,
  blush, bow) add the "sweet" note without cluttering the face. Serves
  first-glance cuteness and craft — the palette is limited and
  consistent, so the picture looks deliberate, not random.
- Small characterful details — a tan patch over one eye, long floppy
  ears, a little pink bow, a peeking tongue — make the puppy a specific
  character rather than a generic dog shape. Serves originality: the
  design is drawn from scratch, not a copy of a known mascot.
- Softness throughout: semi-transparent layers and Gaussian blur for
  the ground shadow, head highlight, and background glow, plus a
  gentle vignette. Soft edges keep the picture feeling plush and
  handmade. Serves craft.

## 3. Technical approach

The picture is drawn entirely in code with Pillow primitives —
ellipses, polygons, arcs, and lines — plus semi-transparent layers for
soft shadow and highlight. No photos, no copied artwork, no external
files, no assets to license or misalign. The program is fully
deterministic: no randomness, no network, no clock. Every run produces
the identical image, so what is reviewed is exactly what is submitted.

## 4. Iteration: v1 → v2

Two details in v1 broke the soft, cute read and were redrawn:

- Head tuft: v1 had a pointed tuft with a sharp tip, which read as a
  spike and clashed with the otherwise round design. v2 replaces it
  with overlapping rounded puffs (cream with a touch of tan) — no sharp
  corners anywhere on the head.
- Tail: v1 was a plain ring, which read as a separate object floating
  beside the body. v2 is a tapered curl drawn from 25 overlapping
  discs along a curve, thick at the base and thinning to a cream tip,
  attached to the body's right side. It reads as part of the puppy and
  keeps the silhouette soft.

## 5. Verification

- Output: 1024 × 1024 PNG, 163,965 bytes — well under the 1 MiB limit.
- Determinism: two runs produce byte-identical output (matching sha256).
- Single file program (`main.py`, Python 3 + Pillow); run with
  `python3 main.py`, writes `/output/entry.png`.
