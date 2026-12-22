"""A small kit for pixel art that moves.

A scene is a stack of tiny drawings, each a few pixels wide, enlarged with hard edges.
GitHub shows it as an <img>, so there is no script inside: everything that moves is a
CSS animation, and most of them move in steps, the way old games did.
"""
import base64
import io
import pathlib

from PIL import Image, ImageDraw

import lettering

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
SIZE = 4  # one drawn pixel is 4 x 4 on the page

# the evening the whole page is painted in
NIGHT, NAVY, SLATE, STEEL = "#0b1420", "#101b2b", "#2f4453", "#4c6576"
CREAM, PAPER, FOG = "#fff1d6", "#f3ead8", "#9aa7ad"
GOLD, AMBER, ORANGE, RUST, BRICK = "#ffc861", "#ffb45e", "#ff8a4c", "#c9592b", "#a5604a"
MINT, LEAF, MOSS = "#7fd1b9", "#4f8a5b", "#356b48"
LAMP, SUN = "#ffd584", "#ffe7a8"
OAK, OAK_EDGE, OAK_SHADE = "#4a2c1f", "#a8683f", "#6e4329"
FUR, FUR_STRIPE = "#e9a15b", "#c57a38"

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))  # ordered dithering


def rgb(colour):
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))


def canvas(width, height):
    image = Image.new("RGBA", (width, height))
    return image, ImageDraw.Draw(image)


def block(width, height, colour):
    return Image.new("RGBA", (width, height), colour)


def sprite(rows, palette):
    """A drawing written as text: one character is one pixel, a dot is nothing."""
    image = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter in palette:
                image.putpixel((x, y), rgb(palette[letter]) + (255,))
    return image


def dithered(width, height, stops):
    """A sky. stops: [(row, colour)]; between two colours their pixels are mixed instead of blended."""
    image = Image.new("RGB", (width, height))
    for y in range(height):
        i = max(i for i, (row, _) in enumerate(stops) if row <= y)
        (top, upper), (bottom, lower) = stops[i], stops[min(i + 1, len(stops) - 1)]
        share = (y - top) / max(1, bottom - top)
        for x in range(width):
            image.putpixel((x, y), rgb(lower if share > (BAYER[y % 4][x % 4] + 0.5) / 16 else upper))
    return image


class Scene:
    def __init__(self, width, height, label):
        """Width and height in drawn pixels. The label is what a screen reader says."""
        self.width, self.height, self.label = width, height, label
        self.css, self.defs, self.body, self.films = "", [], [], 0

    def add(self, markup):
        self.body.append(markup)

    def style(self, css):
        if css not in self.css:
            self.css += css

    def put(self, image, x=0, y=0, motion="", extra=""):
        """Places a drawing. motion: the CSS class that moves it."""
        data = io.BytesIO()
        image.save(data, "PNG", optimize=True)
        code = base64.b64encode(data.getvalue()).decode()
        kind = f' class="{motion}"' if motion else ""
        self.add(
            f'<image{kind} x="{x * SIZE:g}" y="{y * SIZE:g}" width="{image.width * SIZE}" height="{image.height * SIZE}" '
            f'{extra}href="data:image/png;base64,{code}"/>'
        )

    def film(self, images, x, y, seconds, start=0.0):
        """A few drawings shown one after another, for ever."""
        self.films += 1
        name, count = f"q{self.films}", len(images)
        end = 100 / count
        self.style(f"@keyframes {name}{{0%,{end - 0.01:.2f}%{{opacity:1}}{end:.2f}%,to{{opacity:0}}}}")
        for i, image in enumerate(images):
            delay = i * seconds / count - seconds + start
            play = f"animation:{name} {seconds:g}s step-end {delay:.2f}s infinite"
            self.put(image, x, y, extra=f'opacity="{int(i == 0)}" style="{play}" ')

    def words(self, text, x, y, pixel, colour):
        """Pixel letters. pixel: how large one pixel of the letters is on the page; y is the line they stand on."""
        self.add(f'<path fill="{colour}" d="{lettering.pixel_letters(text, x, y, pixel)}"/>')

    def save(self, name):
        width, height = self.width * SIZE, self.height * SIZE
        rounded = f'<clipPath id="frame"><rect width="{width}" height="{height}" rx="12"/></clipPath>'
        calm = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
        ASSETS.mkdir(parents=True, exist_ok=True)
        (ASSETS / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{self.label}"><style>image{{image-rendering:pixelated}}{self.css}{calm}</style>'
            f'<defs>{rounded}{"".join(self.defs)}</defs><g clip-path="url(#frame)">{"".join(self.body)}</g></svg>\n'
        )
