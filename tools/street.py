"""What more than one picture shows: the city outside the window, the desk in front of it, and the cat."""
import random

from pixels import FUR, FUR_STRIPE, LAMP, NIGHT, OAK, OAK_EDGE, OAK_SHADE, PAPER, SIZE, canvas, sprite

SHADOW = "#1f2b3a"  # what stands between the window and the evening sun

STAR = ("#fff1d6", "#8fa3ad", "#8fa3ad")
TWINKLE = "@keyframes twinkle{0%,60%{opacity:1}75%,90%{opacity:.15}to{opacity:1}}.twinkle{animation:twinkle 5s steps(4) infinite}"
WINDOWS = (
    "@keyframes window{0%,40%{opacity:1}41%,78%{opacity:0}79%,to{opacity:1}}"
    ".early{animation:window 9s step-end infinite}.late{animation:window 13s step-end -5s infinite}"
)


def put_stars(scene, count, height, seed, free=lambda x, y: True):
    """Half of the stars twinkle. free: where a star may be."""
    dice = random.Random(seed)
    sheets = [canvas(scene.width, height) for _ in range(2)]
    for i in range(count):
        x, y, colour = dice.randrange(scene.width), dice.randrange(height), dice.choice(STAR)
        if free(x, y):
            sheets[i % 2][1].point((x, y), fill=colour)
    scene.style(TWINKLE)
    scene.put(sheets[0][0])
    scene.put(sheets[1][0], motion="twinkle")


def skyline(width, ground, colour, seed, lowest, tallest, lights=()):
    """A row of towers, and three sheets of lit windows so that some of them can go on and off."""
    dice = random.Random(seed)
    towers, draw = canvas(width, ground + 1)
    lit = [canvas(width, ground + 1) for _ in range(3)]
    x = -3
    while x < width:
        wide, tall = dice.randint(7, 15), dice.randint(lowest, tallest)
        top = ground - tall
        draw.rectangle([x, top, x + wide - 1, ground], fill=colour)
        roof = dice.random()
        if roof < 0.3:
            draw.rectangle([x + wide // 2, top - 5, x + wide // 2, top], fill=colour)
        elif roof < 0.55:
            draw.rectangle([x + 2, top - 2, x + wide - 3, top], fill=colour)
        for row in range(top + 3, ground - 2, 3) if lights else ():
            for column in range(x + 2, x + wide - 2, 2):
                if dice.random() < 0.36:
                    lit[dice.choice((0, 0, 0, 1, 2))][1].point((column, row), fill=dice.choice(lights))
        x += wide + dice.choice((0, 0, 1, 2))
    return towers, [sheet for sheet, _ in lit]


def put_city(scene, ground, towers, lit, in_front=None):
    """in_front: something that stands before the towers and behind their lights."""
    scene.put(towers)
    if in_front:
        scene.put(in_front)
    scene.style(WINDOWS)
    for sheet, motion in zip(lit, ("", "early", "late")):
        scene.put(sheet, motion=motion)


def monas(draw, x, ground, stone, flame):
    """The National Monument."""
    for left, top, right, bottom in (
        (1, 33, 1, 0), (2, 22, 2, 0), (7, 11, 7, 10), (5, 9, 5, 9), (4, 8, 4, 6), (5, 1, 5, 0),
    ):  # fmt: skip
        draw.rectangle([x - left, ground - top, x + right, ground - bottom], fill=stone)
    draw.rectangle([x - 1, ground - 37, x + 1, ground - 35], fill=flame)
    draw.point([(x, ground - 38), (x, ground - 39)], fill=flame)


def train(scene, ground, seconds, body="#e9e4da", stripe="#d8402f", viaduct="#111c2a"):
    """The commuter line, on its viaduct."""
    image, pen = canvas(66, 7)
    for left in (0, 22, 44):
        pen.rectangle([left, 0, left + 20, 5], fill=body)
        pen.rectangle([left, 4, left + 20, 5], fill=stripe)
        for i in range(4):
            pen.rectangle([left + 2 + i * 5, 1, left + 4 + i * 5, 2], fill=LAMP)
        pen.rectangle([left + 21, 3, left + 21, 4], fill=SHADOW)
        pen.point([(left + 3, 6), (left + 16, 6)], fill=NIGHT)
    scene.style(f"@keyframes ride{{0%{{transform:translateX({scene.width * SIZE}px)}}55%,to{{transform:translateX({-70 * SIZE}px)}}}}")
    scene.style(f".ride{{animation:ride {seconds}s steps({scene.width + 70}) infinite}}")
    scene.put(image, 0, ground - 11, "ride")

    track, pen = canvas(scene.width, 12)
    pen.rectangle([0, 0, scene.width, 1], fill=viaduct)
    for x in range(6, scene.width, 26):
        pen.rectangle([x, 2, x + 2, 11], fill=viaduct)
    scene.put(track, 0, ground - 4)


def desk(scene, top, height=0, wood=(OAK_EDGE, OAK_SHADE, OAK)):
    """height: how much of its front is visible. Without it, everything down to the frame."""
    height = height or scene.height - top
    image, pen = canvas(scene.width, height)
    edge, shade, front = wood
    pen.rectangle([0, 0, scene.width, height], fill=front)
    pen.rectangle([0, 0, scene.width, 0], fill=edge)
    pen.rectangle([0, 1, scene.width, 1], fill=shade)
    scene.put(image, 0, top)


def coffee(scene, x, desk_top, steam):
    scene.put(sprite(["wwwwww..", "wwwwwwww", "wwwwww.w", "wwwwwwww", "wwwwww..", ".wwww..."], {"w": PAPER}), x, desk_top - 4)
    if steam:
        frames = [sprite(rows, {"s": PAPER}) for rows in (["..s.", ".s..", "..s.", ".s.."], [".s..", "..s.", ".s..", "..s."])]
        scene.film(frames, x + 1, desk_top - 10, 1.6)


FUR_COLOURS = {"c": FUR, "d": FUR_STRIPE, "w": "#fff1d6", "e": "#4a2c1f"}

SITTING = """
..c....c..
..cc..cc..
..cccccc..
..cddddc..
..cccccc..
..cccccc..
...cccc...
..cdccdc..
.cccccccc.
.cddccddc.
.cccccccc.
cccddddccc
cccccccccc
cccccccccc
.cccccccc.
"""
TAILS = (
    "...... ....c. ....cc .....c ....cc ccccc.",
    "...... ...... ...cc. ..cc.c .cc... ccc...",
    "...... ...... ...... ...... .....c cccccc",
)


def sitting_cat():
    """Seen from behind, looking out of the window. Only the tail moves."""
    frames = []
    for tail in TAILS:
        cat, _ = canvas(17, 15)
        cat.paste(sprite(SITTING.split(), FUR_COLOURS), (0, 0))
        cat.paste(sprite(tail.split(), FUR_COLOURS), (10, 8))
        frames.append(cat)
    return [frames[0], frames[1], frames[2], frames[1]]
