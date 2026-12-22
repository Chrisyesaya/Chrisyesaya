"""Sets words in Archivo, the typeface of chrisyesaya.github.io.

Archivo is a variable font, so a word can be cut to the exact width it has to fill:
the letters get wider or narrower, and the length of the line stays the same.
"""
import io
import pathlib

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT = pathlib.Path(__file__).resolve().parent / "fonts" / "archivo.woff2"
WEIGHT = 850
NARROWEST, WIDEST = 62.0, 125.0
CAP_HEIGHT = 0.686  # of the font size


def _load():
    font = TTFont(FONT)
    font.flavor = None  # HarfBuzz reads plain TrueType, not WOFF2
    data = io.BytesIO()
    font.save(data)
    return hb.Face(data.getvalue())


FACE = _load()


def _shape(text, stretch, weight=WEIGHT):
    """Glyphs, their positions and the total length, in font units."""
    font = hb.Font(FACE)
    font.set_variations({"wght": weight, "wdth": stretch})
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    x, glyphs = 0, []
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        glyphs.append((info.codepoint, x))
        x += position.x_advance
    return font, glyphs, x


def fit(text, size, width):
    """The stretch that makes the text exactly this wide, and any letter spacing still needed."""
    scale = size / FACE.upem
    low, high = NARROWEST, WIDEST
    for _ in range(24):
        middle = (low + high) / 2
        if _shape(text, middle)[2] * scale < width:
            low = middle
        else:
            high = middle
    return low, (width - _shape(text, low)[2] * scale) / max(1, len(text) - 1)


def length(text, size, stretch, spacing=0, weight=WEIGHT):
    return _shape(text, stretch, weight)[2] * size / FACE.upem + spacing * (len(text) - 1)


def letters(text, size, x, y, stretch=NARROWEST, spacing=0, weight=WEIGHT, digits=1):
    """One SVG path per letter, already at its final size and place."""
    font, glyphs, _ = _shape(text, stretch, weight)
    scale = size / FACE.upem
    paths = []
    for i, (glyph, offset) in enumerate(glyphs):
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.{digits}f}".rstrip("0").rstrip(".") or "0")
        place = (scale, 0, 0, -scale, x + offset * scale + spacing * i, y)
        font.draw_glyph_with_pen(glyph, TransformPen(pen, place))
        if pen.getCommands():
            paths.append(pen.getCommands())
    return paths


def justified(text, size, x, y, width):
    return letters(text, size, x, y, *fit(text, size, width))
