"""Builds the small visual assets in assets/. The words of the profile live in README.md, not here.
Run: pip install uharfbuzz fonttools && python tools/build.py"""
import base64, json, math, pathlib, re
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
OUT.mkdir(exist_ok=True)

PANEL = "#f4f4f4"   # the light surface shared by the large pieces
THEMES = {   # small pieces are transparent and follow GitHub's page; colour comes only from the technology logos
    "dark": dict(ink="#f0f0f0", mid="#6e6e6e"),
    "light": dict(ink="#1a1a1a", mid="#b8b8b8"),
}

# ---------- text ----------
class Font:
    def __init__(s, name):
        p = ROOT / "fonts" / f"{name}.ttf"
        s.tt = TTFont(p); s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder()
        s.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(p)))); s.upm = s.tt["head"].unitsPerEm
    def shape(s, t):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(s.hb, b)
        return [(s.order[i.codepoint], p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
F = {n: Font(n) for n in ("display", "displaymid", "body", "bodymed", "mono")}

def width(t, font, size, track=0):
    return sum(a for _, a in F[font].shape(t)) * size / F[font].upm + track * len(t)

class Svg:
    def __init__(s, w, h, theme, label, motion=""):
        s.w, s.h, s.c, s.label, s.css, s.body, s.defs, s.glyphs = w, h, THEMES[theme], label, motion, [], [], {}
    def add(s, x): s.body.append(x)
    def text(s, x, y, t, font="body", size=16, fill="ink", anchor="start", track=0, cls=""):
        f = F[font]; k = size / f.upm
        if anchor != "start":
            x -= width(t, font, size, track) * (1 if anchor == "end" else .5)
        out, cx = [], 0
        for g, adv in f.shape(t):
            key = (font, g)
            if key not in s.glyphs:
                pen = SVGPathPen(f.gs, ntos=lambda v: str(round(v))); f.gs[g].draw(pen)
                s.glyphs[key] = (f"g{len(s.glyphs)}", pen.getCommands())
            gid, d = s.glyphs[key]
            if d: out.append(f'<use href="#{gid}" x="{round(cx)}"/>')
            cx += adv + track / k
        c = f' class="{cls}"' if cls else ""
        s.add(f'<g{c}><g fill="{s.c.get(fill, fill)}" transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(out)}</g></g>')
    def para(s, x, y, t, maxw, size=16, lead=24, **kw):
        line = ""
        for word in t.split():
            if line and width(line + " " + word, kw.get("font", "body"), size) > maxw:
                s.text(x, y, line, size=size, **kw); y += lead; line = word
            else: line = (line + " " + word).strip()
        s.text(x, y, line, size=size, **kw)
        return y
    def save(s, name):
        g = "".join(f'<path id="{i}" d="{d}"/>' for i, d in s.glyphs.values() if d)
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{s.label}">'
            f'<style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{"".join(s.defs)}{g}</defs>{"".join(s.body)}</svg>')

# ---------- the liquid ----------
LOOP = 12
EASE = "cubic-bezier(.45,.05,.25,1)"
def liquid(s, name, W, H):
    """Plays the shader frames by fading each one in over the last, so the surface moves without steps."""
    fs = sorted((ROOT / "shader" / "frames").glob(f"{name}-[0-9]*.webp")); n = len(fs); p = 100 / n
    s.css += (f"@keyframes fr{{0%{{opacity:0}}{p:.3f}%,{2*p:.3f}%{{opacity:1}}{2*p+.001:.3f}%,100%{{opacity:0}}}}@keyframes fl{{0%{{opacity:0}}{p:.3f}%{{opacity:1}}{p+.001:.3f}%,100%{{opacity:0}}}}"
              f".f{{animation:fr {LOOP}s linear infinite}}.l{{animation:fl {LOOP}s linear infinite}}")
    for i in range(n + 1):
        ref = f'<image id="i{i}" width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/webp;base64,{base64.b64encode(fs[i].read_bytes()).decode()}"/>' if i < n else '<use href="#i0"/>'
        s.add(f'<g class="{"f" if i < n else "l"}" style="animation-delay:{(i-1)*LOOP/n-LOOP:.2f}s" opacity="{int(i == 0)}">{ref}</g>')

def ending(theme):
    s = Svg(840, 150, theme, "")
    if theme == "dark":
        s.defs.append('<filter id="v" color-interpolation-filters="sRGB" x="0" y="0" width="1" height="1"><feColorMatrix values="0 0 0 0 .94 0 0 0 0 .94 0 0 0 0 .94 -.34 -.33 -.33 0 1"/></filter>'); s.add('<g filter="url(#v)">')
    liquid(s, "end", 840, 150)
    if theme == "dark": s.add("</g>")
    s.save(f"end-{theme}")

# ---------- typed line under the name ----------
ROLES = ["Software Engineer", "Web & Mobile Application Developer", "Backend & API Developer", "Full-Stack Developer"]
def typed(s, x, y, texts, font, size, fill, kern=0):
    """Types and deletes each text letter by letter. Every step lands on a real letter edge."""
    f, u = F[font], size / F[font].upm
    key, back, hold, gap = .062, .030, 1.9, .45
    spans, t = [], 0
    for tx in texts:
        spans.append(t); t += len(tx) * (key + back) + hold + gap
    T = t
    for i, tx in enumerate(texts):
        edge = [0]
        for _, a in f.shape(tx): edge.append(edge[-1] + a * u)
        w = edge[-1]; at = spans[i]; ev = [(0, 0)]
        for j in range(1, len(edge)): ev.append((at + j * key * (1.35 if tx[j-1] == " " else 1), edge[j]))
        t0 = at + len(tx) * key + hold
        for j in range(len(edge) - 2, -1, -1): ev.append((t0 + (len(edge) - 1 - j) * back, edge[j]))
        end = t0 + len(tx) * back + gap
        pc = lambda v: f"{max(0, min(100, v / T * 100)):.3f}%"
        # the window slides right while the text slides back left, so letters appear in place
        s.css += f"@keyframes a{i}{{" + "".join(f"{pc(a)}{{transform:translateX({e-w:.1f}px)}}" for a, e in ev) + f"100%{{transform:translateX({-w:.1f}px)}}}}"
        s.css += f"@keyframes b{i}{{" + "".join(f"{pc(a)}{{transform:translateX({w-e:.1f}px)}}" for a, e in ev) + f"100%{{transform:translateX({w:.1f}px)}}}}"
        s.css += f"@keyframes v{i}{{0%{{opacity:{int(i == 0)}}}{pc(at)}{{opacity:1}}{pc(end)}{{opacity:0}}100%{{opacity:0}}}}"
        rest = at + len(tx) * key
        s.css += f"@keyframes z{i}{{0%{{opacity:1}}" + "".join(f"{pc(rest+.5*k)}{{opacity:{k%2^1}}}" for k in range(1, 4)) + f"{pc(t0)}{{opacity:1}}100%{{opacity:1}}}}"
        s.css += "".join(f".{n}{i}{{animation:{n}{i} {T:.2f}s step-end infinite}}" for n in "abvz")
        s.defs.append(f'<clipPath id="t{i}"><rect x="{x-4}" y="{y-size*1.1:.1f}" width="{w+4:.1f}" height="{size*1.5:.1f}"/></clipPath>')
        s.add(f'<g class="v{i}" opacity="{int(i == 0)}"><g class="a{i}"><g clip-path="url(#t{i})"><g class="b{i}">')
        s.text(x, y, tx, font, size, fill)
        s.add(f'</g></g><rect class="z{i}" x="{x+w+size*.14:.1f}" y="{y-size*.80:.1f}" width="{max(2.5, size*.1):.1f}" height="{size:.1f}" fill="{s.c["ink"]}"/></g></g>')

# ---------- hero: name, role and place live inside the liquid ----------
MW = 320      # GitHub leaves about 293 px for the README on a phone
def hero(mobile):
    W, H = (MW, 290) if mobile else (840, 440)
    s = Svg(W, H, "light", "Christopher Yesaya. " + ", ".join(ROLES).replace("&", "&amp;") + ". Jakarta, Indonesia")
    s.defs.append(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath><linearGradient id="sink" x2="0" y2="1"><stop offset="0" stop-color="{PANEL}" stop-opacity="0"/><stop offset=".52" stop-color="{PANEL}" stop-opacity=".9"/><stop offset="1" stop-color="{PANEL}"/></linearGradient>')
    s.add('<g clip-path="url(#card)">'); liquid(s, "hero-m" if mobile else "hero", W, H)
    m, top = (20, 24) if mobile else (40, 38)
    size = (W - 2 * m) / (width("Christopher", "display", 1) - .055)   # the shader is told the same size and place
    y1 = top + size * .73; fade = 118 if mobile else 150
    s.text(m - size * .045, y1, "Christopher", "display", size); s.text(m - size * .01, y1 + size * .98, "Yesaya", "display", size)
    s.add(f'<rect y="{H-fade}" width="{W}" height="{fade}" fill="url(#sink)"/>')
    if mobile:
        fs = min(17, (W - 2 * m - 6) / max(width(x, "bodymed", 1) for x in ROLES))
        typed(s, m, H - 42, ROLES, "bodymed", fs, "ink"); s.text(m, H - 18, "Jakarta, Indonesia", "body", 14, "#555555")
    else:
        typed(s, m, H - 36, ROLES, "displaymid", 26, "ink"); s.text(W - m, H - 37, "Jakarta, Indonesia", "body", 17, "#555555", anchor="end")
    s.add("</g>"); s.save(f"hero{'-m' if mobile else ''}")

# ---------- what I build: one system, followed by one request from the first tap to the finished report ----------
T = 14
INK, MID, SOFT, LINE, WHITE = "#171717", "#a6a6a6", "#e1e1e1", "#cbcbcb", "#ffffff"
class Scene(Svg):
    n = 0
    def cls(s, frames, ease="linear", extra=""):
        """frames: [(second, css)] over the shared clock; returns a class name."""
        s.n += 1; k = f"x{s.n}"
        s.css += f"@keyframes {k}{{" + "".join(f"{min(a / T * 100, 100):.2f}%{{{c}}}" for a, c in frames) + f"}}.{k}{{{extra}animation:{k} {T}s {ease} infinite}}"
        return k
    def lit(s, a, b, lo=0): return s.cls([(0, f"opacity:{lo}"), (a, f"opacity:{lo}"), (a + .25, "opacity:1"), (b, "opacity:1"), (b + .5, f"opacity:{lo}"), (T, f"opacity:{lo}")])
    def box(s, x, y, w, h, fill="none", stroke=None, rx=4, cls="", sw=1.5):
        s.add(f'<rect{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "") + "/>")
    def card(s, x, y, w, h, rx=12): s.box(x + 5, y + 7, w, h, "#e6e6e6", rx=rx); s.box(x, y, w, h, WHITE, LINE, rx)
    def wire(s, d, a, b, head=14):
        """A line, and the pulse that runs along it between seconds a and b."""
        k = s.cls([(0, f"stroke-dashoffset:{head}"), (a, f"stroke-dashoffset:{head}"), (b, "stroke-dashoffset:-101"), (T, "stroke-dashoffset:-101")])
        s.add(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="2"/><path class="{k}" pathLength="100" d="{d}" fill="none" stroke="{INK}" stroke-width="3.6" stroke-linecap="round" stroke-dasharray="{head} 300" stroke-dashoffset="{head}"/>')
    def tag(s, x, y, lines, a, b, size):
        for i, t in enumerate(lines): s.text(x, y + i * size * 1.25, t, "displaymid", size, INK)
        k = s.cls([(0, "transform:scaleX(0)"), (a, "transform:scaleX(0)"), (a + .6, "transform:none"), (b, "transform:none"), (b + .6, "transform:scaleX(0)"), (T, "transform:scaleX(0)")], EASE, "transform-box:fill-box;transform-origin:left;")
        s.box(x, y + (len(lines) - 1) * size * 1.25 + size * .42, 44, 3, INK, rx=1.5, cls=k)
    def at(s, x, y, k=1): s.add(f'<g transform="translate({x} {y}) scale({k})">')
    def end(s): s.add("</g>")

    def web(s):                 # 300 x 190
        s.card(0, 0, 300, 190); s.add(f'<path d="M0 26H300" stroke="{LINE}" stroke-width="1.5"/>')
        for i in range(3): s.add(f'<circle cx="{16+i*12}" cy="13" r="3.5" fill="{[INK, MID, SOFT][i]}"/>')
        s.box(64, 8, 150, 10, SOFT, rx=5)
        k = s.cls([(0, "transform:scaleX(0);opacity:1"), (1.4, "transform:scaleX(0);opacity:1"), (4, "transform:scaleX(.55);opacity:1"), (10, "transform:scaleX(1);opacity:1"), (10.6, "transform:scaleX(1);opacity:0"), (T, "transform:scaleX(1);opacity:0")], "ease-out", "transform-origin:left;")
        s.box(1, 25, 298, 3, INK, rx=0, cls=k)
        s.box(18, 42, 118, 14, INK, rx=4); s.box(18, 64, 96, 6, SOFT, rx=3); s.box(18, 76, 108, 6, SOFT, rx=3); s.box(18, 88, 70, 6, SOFT, rx=3)
        s.box(18, 104, 74, 22, INK, rx=11); s.box(38, 113, 34, 4, WHITE, rx=2)
        s.box(156, 42, 126, 84, SOFT, rx=8); k = s.cls([(0, "transform:none"), (T / 2, "transform:translateX(16px)"), (T, "transform:none")], "ease-in-out")
        s.defs.append('<clipPath id="wi"><rect x="156" y="42" width="126" height="84" rx="8"/></clipPath>'); s.add(f'<g clip-path="url(#wi)"><path class="{k}" d="M130 126l44-46 28 26 34-40 74 60z" fill="{MID}"/><circle cx="252" cy="64" r="8" fill="{WHITE}"/></g>')
        for i in range(3): s.box(18 + i * 90, 140, 84, 36, "#f2f2f2", SOFT, 7); s.box(28 + i * 90, 150, 40, 5, MID, rx=2.5); s.box(28 + i * 90, 161, 58, 4, SOFT, rx=2)
        k = s.cls([(0, "transform:translate(70px,46px)"), (1, "transform:none"), (3.2, "transform:none"), (5, "transform:translate(70px,46px)"), (T, "transform:translate(70px,46px)")], EASE)
        r_ = s.cls([(0, "opacity:0;transform:scale(.2)"), (1.05, "opacity:0;transform:scale(.2)"), (1.15, "opacity:.8;transform:scale(.4)"), (1.9, "opacity:0;transform:scale(1.5)"), (T, "opacity:0;transform:scale(1.5)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.add(f'<circle class="{r_}" opacity="0" cx="72" cy="116" r="17" fill="none" stroke="{INK}" stroke-width="2.5"/><path class="{k}" d="M72 114v19l5-4.500 4 8 4-2-4-8 6.500-.5z" fill="{INK}" stroke="{WHITE}" stroke-width="1.5"/>')

    def phone(s):               # 104 x 196
        s.card(0, 0, 104, 196, 18); s.defs.append('<clipPath id="ph"><rect x="6" y="8" width="92" height="180" rx="12"/></clipPath>')
        k = s.cls([(0, "transform:none"), (.4, "transform:none"), (1.5, "transform:translateY(-54px)"), (2.6, "transform:translateY(-54px)"), (3.4, "transform:translate(-104px,-54px)"), (10.6, "transform:translate(-104px,-54px)"), (11.6, "transform:none"), (T, "transform:none")], EASE)
        s.add(f'<g clip-path="url(#ph)"><g class="{k}">')
        for i in range(7):
            y = 30 + i * 36; h = i == 3; s.box(14, y, 76, 28, INK if h else "#f2f2f2", rx=7); s.box(20, y + 7, 14, 14, WHITE if h else MID, rx=4); s.box(40, y + 8, 40, 5, WHITE if h else MID, rx=2.5); s.box(40, y + 17, 26, 4, MID if h else SOFT, rx=2)
        s.add("</g>"); k = s.cls([(0, "transform:translateX(104px)"), (2.6, "transform:translateX(104px)"), (3.4, "transform:none"), (10.6, "transform:none"), (11.6, "transform:translateX(104px)"), (T, "transform:translateX(104px)")], EASE, "transform:translateX(104px);")
        s.add(f'<g class="{k}">'); s.box(4, 4, 98, 190, WHITE, rx=0); s.box(14, 28, 76, 58, INK, rx=9); s.box(14, 96, 60, 7, MID, rx=3.5)
        for i in range(3): s.box(14, 112 + i * 11, [76, 76, 44][i], 5, SOFT, rx=2.5)
        s.box(14, 154, 76, 20, "#f2f2f2", LINE, 10); d = s.lit(10, 11); s.box(14, 154, 76, 20, INK, rx=10, cls=d); s.add(f'<path class="{d}" d="M46 164l4 4 8-8" fill="none" stroke="{WHITE}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
        s.box(36, 12, 32, 6, INK, rx=3)
        r_ = s.cls([(0, "opacity:0;transform:scale(.2)"), (2, "opacity:0;transform:scale(.2)"), (2.1, "opacity:.9;transform:scale(.4)"), (2.8, "opacity:0;transform:scale(1.5)"), (T, "opacity:0;transform:scale(1.5)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.add(f'<circle class="{r_}" opacity="0" cx="60" cy="98" r="16" fill="none" stroke="{MID}" stroke-width="3"/>')

    def gates(s, xs, y, t0, step=.75):
        icons = ["M-7-2v-5a7 7 0 0 1 14 0v5M-10-2H10V11H-10z", "M-10 0l7 7L10-7", "M-4-10l-8 10 8 10M4-10l8 10-8 10"]
        for i, x in enumerate(xs):
            s.box(x - 27, y - 29, 54, 58, WHITE, LINE, 12); k = s.lit(t0 + i * step, 9.6); s.box(x - 27, y - 29, 54, 58, INK, rx=12, cls=k)
            s.add(f'<g transform="translate({x} {y})" fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path stroke="{MID}" d="{icons[i]}"/><path class="{k}" stroke="{WHITE}" d="{icons[i]}"/></g>')

    def tables(s, X, w, t0):    # three related tables; a new row arrives and its key is checked back through the others
        for n, (x, y, rows) in enumerate(X):
            h = 32 + rows * 19; s.card(x, y, w, h, 9); s.add(f'<path d="M{x} {y+24}h{w}" stroke="{LINE}" stroke-width="1.5"/>'); s.box(x + 10, y + 9, w * .42, 7, INK, rx=3.5)
            for q in range(rows):
                new = n == 2 and q == rows - 1; yy = y + 33 + q * 19
                k = s.cls([(0, "opacity:0;transform:translateX(18px)"), (t0, "opacity:0;transform:translateX(18px)"), (t0 + .5, "opacity:1;transform:none"), (13.2, "opacity:1;transform:none"), (13.8, "opacity:0;transform:none"), (T, "opacity:0;transform:none")], EASE) if new else ""
                s.add(f'<g class="{k}">' if new else "<g>"); s.box(x + 10, yy, 14, 6, INK if new else MID, rx=3); s.box(x + 32, yy, [w * .5, w * .34, w * .56, w * .42, w * .48][q], 6, MID if new else SOFT, rx=3); s.add("</g>")
            q = rows - 1 if n == 2 else 1; k = s.lit(t0 + .3 + (2 - n) * .7, 8.6); s.box(x + 5, y + 27 + q * 19, w - 10, 18, stroke=INK, rx=6, cls=k, sw=2)

    def hub(s, cx, cy, sats, t0):
        pic = ["M-8-7h16M-8 0h16M-8 7h16", "M-7-9h9l5 5v13h-14z", "M-9 6v-9M0 6v-13M9 6v-6"]
        for i, (x, y) in enumerate(sats):
            dx = 1 if x < cx else -1; s.wire(f"M{cx-dx*40} {cy+(6 if y>cy else -6)}C{cx-dx*78} {cy+(6 if y>cy else -6)} {x+dx*60} {y} {x+dx*25} {y}", t0 + .5 + i * .25, t0 + 1.4 + i * .25, 20)
            s.card(x - 25, y - 25, 50, 50, 14); k = s.lit(t0 + 1.3 + i * .25, 12); s.box(x - 25, y - 25, 50, 50, INK, rx=14, cls=k)
            s.add(f'<g transform="translate({x} {y})" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path stroke="{MID}" d="{pic[i]}"/><path class="{k}" stroke="{WHITE}" d="{pic[i]}"/></g>')
        r_ = s.cls([(0, "opacity:0;transform:scale(1)"), (t0, "opacity:0;transform:scale(1)"), (t0 + .1, "opacity:.6;transform:scale(1)"), (t0 + 1.3, "opacity:0;transform:scale(1.55)"), (T, "opacity:0;transform:scale(1.55)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.css += "@keyframes spin{to{transform:rotate(360deg)}}.spin{transform-box:fill-box;transform-origin:center;animation:spin 14s linear infinite}"
        s.add(f'<circle class="{r_}" opacity="0" cx="{cx}" cy="{cy}" r="44" fill="none" stroke="{INK}" stroke-width="2"/><circle cx="{cx}" cy="{cy}" r="44" fill="{INK}"/><g class="spin"><circle cx="{cx}" cy="{cy}" r="21" fill="none" stroke="{WHITE}" stroke-width="5" pathLength="100" stroke-dasharray="22 11.333"/></g><circle cx="{cx}" cy="{cy}" r="6" fill="{WHITE}"/>')

    def dash(s, t0):            # 244 x 190
        s.card(0, 0, 244, 190); s.add(f'<path d="M42 0V190" stroke="{LINE}" stroke-width="1.5"/>'); s.box(13, 14, 16, 16, INK, rx=5)
        for i in range(4): s.box(14, 48 + i * 22, 14, 6, MID if i == 0 else SOFT, rx=3)
        up = lambda a, b: s.cls([(0, f"transform:scaleY({a})"), (t0, f"transform:scaleY({a})"), (t0 + 1, f"transform:scaleY({b})"), (13, f"transform:scaleY({b})"), (13.8, f"transform:scaleY({a})"), (T, f"transform:scaleY({a})")], EASE, f"transform-box:fill-box;transform-origin:bottom;transform:scaleY({b});")
        for i, (a, b) in enumerate([(.4, .5), (.55, .45), (.35, .65), (.5, .8), (.3, 1)]): s.box(58 + i * 19, 20, 12, 66, INK if i == 4 else MID, rx=3, cls=up(a, b))
        k = s.cls([(0, "stroke-dasharray:38 100"), (t0, "stroke-dasharray:38 100"), (t0 + 1.2, "stroke-dasharray:78 100"), (13, "stroke-dasharray:78 100"), (13.8, "stroke-dasharray:38 100"), (T, "stroke-dasharray:38 100")], EASE)
        s.add(f'<circle cx="196" cy="53" r="27" fill="none" stroke="{SOFT}" stroke-width="10"/><circle class="{k}" pathLength="100" cx="196" cy="53" r="27" fill="none" stroke="{INK}" stroke-width="10" stroke-dasharray="78 100" transform="rotate(-90 196 53)"/>')
        for i in range(4): s.box(58, 102 + i * 20, 172, 14, "#f2f2f2", rx=5); s.box(65, 106 + i * 20, [54, 70, 44, 62][i], 6, MID, rx=3); s.box(196, 106 + i * 20, 26, 6, SOFT, rx=3)
        k = s.lit(t0 + .6, 13); s.box(58, 162, 172, 14, INK, rx=5, cls=k); s.add(f'<g class="{k}">'); s.box(65, 166, 62, 6, WHITE, rx=3); s.box(196, 166, 26, 6, WHITE, rx=3); s.add("</g>")

def build(mobile):
    W, H = (MW, 1318) if mobile else (840, 720)
    s = Scene(W, H, "light", "Animated diagram: a tap in a web page and a phone app passes the API checks, is stored in the database, runs through an automated flow and updates a business dashboard")
    s.add(f'<rect width="{W}" height="{H}" rx="{12 if mobile else 16}" fill="{PANEL}"/>')
    if mobile:
        z = 16.5
        s.wire("M172 240V496", 1.4, 2.8, 8); s.wire("M250 448V496", 2.4, 3, 40); s.wire("M284 586V662", 5.2, 5.9, 30); s.wire("M250 770V890Q250 922 204 926", 7.4, 8.4, 14); s.wire("M204 958H268Q296 958 296 986V1086", 9.2, 10.2, 14)
        s.tag(20, 38, ["Web Applications"], .4, 3, z); s.at(20, 62, .92); s.web(); s.end()
        s.tag(20, 318, ["Mobile", "Applications"], 1, 3.6, z); s.at(192, 262, .95); s.phone(); s.end()
        s.box(23, 501, 280, 92, "#e6e6e6", rx=18); s.box(18, 496, 280, 90, WHITE, LINE, 18); s.wire("M30 541H286", 2.9, 5.2, 10); s.gates([78, 158, 238], 541, 3.3); s.tag(20, 470, ["Backend & APIs"], 2.9, 5.4, z)
        s.tag(20, 636, ["Data & Database Systems"], 5.6, 8.4, z); s.tables([(18, 670, 3), (114, 680, 4), (210, 662, 4)], 90, 5.9)
        s.tag(20, 826, ["Workflow Automation", "& System Integration"], 8.2, 10.6, z); s.hub(160, 942, [(48, 890), (48, 994)], 8.3)
        s.tag(20, 1062, ["Business & Internal Systems"], 10, 13, z); s.at(24, 1086, 1.08); s.dash(10.1); s.end()
    else:
        z = 18
        s.wire("M150 280V348", 1.4, 2.6, 34); s.wire("M432 282V314H200V348", 2.4, 3.2, 16); s.wire("M392 440V536", 5.2, 6, 24); s.wire("M448 598H636", 7.4, 8.3, 18); s.wire("M712 574C760 552 772 500 772 440V280", 9.2, 10.2, 14)
        s.tag(38, 52, ["Web Applications"], .4, 3, z); s.at(38, 84); s.web(); s.end()
        s.tag(381, 34, ["Mobile", "Applications"], 1, 3.6, z); s.at(380, 82); s.phone(); s.end()
        s.tag(562, 52, ["Business & Internal Systems"], 10, 13, 17); s.at(562, 84); s.dash(10.1); s.end()
        s.box(43, 355, 470, 92, "#e6e6e6", rx=20); s.box(38, 348, 470, 92, WHITE, LINE, 20); s.wire("M226 394H492", 2.9, 5.2, 10); s.gates([276, 360, 444], 394, 3.3); s.tag(62, 396, ["Backend & APIs"], 2.9, 5.4, z)
        s.tag(38, 500, ["Data & Database Systems"], 5.6, 8.4, z); s.tables([(38, 532, 4), (184, 546, 5), (330, 536, 5)], 118, 6)
        s.tag(552, 420, ["Workflow Automation", "& System Integration"], 8.2, 10.6, z); s.hub(676, 592, [(560, 520), (560, 664), (790, 660)], 8.3)
    s.save(f"build{'-m' if mobile else ''}")

# ---------- how I work: the order itself, large, with one drawing that follows it ----------
def work(theme, mobile):
    W, H = (MW, 400) if mobile else (840, 372)
    bg, fg, hi, lo, dim = ("#f4f4f4", "#171717", "#ffffff", "#c4c4c4", "#a9a9a9") if theme == "dark" else ("#1b1b1b", "#f4f4f4", "#4d4d4d", "#0c0c0c", "#6f6f6f")
    s = Svg(W, H, theme, "Correct first. Clear second. Fast third.")
    D = 12; on = lambda i: "0%,30%{opacity:1}34%,96%{opacity:VAR}100%{opacity:1}" if i == 0 else f"0%,{i*33.3:.1f}%{{opacity:VAR}}{i*33.3+4:.1f}%,{i*33.3+30:.1f}%{{opacity:1}}{min(i*33.3+34, 99.9):.1f}%,100%{{opacity:VAR}}"
    s.css = "@keyframes fold{to{transform:translateX(var(--w))}}.fold{animation:fold 14s linear infinite}"
    for i in range(3): s.css += f"@keyframes st{i}{{{on(i).replace('VAR', '.34')}}}.st{i}{{animation:st{i} {D}s ease-in-out infinite}}@keyframes gr{i}{{{on(i).replace('VAR', '0')}}}.gr{i}{{animation:gr{i} {D}s ease-in-out infinite}}"
    s.defs.append(f'<linearGradient id="fo"><stop offset="0" stop-color="{hi}" stop-opacity="0"/><stop offset=".42" stop-color="{hi}" stop-opacity=".75"/><stop offset=".55" stop-color="{lo}" stop-opacity=".3"/><stop offset="1" stop-color="{lo}" stop-opacity="0"/></linearGradient><clipPath id="band"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    P = W * .75
    s.add(f'<g clip-path="url(#band)"><rect width="{W}" height="{H}" fill="{bg}"/><g class="fold" style="--w:{P:.0f}px">' + "".join(f'<rect x="{i*P:.0f}" width="{P*.95:.0f}" height="{H}" transform="skewX(-20)" fill="url(#fo)"/>' for i in range(-2, 3)) + "</g></g>")
    for i, a in enumerate(("Correct first.", "Clear second.", "Fast third.")): s.text(19 if mobile else 38, (56 + i * 46) if mobile else (112 + i * 92), a, "display", 34 if mobile else 68, fg, cls=f"st{i}")
    cx, cy, k = (160, 292, 1) if mobile else (708, 186, 1.12)
    s.add(f'<g transform="translate({cx} {cy}) scale({k})" fill="none" stroke="{fg}">')
    # correct: two answers slide until they are the same answer
    s.css += f"@keyframes ca{{0%,3%{{transform:translateX(-38px)}}16%,34%{{transform:none}}100%{{transform:translateX(-38px)}}}}@keyframes cb{{0%,3%{{transform:translateX(38px)}}16%,34%{{transform:none}}100%{{transform:translateX(38px)}}}}.ca{{animation:ca {D}s {EASE} infinite}}.cb{{animation:cb {D}s {EASE} infinite}}@keyframes ck{{0%,17%{{stroke-dashoffset:100}}23%,100%{{stroke-dashoffset:0}}}}.ck{{animation:ck {D}s ease-out infinite}}"
    s.add(f'<g class="gr0" stroke-width="5"><circle class="ca" r="46" stroke="{dim}"/><circle class="cb" r="46"/><path class="ck" pathLength="100" stroke-dasharray="100 100" d="M-19 1l13 13 26-28" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    # clear: crossed lines come to rest side by side
    s.add('<g class="gr1" opacity="0" stroke-width="6" stroke-linecap="round">')
    for i, (rot, dy) in enumerate([(52, 34), (-38, 14), (71, -6), (-64, 8), (28, -30)]):
        y = -52 + i * 26
        s.css += f"@keyframes l{i}{{0%,36%{{transform:translateY({dy}px) rotate({rot}deg)}}50%,100%{{transform:none}}}}.l{i}{{transform-box:fill-box;transform-origin:center;animation:l{i} {D}s {EASE} infinite}}"
        s.add(f'<path class="l{i}" d="M-62 {y}H62.01" {"stroke=" + chr(34) + dim + chr(34) if i % 2 else ""}/>')
    s.add("</g>")
    # fast: the same lines, now that they are straight, can run
    s.css += "@keyframes run{to{stroke-dashoffset:-100}}"
    s.add('<g class="gr2" opacity="0" stroke-width="6" stroke-linecap="round">')
    for i, (d, sp) in enumerate([(34, 1.1), (52, .8), (24, .65), (44, .9), (30, .7)]):
        y = -52 + i * 26; s.add(f'<path d="M-62 {y}H62" stroke="{dim}" stroke-opacity=".35"/><path style="animation:run {sp}s linear infinite" pathLength="100" stroke-dasharray="{d} {100-d}" d="M-62 {y}H62"/>')
    s.add("</g></g>"); s.save(f"work{'-m' if mobile else ''}-{theme}")

# ---------- tech stack: each group is one line of large logos, joined by the same travelling light ----------
STACK = {
    "languages": [("dart", "Dart"), ("php", "PHP"), ("javascript", "JavaScript"), ("python", "Python"), ("html5", "HTML"), ("css3", "CSS")],
    "frontend": [("flutter", "Flutter"), ("react", "React"), ("threejs", "Three.js"), ("vitejs", "Vite"), ("framer", "Framer Motion"), ("maplibre", "MapLibre")],
    "backend": [("laravel", "Laravel"), ("nodejs", "Node.js"), ("express", "Express"), ("firebase", "Firebase"), ("jwt", "JSON Web Tokens")],
    "databases": [("microsoftsqlserver", "SQL Server"), ("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB")],
    "ai": [("claudecode", "Claude Code"), ("githubcopilot", "GitHub Copilot"), ("chatgpt", "ChatGPT"), ("deepseek", "DeepSeek"), ("opencode", "OpenCode")],
    "tools": [("git", "Git"), ("github", "GitHub"), ("githubactions", "GitHub Actions"), ("vscode", "VS Code"), ("postman", "Postman"), ("npm", "npm")],
}
BOUNDS = json.loads((ROOT / "logos" / "bounds.json").read_text())   # painted area of each logo, 0 to 1
def logo(s, key, cx, cy, size):
    raw = (ROOT / "logos" / f"{key}.svg").read_text()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
    inner = re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1))
    inner = re.sub(r'\bid="([^"]+)"', rf'id="{key}-\1"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#{key}-\1)', inner)
    inner = re.sub(r'href="#([^"]+)"', rf'href="#{key}-\1"', inner).replace("xlink:href", "href")
    if key == "mysql" and s.c["ink"] == "#f0f0f0": inner = inner.replace("#00618A", "#4DA3C7").replace("#00618a", "#4DA3C7")   # the brand teal, lifted for black
    x0, y0, x1, y1 = BOUNDS[key]; w, h = x1 - x0, y1 - y0
    # equal visual weight: same painted area, with a cap on the long side
    k = min(size / math.sqrt(w * h), size * 1.22 / max(w, h)) / vb[2]
    tx, ty = cx - (x0 + w / 2) * vb[2] * k, cy - (y0 + h / 2) * vb[3] * k
    s.add(f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.5f})" fill="{s.c["ink"]}">{inner}</g>')

def stack(mobile):
    for g, (key, items) in enumerate(STACK.items()):
        n = len(items); cols = (2 if n == 4 else 3) if mobile else n
        W, tile, size = (MW, 72, 40) if mobile else (840, 96, 56)
        rows = math.ceil(n / cols); H = 16 + rows * 112 if mobile else 176
        s = Svg(W, H, "light", ", ".join(b for _, b in items)); s.add(f'<rect width="{W}" height="{H}" rx="{12 if mobile else 16}" fill="{PANEL}"/>')
        pts = []
        for i in range(n):
            r_, c = divmod(i, cols); inrow = min(cols, n - r_ * cols)
            if mobile: pts.append((W / 2 + (c - (inrow - 1) / 2) * 100, 14 + 112 * r_ + tile / 2))
            else:
                pitch = min(150, (W - 60) / n); pts.append((W / 2 + (i - (n - 1) / 2) * pitch, 74 + (9 if (i + g) % 2 else -9)))
        for r_ in range(rows):      # the line the logos sit on
            q = pts[r_ * cols:(r_ + 1) * cols]; d = f"M0 {q[0][1]}H{q[0][0]}" + "".join(f"C{(a[0]+b[0])/2} {a[1]} {(a[0]+b[0])/2} {b[1]} {b[0]} {b[1]}" for a, b in zip(q, q[1:])) + f"H{W}"
            s.add(f'<path d="{d}" fill="none" stroke="#d6d6d6" stroke-width="2"/><path class="go" style="animation-delay:{g*.6+r_*.5:.1f}s" pathLength="100" d="{d}" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-dasharray="9 200" stroke-dashoffset="9"/>')
        s.css = "@keyframes go{0%{stroke-dashoffset:9}50%,100%{stroke-dashoffset:-101}}.go{animation:go 7s cubic-bezier(.4,0,.6,1) infinite}@keyframes lift{0%,34%,100%{transform:none}14%{transform:translateY(-5px)}}@keyframes edge{0%,36%,100%{opacity:0}14%{opacity:1}}"
        for i, ((k, name), (x, y)) in enumerate(zip(items, pts)):
            r_ = i // cols; dl = g * .6 + r_ * .5 + 3.5 * (x / W) * .92 - .55
            s.add(f'<g style="animation:lift 7s ease-in-out {dl:.2f}s infinite"><rect x="{x-tile/2:.1f}" y="{y-tile/2+5:.1f}" width="{tile}" height="{tile}" rx="{tile*.26:.1f}" fill="#e4e4e4"/><rect x="{x-tile/2:.1f}" y="{y-tile/2:.1f}" width="{tile}" height="{tile}" rx="{tile*.26:.1f}" fill="#fff" stroke="#dedede"/>'
                  f'<rect opacity="0" style="animation:edge 7s ease-in-out {dl:.2f}s infinite" x="{x-tile/2:.1f}" y="{y-tile/2:.1f}" width="{tile}" height="{tile}" rx="{tile*.26:.1f}" fill="none" stroke="{INK}" stroke-width="2"/>')
            logo(s, k, x, y, size * .9); s.add("</g>")
            s.text(x, y + tile / 2 + (22 if mobile else 0), name, "bodymed", 12, INK, anchor="middle") if mobile else s.text(x, 158, name, "bodymed", 15, INK, anchor="middle")
        s.save(f"stack-{key}{'-m' if mobile else ''}")

ICONS = {
    "portfolio": '<circle cx="12" cy="12" r="9.500"/><path d="M2.500 12h19M12 2.500c3 3 4 6 4 9.500s-1 6.500-4 9.500c-3-3-4-6-4-9.500s1-6.500 4-9.500z"/>',
    "linkedin": '<rect x="2.500" y="2.500" width="19" height="19" rx="4"/><path d="M7.500 10.500v6M7.500 7.300v.01M11.500 16.500v-6M11.500 13c0-3 5-3.600 5 0v3.500"/>',
    "email": '<rect x="2.500" y="4.500" width="19" height="15" rx="3.500"/><path d="M3.500 7l8.500 6 8.500-6"/>',
}
def icons(theme):
    for k, d in ICONS.items():
        s = Svg(24, 24, theme, ""); s.add(f'<g fill="none" stroke="{s.c["ink"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{d}</g>'); s.save(f"icon-{k}-{theme}")

if __name__ == "__main__":
    for f in OUT.glob("*.svg"): f.unlink()
    for m in (False, True): hero(m); build(m); stack(m)
    for th in THEMES:
        ending(th); icons(th); work(th, False); work(th, True)
