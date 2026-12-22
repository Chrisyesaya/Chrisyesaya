"""Puts the pictures in assets/ together. The words of the profile live in README.md, not here.

    pip install -r tools/requirements.txt
    python tools/cloth.py       only when the cloth, the name or the thread changes
    python tools/build.py
"""
import json
import re

import lettering
import thread
from svg import ASSETS, EASE, HERE, RENDERS, SHEETS, THEMES, Picture, image, number

EASED = f"animation-timing-function:{EASE}"
STILL = "transform:none"


def paths(shapes, attributes=lambda i: ""):
    return "".join(f'<path{attributes(i)} d="{d}"/>' for i, d in enumerate(shapes))


# ---------- the name ----------

LOOP = 16  # seconds, for the cloth and for the line under the name
ROLES = [
    "SOFTWARE ENGINEER",
    "WEB APPLICATIONS",
    "MOBILE APPS",
    "BACKEND & APIS",
    "SQL DATABASES",
    "SYSTEM INTEGRATION",
]


def hero(theme):
    # Two pictures on a desktop, laid out around the introduction, and one on a phone.
    first = Picture(846, 170, theme)
    draw_name(first, "hero-a", [("CHRISTOPHER", 164, -3, 146, 846)])
    first.save(f"name-{theme}")

    rest = Picture(460, 340, theme)
    draw_name(rest, "hero-b", [("YESAYA", 133.4, 0, 103, 458), ("SUSANTO", 133.4, 0, 207.5, 458)])
    draw_roles(rest, 1.5, 261.5, 58.4, 457)
    rest.save(f"name-2-{theme}")

    phone = Picture(320, 272, theme)
    rows = (("CHRISTOPHER", 50), ("YESAYA", 102), ("SUSANTO", 154))
    draw_name(phone, "hero-m-a", [(word, 62, 0, y, 319) for word, y in rows])
    draw_roles(phone, 1, 193, 40.6, 317.5)
    phone.save(f"name-m-{theme}")


def draw_name(picture, render, lines):
    """The cloth, and a name that comes up out of it once and then stays."""
    ink = picture.colour["ink"]
    everything = f'<rect width="{picture.width}" height="{picture.height}" fill="#fff"/>'
    picture.mask("cloth", picture.film(f"{render}-{picture.theme}", LOOP))
    picture.mask("dry", everything + picture.film(f"{render}-ink-{picture.theme}", LOOP))
    picture.flood(ink, "cloth")

    picture.css += "@keyframes rise{from{transform:translateY(var(--depth))}}"
    picture.css += f".rise{{animation:rise 1.5s {EASE} backwards}}"
    picture.add(f'<g mask="url(#dry)" fill="{ink}">')
    for row, (text, size, x, y, width) in enumerate(lines):
        picture.defs.append(
            f'<clipPath id="row{row}"><rect x="-20" y="{number(y - size)}" '
            f'width="{picture.width + 40}" height="{number(size + 2.5)}"/></clipPath>'
        )
        delay = lambda i: f' class="rise" style="animation-delay:{number(0.1 + row * 0.12 + i * 0.035, 2)}s"'
        shapes = lettering.justified(text, size, x, y, width)
        picture.add(f'<g clip-path="url(#row{row})" style="--depth:{number(size * 0.24)}px">{paths(shapes, delay)}</g>')
    picture.add("</g>")


def draw_roles(picture, x, y, size, width):
    """One line, one length, six readings. The letters change width so the line never does."""
    cap = size * lettering.CAP_HEIGHT
    picture.defs.append(
        f'<clipPath id="roles"><rect x="{number(x - 4)}" y="{number(y - cap - 3)}" '
        f'width="{number(width + 8)}" height="{number(cap + 6)}"/></clipPath>'
    )
    above, below = (f"transform:translateY({sign}{number(cap + 8)}px)" for sign in ("-", ""))
    first_stays = 4
    others_stay = (LOOP - first_stays - 1) / (len(ROLES) - 1)

    picture.add(f'<g clip-path="url(#roles)" fill="{picture.colour["ink"]}">')
    for i, text in enumerate(ROLES):
        if i == 0:
            leave, enter = first_stays, LOOP - 1
            frames = [(0, STILL), (leave, f"{STILL};{EASED}"), (leave + 0.8, above)]
            frames += [(enter - 0.01, above), (enter, f"{below};{EASED}"), (enter + 0.9, STILL)]
        else:
            enter = first_stays + others_stay * (i - 1)
            leave = enter + others_stay
            frames = [(0, below), (enter + 0.1, f"{below};{EASED}"), (enter + 1, STILL)]
            frames += [(leave, f"{STILL};{EASED}"), (leave + 0.8, above)]
        name = picture.animate(frames, LOOP, extra="animation-fill-mode:both!important;")
        delay = lambda j: f' class="{name}" style="animation-delay:{number(j * 0.018, 3)}s"'
        shapes = lettering.justified(text, size, x, y, width)
        picture.add(f'<g{" class=" + chr(34) + "moving" + chr(34) if i else ""}>{paths(shapes, delay)}</g>')
    picture.add("</g>")


# ---------- one thread through every layer ----------

SEAMS = json.loads((SHEETS / "sheets.json").read_text())
DOWN, UP, BOXES = SEAMS["down"], SEAMS["up"], SEAMS["box"]  # where the thread passes each sheet
IDLE_DRIFT = (-3, 2.5, -2.5, 3, -2)  # pixels, one per sheet


def layers(theme):
    """Five sheets of silk and one request: down through every layer, and the answer back up."""
    seconds, step, tap = 12, 0.52, 0.8
    bottom = len(BOXES) - 1
    going_down = [tap + 0.25 + step * i for i in range(len(BOXES))]
    turned = going_down[bottom] + 0.85
    coming_up = [turned + step * (bottom - i) for i in range(len(BOXES))]

    picture = Picture(440, 690, theme)
    ink, under, signal = (picture.colour[k] for k in ("ink", "under", "signal"))
    picture.css += (
        ".under,.thread,.light{fill:none;stroke-linecap:round}"
        f".under{{stroke:{under};stroke-width:5;opacity:{0.55 if theme == 'dark' else 0.8}}}"
        f".thread{{stroke:{ink};stroke-width:2}}.light{{stroke:{signal};stroke-width:3.2}}"
    )

    def stitch(d, start, end, length):
        """A piece of thread, and the light that runs along it."""
        picture.add(f'<path d="{d}" class="under"/><path d="{d}" class="thread"/>')
        for size, opacity in ((46, 0.45), (18, 1)):
            hidden, gone = f"stroke-dashoffset:{size}", f"stroke-dashoffset:{number(-length)}"
            run = picture.animate([(0, hidden), (start, hidden), (end, gone)], seconds)
            dash = f'stroke-dasharray="{size} 999" stroke-dashoffset="{size}"'
            picture.add(f'<path d="{d}" class="light {run}" opacity="{opacity}" {dash}/>')

    for i in range(bottom, -1, -1):  # from the bottom sheet up, so the ones above cover the thread
        arrives, returns = (tap if i == 0 else going_down[i]), coming_up[i]
        box = BOXES[i]
        drift = [(0, STILL), (seconds / 2, f"transform:translateY({IDLE_DRIFT[i]}px)"), (seconds, STILL)]
        dip = [(0, STILL), *give_way(arrives)]
        if returns - arrives >= 1.2:
            dip += give_way(returns)
        drifts, dips = picture.animate(drift, seconds, "ease-in-out"), picture.animate(dip, seconds)
        picture.add(f'<g class="{drifts}"><g class="{dips}">')

        if i == bottom:
            (x0, y0), (x1, y1) = DOWN[i], UP[i]
            stitch(f"M{x0} {number(y0)}V636C{x0} 684 {x1} 684 {x1} 640V{number(y1)}", going_down[i], turned, 300)
        picture.add(image(SHEETS / f"{theme}-{i}.webp", *box))
        light_up(picture, f"a{i}", box, arrives, 0.9, seconds)
        light_up(picture, f"b{i}", box, returns, 2.6 if i == 0 else 0.9, seconds)

        if i == 0:
            knot(picture, *DOWN[0], tap, 0.5, seconds)  # the tap
            knot(picture, *UP[0], returns, 3, seconds)  # the answer
        else:
            (x, y), above = DOWN[i], DOWN[i - 1][1]
            stitch(f"M{x} {number(above + 6)}V{number(y)}", going_down[i - 1], going_down[i], y - above)
            (x, y), above = UP[i], UP[i - 1][1]
            stitch(f"M{x} {number(y)}V{number(above + 6)}", coming_up[i], coming_up[i - 1], y - above)
        picture.add("</g></g>")
    picture.save(f"layers-{theme}")


def give_way(moment):
    """A sheet dips a little when the request goes through it."""
    pushed = "transform:translateY(4px);animation-timing-function:ease-out"
    return [(moment, f"{STILL};{EASED}"), (moment + 0.16, pushed), (moment + 1.1, STILL)]


def light_up(picture, name, box, moment, lasts, seconds):
    """The light the request throws on one sheet, rendered as a pass of its own."""
    x, y, width, height = (number(v) for v in box)
    full = moment + 0.10
    glow = picture.animate(
        [(0, "opacity:0"), (moment - 0.06, "opacity:0"), (full, "opacity:1"),
         (full + lasts * 0.35, "opacity:.9"), (full + lasts, "opacity:0")], seconds,
    )  # fmt: skip
    picture.mask(name, image(SHEETS / f"{picture.theme}-{name}.webp", *box))
    colour = picture.colour["signal"]
    rect = f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{colour}" mask="url(#{name})"/>'
    picture.add(f'<g class="{glow}" opacity="0">{rect}</g>')


def knot(picture, x, y, moment, lasts, seconds):
    ink, under, signal = (picture.colour[k] for k in ("ink", "under", "signal"))
    small = "opacity:0;transform:scale(.15)"
    ring = picture.animate(
        [(0, small), (moment, small), (moment + 0.08, f"opacity:1;transform:scale(.3);{EASED}"),
         (moment + 1.3, "opacity:0;transform:scale(1)")],
        seconds, extra="transform-box:fill-box;transform-origin:center;",
    )  # fmt: skip
    lit = picture.animate(
        [(0, "opacity:0"), (moment, "opacity:0"), (moment + 0.1, "opacity:1"),
         (moment + lasts, "opacity:1"), (moment + lasts + 0.7, "opacity:0")], seconds,
    )  # fmt: skip
    top = number(y - 1.5)
    picture.add(
        f'<ellipse class="{ring}" cx="{x}" cy="{y}" rx="46" ry="23" fill="none" '
        f'stroke="{signal}" stroke-width="1.6" opacity="0"/>'
        f'<ellipse cx="{x}" cy="{number(y - 0.5)}" rx="5.6" ry="4.4" fill="{under}" opacity=".6"/>'
        f'<ellipse cx="{x}" cy="{top}" rx="4" ry="3.2" fill="{ink}"/>'
        f'<ellipse class="{lit}" opacity="0" cx="{x}" cy="{top}" rx="4.4" ry="3.6" fill="{signal}"/>'
    )


# ---------- what I build ----------


def line(theme, mobile):
    """One line draws all of it. A request runs along it, and each piece stays lit for a moment."""
    seconds, run = 14, 12.2
    name, size, draw = ("line-m", (320, 476), thread.mobile) if mobile else ("line", (846, 268), thread.desktop)
    path, details = draw()
    length = path.length
    picture = Picture(*size, theme)
    ink, signal, spark = (picture.colour[k] for k in ("ink", "signal", "spark"))

    picture.mask("cloth", image(RENDERS / f"{name}-{theme}.webp", 0, 0, *size))
    picture.flood(ink, "cloth")

    glints = sorted(RENDERS.glob(f"{name}-glint-*.webp"))
    each = run / len(glints)
    peak, end = (number(k * each / seconds * 100, 3) for k in (1, 2))
    picture.css += f"@keyframes glint{{0%{{opacity:0}}{peak}%{{opacity:1}}{end}%,to{{opacity:0}}}}"
    picture.css += f".glint{{animation:glint {seconds}s linear infinite}}"
    frames = (
        f'<g class="glint" opacity="0" style="animation-delay:{number((i - 1) * each, 2)}s">{image(file, 0, 0, *size)}</g>'
        for i, file in enumerate(glints)
    )
    picture.mask("glints", "".join(frames))
    picture.flood(signal, "glints", opacity=1 if theme == "dark" else 0.55)

    picture.css += (
        "path{fill:none;stroke-linecap:round;stroke-linejoin:round}"
        f".thread{{stroke:{ink};stroke-width:2.1}}.lit{{stroke:{signal};stroke-width:2.3}}"
    )
    picture.defs.append(f'<path id="thread" d="{path.to_svg()}"/>')
    picture.add(f'<g class="thread"><use href="#thread"/>{paths(d.to_svg() for d in details)}</g>')

    starts = [path.distance_to(mark) / length * run for mark in path.marks] + [run]
    for mark, start, end in zip(path.marks, starts, starts[1:]):
        piece = path.section(mark)
        size_ = number(piece.length)
        hidden, drawn = f"stroke-dashoffset:{size_};opacity:1", "stroke-dashoffset:0;opacity:1"
        lit = picture.animate(
            [(0, hidden), (start, hidden), (end, drawn), (min(end + 0.5, seconds - 0.1), drawn),
             (min(end + 1.7, seconds), "stroke-dashoffset:0;opacity:0")], seconds,
        )  # fmt: skip
        dash = f'stroke-dasharray="{size_} {number(piece.length + 9)}" stroke-dashoffset="{size_}"'
        picture.add(f'<path class="lit {lit}" d="{piece.to_svg()}" {dash}/>')

    for dash, colour, width, opacity in ((26, signal, 4.2, 0.55), (7, spark, 4.6, 1)):  # the request itself
        travel = [(0, f"stroke-dashoffset:{dash}"), (run, f"stroke-dashoffset:{number(-length)}")]
        picture.add(
            f'<use href="#thread" class="{picture.animate(travel, seconds)}" stroke="{colour}" stroke-width="{width}" '
            f'opacity="{opacity}" stroke-dasharray="{dash} {number(length + 99)}" stroke-dashoffset="{dash}"/>'
        )
    picture.save(f"{name}-{theme}")


# ---------- tech stack: the logo on each key. Its name is real text in the README ----------

PAINTED = json.loads((HERE / "logos" / "bounds.json").read_text())  # painted area of each logo, 0 to 1
ON_DARK = {  # logos that would disappear on a dark page: black turns to bone, MySQL gets its lighter blue
    "threejs": None,
    "express": None,
    "framer": None,
    "githubcopilot": None,
    "mysql": ("#00618A", "#2a9fc9"),
}


def key(name, theme):
    source = (HERE / "logos" / f"{name}.svg").read_text()
    left, top, width, height = (float(v) for v in re.search(r'viewBox="([^"]+)"', source).group(1).split())
    logo = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", source, flags=re.S)
    if theme == "dark" and ON_DARK[name]:
        logo = logo.replace(*ON_DARK[name])

    x0, y0, x1, y1 = PAINTED[name]
    painted_width, painted_height = (x1 - x0) * width, (y1 - y0) * height
    scale = min(30 / painted_width, 25 / painted_height)
    x = 6 - scale * (left + x0 * width)
    y = 7 + (25 - scale * painted_height) / 2 - scale * (top + y0 * height)
    picture = Picture(125, 48, theme)
    move = f"translate({number(x, 2)} {number(y, 2)}) scale({scale:.5f})"
    picture.add(f'<g transform="{move}" fill="{picture.colour["ink"]}">{logo}</g>')
    picture.save(f"tech/{name}{'-dark' if theme == 'dark' else ''}")


# ---------- how I work ----------


def numeral(value, theme, mobile):
    """A large number, its foot in the cloth. The space below it keeps the text beside it in one column."""
    picture = Picture(320, 84, theme) if mobile else Picture(176, 186, theme)
    size, base, scale = (92, 72, 0.62) if mobile else (150, 114, 1)
    render = lambda kind: image(RENDERS / f"no-{kind}{theme}-{value}.webp", 0, 0, 176 * scale, 128 * scale)
    everything = f'<rect width="{picture.width}" height="{picture.height}" fill="#fff"/>'
    ink = picture.colour["ink"]
    picture.mask("cloth", render(""))
    picture.mask("dry", everything + render("ink-"))
    picture.flood(ink, "cloth")
    picture.add(f'<g fill="{ink}" mask="url(#dry)">{paths(lettering.letters(f"0{value}", size, 0, base))}</g>')
    picture.save(f"no-{value}{'-m' if mobile else ''}-{theme}")


def spacer(name, height):
    picture = Picture(1, height, "light")
    picture.save(name)


if __name__ == "__main__":
    spacer("none", 1)  # stands in for a picture that a phone does not need
    spacer("tech/gap", 78)  # a little air between rows of keys
    for theme in THEMES:
        hero(theme)
        layers(theme)
        for mobile in (False, True):
            line(theme, mobile)
            for value in (1, 2, 3):
                numeral(value, theme, mobile)
        for file in sorted((HERE / "logos").glob("*.svg")):
            if theme == "light" or file.stem in ON_DARK:
                key(file.stem, theme)
