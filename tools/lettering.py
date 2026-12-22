"""Turns words into outlines, so they look the same on every device.

Two typefaces: Jersey 10 for everything drawn in pixels, Archivo for the badges.
"""
import io
import pathlib

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONTS = pathlib.Path(__file__).resolve().parent / "fonts"
CAP_HEIGHT = 0.686  # of the size, in Archivo
GRID = 75  # font units in one pixel of Jersey 10


def _load(name):
    font = TTFont(FONTS / name)
    font.flavor = None  # HarfBuzz reads plain TrueType, not WOFF2
    data = io.BytesIO()
    font.save(data)
    return hb.Face(data.getvalue())


ARCHIVO, JERSEY = _load("archivo.woff2"), _load("jersey10.ttf")


def _shape(face, text, **variations):
    """The font, its glyphs with their positions, and the total length, in font units."""
    font = hb.Font(face)
    font.set_variations(variations)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    x, glyphs = 0, []
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        glyphs.append((info.codepoint, x + position.x_offset))
        x += position.x_advance
    return font, glyphs, x


def _draw(font, glyph, scale, x, y, digits):
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else str(round(v)))
    font.draw_glyph_with_pen(glyph, TransformPen(pen, (scale, 0, 0, -scale, x, y)))
    return pen.getCommands()


def letters(text, size, x, y, spacing=0, **variations):
    """Archivo. variations: wght and wdth."""
    font, glyphs, _ = _shape(ARCHIVO, text, **variations)
    scale = size / ARCHIVO.upem
    return "".join(_draw(font, g, scale, x + at * scale + spacing * i, y, 2) for i, (g, at) in enumerate(glyphs))


def length(text, size, spacing=0, **variations):
    return _shape(ARCHIVO, text, **variations)[2] * size / ARCHIVO.upem + spacing * (len(text) - 1)


def pixel_letters(text, x, y, pixel):
    """Jersey 10, with each of its pixels exactly this large."""
    font, glyphs, _ = _shape(JERSEY, text)
    scale = pixel / GRID
    return "".join(_draw(font, g, scale, x + at * scale, y, 1) for g, at in glyphs)


def pixel_stops(text):
    """Where each letter starts and where the last one ends, in pixels of the font."""
    _, glyphs, end = _shape(JERSEY, text)
    return [at / GRID for _, at in glyphs] + [end / GRID]
