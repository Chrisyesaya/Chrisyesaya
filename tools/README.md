# How the pictures are made

The words of the profile are plain Markdown in [`README.md`](../README.md). Everything in [`assets/`](../assets) is drawn by the scripts here, pixel by pixel, so a change is an edit and a rebuild.

| File | What it draws |
| --- | --- |
| `evening.py` | The header: a desk in Jakarta at sunset, and a line that keeps typing |
| `machines.py` | What I Build: six small machines, a cursor, and the cat that chases it |
| `night.py` | The end of the page: the same window, later that night |
| `badges.py` | The tech stack and the links, one badge each |

| File | What it is for |
| --- | --- |
| `street.py` | The parts that return in more than one picture: the city, the train, the desk, the cat |
| `pixels.py` | The kit: colours, sprites written as text, dithered skies, and the SVG they end up in |
| `lettering.py` | Turns words into outlines, so they look the same on every device |

```sh
pip install -r tools/requirements.txt
python tools/build.py
```

To add a tool to the tech stack, put its logo in `tools/logos` as a single path, give it a line in `badges.py`, run `build.py`, and add the picture to the README.

## Good to know

- GitHub shows these files as images, so there is no script in them. Everything that moves is a CSS animation.
- They hold still for people who asked their system for less motion, in browsers that pass that wish on to pictures.
- Each scene has its own version for phones, where the words stay large enough to read.
- The contribution snake is drawn every day by [a workflow](../.github/workflows/snake.yml) with [Platane/snk](https://github.com/Platane/snk), which then gives it its face.

The typefaces are [Jersey 10](https://github.com/scfried/soft-type-jersey) and [Archivo](https://github.com/Omnibus-Type/Archivo), both under the [SIL Open Font License](fonts). The logos come from [Simple Icons](https://github.com/simple-icons/simple-icons), the MySQL dolphin from [Devicon](https://github.com/devicons/devicon); they belong to their owners.
