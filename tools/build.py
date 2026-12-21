"""Builds the pictures in assets/. They carry no words: everything there is to read lives in README.md.
Colours, silk and hairlines come from chrisyesaya.github.io (source/src/styles.css and components/Silk.jsx).
Run: python tools/build.py"""
import base64, json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
OUT.mkdir(exist_ok=True)

THEMES = {   # dark is the site itself: --ink, --bone and its hairlines. light is the same set turned over.
    "dark": dict(ink="#EDEBE6", mid="#8B8A86", soft="#33373d", line="#3b3f46", fill="#1b1f25", face="#101419"),
    "light": dict(ink="#0E0E0E", mid="#9b9994", soft="#e3e1dc", line="#cfcdc7", fill="#f3f2ef", face="#ffffff"),
}

class Svg:
    crop = None
    def __init__(s, w, h, theme, label, motion=""):
        s.w, s.h, s.c, s.label, s.css, s.body, s.defs = w, h, THEMES[theme], label, motion, [], []
    def add(s, x): s.body.append(x)
    def save(s, name):
        x, y, w, h = s.crop or (0, 0, s.w, s.h); f = OUT / f"{name}.svg"; f.parent.mkdir(exist_ok=True)
        f.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}" role="img" aria-label="{s.label}">'
            f'<style>{s.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{"".join(s.defs)}</defs>{"".join(s.body)}</svg>')

# ---------- the silk ----------
LOOP = 12
EASE = "cubic-bezier(.45,.05,.25,1)"
def play(s, name, W, H):
    """Plays the shader frames by fading each one in over the last, so the surface moves without steps."""
    fs = sorted((ROOT / "shader" / "frames").glob(f"{name}-[0-9]*.webp")); n = len(fs); p = 100 / n
    s.css += (f"@keyframes fr{{0%{{opacity:0}}{p:.3f}%,{2*p:.3f}%{{opacity:1}}{2*p+.001:.3f}%,100%{{opacity:0}}}}@keyframes fl{{0%{{opacity:0}}{p:.3f}%{{opacity:1}}{p+.001:.3f}%,100%{{opacity:0}}}}"
              f".f{{animation:fr {LOOP}s linear infinite}}.l{{animation:fl {LOOP}s linear infinite}}")
    for i in range(n + 1):
        ref = f'<image id="i{i}" width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/webp;base64,{base64.b64encode(fs[i].read_bytes()).decode()}"/>' if i < n else '<use href="#i0"/>'
        s.add(f'<g class="{"f" if i < n else "l"}" style="animation-delay:{(i-1)*LOOP/n-LOOP:.2f}s" opacity="{int(i == 0)}">{ref}</g>')

MW = 320      # GitHub leaves about 293 px for the README on a phone
def silk():
    """The cloth beside the introduction. A phone gets a shallower cut of the same frames."""
    for name, y, h in (("silk", 0, 330), ("silk-m", 60, 200)):
        s = Svg(380, 330, "dark", ""); s.crop = (0, y, 380, h + (18 if y else 0))      # a phone needs air between the cloth and the name
        s.defs.append(f'<clipPath id="c"><rect y="{y}" width="380" height="{h}" rx="6"/></clipPath>')
        s.add('<g clip-path="url(#c)">'); play(s, "silk", 380, 330); s.add("</g>"); s.save(name)

# ---------- what I build: one system, followed by one request from the first tap to the finished report ----------
T = 14
def paint(theme):
    global INK, MID, SOFT, LINE, FILL, WHITE
    INK, MID, SOFT, LINE, FILL, WHITE = (THEMES[theme][k] for k in ("ink", "mid", "soft", "line", "fill", "face"))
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
        s.add(f'<path d="{d}" fill="none" stroke="{LINE if inside else s.c['line']}" stroke-width="2"/><path class="data" pathLength="100" d="{d}" fill="none" stroke="{s.c['mid']}" stroke-width="5" stroke-linecap="round" stroke-dasharray="0 25"/><path class="{k}" pathLength="100" d="{d}" fill="none" stroke="{INK if inside else s.c['ink']}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="{head} 300" stroke-dashoffset="{head}"/>')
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
        s.add('<g transform="translate(156 42)"><g id="lq" clip-path="url(#wi)">'); play(s, "screen", 126, 84); s.add("</g></g>")
        for i in range(3): s.box(18 + i * 90, 140, 84, 36, FILL, SOFT, 7); s.box(28 + i * 90, 150, 40, 5, MID, rx=2.5); s.box(28 + i * 90, 161, 58, 4, SOFT, rx=2)
        k = s.cls([(0, "transform:translate(70px,46px)"), (1, "transform:none"), (3.2, "transform:none"), (5, "transform:translate(70px,46px)"), (T, "transform:translate(70px,46px)")], EASE)
        r_ = s.cls([(0, "opacity:0;transform:scale(.2)"), (1.05, "opacity:0;transform:scale(.2)"), (1.15, "opacity:.8;transform:scale(.4)"), (1.9, "opacity:0;transform:scale(1.5)"), (T, "opacity:0;transform:scale(1.5)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.add(f'<circle class="{r_}" opacity="0" cx="72" cy="116" r="17" fill="none" stroke="{INK}" stroke-width="2.5"/><path class="{k}" d="M72 114v19l5-4.500 4 8 4-2-4-8 6.500-.5z" fill="{INK}" stroke="{WHITE}" stroke-width="1.5"/>')

    def phone(s):               # 104 x 196
        s.card(0, 0, 104, 196, 18); s.defs.append('<clipPath id="ph"><rect x="6" y="8" width="92" height="180" rx="12"/></clipPath>')
        k = s.cls([(0, "transform:none"), (.4, "transform:none"), (1.5, "transform:translateY(-54px)"), (2.6, "transform:translateY(-54px)"), (3.4, "transform:translate(-104px,-54px)"), (10.6, "transform:translate(-104px,-54px)"), (11.6, "transform:none"), (T, "transform:none")], EASE)
        s.add(f'<g clip-path="url(#ph)"><g class="{k}">')
        for i in range(7):
            y = 30 + i * 36; h = i == 3; s.box(14, y, 76, 28, INK if h else FILL, rx=7); s.box(20, y + 7, 14, 14, WHITE if h else MID, rx=4); s.box(40, y + 8, 40, 5, WHITE if h else MID, rx=2.5); s.box(40, y + 17, 26, 4, MID if h else SOFT, rx=2)
        s.add("</g>"); k = s.cls([(0, "transform:translateX(104px)"), (2.6, "transform:translateX(104px)"), (3.4, "transform:none"), (10.6, "transform:none"), (11.6, "transform:translateX(104px)"), (T, "transform:translateX(104px)")], EASE, "transform:translateX(104px);")
        s.add(f'<g class="{k}">'); s.box(4, 4, 98, 190, WHITE, rx=0); s.add('<svg x="14" y="28" width="76" height="58" viewBox="19 0 88 84" preserveAspectRatio="xMidYMid slice"><use href="#lq"/></svg>'); s.box(14, 96, 60, 7, MID, rx=3.5)
        for i in range(3): s.box(14, 112 + i * 11, [76, 76, 44][i], 5, SOFT, rx=2.5)
        s.box(14, 154, 76, 20, FILL, LINE, 10); d = s.lit(10, 11); s.box(14, 154, 76, 20, INK, rx=10, cls=d); s.add(f'<path class="{d}" d="M46 164l4 4 8-8" fill="none" stroke="{WHITE}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
        s.box(36, 12, 32, 6, INK, rx=3)
        r_ = s.cls([(0, "opacity:0;transform:scale(.2)"), (2, "opacity:0;transform:scale(.2)"), (2.1, "opacity:.9;transform:scale(.4)"), (2.8, "opacity:0;transform:scale(1.5)"), (T, "opacity:0;transform:scale(1.5)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.add(f'<circle class="{r_}" opacity="0" cx="60" cy="98" r="16" fill="none" stroke="{MID}" stroke-width="3"/>')

    def gates(s, pts, t0, step=.75):
        icons = ["M-7-2v-5a7 7 0 0 1 14 0v5M-10-2H10V11H-10z", "M-10 0l7 7L10-7", "M-4-10l-8 10 8 10M4-10l8 10-8 10"]
        for i, (x, y) in enumerate(pts):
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

    def hub(s, cx, cy, t0):
        k = s.cls([(0, "opacity:0;transform:scale(1)"), (t0, "opacity:0;transform:scale(1)"), (t0 + .1, "opacity:.6;transform:scale(1)"), (t0 + 1.3, "opacity:0;transform:scale(1.6)"), (T, "opacity:0;transform:scale(1.6)")], "ease-out", "transform-box:fill-box;transform-origin:center;")
        s.css += "@keyframes spin{to{transform:rotate(360deg)}}.spin{transform-box:fill-box;transform-origin:center;animation:spin 14s linear infinite}"
        s.add(f'<circle class="{k}" opacity="0" cx="{cx}" cy="{cy}" r="27" fill="none" stroke="{INK}" stroke-width="1.5"/><circle cx="{cx}" cy="{cy}" r="27" fill="{INK}"/><g class="spin"><circle cx="{cx}" cy="{cy}" r="13" fill="none" stroke="{WHITE}" stroke-width="3" pathLength="100" stroke-dasharray="22 11.333"/></g><circle cx="{cx}" cy="{cy}" r="3.6" fill="{WHITE}"/>')

    def dash(s, t0):            # 244 x 190
        s.card(0, 0, 244, 190); s.add(f'<path d="M42 0V190" stroke="{LINE}" stroke-width="1.5"/>'); s.box(13, 14, 16, 16, INK, rx=5)
        for i in range(4): s.box(14, 48 + i * 22, 14, 6, MID if i == 0 else SOFT, rx=3)
        up = lambda a, b: s.cls([(0, f"transform:scaleY({a})"), (t0, f"transform:scaleY({a})"), (t0 + 1, f"transform:scaleY({b})"), (13, f"transform:scaleY({b})"), (13.8, f"transform:scaleY({a})"), (T, f"transform:scaleY({a})")], EASE, f"transform-box:fill-box;transform-origin:bottom;transform:scaleY({b});")
        for i, (a, b) in enumerate([(.4, .5), (.55, .45), (.35, .65), (.5, .8), (.3, 1)]): s.box(58 + i * 19, 20, 12, 66, INK if i == 4 else MID, rx=3, cls=up(a, b))
        k = s.cls([(0, "stroke-dasharray:38 100"), (t0, "stroke-dasharray:38 100"), (t0 + 1.2, "stroke-dasharray:78 100"), (13, "stroke-dasharray:78 100"), (13.8, "stroke-dasharray:38 100"), (T, "stroke-dasharray:38 100")], EASE)
        s.add(f'<circle cx="196" cy="53" r="27" fill="none" stroke="{SOFT}" stroke-width="10"/><circle class="{k}" pathLength="100" cx="196" cy="53" r="27" fill="none" stroke="{INK}" stroke-width="10" stroke-dasharray="78 100" transform="rotate(-90 196 53)"/>')
        for i in range(4): s.box(58, 102 + i * 20, 172, 14, FILL, rx=5); s.box(65, 106 + i * 20, [54, 70, 44, 62][i], 6, MID, rx=3); s.box(196, 106 + i * 20, 26, 6, SOFT, rx=3)
        k = s.lit(t0 + .6, 13); s.box(58, 162, 172, 14, INK, rx=5, cls=k); s.add(f'<g class="{k}">'); s.box(65, 166, 62, 6, WHITE, rx=3); s.box(196, 166, 26, 6, WHITE, rx=3); s.add("</g>")

def flow(theme, mobile):
    paint(theme); W, H = (MW, 412) if mobile else (840, 204)
    s = Scene(W, H, theme, ""); s.css = "@keyframes data{to{stroke-dashoffset:-25}}.data{animation:data 1.6s linear infinite}"
    put = lambda draw, x, y, k: (s.at(x, y, k), draw(), s.end())
    casc = [(0, 0, 3), (46, 38, 3), (92, 76, 3)]
    if mobile:
        s.wire("M70 127V160", 1.4, 2.6, 30); s.wire("M262 126V143H112V160", 2.4, 3.2); s.wire("M140 184H192", 5.2, 6, 24); s.wire("M250 266V276H60V318", 7.4, 8.3); s.wire("M87 345H158", 9.2, 10.2, 18)
        put(s.web, 1, 1, .66); put(s.phone, 230, 3, .62)
        put(lambda: (s.box(0, 0, 198, 68, WHITE, LINE, 14), s.gates([(36, 34), (99, 34), (162, 34)], 3.3)), 1, 160, .7)
        put(lambda: s.tables(casc, 90, 5.9), 192, 153, .7); s.hub(60, 345, 8.3); put(lambda: s.dash(10.1), 158, 283, .66)
    else:
        s.wire("M100 167V190H340V170", 1.4, 2.8, 10); s.wire("M277 102H318", 2.4, 3.2, 30); s.wire("M362 80H402", 5.2, 6, 30); s.wire("M537 112H572", 7.4, 8.3, 34); s.wire("M626 102H678", 9.2, 10.2, 26)
        put(s.web, 1, 40, .66); put(s.phone, 212, 41, .62)
        put(lambda: (s.box(0, 0, 66, 196, WHITE, LINE, 14), s.gates([(33, 35), (33, 98), (33, 161)], 3.3)), 318, 38, .67)
        put(lambda: s.tables(casc, 90, 5.9), 402, 40, .75); s.hub(599, 102, 8.3); put(lambda: s.dash(10.1), 678, 40, .66)
        s.crop = (0, 32, W, 164)
    s.save(f"flow{'-m' if mobile else ''}-{theme}")

# ---------- how I work: under each principle, the site's hairline behaves the way the principle says ----------
def wave(W, y, amp, n, phase=0):
    """A sine line that is flat at both ends, so it can settle into a straight one."""
    q = [(x, y + amp * math.sin(math.pi * x / W) * math.sin(2 * math.pi * n * x / W + phase)) for x in range(0, W + 1, 8)]
    return "M" + "L".join(f"{x} {v:.1f}" for x, v in q)
def rule(theme, mobile):
    W, H, D = MW if mobile else 840, 40, 9; y = 20
    for key in ("correct", "clear", "fast"):
        s = Svg(W, H, theme, ""); ink, mid = s.c["ink"], s.c["mid"]
        st = lambda d, c, w, extra="": s.add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" vector-effect="non-scaling-stroke" {extra}/>')
        if key == "correct":      # two answers become the same answer
            s.css += f"@keyframes m{{0%,8%{{transform:none}}45%,88%{{transform:scaleY(.004)}}100%{{transform:none}}}}.m{{transform-origin:0 {y}px;animation:m {D}s {EASE} infinite}}"
            st(wave(W, y, 17, 1.5), mid, 2, 'class="m"'); st(wave(W, y, -17, 1.5), ink, 2, 'class="m"')
        elif key == "clear":      # a tangle comes to rest as three plain lines
            for q, (n, ph) in enumerate([(7, 0), (5, 1.8), (9, 3.4)]):
                yy = y + (q - 1) * 7
                s.css += f"@keyframes c{q}{{0%,{6+q*4}%{{transform:none}}{46+q*5}%,88%{{transform:scaleY(.004)}}100%{{transform:none}}}}.c{q}{{transform-origin:0 {yy}px;animation:c{q} {D}s {EASE} infinite}}"
                st(wave(W, yy, 11, n / (2.5 if mobile else 1), ph), [ink, mid, ink][q], 2, f'class="c{q}"')
        else:                     # now that it is straight, it can run
            s.css += "@keyframes run{to{stroke-dashoffset:-100}}"
            for q, (d, sp) in enumerate([(22, 1.9), (34, 1.4), (16, 1.1)]):
                l = f"M0 {y+(q-1)*7}H{W}"; st(l, s.c["line"], 2); st(l, ink, 2, f'pathLength="100" stroke-dasharray="{d} {100-d}" style="animation:run {sp}s linear infinite"')
        s.save(f"rule-{key}{'-m' if mobile else ''}-{theme}")

# ---------- tech stack: one small file per logo, so every name stays real text in the README ----------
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
    if key == "mysql" and s.c["ink"] == "#EDEBE6": inner = inner.replace("#00618A", "#4DA3C7").replace("#00618a", "#4DA3C7")   # the brand teal, lifted for black
    x0, y0, x1, y1 = BOUNDS[key]; w, h = x1 - x0, y1 - y0
    # equal visual weight: same painted area, with a cap on the long side
    k = min(size / math.sqrt(w * h), size * 1.22 / max(w, h)) / vb[2]
    tx, ty = cx - (x0 + w / 2) * vb[2] * k, cy - (y0 + h / 2) * vb[3] * k
    s.add(f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.5f})" fill="{s.c["ink"]}">{inner}</g>')

INKED = {"threejs", "express", "framer", "github", "githubcopilot", "chatgpt", "opencode", "jwt", "mysql"}
def stack():
    """A slow lift passes from logo to logo through the whole list. A second file is written only where the logo is black."""
    # on narrow screens the README swaps in the wide, empty one between logos: it fills a line, so a logo never parts from its name
    for n, w in (("gap", 10), ("gap-m", 600)): (OUT / "tech").mkdir(exist_ok=True); (OUT / "tech" / f"{n}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="1"/>')
    i = 0
    for items in STACK.values():
        for key, name in items:
            art = {}
            for th in ("light", "dark"):
                s = Svg(56, 56, th, name); s.css = f"@keyframes u{{0%,14%,100%{{transform:none}}7%{{transform:translateY(-6px)}}}}.u{{animation:u 7s ease-in-out {i*.12:.2f}s infinite}}"
                s.add('<g class="u">'); logo(s, key, 28, 30, 41); s.add("</g>"); art[th] = "".join(s.body)
                if th == "light" or key in INKED: s.save(f"tech/{key}{'-dark' if th == 'dark' else ''}")
            i += 1

if __name__ == "__main__":
    import shutil; shutil.rmtree(OUT); OUT.mkdir()
    silk(); stack()
    for th in THEMES:
        for m in (False, True): flow(th, m); rule(th, m)
