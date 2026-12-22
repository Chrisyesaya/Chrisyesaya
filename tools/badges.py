"""The tech stack: one flat badge per tool, in that tool's own colour.

They are drawn here instead of fetched from a badge service, so they always load.
"""
import re
from typing import NamedTuple

import lettering
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path
from pixels import ASSETS, HERE

WHITE, DARK = "#ffffff", "#14181f"
BLACK = "#24292f"  # for brands that are black: solid on a white page, still visible on a dark one


class Badge(NamedTuple):
    words: str
    background: str
    ink: str = WHITE  # dark where white would be hard to read
    mark: str = ""  # colour of the logo, when it differs from the words
    logo: str = ""  # logo file, when it isn't named after the badge


BADGES = {
    # programming languages
    "dart": Badge("Dart", "#0175c2"),
    "php": Badge("PHP", "#777bb4"),
    "javascript": Badge("JavaScript", "#323330", mark="#f7df1e"),
    "python": Badge("Python", "#ffd43b", DARK, mark="#306998"),
    "sql": Badge("SQL", "#336791"),
    "html5": Badge("HTML5", "#e34f26"),
    "css3": Badge("CSS3", "#1572b6"),
    # frontend and mobile
    "flutter": Badge("Flutter", "#02569b"),
    "react": Badge("React", "#20232a", mark="#61dafb"),
    "tailwindcss": Badge("Tailwind CSS", "#06b6d4", DARK),
    "vite": Badge("Vite", "#646cff"),
    "threejs": Badge("Three.js", BLACK),
    "maplibre": Badge("MapLibre", "#396cb2"),
    # backend and frameworks
    "laravel": Badge("Laravel", "#ff2d20"),
    "nodejs": Badge("Node.js", "#3c873a"),
    "express": Badge("Express", "#404d59"),
    "firebase": Badge("Firebase", "#ffa000", DARK),
    "fastapi": Badge("FastAPI", "#009688"),
    "streamlit": Badge("Streamlit", "#ff4b4b"),
    "jwt": Badge("JWT", BLACK),
    # databases and data
    "sqlserver": Badge("SQL Server", "#cc2927"),
    "postgresql": Badge("PostgreSQL", "#4169e1"),
    "mysql": Badge("MySQL", "#00618a"),
    "mongodb": Badge("MongoDB", "#47a248"),
    "pandas": Badge("Pandas", "#150458"),
    "numpy": Badge("NumPy", "#013243", mark="#4dabcf"),
    "jupyter": Badge("Jupyter", "#f37626"),
    # design and motion
    "figma": Badge("Figma", "#f24e1e"),
    "canva": Badge("Canva", "#00c4cc", DARK),
    "framermotion": Badge("Framer Motion", "#0055ff"),
    # tools and platforms
    "git": Badge("Git", "#f05032"),
    "github": Badge("GitHub", BLACK),
    "vscode": Badge("VS Code", "#007acc"),
    "postman": Badge("Postman", "#ff6c37"),
    "githubactions": Badge("GitHub Actions", "#2088ff"),
    "ssms": Badge("SSMS", "#cc2927", logo="sqlserver"),
    "xampp": Badge("XAMPP", "#fb7a24"),
    "composer": Badge("Composer", "#885630"),
    "npm": Badge("npm", "#cb3837"),
    "vercel": Badge("Vercel", BLACK),
    "googlecolab": Badge("Google Colab", "#f9ab00", DARK),
    # ai tools
    "claudecode": Badge("Claude Code", "#d97757"),
    "chatgpt": Badge("ChatGPT", "#10a37f"),
    "githubcopilot": Badge("GitHub Copilot", BLACK),
    "deepseek": Badge("DeepSeek", "#4d6bfe"),
    "opencode": Badge("OpenCode", "#404040"),
}

LINKS = {
    "portfolio": Badge("Portfolio", "#ff8a4c", DARK),
    "linkedin": Badge("LinkedIn", "#0a66c2"),
    "email": Badge("Email", "#d93025"),
}

HEIGHT = 28
LOGO_WIDTH, LOGO_HEIGHT = 17, 14  # the most room a logo gets
LEFT, GAP, RIGHT = 9, 7, 10
CAPITALS = 8  # height of the letters: a whole number, so they stay sharp on an ordinary screen
WORDS = dict(spacing=1, wdth=108, wght=720)


def draw(name, badge, folder):
    logo, width = place_logo(badge.logo or name)
    x = LEFT + width + GAP
    size, baseline = CAPITALS / lettering.CAP_HEIGHT, (HEIGHT + CAPITALS) / 2
    words = badge.words.upper()
    total = round(x + lettering.length(words, size, **WORDS) + RIGHT)
    letters = lettering.letters(words, size, x, baseline, **WORDS)

    file = ASSETS / folder / f"{name}.svg"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{HEIGHT}" viewBox="0 0 {total} {HEIGHT}" '
        f'role="img" aria-label="{badge.words}"><path fill="{badge.background}" d="M0 0h{total}v{HEIGHT}H0z"/>'
        f'<path fill="{badge.mark or badge.ink}" {logo}/><path fill="{badge.ink}" d="{letters}"/></svg>\n'
    )


def place_logo(name):
    """The logo as large as its room allows, measured by what is painted and not by its empty margin."""
    shape = re.search(r' d="([^"]+)"', (HERE / "logos" / f"{name}.svg").read_text()).group(1)
    pen = BoundsPen(None)
    parse_path(shape, pen)
    left, top, right, bottom = pen.bounds
    scale = min(LOGO_WIDTH / (right - left), LOGO_HEIGHT / (bottom - top))
    x, y = LEFT - left * scale, HEIGHT / 2 - (top + bottom) / 2 * scale
    return f'transform="translate({x:.2f} {y:.2f}) scale({scale:.4f})" d="{shape}"', (right - left) * scale
