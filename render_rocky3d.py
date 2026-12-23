"""Rocky 3D cartoon renderer (Blender, low-poly primitives, NOT photo animation).

Pipeline: story3.py -> voice.py -> THIS -> add_captions.py -> audio_fx.py
Reads story.json + audio duration, builds a cute chibi 3D explorer Rocky
(olive jacket, backpack, compass - same character as before, now real 3D),
low-poly 3D sets per scene (forest/village/city/river/mountain/desert/
cave/night/space/volcano), walk/run/jump/surprise/celebrate animation,
camera moves. Output: raw3d.mp4 (silent, 540x960@20fps, upscaled later).

Env: ROCKY_DURATION=45 (override), ROCKY_DRY_RUN=1 (plan only, no Blender),
     ROCKY_STILL=40 (one PNG), ROCKY_RES_PCT=50
Run: xvfb-run blender -b -P render_rocky3d.py
"""
import json
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd())
from rocky3d_plan import FPS, SET_COLORS, build_plan  # noqa: E402


def audio_duration():
    if os.environ.get("ROCKY_DURATION"):
        return float(os.environ["ROCKY_DURATION"])
    for p in ("audio/full.wav", "audio/full.mp3"):
        if os.path.exists(p):
            try:
                out = subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", p], text=True)
                return float(out.strip()) + 0.6
            except Exception as e:
                print("WARN ffprobe:", e)
    return 45.0


def load_plan():
    story = json.load(open("story.json", encoding="utf-8"))
    return build_plan(story, audio_duration())


if os.environ.get("ROCKY_DRY_RUN"):
    print(json.dumps(load_plan(), ensure_ascii=False, indent=1))
    sys.exit(0)

import bpy  # noqa: E402

PLAN = load_plan()
print(f"ROCKY3D {PLAN['total_duration']}s {PLAN['frames']} frames scenes={len(PLAN['scenes'])}")
for s in PLAN["scenes"]:
    print(f" scene{s['index']+1} {s['set']} {s['action']} {s['start']}-{s['end']}s")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, rgb, rough=0.85, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in b.inputs:
                b.inputs[k].default_value = (*rgb, 1)
                break
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = emit
    return m


def finish(obj, material, smooth=True):
    if material:
        obj.data.materials.append(material)
    if smooth and obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def sphere(name, r, loc, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12)
    o = finish(bpy.context.object, material)
    o.name, o.scale = name, scale
    return o


def box(name, size, loc, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = finish(bpy.context.object, material, smooth=False)
    o.name, o.dimensions, o.rotation_euler = name, size, rot
    return o


def cyl(name, r, depth, loc, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=14)
    o = finish(bpy.context.object, material)
    o.name, o.rotation_euler = name, rot
    return o


def cone(name, r, depth, loc, material):
    bpy.ops.mesh.primitive_cone_add(radius1=r, depth=depth, location=loc, vertices=14)
    o = finish(bpy.context.object, material)
    o.name = name
    return o


def empty(name, loc):
    bpy.ops.object.empty_add(location=loc)
    o = bpy.context.object
    o.name = name
    return o


def parent(child, par):
    bpy.context.view_layer.update()
    child.parent = par
    child.matrix_parent_inverse = par.matrix_world.inverted()


# ---------- Rocky: chibi 3D explorer ----------
SKIN = mat("Skin", (0.96, 0.72, 0.52), 0.6)
HAIR = mat("Hair", (0.08, 0.06, 0.05), 0.7)
JACKET = mat("Jacket", (0.32, 0.42, 0.18))
SHIRT = mat("Shirt", (0.08, 0.08, 0.10))
PANTS = mat("Pants", (0.30, 0.20, 0.12))
BOOTS = mat("Boots", (0.55, 0.38, 0.20), 0.6)
PACK = mat("Pack", (0.20, 0.22, 0.30))
GOLD = mat("Gold", (1.0, 0.78, 0.25), 0.35, 0.3)
WHITE = mat("White", (1, 1, 1), 0.35)
DARK = mat("Dark", (0.05, 0.05, 0.07), 0.4)
PINK = mat("Pink", (1.0, 0.55, 0.60), 0.6)

pivot = empty("RockyPivot", (0, 0, 0))
parts = []
parts.append(sphere("Head", 0.52, (0, 0, 2.05), SKIN, (1, 0.92, 1.02)))
parts.append(sphere("Hair", 0.54, (0, 0.10, 2.22), HAIR, (1.02, 0.95, 0.82)))
parts.append(sphere("FacePatch", 0.47, (0, -0.13, 1.98), SKIN, (0.92, 0.75, 0.92)))
for sx in (-1, 1):
    parts.append(sphere(f"EyeW{sx}", 0.105, (0.19 * sx, -0.47, 2.08), WHITE, (1, 0.45, 1.25)))
    parts.append(sphere(f"Eye{sx}", 0.055, (0.19 * sx, -0.53, 2.08), DARK, (1, 0.4, 1.3)))
    parts.append(sphere(f"Cheek{sx}", 0.09, (0.34 * sx, -0.42, 1.88), PINK, (1, 0.4, 0.7)))
    parts.append(sphere(f"Ear{sx}", 0.11, (0.52 * sx, 0, 2.02), SKIN, (0.45, 0.8, 1)))
parts.append(sphere("Nose", 0.07, (0, -0.52, 1.93), SKIN, (1, 0.7, 0.8)))
bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.025,
                                 location=(0, -0.47, 1.80), major_segments=20, minor_segments=6)
smile = finish(bpy.context.object, DARK)
smile.name, smile.rotation_euler, smile.scale = "Smile", (math.radians(115), 0, 0), (1, 1, 0.7)
parts.append(smile)
parts.append(sphere("Torso", 0.52, (0, 0, 1.18), JACKET, (1.05, 0.78, 1.05)))
parts.append(box("ShirtFront", (0.42, 0.10, 0.62), (0, -0.40, 1.18), SHIRT))
parts.append(box("Backpack", (0.62, 0.30, 0.78), (0, 0.48, 1.28), PACK))
parts.append(cyl("Compass", 0.11, 0.05, (0.28, -0.46, 1.38), GOLD, (math.radians(90), 0, 0)))
parts.append(box("Belt", (0.78, 0.55, 0.14), (0, 0, 0.82), BOOTS))

arms, legs = {}, {}
for side, sx in (("L", -1), ("R", 1)):
    ap = empty(f"ArmPivot{side}", (0.55 * sx, 0, 1.48))
    arm = cyl(f"Arm{side}", 0.13, 0.72, (0.68 * sx, 0, 1.16), JACKET, (0, math.radians(14 * sx), 0))
    hand = sphere(f"Hand{side}", 0.13, (0.77 * sx, 0, 0.80), SKIN)
    parent(arm, ap); parent(hand, ap); parent(ap, pivot)
    arms[side] = ap
    lp = empty(f"LegPivot{side}", (0.24 * sx, 0, 0.82))
    leg = cyl(f"Leg{side}", 0.16, 0.66, (0.24 * sx, 0, 0.48), PANTS)
    boot = box(f"Boot{side}", (0.26, 0.42, 0.16), (0.24 * sx, -0.08, 0.09), BOOTS)
    parent(leg, lp); parent(boot, lp); parent(lp, pivot)
    legs[side] = lp
for o in parts:
    parent(o, pivot)

# ---------- 3D sets ----------
def tree(x, y, s, leaf, trunk):
    return [cyl("Trunk", 0.14 * s, 1.2 * s, (x, y, 0.6 * s), trunk),
            sphere("Leaves", 0.75 * s, (x, y, 1.65 * s), leaf, (1, 1, 1.15)),
            sphere("Leaves2", 0.5 * s, (x + 0.4 * s, y, 1.25 * s), leaf)]


def house(x, y, s, wall, roof):
    return [box("House", (1.5 * s, 1.2 * s, 1.1 * s), (x, y, 0.55 * s), wall),
            cone("Roof", 1.15 * s, 0.8 * s, (x, y, 1.5 * s), roof),
            box("Door", (0.35 * s, 0.06, 0.6 * s), (x, y - 0.62 * s, 0.32 * s), roof)]


def build_set(name):
    sky, ground_c, accent_c = SET_COLORS[name]
    g = mat(f"{name}Ground", ground_c)
    acc = mat(f"{name}Accent", accent_c, 0.5, 0.45)
    objs = []
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0))
    objs.append(finish(bpy.context.object, g, smooth=False))
    # path Rocky walks on
    objs.append(box("Path", (2.2, 30, 0.04), (0, 5, 0.02), mat(f"{name}Path", tuple(min(1, c + 0.18) for c in ground_c))))
    # sun / moon
    objs.append(sphere("SunMoon", 0.85, (-3.4, 9, 5.2), acc))
    leaf, trunk = mat(f"{name}Leaf", (0.18, 0.55, 0.25)), mat(f"{name}Trunk", (0.40, 0.25, 0.12))
    rock = mat(f"{name}Rock", (0.45, 0.45, 0.50))
    if name in ("forest", "night", "village"):
        for x, y, s in [(-3, 3, 1.2), (3.2, 4, 1.4), (-4, 7, 1.7), (4.2, 8, 1.6), (-2.6, 10, 2), (2.8, 12, 2.1)]:
            objs += tree(x, y, s, leaf, trunk)
    if name == "village":
        objs += house(-3.4, 6, 1.2, mat("Wall", (0.98, 0.85, 0.60)), mat("RoofM", (0.85, 0.35, 0.20)))
        objs += house(3.6, 8, 1.4, mat("Wall2", (0.85, 0.92, 1.0)), mat("Roof2", (0.30, 0.45, 0.85)))
    if name == "city":
        for i, (x, h) in enumerate([(-3.6, 3.4), (3.6, 4.2), (-4.4, 5), (4.5, 3), (-3, 8), (3.2, 6.5)]):
            y = 4 + i * 1.8
            objs.append(box("Building", (1.7, 1.4, h), (x, y, h / 2), mat(f"B{i}", (0.55 + 0.06 * i, 0.60, 0.75))))
            objs.append(box("WindowGlow", (1.2, 0.05, h * 0.55), (x, y - 0.72, h * 0.55), acc))
    if name == "river":
        objs.append(box("River", (14, 3.2, 0.06), (0, 6.5, 0.05), mat("Water", (0.15, 0.65, 0.95), 0.25, 0.15)))
        objs.append(box("Bridge", (2.4, 3.6, 0.16), (0, 6.5, 0.22), trunk))
        for x in (-3.5, 3.5):
            objs += tree(x, 3.5, 1.2, leaf, trunk)
    if name in ("mountain", "desert", "volcano", "cave"):
        for x, y, s in [(-4, 8, 3.2), (4.2, 9, 3.8), (0, 14, 5)]:
            objs.append(cone("Mountain", 2.2 * s / 2, s, (x, y, s / 2), rock if name != "desert" else g))
        if name == "volcano":
            objs.append(sphere("Lava", 0.7, (0, 14, 5.05), acc, (1, 1, 0.35)))
        if name == "cave":
            for x, y in [(-2.5, 4), (2.6, 5), (-3.4, 7), (3.5, 8)]:
                objs.append(cone("Crystal", 0.32, 1.5, (x, y, 0.75), acc))
    if name == "space":
        for i in range(26):
            x, y, z = ((i * 37) % 13) - 6, 7 + (i % 5), 2.5 + (i * 13 % 40) / 10
            objs.append(sphere("Star", 0.07, (x, y, z), acc))
        objs.append(sphere("Planet", 1.15, (3.6, 10, 4.6), mat("PlanetM", (0.65, 0.40, 0.95), 0.6, 0.2)))
    if name == "night":
        for i in range(16):
            objs.append(sphere("Firefly", 0.06, (-3 + (i * 29 % 60) / 10, 2 + i % 6, 0.8 + (i % 4) * 0.5), acc))
    # floating sparkles every set (magic feel)
    for i in range(10):
        objs.append(sphere("Sparkle", 0.055, (-2.8 + i * 0.62, 1.5 + (i % 3), 2.6 + (i % 4) * 0.45), acc))
    root = empty(f"Set_{name}", (0, 0, 0))
    for o in objs:
        parent(o, root)
    return root


set_roots = {name: build_set(name) for name in {s["set"] for s in PLAN["scenes"]}}

# world + lights (sky colour keyframed per scene below)
world = bpy.data.worlds.new("World")
world.use_nodes = True
scene.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs[1].default_value = 0.85
bpy.ops.object.light_add(type="SUN", location=(5, -5, 10))
sun = bpy.context.object
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(48), 0, math.radians(35))
bpy.ops.object.light_add(type="AREA", location=(-4, -4, 6))
bpy.context.object.data.energy = 80
bpy.context.object.data.size = 5

cam_target = empty("CamTarget", (0, 0, 1.45))
bpy.ops.object.camera_add(location=(0, -6.2, 2.4))
camera = bpy.context.object
camera.data.lens = 36
tr = camera.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = cam_target, "TRACK_NEGATIVE_Z", "UP_Y"
scene.camera = camera

TOTAL = PLAN["frames"]
scene.frame_start, scene.frame_end, scene.render.fps = 1, TOTAL, FPS


def key(o, path, f):
    o.keyframe_insert(data_path=path, frame=max(1, min(TOTAL, int(f))))


def frame(t):
    return max(1, min(TOTAL, int(round(t * FPS)) + 1))


# set visibility + sky per scene
for name, root in set_roots.items():
    for s in PLAN["scenes"]:
        root.hide_render = root.hide_viewport = (s["set"] != name)
        key(root, "hide_render", frame(s["start"]))
        key(root, "hide_viewport", frame(s["start"]))
for s in PLAN["scenes"]:
    bg.inputs[0].default_value = (*SET_COLORS[s["set"]][0], 1)
    bg.inputs[0].keyframe_insert("default_value", frame=frame(s["start"]))

# character + camera animation, sampled every 4 frames
CAM = {"push_in": ((0, -7.0, 2.7), (0, -5.2, 2.2)),
       "pull_out": ((0, -5.0, 2.1), (0, -7.2, 2.9)),
       "pan_left": ((1.8, -6.0, 2.4), (-1.8, -6.0, 2.4)),
       "pan_right": ((-1.8, -6.0, 2.4), (1.8, -6.0, 2.4))}
for s in PLAN["scenes"]:
    f0, f1, act = frame(s["start"]), frame(s["end"]), s["action"]
    c0, c1 = CAM.get(s["camera"], CAM["push_in"])
    for f in range(f0, f1 + 1, 4):
        p = (f - f0) / max(f1 - f0, 1)
        t = (f - 1) / FPS
        speed = {"run": 3.2, "walk": 1.8, "walk_toward": 1.8,
                 "walk_in_left": 1.8, "walk_in_right": 1.8}.get(act, 0.0)
        bob = abs(math.sin(t * speed * math.pi)) * (0.16 if act == "run" else 0.08) if speed else 0.02 * math.sin(t * 2)
        x = {"walk_in_left": -2.2 + 2.2 * min(p * 1.6, 1),
             "walk_in_right": 2.2 - 2.2 * min(p * 1.6, 1)}.get(act, 0.25 * math.sin(t * 0.7))
        z = bob
        if act in ("jump", "surprise", "celebrate"):
            z += abs(math.sin(p * math.pi * (3 if act == "celebrate" else 2))) * 0.42
        pivot.location = (x, 0, z)
        pivot.rotation_euler = (math.radians(6 if act == "run" else 2),
                                math.radians(3 * math.sin(t * 2)),
                                math.radians(10 * math.sin(t * 0.9) if act != "celebrate" else 25 * math.sin(p * math.pi * 4)))
        key(pivot, "location", f); key(pivot, "rotation_euler", f)
        swing = math.sin(t * speed * math.pi) * (42 if act == "run" else 26) if speed else 6 * math.sin(t * 2)
        raise_arm = -150 if act in ("reach", "celebrate", "surprise") else 0
        arms["L"].rotation_euler = (math.radians(swing if not raise_arm else raise_arm + 12 * math.sin(t * 6)), 0, math.radians(-8))
        arms["R"].rotation_euler = (math.radians(-swing if not raise_arm else raise_arm - 12 * math.sin(t * 6)), 0, math.radians(8))
        legs["L"].rotation_euler = (math.radians(-swing), 0, 0)
        legs["R"].rotation_euler = (math.radians(swing), 0, 0)
        for o in (arms["L"], arms["R"], legs["L"], legs["R"]):
            key(o, "rotation_euler", f)
        e = p * p * (3 - 2 * p)
        camera.location = tuple(c0[i] + (c1[i] - c0[i]) * e for i in range(3))
        if s["effect"] == "shake":
            camera.location = (camera.location[0] + 0.05 * math.sin(t * 28),
                               camera.location[1], camera.location[2] + 0.04 * math.cos(t * 24))
        key(camera, "location", f)

# ---------- render settings: fast Eevee ----------
scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(scene, "eevee") else "BLENDER_EEVEE"
try:
    scene.eevee.taa_render_samples = 8
    scene.eevee.use_bloom = False
    scene.eevee.use_gtao = False
    scene.eevee.shadow_cube_size = "512"
except Exception as e:
    print("WARN eevee settings:", e)
scene.render.resolution_x, scene.render.resolution_y = 540, 960
scene.render.resolution_percentage = int(os.environ.get("ROCKY_RES_PCT", "100"))
scene.render.film_transparent = False
still = os.environ.get("ROCKY_STILL", "")
if still:
    scene.frame_set(int(still))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.abspath("rocky3d_still.png")
    bpy.ops.render.render(write_still=True)
else:
    try:
        scene.render.image_settings.media_type = "VIDEO"
    except Exception:
        pass
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = os.path.abspath("raw3d.mp4")
    bpy.ops.render.render(animation=True)
    if not os.path.exists("raw3d.mp4"):
        print("ERROR: raw3d.mp4 toiri hoyni")
        sys.exit(1)
print("DONE rocky3d render")
