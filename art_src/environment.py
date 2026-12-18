"""Окружение «Забег»: луна, силуэты города (дальний/ближний), плитка дороги.

Рендер в Blender 3.6 (EEVEE, орто, прозрачный фон).
1 unit = 1 px игры.
  art/env/moon.png           512x512   окно 320x320 px (луна r=100 в центре)
  art/env/skyline_far.png    2880x800  окно 1440x400 px (2x)
  art/env/skyline_near.png   2880x640  окно 1440x320 px (2x)
  art/env/road_tile.png      512x1376  окно 128x344 px (4x), тайлится по X
"""
import bpy
import math
import os
import random
from mathutils import Vector

PROJECT = "/Users/macbook/GodotProjects/runner"
ART_DIR = os.path.join(PROJECT, "art", "env")
SRC_DIR = os.path.join(PROJECT, "art_src")
BLEND_PATH = os.path.join(SRC_DIR, "environment.blend")

vl = None
mats = {}


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, base, rough=0.5, emit=None, emit_strength=0.0):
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
        # дальний план: светлее, «в дымке»
        "far_body": make_mat("FarBody", "#342c6b", 0.9, "#342c6b", 0.55),
        "far_roof": make_mat("FarRoof", "#413884", 0.85, "#413884", 0.55),
        "far_win_warm": make_mat("FarWinWarm", "#ffd9a0", 0.5, "#ffd9a0", 1.2),
        "far_win_cool": make_mat("FarWinCool", "#9fd8ff", 0.5, "#9fd8ff", 1.1),
        # ближний план: темнее, контрастнее
        "near_body": make_mat("NearBody", "#1f1a48", 0.85, "#1f1a48", 0.42),
        "near_roof": make_mat("NearRoof", "#2b255c", 0.8, "#2b255c", 0.45),
        "near_dark": make_mat("NearDark", "#161236", 0.85, "#161236", 0.5),
        "near_win_warm": make_mat("NearWinWarm", "#ffd28a", 0.4, "#ffd28a", 1.9),
        "near_win_cool": make_mat("NearWinCool", "#8ee6ff", 0.4, "#8ee6ff", 1.9),
        "near_win_pink": make_mat("NearWinPink", "#ff8fb8", 0.4, "#ff8fb8", 1.9),
        "neon_cyan": make_mat("NeonCyan", "#63e0ff", 0.3, "#63e0ff", 2.6),
        "neon_pink": make_mat("NeonPink", "#ff6fae", 0.3, "#ff6fae", 2.6),
        "neon_amber": make_mat("NeonAmber", "#ffc861", 0.3, "#ffc861", 2.6),
        # дорога
        "road_base": make_mat("RoadBase", "#15132e", 0.78, "#15132e", 0.35),
        "road_trim": make_mat("RoadTrim", "#272350", 0.7, "#272350", 0.3),
        "road_bottom": make_mat("RoadBottom", "#100f24", 0.85, "#100f24", 0.3),
        "road_seam": make_mat("RoadSeam", "#0d0c1f", 0.7, "#0d0c1f", 0.25),
        "road_seam_hi": make_mat("RoadSeamHi", "#2c2860", 0.6, "#2c2860", 0.35),
        "road_bolt": make_mat("RoadBolt", "#7fe3ff", 0.3, "#7fe3ff", 1.8),
        "road_line": make_mat("RoadLine", "#b9a4ff", 0.3, "#b9a4ff", 2.5),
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


def sphere(root, loc, r, mat, scale=(1.0, 1.0, 1.0), rot_y=0.0, seg=24, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r, location=Vector(loc))
    obj = vl.objects.active
    obj.scale = Vector(scale)
    obj.rotation_euler = (0.0, rot_y, 0.0)
    return _finish(obj, root, mat)


def capsule(root, p1, p2, r1, r2, mat, vert=16):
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


def rbox(root, loc, size, mat, bevel=0.0, rot_y=0.0, smooth_angle=50.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=Vector(loc))
    obj = vl.objects.active
    sx, sy, sz = size
    for v in obj.data.vertices:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "NONE"
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(smooth_angle)
    obj.rotation_euler = (0.0, rot_y, 0.0)
    obj.data.materials.append(mat)
    if root is not None:
        obj.parent = root
    return obj


def new_root(scene, name):
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    return root


def clear_root(root):
    for ch in list(root.children):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)


def setup_scene(bloom_intensity=0.06):
    global vl
    bpy.ops.wm.read_homefile(use_empty=True)
    vl = bpy.context.view_layer
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 80
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.0
    scene.eevee.bloom_knee = 0.5
    scene.eevee.bloom_radius = 5.0
    scene.eevee.bloom_intensity = bloom_intensity
    world = bpy.data.worlds.new("EnvWorld")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.045, 0.065, 0.16, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    init_materials()
    add_sun((0.38, 0.72, -0.58), (1.0, 0.94, 0.86), 3.2)
    add_sun((-0.45, 0.62, -0.12), (0.55, 0.68, 1.0), 1.1)
    add_sun((-0.55, -0.70, -0.30), (0.55, 0.88, 1.0), 2.2)
    bpy.ops.object.camera_add(location=(0.0, -1200.0, 0.0))
    cam = vl.objects.active
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    cam.data.type = "ORTHO"
    cam.data.clip_start = 1.0
    cam.data.clip_end = 4000.0
    scene.camera = cam
    return scene


def render_window(scene, res_x, res_y, cx, cz, span, out_name):
    """span — размер БОЛЬШЕЙ стороны окна в px игры (в Blender ortho_scale = большая сторона)."""
    cam = scene.camera
    cam.location = (cx, -1200.0, cz)
    cam.data.ortho_scale = span
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.filepath = os.path.join(ART_DIR, out_name)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    print("rendered", out_name, res_x, "x", res_y)


def make_moon_material():
    """Стилизованная луна: эмиссия с пятнами-кратерами и затемнением к краю."""
    m = bpy.data.materials.new("MoonMat")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.045
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    noise.inputs["Distortion"].default_value = 0.3
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*hexcol("#d8b27c"), 1.0)
    ramp.color_ramp.elements[1].position = 0.52
    ramp.color_ramp.elements[1].color = (*hexcol("#ffedc6"), 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Incoming"], dot.inputs[0])
    nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    limb = nt.nodes.new("ShaderNodeValToRGB")
    limb.color_ramp.elements[0].position = 0.05
    limb.color_ramp.elements[0].color = (0.34, 0.2, 0.18, 1.0)
    limb.color_ramp.elements[1].position = 0.92
    limb.color_ramp.elements[1].color = (1.0, 0.97, 0.9, 1.0)
    nt.links.new(dot.outputs["Value"], limb.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(limb.outputs["Color"], mix.inputs["Color2"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.9
    nt.links.new(mix.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def add_windows(root, x0, w, h, rng, win_mats, prob, win_w, win_h, dx, dz, margin_x, margin_z, y):
    cols = int((w - 2.0 * margin_x) // dx) + 1
    rows = int((h - margin_z - 8.0) // dz) + 1
    if cols <= 0 or rows <= 0:
        return
    start_x = x0 + (w - (cols - 1) * dx) * 0.5
    for r in range(rows):
        for c in range(cols):
            if rng.random() < prob:
                mat = win_mats[rng.randrange(len(win_mats))]
                rbox(root, (start_x + c * dx, y, margin_z + r * dz), (win_w, 0.8, win_h), mat)


def build_moon(root, radius=100.0):
    mat = make_moon_material()
    sphere(root, (0.0, 0.0, 0.0), radius, mat, seg=48, rings=32)


def build_far(root):
    rng = random.Random(20261219)
    W = 1440.0
    depth = 10.0
    body_mats = [mats["far_body"], mats["far_body"], mats["far_roof"]]
    win_mats = [mats["far_win_warm"], mats["far_win_warm"], mats["far_win_cool"]]
    x = 12.0
    while True:
        w = rng.uniform(56.0, 112.0)
        if x + w > W - 12.0:
            break
        h = rng.uniform(140.0, 330.0)
        if rng.random() < 0.3:
            h = rng.uniform(120.0, 210.0)
        rbox(root, (x + w / 2.0, 0.0, h / 2.0), (w, depth, h), rng.choice(body_mats), bevel=1.5)
        add_windows(root, x, w, h, rng, win_mats, 0.20, 4.5, 6.5, 11.0, 14.0, 8.0, 14.0, -depth / 2.0 - 0.4)
        if rng.random() < 0.55:
            tw = w * rng.uniform(0.3, 0.55)
            th = rng.uniform(12.0, 32.0)
            tx = x + w * rng.uniform(0.15, 0.6)
            rbox(root, (tx + tw / 2.0, 0.0, h + th / 2.0), (tw, depth * 0.8, th), mats["far_roof"], bevel=1.5)
        if rng.random() < 0.4:
            ax = x + w * rng.uniform(0.3, 0.7)
            ah = rng.uniform(22.0, 42.0)
            capsule(root, (ax, 0.0, h), (ax, 0.0, h + ah), 2.2, 1.4, mats["far_roof"], vert=8)
            sphere(root, (ax, 0.0, h + ah + 2.0), 3.0, mats["far_win_warm"], seg=10, rings=6)
        x += w + rng.uniform(8.0, 26.0)


def build_near(root):
    rng = random.Random(77123)
    W = 1440.0
    depth = 14.0
    body_mats = [mats["near_body"], mats["near_body"], mats["near_roof"]]
    win_mats = [mats["near_win_warm"], mats["near_win_cool"], mats["near_win_warm"], mats["near_win_pink"]]
    neon_mats = [mats["neon_cyan"], mats["neon_pink"], mats["neon_amber"]]
    x = 14.0
    while True:
        w = rng.uniform(88.0, 176.0)
        if x + w > W - 14.0:
            break
        h = rng.uniform(105.0, 262.0)
        rbox(root, (x + w / 2.0, 0.0, h / 2.0), (w, depth, h), rng.choice(body_mats), bevel=2.0)
        rbox(root, (x + w / 2.0, 0.0, h - 4.0), (w + 4.0, depth + 2.0, 8.0), mats["near_roof"], bevel=1.5)
        add_windows(root, x, w, h - 10.0, rng, win_mats, 0.30, 6.0, 9.0, 13.5, 17.0, 9.0, 20.0, -depth / 2.0 - 0.4)
        roll = rng.random()
        if roll < 0.5:
            tw = w * rng.uniform(0.28, 0.5)
            th = rng.uniform(14.0, 26.0)
            tx = x + w * rng.uniform(0.15, 0.55)
            rbox(root, (tx + tw / 2.0, 0.0, h + th / 2.0), (tw, depth * 0.75, th), mats["near_roof"], bevel=1.8)
        elif roll < 0.75:
            tx = x + w * rng.uniform(0.25, 0.65)
            capsule(root, (tx, 0.0, h), (tx, 0.0, h + 20.0), 9.0, 9.0, mats["near_dark"], vert=14)
            capsule(root, (tx, 0.0, h + 18.0), (tx, 0.0, h + 28.0), 9.5, 1.2, mats["near_dark"], vert=14)
        if rng.random() < 0.5:
            ax = x + w * rng.uniform(0.2, 0.8)
            ah = rng.uniform(24.0, 40.0)
            capsule(root, (ax, 0.0, h), (ax, 0.0, h + ah), 2.4, 1.5, mats["near_dark"], vert=8)
            light_mat = mats["neon_pink"] if rng.random() < 0.5 else mats["near_win_warm"]
            sphere(root, (ax, 0.0, h + ah + 2.5), 3.4, light_mat, seg=10, rings=6)
        if rng.random() < 0.7:
            nm = rng.choice(neon_mats)
            sw = rng.uniform(20.0, 40.0)
            sh = rng.uniform(6.0, 10.0)
            sx = x + (w - sw) * rng.uniform(0.12, 0.88)
            sz = h * rng.uniform(0.55, 0.82)
            rbox(root, (sx + sw / 2.0, -depth / 2.0 - 1.5, sz), (sw, 2.0, sh), nm, bevel=1.2)
        x += w + rng.uniform(10.0, 30.0)


def build_road(root):
    # основное полотно (с запасом за края тайла — бесшовная стыковка по X)
    rbox(root, (64.0, 1.5, 172.0), (134.0, 3.0, 348.0), mats["road_base"])
    # верхний неоновый кант (сиреневый)
    capsule(root, (-12.0, -0.4, 339.5), (140.0, -0.4, 339.5), 2.4, 2.4, mats["road_line"], vert=16)
    # поясок под кантом
    rbox(root, (64.0, -0.6, 327.0), (134.0, 2.0, 12.0), mats["road_trim"])
    # нижняя тёмная зона
    rbox(root, (64.0, -0.3, 40.0), (134.0, 2.0, 80.0), mats["road_bottom"])
    # шов панели в центре тайла (повторяется каждые 128 px)
    rbox(root, (64.0, -0.8, 168.0), (2.6, 2.0, 290.0), mats["road_seam"])
    rbox(root, (66.3, -0.9, 168.0), (1.4, 2.0, 290.0), mats["road_seam_hi"])
    # заклёпки-огоньки
    for x in (16.0, 112.0):
        for z in (312.0, 300.0):
            sphere(root, (x, -1.2, z), 2.2, mats["road_bolt"], seg=14, rings=8)


def main():
    os.makedirs(ART_DIR, exist_ok=True)
    os.makedirs(SRC_DIR, exist_ok=True)
    scene = setup_scene()
    only = globals().get("ENV_ONLY")
    want = (lambda k: only is None or k in only)

    if want("moon"):
        root = new_root(scene, "Moon")
        build_moon(root)
        render_window(scene, 512, 512, 0.0, 0.0, 320.0, "moon.png")
        clear_root(root)
        scene.view_layers[0].update()
    if want("far"):
        root = new_root(scene, "SkylineFar")
        build_far(root)
        render_window(scene, 2880, 800, 720.0, 200.0, 1440.0, "skyline_far.png")
        if only is not None:
            return
    if want("near"):
        root = new_root(scene, "SkylineNear")
        build_near(root)
        render_window(scene, 2880, 640, 720.0, 160.0, 1440.0, "skyline_near.png")
        if only is not None:
            return
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC_DIR, "skylines.blend"))

    scene = setup_scene()
    root = new_root(scene, "RoadTile")
    build_road(root)
    render_window(scene, 512, 1376, 64.0, 172.0, 344.0, "road_tile.png")
    scene.render.filepath = ""
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("saved", BLEND_PATH)


if not globals().get("ENV_NO_MAIN", False):
    main()
