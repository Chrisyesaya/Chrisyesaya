"""What I Build: six small machines on one desk. A cat chases the cursor past them, and each one wakes up in turn."""
import math

import lettering
from pixels import (
    AMBER, CREAM, FOG, GOLD, LAMP, LEAF, MINT, NAVY, NIGHT, ORANGE, PAPER, RUST, SIZE, SLATE,
    STEEL, Scene, block, canvas, dithered, sprite,
)  # fmt: skip
from street import FUR_COLOURS, SHADOW, desk, put_stars

LOOP = 18  # seconds: once past all six, and a short rest
LABEL_HEIGHT = 12
LABEL = 2  # size of one pixel of the label letters
LABEL_TEXT = (
    "Six small machines on a desk: web, mobile, API, database, automation and business. "
    "A cat chases a cursor past them, and each one wakes up"
)


def label_width(text):
    return (lettering.pixel_stops(text)[-1] - 1) * LABEL / SIZE


class Shelf:
    """Part of the desk. Everything on it is placed from its left edge and stands on its floor."""

    def __init__(self, scene, floor, start, end, trip):
        self.scene, self.floor = scene, floor
        self.start, self.end, self.trip = start, end, trip  # when the cursor enters, when it leaves, and how far it goes

    def moment(self, x):
        """The percentage of the loop at which the cursor passes x."""
        share = (x + 24) / (self.trip + 48)
        return (self.start + share * (self.end - self.start)) / LOOP * 100

    def put(self, image, x, y, motion="", extra=""):
        self.scene.put(image, x, self.floor - y, motion, extra)


def wake(scene, name, percent, rest=9.0):
    """Shown from the moment the cursor comes by until shortly before it comes back, so most machines are always busy."""
    scene.style(f"@keyframes {name}{{0%{{opacity:1}}{percent - rest:.1f}%{{opacity:0}}{percent:.1f}%,to{{opacity:1}}}}")
    scene.style(f".{name}{{animation:{name} {LOOP}s step-end infinite}}")
    return name


def flash(scene, name, percent, until):
    scene.style(f"@keyframes {name}{{0%{{opacity:0}}{percent:.1f}%{{opacity:1}}{until:.1f}%,to{{opacity:0}}}}")
    scene.style(f".{name}{{animation:{name} {LOOP}s step-end infinite}}")
    return name


# ---------- the six ----------


def web(shelf, x):
    """A page that is only boxes until someone clicks. Then it fills in."""
    at = shelf.moment(x + 10)
    window, pen = canvas(38, 30)
    pen.rectangle([0, 0, 37, 29], fill=NIGHT)
    pen.rectangle([1, 1, 36, 28], fill=PAPER)
    pen.rectangle([1, 1, 36, 5], fill=ORANGE)
    for i in range(3):
        pen.point([(3 + i * 2, 3)], fill=CREAM)
    pen.rectangle([11, 3, 33, 3], fill="#ffb68e")
    parts = [(3, 8, 14, 2, SHADOW), (3, 11, 11, 1, FOG), (3, 13, 13, 1, FOG), (3, 16, 8, 3, LEAF), (20, 8, 15, 11, GOLD)]
    parts += [(3 + i * 11, 22, 10, 5, MINT) for i in range(3)]
    for left, top, wide, tall, _ in parts:
        pen.rectangle([left, top, left + wide - 1, top + tall - 1], fill="#ddd2bd")
    shelf.put(window, x, 30)
    for i, (left, top, wide, tall, colour) in enumerate(parts):
        shelf.put(block(wide, tall, colour), x + left, 30 - top, wake(shelf.scene, f"web{i}", at + i * 0.9))


def mobile(shelf, x):
    """A list that scrolls, and a message that comes in."""
    scene, at = shelf.scene, shelf.moment(x + 6)
    phone, pen = canvas(18, 33)
    pen.rectangle([0, 0, 17, 32], fill=STEEL)
    pen.rectangle([1, 2, 16, 29], fill=PAPER)
    pen.rectangle([7, 31, 10, 31], fill=PAPER)
    shelf.put(phone, x, 33)
    left, top = (x + 1) * SIZE, (shelf.floor - 31 + 5) * SIZE
    scene.defs.append(f'<clipPath id="screen"><rect x="{left}" y="{top}" width="{16 * SIZE}" height="{23 * SIZE}"/></clipPath>')
    scene.style(f"@keyframes scroll{{0%,12%{{transform:none}}30%,46%{{transform:translateY({-16 * SIZE}px)}}")
    scene.style(f"64%,80%{{transform:translateY({-32 * SIZE}px)}}98%,to{{transform:none}}}}.scroll{{animation:scroll 7s steps(8) infinite}}")
    rows, pen = canvas(16, 64)
    for i in range(8):
        y = i * 8 + 1
        pen.rectangle([1, y, 14, y + 5], fill="#ffffff")
        pen.rectangle([2, y + 1, 5, y + 4], fill=(ORANGE, GOLD, MINT, LEAF)[i % 4])
        pen.rectangle([7, y + 1, 12, y + 1], fill=SHADOW)
        pen.rectangle([7, y + 4, 10, y + 4], fill=FOG)
    scene.add('<g clip-path="url(#screen)">')
    shelf.put(rows, x + 1, 26, "scroll")
    scene.add("</g>")
    bar, pen = canvas(16, 4)
    pen.rectangle([0, 0, 15, 3], fill=MINT)
    pen.rectangle([2, 1, 8, 1], fill=SHADOW)
    shelf.put(bar, x + 1, 31)
    bubble = sprite(["ooooooooo", "owwwowwwo", "ooooooooo", "...oo....", "...o....."], {"o": ORANGE, "w": CREAM})
    shelf.put(bubble, x + 11, 38, wake(scene, "message", at))


def server(shelf, x):
    """Three units. Their lights never rest, and the whole rack answers when it is asked."""
    scene, at = shelf.scene, shelf.moment(x + 10)
    rack, pen = canvas(28, 33)
    for y in (0, 11, 22):
        pen.rectangle([0, y, 27, y + 9], fill=SLATE)
        pen.rectangle([0, y, 27, y], fill=STEEL)
        for i in range(4):
            pen.rectangle([14 + i * 3, y + 3, 15 + i * 3, y + 6], fill=NAVY)
    shelf.put(rack, x, 33)
    for unit in range(3):
        for i, colour in enumerate((MINT, GOLD, ORANGE)):
            name = f"led{unit}{i}"
            scene.style(f"@keyframes {name}{{0%{{opacity:1}}{30 + i * 13}%{{opacity:.15}}{60 + unit * 9}%{{opacity:1}}}}")
            scene.style(f".{name}{{animation:{name} {0.8 + 0.35 * i + 0.2 * unit:.2f}s step-end infinite}}")
            shelf.put(block(2, 2, colour), x + 2 + i * 3, 33 - unit * 11 - 4, name)
        answer, pen = canvas(28, 10)
        for i in range(4):
            pen.rectangle([14 + i * 3, 3, 15 + i * 3, 6], fill=MINT)
        shelf.put(answer, x, 33 - unit * 11, flash(scene, f"answer{unit}", at + unit * 0.8, at + unit * 0.8 + 9))


def cylinder(bands, colour, light, shade):
    """The drawing everybody knows: a drum with a round lid and curved lines around it."""
    wide, lid, band = 24, 3, 8
    image, pen = canvas(wide, bands * band + 2 * lid + 1)
    curve = [round(lid * math.sqrt(1 - ((x - 11.5) / 12) ** 2)) for x in range(wide)]
    for x, dip in enumerate(curve):
        bottom = lid + bands * band + dip
        pen.line([x, lid, x, bottom], fill=colour)
        for i in range(bands + 1):
            pen.point((x, lid + i * band + dip), fill=shade)
        pen.line([x, lid - dip, x, lid + dip - 1], fill=light)
        pen.point((x, lid + dip), fill=shade)
    for i in range(bands):
        pen.rectangle([3, lid + i * band + 5, 4, lid + i * band + 6], fill=CREAM)
    return image


def database(shelf, x):
    """Three full bands. A new record comes in and finds its place on top."""
    scene, at = shelf.scene, shelf.moment(x + 12)
    drum = cylinder(3, GOLD, LAMP, "#b8782a")
    shelf.put(drum, x, drum.height)
    fall = f"transform:translateY({-14 * SIZE}px)"
    scene.style(f"@keyframes store{{0%{{opacity:1;transform:none}}{at - 9:.1f}%{{opacity:0;{fall}}}")
    scene.style(f"{at:.1f}%{{opacity:1;{fall};animation-timing-function:steps(7)}}{at + 3:.1f}%,to{{opacity:1;transform:none}}}}")
    scene.style(f".store{{animation:store {LOOP}s step-end infinite}}")
    shelf.put(cylinder(1, MINT, "#b5ead9", "#3f8f7a"), x, drum.height + 8, "store")


def automation(shelf, x):
    """Boxes go in open and come out packed. Nobody has to stand next to it."""
    scene = shelf.scene
    length, seconds = 38, 6
    belt, pen = canvas(length, 9)
    pen.rectangle([0, 0, length - 1, 3], fill=NIGHT)
    pen.rectangle([3, 4, 4, 8], fill=STEEL)
    pen.rectangle([length - 5, 4, length - 4, 8], fill=STEEL)
    treads = []
    for shift in range(4):
        tread, pen = canvas(length, 2)
        for left in range(shift - 4, length, 4):
            pen.line([left, 0, left + 1, 0], fill=STEEL)
        treads.append(tread)
    boxes = [
        sprite(["b....b", "bbbbbb", "bbbbbb", "bbbbbb", "bbbbbb"], {"b": "#b07a50"}),
        sprite(["aattaa", "aattaa", "aattaa", "aaaaaa", "aaaaaa"], {"a": AMBER, "t": CREAM}),
    ]
    left, top = x * SIZE, (shelf.floor - 24) * SIZE
    scene.defs.append(f'<clipPath id="belt"><rect x="{left}" y="{top}" width="{length * SIZE}" height="{20 * SIZE}"/></clipPath>')
    scene.style(f"@keyframes carry{{to{{transform:translateX({(length + 8) * SIZE}px)}}}}")
    scene.add('<g clip-path="url(#belt)">')
    for i in range(2):
        for box, (first, last) in zip(boxes, ((0, 50), (50, 100))):
            name = f"box{first}"
            shown = f"0%{{opacity:{int(first == 0)}}}50%,to{{opacity:{int(first != 0)}}}"
            scene.style(f"@keyframes {name}{{{shown}}}.{name}{{animation:{name} {seconds}s step-end infinite}}")
            scene.style(f".late-{name}{{animation:{name} {seconds}s step-end {-seconds / 2:g}s infinite}}")
            scene.style(f".carry0{{animation:carry {seconds}s steps({length + 8}) infinite}}")
            scene.style(f".carry1{{animation:carry {seconds}s steps({length + 8}) {-seconds / 2:g}s infinite}}")
            scene.add(f'<g class="carry{i}"><g class="{"late-" if i else ""}{name}">')
            shelf.put(box, x - 7, 14)
            scene.add("</g></g>")
    scene.add("</g>")
    shelf.put(belt, x, 9)
    scene.film(treads, x, shelf.floor - 8, 0.52)

    press, pen = canvas(14, 20)
    pen.rectangle([0, 0, 13, 19], fill=RUST)
    pen.rectangle([0, 0, 13, 0], fill="#e07a4a")
    pen.rectangle([2, 13, 11, 19], fill=NIGHT)
    pen.rectangle([3, 3, 8, 8], fill="#8a3d1f")
    shelf.put(press, x + 12, 29)
    gears = [
        sprite(["..g..g..", ".gggggg.", "gggggggg", ".gg..gg.", ".gg..gg.", "gggggggg", ".gggggg.", "..g..g.."], {"g": FOG}),
        sprite(["...gg...", ".gggggg.", ".gggggg.", "ggg..ggg", "ggg..ggg", ".gggggg.", ".gggggg.", "...gg..."], {"g": FOG}),
    ]
    scene.film(gears, x + 14, shelf.floor - 27, 0.8)
    shelf.put(block(2, 2, ORANGE), x + 23, 26)
    shelf.put(block(2, 2, MINT), x + 23, 26, wake(scene, "ready", shelf.moment(x + 19)))


def business(shelf, x):
    """An office with one door. The lights come on floor by floor, and the numbers go up."""
    scene, at = shelf.scene, shelf.moment(x + 8)
    house, pen = canvas(30, 32)
    pen.rectangle([0, 0, 29, 31], fill="#3a5166")
    pen.rectangle([0, 0, 29, 1], fill=STEEL)
    for row in range(4):
        for column in range(5):
            pen.rectangle([2 + column * 5 + (column > 2), 4 + row * 5, 4 + column * 5 + (column > 2), 6 + row * 5], fill="#22344a")
    pen.rectangle([11, 24, 18, 31], fill=NIGHT)
    pen.rectangle([12, 25, 17, 31], fill="#6e4329")
    pen.point([(16, 28)], fill=GOLD)
    shelf.put(house, x, 32)
    for row in range(4):
        floor, pen = canvas(30, 3)
        for column in range(5):
            if (row * 5 + column) % 7 != 3:
                left = 2 + column * 5 + (column > 2)
                pen.rectangle([left, 0, left + 2, 2], fill=LAMP if (row + column) % 3 else AMBER)
        shelf.put(floor, x, 32 - 4 - row * 5, wake(scene, f"floor{row}", at + (3 - row) * 1.1))
    sign, pen = canvas(22, 13)
    pen.rectangle([0, 0, 21, 10], fill=NIGHT)
    pen.rectangle([1, 1, 20, 9], fill="#152536")
    for column in (4, 17):
        pen.rectangle([column, 11, column, 12], fill=STEEL)
    shelf.put(sign, x + 4, 45)
    for i, (tall, colour) in enumerate(((2, FOG), (4, MINT), (3, GOLD), (6, ORANGE))):
        shelf.put(block(3, 1, "#3a5166"), x + 7 + i * 4, 37)
        shelf.put(block(3, tall, colour), x + 7 + i * 4, 36 + tall, wake(scene, f"bar{i}", at + 5 + i * 0.8))


MACHINES = (
    ("Web", web, 38), ("Mobile", mobile, 18), ("API", server, 28),
    ("Database", database, 24), ("Automation", automation, 38), ("Business", business, 30),
)  # fmt: skip


# ---------- the chase ----------

WALK = (
    """
.t...........e..e.
t............cccc.
t............ckck.
tt..cccccccccccccw
.ttcdccdccdcccccc.
...cdccdccdccccw..
...cccccccccccc...
...cc.cc...cc.c...
..cc...c..cc..cc..
""",
    """
..t..........e..e.
.t...........cccc.
.t...........ckck.
.tt.cccccccccccccw
..tcdccdccdcccccc.
...cdccdccdccccw..
...cccccccccccc...
....ccc....ccc....
....c.c....c.c....
""",
)
CURSOR = ["k......", "kk.....", "kwk....", "kwwk...", "kwwwk..", "kwwwwk.", "kwwkkkk", "kwkwk..", "kk.kwk.", "....kk."]


def chase(shelf):
    scene = shelf.scene
    trip = (shelf.trip + 48) * SIZE
    begin, stop = shelf.start / LOOP * 100, shelf.end / LOOP * 100
    name = f"run{int(shelf.floor)}"
    scene.style(f"@keyframes {name}{{0%,{begin:.1f}%{{transform:none;animation-timing-function:steps({shelf.trip + 48})}}")
    scene.style(f"{stop:.1f}%,to{{transform:translateX({trip}px)}}}}.{name}{{animation:{name} {LOOP}s linear infinite}}")
    scene.add(f'<g class="{name}">')
    colours = FUR_COLOURS | {"t": FUR_COLOURS["c"], "e": FUR_COLOURS["d"], "k": NIGHT}
    scene.film([sprite(rows.split(), colours) for rows in WALK], -46, shelf.floor - 9, 0.36)
    scene.style(f"@keyframes hop{{0%,to{{transform:none}}50%{{transform:translateY({-3 * SIZE}px)}}}}.hop{{animation:hop .9s steps(3) infinite}}")
    shelf.put(sprite(CURSOR, {"k": NIGHT, "w": CREAM}), -24, 16, "hop")
    scene.add("</g>")


def draw(phone):
    """One long desk, or on a phone two shelves with three machines each."""
    rows = [MACHINES[:3], MACHINES[3:]] if phone else [MACHINES]
    rooms = [54, 62] if phone else [66]  # the height of each shelf, with its labels
    width = 112 if phone else 210
    scene = Scene(width, sum(rooms), LABEL_TEXT)
    turn = (LOOP - 2.5) / len(rows)  # seconds the cat needs for one shelf
    top = 0
    for i, (row, room) in enumerate(zip(rows, rooms)):
        scene.put(dithered(width, room, [(0, NAVY), (18, "#16283b"), (room - 8, SLATE)]), 0, top)
        if i == 0:
            put_stars(scene, width // 8, 14, seed=2)
        shelf = Shelf(scene, top + room - LABEL_HEIGHT, turn * i, turn * (i + 1), width)
        desk(scene, shelf.floor, LABEL_HEIGHT)
        arrange(shelf, row, width)
        chase(shelf)
        top += room
    scene.save("build-m" if phone else "build")


def arrange(shelf, row, width):
    """Spreads the machines out evenly, each with its name below it."""
    slots = [max(wide, label_width(label)) for label, _, wide in row]
    gap = (width - sum(slots)) / (len(row) + 1)
    x = gap
    for (label, machine, wide), slot in zip(row, slots):
        left = round(x + (slot - wide) / 2)
        machine(shelf, left)
        middle = left + (wide - label_width(label)) / 2
        shelf.scene.words(label, round(middle * SIZE), (shelf.floor + 9) * SIZE, LABEL, CREAM)
        x += slot + gap
