"""The header: a developer's desk in Jakarta at sunset, and what the developer does."""
import random

from PIL import ImageDraw

import lettering
from pixels import (
    AMBER, BRICK, CREAM, GOLD, LAMP, LEAF, MINT, MOSS, NAVY, NIGHT, ORANGE, RUST, SIZE, SLATE, SUN, Scene, canvas,
    dithered, sprite,
)  # fmt: skip
from street import SHADOW, coffee, desk, monas, put_city, put_stars, sitting_cat, skyline, train

NAME = "Christopher Yesaya Susanto"
ROLES = ("Software Engineer", "Web Developer", "Mobile Developer", "Backend Developer")
HEIGHT, GROUND, DESK = 104, 86, 90
SKY = [(0, NAVY), (30, "#16283b"), (44, SLATE), (54, "#7d5d55"), (62, "#d27a4b"), (70, "#f5a653"), (80, LAMP)]


def draw(phone):
    width = 80 if phone else 210
    scene = Scene(width, HEIGHT, f"{NAME}. {', '.join(ROLES)}. A desk in Jakarta at sunset, drawn in pixels")
    person, landmark, sun = (53, 13, 22) if phone else (160, 58, 92)  # where they are, from the left

    sky = dithered(width, HEIGHT, SKY)
    ImageDraw.Draw(sky).ellipse([sun - 12, 58, sun + 12, 82], fill=SUN)
    scene.put(sky)
    put_stars(scene, width // 2, 40, seed=5, free=lambda x, y: y < 6 or (y > 27 if phone else x > 200))
    clouds(scene)
    if not phone:
        birds(scene)

    scene.put(skyline(width, GROUND, BRICK, 11, 8, 22)[0])
    towers, lit = skyline(width, GROUND, SHADOW, 9 if phone else 4, 5, 19, (LAMP, AMBER, SUN))
    for sheet in (towers, *lit):  # the park around the monument stays open
        sheet.paste((0, 0, 0, 0), (landmark - 10, 0, landmark + 11, GROUND + 1))
    monument, pen = canvas(width, GROUND + 1)
    monas(pen, landmark, GROUND - 5, SHADOW, CREAM)
    put_city(scene, GROUND, towers, lit, monument)
    train(scene, GROUND, seconds=16)

    desk(scene, DESK)
    monitor(scene, person)
    scene.style(f"@keyframes nod{{0%,to{{transform:none}}50%{{transform:translateY({SIZE}px)}}}}")
    scene.style(".nod{animation:nod 1.3s step-end infinite}")
    scene.put(developer(), person - 16, HEIGHT - 27, "nod")
    scene.film(sitting_cat(), 4 if phone else 108, DESK - 13, 2.4)
    coffee(scene, 72 if phone else 192, DESK, steam=not phone)
    if not phone:
        scene.put(plant(), 8, DESK - 12)
        scene.put(books(), 28, DESK - 4)

    if phone:
        scene.words(NAME, 20, 52, 1.5, GOLD)
        typed(scene, 20, 92, 2.25)
    else:
        scene.words(NAME, 40, 68, 4, GOLD)
        typed(scene, 40, 148, 6)
    scene.save("header-m" if phone else "header")


# ---------- outside ----------


def clouds(scene):
    """They drift the width of the picture and come back round."""
    width = scene.width
    image, pen = canvas(width * 2, 24)
    for x, y, length in ((12, 6, 34), (70, 15, 22), (120, 3, 28), (170, 12, 38)):
        for lap in range(-1, 3):
            left = x % width + lap * width
            pen.rectangle([left, y, left + length, y + 1], fill="#e0905a")
            pen.rectangle([left + 5, y - 1, left + length - 8, y - 1], fill="#f2ad72")
            pen.rectangle([left - 6, y + 2, left + length - 12, y + 2], fill="#a8654f")
    scene.style(f"@keyframes drift{{to{{transform:translateX({-width * SIZE}px)}}}}")
    scene.style(f".drift{{animation:drift 90s steps({width}) infinite}}")
    scene.put(image, 0, 50, "drift")


def birds(scene):
    """Four of them, on their way home."""
    up = sprite(["d...d", ".d.d.", "..d.."], {"d": "#3a2d38"})
    down = sprite([".....", ".ddd.", "d...d"], {"d": "#3a2d38"})
    steps = scene.width + 40
    scene.style(f"@keyframes fly{{from{{transform:translateX({scene.width * SIZE}px)}}")
    scene.style(f"70%,to{{transform:translateX({-40 * SIZE}px)}}}}.fly{{animation:fly 46s steps({steps}) -9s infinite}}")
    scene.add('<g class="fly">')
    for i, (x, y) in enumerate(((0, 62), (7, 59), (15, 63), (24, 60))):
        scene.film([up, down], x, y, 0.9, start=i * 0.2)
    scene.add("</g>")


# ---------- the desk and what is on it ----------


def monitor(scene, centre):
    """Code appears line by line, then the file starts again."""
    width, height = 50, 32
    x, y = centre - width // 2, DESK - 5 - height
    image, pen = canvas(width, height + 6)
    pen.rectangle([0, 0, width - 1, height - 1], fill=NIGHT)
    pen.rectangle([2, 2, width - 3, height - 3], fill="#152536")
    pen.rectangle([width // 2 - 4, height, width // 2 + 3, height + 4], fill=NIGHT)
    pen.rectangle([width // 2 - 9, height + 4, width // 2 + 8, height + 5], fill=NIGHT)
    scene.put(image, x, y)

    dice = random.Random(3)
    for i, indent in enumerate((0, 3, 3, 6, 6, 3, 0, 3, 0)):
        line, pen = canvas(width - 8, 1)
        left = indent
        for _ in range(dice.randint(2, 4)):
            word = dice.randint(3, 9)
            pen.rectangle([left, 0, min(left + word, width - 9), 0], fill=dice.choice((ORANGE, GOLD, MINT, CREAM, MINT)))
            left += word + 2
        hidden, start = "clip-path:inset(0 100% 0 0)", 4 + i * 8
        scene.style(f"@keyframes code{i}{{0%,{start}%{{{hidden}}}{start + 7}%,96%{{clip-path:inset(0)}}to{{{hidden}}}}}")
        scene.style(f".code{i}{{animation:code{i} 12s steps(10) infinite}}")
        scene.put(line, x + 4, y + 4 + i * 3, f"code{i}")


DEVELOPER = """
...........oooooooooo...........
..........oOOOOOOOOOOo..........
.........oohhhhhhhhhhoo.........
........oohhhhHHHHhhhhoo........
........ohhhHHhhhhHHhhho........
.......ohhhhhhhhhhhhhhhho.......
......oOhhhhhhhhhhhhhhhhOo......
.....ooOhhhhhhhhhhhhhhhhOoo.....
.....ooOhhhhhhhhhhhhhhhhOoo.....
.....ooOhhhhhhhhhhhhhhhhOoo.....
.....ooOhhhhhhhhhhhhhhhhOoo.....
......oOhhhhhhhhhhhhhhhhOo......
........shhhhhhhhhhhhhhs........
.........shhhhhhhhhhhhs.........
..........sssssssssss...........
...........ssssssssss...........
.......lgggggggggggggggggl......
....llgggggGGGGGGGGGgggggggl....
..llggggggGGgggggggGGggggggggl..
.lgggggggggGGGGGGGGGgggggggggGl.
.gggggggggggggggggggggggggggggg.
lggggggggggggggggggggggggggggggG
ggggGgggggggggggggggggggggGggggG
ggggGgggggggggggggggggggggGggggG
ggggGgggggggggggggggggggggGggggG
ggggGgggggggggggggggggggggGggggG
ggggGgggggggggggggggggggggGggggG
ggggGgggggggggggggggggggggGggggG
"""


def developer():
    """From behind, with headphones on."""
    hair, headphones = {"h": "#1d1512", "H": "#33241d"}, {"o": ORANGE, "O": RUST}
    shirt = {"g": "#28495a", "G": "#1c3645", "l": "#3a6377", "s": "#c98d66"}
    return sprite(DEVELOPER.split(), hair | headphones | shirt)


def plant():
    rows = """
....g....g...
.g..gg..gg.g.
.gg..g.gg.gg.
..gg.ggg.gg..
g..gggGgggg.g
gg..gGGGg..gg
.ggggGGGgggg.
...ggGGGgg...
.....GGG.....
...ppppppp...
...ppppppp...
....ppppp....
....ppppp....
....PPPPP....
"""
    return sprite(rows.split(), {"g": LEAF, "G": MOSS, "p": "#d8673c", "P": "#a84a2a"})


def books():
    rows = """
..rrrrrrrrrrrr..
..rwrrrrrrrrwr..
bbbbbbbbbbbbbbbb
bbwbbbbbbbbbbwbb
.yyyyyyyyyyyyyy.
.ywyyyyyyyyyywy.
"""
    return sprite(rows.split(), {"r": RUST, "b": "#2f5a6e", "y": "#e0b04e", "w": CREAM})


# ---------- the words ----------


def typed(scene, x, y, pixel):
    """One line that is typed, read, deleted and typed again as something else.

    A window over the letters slides to the right while the letters slide back to the left,
    so each letter appears in its own place and the cursor stays at the end.
    """
    key, back, read, pause = 0.055, 0.025, 3.4, 0.12  # seconds: a letter typed, a letter deleted, and the waits
    lengths = [len(role) * (key + back) + read + pause for role in ROLES]
    total = sum(lengths)
    percent = lambda second: f"{max(0, min(100, second / total * 100)):.3f}%"
    already = len(ROLES[0]) * key + 0.05  # the picture opens with the first role already typed

    for i, role in enumerate(ROLES):
        start = sum(lengths[:i])
        stops = [stop * pixel for stop in lettering.pixel_stops(role)]
        width, count = stops[-1], len(role)
        typed_at, deleted_from = start + count * key, start + count * key + read
        end = deleted_from + count * back + pause

        moments = [(0, 0)] + [(start + j * key, stops[j]) for j in range(1, count + 1)]
        moments += [(deleted_from + (count - j) * back, stops[j]) for j in range(count - 1, -1, -1)]
        for name, direction in (("a", 1), ("b", -1)):
            steps = "".join(f"{percent(t)}{{transform:translateX({direction * (at - width):.4g}px)}}" for t, at in moments)
            scene.style(f"@keyframes {name}{i}{{{steps}to{{transform:translateX({-direction * width:.4g}px)}}}}")
        scene.style(f"@keyframes v{i}{{0%{{opacity:{int(i == 0)}}}{percent(start)}{{opacity:1}}{percent(end)},to{{opacity:0}}}}")
        blinks = "".join(f"{percent(typed_at + 0.5 * k)}{{opacity:{1 - k % 2}}}" for k in range(1, 6))
        scene.style(f"@keyframes z{i}{{0%{{opacity:1}}{blinks}{percent(deleted_from)},to{{opacity:1}}}}")
        for name in "abvz":
            scene.style(f".{name}{i}{{animation:{name}{i} {total:.2f}s step-end {-already:.2f}s infinite}}")

        top, tall = y - 11 * pixel, 14 * pixel
        scene.defs.append(f'<clipPath id="t{i}"><rect x="{x - pixel}" y="{top}" width="{width + pixel:g}" height="{tall}"/></clipPath>')
        scene.add(f'<g class="v{i}" opacity="{int(i == 0)}"><g class="a{i}"><g clip-path="url(#t{i})"><g class="b{i}">')
        scene.words(role, x, y, pixel, CREAM)
        cursor = f'x="{x + width + pixel:g}" y="{y - 10 * pixel}" width="{2 * pixel}" height="{11 * pixel}"'
        scene.add(f'</g></g><rect class="z{i}" {cursor} fill="{ORANGE}"/></g></g>')
