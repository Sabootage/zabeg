"""Раннер «Забег»: процедурная модель бегуна в Blender + рендер спрайтов.

Запускается внутри живого Blender 3.6 (MCP execute_blender_code).
1 unit = 1 px игры, Z вверх, бегун смотрит вправо (+X),
камера ортографическая со стороны -Y.
Кадры: run_0..run_5 (цикл бега), jump, slide_0..slide_1.
Холст у всех кадров один: X в [-62, 42], Z в [-2, 102] (104x104 px, рендер 416x416).
"""
import bpy
import math
import os
from mathutils import Vector

PROJECT = "/Users/macbook/GodotProjects/runner"
ART_DIR = os.path.join(PROJECT, "art", "player")
SRC_DIR = os.path.join(PROJECT, "art_src")
BLEND_PATH = os.path.join(SRC_DIR, "runner.blend")

CANVAS_CENTER_X = -10.0
CANVAS_CENTER_Z = 50.0
CANVAS_SPAN = 104.0
RENDER_SIZE = 416

HIP_Z = 44.4
L_THIGH = 19.0
L_SHIN = 18.0
WIND_ROT = math.radians(-14.0)  # поворот вокруг Z: лёгкий 3/4-разворот к камере

vl = None
mats = {}


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, base, rough=0.45, emit=None, emit_strength=0.0, metallic=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*hexcol(base), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emit is not None:
        bsdf.inputs["Emission"].default_value = (*hexcol(emit), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


def init_materials():
    global mats
    mats = {
        "suit": make_mat("RunnerSuit", "#3fb4f5", 0.42),
        "suit_far": make_mat("RunnerSuitFar", "#2a7fb5", 0.5),
        "pants": make_mat("RunnerPants", "#273f7c", 0.5),
        "pants_far": make_mat("RunnerPantsFar", "#1b2b57", 0.55),
        "hood": make_mat("RunnerHood", "#28345f", 0.5),
        "hood_dark": make_mat("RunnerHoodDark", "#1a2342", 0.55),
        "belt": make_mat("RunnerBelt", "#1a2342", 0.5),
        "coral": make_mat("RunnerCoral", "#ff7e55", 0.45, "#ff7e55", 0.18),
        "glow_warm": make_mat("RunnerGlowWarm", "#ffd166", 0.4, "#ffd166", 1.8),
        "glow_cyan": make_mat("RunnerGlowCyan", "#9deaff", 0.35, "#8fe6ff", 2.0),
        "visor": make_mat("RunnerVisor", "#e8fdff", 0.2, "#a8f0ff", 2.6),
        "cream": make_mat("RunnerCream", "#fdf1dc", 0.5),
        "cream_far": make_mat("RunnerCreamFar", "#c9bca8", 0.55),
        "sole": make_mat("RunnerSole", "#ff6f59", 0.45),
        "sole_far": make_mat("RunnerSoleFar", "#b84d3d", 0.5),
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


def reset_scene():
    global vl
    bpy.ops.wm.read_homefile(use_empty=True)
    vl = bpy.context.view_layer
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RENDER_SIZE
    scene.render.resolution_y = RENDER_SIZE
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 75
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.05
    scene.eevee.bloom_knee = 0.5
    scene.eevee.bloom_radius = 4.5
    scene.eevee.bloom_intensity = 0.07
    world = bpy.data.worlds.new("RunnerWorld")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.045, 0.065, 0.16, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    init_materials()
    add_sun((0.38, 0.72, -0.58), (1.0, 0.94, 0.86), 3.4)    # ключевой: спереди-слева-сверху
    add_sun((-0.45, 0.62, -0.12), (0.55, 0.68, 1.0), 1.1)   # заполняющий: спереди-справа
    add_sun((-0.55, -0.70, -0.30), (0.55, 0.88, 1.0), 2.6)  # контровой: сзади-справа, циан
    bpy.ops.object.camera_add(location=(CANVAS_CENTER_X, -800.0, CANVAS_CENTER_Z))
    cam = vl.objects.active
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = CANVAS_SPAN
    cam.data.clip_start = 1.0
    cam.data.clip_end = 3000.0
    scene.camera = cam
    return scene


def _finish(obj, root, mat):
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if root is not None:
        obj.parent = root
    return obj


def sphere(root, loc, r, mat, scale=(1.0, 1.0, 1.0), rot_y=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=r, location=Vector(loc))
    obj = vl.objects.active
    obj.scale = Vector(scale)
    obj.rotation_euler = (0.0, rot_y, 0.0)
    return _finish(obj, root, mat)


def capsule(root, p1, p2, r1, r2, mat, vert=20):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    length = d.length
    if length < 1e-6:
        return None
    bpy.ops.mesh.primitive_cone_add(vertices=vert, radius1=r1, radius2=r2, depth=length,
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


def rot_y(vec, ang):
    c, s = math.cos(ang), math.sin(ang)
    return Vector((vec[0] * c + vec[2] * s, vec[1], -vec[0] * s + vec[2] * c))


def torso_frame(hip, tilt):
    H = Vector((hip[0], 0.0, hip[1]))
    up = Vector((math.sin(tilt), 0.0, math.cos(tilt)))
    fwd = Vector((math.cos(tilt), 0.0, -math.sin(tilt)))
    return H, up, fwd


def build_torso(root, hip, tilt):
    H, up, fwd = torso_frame(hip, tilt)
    neck = H + up * 25.0
    capsule(root, H, neck, 13.0, 10.6, mats["suit"])
    sphere(root, H, 12.8, mats["suit"], scale=(1.0, 0.86, 1.0))
    sphere(root, neck, 10.8, mats["suit"], scale=(1.0, 0.86, 1.0))
    # пояс
    sphere(root, H + up * 5.0, 1.0, mats["belt"], scale=(12.9, 11.2, 3.4), rot_y=tilt)
    # светящийся маячок на груди
    sphere(root, H + up * 16.5 + fwd * 10.6, 1.0, mats["glow_cyan"], scale=(2.6, 3.4, 4.4), rot_y=tilt)
    # рюкзак с тёплой светящейся полосой
    rbox(root, H + up * 12.5 - fwd * 12.3, (10.0, 14.5, 15.5), mats["coral"], bevel=3.5, rot_y=tilt)
    rbox(root, H + up * 12.5 - fwd * 18.0, (2.4, 5.5, 8.5), mats["glow_warm"], bevel=1.0, rot_y=tilt)
    return H, up, fwd, neck


def build_head(root, neck, tilt):
    H, up, fwd = torso_frame((neck.x, neck.z), tilt)
    hc = neck + up * 8.6 + fwd * 2.0
    sphere(root, hc, 14.2, mats["hood"], scale=(1.0, 0.94, 1.0))
    # светящийся визор на обращённой к камере стороне головы
    vc = hc + fwd * 6.5 + Vector((0.0, -11.2, 0.0)) + up * 1.2
    sphere(root, vc, 1.0, mats["visor"], scale=(7.8, 4.6, 4.3), rot_y=tilt)
    # тёмная бровь-козырёк над визором
    brow = hc + fwd * 4.0 + Vector((0.0, -9.5, 0.0)) + up * 7.6
    sphere(root, brow, 1.0, mats["hood_dark"], scale=(9.8, 4.2, 2.2), rot_y=tilt)
    return hc


def build_scarf(root, neck, tilt, phase, slide_mode=False):
    H, up, fwd = torso_frame((neck.x, neck.z), tilt)
    sphere(root, neck - up * 0.6, 1.0, mats["coral"], scale=(9.8, 10.2, 4.4), rot_y=tilt)
    p = neck - up * 1.0 - fwd * 5.0 + Vector((0.0, -2.5, 0.0))
    if slide_mode:
        specs = [(Vector((-0.88, 0.0, 0.50 + 0.14 * math.sin(phase + 0.4))), 9.0),
                 (Vector((-0.96, 0.0, 0.30 + 0.16 * math.sin(phase + 1.2))), 9.5),
                 (Vector((-0.95, 0.0, 0.02 + 0.18 * math.sin(phase + 2.0))), 8.0)]
    else:
        specs = [(Vector((-1.0, 0.0, 0.26 + 0.22 * math.sin(phase + 0.5))), 11.0),
                 (Vector((-1.0, 0.0, 0.06 + 0.26 * math.sin(phase + 1.4))), 12.0),
                 (Vector((-1.0, 0.0, -0.22 + 0.28 * math.sin(phase + 2.3))), 10.0)]
    radii = [4.2, 3.4, 2.6, 1.7]
    pts = [p]
    for d, length in specs:
        pts.append(pts[-1] + d.normalized() * length)
    for i in range(3):
        capsule(root, pts[i], pts[i + 1], radii[i], radii[i + 1], mats["coral"])
        sphere(root, pts[i + 1], radii[i + 1], mats["coral"])


def build_arm(root, shoulder, side_y, s_deg, bend_deg, far):
    sh = Vector((shoulder[0], side_y, shoulder[1]))
    s = math.radians(s_deg)
    f = math.radians(s_deg + bend_deg)
    el = sh + Vector((math.sin(s), 0.0, -math.cos(s))) * 13.5
    hand = el + Vector((math.sin(f), 0.0, -math.cos(f))) * 12.5
    suit = mats["suit_far"] if far else mats["suit"]
    glove = mats["cream_far"] if far else mats["cream"]
    sphere(root, sh, 7.4, suit)
    capsule(root, sh, el, 6.0, 5.2, suit)
    sphere(root, el, 5.4, suit)
    capsule(root, el, hand, 5.2, 4.6, suit)
    # манжета перчатки
    cuff = el + (hand - el).normalized() * (12.5 - 2.2)
    sphere(root, cuff, 5.1, mats["sole_far"] if far else mats["coral"])
    sphere(root, hand, 5.6, glove)
    return hand


def _shoe(root, ankle, pitch, far):
    upper = mats["cream_far"] if far else mats["cream"]
    sole = mats["sole_far"] if far else mats["sole"]
    pants = mats["pants_far"] if far else mats["pants"]
    sphere(root, ankle + Vector((0.0, 0.0, 1.4)), 5.6, pants)
    center = ankle + rot_y((4.4, 0.0, -3.0), pitch)
    sphere(root, center, 1.0, upper, scale=(10.6, 5.6, 4.4), rot_y=pitch)
    sole_center = ankle + rot_y((4.7, 0.0, -5.9), pitch)
    sphere(root, sole_center, 1.0, sole, scale=(11.0, 5.8, 2.3), rot_y=pitch)
    # нижние точки подошвы для автопостановки на землю
    return [ankle.z + rot_y((x, 0.0, -8.2), pitch).z for x in (-4.0, 4.0, 13.5)]


def build_leg_angles(root, hip, side_y, a_deg, bend_deg, far):
    hp = Vector((hip[0], side_y, hip[1]))
    a = math.radians(a_deg)
    b = math.radians(bend_deg)
    knee = hp + Vector((math.sin(a), 0.0, -math.cos(a))) * L_THIGH
    ankle = knee + Vector((math.sin(a - b), 0.0, -math.cos(a - b))) * L_SHIN
    return build_leg_points(root, hp, knee, ankle, a - b, far)


def build_leg_points(root, hp, knee, ankle, shin_angle, far, foot_pitch=None):
    pants = mats["pants_far"] if far else mats["pants"]
    hp = Vector(hp)
    knee = Vector(knee)
    ankle = Vector(ankle)
    sphere(root, hp, 8.6, pants)
    capsule(root, hp, knee, 8.2, 6.8, pants)
    sphere(root, knee, 6.9, pants)
    capsule(root, knee, ankle, 6.6, 5.6, pants)
    pitch = foot_pitch if foot_pitch is not None else -shin_angle * 0.42
    return _shoe(root, ankle, pitch, far)


def pose_run(root, phase):
    tilt = math.radians(7.0)
    hip = (0.0, HIP_Z)
    H, up, fwd, neck = build_torso(root, hip, tilt)
    build_head(root, neck, tilt)
    build_scarf(root, neck, tilt, phase)
    lowest = []
    for far, phi, y in ((True, phase + math.pi, 6.8), (False, phase, -6.8)):
        a = 4.0 + 40.0 * math.sin(phi)
        bend = max(4.0, 46.0 + 40.0 * math.sin(phi + 0.35))
        lowest += build_leg_angles(root, hip, y, a, bend, far)
    sh = (neck.x - 1.2, neck.z - 3.4)
    for far, psi, y in ((True, phase + math.pi, 6.8), (False, phase, -6.8)):
        s_deg = -2.0 - 36.0 * math.sin(psi)
        bend_deg = 76.0 + 10.0 * math.sin(psi + 0.8)
        build_arm(root, sh, y, s_deg, bend_deg, far)
    return min(lowest)


def pose_jump(root):
    tilt = math.radians(12.0)
    hip = (0.0, HIP_Z + 1.0)
    H, up, fwd, neck = build_torso(root, hip, tilt)
    build_head(root, neck, tilt)
    build_scarf(root, neck, tilt, 2.2)
    lowest = []
    lowest += build_leg_angles(root, hip, 6.8, 58.0, 96.0, True)
    lowest += build_leg_angles(root, hip, -6.8, 30.0, 78.0, False)
    sh = (neck.x - 1.2, neck.z - 3.2)
    build_arm(root, sh, 6.8, 62.0, 78.0, True)
    build_arm(root, sh, -6.8, -46.0, 96.0, False)
    return min(lowest)


def pose_slide(root, phase):
    tilt = math.radians(-58.0)
    hip = (-6.0, 15.0)
    H, up, fwd, neck = build_torso(root, hip, tilt)
    build_head(root, neck, tilt)
    build_scarf(root, neck, tilt, phase, slide_mode=True)
    lowest = []
    # ближняя нога вытянута вперёд
    lowest += build_leg_points(root, (-6.0, -6.8, 15.0), (12.0, -6.8, 13.2), (26.5, -6.8, 9.0),
                               math.radians(-10.0), False, foot_pitch=math.radians(-22.0))
    # дальняя нога согнута, колено вверх
    lowest += build_leg_points(root, (-6.0, 6.8, 15.0), (9.0, 6.8, 26.0), (14.0, 6.8, 9.5),
                               math.radians(-30.0), True, foot_pitch=math.radians(-8.0))
    # ближняя рука выброшена вперёд, дальняя отведена назад
    sh = (neck.x - up.x * 3.5, neck.z - up.z * 3.5)
    build_arm(root, sh, 6.8, -72.0, -18.0, True)
    build_arm(root, sh, -6.8, 68.0, 24.0, False)
    return min(lowest)


def clear_pose(root):
    for ch in list(root.children):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)


def lowest_z(root):
    """Точная нижняя точка всех мешей позы (с модификаторами) в мировых координатах."""
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    mn = 1e9
    for ch in root.children:
        if ch.type != "MESH":
            continue
        ev = ch.evaluated_get(deps)
        me = ev.to_mesh()
        mw = ch.matrix_world
        for v in me.vertices:
            z = (mw @ v.co).z
            if z < mn:
                mn = z
        ev.to_mesh_clear()
    return mn


def render_pose(scene, root, _ignored, out_name):
    root.rotation_euler = (0.0, 0.0, WIND_ROT)
    bpy.context.view_layer.update()
    mn = lowest_z(root)
    root.location = (0.0, 0.0, -mn)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(ART_DIR, out_name)
    bpy.ops.render.render(write_still=True)
    print("rendered", out_name, "grounded by", round(-mn, 2))


def main():
    os.makedirs(ART_DIR, exist_ok=True)
    os.makedirs(SRC_DIR, exist_ok=True)
    scene = reset_scene()
    frames = globals().get("RUNNER_FRAMES")
    only = set(frames) if frames else None

    poses = []
    for i in range(6):
        poses.append(("run_%d" % i, lambda r, ph=i * math.pi / 3.0: pose_run(r, ph)))
    poses.append(("jump", lambda r: pose_jump(r)))
    poses.append(("slide_0", lambda r: pose_slide(r, 0.0)))
    poses.append(("slide_1", lambda r: pose_slide(r, 1.1)))

    for name, builder in poses:
        if only is not None and name not in only:
            continue
        root = bpy.data.objects.new("Runner_" + name, None)
        scene.collection.objects.link(root)
        bpy.context.view_layer.update()
        lowest = builder(root)
        render_pose(scene, root, lowest, name + ".png")
        clear_pose(root)
        scene.view_layers[0].update()

    # Сохраняем .blend с базовой позой бега для правок вручную.
    root = bpy.data.objects.new("Runner_ref", None)
    scene.collection.objects.link(root)
    bpy.context.view_layer.update()
    pose_run(root, 0.0)
    root.rotation_euler = (0.0, 0.0, WIND_ROT)
    bpy.context.view_layer.update()
    root.location = (0.0, 0.0, -lowest_z(root))
    bpy.context.view_layer.update()
    scene.render.filepath = ""
    if globals().get("RUNNER_SAVE", True):
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        print("saved", BLEND_PATH)
    print("done runner: frames =", [n for n, _ in poses])


if not globals().get("RUNNER_NO_MAIN", False):
    main()
