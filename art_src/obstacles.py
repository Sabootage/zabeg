"""Препятствия «Забег»: три вида, рендер спрайтов в Blender 3.6 (EEVEE, орто, прозрачный фон).

1 unit = 1 px игры, Z вверх, препятствие стоит на Z=0 (origin — центр по X на земле).
Холсты (квадратные окна, рендер x4):
  low  — 76 px:  X [-38,38],  Z [-6,70]   -> арт 48x64  внизу
  wide — 152 px: X [-76,76],  Z [-50,102] -> арт 140x58 внизу
  high — 96 px:  X [-48,48],  Z [54,150]  -> арт 48x72, висит на Z 64..136
В Godot: Sprite2D centered=false, scale 0.25, position=(-S/2, -(cz+S/2)).
"""
import bpy
import math
import os
from mathutils import Vector

PROJECT = "/Users/macbook/GodotProjects/runner"
ART_DIR = os.path.join(PROJECT, "art", "obstacles")
SRC_DIR = os.path.join(PROJECT, "art_src")
BLEND_PATH = os.path.join(SRC_DIR, "obstacles.blend")
K = 4
WIND_ROT = math.radians(-12.0)

vl = None
mats = {}


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, base, rough=0.45, emit=None, emit_strength=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*hexcol(base), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if emit is not None:
        bsdf.inputs["Emission"].default_value = (*hexcol(emit), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


def init_materials():
    global mats
    mats = {
        "red": make_mat("ObsRed", "#e24c66", 0.42, "#e24c66", 0.10),
        "red_dark": make_mat("ObsRedDark", "#9a2f4a", 0.5),
        "red_bright": make_mat("ObsRedBright", "#ff7a90", 0.38, "#ff7a90", 0.22),
        "orange": make_mat("ObsOrange", "#ff9a3c", 0.42, "#ff9a3c", 0.12),
        "orange_dark": make_mat("ObsOrangeDark", "#c96a22", 0.45),
        "navy": make_mat("ObsNavy", "#241c34", 0.55),
        "metal": make_mat("ObsMetal", "#3b3554", 0.4),
        "cream_glow": make_mat("ObsCreamGlow", "#ffe6d2", 0.35, "#ffe6d2", 2.2),
        "amber_glow": make_mat("ObsAmberGlow", "#ffd166", 0.35, "#ffd166", 2.6),
        "plasma": make_mat("ObsPlasma", "#ffcf7a", 0.3, "#ffbb55", 3.0),
    }


def add_sun(direction, color, energy, angle=0.2):
    bpy.ops.object.light_add(type="SUN")
    light = vl.objects.active
    light.rotation_mode = "QUATERNION"
    light.rotation_quaternion = Vector(direction).normalized().to_track_quat("-Z", "Y")
    light.rotation_mode = "XYZ"
    light.data.color = color
    light.data.energy = energy
    light.data.angle = angle
    return light


def _finish(obj, root, mat):
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if root is not None:
        obj.parent = root
    return obj


def sphere(root, loc, r, mat, scale=(1.0, 1.0, 1.0), rot_y=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r, location=Vector(loc))
    obj = vl.objects.active
    obj.scale = Vector(scale)
    obj.rotation_euler = (0.0, rot_y, 0.0)
    return _finish(obj, root, mat)


def capsule(root, p1, p2, r1, r2, mat, vert=20):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=vert, radius1=r1, radius2=r2, depth=d.length,
                                    location=(p1 + p2) * 0.5)
    obj = vl.objects.active
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = d.to_track_quat("Z", "Y")
    obj.rotation_mode = "XYZ"
    return _finish(obj, root, mat)


def rbox(root, loc, size, mat, bevel=2.0, rot_y=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=Vector(loc))
    obj = vl.objects.active
    sx, sy, sz = size
    for v in obj.data.vertices:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    mod.limit_method = "NONE"
    obj.rotation_euler = (0.0, rot_y, 0.0)
    obj.data.use_auto_smooth = True
    obj.data.auto_smooth_angle = math.radians(50.0)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)
    if root is not None:
        obj.parent = root
    return obj


def setup_scene():
    global vl
    bpy.ops.wm.read_homefile(use_empty=True)
    vl = bpy.context.view_layer
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 75
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.05
    scene.eevee.bloom_knee = 0.5
    scene.eevee.bloom_radius = 4.5
    scene.eevee.bloom_intensity = 0.06
    world = bpy.data.worlds.new("ObsWorld")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.045, 0.065, 0.16, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    init_materials()
    add_sun((0.38, 0.72, -0.58), (1.0, 0.94, 0.86), 3.3)
    add_sun((-0.45, 0.62, -0.12), (0.55, 0.68, 1.0), 1.1)
    add_sun((-0.55, -0.70, -0.30), (0.55, 0.88, 1.0), 2.5)
    bpy.ops.object.camera_add(location=(0.0, -800.0, 40.0))
    cam = vl.objects.active
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    cam.data.type = "ORTHO"
    cam.data.clip_start = 1.0
    cam.data.clip_end = 3000.0
    scene.camera = cam
    return scene


def build_low(root):
    """Низкий барьер 48x64: перепрыгивать."""
    rbox(root, (0.0, 0.0, 4.5), (47.0, 29.0, 9.0), mats["navy"], bevel=3.5)
    rbox(root, (0.0, 0.0, 30.0), (43.0, 26.0, 46.0), mats["red"], bevel=6.5)
    rbox(root, (0.0, -13.6, 31.0), (39.0, 4.0, 9.5), mats["cream_glow"], bevel=2.2)
    capsule(root, (-17.5, 0.0, 54.0), (17.5, 0.0, 54.0), 6.5, 6.5, mats["red_bright"], vert=24)
    sphere(root, (-17.5, 0.0, 54.0), 6.8, mats["red_dark"])
    sphere(root, (17.5, 0.0, 54.0), 6.8, mats["red_dark"])
    sphere(root, (-13.0, -6.5, 58.0), 3.2, mats["amber_glow"])
    sphere(root, (13.0, -6.5, 58.0), 3.2, mats["amber_glow"])


def build_wide(root):
    """Широкий барьер 140x58: длинный, тоже перепрыгивать."""
    rbox(root, (0.0, 0.0, 3.5), (132.0, 28.0, 7.0), mats["navy"], bevel=3.0)
    for x in (-58.0, -20.0, 20.0, 58.0):
        rbox(root, (x, 0.0, 20.0), (11.0, 24.0, 36.0), mats["navy"], bevel=3.5)
    capsule(root, (-60.0, 0.0, 25.0), (60.0, 0.0, 25.0), 4.5, 4.5, mats["red_dark"], vert=20)
    capsule(root, (-58.0, 0.0, 45.0), (58.0, 0.0, 45.0), 8.5, 8.5, mats["red"], vert=28)
    sphere(root, (-58.0, 0.0, 45.0), 9.6, mats["red_bright"])
    sphere(root, (58.0, 0.0, 45.0), 9.6, mats["red_bright"])
    capsule(root, (-52.0, -9.2, 45.0), (52.0, -9.2, 45.0), 2.6, 2.6, mats["cream_glow"], vert=16)
    for x in (-58.0, 58.0):
        sphere(root, (x, -11.0, 22.0), 3.4, mats["amber_glow"])


def build_high(root):
    """Подвесная оранжевая завеса 48x72 на Z 64..136: подкат."""
    capsule(root, (0.0, 0.0, 119.0), (0.0, 0.0, 146.0), 4.6, 4.0, mats["metal"], vert=20)
    rbox(root, (0.0, 0.0, 118.0), (30.0, 25.0, 11.0), mats["navy"], bevel=3.5)
    rbox(root, (0.0, 0.0, 100.0), (44.0, 30.0, 40.0), mats["orange"], bevel=6.5)
    for x in (-11.0, 0.0, 11.0):
        rbox(root, (x, -15.0, 100.5), (6.0, 4.0, 40.0), mats["cream_glow"], bevel=1.6,
             rot_y=math.radians(22.0))
    capsule(root, (0.0, 0.0, 83.0), (0.0, 0.0, 70.0), 10.0, 4.6, mats["orange_dark"], vert=24)
    sphere(root, (0.0, 0.0, 69.5), 5.6, mats["plasma"])
    for x in (-19.5, 19.5):
        sphere(root, (x, -16.5, 103.0), 3.6, mats["amber_glow"])


SPECS = {
    "low": {"span": 76.0, "cx": 0.0, "cz": 32.0, "build": build_low},
    "wide": {"span": 152.0, "cx": 0.0, "cz": 26.0, "build": build_wide},
    "high": {"span": 96.0, "cx": 0.0, "cz": 102.0, "build": build_high},
}


def clear_root(root):
    for ch in list(root.children):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)


def render_kind(scene, kind, out_dir=None):
    spec = SPECS[kind]
    S = spec["span"]
    scene.render.resolution_x = int(S * K)
    scene.render.resolution_y = int(S * K)
    cam = scene.camera
    cam.location = (spec["cx"], -800.0, spec["cz"])
    cam.data.ortho_scale = S
    root = bpy.data.objects.new("Obstacle_" + kind, None)
    scene.collection.objects.link(root)
    spec["build"](root)
    root.rotation_euler = (0.0, 0.0, WIND_ROT)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(out_dir or ART_DIR, kind + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", kind, "->", scene.render.resolution_x, "x", scene.render.resolution_y)
    return root


def main():
    os.makedirs(ART_DIR, exist_ok=True)
    os.makedirs(SRC_DIR, exist_ok=True)
    scene = setup_scene()
    only = globals().get("OBSTACLES_ONLY")
    for kind in ("low", "wide", "high"):
        if only and kind not in only:
            continue
        root = render_kind(scene, kind)
        if not globals().get("OBSTACLES_KEEP", False):
            clear_root(root)
            scene.view_layers[0].update()

    if globals().get("OBSTACLES_NO_MAIN", False) or only:
        return
    # .blend: все три вида в ряд + обзорная камера.
    for kind, x in (("low", -150.0), ("wide", 0.0), ("high", 150.0)):
        root = bpy.data.objects.new("Obstacle_ref_" + kind, None)
        scene.collection.objects.link(root)
        SPECS[kind]["build"](root)
        root.rotation_euler = (0.0, 0.0, WIND_ROT)
        root.location = (x, 0.0, 0.0)
    cam = scene.camera
    cam.location = (0.0, -800.0, 77.0)
    cam.data.ortho_scale = 420.0
    scene.render.resolution_x = 1680
    scene.render.resolution_y = 620
    scene.render.filepath = "/tmp/zabeg_obstacles_preview.png"
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    scene.render.filepath = ""
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("saved", BLEND_PATH)


if not globals().get("OBSTACLES_NO_MAIN", False):
    main()
