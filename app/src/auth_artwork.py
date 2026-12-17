"""Responsive artwork for the three authentication screens.

Keep the photo proportional. Draw the two sides of the decorative footer as
one continuous band so no seam appears at the edge of the form.
"""

from functools import lru_cache
from math import pi, sin

from PIL import Image, ImageDraw, ImageOps

from config import ASSETS

SMOOTH = Image.Resampling.LANCZOS


@lru_cache(maxsize=1)
def clinic_photo():
    with Image.open(ASSETS / "clinic-hd.png") as source:
        return source.convert("RGB")


def _gradient(size, top, bottom):
    ramp = Image.linear_gradient("L").resize(size)
    return ImageOps.colorize(ramp, top, bottom)


def _border(width, height):
    """Antialias the curved edge at three samples per display pixel."""
    width, height = width * 3, height * 3
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    # A gentle S-curve follows the contour on the original design board.
    edge = [(round(width * (0.46 - 0.355 * sin(2 * pi * y / height - 0.94))), y) for y in range(height)]
    draw.polygon([(0, 0), *edge, (0, height)], fill=255)
    return mask.resize((width // 3, height // 3), SMOOTH)


def _diamonds(draw, x, y, radius, ink):
    # The repeating nested diamonds and crosses follow the reference motif.
    for i in range(9):
        cx = round(x + i * radius)
        if i % 2:
            r = round(radius * 0.53)
            for cy in (y - radius, y + radius):
                for dy in (-r, r):
                    draw.line([(cx - r, cy + dy), (cx, cy), (cx + r, cy + dy)], ink, round(radius * 0.18))
        else:
            for factor in (0.92, 0.32):
                r = round(radius * factor)
                draw.line(
                    [(cx - r, y), (cx, y - r), (cx + r, y), (cx, y + r), (cx - r, y)],
                    ink,
                    round(radius * 0.18),
                    joint="curve",
                )


def footer(width, height):
    # Geometry is expressed as a proportion of the window, independent of DPI.
    w, h = width * 2, height * 2
    band = _gradient((w, h), "#098D8A", "#005267")
    radius = max(5, round(min(h * 0.18, w * 0.024)))
    pattern = ImageDraw.Draw(band)
    _diamonds(pattern, round(radius * 0.76), round(h * 0.76), radius, "#1AB5AC")
    _diamonds(pattern, w - round(radius * 8.76), round(h * 0.81), radius, "#10A79F")
    canvas = Image.new("RGBA", (w, h))
    for layer, paint in enumerate(("#81E19D", "#49D0BD", "#DCFCF5", None)):
        outline = []
        for x in range(w):
            t = x / w
            # The pattern disappears near the center to leave space for the form.
            left = max(0, 1 - (t / 0.505) ** 2) ** 2
            right = max(0, 1 - ((1 - t) / 0.42) ** 2) ** 2
            a, b = [(0.91, 0.51), (0.78, 0.82), (0.71, 0.62), (0.65, 0.57)][layer]
            outline.append((x, round(h * (1.03 - a * left - b * right))))
        polygon = [(0, h), *outline, (w, h)]
        if paint:
            ImageDraw.Draw(canvas).polygon(polygon, fill=paint)
        else:
            clip = Image.new("L", (w, h))
            ImageDraw.Draw(clip).polygon(polygon, fill=255)
            canvas.paste(band, (0, 0), clip)
    return canvas.resize((width, height), SMOOTH)


def backdrop(width, height, dark=False, clearance=None):
    """Produce a single background at the actual viewport pixel dimensions."""
    bg = "#122D3D" if dark else "#FFFFFF"
    full = Image.new("RGB", (width, height), bg)
    panel = max(10, round(min(width * 0.405, height * 0.82)))
    curve = max(3, round(panel * 0.202))
    # Keep the white cross and the entrance in view on both wide and tall screens.
    photo = ImageOps.fit(clinic_photo(), (panel, height), method=SMOOTH, centering=(0.52, 0.48))
    mask = _border(curve, height)
    full.paste(photo, (0, 0))
    # The pale green edge is separate from the photograph.
    start = panel - curve
    outer = Image.new("RGB", (curve, height), bg)
    accent = _gradient(
        (curve, height), "#B1EEE8" if not dark else "#468A92", "#52CDB8" if not dark else "#168681"
    )
    outer.paste(accent, (0, 0), mask)
    inner = Image.new("L", (curve, height), 0)
    inner.paste(mask, (-round(curve * 0.16), 0))
    outer.paste(photo.crop((start, 0, panel, height)), (0, 0), inner)
    full.paste(outer, (start, 0))
    # Leave room for a tall sign-up form, including any validation message.
    depth = max(10, round(min(height * 0.165, width * 0.108, height if clearance is None else clearance)))
    wave = footer(width, depth)
    full.paste(wave, (0, height - depth), wave)
    return full
