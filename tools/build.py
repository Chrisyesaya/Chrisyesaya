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
F = {n: Font(n) for n in ("display", "displaymid", "body", "bodymed")}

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

# ---------- header: a satin ribbon that passes behind the name, then in front of it ----------
def header(theme, mobile):
    W, H = (MW, 340) if mobile else (840, 440)
    key = pre(mobile, theme)
    s = Svg(W, H, theme, "Christopher Yesaya, software engineer in Jakarta, Indonesia")
    # both light states share one outline, so fading between them reads as light moving over cloth
    s.css = ("@keyframes lit{0%,100%{opacity:0}50%{opacity:1}}.lit{animation:lit 9s ease-in-out infinite}"
             "@keyframes float{0%,100%{transform:translateY(-3px)}50%{transform:translateY(4px)}}.float{animation:float 9s ease-in-out infinite}")
    box = f'x="0" y="-8" width="{W}" height="{H+16}" preserveAspectRatio="none"'
    s.defs.append(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{12 if mobile else 16}"/></clipPath>')
    s.add(f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{s.c["panel"]}"/>')
    s.add(f'<g class="float"><image {box} href="{uri(key+"-back")}"/><image class="lit" {box} href="{uri(key+"-back2")}"/></g>')
    m = 20 if mobile else 40
    size = (W - 2 * m) / (width("Christopher", "display", 1) - .055)
    y1 = 24 + size * .73 if mobile else 38 + size * .73
    y2 = y1 + size * .98
    s.text(m - size * .045, y1, "Christopher", "display", size)
    s.text(m - size * .01, y2, "Yesaya", "display", size)
    s.add(f'<g class="float"><image {box} href="{uri(key+"-front")}"/><image class="lit" {box} href="{uri(key+"-front2")}"/></g>')
    if mobile:
        s.text(m, H - 20, "Software engineer", "bodymed", 14.5)
        s.text(W - m, H - 20, "Jakarta, Indonesia", "body", 14.5, "mute", anchor="end")
    else:
        s.text(300, H - 63, "Software engineer", "bodymed", 21)   # sits in the gap between the two folds
        s.text(300, H - 36, "Jakarta, Indonesia", "body", 21, "mute")
    s.add("</g>")
    s.save(f"header-{key}")

def title(s, t, mobile):
    s.text(-1, 27 if mobile else 34, t, "display", 27 if mobile else 36)

def rule(s, y, x=0): s.add(f'<path d="M{x} {y}H{s.w}" stroke="{s.c["line"]}"/>')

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
    for a, b in ABOUT:
        rule(s, y + .5)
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
def glyph(s, k, x, y):
    """Six marks from one kit: 56 px box, one blue form, one orange form."""
    b, h = s.c["blue"], s.c["hot"]
    s.add(f'<g transform="translate({x} {y})">' + {
        "mobile": f'<rect x="11" width="34" height="56" rx="9" fill="{b}"/><circle cx="28" cy="38" r="9" fill="{h}"/>',
        "web": f'<path d="M0 25h56v18a9 9 0 0 1-9 9H9a9 9 0 0 1-9-9z" fill="{b}"/><path d="M9 4h38a9 9 0 0 1 9 9v7H0v-7a9 9 0 0 1 9-9z" fill="{h}"/>',
        "api": f'<path d="M27 1v54A27 27 0 0 1 27 1z" fill="{b}"/><path d="M32 5v46a23 23 0 0 0 0-46z" fill="{h}"/>',
        "db": f'<rect y="1" width="56" height="15" rx="7.5" fill="{b}"/><rect y="20.500" width="56" height="15" rx="7.500" fill="{h}"/><rect y="40" width="56" height="15" rx="7.500" fill="{b}"/>',
        "join": f'<path d="M26.500 11.600A18 18 0 1 0 26.500 44.400A22.500 22.500 0 0 1 26.500 11.600z" fill="{b}"/><circle cx="37.500" cy="28" r="18" fill="{h}"/>',
        "arch": f'<rect y="30" width="26" height="26" rx="6" fill="{b}"/><rect x="30" y="30" width="26" height="26" rx="6" fill="{b}"/><rect x="15" width="26" height="26" rx="6" fill="{h}"/>',
    }[k] + "</g>")
def areas(theme, mobile):
    cols, W = (1, MW) if mobile else (2, 840)
    top, row, gap = (54, 132, 0) if mobile else (72, 148, 48)
    rows = math.ceil(len(AREAS) / cols); cw = (W - gap * (cols - 1)) / cols
    s = Svg(W, top + rows * row, theme, "Development areas. " + " ".join(f"{t}: {d}" for _, t, d in AREAS))
    title(s, "What I build", mobile)
    for i, (k, t, d) in enumerate(AREAS):
        x, y = (i % cols) * (cw + gap), top + (i // cols) * row
        s.add(f'<path d="M{x} {y+.5}h{cw}" stroke="{s.c["line"]}"/>')
        glyph(s, k, x, y + (26 if mobile else 30))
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
    for (name, items), r, cols in zip(STACK, rows, per):
        pitch = (W - left) / cols
        rule(s, y + .5)
        if mobile: s.text(0, y + 28, name, "bodymed", 14.5, "blue")
        elif name == "Frontend and mobile":
            s.text(0, y + 57, "Frontend", "bodymed", 17, "blue"); s.text(0, y + 80, "and mobile", "bodymed", 17, "blue")
        else: s.text(0, y + 68, name, "bodymed", 17, "blue")
        for j, (k, t) in enumerate(items):
            cx = left + pitch * (j % cols + .5); cy = y + lab + (j // cols) * cell + (28 if mobile else 50)
            logo(s, k, cx, cy, 36 if mobile else 42)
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
    if mobile:
        for i, (a, b) in enumerate(RULES):
            y = 62 + i * 134
            s.text(19, y, a, "display", 32, "#ffffff"); s.para(20, y + 30, b, W - 40, 15.5, 22, fill="#dfe5ff")
    else:
        for i, (a, _) in enumerate(RULES): s.text(38, 92 + i * 68, a, "display", 66, "#ffffff")
        for i, (_, b) in enumerate(RULES): s.para(40 + i * 260, 296, b, 232, 15.5, 22, fill="#dfe5ff")
    s.save(f"philosophy-{pre(mobile, theme)}")

# ---------- connect ----------
LINKS = [("portfolio", "Portfolio", "chrisyesaya.github.io"), ("linkedin", "LinkedIn", "in/christopheryesaya"), ("email", "Email", "christopher.yesayas@gmail.com")]
def connect(theme, mobile):
    W = MW if mobile else 840
    s = Svg(W, 52 if mobile else 66, theme, "Let's connect"); title(s, "Let's connect", mobile); s.save(f"connect-{pre(mobile, theme)}")
    for k, a, b in LINKS:
        H = 78 if mobile else 84
        s = Svg(W, H, theme, f"{a}: {b}"); rule(s, .5)
        s.text(0, 36 if mobile else 54, a, "displaymid", 23 if mobile else 32)
        if mobile: s.text(0, 60, b, "body", 15, "mute")
        else: s.text(W - 56, 51, b, "body", 17, "mute", anchor="end")
        x, y = W - 28, H / 2 - 11
        s.add(f'<path d="M{x} {y+22}L{x+22} {y}M{x+5} {y}h17v17" fill="none" stroke="{s.c["hot"]}" stroke-width="3.4"/>')
        s.save(f"link-{k}-{pre(mobile, theme)}")

if __name__ == "__main__":
    for f in OUT.glob("*.svg"): f.unlink()
    for th in THEMES:
        for mob in (False, True):
            for draw in (header, about, areas, stack, philosophy, connect): draw(th, mob)
