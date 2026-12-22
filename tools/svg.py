"""A small writer for the only kind of picture this profile uses: an SVG that moves with CSS.

GitHub shows a README picture as an <img>, so there is no script inside. Everything
that moves is a keyframe animation, and every picture also makes sense when it stands
still: that is what people see who asked their system for less motion.
"""
import base64
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
RENDERS = HERE / "renders"
SHEETS = HERE / "sheets"

THEMES = {
    "dark": dict(ink="#edebe6", under="#04060a", signal="#9db8ff", spark="#f3f6ff"),
    "light": dict(ink="#121212", under="#ffffff", signal="#3f66ea", spark="#2347c9"),
}
EASE = "cubic-bezier(.22,1,.36,1)"  # the portfolio's own easing


def number(value, digits=1):
    return f"{value:.{digits}f}".rstrip("0").rstrip(".") or "0"


def image(file, x, y, width, height, id=None):
    data = base64.b64encode(file.read_bytes()).decode()
    name = f'id="{id}" ' if id else ""
    return (
        f'<image x="{number(x)}" y="{number(y)}" width="{number(width)}" height="{number(height)}" '
        f'preserveAspectRatio="none" {name}href="data:image/webp;base64,{data}"/>'
    )


class Picture:
    def __init__(self, width, height, theme):
        self.width, self.height = width, height
        self.theme = theme
        self.colour = THEMES[theme]
        self.css, self.defs, self.body = "", [], []
        self.animations = 0

    def add(self, markup):
        self.body.append(markup)

    def animate(self, keyframes, seconds, easing="linear", extra=""):
        """keyframes: [(second, css)] on one clock that loops. Returns the class that plays them."""
        self.animations += 1
        name = f"k{self.animations}"
        if keyframes[-1][0] < seconds:
            keyframes = [*keyframes, (seconds, keyframes[-1][1])]
        steps = "".join(f"{number(min(100, t / seconds * 100), 2)}%{{{css}}}" for t, css in keyframes)
        self.css += f"@keyframes {name}{{{steps}}}"
        self.css += f".{name}{{{extra}animation:{name} {number(seconds, 2)}s {easing} infinite}}"
        return name

    def mask(self, id, content):
        """White lets the picture through, black hides it."""
        self.defs.append(
            f'<mask id="{id}" maskUnits="userSpaceOnUse" x="0" y="0" '
            f'width="{number(self.width)}" height="{number(self.height)}">{content}</mask>'
        )

    def flood(self, colour, mask, opacity=None):
        """Colour everywhere the mask lets it through."""
        faint = f' opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<rect width="{self.width}" height="{self.height}" fill="{colour}"{faint} mask="url(#{mask})"/>')

    def film(self, name, seconds):
        """Plays numbered renders by fading each one in over the last, so cloth moves without jumps."""
        frames = sorted(RENDERS.glob(f"{name}-[0-9]*.webp"))
        count, share = len(frames), 100 / len(frames)
        if ".f{" not in self.css:
            fade_in = "0%{opacity:0;animation-timing-function:steps(7)}"  # seven steps are smooth and cheap
            one, two = number(share, 3), number(2 * share, 3)
            self.css += (
                f"@keyframes f{{{fade_in}{one}%,{two}%{{opacity:1}}{number(2 * share + 0.001, 3)}%,to{{opacity:0}}}}"
                f"@keyframes l{{{fade_in}{one}%{{opacity:1}}{number(share + 0.001, 3)}%,to{{opacity:0}}}}"
                f".f{{animation:f {seconds}s linear infinite}}.l{{animation:l {seconds}s linear infinite}}"
            )
        first = f"{name}-0"
        out = []
        for i in range(count + 1):  # the first frame plays again on top, to close the loop
            delay = number((i - 1) * seconds / count - seconds, 2)
            if i < count:
                frame = image(frames[i], 0, 0, self.width, self.height, id=first if i == 0 else None)
            else:
                frame = f'<use href="#{first}"/>'
            kind = "f" if i < count else "l"
            out.append(f'<g class="{kind}" opacity="{int(i == 0)}" style="animation-delay:{delay}s">{frame}</g>')
        return "".join(out)

    def save(self, name):
        width, height = number(self.width), number(self.height)
        calm = "@media(prefers-reduced-motion:reduce){*{animation:none!important}.moving{display:none}}"
        file = ASSETS / f"{name}.svg"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<style>{self.css}{calm}</style><defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n'
        )
