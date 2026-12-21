"""Renders the satin ribbon as a seamless loop of frames. Only needed to change its shape, colours or motion.
Run inside tools/ribbon: gcc -O3 -march=native -ffast-math ribbon.c -o r -lm && python render.py"""
import io, json, math, pathlib, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent
FRAMES = 20
# name: css width, css height, pixel scale, quality, frames, shape, where the ribbon crosses the name
SETS = {
    "": (840, 440, 1.3, 58, FRAMES, (.64, .25, .5, .25, 1.5, 2.2, 1.0), .452),
    "m-": (320, 340, 1.9, 56, FRAMES, (.475, .16, .5, .18, 1.5, 2.2, 1.0), .452),
    "foot-": (840, 96, 1.3, 55, 12, (.5, .10, .3, .23, .5, 1.1, 1.6), 2),      # crossing past the end: never in front
    "foot-m-": (320, 64, 1.9, 55, 12, (.5, .10, .3, .23, .5, 1.1, 1.0), 2),
}
def job(a):
    pre, th, i = a
    w, h, k, q, n, P, sb = SETS[pre]; w, h = round(w * k), round(h * k); tau = 2 * math.pi * i / n
    o = HERE / f"tmp-{pre}{th}-{i}"
    light = .38 + .42 * math.sin(tau - .6)
    subprocess.run([str(HERE / "r"), str(w), str(h), str(int(th == "light")), str(o), *map(str, P), str(light), str(sb), str(tau)], check=True)
    res = {}
    for part in ("back", "front"):
        f = pathlib.Path(f"{o}_{part}.rgba"); im = Image.frombytes("RGBA", (w, h), f.read_bytes()); f.unlink()
        box = im.split()[3].getbbox()
        if not box: continue
        x0, y0, x1, y1 = box
        b = io.BytesIO(); im.crop((x0, y0, x1, y1)).save(b, "WEBP", quality=q, alpha_quality=70, method=6)
        (HERE / f"{pre}{th}-{part}-{i:02}.webp").write_bytes(b.getvalue())
        res[f"{pre}{th}-{part}-{i:02}"] = [round(v / k, 2) for v in (x0, y0, x1 - x0, y1 - y0)]
    return res
if __name__ == "__main__":
    import sys
    only = sys.argv[1:] or SETS      # e.g. python render.py foot- foot-m-
    jobs = [(p, t, i) for p in only for t in ("dark", "light") for i in range(SETS[p][4])]
    f = HERE / "boxes.json"; boxes = json.loads(f.read_text()) if f.exists() else {}
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(job, jobs): boxes.update(r)
    f.write_text(json.dumps(boxes, indent=0))
