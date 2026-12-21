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

THEMES = {
    "dark": dict(panel="#0b0b0d", ink="#f3f2ee", mute="#a4a8b1", line="#2a2e36", blue="#5b7cff", hot="#ff6f43"),
    "light": dict(panel="#eef0f4", ink="#0d0e12", mute="#575c67", line="#d5d9e0", blue="#2f55e8", hot="#f4561f"),
}
BAND = "#2646e0"   # the one solid colour field on the page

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
    def save(s, name, out=None):
        g = "".join(f'<path id="{i}" d="{d}"/>' for i, d in s.glyphs.values() if d)
        ((out or OUT) / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{s.label}">'
            f'<style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{"".join(s.defs)}{g}</defs>{"".join(s.body)}</svg>')


def uri(name):
    return "data:image/webp;base64," + base64.b64encode((ROOT / "ribbon" / f"{name}.webp").read_bytes()).decode()

MW = 320   # GitHub leaves about 293 px for the README on a phone

def pre(mobile, theme): return f"{'m-' if mobile else ''}{theme}"

# ---------- motion system ----------
# One idea everywhere: light travels left to right over cloth, and things it passes react a beat later.
CLOTH = 10          # seconds for one full wave of the header ribbon
LIGHT = 7           # seconds between two passes of light along a rule
EASE = "cubic-bezier(.45,.05,.25,1)"

def rule(s, y, x=0, w=None, delay=None):
    """Hairline. With a delay, a short run of light travels along it."""
    w = s.w - x if w is None else w
    s.add(f'<path d="M{x} {y}h{w}" stroke="{s.c["line"]}"/>')
    if delay is None: return
    if "@keyframes run" not in s.css:
        s.css += "@keyframes run{0%{transform:translateX(0)}48%,100%{transform:translateX(var(--d))}}.run{animation:run " + f"{LIGHT}s {EASE} infinite}}"
        s.defs.append(f'<linearGradient id="beam"><stop offset="0" stop-color="{s.c["blue"]}" stop-opacity="0"/><stop offset=".72" stop-color="{s.c["blue"]}"/><stop offset="1" stop-color="{s.c["hot"]}"/></linearGradient>')
    n = len(s.defs); L = min(150, w * .4)
    s.defs.append(f'<clipPath id="k{n}"><rect x="{x}" y="{y-1}" width="{w}" height="2"/></clipPath>')
    s.add(f'<g clip-path="url(#k{n})"><rect class="run" style="--d:{w+L:.0f}px;animation-delay:{delay:.2f}s" x="{x-L:.1f}" y="{y-1}" width="{L:.1f}" height="2" fill="url(#beam)"/></g>')

# ---------- header: a satin ribbon that passes behind the name, then in front of it ----------
BOXES = json.loads((ROOT / "ribbon" / "boxes.json").read_text())
def cloth(s, key, part, n):
    """Plays rendered frames by fading each one in over the last, so the cloth moves without steps."""
    if "@keyframes fr" not in s.css:
        p = 100 / n
        s.css += (f"@keyframes fr{{0%{{opacity:0}}{p:.3f}%,{2*p:.3f}%{{opacity:1}}{2*p+.001:.3f}%,100%{{opacity:0}}}}"
                  f"@keyframes fl{{0%{{opacity:0}}{p:.3f}%{{opacity:1}}{p+.001:.3f}%,100%{{opacity:0}}}}"
                  f".f{{animation:fr {CLOTH}s linear infinite}}.l{{animation:fl {CLOTH}s linear infinite}}")
    for i in range(n + 1):
        name = f"{key}-{part}-{i % n:02}"; x, y, w, h = BOXES[name]
        d = (i - 1) * CLOTH / n - CLOTH
        ref = f'<image id="{part}{i}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" href="{uri(name)}"/>' if i < n else f'<use href="#{part}0"/>'
        s.add(f'<g class="{"f" if i < n else "l"}" style="animation-delay:{d:.2f}s" opacity="{int(i == 0)}">{ref}</g>')

def filament(s, d, delay, dur, w=1.2):
    """A hair-thin line with a pulse of light running through it."""
    s.add(f'<path d="{d}" fill="none" stroke="{s.c["blue"]}" stroke-opacity=".22" stroke-width="{w}"/>'
          f'<path class="pulse" style="animation-duration:{dur}s;animation-delay:{delay}s" pathLength="100" d="{d}" fill="none" stroke="{s.c["hot"]}" stroke-width="{w+.5}" stroke-linecap="round" stroke-dasharray="7 93" stroke-dashoffset="7"/>')

def header(theme, mobile):
    W, H = (MW, 290) if mobile else (840, 440)
    key = pre(mobile, theme)
    n = len([k for k in BOXES if k.startswith(f"{key}-back-")])
    s = Svg(W, H, theme, "Christopher Yesaya, software engineer in Jakarta, Indonesia")
    s.css = ("@keyframes pulse{0%{stroke-dashoffset:7}70%,100%{stroke-dashoffset:-100}}.pulse{animation:pulse 8s linear infinite}"
             "@keyframes drift{0%,100%{transform:translate(0,0)}50%{transform:translate(var(--x),var(--y))}}.dr{animation:drift 10s ease-in-out infinite}"
             "@keyframes sheen{0%,30%{transform:translateX(0)}75%,100%{transform:translateX(var(--w))}}.sheen{animation:sheen 10s " + EASE + " infinite}"
             "@keyframes aura{0%,100%{transform:translateX(0)}50%{transform:translateX(var(--a))}}.aura{animation:aura 20s ease-in-out infinite}")
    s.defs.append(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    o = .34 if theme == "dark" else .30
    s.defs.append(f'<radialGradient id="ga"><stop offset="0" stop-color="{s.c["blue"]}" stop-opacity="{o}"/><stop offset="1" stop-color="{s.c["blue"]}" stop-opacity="0"/></radialGradient>'
                  f'<radialGradient id="gb"><stop offset="0" stop-color="{s.c["hot"]}" stop-opacity="{o*.62:.2f}"/><stop offset="1" stop-color="{s.c["hot"]}" stop-opacity="0"/></radialGradient>')
    s.add(f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{s.c["panel"]}"/>')
    s.add(f'<ellipse class="aura" style="--a:{W*.38:.0f}px" cx="{W*.22:.0f}" cy="{H*.86:.0f}" rx="{W*.5:.0f}" ry="{H*.62:.0f}" fill="url(#ga)"/>'
          f'<ellipse class="aura" style="--a:{-W*.42:.0f}px" cx="{W*.86:.0f}" cy="{H*.12:.0f}" rx="{W*.42:.0f}" ry="{H*.5:.0f}" fill="url(#gb)"/>')
    q = lambda *v: " ".join(f"{a*W:.0f} {b*H:.0f}" for a, b in v)
    filament(s, f"M{q((-.02,.30))}C{q((.2,.02),(.34,.2),(.5,.5))}S{q((.8,.98),(1.02,.6))}", 0, 9)
    filament(s, f"M{q((-.02,.98))}C{q((.22,.95),(.36,.62),(.52,.56))}S{q((.82,.3),(1.02,.44))}", -4.5, 11)
    cloth(s, key, "back", n)
    m = 20 if mobile else 40
    size = (W - 2 * m) / (width("Christopher", "display", 1) - .055)
    y1 = 24 + size * .73 if mobile else 38 + size * .73
    y2 = y1 + size * .98
    s.text(m - size * .045, y1, "Christopher", "display", size)
    s.text(m - size * .01, y2, "Yesaya", "display", size)
    # a pass of light across the letters, clipped to their shapes
    name = "".join(s.body[-2:]).replace(f'fill="{s.c["ink"]}"', 'fill="#fff"')
    lit = s.c["blue"] if theme == "light" else "#9fb4ff"
    s.defs.append(f'<linearGradient id="sh"><stop offset="0" stop-color="{lit}" stop-opacity="0"/><stop offset=".5" stop-color="{lit}" stop-opacity=".85"/><stop offset="1" stop-color="{lit}" stop-opacity="0"/></linearGradient>')
    s.defs.append(f'<mask id="nm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">{name}</mask>')
    b = W * .3
    s.add(f'<g mask="url(#nm)"><g class="sheen" style="--w:{W+2*b:.0f}px"><rect x="{-b*.55:.0f}" width="{b*.55:.0f}" height="{H}" transform="skewX(-18)" fill="url(#sh)"/></g></g>')
    cloth(s, key, "front", n)
    # loose pieces from the same kit as the icons below, drifting at different depths
    k = .62 if mobile else 1
    for i, (px, py, shape, col, dx, dy, dur) in enumerate([(.93,.40,"c5","hot",-16,10,9), (.70,.36,"p","blue",14,-9,12), (.335,.70,"c4","blue",10,-14,10),
                                             (.47,.90,"p","hot",-12,-8,13), (.60,.965,"c3","blue",18,-6,11), (.965,.93,"c4","hot",-10,-12,9)]):
        x, y = px * W, py * H
        body = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{int(shape[1])*k:.1f}"' if shape[0] == "c" else f'<rect x="{x:.1f}" y="{y:.1f}" width="{20*k:.1f}" height="{7*k:.1f}" rx="{3.5*k:.1f}"'
        s.add(f'<g class="dr" style="--x:{dx*k:.0f}px;--y:{dy*k:.0f}px;animation-duration:{dur}s;animation-delay:-{i*1.7:.1f}s">{body} fill="{s.c[col]}"/></g>')
    s.add("</g>")
    s.save(f"header-{key}")

# ---------- typed line under the header ----------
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

def typing(theme, mobile):
    W, H = (MW, 66) if mobile else (840, 64)
    s = Svg(W, H, theme, ", ".join(ROLES).replace("&", "&amp;") + ". Jakarta, Indonesia")
    if mobile:
        typed(s, 0, 22, ROLES, "bodymed", 17.5, "ink"); s.text(0, 52, "Jakarta, Indonesia", "body", 15, "mute")
    else:
        typed(s, 0, 42, ROLES, "displaymid", 27, "ink"); s.text(W, 40, "Jakarta, Indonesia", "body", 17, "mute", anchor="end")
    s.save(f"typing-{pre(mobile, theme)}")

def title(s, t, mobile):
    s.text(-1, 27 if mobile else 34, t, "display", 27 if mobile else 36)


# ---------- about ----------
ABOUT = [
    ("Builds", "Web apps, mobile apps and the APIs behind them"),
    ("Works at", "PT Gaya Makmur Tractors, on internal systems"),
    ("Every day", "Flutter, Laravel and SQL Server"),
    ("Cares about", "Data people can trust, code others can change"),
    ("Interested in", "Full-stack products, from schema to screen"),
]
def about(theme, mobile):
    W, top = (MW, 54) if mobile else (840, 72)
    s = Svg(W, 0, theme, "About me. " + ". ".join(f"{a}: {b}" for a, b in ABOUT))
    title(s, "About me", mobile)
    y = top
    for i, (a, b) in enumerate(ABOUT):
        rule(s, y + .5, delay=i * .45)
        if mobile:
            s.text(0, y + 27, a, "bodymed", 14.5, "blue")
            y = s.para(0, y + 51, b, W, 17, 23, font="bodymed") + 19
        else:
            s.text(0, y + 39, a, "bodymed", 17, "blue"); s.text(190, y + 39.5, b, "displaymid", 21); y += 62
    s.h = y
    s.save(f"about-{pre(mobile, theme)}")

# ---------- development areas ----------
AREAS = [
    ("mobile", "Mobile apps", "Flutter apps for phone, tablet and web, built from one codebase."),
    ("web", "Web applications", "Responsive interfaces in React and Flutter, from first load to error state."),
    ("api", "Backend and APIs", "REST APIs in Laravel, with validation, access rules and predictable responses."),
    ("db", "Databases", "Relational design and queries in SQL Server, PostgreSQL and MySQL."),
    ("join", "System integration", "Connecting new apps to the databases and tools a company already has."),
    ("arch", "Application architecture", "Role-based systems with clear layers, so features can grow without tangling."),
]
GLYPH_CSS = """
@keyframes g1{0%,55%,100%{transform:none}65%,90%{transform:translateY(-20px)}}
@keyframes g2{0%,50%,100%{transform:none}60%,90%{transform:translateY(-5px)}}
@keyframes g3{0%,50%,100%{transform:none}60%,85%{transform:translateX(-5px)}}
@keyframes g4{0%,50%,100%{transform:none}62%,85%{transform:translateX(9px)}}
@keyframes g4b{0%,50%,100%{transform:none}62%,85%{transform:translateX(-9px)}}
@keyframes g5{0%,50%,100%{transform:none}62%,85%{transform:translateX(-7px)}}
@keyframes g6{0%,50%,100%{transform:none}62%,85%{transform:translateY(4px)}}
""".replace("\n", "") + "".join(f".g{n}{{animation:g{n} {LIGHT}s {EASE} infinite}}" for n in ("1", "2", "3", "4", "4b", "5", "6"))
def glyph(s, k, x, y, delay):
    """Six marks from one kit: 56 px box, one blue form, one orange form. The orange part does the work."""
    b, h = s.c["blue"], s.c["hot"]
    if "@keyframes g1" not in s.css: s.css += GLYPH_CSS
    s.add(f'<g transform="translate({x} {y})">' + {
        "mobile": f'<rect x="11" width="34" height="56" rx="9" fill="{b}"/><circle class="g1" cx="28" cy="38" r="9" fill="{h}"/>',
        "web": f'<path d="M0 25h56v18a9 9 0 0 1-9 9H9a9 9 0 0 1-9-9z" fill="{b}"/><path class="g2" d="M9 5h38a9 9 0 0 1 9 9v6H0v-6a9 9 0 0 1 9-9z" fill="{h}"/>',
        "api": f'<path d="M27 1v54A27 27 0 0 1 27 1z" fill="{b}"/><path class="g3" d="M32 5v46a23 23 0 0 0 0-46z" fill="{h}"/>',
        "db": f'<g fill="{b}"><rect class="g4b" x="9" y="1" width="38" height="15" rx="7.5"/><rect class="g4b" x="9" y="40" width="38" height="15" rx="7.5"/></g><rect class="g4" x="9" y="20.5" width="38" height="15" rx="7.5" fill="{h}"/>',
        "join": f'<circle cx="19" cy="28" r="18" fill="{b}"/><circle class="g5" cx="37.500" cy="28" r="18" fill="{h}"/>',
        "arch": f'<rect y="30" width="26" height="26" rx="6" fill="{b}"/><rect x="30" y="30" width="26" height="26" rx="6" fill="{b}"/><rect class="g6" x="15" width="26" height="26" rx="6" fill="{h}"/>',
    }[k].replace('" ', f'" style="animation-delay:{delay:.2f}s" ', 0) + "</g>")
def areas(theme, mobile):
    cols, W = (1, MW) if mobile else (2, 840)
    top, row, gap = (54, 132, 0) if mobile else (72, 148, 48)
    rows = math.ceil(len(AREAS) / cols); cw = (W - gap * (cols - 1)) / cols
    s = Svg(W, top + rows * row, theme, "Development areas. " + " ".join(f"{t}: {d}" for _, t, d in AREAS))
    title(s, "What I build", mobile)
    for i, (k, t, d) in enumerate(AREAS):
        x, y = (i % cols) * (cw + gap), top + (i // cols) * row
        rule(s, y + .5, x, cw, delay=(i % cols) * .9 + (i // cols) * .45)
        glyph(s, k, x, y + (26 if mobile else 30), 0)
        ind = 72 if mobile else 80; tx = x + ind
        s.text(tx, y + (38 if mobile else 45), t, "displaymid", 18.5 if mobile else 20)
        s.para(tx, y + (62 if mobile else 72), d, cw - ind, 15 if mobile else 16, 21 if mobile else 23, fill="mute")
    s.save(f"areas-{pre(mobile, theme)}")

# ---------- stack ----------
STACK = [
    ("Languages", [("dart", "Dart"), ("php", "PHP"), ("javascript", "JavaScript"), ("python", "Python"), ("html5", "HTML"), ("css3", "CSS")]),
    ("Frontend and mobile", [("flutter", "Flutter"), ("react", "React"), ("threejs", "Three.js"), ("vitejs", "Vite"), ("framer", "Framer Motion")]),
    ("Backend", [("laravel", "Laravel"), ("nodejs", "Node.js"), ("express", "Express"), ("firebase", "Firebase")]),
    ("Databases", [("microsoftsqlserver", "SQL Server"), ("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB")]),
    ("Tools", [("git", "Git"), ("github", "GitHub"), ("githubactions", "Actions"), ("vscode", "VS Code"), ("postman", "Postman"), ("npm", "npm")]),
]
BOUNDS = json.loads((ROOT / "logos" / "bounds.json").read_text())   # painted area of each logo, 0 to 1
def logo(s, key, cx, cy, size):
    raw = (ROOT / "logos" / f"{key}.svg").read_text()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
    inner = re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1))
    inner = re.sub(r'\bid="([^"]+)"', rf'id="{key}-\1"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#{key}-\1)', inner)
    inner = re.sub(r'href="#([^"]+)"', rf'href="#{key}-\1"', inner).replace("xlink:href", "href")
    if key in ("github", "express", "threejs", "framer"):   # black marks follow the text colour
        inner = re.sub(r'fill="#(181616|000|000000)"', "", inner).replace('color="#000"', f'color="{s.c["ink"]}"')
    if key == "mysql" and s.c["ink"] == "#f3f2ee": inner = inner.replace("#00618A", "#6fb3d2").replace("#00618a", "#6fb3d2")
    x0, y0, x1, y1 = BOUNDS[key]; w, h = x1 - x0, y1 - y0
    # equal visual weight: same painted area, with a cap on the long side
    k = min(size / math.sqrt(w * h), size * 1.22 / max(w, h)) / vb[2]
    tx, ty = cx - (x0 + w / 2) * vb[2] * k, cy - (y0 + h / 2) * vb[3] * k
    s.add(f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.5f})" fill="{s.c["ink"]}">{inner}</g>')

def stack(theme, mobile):
    W, cols, left = (MW, 3, 0) if mobile else (840, 6, 180)
    top, cell = (54, 94) if mobile else (72, 124)
    lab = 44 if mobile else 0
    per = [4 if mobile and len(b) == 4 else cols for _, b in STACK]   # four logos fit one row on a phone
    rows = [math.ceil(len(b) / c) for (_, b), c in zip(STACK, per)]
    s = Svg(W, top + sum(r * cell + lab for r in rows) + (6 if mobile else 0), theme,
            "Tech stack. " + ". ".join(f"{a}: {', '.join(n for _, n in b)}" for a, b in STACK))
    title(s, "Tech stack", mobile)
    y = top
    s.css += ("@keyframes lift{0%,40%,100%{transform:translateY(0)}18%{transform:translateY(-5px)}}@keyframes halo{0%,42%,100%{opacity:0}18%{opacity:1}}"
              + "".join(f".q{d}{{animation:lift {LIGHT}s ease-in-out {d*.28:.2f}s infinite}}.h{d}{{animation:halo {LIGHT}s ease-in-out {d*.28:.2f}s infinite}}" for d in range(12)))
    s.defs.append(f'<radialGradient id="halo"><stop offset="0" stop-color="{s.c["blue"]}" stop-opacity=".5"/><stop offset=".45" stop-color="{s.c["blue"]}" stop-opacity=".16"/><stop offset="1" stop-color="{s.c["blue"]}" stop-opacity="0"/></radialGradient>')
    for n, ((name, items), r, cols) in enumerate(zip(STACK, rows, per)):
        pitch = (W - left) / cols
        rule(s, y + .5, delay=n * .45)
        if mobile: s.text(0, y + 28, name, "bodymed", 14.5, "blue")
        elif name == "Frontend and mobile":
            s.text(0, y + 57, "Frontend", "bodymed", 17, "blue"); s.text(0, y + 80, "and mobile", "bodymed", 17, "blue")
        else: s.text(0, y + 68, name, "bodymed", 17, "blue")
        for j, (k, t) in enumerate(items):
            cx = left + pitch * (j % cols + .5); cy = y + lab + (j // cols) * cell + (28 if mobile else 50)
            d = n + j   # the wave runs along each row and down the rows, following the light above it
            s.add(f'<circle class="h{d}" opacity="0" cx="{cx:.1f}" cy="{cy}" r="{44 if mobile else 54}" fill="url(#halo)"/><g class="q{d}">')
            logo(s, k, cx, cy, 36 if mobile else 42)
            s.add("</g>")
            s.text(cx, cy + (40 if mobile else 48), t, "body", 14 if mobile else 14.5, "ink", anchor="middle")
        y += lab + r * cell
    s.save(f"stack-{pre(mobile, theme)}")

# ---------- philosophy: the one solid colour band ----------
RULES = [
    ("Correct first.", "A total is worked out in one place, so two screens never disagree."),
    ("Clear second.", "Code should read easily for whoever opens it next, me included."),
    ("Fast third.", "Speed counts once the answer is right and the code makes sense."),
]
def philosophy(theme, mobile):
    W, H = (MW, 440) if mobile else (840, 380)
    s = Svg(W, H, theme, "How I work. " + " ".join(f"{a} {b}" for a, b in RULES))
    s.add(f'<rect width="{W}" height="{H}" rx="{12 if mobile else 16}" fill="{BAND}"/>')
    # folds of light cross the band; the three lines brighten in the order they matter
    s.css = ("@keyframes fold{to{transform:translateX(var(--w))}}.fold{animation:fold 14s linear infinite}"
             + "".join(f"@keyframes st{i}{{0%,{i*30}%{{opacity:{1 if i == 0 else .58}}}{i*30+5}%,{i*30+28}%{{opacity:1}}{i*30+36 if i < 2 else 99}%{{opacity:.58}}100%{{opacity:{1 if i == 0 else .58}}}}}.st{i}{{animation:st{i} 9s ease-in-out infinite}}" for i in range(3)))
    s.defs.append('<linearGradient id="fo"><stop offset="0" stop-color="#8ea6ff" stop-opacity="0"/><stop offset=".42" stop-color="#8ea6ff" stop-opacity=".34"/><stop offset=".55" stop-color="#0c1f8f" stop-opacity=".30"/><stop offset="1" stop-color="#0c1f8f" stop-opacity="0"/></linearGradient>'
                  f'<clipPath id="band"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    P = W * .75
    s.add(f'<g clip-path="url(#band)"><g class="fold" style="--w:{P:.0f}px">' + "".join(f'<rect x="{i*P:.0f}" width="{P*.95:.0f}" height="{H}" transform="skewX(-20)" fill="url(#fo)"/>' for i in range(-2, 3)) + '</g></g>')
    if mobile:
        for i, (a, b) in enumerate(RULES):
            y = 62 + i * 134
            s.text(19, y, a, "display", 32, "#ffffff", cls=f"st{i}"); s.para(20, y + 30, b, W - 40, 15.5, 22, fill="#e8ecff")
    else:
        for i, (a, _) in enumerate(RULES): s.text(38, 92 + i * 68, a, "display", 66, "#ffffff", cls=f"st{i}")
        for i, (_, b) in enumerate(RULES): s.para(40 + i * 260, 296, b, 232, 15.5, 22, fill="#e8ecff")
    s.save(f"philosophy-{pre(mobile, theme)}")

# ---------- connect ----------
LINKS = [("portfolio", "Portfolio", "chrisyesaya.github.io"), ("linkedin", "LinkedIn", "in/christopheryesaya"), ("email", "Email", "christopher.yesayas@gmail.com")]
def connect(theme, mobile):
    W = MW if mobile else 840
    s = Svg(W, 52 if mobile else 66, theme, "Let's connect"); title(s, "Let's connect", mobile); s.save(f"connect-{pre(mobile, theme)}")
    for i, (k, a, b) in enumerate(LINKS):
        H = 78 if mobile else 84
        s = Svg(W, H, theme, f"{a}: {b}"); rule(s, 1, delay=i * .45)
        s.css += f"@keyframes go{{0%,30%,100%{{transform:none}}12%{{transform:translate(5px,-5px)}}}}.go{{animation:go {LIGHT}s ease-in-out {2.6+i*.45:.2f}s infinite}}"
        s.text(0, 36 if mobile else 54, a, "displaymid", 23 if mobile else 32)
        if mobile: s.text(0, 60, b, "body", 15, "mute")
        else: s.text(W - 56, 51, b, "body", 17, "mute", anchor="end")
        x, y = W - 28, H / 2 - 11
        x -= 5; s.add(f'<path class="go" d="M{x} {y+22}L{x+22} {y}M{x+5} {y}h17v17" fill="none" stroke="{s.c["hot"]}" stroke-width="3.4"/>')
        s.save(f"link-{k}-{pre(mobile, theme)}")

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
    bg, edge, ink, mute = ("#0b0b0d", "#2a2e36", "#f3f2ee", "#9398a3") if theme == "dark" else ("#10131c", "#10131c", "#f3f2ee", "#9aa0ae")
    blue, hot = THEMES["dark"]["blue"], THEMES["dark"]["hot"]
    s.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="{12 if mobile else 16}" fill="{bg}" stroke="{edge}"/><path d="M1 {head}.5h{W-2}" stroke="#2a2e36"/>')
    cy = head / 2
    s.add(f'<circle class="i0" cx="{m+5}" cy="{cy}" r="5" fill="{hot}"/><rect class="i1" x="{m+18}" y="{cy-5}" width="20" height="10" rx="5" fill="{blue}"/>')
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
            if k == "ok": s.add(f'<path d="M{m+1} {y-fs*.32:.1f}l{fs*.24:.1f} {fs*.26:.1f}l{fs*.42:.1f} {-fs*.52:.1f}" fill="none" stroke="{blue}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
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

# ---------- footer: the same cloth, lying flat ----------
def footer(theme, mobile):
    W, H = (MW, 64) if mobile else (840, 96)
    key = f"foot-{pre(mobile, theme)}"
    s = Svg(W, H, theme, "A satin ribbon moving slowly")
    s.defs.append(f'<linearGradient id="fe"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".12" stop-color="#fff"/><stop offset=".88" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                  f'<mask id="fm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#fe)"/></mask>')
    s.add('<g mask="url(#fm)">')
    cloth(s, key, "back", len([k for k in BOXES if k.startswith(f"{key}-back-")]))
    s.add("</g>")
    s.save(f"footer-{pre(mobile, theme)}")

if __name__ == "__main__":
    for f in OUT.glob("*.svg"): f.unlink()
    for th in THEMES:
        for mob in (False, True):
            for draw in (header, typing, about, terminal, areas, stack, philosophy, connect, footer): draw(th, mob)
