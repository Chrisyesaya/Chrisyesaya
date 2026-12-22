"""The end of the page: the same window, later that night. The work is done and the cat is asleep."""
import lettering
from pixels import AMBER, CREAM, GOLD, LAMP, NAVY, NIGHT, ORANGE, RUST, SLATE, SUN, Scene, canvas, dithered, sprite
from street import FUR_COLOURS, coffee, desk, monas, put_city, put_stars, skyline, train

INVITATION = ("Let's build ", "something.")
DARK = "#0c1623"


def draw(phone):
    width, height = (80, 76) if phone else (210, 60)
    scene = Scene(width, height, "The same view of Jakarta at night. Let&apos;s build something")
    top = height - 9
    landmark, moon = (66, (66, 13)) if phone else (166, (192, 13))
    words = (lambda x, y: x < 70 and 12 < y < 38) if phone else (lambda x, y: x < 152 and 7 < y < 26)

    scene.put(dithered(width, height, [(0, NIGHT), (height - 38, NAVY), (height - 12, SLATE)]))
    put_stars(scene, width // 2, height - 24, seed=8, free=lambda x, y: not words(x, y) and max(abs(x - moon[0]), abs(y - moon[1])) > 10)
    crescent, pen = canvas(width, height)
    pen.ellipse([moon[0] - 6, moon[1] - 6, moon[0] + 6, moon[1] + 6], fill=CREAM)
    pen.ellipse([moon[0] - 9, moon[1] - 8, moon[0] + 3, moon[1] + 4], fill=(0, 0, 0, 0))
    scene.put(crescent)

    scene.put(skyline(width, top, "#1b2c3e", 11, 8, 20)[0])
    towers, lit = skyline(width, top, DARK, 9 if phone else 4, 5, 17, (LAMP, AMBER, SUN))
    for sheet in (towers, *lit):
        sheet.paste((0, 0, 0, 0), (landmark - 9, 0, landmark + 10, top + 1))
    monument, pen = canvas(width, top + 1)
    monas(pen, landmark, top - 3, "#a9795a", GOLD)
    put_city(scene, top, towers, lit, monument)
    train(scene, top + 1, seconds=22, body="#33475a", stripe="#7d3a35", viaduct="#070d15")

    desk(scene, top, wood=("#6e4329", "#3b241b", "#2c1b16"))
    coffee(scene, 5 if phone else 192, top, steam=False)
    cat = 34 if phone else 104
    if not phone:
        scene.put(headphones(), 140, top - 5)
    scene.film(sleeping_cat(), cat, top - 7, 3.2)
    scene.film(dreams(), cat + 20, top - 16, 3.2)

    if phone:
        scene.words(INVITATION[0], 20, 76, 3, CREAM)
        scene.words(INVITATION[1], 20, 116, 3, GOLD)
    else:
        scene.words(INVITATION[0], 40, 84, 4, CREAM)
        scene.words(INVITATION[1], 40 + lettering.pixel_stops(INVITATION[0])[-1] * 4, 84, 4, GOLD)
    scene.save("night-m" if phone else "night")


def headphones():
    """Left behind on the desk."""
    rows = "...oooooooo... ..oo......oo.. .oo........oo. oOo........oOo oOo........oOo .Oo........oO."
    return sprite(rows.split(), {"o": ORANGE, "O": RUST})


def sleeping_cat():
    """Two drawings: breathing out and breathing in."""
    rows = """
...............c...c
......cccccc...cc.cc
....cccdccdccc.ccccc
...cccdccdccdccccccc
..ccccdccdccceeceecc
..cccccccccccccwwwcc
ddcccccccccccccccccc
.ddddddddddcccwwww..
""".split()
    lower = ["...............cc.cc", ".....ccdccdcc..ccccc"]
    return [sprite(rows, FUR_COLOURS), sprite([rows[0], *lower, *rows[3:]], FUR_COLOURS)]


def dreams():
    small = "....... ....... ....... ....... zzz.... .z..... zzz....".split()
    large = "...zzzz .....z. ....z.. ...zzzz ....... ....... .......".split()
    return [sprite(rows, {"z": "#8fa3ad"}) for rows in (small, large)]
