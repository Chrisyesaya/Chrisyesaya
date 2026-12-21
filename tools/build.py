"""Builds the small visual assets in assets/. The words of the profile live in README.md, not here.
Run: pip install uharfbuzz fonttools && python tools/build.py"""
import base64, json, math, pathlib, re
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
OUT.mkdir(exist_ok=True)

THEMES = {   # everything is transparent and sits on GitHub's own page; colour comes only from the technology logos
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

# ---------- the liquid: it opens the page and closes it ----------
LOOP = 12
def liquid(name, theme, W, H, label):
    """Plays the shader frames by fading each one in over the last. The frames are ink on white.
    Light page: no edge at all. Dark page: the hero stays a light surface, the ending turns into light on dark."""
    s = Svg(W, H, theme, label); hero = name.startswith("hero")
    fs = sorted((ROOT / "shader" / "frames").glob(f"{name}-[0-9]*.webp")); n = len(fs); p = 100 / n
    s.css = (f"@keyframes fr{{0%{{opacity:0}}{p:.3f}%,{2*p:.3f}%{{opacity:1}}{2*p+.001:.3f}%,100%{{opacity:0}}}}@keyframes fl{{0%{{opacity:0}}{p:.3f}%{{opacity:1}}{p+.001:.3f}%,100%{{opacity:0}}}}"
             f".f{{animation:fr {LOOP}s linear infinite}}.l{{animation:fl {LOOP}s linear infinite}}")
    if theme == "dark" and hero: s.defs.append(f'<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>'); s.add('<g clip-path="url(#c)">')
    if theme == "dark" and not hero:
        s.defs.append('<filter id="v" color-interpolation-filters="sRGB" x="0" y="0" width="1" height="1"><feColorMatrix values="0 0 0 0 .94 0 0 0 0 .94 0 0 0 0 .94 -.34 -.33 -.33 0 1"/></filter>'); s.add('<g filter="url(#v)">')
    for i in range(n + 1):
        ref = f'<image id="i{i}" width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/webp;base64,{base64.b64encode(fs[i].read_bytes()).decode()}"/>' if i < n else '<use href="#i0"/>'
        s.add(f'<g class="{"f" if i < n else "l"}" style="animation-delay:{(i-1)*LOOP/n-LOOP:.2f}s" opacity="{int(i == 0)}">{ref}</g>')
    if theme == "dark": s.add((f'<rect width="{W}" height="{H}" fill="#000" fill-opacity=".05"/>' if hero else "") + "</g>")
    s.save(f"{name}-{theme}")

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

def typing(theme):
    s = Svg(520, 34, theme, ", ".join(ROLES).replace("&", "&amp;")); typed(s, 1, 24, ROLES, "bodymed", 21, "ink"); s.save(f"typing-{theme}")
    s = Svg(300, 34, theme, ""); typed(s, 1, 23, ROLES, "bodymed", 17, "ink"); s.save(f"typing-m-{theme}")

# ---------- six small marks for What I Build: 56 px, one grey form, one bright form that does the work ----------
EASE = "cubic-bezier(.45,.05,.25,1)"
MARKS = {
    "business": ("<rect y='30' width='14' height='26' rx='5' fill='G'/><rect x='21' y='16' width='14' height='40' rx='5' fill='G'/><rect class='m' x='42' width='14' height='56' rx='5' fill='I'/>", "transform-origin:bottom", "scaleY(.45)"),
    "web": ("<path d='M0 25h56v18a9 9 0 0 1-9 9H9a9 9 0 0 1-9-9z' fill='G'/><path class='m' d='M9 5h38a9 9 0 0 1 9 9v6H0v-6a9 9 0 0 1 9-9z' fill='I'/>", "", "translateY(-5px)"),
    "mobile": ("<rect x='11' width='34' height='56' rx='9' fill='G'/><circle class='m' cx='28' cy='39' r='9' fill='I'/>", "", "translateY(-22px)"),
    "api": ("<path d='M27 1v54A27 27 0 0 1 27 1z' fill='G'/><path class='m' d='M32 5v46a23 23 0 0 0 0-46z' fill='I'/>", "", "translateX(-5px)"),
    "data": ("<rect x='4' y='1' width='42' height='15' rx='7.5' fill='G'/><rect x='4' y='40' width='42' height='15' rx='7.5' fill='G'/><rect class='m' x='4' y='20.5' width='42' height='15' rx='7.5' fill='I'/>", "", "translateX(10px)"),
    "flow": ("<circle cx='19' cy='28' r='18' fill='G'/><circle class='m' cx='38' cy='28' r='18' fill='I'/>", "", "translateX(-9px)"),
}
def marks(theme):
    for i, (k, (shape, origin, move)) in enumerate(MARKS.items()):
      for H in (62, 150):      # the tall canvas keeps wrapped text beside the mark on phones
        s = Svg(76, H, theme, ""); c = s.c
        s.css = f".m{{transform-box:fill-box;{origin};animation:m 7s {EASE} {i*.5}s infinite}}@keyframes m{{0%,45%,100%{{transform:none}}60%,85%{{transform:{move}}}}}"
        s.add('<g transform="translate(0 4)">' + shape.replace("'G'", f"'{c['mid']}'").replace("'I'", f"'{c['ink']}'").replace("'", '"') + "</g>"); s.save(f"mark-{k}-{"m-" if H > 62 else ""}{theme}")

# ---------- technology logos: same painted area each, drifting 2 px on a slow wave ----------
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

LOGOS = ["claudecode", "githubcopilot", "chatgpt", "deepseek", "opencode", "dart", "php", "javascript", "python", "html5", "css3", "flutter", "react", "threejs", "vitejs",
         "framer", "laravel", "firebase", "microsoftsqlserver", "postgresql", "mysql", "git", "github", "githubactions", "vscode", "postman"]
THEMED = {"githubcopilot", "chatgpt", "opencode", "threejs", "framer", "github", "mysql"}      # black marks follow the page
def logos(theme):
    for i, k in enumerate(LOGOS):
        if theme == "dark" and k not in THEMED: continue
        s = Svg(44, 42, theme, "")
        s.css = f"@keyframes d{{50%{{transform:translateY(-2.5px)}}}}.d{{animation:d 6s ease-in-out {-(i%6)*.7:.1f}s infinite}}"
        s.add('<g class="d">'); logo(s, k, 20, 22, 29); s.add("</g>"); s.save(f"logo-{k}-{theme}" if k in THEMED else f"logo-{k}")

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
    for th in THEMES:
        liquid("hero", th, 840, 330, "Abstract black and white liquid, moving slowly"); liquid("hero-m", th, 320, 200, "Abstract black and white liquid, moving slowly")
        liquid("end", th, 840, 150, "")
        for draw in (typing, marks, logos, icons): draw(th)
