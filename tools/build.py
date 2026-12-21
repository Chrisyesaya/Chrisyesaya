"""Builds the profile page: one white sheet, cut into slices that touch, so it looks the same in GitHub's light and dark themes.
The words live in this file. It writes assets/ and README.md, which also carries the whole text as real, searchable text.
Run: pip install uharfbuzz fonttools && python tools/build.py"""
import base64, json, math, pathlib, re
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
OUT.mkdir(exist_ok=True)

THEMES = {"light": dict(ink="#1a1a1a", mid="#757575", text="#3a3a3a", wire="#cdcdcd", node="#ffffff", over="#ffffff")}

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
    if not t: return 0
    return sum(a for _, a in F[font].shape(t)) * size / F[font].upm + track * len(t)

class Svg:
    crop, edge = None, ""       # crop: the part of the drawing to show; edge: "top" or "bottom" rounds that end of the sheet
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
    def para(s, x, y, t, maxw, size, lead, fill="text"):
        """Sets a paragraph; **words** become bold. Returns the baseline of its last line."""
        words = [(w, k % 2) for k, part in enumerate(t.split("**")) for w in re.findall(r"\S+\s*|\s+", part)]
        line, cx = [], 0
        def flush():
            px = x
            for w, b in line:
                if w.strip(): s.text(px, y, w.rstrip(), "bodymed" if b else "body", size, "ink" if b else fill)
                px += width(w, "bodymed" if b else "body", size)
        for w, b in words:
            f = "bodymed" if b else "body"
            if line and cx + width(w.rstrip(), f, size) > maxw: flush(); y += lead; line, cx = [], 0
            if not line and not w.strip(): continue
            line.append((w, b)); cx += width(w, f, size)
        flush(); return y
    def save(s, name):
        g = "".join(f'<path id="{i}" d="{d}"/>' for i, d in s.glyphs.values() if d)
        x, y, w, h = s.crop or (0, 0, s.w, s.h); R = 18 if s.edge else 0; q = h + (R if s.edge == "top" else 0); p = y - (R if s.edge == "bottom" else 0); q += y - p; f = OUT / f"{name}.svg"; f.parent.mkdir(exist_ok=True)
        f.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}" preserveAspectRatio="none" role="img" aria-label="{s.label}">'
            f'<style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{"".join(s.defs)}{g}</defs><rect x="{x}" y="{p}" width="{w}" height="{q}" rx="{R}" fill="#ffffff"/>{"".join(s.body)}</svg>')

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

# ---------- hero: name, role and place live inside the liquid, which has no frame ----------
MW = 320      # GitHub leaves about 293 px for the README on a phone
def sheet(s, mobile, y, h, x=0, w=None):
    """Shows the drawing from y to y+h with the margins of the page on both sides."""
    m = 18 if mobile else 44; w = w or (MW if mobile else 840); k = m / (MW if mobile else 840); s.crop = (round(x - w * k, 2), y, round(w * (1 + 2 * k), 2), h)
BODY = {True: (17.5, 26), False: (17.5, 27)}
HEAD = {True: 25, False: 28}
def hero(theme, mobile):
    W, H = (MW, 262) if mobile else (840, 410)
    s = Svg(W, H, theme, "Christopher Yesaya. " + ", ".join(ROLES).replace("&", "&amp;") + ". Jakarta, Indonesia")
    v = .94 if theme == "dark" else .08      # paper becomes transparent, ink takes the colour of the page's text
    s.defs.append(f'<filter id="v" color-interpolation-filters="sRGB" x="0" y="0" width="1" height="1"><feColorMatrix values="0 0 0 0 {v} 0 0 0 0 {v} 0 0 0 0 {v} -.35 -.34 -.34 0 1.002"/></filter>')
    s.add('<g filter="url(#v)">'); liquid(s, "hero-m" if mobile else "hero", W, H); s.add("</g>")
    top = 10 if mobile else 12
    size = (W - 3) / (width("Christopher", "display", 1) - .055)   # the shader is told the same size and place
    y1 = top + size * .73
    s.text(-size * .045, y1, "Christopher", "display", size); s.text(-size * .01, y1 + size * .98, "Yesaya", "display", size)
    if mobile: typed(s, 0, 190, ROLES, "displaymid", 16.5, "ink"); s.text(0, 215, "Jakarta, Indonesia", "body", 15, "mid")
    else: typed(s, 0, 322, ROLES, "displaymid", 29, "ink"); s.text(0, 354, "Jakarta, Indonesia", "body", 18, "mid")
    s.edge = "top"; sheet(s, mobile, *((-18, 278) if mobile else (-36, 446))); s.save(f"hero{'-m' if mobile else ''}")

# ---------- what I build: one system, followed by one request from the first tap to the finished report ----------
T = 14
INK, MID, SOFT, LINE, WHITE = "#171717", "#a6a6a6", "#e1e1e1", "#cbcbcb", "#ffffff"   # inside the devices, the same in both themes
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
    def card(s, x, y, w, h, rx=12): s.box(x, y, w, h, WHITE, LINE, rx)
    def wire(s, d, a, b, head=14, inside=False):
        """A line, and the pulse that runs along it between seconds a and b."""
        k = s.cls([(0, f"stroke-dashoffset:{head}"), (a, f"stroke-dashoffset:{head}"), (b, "stroke-dashoffset:-101"), (T, "stroke-dashoffset:-101")])
        s.add(f'<path d="{d}" fill="none" stroke="{LINE if inside else s.c['wire']}" stroke-width="2"/><path class="data" pathLength="100" d="{d}" fill="none" stroke="{s.c['mid']}" stroke-width="5" stroke-linecap="round" stroke-dasharray="0 25"/><path class="{k}" pathLength="100" d="{d}" fill="none" stroke="{INK if inside else s.c['ink']}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="{head} 300" stroke-dashoffset="{head}"/>')
    def tag(s, x, y, lines, a, b, size):
        for i, t in enumerate(lines): s.text(x, y + i * size * 1.25, t, "displaymid", size, "ink")
        k = s.cls([(0, "transform:scaleX(0)"), (a, "transform:scaleX(0)"), (a + .6, "transform:none"), (b, "transform:none"), (b + .6, "transform:scaleX(0)"), (T, "transform:scaleX(0)")], EASE, "transform-box:fill-box;transform-origin:left;")
        s.box(x, y + (len(lines) - 1) * size * 1.25 + size * .42, 44, 3, s.c["ink"], rx=1.5, cls=k)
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
        s.defs.append('<clipPath id="wi"><rect width="126" height="84" rx="8"/></clipPath>')      # the hero's liquid, playing on the page and on the phone
        s.add('<g transform="translate(156 42)"><g id="lq" clip-path="url(#wi)">'); liquid(s, "screen", 126, 84); s.add("</g></g>")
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
        s.add(f'<g class="{k}">'); s.box(4, 4, 98, 190, WHITE, rx=0); s.add('<svg x="14" y="28" width="76" height="58" viewBox="19 0 88 84" preserveAspectRatio="xMidYMid slice"><use href="#lq"/></svg>'); s.box(14, 96, 60, 7, MID, rx=3.5)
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
            s.box(x - 25, y - 25, 50, 50, s.c["node"], s.c["wire"], 14); k = s.lit(t0 + 1.3 + i * .25, 12); s.box(x - 25, y - 25, 50, 50, s.c["ink"], rx=14, cls=k)
            s.add(f'<g transform="translate({x} {y})" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path stroke="{MID}" d="{pic[i]}"/><path class="{k}" stroke="{s.c['over']}" d="{pic[i]}"/></g>')
        r_ = s.cls([(0, "opacity:0;transform:scale(1)"), (t0, "opacity:0;transform:scale(1)"), (t0 + .1, "opacity:.6;transform:scale(1)"), (t0 + 1.3, "opacity:0;transform:scale(1.55)"), (T, "opacity:0;transform:scale(1.55)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.css += "@keyframes spin{to{transform:rotate(360deg)}}.spin{transform-box:fill-box;transform-origin:center;animation:spin 14s linear infinite}"
        s.add(f'''<circle class="{r_}" opacity="0" cx="{cx}" cy="{cy}" r="44" fill="none" stroke="{s.c['ink']}" stroke-width="2"/><circle cx="{cx}" cy="{cy}" r="44" fill="{s.c['ink']}"/><g class="spin"><circle cx="{cx}" cy="{cy}" r="21" fill="none" stroke="{s.c['over']}" stroke-width="5" pathLength="100" stroke-dasharray="22 11.333"/></g><circle cx="{cx}" cy="{cy}" r="6" fill="{s.c['over']}"/>''')

    def dash(s, t0):            # 244 x 190
        s.card(0, 0, 244, 190); s.add(f'<path d="M42 0V190" stroke="{LINE}" stroke-width="1.5"/>'); s.box(13, 14, 16, 16, INK, rx=5)
        for i in range(4): s.box(14, 48 + i * 22, 14, 6, MID if i == 0 else SOFT, rx=3)
        up = lambda a, b: s.cls([(0, f"transform:scaleY({a})"), (t0, f"transform:scaleY({a})"), (t0 + 1, f"transform:scaleY({b})"), (13, f"transform:scaleY({b})"), (13.8, f"transform:scaleY({a})"), (T, f"transform:scaleY({a})")], EASE, f"transform-box:fill-box;transform-origin:bottom;transform:scaleY({b});")
        for i, (a, b) in enumerate([(.4, .5), (.55, .45), (.35, .65), (.5, .8), (.3, 1)]): s.box(58 + i * 19, 20, 12, 66, INK if i == 4 else MID, rx=3, cls=up(a, b))
        k = s.cls([(0, "stroke-dasharray:38 100"), (t0, "stroke-dasharray:38 100"), (t0 + 1.2, "stroke-dasharray:78 100"), (13, "stroke-dasharray:78 100"), (13.8, "stroke-dasharray:38 100"), (T, "stroke-dasharray:38 100")], EASE)
        s.add(f'<circle cx="196" cy="53" r="27" fill="none" stroke="{SOFT}" stroke-width="10"/><circle class="{k}" pathLength="100" cx="196" cy="53" r="27" fill="none" stroke="{INK}" stroke-width="10" stroke-dasharray="78 100" transform="rotate(-90 196 53)"/>')
        for i in range(4): s.box(58, 102 + i * 20, 172, 14, "#f2f2f2", rx=5); s.box(65, 106 + i * 20, [54, 70, 44, 62][i], 6, MID, rx=3); s.box(196, 106 + i * 20, 26, 6, SOFT, rx=3)
        k = s.lit(t0 + .6, 13); s.box(58, 162, 172, 14, INK, rx=5, cls=k); s.add(f'<g class="{k}">'); s.box(65, 166, 62, 6, WHITE, rx=3); s.box(196, 166, 26, 6, WHITE, rx=3); s.add("</g>")

def build(theme, mobile):
    W, H = (MW, 1318) if mobile else (840, 720)
    s = Scene(W, H, theme, "Animated diagram: a tap in a web page and a phone app passes the API checks, is stored in the database, runs through an automated flow and updates a business dashboard")
    s.css = "@keyframes data{to{stroke-dashoffset:-25}}.data{animation:data 1.6s linear infinite}"
    if mobile:
        sheet(s, True, 12, 1290, 17, 286); z = 16.5
        s.wire("M172 240V496", 1.4, 2.8, 8); s.wire("M250 448V496", 2.4, 3, 40); s.wire("M284 586V662", 5.2, 5.9, 30); s.wire("M250 770V890Q250 922 204 926", 7.4, 8.4, 14); s.wire("M204 958H268Q296 958 296 986V1086", 9.2, 10.2, 14)
        s.tag(20, 38, ["Web Applications"], .4, 3, z); s.at(20, 62, .92); s.web(); s.end()
        s.tag(20, 318, ["Mobile", "Applications"], 1, 3.6, z); s.at(192, 262, .95); s.phone(); s.end()
        s.box(18, 496, 280, 90, WHITE, LINE, 18); s.wire("M30 541H286", 2.9, 5.2, 10, True); s.gates([78, 158, 238], 541, 3.3); s.tag(20, 470, ["Backend & APIs"], 2.9, 5.4, z)
        s.tag(20, 636, ["Data & Database Systems"], 5.6, 8.4, z); s.tables([(18, 670, 3), (114, 680, 4), (210, 662, 4)], 90, 5.9)
        s.tag(20, 826, ["Workflow Automation", "& System Integration"], 8.2, 10.6, z); s.hub(160, 942, [(48, 890), (48, 994)], 8.3)
        s.tag(20, 1062, ["Business & Internal Systems"], 10, 13, z); s.at(24, 1086, 1.08); s.dash(10.1); s.end()
    else:
        sheet(s, False, 8, 692, 37, 779); z = 18
        s.wire("M150 280V348", 1.4, 2.6, 34); s.wire("M432 282V314H200V348", 2.4, 3.2, 16); s.wire("M392 440V536", 5.2, 6, 24); s.wire("M448 598H636", 7.4, 8.3, 18); s.wire("M712 574C760 552 772 500 772 440V280", 9.2, 10.2, 14)
        s.tag(38, 52, ["Web Applications"], .4, 3, z); s.at(38, 84); s.web(); s.end()
        s.tag(381, 34, ["Mobile", "Applications"], 1, 3.6, z); s.at(380, 82); s.phone(); s.end()
        s.tag(562, 52, ["Business & Internal Systems"], 10, 13, 17); s.at(562, 84); s.dash(10.1); s.end()
        s.box(38, 348, 470, 92, WHITE, LINE, 20); s.wire("M226 394H492", 2.9, 5.2, 10, True); s.gates([276, 360, 444], 394, 3.3); s.text(62, 396, "Backend & APIs", "displaymid", z, INK)
        s.tag(38, 500, ["Data & Database Systems"], 5.6, 8.4, z); s.tables([(38, 532, 4), (184, 546, 5), (330, 536, 5)], 118, 6)
        s.tag(552, 420, ["Workflow Automation", "& System Integration"], 8.2, 10.6, z); s.hub(676, 592, [(560, 520), (560, 664), (790, 660)], 8.3)
    s.save(f"build{'-m' if mobile else ''}")

# ---------- how I work: three large lines of type, each resting on one line that behaves the way it says ----------
WORK = [
    ("correct", ("Correctness", "first"), "Data and business logic have one reliable source of truth, so two screens never disagree. When something breaks, I look for where it starts, not where it shows."),
    ("clear", ("Clarity", "second"), "Code should be easy to read and change for whoever works on it next, me included. If it needs a long explanation, it probably needs a simpler shape."),
    ("fast", ("Performance", "with purpose"), "Once the answer is right and the code is clear, I measure and fix what is actually slow, without giving up either of the first two."),
]
def wave(W, y, amp, n, phase=0):
    """A sine line that is flat at both ends, so it can settle into a straight one."""
    q = [(x, y + amp * math.sin(math.pi * x / W) * math.sin(2 * math.pi * n * x / W + phase)) for x in range(0, W + 1, 8)]
    return "M" + "L".join(f"{x} {v:.1f}" for x, v in q)
def work(theme, mobile):
    for i, (key, (a, b), words) in enumerate(WORK):
        size = 316 / width("Performance" if key == "fast" else "Correctness", "display", 1) if mobile else 840 / width("Performance with purpose", "display", 1); W, H = (MW, 164) if mobile else (840, 132); D = 9
        s = Svg(W, H, theme, f"{a} {b}"); y = H - 28
        s.text(W, 13, f"0{i+1}", "mono", 15, "mid", anchor="end")
        if mobile: s.text(-2, 53, a, "display", size); s.text(-1, 96, b, "display", size, "mid")
        else: s.text(-2, 60, a, "display", size); s.text(-2 + width(a + " ", "display", size), 60, b, "display", size, "mid")
        ink, mid = s.c["ink"], s.c["mid"]; st = lambda d, c, w, extra="": s.add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" vector-effect="non-scaling-stroke" {extra}/>')
        if key == "correct":      # two answers become the same answer
            s.css += f"@keyframes m{{0%,8%{{transform:none}}45%,88%{{transform:scaleY(.004)}}100%{{transform:none}}}}.m{{transform-origin:0 {y}px;animation:m {D}s {EASE} infinite}}"
            st(wave(W, y, 22, 1.5), mid, 3.5, 'class="m"'); st(wave(W, y, -22, 1.5), ink, 3.5, 'class="m"')
        elif key == "clear":      # a tangle comes to rest as three plain lines
            for q, (n, ph) in enumerate([(7, 0), (5, 1.8), (9, 3.4)]):
                yy = y + (q - 1) * 11
                s.css += f"@keyframes c{q}{{0%,{6+q*4}%{{transform:none}}{46+q*5}%,88%{{transform:scaleY(.004)}}100%{{transform:none}}}}.c{q}{{transform-origin:0 {yy}px;animation:c{q} {D}s {EASE} infinite}}"
                st(wave(W, yy, (15, 12, 14)[q], n / (2.5 if mobile else 1), ph), [ink, mid, ink][q], 3, f'class="c{q}"')
        else:                     # now that it is straight, it can run
            s.css += "@keyframes run{to{stroke-dashoffset:-100}}"
            for q, (d, sp) in enumerate([(22, 1.5), (34, 1.05), (16, .8)]):
                l = f"M0 {y+(q-1)*11}H{W}"; st(l, s.c["wire"], 3); st(l, ink, 3, f'pathLength="100" stroke-dasharray="{d} {100-d}" style="animation:run {sp}s linear infinite"')
        end = s.para(0, H + 22, words, W, *BODY[mobile]); sheet(s, mobile, -10, end + 34); s.save(f"work-{key}{'-m' if mobile else ''}")

# ---------- tech stack: every logo in its own colours, with its name ----------
STACK = {
    "languages": [("dart", "Dart"), ("javascript", "JavaScript"), ("php", "PHP"), ("python", "Python"), ("html5", "HTML"), ("css3", "CSS")],
    "frontend": [("flutter", "Flutter"), ("react", "React"), ("threejs", "Three.js"), ("maplibre", "MapLibre"), ("vitejs", "Vite"), ("framer", "Framer Motion")],
    "backend": [("laravel", "Laravel"), ("nodejs", "Node.js"), ("express", "Express"), ("firebase", "Firebase"), ("jwt", "JSON Web Tokens")],
    "databases": [("microsoftsqlserver", "SQL Server"), ("mysql", "MySQL"), ("postgresql", "PostgreSQL"), ("mongodb", "MongoDB")],
    "tools": [("git", "Git"), ("githubactions", "GitHub Actions"), ("github", "GitHub"), ("vscode", "VS Code"), ("postman", "Postman"), ("npm", "npm")],
    "ai": [("claudecode", "Claude Code"), ("chatgpt", "ChatGPT"), ("deepseek", "DeepSeek"), ("opencode", "OpenCode"), ("githubcopilot", "GitHub Copilot")],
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

GROUPS = dict(languages="Programming Languages", frontend="Frontend & Mobile", backend="Backend Development", databases="Databases", tools="Tools & Platforms", ai="AI Tools")
STACK_INTRO = "Flutter, Laravel and SQL Server carry most of that work. The rest I reach for when a project needs it."
def stack(mobile):
    s = Svg(MW if mobile else 840, 0, "light", "Tech stack: " + "; ".join(f"{GROUPS[g].replace('&', '&amp;')}: {', '.join(n for _, n in items)}" for g, items in STACK.items()))
    s.css = "@keyframes u{0%,14%,100%{transform:none}7%{transform:translateY(-7px)}}.u{animation:u 7s ease-in-out infinite}"
    size, lead = BODY[mobile]; s.text(0, 40, "Tech Stack", "displaymid", HEAD[mobile], "ink"); y = s.para(0, 80, STACK_INTRO, s.w, size, lead); i = 0
    box, pic, row = (42, 36, 58) if mobile else (54, 46, 74)
    for g, items in STACK.items():
        y += 46 if mobile else 50; s.text(0, y, GROUPS[g], "bodymed", size, "mid"); y += 16; fs = 16.5 if mobile else 17.5
        if mobile: at = [(k % 2 * 156, k // 2) for k in range(len(items))]      # two even columns
        else:
            ws = [box + 9 + width(n, "bodymed", fs) for _, n in items]; gap = min(30, (840 - sum(ws)) / max(1, len(ws) - 1)); at = [(sum(ws[:k]) + gap * k, 0) for k in range(len(ws))]
        for (key, name), (x, r_) in zip(items, at):
            cy = y + r_ * row + row / 2
            s.add(f'<g class="u" style="animation-delay:{i*.12:.2f}s">'); logo(s, key, x + box / 2 - 2, cy, pic); s.add("</g>"); s.text(x + box + 7, cy + 6, name, "bodymed", fs, "ink"); i += 1
        y += (at[-1][1] + 1) * row - 8
    sheet(s, mobile, 0, y + 30); s.save(f"stack{'-m' if mobile else ''}")

# ---------- the written parts ----------
LEAD = "I build web apps, mobile apps and the backend systems that hold them together."
ABOUT = ["I'm **Christopher Yesaya**, a software engineer in Jakarta. I like the whole path of a feature: the screen someone taps, the **API** that answers, and the **database query** that has to be right. At **PT Gaya Makmur Tractors** I work on internal systems, the kind a team opens in the morning and keeps open all day.",
         "That work shaped what I care about. Numbers should match on every page. A screen should still load when the data gets big. And the code should make sense to whoever opens it next. So I start with how people already work, find where it slows them down, and build the simplest thing that fixes it."]
BUILD_INTRO = "Six kinds of work, and one system can touch all of them. Here is a single tap, followed from the screen to the report."
BUILD = ["It starts with what people see. **Web Applications** with a clear component structure that stays reliable when real data arrives, and **Mobile Applications** from one codebase, made for people who are moving, busy and often working with one hand.",
         "Behind the screen, **Backend & APIs** handle sign-in, role-based access, validation and the business rules. **Data & Database Systems** keep the records consistent as they grow, through relational design, query tuning and integrity rules.",
         "Then the work leaves the app. **Workflow Automation & System Integration** connects it to the systems a company already runs, so nobody enters the same thing twice. **Business & Internal Systems** bring it back as dashboards and tools, with every role seeing what it needs."]
WORK_INTRO = "Whatever the tools are, the order stays the same."
SNAKE = "The past year of that work, redrawn every day from my contribution graph."
CONNECT = "Have a role, a project or a question? Email is the fastest way to reach me."
LINKS = [("email", "Email", "christopher.yesayas@gmail.com", "mailto:christopher.yesayas@gmail.com"), ("linkedin", "LinkedIn", "in/christopheryesaya", "https://www.linkedin.com/in/christopheryesaya/"), ("portfolio", "Portfolio", "chrisyesaya.github.io", "https://chrisyesaya.github.io")]

def words(name, mobile, blocks, top=0, bottom=0):
    """A slice of text only. blocks: ("lead" | "head" | "p", text)"""
    W = MW if mobile else 840; size, lead = BODY[mobile]; y = top
    s = Svg(W, 0, "light", " ".join(t for _, t in blocks).replace("**", "").replace("&", "&amp;"))
    for n, (kind, t) in enumerate(blocks):
        if kind == "p": y = s.para(0, y + (lead + (14 if n else 0)), t, W, size, lead)
        elif kind == "head": y += 40 + (24 if n else 0); s.text(0, y, t, "displaymid", HEAD[mobile], "ink"); y += 4
        else:
            fs, ld = (21, 28) if mobile else (27, 36); y += fs; line = ""
            for w in t.split():
                if line and width(line + " " + w, "displaymid", fs) > W: s.text(0, y, line, "displaymid", fs, "ink"); y += ld; line = w
                else: line = (line + " " + w).strip()
            s.text(0, y, line, "displaymid", fs, "ink"); y += 4
    sheet(s, mobile, 0, round(y + 10 + bottom)); s.save(f"{name}{'-m' if mobile else ''}")

def links(mobile):
    W = MW if mobile else 840
    for i, (key, name, show, _) in enumerate(LINKS):
        last = i == len(LINKS) - 1; H = 66 if mobile else 60
        s = Svg(W, 0, "light", f"{name}: {show}"); s.add(f'<path d="M0 .75H{W}" stroke="{s.c["wire"]}" stroke-width="1.5"/>')
        if mobile: s.text(0, 27, name, "body", 15, "mid"); s.text(0, 50, show, "bodymed", 17.5, "ink")
        else: s.text(0, 38, name, "body", 17.5, "mid"); s.text(150, 38, show, "displaymid", 21, "ink")
        ax, ay = W - 14, H / 2 + 6; s.add(f'<path d="M{ax-7} {ay+1}l12-12m-10 0h10v10" fill="none" stroke="{s.c["ink"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
        s.edge = "bottom" if last else ""; sheet(s, mobile, 0, H + (26 if last else 0)); s.save(f"link-{key}{'-m' if mobile else ''}")

def readme():
    pic = lambda n, alt: f'<picture><source media="(max-width: 600px)" srcset="./assets/{n}-m.svg"><img alt="{alt}" src="./assets/{n}.svg" width="100%" align="top"></picture>'
    snake = "https://raw.githubusercontent.com/Chrisyesaya/Chrisyesaya/output/github-snake-sheet.svg"
    page = [pic("hero", "Christopher Yesaya. " + ", ".join(ROLES).replace("&", "and") + ". Jakarta, Indonesia"), pic("about", "About me and what I build"), pic("build", "Animated diagram: one tap travels from a web page and a phone app through the API and database to a business dashboard"),
            pic("build-text", "What I build, in words"), pic("stack", "Tech stack"), pic("work", "How I work"), *(pic(f"work-{k}", " ".join(n)) for k, n, _ in WORK), pic("activity", "GitHub activity"),
            f'<img alt="Snake moving across my GitHub contribution graph" src="{snake}" width="100%" align="top">', pic("connect", "Let us connect"), *(f'<a href="{u}">{pic("link-" + k, n + ": " + show)}</a>' for k, n, show, u in LINKS)]
    p = "\n\n".join
    text = p([f"### {LEAD}", *ABOUT, "### What I Build", *BUILD, "### Tech Stack", STACK_INTRO, "\n".join(f"- **{GROUPS[g]}:** {', '.join(n for _, n in items)}" for g, items in STACK.items()),
              "### How I Work", *(f"**{' '.join(n)}.** {w}" for _, n, w in WORK), "### Let's Connect", " · ".join(f"[{n}]({u})" for _, n, _, u in LINKS)])
    (ROOT.parent / "README.md").write_text('<p>\n' + "\n".join(page) + f"\n</p>\n\n<details>\n<summary>Read this page as text</summary>\n\n{text}\n\n</details>\n")

if __name__ == "__main__":
    import shutil; shutil.rmtree(OUT); OUT.mkdir()
    for m in (False, True):
        hero("light", m); build("light", m); stack(m); work("light", m); links(m)
        words("about", m, [("lead", LEAD), *(("p", t) for t in ABOUT), ("head", "What I Build"), ("p", BUILD_INTRO)], bottom=14)
        words("build-text", m, [("p", t) for t in BUILD], bottom=22)
        words("work", m, [("head", "How I Work"), ("p", WORK_INTRO)], bottom=14)
        words("activity", m, [("head", "GitHub Activity"), ("p", SNAKE)])
        words("connect", m, [("head", "Let's Connect"), ("p", CONNECT)], bottom=20)
    readme()
