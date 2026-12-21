"""Builds every SVG in assets/ from the text and lists below.
Run: pip install uharfbuzz fonttools && python tools/build.py
Text becomes outlines, so it looks the same on every device and needs no web font."""
import base64, json, math, pathlib, re
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
OUT.mkdir(exist_ok=True)

THEMES = {   # one soft white theme for every visitor; colour comes only from the technology logos
    "light": dict(panel="#f4f4f4", ink="#171717", mute="#555555", label="#6a6a6a", line="#dcdcdc", form="#bebebe", hot="#171717"),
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
        s.pad = None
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
        x, y, w, h, bg = 0, 0, s.w, s.h, ""
        if s.pad:
            px, top, bottom = s.pad; x, y, w, h = -px, -top, s.w + 2 * px, s.h + top + bottom
            bg = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{14 if w > 400 else 12}" fill="{s.c["panel"]}"/>'
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}" role="img" aria-label="{s.label}">'
            f'<style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{"".join(s.defs)}{g}</defs>{bg}{"".join(s.body)}</svg>')

def uri(name):
    return "data:image/webp;base64," + base64.b64encode((ROOT / "shader" / "frames" / f"{name}.webp").read_bytes()).decode()

MW = 320                      # GitHub leaves about 293 px for the README on a phone
PAD, PADM = 34, 18            # space inside a section panel
DI, MI = 840 - 2 * PAD, MW - 2 * PADM

def pre(mobile, theme): return f"{'m-' if mobile else ''}{theme}"

# ---------- motion system ----------
# One idea everywhere: light slides over a dark liquid, and things it passes react a beat later.
LIQUID = 12         # seconds for one loop of the shader
LIGHT = 7           # seconds between two passes of light along a rule
EASE = "cubic-bezier(.45,.05,.25,1)"

def rule(s, y, x=0, w=None, delay=None):
    """Hairline. With a delay, a short run of light travels along it."""
    w = s.w - x if w is None else w
    s.add(f'<path d="M{x} {y}h{w}" stroke="{s.c["line"]}"/>')
    if delay is None: return
    if "@keyframes run" not in s.css:
        s.css += "@keyframes run{0%{transform:translateX(0)}48%,100%{transform:translateX(var(--d))}}.run{animation:run " + f"{LIGHT}s {EASE} infinite}}"
        s.defs.append(f'<linearGradient id="beam"><stop offset="0" stop-color="{s.c["ink"]}" stop-opacity="0"/><stop offset="1" stop-color="{s.c["ink"]}"/></linearGradient>')
    n = len(s.defs); L = min(150, w * .4)
    s.defs.append(f'<clipPath id="k{n}"><rect x="{x}" y="{y-1}" width="{w}" height="2"/></clipPath>')
    s.add(f'<g clip-path="url(#k{n})"><rect class="run" style="--d:{w+L:.0f}px;animation-delay:{delay:.2f}s" x="{x-L:.1f}" y="{y-1}" width="{L:.1f}" height="2" fill="url(#beam)"/></g>')

# ---------- header: the name lies in a black liquid that rises around every letter ----------
# The surface is a real shader (tools/shader/liquid.glsl) rendered to a seamless loop.
def liquid(s, name, theme, W, H):
    """Plays the rendered frames by fading each one in over the last, so the surface moves without steps."""
    n = len(list((ROOT / "shader" / "frames").glob(f"{name}-{theme}-*.webp"))); p = 100 / n
    s.css += (f"@keyframes fr{{0%{{opacity:0}}{p:.3f}%,{2*p:.3f}%{{opacity:1}}{2*p+.001:.3f}%,100%{{opacity:0}}}}"
              f"@keyframes fl{{0%{{opacity:0}}{p:.3f}%{{opacity:1}}{p+.001:.3f}%,100%{{opacity:0}}}}"
              f".f{{animation:fr {LIQUID}s linear infinite}}.l{{animation:fl {LIQUID}s linear infinite}}")
    for i in range(n + 1):
        ref = f'<image id="i{i}" width="{W}" height="{H}" preserveAspectRatio="none" href="{uri(f"{name}-{theme}-{i:02}")}"/>' if i < n else '<use href="#i0"/>'
        s.add(f'<g class="{"f" if i < n else "l"}" style="animation-delay:{(i-1)*LIQUID/n-LIQUID:.2f}s" opacity="{int(i == 0)}">{ref}</g>')

# ---------- typed line ----------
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
        s.add(f'</g></g><rect class="z{i}" x="{x+w+size*.14:.1f}" y="{y-size*.80:.1f}" width="{max(2.5, size*.1):.1f}" height="{size:.1f}" fill="{s.c["hot"]}"/></g></g>')

def header(theme, mobile):
    W, H = (MW, 290) if mobile else (840, 440)
    s = Svg(W, H, theme, "Christopher Yesaya. " + ", ".join(ROLES).replace("&", "&amp;") + ". Jakarta, Indonesia")
    s.defs.append(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    s.add(f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{s.c["panel"]}"/>')
    liquid(s, "header-m" if mobile else "header", theme, W, H)
    m, top = (20, 24) if mobile else (40, 38)
    size = (W - 2 * m) / (width("Christopher", "display", 1) - .055)   # the shader is told the same size and place
    y1 = top + size * .73; y2 = y1 + size * .98
    s.text(m - size * .045, y1, "Christopher", "display", size)
    s.text(m - size * .01, y2, "Yesaya", "display", size)
    # the liquid sinks into the dark along the bottom, which leaves a quiet line for the roles
    fade = 118 if mobile else 150
    s.defs.append(f'<linearGradient id="sink" x2="0" y2="1"><stop offset="0" stop-color="{s.c["panel"]}" stop-opacity="0"/><stop offset=".52" stop-color="{s.c["panel"]}" stop-opacity=".9"/><stop offset="1" stop-color="{s.c["panel"]}"/></linearGradient>')
    s.add(f'<rect y="{H-fade}" width="{W}" height="{fade}" fill="url(#sink)"/>')
    if mobile:
        fs = min(17, (W - 2 * m - 6) / max(width(x, "bodymed", 1) for x in ROLES))
        typed(s, m, H - 42, ROLES, "bodymed", fs, "ink"); s.text(m, H - 18, "Jakarta, Indonesia", "body", 14, "mute")
    else:
        typed(s, m, H - 36, ROLES, "displaymid", 26, "ink"); s.text(W - m, H - 37, "Jakarta, Indonesia", "body", 17, "mute", anchor="end")
    s.add("</g>")
    if theme == "light": s.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="{11.5 if mobile else 15.5}" fill="none" stroke="{s.c["line"]}"/>')
    s.save(f"header-{pre(mobile, theme)}")

def title(s, t, mobile):
    s.text(-1, 27 if mobile else 34, t, "display", 27 if mobile else 36)


# ---------- about ----------
ABOUT = [
    ("Role", "Software engineer, across the full stack"),
    ("Works at", "PT Gaya Makmur Tractors, on internal systems"),
    ("Cares about", "Data people can trust, code others can change"),
    ("Interested in", "Taking a product from schema to screen"),
]
def about(theme, mobile):
    W, top = (MI, 54) if mobile else (DI, 72)
    s = Svg(W, 0, theme, "About me. " + ". ".join(f"{a}: {b}" for a, b in ABOUT))
    title(s, "About Me", mobile)
    y = top
    for i, (a, b) in enumerate(ABOUT):
        rule(s, y + .5, delay=i * .45)
        if mobile:
            s.text(0, y + 27, a, "bodymed", 14.5, "label")
            y = s.para(0, y + 51, b, W, 17, 23, font="bodymed") + 19
        else:
            s.text(0, y + 39, a, "bodymed", 17, "label"); s.text(190, y + 39.5, b, "displaymid", 21); y += 62
    s.h = y
    s.pad = (PADM, 22, 14) if mobile else (PAD, 30, 18)
    s.save(f"about-{pre(mobile, theme)}")

# ---------- what I build: six small moving diagrams; the words live in README.md as real text ----------
CARD_CSS = f"{EASE} infinite"
def frame(theme, key, label):
    s = Svg(400, 176, theme, label)
    s.bg, s.lo, s.mid, s.hi = "#f4f4f4", "#dadada", "#a3a3a3", "#171717"
    s.add(f'<rect width="400" height="176" rx="6" fill="{s.bg}"/>')
    return s
def box(s, x, y, w, h, fill="none", stroke=None, rx=4, cls="", style=""):
    a = f' class="{cls}"' if cls else ""; b = f' style="{style}"' if style else ""; k = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    s.add(f'<rect{a}{b} x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{k}/>')

def card_business(s):          # a dashboard: bars settle, one row at a time gets attention
    box(s, 74, 28, 252, 120, stroke=s.mid, rx=8); s.add(f'<path d="M116 28v120" stroke="{s.lo}" stroke-width="1.5"/>')
    for i in range(4): box(s, 86, 42 + i * 17, 18, 6, s.hi if i == 0 else s.lo, rx=3)
    s.css += "".join(f"@keyframes bar{i}{{0%,100%{{transform:scaleY({a})}}35%{{transform:scaleY({b})}}70%{{transform:scaleY({c})}}}}" for i, (a, b, c) in enumerate([(.45,.8,.6),(.7,.5,.9),(.55,.95,.7),(.9,.65,.5),(.6,.85,1)]))
    for i in range(5):
        s.css += f".bar{i}{{transform-box:fill-box;transform-origin:bottom;transform:scaleY({[.45,.7,.55,.9,.6][i]});animation:bar{i} 9s {CARD_CSS}}}"
        box(s, 130 + i * 17, 42, 10, 46, s.hi if i == 3 else s.mid, rx=2, cls=f"bar{i}")
    s.add(f'<circle cx="284" cy="65" r="20" fill="none" stroke="{s.lo}" stroke-width="7"/><circle class="arc" pathLength="100" cx="284" cy="65" r="20" fill="none" stroke="{s.hi}" stroke-width="7" stroke-dasharray="64 100" transform="rotate(-90 284 65)"/>')
    s.css += f"@keyframes arc{{0%,100%{{stroke-dasharray:64 100}}40%{{stroke-dasharray:38 100}}70%{{stroke-dasharray:82 100}}}}.arc{{animation:arc 9s {CARD_CSS}}}"
    for i in range(3): box(s, 130, 102 + i * 13, 180, 6, s.lo, rx=3)
    s.css += f"@keyframes row{{0%,28%{{transform:none}}36%,61%{{transform:translateY(13px)}}69%,94%{{transform:translateY(26px)}}100%{{transform:none}}}}.row{{animation:row 9s {CARD_CSS}}}"
    box(s, 130, 102, 62, 6, s.hi, rx=3, cls="row")

def card_web(s):               # one page finding its shape on a wide and a narrow screen
    s.css += "".join(f"@keyframes w{k}{{0%,38%,100%{{{a}}}50%,88%{{{v}}}}}.w{k}{{animation:w{k} 9s {CARD_CSS}}}" for k, a, v in [
        ("l", "transform:none", "transform:translateX(70px)"), ("r", "transform:none", "transform:translateX(-70px)"), ("e", "transform:none", "transform:scaleX(.327)"), ("h", "transform:none", "transform:scaleX(.36)"),
        ("a", "transform:none", "transform:translate(71px,0)"), ("b", "transform:none", "transform:translate(0,30px)"), ("c", "transform:none", "transform:translate(-71px,60px)"), ("t", "opacity:1", "opacity:0")])
    s.css += ".wh,.we{transform-box:fill-box;transform-origin:center}"
    k = f'fill="none" stroke="{s.mid}" stroke-width="1.5"'
    s.add(f'<path class="wl" d="M96 24H88a8 8 0 0 0-8 8v112a8 8 0 0 0 8 8h8" {k}/><path class="wr" d="M304 24h8a8 8 0 0 1 8 8v112a8 8 0 0 1-8 8h-8" {k}/>')
    for y in (23.25, 151.25): box(s, 96, y, 208, 1.5, s.mid, rx=0, cls="we")
    s.add(f'<g class="wl" fill="{s.mid}"><circle cx="94" cy="35" r="2.5"/><circle cx="102" cy="35" r="2.5"/><circle cx="110" cy="35" r="2.5"/></g>')
    box(s, 98, 47, 204, 5, s.lo, rx=2.5, cls="wh")
    s.add('<g class="wt">')
    for x in (98, 169, 240):
        for i, w in enumerate((62, 62, 38)): box(s, x, 98 + i * 13, w, 5, s.lo, rx=2.5)
    s.add("</g>")
    for n, x, f in (("a", 98, s.hi), ("b", 169, s.mid), ("c", 240, s.mid)): box(s, x, 62, 62, 25, f, rx=4, cls="w" + n)

def card_mobile(s):            # a list scrolls, a row is tapped, the detail slides in
    s.defs.append('<clipPath id="ph"><rect x="163" y="19" width="74" height="138" rx="9"/></clipPath>')
    s.css += (f"@keyframes sc{{0%,12%{{transform:none}}28%,46%{{transform:translateY(-34px)}}58%,86%{{transform:translate(-76px,-34px)}}100%{{transform:none}}}}.sc{{animation:sc 9s {CARD_CSS}}}"
              f"@keyframes de{{0%,46%{{transform:translateX(78px)}}58%,86%{{transform:none}}100%{{transform:translateX(78px)}}}}.de{{transform:translateX(78px);animation:de 9s {CARD_CSS}}}"
              "@keyframes tap{0%,37%{opacity:0;transform:scale(.3)}42%{opacity:.9;transform:scale(1)}50%,100%{opacity:0;transform:scale(1.7)}}.tap{transform-box:fill-box;transform-origin:center;animation:tap 9s ease-out infinite}")
    box(s, 160, 16, 80, 144, stroke=s.mid, rx=12)
    s.add('<g clip-path="url(#ph)"><g class="sc">')
    for i in range(7):
        y = 32 + i * 25; f = s.hi if i == 3 else s.lo
        box(s, 170, y, 14, 14, f, rx=4); box(s, 190, y + 1, 38, 5, s.mid if i == 3 else s.lo, rx=2.5); box(s, 190, y + 9, 24, 4, s.lo, rx=2)
    s.add('</g><g class="de">'); box(s, 162, 18, 78, 142, s.bg, rx=0); box(s, 170, 32, 60, 46, s.hi, rx=6); box(s, 170, 88, 48, 6, s.mid, rx=3)
    for i in range(3): box(s, 170, 102 + i * 11, [60, 60, 36][i], 4, s.lo, rx=2)
    s.add(f'</g></g><circle class="tap" opacity="0" cx="200" cy="80" r="13" fill="none" stroke="{s.hi}" stroke-width="2"/>')
    for x, w, h, y in ((92, 44, 64, 56), (264, 52, 36, 84)): box(s, x, y, w, h, stroke=s.lo, rx=7)

def card_api(s):               # a request passes three checks before it is answered
    y = 88
    s.add(f'<path d="M46 {y}H354" stroke="{s.lo}" stroke-width="1.5"/>')
    s.css += "@keyframes rq{0%{transform:none;opacity:0}4%{opacity:1}14%,20%{transform:translateX(78px)}34%,40%{transform:translateX(154px)}54%,60%{transform:translateX(230px)}76%{transform:translateX(308px);opacity:1}82%,100%{transform:translateX(308px);opacity:0}}.rq{animation:rq 6s ease-in-out infinite}"
    for i, x in enumerate((124, 200, 276)):
        a = 13 + i * 20
        s.css += f"@keyframes gt{i}{{0%,{a}%{{opacity:0}}{a+4}%,80%{{opacity:1}}92%,100%{{opacity:0}}}}.gt{i}{{animation:gt{i} 6s linear infinite}}"
        box(s, x - 21, y - 34, 42, 68, s.bg, s.mid, rx=9)
        ic = ['<path d="M-6-2v-4a6 6 0 0 1 12 0v4M-9-2H9V9H-9z"/>', '<path d="M-8 0l5.500 6L8-6"/>', '<path d="M-3-8l-6 8 6 8M3-8l6 8-6 8"/>'][i]
        s.add(f'<g transform="translate({x} {y})" fill="none" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><g stroke="{s.mid}">{ic}</g><g class="gt{i}" stroke="{s.hi}">{ic}</g></g><rect class="gt{i}" x="{x-21}" y="{y-34}" width="42" height="68" rx="9" fill="none" stroke="{s.hi}" stroke-width="1.5"/>')
    s.add(f'<circle class="rq" cx="46" cy="{y}" r="5" fill="{s.hi}"/>')
    s.text(46, y - 14, "GET", "mono", 11, s.mid, anchor="middle"); s.text(354, y - 14, "200", "mono", 11, s.mid, anchor="middle")

def card_data(s):              # three tables, and a key that has to match in all of them
    T = [(60, 36, 4), (164, 62, 5), (268, 30, 4)]
    links = ["M132 68H148V94H164", "M236 108H252V62H268"]
    for d in links: s.add(f'<path d="{d}" fill="none" stroke="{s.lo}" stroke-width="1.5"/>')
    s.css += "@keyframes ln{0%,12%{stroke-dashoffset:22}45%,100%{stroke-dashoffset:-102}}.ln{animation:ln 7s linear infinite}"
    for i, d in enumerate(links): s.add(f'<path class="ln" style="animation-delay:{i*1.6}s" pathLength="100" d="{d}" fill="none" stroke="{s.hi}" stroke-width="2" stroke-dasharray="22 200" stroke-dashoffset="22"/>')
    hot = {0: 1, 1: 1, 2: 1}
    for n, (x, y, rows) in enumerate(T):
        h = 18 + rows * 14; box(s, x, y, 72, h, s.bg, s.mid, rx=6); s.add(f'<path d="M{x} {y+18}h72" stroke="{s.mid}" stroke-width="1.5"/>'); box(s, x + 8, y + 7, 30, 5, s.hi, rx=2.5)
        for r_ in range(rows): box(s, x + 8, y + 25 + r_ * 14, 10, 4, s.mid, rx=2); box(s, x + 24, y + 25 + r_ * 14, [34, 22, 38, 28, 32][r_], 4, s.lo, rx=2)
        a = 8 + n * 22
        s.css += f"@keyframes ky{n}{{0%,{a}%{{opacity:0}}{a+5}%,{a+30}%{{opacity:1}}{a+38}%,100%{{opacity:0}}}}.ky{n}{{animation:ky{n} 7s linear infinite}}"
        r0 = [0, 0, 0][n]; box(s, x + 5, y + 21 + r0 * 14, 62, 12, stroke=s.hi, rx=4, cls=f"ky{n}")

def card_flow(s):              # separate systems feeding one flow that keeps itself going
    pts = [(78, 44), (78, 132), (322, 44), (322, 132)]
    paths = ["M92 44H140Q152 44 152 56V76Q152 88 164 88H178", "M92 132H140Q152 132 152 120V100Q152 88 164 88H178", "M222 88H236Q248 88 248 76V56Q248 44 260 44H308", "M222 88H236Q248 88 248 100V120Q248 132 260 132H308"]
    s.css += "@keyframes fl{0%{stroke-dashoffset:14}55%,100%{stroke-dashoffset:-104}}.fl{animation:fl 4.5s linear infinite}@keyframes tn{to{transform:rotate(360deg)}}.tn{transform-box:fill-box;transform-origin:center;animation:tn 18s linear infinite}"
    for i, d in enumerate(paths):
        s.add(f'<path d="{d}" fill="none" stroke="{s.lo}" stroke-width="1.5"/><path class="fl" style="animation-delay:{[0,.5,2,2.5][i]}s" pathLength="100" d="{d}" fill="none" stroke="{s.hi}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="14 200" stroke-dashoffset="14"/>')
    for i, (x, y) in enumerate(pts):
        box(s, x - 16, y - 16, 32, 32, s.bg, s.mid, rx=9)
        s.add([f'<g fill="{s.mid}"><rect x="{x-7}" y="{y-7}" width="14" height="3.500" rx="1.700"/><rect x="{x-7}" y="{y-1.700}" width="14" height="3.500" rx="1.700"/><rect x="{x-7}" y="{y+3.600}" width="14" height="3.500" rx="1.700"/></g>',
               f'<path d="M{x-6} {y-7}h8l4 4v10h-12z" fill="{s.mid}"/>', f'<circle cx="{x}" cy="{y}" r="6.500" fill="{s.mid}"/>', f'<rect x="{x-4.500}" y="{y-7.500}" width="9" height="15" rx="2.500" fill="{s.mid}"/>'][i])
    s.add(f'<circle cx="200" cy="88" r="22" fill="{s.bg}" stroke="{s.hi}" stroke-width="1.5"/><g class="tn"><circle cx="200" cy="88" r="11" fill="none" stroke="{s.hi}" stroke-width="2.4" pathLength="100" stroke-dasharray="36 14"/></g>')

CARDS = [("business", card_business, "Diagram of a dashboard with charts and a table"), ("web", card_web, "Diagram of a web page changing from a wide to a narrow layout"),
         ("mobile", card_mobile, "Diagram of a phone app opening an item from a list"), ("api", card_api, "Diagram of a request passing access, validation and logic before a response"),
         ("data", card_data, "Diagram of three related database tables"), ("flow", card_flow, "Diagram of separate systems connected through one flow")]
def build(theme, mobile):
    s = Svg(MI if mobile else DI, 34 if mobile else 42, theme, "What I Build"); title(s, "What I Build", mobile)
    s.pad = (PADM, 18, 16) if mobile else (PAD, 26, 24); s.save(f"build-{pre(mobile, theme)}")
    if mobile: return
    for k, draw, label in CARDS:
        s = frame(theme, k, label); draw(s); s.save(f"card-{k}-{theme}")

# ---------- stack ----------
STACK = [
    ("AI Tools", [("claudecode", "Claude Code"), ("githubcopilot", "Copilot"), ("chatgpt", "ChatGPT"), ("deepseek", "DeepSeek"), ("opencode", "OpenCode")]),
    ("Languages", [("dart", "Dart"), ("php", "PHP"), ("javascript", "JavaScript"), ("python", "Python"), ("html5", "HTML"), ("css3", "CSS")]),
    ("Frontend & Mobile", [("flutter", "Flutter"), ("react", "React"), ("threejs", "Three.js"), ("vitejs", "Vite"), ("framer", "Framer Motion")]),
    ("Backend & Databases", [("laravel", "Laravel"), ("firebase", "Firebase"), ("microsoftsqlserver", "SQL Server"), ("postgresql", "PostgreSQL"), ("mysql", "MySQL")]),
    ("Tools & Platforms", [("git", "Git"), ("github", "GitHub"), ("githubactions", "GitHub Actions"), ("vscode", "VS Code"), ("postman", "Postman")]),
]
BOUNDS = json.loads((ROOT / "logos" / "bounds.json").read_text())   # painted area of each logo, 0 to 1
def logo(s, key, cx, cy, size):
    raw = (ROOT / "logos" / f"{key}.svg").read_text()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
    inner = re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1))
    inner = re.sub(r'\bid="([^"]+)"', rf'id="{key}-\1"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#{key}-\1)', inner)
    inner = re.sub(r'href="#([^"]+)"', rf'href="#{key}-\1"', inner).replace("xlink:href", "href")
    if key == "mysql" and s.c["ink"] == "#ffffff": inner = inner.replace("#00618A", "#4DA3C7").replace("#00618a", "#4DA3C7")   # the brand teal, lifted for black
    x0, y0, x1, y1 = BOUNDS[key]; w, h = x1 - x0, y1 - y0
    # equal visual weight: same painted area, with a cap on the long side
    k = min(size / math.sqrt(w * h), size * 1.22 / max(w, h)) / vb[2]
    tx, ty = cx - (x0 + w / 2) * vb[2] * k, cy - (y0 + h / 2) * vb[3] * k
    s.add(f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.5f})" fill="{s.c["ink"]}">{inner}</g>')

def stack(theme, mobile):
    W, cols, left = (MI, 3, 0) if mobile else (DI, 6, 164)
    top, cell, tile = (54, 106, 58) if mobile else (72, 134, 66)
    lab = 40 if mobile else 0
    rows = [math.ceil(len(b) / cols) for _, b in STACK]
    s = Svg(W, top + sum(r * cell + lab for r in rows) + 4, theme, "Tech stack. " + ". ".join(f"{a}: {', '.join(n for _, n in b)}" for a, b in STACK).replace("&", "&amp;"))
    title(s, "Tech Stack", mobile)
    # one slow wave crosses the wall of tiles: a tile rises 3 px and its edge catches the light
    s.css += "@keyframes lift{0%,36%,100%{transform:none}16%{transform:translateY(-3px)}}@keyframes edge{0%,40%,100%{opacity:0}16%{opacity:1}}"
    s.css += "".join(f".q{d}{{animation:lift 9s ease-in-out {d*.3:.1f}s infinite}}.e{d}{{animation:edge 9s ease-in-out {d*.3:.1f}s infinite}}" for d in range(12))
    fill, edge = "#ffffff", "#e3e3e3"
    s.defs.append(f'<linearGradient id="eg" x2="1" y2="1"><stop offset="0" stop-color="{s.c["ink"]}" stop-opacity=".85"/><stop offset=".6" stop-color="{s.c["ink"]}" stop-opacity=".10"/></linearGradient>')
    y, pitch = top, (W - left) / cols
    for n, ((name, items), r) in enumerate(zip(STACK, rows)):
        rule(s, y + .5, delay=n * .45)
        if mobile: s.text(0, y + 27, name, "bodymed", 14.5, "label")
        elif "&" in name:
            a, b = name.split(" & "); s.text(0, y + 60, a + " &", "bodymed", 16, "label"); s.text(0, y + 82, b, "bodymed", 16, "label")
        else: s.text(0, y + 71, name, "bodymed", 16, "label")
        for j, (k, t) in enumerate(items):
            cx = left + pitch * (j % cols + .5); ty = y + lab + (j // cols) * cell + (0 if mobile else 20); d = n + j
            s.add(f'<g class="q{d}"><rect x="{cx-tile/2:.1f}" y="{ty}" width="{tile}" height="{tile}" rx="{tile*.24:.1f}" fill="{fill}" stroke="{edge}"/>'
                  f'<rect class="e{d}" opacity="0" x="{cx-tile/2:.1f}" y="{ty}" width="{tile}" height="{tile}" rx="{tile*.24:.1f}" fill="none" stroke="url(#eg)" stroke-width="1.6"/>')
            logo(s, k, cx, ty + tile / 2, tile * .47)
            s.add("</g>"); s.text(cx, ty + tile + 22, t, "body", 13 if mobile else 13.6, "ink", anchor="middle")
        y += lab + r * cell
    s.pad = (PADM, 22, 14) if mobile else (PAD, 30, 18)
    s.save(f"stack-{pre(mobile, theme)}")

# ---------- philosophy: the page turned inside out ----------
RULES = [
    ("Correct first.", "A total is worked out in one place, so two screens never disagree."),
    ("Clear second.", "Code should read easily for whoever opens it next, me included."),
    ("Fast third.", "Speed counts once the answer is right and the code makes sense."),
]
def philosophy(theme, mobile):
    W, H = (MW, 440) if mobile else (840, 380)
    bg, fg, sub, hi, lo = "#1b1b1b", "#f4f4f4", "#cccccc", "#4d4d4d", "#0f0f0f"   # the single dark accent on the page
    s = Svg(W, H, theme, "How I work. " + " ".join(f"{a} {b}" for a, b in RULES))
    s.add(f'<rect width="{W}" height="{H}" rx="{12 if mobile else 16}" fill="{bg}"/>')
    # folds of light cross the band; the three lines brighten in the order they matter
    s.css = ("@keyframes fold{to{transform:translateX(var(--w))}}.fold{animation:fold 14s linear infinite}"
             + "".join(f"@keyframes st{i}{{0%,{i*30}%{{opacity:{1 if i == 0 else .5}}}{i*30+5}%,{i*30+28}%{{opacity:1}}{i*30+36 if i < 2 else 99}%{{opacity:.5}}100%{{opacity:{1 if i == 0 else .5}}}}}.st{i}{{animation:st{i} 9s ease-in-out infinite}}" for i in range(3)))
    s.defs.append(f'<linearGradient id="fo"><stop offset="0" stop-color="{hi}" stop-opacity="0"/><stop offset=".42" stop-color="{hi}" stop-opacity=".75"/><stop offset=".55" stop-color="{lo}" stop-opacity=".22"/><stop offset="1" stop-color="{lo}" stop-opacity="0"/></linearGradient>'
                  f'<clipPath id="band"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    P = W * .75
    s.add(f'<g clip-path="url(#band)"><g class="fold" style="--w:{P:.0f}px">' + "".join(f'<rect x="{i*P:.0f}" width="{P*.95:.0f}" height="{H}" transform="skewX(-20)" fill="url(#fo)"/>' for i in range(-2, 3)) + '</g></g>')
    if mobile:
        for i, (a, b) in enumerate(RULES):
            y = 62 + i * 134
            s.text(19, y, a, "display", 32, fg, cls=f"st{i}"); s.para(20, y + 30, b, W - 40, 15.5, 22, fill=sub)
    else:
        for i, (a, _) in enumerate(RULES): s.text(38, 92 + i * 68, a, "display", 66, fg, cls=f"st{i}")
        for i, (_, b) in enumerate(RULES): s.para(40 + i * 260, 296, b, 232, 15.5, 22, fill=sub)
    s.save(f"philosophy-{pre(mobile, theme)}")

# ---------- connect ----------
LINKS = [("portfolio", "Portfolio", "chrisyesaya.github.io"), ("linkedin", "LinkedIn", "in/christopheryesaya"), ("email", "Email", "christopher.yesayas@gmail.com")]
def connect(theme, mobile):
    W = MI if mobile else DI
    s = Svg(W, 34 if mobile else 42, theme, "Let's Connect"); title(s, "Let's Connect", mobile)
    s.pad = (PADM, 18, 16) if mobile else (PAD, 26, 24); s.save(f"connect-{pre(mobile, theme)}")
    for i, (k, a, b) in enumerate(LINKS):
        H = 46 if mobile else 36
        s = Svg(W, H, theme, f"{a}: {b}")
        s.css += f"@keyframes go{{0%,30%,100%{{transform:none}}12%{{transform:translate(5px,-5px)}}}}.go{{animation:go {LIGHT}s ease-in-out {1+i*.45:.2f}s infinite}}"
        s.text(0, 19 if mobile else 29, a, "displaymid", 22 if mobile else 30)
        if mobile: s.text(0, 42, b, "body", 14, "mute")
        else: s.text(W - 52, 25, b, "body", 17, "mute", anchor="end")
        x, y = W - 30, H / 2 - 11
        s.add(f'<path class="go" d="M{x} {y+22}L{x+22} {y}M{x+5} {y}h17v17" fill="none" stroke="{s.c["hot"]}" stroke-width="3.2"/>')
        s.pad = (PADM, 14, 14) if mobile else (PAD, 22, 22); s.save(f"link-{k}-{pre(mobile, theme)}")

# ---------- terminal ----------
SESSION = [  # ("$", command typed) or ("ok" / "", output line)
    ("$", "git switch -c feature/clearer-forms"), ("", "Switched to a new branch"),
    ("$", "php artisan migrate"), ("ok", "Database is up to date"),
    ("$", "php artisan test"), ("ok", "Tests passed"),
    ("$", "flutter build web"), ("ok", "Built build/web"),
    ("$", "git push"), ("ok", "Ready for review"),
]
def terminal(theme, mobile):
    W, fs, lead, m = (MW, 12.2, 25, 18) if mobile else (840, 17, 30, 34)
    head = 44 if mobile else 54
    H = head + 18 + lead * (len(SESSION) + 1) + (10 if mobile else 14)
    s = Svg(W, H, theme, "Terminal: " + "; ".join(b for a, b in SESSION if a == "$"))
    bg, edge, ink, mute, dim, hot = "#f4f4f4", "#f4f4f4", "#171717", "#6a6a6a", "#b4b4b4", "#171717"
    s.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="{12 if mobile else 16}" fill="{bg}" stroke="{edge}"/><path d="M1 {head}.5h{W-2}" stroke="#dcdcdc"/>')
    cy = head / 2
    s.add(f'<circle class="i0" cx="{m+5}" cy="{cy}" r="5" fill="{hot}"/><rect class="i1" x="{m+18}" y="{cy-5}" width="20" height="10" rx="5" fill="{dim}"/>')
    s.text(m + 52, cy + 5, "A normal workday", "bodymed", 14 if mobile else 15.5, ink)
    adv = width("m", "mono", fs); px = m + adv * 2
    t, ev, rows = .8, [], []
    for i, (k, tx) in enumerate(SESSION):
        if k == "$": rows.append((t, t + len(tx) * .055)); t += len(tx) * .055 + .35
        else: rows.append((t, t)); t += .85
    end = t; T = round(end + 4.5, 2)
    pc = lambda v: f"{v / T * 100:.3f}%"
    s.css += f"@keyframes i0{{50%{{opacity:.35}}}}.i0{{animation:i0 2s ease-in-out infinite}}@keyframes i1{{50%{{opacity:.45}}}}.i1{{animation:i1 2s ease-in-out -1s infinite}}"
    s.css += f"@keyframes all{{0%{{opacity:1}}{pc(T-.7)}{{opacity:1}}{pc(T-.15)},99.99%{{opacity:0}}100%{{opacity:1}}}}.all{{animation:all {T}s linear infinite}}"
    s.defs.append(f'<clipPath id="tc"><rect x="{m-4}" y="{head+2}" width="{W-m-4}" height="{H-head-8}"/></clipPath>')
    s.add('<g class="all" clip-path="url(#tc)">'); cur = []
    for i, ((k, tx), (a, b)) in enumerate(zip(SESSION, rows)):
        y = head + 18 + lead * (i + .72)
        s.css += f"@keyframes r{i}{{0%{{opacity:0;transform:translateY(5px)}}{pc(a)}{{opacity:0;transform:translateY(5px)}}{pc(a+.22)},100%{{opacity:1;transform:none}}}}.r{i}{{animation:r{i} {T}s ease-out infinite}}"
        s.add(f'<g class="r{i}">')
        if k == "$":
            s.text(m, y, "$", "mono", fs, hot)
            s.text(px, y, tx, "mono", fs, ink)
            # a cover the colour of the terminal steps off the command one letter at a time
            wd = adv * len(tx)
            s.css += f"@keyframes c{i}{{0%{{transform:none;animation-timing-function:step-end}}{pc(a+.05)}{{transform:none;animation-timing-function:steps({len(tx)})}}{pc(b)},100%{{transform:translateX({wd:.2f}px)}}}}.c{i}{{transform:translateX({wd:.2f}px);animation:c{i} {T}s linear infinite}}"
            s.add(f'<rect class="c{i}" x="{px-.5:.1f}" y="{y-fs:.1f}" width="{wd+2:.1f}" height="{fs*1.45:.1f}" fill="{bg}"/>')
            cur += [(a, px, y)] + [(a + .05 + (b - a - .05) * j / len(tx), px + adv * j, y) for j in range(1, len(tx) + 1)]
        else:
            if k == "ok": s.add(f'<path d="M{m+1} {y-fs*.32:.1f}l{fs*.24:.1f} {fs*.26:.1f}l{fs*.42:.1f} {-fs*.52:.1f}" fill="none" stroke="{hot}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
            s.text(px, y, tx, "mono", fs, mute)
        s.add("</g>")
    y = head + 18 + lead * (len(SESSION) + .72)
    s.css += f"@keyframes re{{0%,{pc(end)}{{opacity:0}}{pc(end+.2)},100%{{opacity:1}}}}.re{{animation:re {T}s linear infinite}}"
    s.add('<g class="re">'); s.text(m, y, "$", "mono", fs, hot); s.add("</g>")
    cur = [(0, px, cur[0][2])] + cur + [(end + .1, px, y)]
    s.css += "@keyframes cu{" + "".join(f"{pc(a)}{{transform:translate({cx-px:.1f}px,{cy_-y:.1f}px)}}" for a, cx, cy_ in cur) + f"100%{{transform:none}}}}.cu{{animation:cu {T}s step-end infinite}}"
    bl = [(0, 1), (.4, 0), (.6, 1)] + [(end + .5 * k, k % 2 ^ 1) for k in range(1, int((T - end) * 2))]
    s.css += "@keyframes bl{" + "".join(f"{pc(a)}{{opacity:{o}}}" for a, o in bl) + f"100%{{opacity:1}}}}.bl{{animation:bl {T}s step-end infinite}}"
    s.add(f'<g class="cu"><rect class="bl" x="{px+1:.1f}" y="{y-fs*.86:.1f}" width="{adv*.92:.1f}" height="{fs*1.12:.1f}" fill="{hot}"/></g></g>')
    s.save(f"terminal-{pre(mobile, theme)}")

# ---------- footer: the same liquid, a slit of it ----------
def footer(theme, mobile):
    W, H = (MW, 64) if mobile else (840, 96)
    s = Svg(W, H, theme, "Black liquid moving slowly")
    s.defs.append(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    s.add('<g clip-path="url(#card)">'); liquid(s, "footer-m" if mobile else "footer", theme, W, H); s.add("</g>")
    if theme == "light": s.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="{11.5 if mobile else 15.5}" fill="none" stroke="{s.c["line"]}"/>')
    s.save(f"footer-{pre(mobile, theme)}")

# ---------- small links under the introduction, so they follow the palette instead of the browser's blue ----------
def nav(theme, mobile):
    if mobile: return
    for k, a, _ in LINKS:
        w = width(a, "bodymed", 15); W = round(w + 46)
        s = Svg(W, 34, theme, a); c = s.c["ink"]
        s.add(f'<rect width="{W}" height="34" rx="17" fill="{s.c["panel"]}"/>'); s.text(15, 22, a, "bodymed", 15)
        s.add(f'<path d="M{w+22:.1f} 21.5l8 -8m-6.500 0h6.500v6.500" fill="none" stroke="{c}" stroke-width="1.7"/>')
        s.save(f"nav-{k}-{theme}")

if __name__ == "__main__":
    for f in OUT.glob("*.svg"): f.unlink()
    for th in THEMES:
        for mob in (False, True):
            for draw in (header, about, terminal, build, stack, philosophy, connect, footer, nav): draw(th, mob)
