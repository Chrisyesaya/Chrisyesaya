"""Renders five sheets of silk, stitched together by one thread, for "One thread through every layer".

Each sheet is photographed on its own while the others stay in the room, so it keeps
their shadows and reflections. The light that a passing request throws on a sheet is a
separate pass. That is what lets build.py move the sheets and switch the light on and off.

    pip install bpy numpy pillow
    python tools/sheets.py        about 12 minutes on two cores; pass a sample count for a quick look
"""
import json
import math
import pathlib
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent / "sheets"
PHOTO = pathlib.Path(tempfile.mkdtemp()) / "photo.png"

WIDTH, HEIGHT = 440, 690  # of the finished picture
PIXELS_PER_UNIT = WIDTH / 6
CAMERA_TILT = math.radians(30)
HALF = 2.0  # half the side of a sheet
GAP = 104 / (PIXELS_PER_UNIT * math.cos(CAMERA_TILT))  # 104 pixels between sheets
DOWN, UP = (-1.513, 0.354), (-0.665, -1.485)  # where the thread goes through, there and back
DRAPES = (1.7, 8.1, 3.9, 6.2, 11.3)  # one way of falling per layer
GRID = 260

RIGHT = Vector((1, -1, 0)).normalized()
FRONT = Vector((-1, -1, 0)).normalized()
ABOVE = Vector((0, 0, 1))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- the cloth ----------


def noise(x, y, seed):
    table = np.random.default_rng(int(seed)).random((64, 64))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    f, g = x - i, y - j
    u = f**3 * (f * (f * 6 - 15) + 10)
    v = g**3 * (g * (g * 6 - 15) + 10)
    near = table[j % 64, i % 64] * (1 - u) + table[j % 64, (i + 1) % 64] * u
    far = table[(j + 1) % 64, i % 64] * (1 - u) + table[(j + 1) % 64, (i + 1) % 64] * u
    return near * (1 - v) + far * v


def layered_noise(x, y, seed):
    total, strength = 0, 0.5
    for octave in range(3):
        total = total + strength * noise(x, y, seed + octave)
        x, y = 1.6 * x - 1.2 * y + 3.1, 1.2 * x + 1.6 * y + 1.7
        strength *= 0.5
    return total


def cloth(x, y, drape):
    """Height of a sheet: folds, a hem that hangs, and two stitches that pull it in."""
    push_x = layered_noise(x * 0.5225 + drape, y * 0.5225, 11)
    push_y = layered_noise(x * 0.5225 + 4.2 + drape, y * 0.5225 + 1.3, 17)
    n = layered_noise(x * 0.76 + 1.3 * push_x + drape * 1.7, y * 0.76 + 1.3 * push_y, 23)
    z = 0.125 * (np.sin(x * 1.805 + y * 1.045 + n * 4.6 + drape) * 0.55 + n * 0.45)

    to_edge = (np.abs(x / HALF) ** 7 + np.abs(y / HALF) ** 7) ** (1 / 7)
    hang = 0.5 + 0.9 * layered_noise(x * 1.1, y * 1.1, int(drape * 10) + 5)
    z -= 0.15 * smoothstep(0.55, 1.02, to_edge) * hang

    for (px, py), turn in ((DOWN, 0), (UP, 2)):
        r, angle = np.hypot(x - px, y - py), np.arctan2(y - py, x - px)
        z *= 1 - 0.55 * np.exp(-((r / 0.42) ** 2))
        z -= 0.10 * np.exp(-((r / 0.16) ** 2))
        pucker = np.sin(9 * angle + turn + 2 * np.sin(3 * angle + drape))
        z += 0.016 * np.exp(-((r / 0.62) ** 2)) * r / (r + 0.09) * pucker
    return z


def on_sheet(spot, i):
    """The point in the room where the thread meets sheet i."""
    z = cloth(np.array([spot[0]]), np.array([spot[1]]), DRAPES[i])[0]
    return Vector((*spot, float(z) + (2 - i) * GAP))


def hang_sheets(material):
    t = np.linspace(-1, 1, GRID)
    across, along = np.meshgrid(t, t)
    index = np.arange(GRID * GRID).reshape(GRID, GRID)
    corners = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    faces = np.stack(corners, -1).reshape(-1, 4).tolist()
    round_corners = 1 - 0.075 * (across * along) ** 2

    sheets = []
    for i, drape in enumerate(DRAPES):
        x, y = across * HALF * round_corners, along * HALF * round_corners
        x = x + 0.03 * HALF * np.sin(along * 6.3 + drape) * across * smoothstep(0.6, 1, np.abs(across))
        y = y + 0.03 * HALF * np.sin(across * 5.7 + drape * 1.7) * along * smoothstep(0.6, 1, np.abs(along))
        points = np.stack([x, y, cloth(x, y, drape) + (2 - i) * GAP], -1).reshape(-1, 3)

        mesh = bpy.data.meshes.new("sheet")
        mesh.from_pydata(points.tolist(), [], faces)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        mesh.materials.append(material)
        sheet = add(bpy.data.objects.new("sheet", mesh))
        sheet.modifiers.new("thickness", "SOLIDIFY").thickness = 0.032
        finer = sheet.modifiers.new("finer", "SUBSURF")
        finer.levels = finer.render_levels = 1
        sheets.append(sheet)
    return sheets


# ---------- the studio ----------


def add(thing):
    bpy.context.collection.objects.link(thing)
    return thing


def lamp(place, aim, width, height, power):
    light = bpy.data.lights.new("lamp", "AREA")
    light.shape, light.size, light.size_y, light.energy = "RECTANGLE", width, height, power
    thing = add(bpy.data.objects.new("lamp", light))
    thing.location = place
    thing.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    thing.visible_camera = False
    return thing


def satin(theme):
    material = bpy.data.materials.new("satin")
    material.use_nodes = True
    settings = material.node_tree.nodes["Principled BSDF"].inputs
    settings["Base Color"].default_value = (0.0105, 0.0105, 0.0115, 1) if theme == "dark" else (0.83, 0.82, 0.80, 1)
    settings["Roughness"].default_value = 0.30 if theme == "dark" else 0.45
    settings["Specular IOR Level"].default_value = 0.62
    settings["Anisotropic"].default_value = 0.35
    return material


class Studio:
    def __init__(self, theme, samples):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 6, 3, 4
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.view_settings.view_transform = "Standard"

        self.sheets = hang_sheets(satin(theme))
        self.light_room(theme)
        self.place_camera()

    def light_room(self, theme):
        world = self.scene.world = bpy.data.worlds.new("room")
        world.use_nodes = True
        nodes = world.node_tree.nodes
        self.room = (nodes.get("Background") or nodes.new("ShaderNodeBackground")).inputs
        if theme == "dark":  # black satin only shows what it reflects, so it gets tall windows and dark walls
            self.room[0].default_value, self.room[1].default_value = (0, 0, 0, 1), 1
            self.lamps = [
                lamp(RIGHT * 7.5 - FRONT * 3.2 + ABOVE * 0.4, (0, 0, -0.6), 1.5, 8.5, 330),
                lamp(-RIGHT * 7.5 - FRONT * 4.2 + ABOVE * 1.2, (0, 0, -0.4), 1.2, 8.5, 230),
                lamp(-FRONT * 8.5 + ABOVE * 6.2, (0, 0, 2.4), 5.5, 0.7, 120),
                lamp(FRONT * 7 - ABOVE * 4.6, (0, 0, -0.8), 10, 0.8, 230),
                lamp(FRONT * 3.5 + RIGHT * 5 + ABOVE * 5.5, (0, 0, 1), 1.2, 1.2, 45),
            ]
        else:
            self.room[0].default_value, self.room[1].default_value = (1, 1, 1, 1), 0.52
            self.lamps = [
                lamp(-RIGHT * 7 - FRONT * 2 + ABOVE * 5, (0, 0, 0), 2.6, 5, 430),
                lamp(RIGHT * 8 - FRONT * 2 + ABOVE, (0, 0, -0.6), 2, 8, 90),
            ]

    def place_camera(self):
        camera = bpy.data.cameras.new("camera")
        camera.type, camera.ortho_scale = "ORTHO", HEIGHT / PIXELS_PER_UNIT
        self.camera = self.scene.camera = add(bpy.data.objects.new("camera", camera))
        view = FRONT * math.cos(CAMERA_TILT) + ABOVE * math.sin(CAMERA_TILT)
        up = ABOVE * math.cos(CAMERA_TILT) - FRONT * math.sin(CAMERA_TILT)
        self.camera.location = view * 30 - up * 0.30
        self.camera.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()

    def on_picture(self, point):
        seen = world_to_camera_view(self.scene, self.camera, point)
        return round(seen.x * WIDTH, 2), round((1 - seen.y) * HEIGHT, 2)

    def photograph(self, i, scale):
        """One sheet. The others are out of frame but still in the room."""
        for number, sheet in enumerate(self.sheets):
            sheet.visible_camera = number == i
        render = self.scene.render
        render.resolution_x, render.resolution_y = int(WIDTH * scale), int(HEIGHT * scale)
        render.filepath = str(PHOTO)
        bpy.ops.render.render(write_still=True)
        return np.asarray(Image.open(PHOTO).convert("RGBA")).astype(float)

    def only_the_request(self):
        """Everything goes dark except for one small lamp."""
        for thing in self.lamps:
            thing.hide_render = True
        self.room[1].default_value = 0
        light = bpy.data.lights.new("request", "POINT")
        light.energy, light.color, light.shadow_soft_size = 2.4, (0.36, 0.52, 1), 0.035
        request = add(bpy.data.objects.new("request", light))
        request.visible_camera = False
        return request


# ---------- the darkroom ----------


def painted_area(photo):
    """The smallest box around a sheet, in pixels of the finished picture."""
    y, x = np.where(photo[..., 3] > 4)
    left, top = int(max(0, x.min() / 2 - 2)), int(max(0, y.min() / 2 - 2))
    return left, top, int(min(WIDTH, x.max() / 2 + 3)) - left, int(min(HEIGHT, y.max() / 2 + 3)) - top


def crop(photo, box, scale):
    x, y, width, height = (round(v * scale) for v in box)
    return photo[y : y + height, x : x + width]


def develop_sheet(photo, box, theme, i):
    width, height = round(box[2] * 1.75), round(box[3] * 1.75)
    small = Image.fromarray(crop(photo, box, 2).astype(np.uint8)).resize((width, height), Image.LANCZOS)
    pixels = np.asarray(small).astype(float)
    colour = pixels[..., :3] / 255
    if theme == "dark":
        colour = colour * (1 + 0.11 * i)  # less light reaches the lower sheets
    else:
        colour = np.clip((colour - 0.40) / 0.50, 0, 1) ** 1.05 * 0.62 + 0.36
    pixels[..., :3] = colour * 255
    picture = Image.fromarray(pixels.clip(0, 255).astype(np.uint8))
    picture.save(OUT / f"{theme}-{i}.webp", quality=80, method=6, alpha_quality=80)


def develop_light(photo, box, theme, name):
    light = crop(photo[..., :3].max(-1) * photo[..., 3] / 255, box, 1.25)
    light = (light / np.percentile(light[light > 3], 99.6)).clip(0, 1) ** 0.62 * (245 if theme == "dark" else 190)
    Image.fromarray(light.astype(np.uint8)).convert("RGB").save(OUT / f"{theme}-{name}.webp", quality=62, method=6)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else 72
    layers = range(len(DRAPES))
    boxes = None
    for theme in ("dark", "light"):
        studio = Studio(theme, samples)
        photos = [studio.photograph(i, 2) for i in layers]
        if boxes is None:
            boxes = [painted_area(photo) for photo in photos]
            down, up = ([studio.on_picture(on_sheet(spot, i)) for i in layers] for spot in (DOWN, UP))
            (OUT / "sheets.json").write_text(json.dumps({"down": down, "up": up, "box": boxes}))
        for i in layers:
            develop_sheet(photos[i], boxes[i], theme, i)

        request = studio.only_the_request()
        for i in layers:
            for name, spot in (("a", DOWN), ("b", UP)):
                request.location = on_sheet(spot, i) + Vector((0, 0, 0.17))
                develop_light(studio.photograph(i, 1.25), boxes[i], theme, f"{name}{i}")
