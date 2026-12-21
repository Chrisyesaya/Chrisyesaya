"""Draws the pictures in assets/: a pixel-art evening in Jakarta, seen from a developer's desk, and the small pieces that go with it.
Everything is plain code. Run: pip install pillow uharfbuzz fonttools && python tools/build.py"""
import base64, io, json, math, pathlib, random, re, shutil
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
P = 4                     # one drawn pixel is 4 x 4 on the page
NAVY, INK, CREAM, GOLD, ORANGE = "#101b2b", "#0b1420", "#fff1d6", "#ffc861", "#ff8a4c"

# ---------- text, drawn as outlines so it looks the same everywhere ----------
class Font:
    def __init__(s, name):
        p = ROOT / "fonts" / f"{name}.ttf"; s.tt = TTFont(p); s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder()
        s.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(p)))); s.upm = s.tt["head"].unitsPerEm
    def shape(s, t):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(s.hb, b)
        return [(s.order[i.codepoint], p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
F = {n: Font(n) for n in ("pixel",)}
def width(t, font, size): return sum(a for _, a in F[font].shape(t)) * size / F[font].upm

class Svg:
    def __init__(s, w, h, label): s.w, s.h, s.label, s.css, s.body, s.defs, s.n = w, h, label, "", [], [], 0
    def add(s, x): s.body.append(x)
    def text(s, x, y, t, font, size, fill, anchor="start"):
        f = F[font]; k = size / f.upm; cx = 0; d = []
        if anchor != "start": x -= width(t, font, size) * (1 if anchor == "end" else .5)
        for g, adv in f.shape(t):
            pen = SVGPathPen(f.gs, ntos=lambda v: str(round(v))); f.gs[g].draw(pen); c = pen.getCommands()
            if c: d.append(f'<path transform="translate({cx} 0)" d="{c}"/>')
            cx += adv
        s.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(d)}</g>')
    def image(s, im, x=0, y=0, cls="", extra=""):
        """Places a small pixel drawing, enlarged with hard edges."""
        b = io.BytesIO(); im.save(b, "PNG", optimize=True)
        s.add(f'<image{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} x="{x*P}" y="{y*P}" width="{im.width*P}" height="{im.height*P}" {extra} style="image-rendering:pixelated" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>')
    def frames(s, ims, x, y, secs):
        """A few drawings shown one after another."""
        n = len(ims); s.n += 1; k = f"q{s.n}"
        s.css += f"@keyframes {k}{{0%,{100/n-.01:.2f}%{{opacity:1}}{100/n:.2f}%,100%{{opacity:0}}}}"
        for i, im in enumerate(ims): s.image(im, x, y, extra=f'opacity="{int(i == 0)}" '); s.body[-1] = s.body[-1].replace("image-rendering:pixelated", f"image-rendering:pixelated;animation:{k} {secs}s step-end {i*secs/n-secs:.2f}s infinite")
    def save(s, name):
        f = OUT / f"{name}.svg"; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{s.label}"><style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>{"".join(s.defs)}</defs>{"".join(s.body)}</svg>')

def cv(w, h): im = Image.new("RGBA", (w, h)); return im, ImageDraw.Draw(im)
def art(rows, pal):
    """A drawing written as text: one character is one pixel."""
    im = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in pal: im.putpixel((x, y), tuple(int(pal[c][i:i+2], 16) for i in (1, 3, 5)) + (255,))
    return im

# ---------- the typed line ----------
ROLES = ["Software Engineer", "Web Developer", "Mobile Developer", "Backend Developer"]
def typed(s, x, y, font, size, fill, cursor):
    f, u = F[font], size / F[font].upm; key, back, hold, gap = .055, .025, 3.4, .12; spans, t = [], 0
    for tx in ROLES: spans.append(t); t += len(tx) * (key + back) + hold + gap
    T = t; pc = lambda v: f"{max(0, min(100, v / T * 100)):.3f}%"
    for i, tx in enumerate(ROLES):
        edge = [0]
        for _, a in f.shape(tx): edge.append(edge[-1] + a * u)
        w, at = edge[-1], spans[i]; ev = [(0, 0)] + [(at + j * key, edge[j]) for j in range(1, len(edge))]; t0 = at + len(tx) * key + hold
        ev += [(t0 + (len(edge) - 1 - j) * back, edge[j]) for j in range(len(edge) - 2, -1, -1)]; end = t0 + len(tx) * back + gap; rest = at + len(tx) * key
        # the window slides right while the text slides back left, so letters appear in place
        s.css += f"@keyframes a{i}{{" + "".join(f"{pc(a)}{{transform:translateX({e-w:.1f}px)}}" for a, e in ev) + f"100%{{transform:translateX({-w:.1f}px)}}}}@keyframes b{i}{{" + "".join(f"{pc(a)}{{transform:translateX({w-e:.1f}px)}}" for a, e in ev) + f"100%{{transform:translateX({w:.1f}px)}}}}"
        s.css += f"@keyframes v{i}{{0%{{opacity:{int(i == 0)}}}{pc(at)}{{opacity:1}}{pc(end)}{{opacity:0}}100%{{opacity:0}}}}@keyframes z{i}{{0%{{opacity:1}}" + "".join(f"{pc(rest+.5*k)}{{opacity:{k%2^1}}}" for k in range(1, 5)) + f"{pc(t0)}{{opacity:1}}100%{{opacity:1}}}}"
        s.css += "".join(f".{n}{i}{{animation:{n}{i} {T:.2f}s step-end -{len(ROLES[0])*key+.05:.2f}s infinite}}" for n in "abvz")      # starts with the first title already typed
        s.defs.append(f'<clipPath id="t{i}"><rect x="{x-6}" y="{y-size*1.1:.1f}" width="{w+5:.1f}" height="{size*1.5:.1f}"/></clipPath>')
        s.add(f'<g class="v{i}" opacity="{int(i == 0)}"><g class="a{i}"><g clip-path="url(#t{i})"><g class="b{i}">'); s.text(x, y, tx, font, size, fill)
        s.add(f'</g></g><rect class="z{i}" x="{x+w+size*.08:.1f}" y="{y-size*.68:.1f}" width="{size*.12:.1f}" height="{size*.72:.1f}" fill="{cursor}"/></g></g>')

# ---------- the scene ----------
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
SKY = [(0, "#101b2b"), (30, "#16283b"), (44, "#2f4453"), (54, "#7d5d55"), (62, "#d27a4b"), (70, "#f5a653"), (80, "#ffd584")]
rgb = lambda h: tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
def sky(W, H):
    im = Image.new("RGB", (W, H))
    for y in range(H):
        k = max(i for i, (v, _) in enumerate(SKY) if v <= y); a = SKY[k]; b = SKY[min(k + 1, len(SKY) - 1)]; f = (y - a[0]) / max(1, b[0] - a[0])
        for x in range(W): im.putpixel((x, y), rgb(b[1] if f > (BAYER[y % 4][x % 4] + .5) / 16 else a[1]))
    return im

def monas(d, x, base, c, gold):
    d.rectangle([x - 1, base - 33, x + 1, base], fill=c); d.rectangle([x - 2, base - 22, x + 2, base], fill=c)
    d.rectangle([x - 7, base - 11, x + 7, base - 10], fill=c); d.rectangle([x - 5, base - 9, x + 5, base - 9], fill=c); d.rectangle([x - 4, base - 8, x + 4, base - 6], fill=c); d.rectangle([x - 5, base - 1, x + 5, base], fill=c)
    d.rectangle([x - 1, base - 37, x + 1, base - 35], fill=gold); d.point([(x, base - 38), (x, base - 39)], fill=gold)

def city(W, base, colour, seed, lo, hi, lit=None):
    """A row of towers; lit windows are drawn on separate sheets so some of them can switch on and off."""
    r = random.Random(seed); im, d = cv(W, base + 1); on = [cv(W, base + 1) for _ in range(3)]; x = -3
    while x < W:
        w, h = r.randint(7, 15), r.randint(lo, hi); d.rectangle([x, base - h, x + w - 1, base], fill=colour)
        top = r.random()
        if top < .3: d.rectangle([x + w // 2, base - h - 5, x + w // 2, base - h], fill=colour)
        elif top < .55: d.rectangle([x + 2, base - h - 2, x + w - 3, base - h], fill=colour)
        if lit:
            for yy in range(base - h + 3, base - 2, 3):
                for xx in range(x + 2, x + w - 2, 2):
                    if r.random() < .36: on[r.choice([0, 0, 0, 1, 2])][1].point((xx, yy), fill=r.choice(lit))
        x += w + r.choice([0, 0, 1, 2])
    return im, [o[0] for o in on]

def person():
    pal = {"h": "#1d1512", "H": "#33241d", "o": ORANGE, "O": "#c9592b", "s": "#c98d66", "g": "#28495a", "G": "#1c3645", "l": "#3a6377"}
    return art(["...........oooooooooo...........", "..........oOOOOOOOOOOo..........", ".........oohhhhhhhhhhoo.........", "........oohhhhHHHHhhhhoo........", "........ohhhHHhhhhHHhhho........", ".......ohhhhhhhhhhhhhhhho.......",
                "......oOhhhhhhhhhhhhhhhhOo......", ".....ooOhhhhhhhhhhhhhhhhOoo.....", ".....ooOhhhhhhhhhhhhhhhhOoo.....", ".....ooOhhhhhhhhhhhhhhhhOoo.....", ".....ooOhhhhhhhhhhhhhhhhOoo.....", "......oOhhhhhhhhhhhhhhhhOo......", "........shhhhhhhhhhhhhhs........", ".........shhhhhhhhhhhhs.........",
                "..........sssssssssss...........", "...........ssssssssss...........", ".......lgggggggggggggggggl......", "....llgggggGGGGGGGGGgggggggl....", "..llggggggGGgggggggGGggggggggl..", ".lgggggggggGGGGGGGGGgggggggggGl.", ".gggggggggggggggggggggggggggggg.", "lggggggggggggggggggggggggggggggG",
                "ggggGgggggggggggggggggggggGggggG", "ggggGgggggggggggggggggggggGggggG", "ggggGgggggggggggggggggggggGggggG", "ggggGgggggggggggggggggggggGggggG", "ggggGgggggggggggggggggggggGggggG", "ggggGgggggggggggggggggggggGggggG"], pal)

def cat(tail):
    pal = {"c": "#e9a15b", "d": "#c57a38", "w": "#fff1d6"}
    body = ["..c....c..", "..cc..cc..", "..cccccc..", "..cddddc..", "..cccccc..", "..cccccc..", "...cccc...", "..cdccdc..", ".cccccccc.", ".cddccddc.", ".cccccccc.", "cccddddccc", "cccccccccc", "cccccccccc", ".cccccccc."]
    t = [["......", "....c.", "....cc", ".....c", "....cc", "ccccc."], ["......", "......", "...cc.", "..cc.c", ".cc...", "ccc..."], ["......", "......", "......", "......", ".....c", "cccccc"]][tail]
    im = Image.new("RGBA", (17, 15)); im.paste(art(body, pal), (0, 0)); im.paste(art(t, pal), (10, 8)); return im

def scene(mobile):
    W, H = (80, 104) if mobile else (210, 104); s = Svg(W * P, H * P, "Christopher Yesaya. " + ", ".join(ROLES) + ". A pixel-art evening in Jakarta seen from a developer&apos;s desk")
    base, desk = 86, 90; px = 53 if mobile else 160; mo = 13 if mobile else 58                     # where the person sits
    s.defs.append(f'<clipPath id="f"><rect width="{W*P}" height="{H*P}" rx="12"/></clipPath>'); s.add('<g clip-path="url(#f)">')
    im = sky(W, H); d = ImageDraw.Draw(im); sx = 22 if mobile else 92
    d.ellipse([sx - 12, 58, sx + 12, 82], fill="#ffe7a8"); s.image(im)
    r = random.Random(5); st = [cv(W, 40) for _ in range(2)]
    for i in range(W // 2): 
        x, y = r.randrange(W), r.randrange(40)
        if 6 < y < 38 and x < W - 12: continue      # keep the sky clear behind the words
        st[i % 2][1].point((x, y), fill=r.choice(["#fff1d6", "#8fa3ad", "#8fa3ad"]))
    s.css += "@keyframes tw{0%,60%{opacity:1}75%,90%{opacity:.15}100%{opacity:1}}.tw{animation:tw 5s steps(4) infinite}"
    s.image(st[0][0]); s.image(st[1][0], cls="tw")
    # clouds drift the width of the picture and come back round
    cl, d = cv(W * 2, 24)
    for x, y, w in [(12, 6, 34), (70, 15, 22), (120, 3, 28), (170, 12, 38)]:
        for o in range(-1, 3):
            X = x % W + o * W; d.rectangle([X, y, X + w, y + 1], fill="#e0905a"); d.rectangle([X + 5, y - 1, X + w - 8, y - 1], fill="#f2ad72"); d.rectangle([X - 6, y + 2, X + w - 12, y + 2], fill="#a8654f")
    s.css += f"@keyframes dr{{to{{transform:translateX({-W*P}px)}}}}.dr{{animation:dr 90s steps({W}) infinite}}"; s.image(cl, 0, 50, "dr")
    far, _ = city(W, base, "#a5604a", 11, 8, 22); s.image(far)
    m, d = cv(W, base + 1); monas(d, mo, base - 5, "#1f2b3a", "#fff1d6")
    near, on = city(W, base, "#1f2b3a", 4 if not mobile else 9, 5, 19, ["#ffd584", "#ffb45e", "#ffe7a8"]); 
    for sheet in (near, *on): sheet.paste((0, 0, 0, 0), (mo - 10, 0, mo + 11, base + 1))      # the park around Monas stays open
    s.image(near); s.image(m); s.image(on[0])
    s.css += "@keyframes w1{0%,40%{opacity:1}41%,78%{opacity:0}79%,100%{opacity:1}}.w1{animation:w1 9s step-end infinite}.w2{animation:w1 13s step-end -5s infinite}"; s.image(on[1], cls="w1"); s.image(on[2], cls="w2")
    # the commuter line
    tr, d = cv(66, 7)
    for c in range(3): x = c * 22; d.rectangle([x, 0, x + 20, 5], fill="#e9e4da"); d.rectangle([x, 4, x + 20, 5], fill="#d8402f"); [d.rectangle([x + 2 + k * 5, 1, x + 4 + k * 5, 2], fill="#ffd584") for k in range(4)]; d.rectangle([x + 21, 3, x + 21, 4], fill="#1f2b3a"); d.point([(x + 3, 6), (x + 16, 6)], fill="#0b1420")
    s.css += f"@keyframes tn{{0%{{transform:translateX({W*P}px)}}55%,100%{{transform:translateX({-70*P}px)}}}}.tn{{animation:tn 16s steps({W+70}) infinite}}"
    v, d = cv(W, 12); d.rectangle([0, 0, W, 1], fill="#111c2a"); [d.rectangle([x, 2, x + 2, 11], fill="#111c2a") for x in range(6, W, 26)]
    s.image(tr, 0, base - 11, "tn"); s.image(v, 0, base - 4)
    # the desk and what is on it
    t, d = cv(W, H - desk); d.rectangle([0, 0, W, H], fill="#4a2c1f"); d.rectangle([0, 0, W, 0], fill="#a8683f"); d.rectangle([0, 1, W, 1], fill="#6e4329"); s.image(t, 0, desk)
    mw, mh = 50, 32; mx, my = px - mw // 2, desk - 5 - mh
    mon, d = cv(mw, mh + 6); d.rectangle([0, 0, mw - 1, mh - 1], fill="#0b1420"); d.rectangle([2, 2, mw - 3, mh - 3], fill="#152536"); d.rectangle([mw // 2 - 4, mh, mw // 2 + 3, mh + 4], fill="#0b1420"); d.rectangle([mw // 2 - 9, mh + 4, mw // 2 + 8, mh + 5], fill="#0b1420"); s.image(mon, mx, my)
    r = random.Random(3); cols = [ORANGE, GOLD, "#7fd1b9", "#fff1d6", "#7fd1b9"]
    for i in range(9):      # code appears line by line, then the file starts again
        ln, d = cv(mw - 8, 1); x = [0, 3, 3, 6, 6, 3, 0, 3, 0][i]
        for _ in range(r.randint(2, 4)): w = r.randint(3, 9); d.rectangle([x, 0, min(x + w, mw - 9), 0], fill=r.choice(cols)); x += w + 2
        s.css += f"@keyframes c{i}{{0%{{clip-path:inset(0 100% 0 0)}}{4+i*8}%{{clip-path:inset(0 100% 0 0)}}{11+i*8}%,96%{{clip-path:inset(0)}}100%{{clip-path:inset(0 100% 0 0)}}}}.c{i}{{animation:c{i} 12s steps(10) infinite}}"; s.image(ln, mx + 4, my + 4 + i * 3, f"c{i}")
    s.css += f"@keyframes nod{{0%,100%{{transform:none}}50%{{transform:translateY({P}px)}}}}.nod{{animation:nod 1.3s step-end infinite}}"
    s.image(person(), px - 16, H - 27, "nod")
    cx = 4 if mobile else 108; seq = [cat(0), cat(1), cat(2), cat(1)]; s.frames(seq, cx, desk - 13, 2.4)
    mug = art(["wwwwww..", "wwwwwwww", "wwwwww.w", "wwwwwwww", "wwwwww..", ".wwww..."], {"w": "#f3ead8"}); gx = 72 if mobile else 192
    s.image(mug, gx, desk - 4)
    if not mobile:
        steam = [art(r_, {"s": "#f3ead8"}) for r_ in (["..s.", ".s..", "..s.", ".s.."], [".s..", "..s.", ".s..", "..s."])]; s.frames(steam, gx + 1, desk - 10, 1.6)
        plant = art(["....g....g...", ".g..gg..gg.g.", ".gg..g.gg.gg.", "..gg.ggg.gg..", "g..gggGgggg.g", "gg..gGGGg..gg", ".ggggGGGgggg.", "...ggGGGgg...", ".....GGG.....", "...ppppppp...", "...ppppppp...", "....ppppp....", "....ppppp....", "....PPPPP...."], {"g": "#4f8a5b", "G": "#356b48", "p": "#d8673c", "P": "#a84a2a"}); s.image(plant, 8, desk - 12)
        books = art(["..rrrrrrrrrrrr..", "..rwrrrrrrrrwr..", "bbbbbbbbbbbbbbbb", "bbwbbbbbbbbbbwbb", ".yyyyyyyyyyyyyy.", ".ywyyyyyyyyyywy."], {"r": "#c9592b", "b": "#2f5a6e", "y": "#e0b04e", "w": "#fff1d6"}); s.image(books, 28, desk - 4)
    # words
    if mobile: fs = (W * P - 44) / (max(width(r_, "pixel", 1) for r_ in ROLES) + .1); s.text(20, 54, "Christopher Yesaya", "pixel", 30, GOLD); typed(s, 20, 102, "pixel", fs, CREAM, ORANGE)
    else: s.text(42, 66, "Christopher Yesaya", "pixel", 44, GOLD); typed(s, 40, 144, "pixel", 108, CREAM, ORANGE)
    s.add("</g>"); s.save("header-m" if mobile else "header")

# ---------- the end of the page: the same window, later that night ----------
def night(mobile):
    W, H = (80, 66) if mobile else (210, 56); s = Svg(W * P, H * P, "The same view at night. Let&apos;s build something"); base, desk = H - 9, H - 8
    s.defs.append(f'<clipPath id="f"><rect width="{W*P}" height="{H*P}" rx="12"/></clipPath>'); s.add('<g clip-path="url(#f)">')
    im = Image.new("RGB", (W, H)); a, b = rgb("#0b1420"), rgb("#1f3347")
    for y in range(H):
        for x in range(W): im.putpixel((x, y), b if (y / H) ** 1.6 > (BAYER[y % 4][x % 4] + .5) / 16 else a)
    d = ImageDraw.Draw(im); mx = 66 if mobile else 186; my = 24 if mobile else 12
    s.image(im); mn, d = cv(W, H); d.ellipse([mx - 6, my - 6, mx + 6, my + 6], fill="#fff1d6"); d.ellipse([mx - 9, my - 8, mx + 3, my + 4], fill=(0, 0, 0, 0)); s.image(mn)
    r = random.Random(8); st = [cv(W, H) for _ in range(2)]
    for i in range(W // 3):
        x, y = r.randrange(W), r.randrange(H - 22)
        if x < (70 if mobile else 132) and 5 < y < (26 if mobile else 24) or abs(x - mx) < 11 and abs(y - my) < 11: continue
        st[i % 2][1].point((x, y), fill=r.choice(["#fff1d6", "#8fa3ad", "#8fa3ad"]))
    s.css += "@keyframes tw{0%,60%{opacity:1}75%,90%{opacity:.15}100%{opacity:1}}.tw{animation:tw 5s steps(4) infinite}"; s.image(st[0][0]); s.image(st[1][0], cls="tw")
    mo = 13 if mobile else 58; near, on = city(W, base, "#0c1623", 4 if not mobile else 9, 4, 15, ["#ffd584", "#ffb45e", "#ffe7a8"]); m, d = cv(W, base + 1)
    if not mobile: monas(d, 150, base, "#a9795a", "#ffc861"); [sh.paste((0, 0, 0, 0), (140, 0, 161, base + 1)) for sh in (near, *on)]
    s.image(near); s.image(m); s.image(on[0])
    s.css += "@keyframes w1{0%,40%{opacity:1}41%,78%{opacity:0}79%,100%{opacity:1}}.w1{animation:w1 9s step-end infinite}.w2{animation:w1 13s step-end -5s infinite}"; s.image(on[1], cls="w1"); s.image(on[2], cls="w2")
    k, d = cv(W, H - desk); d.rectangle([0, 0, W, H], fill="#2c1b16"); d.rectangle([0, 0, W, 0], fill="#6e4329"); s.image(k, 0, desk)
    # the cat has gone to sleep where it sat
    pal = {"c": "#e9a15b", "d": "#c57a38", "e": "#4a2c1f", "w": "#fff1d6"}
    rows = ["...............c...c", "......cccccc...cc.cc", "....cccdccdccc.ccccc", "...cccdccdccdccccccc", "..ccccdccdccceeceecc", "..cccccccccccccwwwcc", "ddcccccccccccccccccc", ".ddddddddddcccwwww.."]
    out = art(rows, pal); rows[1] = "...............cc.cc"; rows[2] = ".....ccdccdcc..ccccc"; breathe = art(rows, pal)
    cx = 50 if mobile else 108; s.frames([out, breathe], cx, desk - 8, 3.2)
    z = [art(q, {"z": "#8fa3ad"}) for q in (["......", "......", "......", "zz....", ".z....", "zz...."], ["...zzz", "....z.", "...zzz", "......", "......", "......"])]; s.frames(z, cx + 20, desk - 16, 3.2)
    if mobile: s.text(20, 56, "Let's build", "pixel", 48, CREAM); s.text(20, 94, "something.", "pixel", 48, GOLD)
    else: s.text(40, 84, "Let's build ", "pixel", 62, CREAM); s.text(40 + width("Let's build ", "pixel", 62), 84, "something.", "pixel", 62, GOLD)
    s.add("</g>"); s.save("night-m" if mobile else "night")

# ---------- what I build: three small machines at work ----------
def machine(kind):
    W, H = 68, 56; s = Svg(W * P, H * P, {"web": "Web apps", "mobile": "Mobile apps", "backend": "Backend systems"}[kind]); s.add(f'<rect width="{W*P}" height="{H*P}" rx="12" fill="{NAVY}"/>')
    def step(k, a, z, D=8): s.css += f"@keyframes {k}{{0%,{a}%{{opacity:0}}{a+.01}%,{z}%{{opacity:1}}{z+.01}%,100%{{opacity:0}}}}.{k}{{animation:{k} {D}s step-end infinite}}"
    def bit(x, y, w, h, c, cls=""): im, d = cv(w, h); d.rectangle([0, 0, w, h], fill=c); s.image(im, x, y, cls)
    if kind == "web":           # a page builds itself, block by block
        bit(11, 7, 46, 32, "#f3ead8"); bit(11, 7, 46, 5, ORANGE); [bit(13 + i * 3, 9, 1, 1, CREAM) for i in range(3)]
        for i, (x, y, w, h, c) in enumerate([(14, 15, 18, 3, "#1f2b3a"), (14, 20, 14, 1, "#9aa7ad"), (14, 22, 16, 1, "#9aa7ad"), (14, 25, 9, 4, "#4f8a5b"), (35, 15, 19, 14, GOLD), (14, 32, 12, 5, "#7fd1b9"), (28, 32, 12, 5, "#7fd1b9"), (42, 32, 12, 5, "#7fd1b9")]): step(f"b{i}", 4 + i * 7, 96); bit(x, y, w, h, c, f"b{i}")
        cur = art(["w.....", "ww....", "www...", "wwww..", "wwwww.", "ww....", ".w...."], {"w": "#0b1420"})
        s.css += "@keyframes cu{0%{transform:translate(92px,-20px)}60%{transform:translate(92px,-20px)}72%,100%{transform:none}}.cu{animation:cu 8s steps(12) infinite}"; s.image(cur, 20, 27, "cu")
    if kind == "mobile":        # a list scrolls under a thumb
        bit(24, 4, 20, 37, "#4c6576"); bit(25, 7, 18, 31, "#f3ead8"); bit(31, 39, 6, 1, "#f3ead8")
        s.defs.append(f'<clipPath id="p"><rect x="{25*P}" y="{12*P}" width="{18*P}" height="{26*P}"/></clipPath>'); s.css += f"@keyframes sc{{0%,12%{{transform:none}}30%,46%{{transform:translateY({-16*P}px)}}64%,80%{{transform:translateY({-32*P}px)}}98%,100%{{transform:none}}}}.sc{{animation:sc 7s steps(8) infinite}}"
        s.add('<g clip-path="url(#p)"><g class="sc">')
        for i in range(8): y = 13 + i * 8; bit(27, y, 14, 6, "#ffffff"); bit(28, y + 1, 4, 4, [ORANGE, GOLD, "#7fd1b9", "#4f8a5b"][i % 4]); bit(34, y + 1, 6, 1, "#1f2b3a"); bit(34, y + 4, 4, 1, "#9aa7ad")
        s.add("</g></g>"); bit(25, 7, 18, 5, ORANGE); bit(27, 9, 7, 1, CREAM)
        bell = art(["..o..", ".ooo.", ".ooo.", "ooooo", "..o.."], {"o": GOLD}); s.frames([bell, Image.new("RGBA", (5, 5))], 49, 9, 1.6); s.frames([Image.new("RGBA", (5, 5)), bell], 50, 9, 1.6)
    if kind == "backend":       # requests go in, lights answer, the disk turns
        for i in range(3):
            y = 8 + i * 11; bit(12, y, 28, 9, "#2f4453"); bit(12, y, 28, 1, "#4c6576"); [bit(27 + k * 3, y + 3, 2, 3, "#101b2b") for k in range(4)]
            for k, c in enumerate(["#7fd1b9", GOLD, ORANGE]): s.css += f"@keyframes l{i}{k}{{0%{{opacity:1}}{30+k*13}%{{opacity:.15}}{60+i*9}%{{opacity:1}}}}.l{i}{k}{{animation:l{i}{k} {.8+.35*k+.2*i:.2f}s step-end infinite}}"; bit(15 + k * 3, y + 4, 2, 2, c, f"l{i}{k}")
        db = art(["..oooooooo..", "oooooooooooo", ".oooooooooo.", "oo........oo", "oooooooooooo", "oooooooooooo", ".oooooooooo.", "oo........oo", "oooooooooooo", "oooooooooooo", ".oooooooooo.", "oo........oo", "oooooooooooo", "oooooooooooo", "..oooooooo.."], {"o": GOLD}); s.image(db, 46, 22)
        for k in range(3): s.css += f"@keyframes g{k}{{0%{{transform:none;opacity:1}}90%{{transform:translate({6*P}px,0);opacity:1}}91%,100%{{opacity:0}}}}.g{k}{{animation:g{k} 1.2s steps(6) {k*.4:.1f}s infinite}}"; bit(40, 25 + k * 4, 1, 1, "#7fd1b9", f"g{k}")
    s.text(W * P / 2, 49 * P + 12, {"web": "Web", "mobile": "Mobile", "backend": "Backend"}[kind], "pixel", 38, CREAM, "middle"); s.save(f"build-{kind}"); s.h += 12; s.save(f"build-{kind}-m")
    f = OUT / f"build-{kind}-m.svg"; f.write_text(f.read_text().replace(f'width="{s.w}" height="{s.h}" viewBox', f'width="{s.w*3}" height="{s.h*3}" viewBox', 1))      # on a phone it fills the column, so the text always goes below

# ---------- tech stack: one tile per logo, in the colours of its brand, with its name underneath ----------
STACK = dict(flutter="Flutter", dart="Dart", laravel="Laravel", php="PHP", microsoftsqlserver="SQL Server", claudecode="Claude Code",
    react="React", javascript="JavaScript", threejs="Three.js", maplibre="MapLibre", vitejs="Vite", framer="Framer Motion",
    nodejs="Node.js", express="Express", postgresql="PostgreSQL", mysql="MySQL", mongodb="MongoDB", firebase="Firebase",
    html5="HTML", css3="CSS", python="Python", git="Git", github="GitHub", githubactions="GitHub Actions",
    vscode="VS Code", postman="Postman", githubcopilot="GitHub Copilot", chatgpt="ChatGPT", deepseek="DeepSeek", opencode="OpenCode")
MAIN = 6      # the first six are the ones used most: warm tiles
BOUNDS = json.loads((ROOT / "logos" / "bounds.json").read_text())   # painted area of each logo, 0 to 1
def tile(key, name, i):
    raw = (ROOT / "logos" / f"{key}.svg").read_text(); vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
    inner = re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1)).replace("xlink:href", "href")
    if key == "mysql": inner = re.sub("#00618a", "#6EC1E4", inner, flags=re.I)      # the brand teal, lifted for a dark tile
    x0, y0, x1, y1 = BOUNDS[key]; w, h = x1 - x0, y1 - y0; k = min(32 / math.sqrt(w * h), 38 / max(w, h)) / vb[2]
    s = Svg(137, 92, name); main = i < MAIN; s.css = f"@keyframes u{{0%,12%,100%{{transform:none}}6%{{transform:translateY(-5px)}}}}.u{{animation:u 6s ease-in-out {i*.1:.2f}s infinite}}"
    s.add(f'<rect width="137" height="92" rx="12" fill="{CREAM if main else NAVY}"/><g class="u"><g transform="translate({68.5-(x0+w/2)*vb[2]*k:.2f} {36-(y0+h/2)*vb[3]*k:.2f}) scale({k:.5f})" fill="{NAVY if main else CREAM}">{inner}</g></g>')
    s.text(68.5, 79, name, "pixel", min(23, 23 * 120 / width(name, "pixel", 23)), NAVY if main else CREAM, "middle"); s.save(f"tech/{key}")

# ---------- links ----------
def button(name, label, icon):
    w = round(width(label, "pixel", 30)) + 74; s = Svg(w, 48, label); s.add(f'<rect width="{w}" height="48" rx="12" fill="{ORANGE}"/>')
    im = art(icon, {"x": "#101b2b"}); b = io.BytesIO(); im.save(b, "PNG"); s.add(f'<image x="16" y="{24-im.height*1.25:.1f}" width="{im.width*2.5}" height="{im.height*2.5}" style="image-rendering:pixelated" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>')
    s.text(54, 34, label, "pixel", 30, "#101b2b"); s.save(f"link-{name}")

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    scene(False); scene(True); night(False); night(True)
    for k in ("web", "mobile", "backend"): machine(k)
    for i, (k, n) in enumerate(STACK.items()): tile(k, n, i)
    button("portfolio", "Portfolio", ["...xxxx...", ".xx.xx.xx.", ".x..xx..x.", "xxxxxxxxxx", "x...xx...x", "x...xx...x", "xxxxxxxxxx", ".x..xx..x.", ".xx.xx.xx.", "...xxxx..."])
    button("linkedin", "LinkedIn", ["xx........", "xx........", "..........", "xx.xx.xxx.", "xx.xxxxxxx", "xx.xxx..xx", "xx.xx...xx", "xx.xx...xx", "xx.xx...xx", "xx.xx...xx"])
    button("email", "Email", ["xxxxxxxxxxxx", "xx........xx", "x.x......x.x", "x..x....x..x", "x...x..x...x", "x....xx....x", "x..........x", "x..........x", "xxxxxxxxxxxx"])
