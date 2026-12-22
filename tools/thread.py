"""One unbroken thread that draws six kinds of software.

A window, a phone, a pair of braces, a database, three loops and a bar chart, in a
single line. The line is kept as cubic Bezier segments, so the same geometry can be
drawn (build.py) and pressed into cloth (cloth.py).
"""
import math

import numpy as np

# Control point distance that makes a cubic Bezier follow a quarter circle.
QUARTER_CIRCLE = 0.5522847498


class Path:
    """A pen that remembers where it has been."""

    def __init__(self, x, y):
        self.position = (x, y)
        self.segments = []  # (start, control 1, control 2, end)
        self.marks = {}  # name of a piece -> index of its first segment

    # ----- drawing -----

    def curve(self, x1, y1, x2, y2, x, y):
        self.segments.append((self.position, (x1, y1), (x2, y2), (x, y)))
        self.position = (x, y)
        return self

    def line(self, x, y):
        x0, y0 = self.position
        dx, dy = (x - x0) / 3, (y - y0) / 3
        return self.curve(x0 + dx, y0 + dy, x0 + 2 * (x - x0) / 3, y0 + 2 * (y - y0) / 3, x, y)

    def corners(self, points, radius):
        """Straight runs with rounded corners, the way thread lies around a pin."""
        route = [self.position, *points]
        for before, corner, after in zip(route, route[1:], route[2:]):
            size = min(radius, math.dist(before, corner) / 2, math.dist(corner, after) / 2)
            enter = _toward(corner, before, size)
            leave = _toward(corner, after, size)
            self.line(*enter)
            self.curve(*_mix(enter, corner), *_mix(leave, corner), *leave)
        return self.line(*route[-1])

    def arc(self, cx, cy, rx, ry, start, end):
        """Part of an ellipse, angles in degrees."""
        pieces = max(1, math.ceil(abs(end - start) / 90))
        turn = math.radians((end - start) / pieces)
        reach = 4 / 3 * math.tan(turn / 4)
        for i in range(pieces):
            a = math.radians(start) + turn * i
            b = a + turn
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            q = (cx + rx * math.cos(b), cy + ry * math.sin(b))
            control_1 = (p[0] - reach * rx * math.sin(a), p[1] + reach * ry * math.cos(a))
            control_2 = (q[0] + reach * rx * math.sin(b), q[1] - reach * ry * math.cos(b))
            self.position = p
            self.curve(*control_1, *control_2, *q)
        return self

    def mark(self, name):
        self.marks[name] = len(self.segments)
        return self

    # ----- combining -----

    def mirror(self, width):
        self.segments = [tuple((width - x, y) for x, y in s) for s in self.segments]
        self.position = (width - self.position[0], self.position[1])
        return self

    def join(self, other):
        offset = len(self.segments)
        self.marks.update({name: index + offset for name, index in other.marks.items()})
        self.segments += other.segments
        self.position = other.position
        return self

    def section(self, name):
        """The piece that starts at a mark and ends at the next one."""
        starts = [*self.marks.values(), len(self.segments)]
        first = list(self.marks).index(name)
        piece = Path(0, 0)
        piece.segments = self.segments[starts[first] : starts[first + 1]]
        return piece

    # ----- measuring -----

    def sample(self, step=0.5):
        """Points along the path and the distance travelled at each of them."""
        runs = []
        for segment in self.segments:
            a, b, c, d = map(np.array, segment)
            rough_length = math.dist(a, b) + math.dist(b, c) + math.dist(c, d)
            t = np.linspace(0, 1, max(2, int(rough_length / step)) + 1)[:, None]
            runs.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t**3 * d)
        points = np.vstack(runs)
        steps = np.hypot(*np.diff(points, axis=0).T)
        return points, np.concatenate([[0], np.cumsum(steps)])

    @property
    def length(self):
        return self.sample()[1][-1]

    def distance_to(self, name):
        """How far along the path a marked piece begins."""
        before = Path(0, 0)
        before.segments = self.segments[: self.marks[name]]
        return before.length if before.segments else 0

    # ----- writing -----

    def to_svg(self):
        last = self.segments[0][0]
        out = "M" + _pair(last)
        for start, c1, c2, end in self.segments:
            if math.dist(start, last) > 0.05:
                out += "M" + _pair(start)
            if _is_straight(start, c1, c2, end):
                out += "L" + _pair(end)
            else:
                out += "C" + " ".join(_pair(p) for p in (c1, c2, end))
            last = end
        return out


def _toward(a, b, distance):
    share = distance / math.dist(a, b)
    return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share


def _mix(point, corner):
    return tuple(p + (c - p) * QUARTER_CIRCLE for p, c in zip(point, corner))


def _pair(point):
    return " ".join(f"{v:.1f}".rstrip("0").rstrip(".") for v in point)


def _is_straight(a, b, c, d):
    def off_axis(p):
        return abs((p[0] - a[0]) * (d[1] - a[1]) - (p[1] - a[1]) * (d[0] - a[0]))

    return off_axis(b) + off_axis(c) < 0.5


# ---------- the six pieces: each one starts and ends on the line between them ----------


def window(path, x, base, width, height, bar=27, radius=11):
    """Web: along the bottom, up, across the title bar and back, then round the frame."""
    top, right = base - height, x + width
    path.mark("web")
    path.corners([(right, base), (right, top + bar)], radius)
    path.line(x, top + bar).line(right, top + bar)
    return path.corners([(right, top), (x, top), (x, base), (right - radius, base)], radius)


def phone(path, x, base, width, height, radius=15):
    """Mobile."""
    top, right = base - height, x + width
    path.mark("mobile")
    return path.corners([(right, base), (right, top), (x, top), (x, base), (right - radius, base)], radius)


def braces(path, x, base, height, width=30, gap=27):
    """Backend: in under the left brace, up it, across the middle, and up the right one."""
    top, right = base - height, x + gap
    x0, y0 = path.position
    path.curve(x0 + (x - x0) * 0.45, y0, x - 16, base + 13, x + 3, base + 12.5)
    path.curve(x + 15, base + 12, x + 14, base, x, base)
    path.mark("api")
    _brace(path, x, base, top, -width)
    path.curve(x + gap * 0.62, top, right - gap * 0.62, base, right, base)
    _brace(path, right, base, top, width)
    return path.curve(right - 13, top, right - 13, top - 12, right - 1, top - 12.5)


def _brace(path, x, start, end, width):
    """One curly brace, drawn from start to end. A negative width points to the left."""
    middle, spine = (start + end) / 2, x + width / 2
    h = (end - start) / 2
    path.curve(x + width * 0.35, start, spine, start + h * 0.10, spine, start + h * 0.34)
    path.line(spine, middle - h * 0.30)
    path.curve(spine, middle - h * 0.10, x + width * 0.78, middle, x + width, middle)
    path.curve(x + width * 0.78, middle, spine, middle + h * 0.10, spine, middle + h * 0.30)
    path.line(spine, end - h * 0.34)
    return path.curve(spine, end - h * 0.10, x + width * 0.35, end, x, end)


def database(path, x, base, width, height, lid=14, rows=3):
    """Data: once round the lid, then one arc per row, swinging from side to side."""
    centre, rx, y = x + width / 2, width / 2, base - height + lid
    row = (base - lid - y) / rows
    path.mark("data")
    path.arc(centre, y, rx, lid, 180, 540)
    side = -1
    for _ in range(rows):
        path.line(centre + side * rx, y + row)
        path.arc(centre, y + row, rx, lid, *((180, 0) if side < 0 else (0, 180)))
        y += row
        side = -side
        path.line(centre + side * rx, y - row).line(centre + side * rx, y)
    return path


def loops(path, x, base, width, height, radius, count=3):
    """Automation: thread that keeps turning back on itself."""
    step = width / count
    path.mark("flow")
    for start in (x + step * i for i in range(count)):
        c = start + step / 2
        low, high, top = (base - height * share for share in (0.45, 0.72, 1.06))
        path.curve(start + step * 0.95, base, c + radius * 1.25, low, c + radius * 0.95, high)
        path.curve(c + radius * 0.62, top, c - radius * 0.62, top, c - radius * 0.95, high)
        path.curve(c - radius * 1.25, low, start + step * 0.05, base, start + step, base)
    return path


def bars(path, x, base, heights, width=17, gap=8, radius=5):
    """Business: what the numbers look like once everything before this works."""
    path.mark("business")
    route = [(x, base)]
    for height in heights:
        route += [(x, base - height), (x + width, base - height), (x + width, base), (x + width + gap, base)]
        x += width + gap
    route[-1] = (x - gap + 14, base)
    return path.corners(route, radius)


def slack(path, x, base, sag=10):
    """Loose thread between two pieces."""
    x0, y0 = path.position
    middle, pull, low = (x0 + x) / 2, (x - x0) * 0.24, max(y0, base) + sag
    path.curve(x0 + pull, y0, middle - pull, low, middle, low)
    return path.curve(middle + pull, low, x - pull, base, x, base)


def dash(x, y, width):
    return Path(x, y).line(x + width, y)


def dots(y, *centres):
    return [dash(x - 0.8, y, 1.6) for x in centres]


# ---------- the two drawings ----------


def desktop():
    """Six pieces in a row, for a canvas of 846 x 268."""
    base = 196
    path = Path(-8, 218).curve(8, 219, 18, base, 40, base)
    window(path, 30, base, 126, 112)
    slack(path, 216, base)
    phone(path, 201, base, 64, 134)
    braces(path, 338, base, 126)
    path.curve(384, base - 137.5, 398, base - 86, 446, base - 112)
    database(path, 446, base, 80, 126)
    path.curve(526, base + 20, 546, base + 6, 576, base)
    loops(path, 576, base, 108, 92, 23)
    slack(path, 718, base)
    bars(path, 728, base, (38, 72, 56, 116))
    path.curve(842, base, 848, base + 4, 858, base + 12)
    details = dots(97.5, 42, 51, 60) + [dash(46, 130, 46), dash(46, 145, 30), dash(46, 168, 18)]
    details.append(dash(224, 184, 18))
    return path, details


def mobile():
    """The same pieces in three rows, for a canvas of 320 x 476. The middle row runs right to left."""
    width, row_1, row_2, row_3 = 320, 132, 292, 436
    path = Path(-6, 150).curve(6, 150, 14, row_1, 34, row_1)
    window(path, 24, row_1, 122, 108)
    slack(path, 214, row_1, 9)
    phone(path, 199, row_1, 62, 124)
    path.curve(290, row_1, 309, 142, 309, 176)

    back = Path(width - path.position[0], path.position[1])
    back.curve(width - 309, 240, 6, row_2 + 14, 28, row_2 + 14)
    braces(back, 64, row_2, 122)
    back.curve(118, row_2 - 132, 132, row_2 - 82, 176, row_2 - 108)
    database(back, 176, row_2, 80, 122)
    path.join(back.mirror(width))

    path.curve(64, row_2 + 16, 14, row_2 + 22, 12, row_2 + 70)
    path.curve(11, row_3 - 34, 24, row_3, 48, row_3)
    loops(path, 48, row_3, 104, 88, 22)
    slack(path, 190, row_3, 9)
    bars(path, 200, row_3, (36, 68, 52, 110))
    path.curve(303, row_3, 314, row_3 + 5, 328, row_3 + 14)
    details = dots(37.5, 36, 45, 54) + [dash(40, 68, 44), dash(40, 82, 28), dash(40, 104, 18)]
    details.append(dash(221, 121, 18))
    return path, details
