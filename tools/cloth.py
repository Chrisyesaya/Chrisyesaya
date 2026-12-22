"""Renders the silk: the moving folds behind the name, and the cloth the thread is sewn into.

The folds are the ones from the shader on chrisyesaya.github.io, made to loop and lit
like satin in a studio. Everything is written to tools/renders as small grey pictures,
where white means "put ink here". build.py turns them into the finished files.

    python tools/cloth.py              render everything (about two minutes)
    python tools/cloth.py line         render only one of: line, line-m, hero, hero-m, numbers
"""
import math
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

import thread

RENDERS = pathlib.Path(__file__).resolve().parent / "renders"
THEMES = ("dark", "light")

FOLD_ANGLE, FOLD_STRETCH = -0.5, (0.65, 1.5)
FOLD_WARP = 1.4  # how far the folds push each other around
RELIEF = 3.2  # higher is flatter


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(width, height, scale):
    """Pixel positions of a canvas, in CSS pixels."""
    y, x = np.mgrid[0 : round(height * scale), 0 : round(width * scale)].astype(np.float32) / scale
    return x, y


def save(name, picture, quality):
    pixels = (np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(pixels).convert("RGB").save(RENDERS / f"{name}.webp", quality=quality, method=6)


# ---------- the surface ----------


def random_at(i, j):
    a, b = (i * 123.34) % 1, (j * 456.21) % 1
    d = a * (a + 45.32) + b * (b + 45.32)
    return ((a + d) * (b + d)) % 1


def noise(x, y):
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    u = f**3 * (f * (f * 6 - 15) + 10)
    v = g**3 * (g * (g * 6 - 15) + 10)
    near = random_at(i, j) * (1 - u) + random_at(i + 1, j) * u
    far = random_at(i, j + 1) * (1 - u) + random_at(i + 1, j + 1) * u
    return near * (1 - v) + far * v


def layered_noise(x, y):
    total, strength = 0, 0.5
    for _ in range(3):
        total = total + strength * noise(x, y)
        x, y = 1.6 * x - 1.2 * y, 1.2 * x + 1.6 * y
        strength *= 0.5
    return total


def silk(x, y, moment=0):
    """Height of the cloth. Moments 0 and 1 are the same, so the movement loops."""
    cos, sin = math.cos(FOLD_ANGLE), math.sin(FOLD_ANGLE)
    x, y = (cos * x - sin * y) * FOLD_STRETCH[0], (sin * x + cos * y) * FOLD_STRETCH[1]
    turn = moment * 2 * math.pi
    drift_x, drift_y = 0.22 * math.cos(turn), 0.22 * math.sin(turn)
    push_x = layered_noise(x * 0.7 + drift_x, y * 0.7 + drift_y)
    push_y = layered_noise(x * 0.7 + 4.2 - 0.7 * drift_y, y * 0.7 + 1.3 - 0.7 * drift_x)
    n = layered_noise(x * 1.1 + push_x * FOLD_WARP, y * 1.1 + push_y * FOLD_WARP)
    return np.sin(x * 2.6 + y * 1.4 + n * 5.2 + 0.9 * math.sin(turn)) * 0.55 + n * 0.45


# ---------- the light ----------


def normals(height, flatness):
    dx = cv2.Sobel(height.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) / 8
    dy = cv2.Sobel(height.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) / 8
    length = 1 / np.sqrt(dx * dx + dy * dy + flatness * flatness)
    return -dx * length, dy * length, flatness * length


def studio(normal, theme, paper=0.10):
    """Black satin shows the light it throws back, white satin the shadow it holds.

    paper is the grey of flat white cloth. Taken away, only the folds are left on the page.
    """
    x, y, z = normal
    mirror = 2 * z * x, 2 * z * y, 2 * z * z - 1

    def lamp(*direction):
        size = math.sqrt(sum(d * d for d in direction))
        return np.maximum(sum(m * d for m, d in zip(mirror, direction)) / size, 0)

    window = lamp(-0.35, 0.75, 0.45)
    if theme == "dark":
        side, floor = lamp(0.72, 0.18, 0.55), lamp(0.1, -0.9, 0.35)
        return window**3.2 * 0.40 + window**44 * 0.42 + side**26 * 0.34 + floor**3 * 0.07
    facing = 0.5 + 0.5 * (x * -0.45 + y * 0.75 + z * 0.5) / 1.007
    shadow = 0.62 * np.maximum(1 - facing, 0) ** 1.25 + 0.16 * (1 - z)
    return np.maximum(shadow - 0.20 * window**44 - 0.06 * window**3.2 - paper, 0) * 1.15


def letters_left_dry(height, foot, edge, limit, theme):
    """How much of each letter shows. The cloth may cover the foot of a letter, never more."""
    visible = 1 - smoothstep(edge - 0.06, edge + 0.06, height) * smoothstep(*limit["cover"], foot)
    if theme == "dark":
        visible *= 1 - 0.6 * smoothstep(edge - 0.40, edge - 0.02, height) * smoothstep(*limit["shade"], foot)
    return visible


# ---------- behind the name ----------

FRAMES = 32

# rows are (baseline, height of the capitals) of the lines that touch the cloth
HERO = {
    "hero": dict(
        size=(846, 370), at=(0.7, 2.3), zoom=1.06, scale=1.25,
        rows=((82, 49),), role=(164, 40), cover=(0.27, 0.08), shade=(0.45, 0.12),
        # one sheet of cloth, cut into the two pictures GitHub can lay out
        parts={"a": (0, 0, 846, 112), "b": (386, 112, 846, 370)},
    ),
    "hero-m": dict(
        size=(320, 190), at=(3.1, 1.7), zoom=0.90, scale=1.8,
        rows=((32, 18.5),), role=(62, 18.5), cover=(0.10, 0), shade=(0.20, 0),
        parts={"a": (0, 0, 320, 190)},
    ),
}  # fmt: skip


def hero(name, theme):
    c = HERO[name]
    width, height = c["size"]
    scale, zoom = c["scale"], c["zoom"]
    x, y = grid(width, height, scale)
    u, v = (x - width / 2) / height * zoom + c["at"][0], (height / 2 - y) / height * zoom + c["at"][1]

    if name == "hero":
        # An L: a band across the top and a column on the right, so real text can sit in the corner.
        left, top = c["parts"]["b"][:2]
        corner = np.hypot(np.maximum(x - left, 0) / 120, np.maximum(top - y, 0) / 64)
        corner[(x < left) & (y > top)] = 0
        fade = smoothstep(0, 1, corner) * smoothstep(0, 46, x) * smoothstep(0, 40, width - x)
        fade *= smoothstep(0, 26, y) * smoothstep(0, 96, height - y)
    else:
        fade = smoothstep(0, 40, x) * smoothstep(0, 40, width - x)
        fade *= smoothstep(0, 22, y) * smoothstep(0, 70, height - y)

    foot = np.ones_like(y)  # 0 at the foot of a letter, 1 at its head
    behind_name = np.zeros_like(y)
    for base, cap in c["rows"]:
        row = (y < base + 6) & (y > base - cap - 6)
        foot[row] = np.clip((base - y[row]) / cap, 0, 1)
        band = smoothstep(base - cap - 14, base - cap + 6, y) * smoothstep(base + 14, base - 6, y)
        behind_name = np.maximum(behind_name, band)
    base, cap = c["role"]
    fade *= 1 - 0.58 * smoothstep(base - cap - 26, base - cap, y) * smoothstep(base + 26, base, y)

    for frame in range(FRAMES):
        surface = silk(u, v, frame / FRAMES)
        light = studio(normals(surface, RELIEF * zoom / height / scale), theme, paper=0.045) * fade
        # Letters always win: behind the name no light gets past a soft ceiling.
        light = light + behind_name * (0.50 * (1 - np.exp(-light / 0.50)) - light)
        visible = letters_left_dry(surface, foot, 0.42 + 0.75 * foot, c, theme)
        for part, (x0, y0, x1, y1) in c["parts"].items():
            cut = np.s_[round(y0 * scale) : round(y1 * scale), round(x0 * scale) : round(x1 * scale)]
            strength, quality = (1.4, 54) if theme == "dark" else (1.25, 74)
            save(f"{name}-{part}-{theme}-{frame:02d}", light[cut] * strength, quality)
            small = cv2.resize(visible[cut], None, fx=0.28, fy=0.28, interpolation=cv2.INTER_AREA)
            save(f"{name}-{part}-ink-{theme}-{frame:02d}", small, 60)


# ---------- the thread, sewn in ----------

STITCH_SCALE = 2
GLINTS = 72
LINE = {
    "line": dict(draw=thread.desktop, size=(846, 268), at=(3.1, 1.7), zoom=1.15),
    "line-m": dict(draw=thread.mobile, size=(320, 476), at=(1.6, 0.9), zoom=1.7),
}


def inflate(seam, reach, steps=420, speed=1.93):
    """A sheet under pressure, held down along the seam (screened Poisson, red-black relaxation)."""
    h = np.full(seam.shape, reach * reach * 0.6, np.float32)
    h[seam] = 0
    row, column = np.indices((h.shape[0] - 2, h.shape[1] - 2))
    free = ~seam[1:-1, 1:-1]
    colours = [((row + column) % 2 == c) & free for c in (0, 1)]
    weight = 1 / (4 + 1 / (reach * reach))
    for _ in range(steps):
        for colour in colours:
            inside = h[1:-1, 1:-1]
            around = h[1:-1, :-2] + h[1:-1, 2:] + h[:-2, 1:-1] + h[2:, 1:-1]
            inside += np.where(colour, speed * ((around + 1) * weight - inside), 0)
    return np.sqrt(np.clip(h / (reach * reach), 0, None))


def sew(paths, width, height):
    """What a seam does to cloth: it puffs up beside the thread and puckers along it."""
    s = STITCH_SCALE
    away = np.full((height * s, width * s), 255, np.uint8)
    seam = np.zeros_like(away)
    points, lengths, offset = [], [], 0
    for path in paths:
        p, length = path.sample()
        points.append(p * s)
        lengths.append(length + offset)
        offset += length[-1] + 40
        cv2.polylines(seam, [np.round(p * 16 * s).astype(np.int32)], False, 255, 2, cv2.LINE_8, 4)

    # For every pixel: how far the thread is, and which part of the thread is nearest.
    q, along = np.round(np.vstack(points)).astype(int), np.concatenate(lengths)
    inside = (q >= 0).all(1) & (q[:, 0] < width * s) & (q[:, 1] < height * s)
    q, along = q[inside], along[inside]
    away[q[:, 1], q[:, 0]] = 0
    distance, label = cv2.distanceTransformWithLabels(away, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    nearest = np.zeros(label.max() + 1, np.float32)
    nearest[label[q[:, 1], q[:, 0]]] = along
    nearest, distance = nearest[label], distance / s

    def along_thread(spacing, shift):
        return noise(nearest / spacing + shift, nearest * 0 + 3.3)

    # Puckers run straight out from the thread and die where they would meet others.
    blurred = cv2.GaussianBlur(distance, (0, 0), 3 * s) * s
    slope = np.hypot(np.gradient(blurred, axis=1), np.gradient(blurred, axis=0))
    calm = np.clip((slope - 0.5) / 0.45, 0, 1) ** 2
    some = np.clip((along_thread(12, 21.0) - 0.34) / 0.3, 0, 1)
    wrinkle = (along_thread(5.2, 0) - 0.5) + 0.45 * (along_thread(2.9, 9.0) - 0.5)
    reach = np.exp(-distance / (4 + 22 * along_thread(9, 5.0) ** 2)) * (1 - np.exp(-distance / 2))
    puckers = cv2.GaussianBlur(calm * some * wrinkle * reach, (0, 0), 0.7 * s)
    return inflate(seam > 0, 15 * s), puckers, distance


def line(name):
    c = LINE[name]
    width, height = c["size"]
    path, details = c["draw"]()
    puff, puckers, distance = sew([path, *details], width, height)
    x, y = grid(width, height, STITCH_SCALE)
    u, v = (x - width / 2) / 268 * c["zoom"] + c["at"][0], (height / 2 - y) / 268 * c["zoom"] + c["at"][1]
    normal = normals(0.74 * silk(u, v) + 0.15 * puff + 0.07 * puckers, 0.0100)
    fade = smoothstep(0, 46, y) * smoothstep(0, 60, height - y) * smoothstep(0, 30, x) * smoothstep(0, 30, width - x)
    save(f"{name}-light", studio(normal, "light") * fade, 72)
    save(f"{name}-dark", studio(normal, "dark") * fade * 1.08 * (1 - 0.60 * np.exp(-distance / 6)), 72)
    glints(name, path, [cv2.resize(n, (width, height), interpolation=cv2.INTER_AREA) for n in normal])


def glints(name, path, normal):
    """The cloth lit by a lamp the size of a pinhead, carried along the thread."""
    height, width = normal[0].shape
    x, y = grid(width, height, 1)
    points, travelled = path.sample()
    stops = np.linspace(0, travelled[-1], GLINTS, endpoint=False)
    edge = smoothstep(0, 40, x) * smoothstep(0, 40, width - x)
    for i, stop in enumerate(stops):
        px, py = (np.interp(stop, travelled, points[:, axis]) for axis in (0, 1))
        to_lamp = px - x, y - py, np.float32(15)
        far = np.sqrt(sum(d * d for d in to_lamp))
        lx, ly, lz = (d / far for d in to_lamp)
        half = 1 / np.sqrt(lx * lx + ly * ly + (lz + 1) ** 2)  # halfway between lamp and viewer
        shine = np.maximum((normal[0] * lx + normal[1] * ly + normal[2] * (lz + 1)) * half, 0)
        glow = np.maximum(normal[0] * lx + normal[1] * ly + normal[2] * lz, 0)
        light = (1.15 * shine**26 + 0.30 * glow) / (1 + (far / 30) ** 2.4)
        save(f"{name}-glint-{i:02d}", light * smoothstep(130, 60, far) * edge, 45)


# ---------- the numbers in "How I Work" ----------


def numbers():
    width, height, scale, zoom = 176, 128, 1.75, 0.62
    x, y = grid(width, height, scale)
    foot = np.clip((114 - y) / 103, 0, 1)
    fade = smoothstep(0, 18, x) * smoothstep(0, 40, width - x) * smoothstep(0, 14, y) * smoothstep(0, 18, height - y)
    limit = dict(cover=(0.44, 0.18), shade=(0.7, 0.2))
    for number, (at_x, at_y) in enumerate(((3.1, 1.7), (-3.6, -1.5), (5.2, 3.1)), 1):
        surface = silk((x - width / 2) / height * zoom + at_x, (height / 2 - y) / height * zoom + at_y, 0.2)
        normal = normals(surface, RELIEF * zoom / height / scale)
        for theme in THEMES:
            save(f"no-{theme}-{number}", studio(normal, theme) * fade * (1.25 if theme == "dark" else 1.1), 60)
            visible = letters_left_dry(surface, foot, 0.30 + 0.75 * foot, limit, theme)
            small = cv2.resize(visible, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA)
            save(f"no-ink-{theme}-{number}", small, 70)


if __name__ == "__main__":
    RENDERS.mkdir(exist_ok=True)
    wanted = sys.argv[1:] or [*LINE, *HERO, "numbers"]
    for name in wanted:
        if name in LINE:
            line(name)
        elif name in HERO:
            for theme in THEMES:
                hero(name, theme)
        elif name == "numbers":
            numbers()
        else:
            sys.exit(f"nothing here is called {name}")
