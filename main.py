#!/usr/bin/env python3
"""Draw the Cutest Puppy -- one chibi puppy, drawn entirely with code.

Only Pillow primitives are used: ellipses, polygons, rounded rectangles,
arcs and lines, plus semi-transparent layers for soft shadow / highlight.
The output is fully deterministic: no randomness, no network, no clock.

Run:  python3 main.py        -> writes /output/entry.png (1024x1024)
"""

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024
OUT = "/output/entry.png"

# ---- palette ---------------------------------------------------------------
CREAM = (255, 246, 236)      # main fur
FUR_LIGHT = (255, 252, 247)  # muzzle / belly highlight
TAN = (224, 170, 112)        # ears, eye patch, tail
TAN_DARK = (198, 140, 84)    # inner ear
BROWN = (96, 64, 44)         # outlines / paw lines
DARK = (56, 40, 30)          # pupils
PINK = (244, 150, 160)       # nose / bow
PINK_DEEP = (232, 118, 136)  # nose shade
TONGUE = (250, 158, 172)     # tongue
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(size, top, bottom):
    """Smooth top-to-bottom gradient, one horizontal line per row."""
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    h = size[1]
    for y in range(h):
        d.line([(0, y), (size[0], y)], fill=lerp(top, bottom, y / (h - 1)))
    return img


def soft_glow(img, box, color, alpha, blur):
    """Paint a soft blurred ellipse of `color` onto img (in place)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"),
              (0, 0))


def vignette(img, strength=52):
    """Gently darken the corners with a blurred radial mask."""
    mask = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-220, -220, W + 220, H + 220], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(180))
    dark = Image.new("RGB", img.size, (122, 66, 44))
    base = Image.composite(img, dark, mask)
    # blend only part-way so the darkening stays subtle
    out = Image.blend(img, base, strength / 255.0 * 1.6)
    img.paste(out, (0, 0))


def rounded_triangle(d, p1, p2, p3, fill):
    """A triangle with soft corners: polygon + a disc at each vertex."""
    d.polygon([p1, p2, p3], fill=fill)
    r = 9
    for (x, y) in (p1, p2, p3):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def draw_ear(img, side):
    """One long floppy ear, drawn on its own layer and rotated outward.

    side: -1 for the left ear, +1 for the right ear.
    Returns the ear layer and its paste position (x, y).
    """
    assert side in (-1, 1), "ear side must be -1 (left) or +1 (right)"
    ear = Image.new("RGBA", (340, 460), (0, 0, 0, 0))
    de = ImageDraw.Draw(ear)
    de.ellipse([60, 20, 280, 440], fill=TAN)
    de.ellipse([95, 70, 245, 390], fill=TAN_DARK)
    de.ellipse([120, 110, 220, 340], fill=TAN)
    ear = ear.rotate(28 * side, resample=Image.BICUBIC, expand=False)
    x = 178 if side < 0 else 506
    return ear, (x, 250)


def draw_eye(d, cx, cy=468):
    """One huge glossy chibi eye centred at (cx, cy).

    White sclera ring, dark pupil, two white highlights, lash line and
    two tiny outer lashes. Radius is fixed so both eyes always match.
    """
    assert 0 < cx < W and 0 < cy < H, "eye centre must be inside the canvas"
    r_out, r_in = 64, 54
    assert r_in < r_out, "pupil must fit inside the sclera ring"
    # white sclera ring
    d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=WHITE)
    # dark glossy pupil
    d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=DARK)
    # big main highlight
    d.ellipse([cx - 34, cy - 44, cx - 2, cy - 12], fill=WHITE)
    # small secondary sparkle
    d.ellipse([cx + 8, cy + 10, cx + 26, cy + 28], fill=WHITE)
    # upper lash line
    d.arc([cx - 66, cy - 70, cx + 66, cy + 62], start=200, end=340,
          fill=BROWN, width=7)
    # two tiny lashes at the outer corner
    outer = cx + 58 if cx > 512 else cx - 58
    direction = 1 if cx > 512 else -1
    d.line([(outer, cy - 20), (outer + 16 * direction, cy - 32)], fill=BROWN,
           width=6)
    d.line([(outer, cy - 2), (outer + 18 * direction, cy - 6)], fill=BROWN,
           width=6)


def main():
    # ---- background: warm cream-to-peach gradient + glow + vignette -------
    img = vertical_gradient((W, H), (255, 233, 214), (255, 204, 178))
    soft_glow(img, (180, 120, 844, 780), (255, 250, 238), 90, 120)
    soft_glow(img, (700, 700, 1024, 1024), (255, 190, 160), 60, 100)

    d = ImageDraw.Draw(img, "RGBA")

    # ---- soft ground shadow ------------------------------------------------
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    ds.ellipse([330, 896, 700, 952], fill=(120, 70, 40, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    img.paste(Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- tail: a tapered curl attached to the body's right side -----------
    # sample many overlapping discs along a quadratic curve so the taper
    # stays smooth (a few big discs would read as beads on a string)
    p0 = (646, 810)
    p1 = (740, 790)
    p2 = (750, 700)
    for i in range(25):
        t = i / 24
        qx = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        qy = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        r = 27 - 19 * t
        fill = CREAM if t > 0.88 else TAN
        d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=fill)

    # ---- body: small, sitting ----------------------------------------------
    d.ellipse([372, 690, 652, 930], fill=CREAM)          # body
    d.ellipse([432, 740, 592, 920], fill=FUR_LIGHT)       # belly
    d.ellipse([452, 700, 572, 760], fill=TAN)             # chest patch

    # ---- floppy ears (drawn on their own layers, then rotated) ------------
    for side in (-1, 1):
        ear, pos = draw_ear(img, side)
        img.paste(ear, pos, ear)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- head: big chibi head ----------------------------------------------
    d.ellipse([232, 228, 792, 712], fill=CREAM)
    # tan patch over the left eye
    d.ellipse([292, 300, 486, 486], fill=TAN)
    # hair tuft on top: soft rounded puffs, no sharp corners
    d.ellipse([466, 192, 524, 244], fill=TAN)
    d.ellipse([496, 168, 558, 240], fill=CREAM)
    d.ellipse([532, 188, 586, 242], fill=CREAM)
    # soft top-of-head highlight
    d.ellipse([380, 250, 640, 330], fill=(255, 255, 255, 46))

    # ---- eyes: huge, round, glossy -----------------------------------------
    for cx in (392, 632):
        draw_eye(d, cx)

    # ---- blush cheeks -------------------------------------------------------
    d.ellipse([296, 552, 380, 596], fill=(248, 170, 175, 110))
    d.ellipse([644, 552, 728, 596], fill=(248, 170, 175, 110))

    # ---- muzzle, nose, mouth, tongue ---------------------------------------
    d.ellipse([408, 528, 616, 668], fill=FUR_LIGHT)
    # pink nose, rounded triangle
    rounded_triangle(d, (472, 528), (552, 528), (512, 578), PINK)
    d.ellipse([486, 532, 512, 552], fill=(255, 255, 255, 110))  # nose shine
    # mouth: two small curves under the nose
    d.arc([472, 566, 512, 606], start=10, end=170, fill=BROWN, width=6)
    d.arc([512, 566, 552, 606], start=10, end=170, fill=BROWN, width=6)
    # tiny open mouth with a peeking tongue
    d.ellipse([488, 596, 536, 632], fill=(120, 60, 55))
    d.ellipse([492, 606, 532, 640], fill=TONGUE)
    d.line([(512, 610), (512, 636)], fill=PINK_DEEP, width=3)

    # ---- front paws ----------------------------------------------------------
    for cx in (448, 576):
        d.ellipse([cx - 46, 852, cx + 46, 928], fill=CREAM)
        d.ellipse([cx - 46, 852, cx + 46, 884], fill=(255, 255, 255, 60))
        d.line([(cx - 14, 884), (cx - 14, 916)], fill=BROWN, width=5)
        d.line([(cx + 14, 884), (cx + 14, 916)], fill=BROWN, width=5)

    # ---- little pink bow on the right ear -----------------------------------
    bx, by = 700, 330
    d.polygon([(bx, by), (bx - 52, by - 26), (bx - 52, by + 26)], fill=PINK)
    d.polygon([(bx, by), (bx + 52, by - 26), (bx + 52, by + 26)], fill=PINK)
    d.ellipse([bx - 14, by - 14, bx + 14, by + 14], fill=PINK_DEEP)

    # ---- vignette ------------------------------------------------------------
    vignette(img)

    img.save(OUT, format="PNG")
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
