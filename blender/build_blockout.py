"""
Mmutla le Tau — isolated Blender render blockout.

Blender 4.2 LTS+.
Creates a lightweight, procedural proxy scene for layout and performance tests.
This is proxy geometry for technical layout and render testing, not final character art.
Run:
  blender --background --python build_blockout.py -- --output-dir ./proof
  blender --background --python build_blockout.py -- --output-dir ./proof --render
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector


FPS = 24
FRAME_START = 1
FRAME_END = 144  # six seconds
RENDER_X = 1280
RENDER_Y = 720


def cli_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="proof")
    parser.add_argument("--render", action="store_true")
    return parser.parse_args(argv)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def material(name, color, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def uv_sphere(name, location, scale, mat, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def cube(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def cylinder_between(name, start, end, radius, mat, vertices=12):
    start_v = Vector(start)
    end_v = Vector(end)
    delta = end_v - start_v
    midpoint = (start_v + end_v) / 2
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=delta.length, location=midpoint
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def articulated_limb(name, points, radii, mat, paw_scale=None):
    """Build a readable proxy limb from tapered-enough segments and soft joints."""
    joints = []
    for index in range(len(points) - 1):
        cylinder_between(
            f"{name}_Segment_{index+1:02d}",
            points[index], points[index + 1],
            radii[min(index, len(radii) - 1)], mat, vertices=16
        )
    for index, point in enumerate(points[1:-1], start=1):
        joints.append(uv_sphere(
            f"{name}_Joint_{index:02d}", point,
            (radii[min(index, len(radii)-1)] * 1.35,) * 3, mat
        ))
    if paw_scale:
        paw = uv_sphere(f"{name}_Paw", points[-1], paw_scale, mat)
        return paw
    return joints


def curve_line(name, points, bevel_depth, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 12
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def set_constant_interpolation(obj, data_path):
    action = obj.animation_data.action if obj.animation_data else None
    if not action:
        return
    for fcurve in action.fcurves:
        if fcurve.data_path == data_path:
            for key in fcurve.keyframe_points:
                key.interpolation = "CONSTANT"


def make_hare(origin, mats):
    x, y, z = origin
    body = uv_sphere("Mmutla_PROXY_Body", (x, y, z + 0.62), (0.42, 0.62, 0.58), mats["hare"])
    head = uv_sphere("Mmutla_PROXY_Head", (x, y - 0.05, z + 1.38), (0.48, 0.43, 0.47), mats["hare"])
    uv_sphere("Mmutla_Muzzle", (x, y - 0.43, z + 1.22), (0.30, 0.18, 0.20), mats["cream"])
    uv_sphere("Mmutla_Nose", (x, y - 0.60, z + 1.28), (0.075, 0.055, 0.055), mats["nose"])

    # Tall ears are separate controls so a proper rig can replace these proxies.
    ear_l = uv_sphere("Mmutla_Ear_L_PROXY", (x - 0.24, y + 0.01, z + 2.03), (0.13, 0.16, 0.62), mats["hare"])
    ear_r = uv_sphere("Mmutla_Ear_R_PROXY", (x + 0.24, y + 0.01, z + 2.04), (0.13, 0.16, 0.68), mats["hare"])
    ear_l.rotation_euler[1] = math.radians(-12)
    ear_r.rotation_euler[1] = math.radians(10)
    uv_sphere("Mmutla_EarInner_L", (x - 0.24, y - 0.145, z + 2.03), (0.065, 0.035, 0.43), mats["ear_inner"])
    uv_sphere("Mmutla_EarInner_R", (x + 0.24, y - 0.145, z + 2.04), (0.065, 0.035, 0.46), mats["ear_inner"])

    for side, dx in (("L", -0.19), ("R", 0.19)):
        uv_sphere(f"Mmutla_Eye_{side}", (x + dx, y - 0.425, z + 1.47), (0.075, 0.045, 0.095), mats["dark"])
        uv_sphere(f"Mmutla_EyeGlint_{side}", (x + dx - 0.018, y - 0.466, z + 1.50), (0.018, 0.012, 0.022), mats["white"])

    # Two mouth curves permit a simple, deterministic expression swap.
    neutral = curve_line(
        "Mmutla_Mouth_Neutral",
        [(x - 0.13, y - 0.592, z + 1.12), (x, y - 0.615, z + 1.12), (x + 0.13, y - 0.592, z + 1.12)],
        0.018, mats["dark"]
    )
    smile = curve_line(
        "Mmutla_Mouth_Smile",
        [(x - 0.15, y - 0.598, z + 1.12), (x, y - 0.625, z + 1.055), (x + 0.15, y - 0.598, z + 1.12)],
        0.022, mats["dark"]
    )
    neutral.hide_render = False
    smile.hide_render = True
    neutral.keyframe_insert(data_path="hide_render", frame=1)
    neutral.hide_render = True
    neutral.keyframe_insert(data_path="hide_render", frame=80)
    neutral.hide_render = True
    neutral.keyframe_insert(data_path="hide_render", frame=105)
    neutral.hide_render = False
    neutral.keyframe_insert(data_path="hide_render", frame=106)
    smile.hide_render = True
    smile.keyframe_insert(data_path="hide_render", frame=1)
    smile.hide_render = False
    smile.keyframe_insert(data_path="hide_render", frame=80)
    smile.hide_render = False
    smile.keyframe_insert(data_path="hide_render", frame=105)
    smile.hide_render = True
    smile.keyframe_insert(data_path="hide_render", frame=106)
    set_constant_interpolation(neutral, "hide_render")
    set_constant_interpolation(smile, "hide_render")

    # A small throat/neck proxy compresses and releases for the nervous swallow.
    throat = uv_sphere("Mmutla_Nervous_Swallow_Control",
        "Tau_Foreleg_L_Segment_01",
        "Tau_Hindleg_R_Paw",
        "Mmutla_Arm_L_Segment_01", (x, y - 0.32, z + 0.92), (0.19, 0.11, 0.18), mats["hare"])
    base_scale = (0.19, 0.11, 0.18)
    for frame, factor in ((88, (1.0, 1.0, 1.0)), (91, (0.96, 0.96, 0.78)), (94, (1.02, 1.0, 1.08)), (98, (1.0, 1.0, 1.0))):
        throat.scale = tuple(base * multiplier for base, multiplier in zip(base_scale, factor))
        throat.keyframe_insert(data_path="scale", frame=frame)
    throat["acting_note"] = "Subtle throat compression/release: one nervous swallow inside the one-beat smile hold."

    # Complete forelimbs: shoulders, elbows, wrists and visible paws.
    for side, sign in (("L", -1), ("R", 1)):
        articulated_limb(
            f"Mmutla_Arm_{side}",
            [(x + sign*0.31, y - 0.02, z + 0.91),
             (x + sign*0.48, y - 0.18, z + 0.66),
             (x + sign*0.40, y - 0.38, z + 0.40)],
            (0.095, 0.075), mats["hare"],
            paw_scale=(0.12, 0.15, 0.085)
        )

    # Hind feet and tail establish the rabbit silhouette.
    for side, dx in (("L", -0.25), ("R", 0.25)):
        uv_sphere(f"Mmutla_Foot_{side}", (x + dx, y - 0.30, z + 0.13), (0.17, 0.28, 0.12), mats["cream"])
    uv_sphere("Mmutla_Tail", (x, y + 0.54, z + 0.55), (0.18, 0.18, 0.18), mats["cream"])
    head["acting_note"] = "Expression proxy. Replace with approved facial rig after design review."
    body["character"] = "Mmutla — proxy only"
    return {"body": body, "head": head, "ears": (ear_l, ear_r), "throat": throat}


def make_lion(origin, mats):
    x, y, z = origin
    body = uv_sphere("Tau_PROXY_Body", (x, y, z + 0.82), (0.72, 1.0, 0.72), mats["lion"])
    mane = uv_sphere("Tau_PROXY_Mane", (x, y - 0.10, z + 1.72), (0.78, 0.63, 0.82), mats["mane"])
    head = uv_sphere("Tau_PROXY_Head", (x, y - 0.38, z + 1.78), (0.48, 0.42, 0.48), mats["lion"])
    uv_sphere("Tau_Muzzle", (x, y - 0.75, z + 1.60), (0.30, 0.20, 0.20), mats["cream"])
    uv_sphere("Tau_Nose", (x, y - 0.92, z + 1.68), (0.10, 0.07, 0.08), mats["dark"])
    for side, dx in (("L", -0.25), ("R", 0.25)):
        uv_sphere(f"Tau_Ear_{side}", (x + dx, y - 0.26, z + 2.12), (0.16, 0.15, 0.18), mats["lion"])
        uv_sphere(f"Tau_Eye_{side}", (x + dx * 0.62, y - 0.765, z + 1.88), (0.065, 0.04, 0.07), mats["dark"])
    # Four articulated limbs make Tau read as a complete, grounded lion.
    for side, sign in (("L", -1), ("R", 1)):
        articulated_limb(
            f"Tau_Foreleg_{side}",
            [(x + sign*0.48, y - 0.20, z + 1.08),
             (x + sign*0.55, y - 0.35, z + 0.63),
             (x + sign*0.52, y - 0.52, z + 0.24)],
            (0.19, 0.145), mats["lion"],
            paw_scale=(0.23, 0.25, 0.14)
        )
        articulated_limb(
            f"Tau_Hindleg_{side}",
            [(x + sign*0.48, y + 0.48, z + 0.91),
             (x + sign*0.60, y + 0.40, z + 0.49),
             (x + sign*0.55, y + 0.18, z + 0.22)],
            (0.22, 0.16), mats["lion"],
            paw_scale=(0.25, 0.27, 0.15)
        )

    tail = curve_line(
        "Tau_Tail_PROXY",
        [(x + 0.55, y + 0.45, z + 0.90), (x + 0.92, y + 0.65, z + 0.82), (x + 1.18, y + 0.70, z + 1.05)],
        0.055, mats["lion"]
    )
    uv_sphere("Tau_Tail_Tuft", (x + 1.20, y + 0.70, z + 1.07), (0.13, 0.13, 0.18), mats["dark"])
    body["character"] = "Tau — proxy only"
    head["acting_note"] = "Expression proxy. Replace with approved facial rig after design review."
    return {"body": body, "mane": mane, "head": head, "tail": tail}


def build_environment(mats):
    cube("Ground_Blockout", (0, 0, -0.18), (18, 16, 0.3), mats["ground"])
    # A simple gabled thatch roof replaces the flat tabletop silhouette.
    cube("Roof_Ridge_Beam", (1.25, 0.75, 3.34), (5.35, 0.18, 0.20), mats["wood"], 0.04)
    roof_near = cube("Roof_Thatch_Slope_Near", (1.25, -0.05, 3.08), (5.45, 1.85, 0.20), mats["thatch"], 0.07)
    roof_near.rotation_euler[0] = math.radians(18)
    roof_far = cube("Roof_Thatch_Slope_Far", (1.25, 1.55, 3.08), (5.45, 1.85, 0.20), mats["thatch"], 0.07)
    roof_far.rotation_euler[0] = math.radians(-18)
    for i in range(19):
        x = -1.30 + i * 0.28
        cylinder_between(
            f"Roof_Thatch_Rib_{i:02d}",
            (x, -0.88, 2.82), (x, 2.38, 2.82), 0.045, mats["wood"], 8
        )
    # Ladder leaning up to roof edge.
    cylinder_between("Ladder_Rail_L", (3.15, -0.95, 0.02), (2.75, -0.45, 2.62), 0.075, mats["wood"])
    cylinder_between("Ladder_Rail_R", (3.85, -0.95, 0.02), (3.45, -0.45, 2.62), 0.075, mats["wood"])
    for i in range(7):
        t = (i + 1) / 8
        z = 0.12 + t * 2.35
        y = -0.95 + t * 0.50
        x = 3.50 - t * 0.40
        cylinder_between(f"Ladder_Rung_{i+1}", (x - 0.35, y, z), (x + 0.35, y, z), 0.045, mats["wood"])

    # Pot, rim, firewood and flame proxy.
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.58, depth=0.72, location=(-1.20, -1.05, 0.48))
    pot = bpy.context.object
    pot.name = "Cooking_Pot_PROXY"
    pot.data.materials.append(mats["pot"])
    bevel = pot.modifiers.new("Rounded pot lip", "BEVEL")
    bevel.width = 0.07
    bevel.segments = 3
    bpy.ops.mesh.primitive_torus_add(major_radius=0.54, minor_radius=0.055, major_segments=32, minor_segments=8, location=(-1.20, -1.05, 0.86))
    bpy.context.object.name = "Pot_Rim_PROXY"
    bpy.context.object.data.materials.append(mats["pot"])
    for i in range(3):
        cylinder_between(
            f"Firewood_{i+1}",
            (-1.65 + i * 0.40, -1.35, 0.12),
            (-1.05 + i * 0.25, -0.75, 0.12),
            0.055, mats["wood"]
        )
    flame = uv_sphere("Fire_Glow_PROXY", (-1.20, -1.05, 0.20), (0.32, 0.28, 0.22), mats["flame"])
    flame["note"] = "Placeholder flame; replace with reviewed fire/smoke effects."
    # A visible timber at the roof edge provides a geometry continuity marker.
    cube("Tail_Anchor_Timber_PROXY", (2.42, 1.25, 3.84), (0.62, 0.16, 0.16), mats["wood"], 0.025)


def setup_camera_and_lighting(scene, mats):
    bpy.ops.object.camera_add(location=(6.8, -13.5, 6.3))
    camera = bpy.context.object
    camera.name = "Camera_Blockout"
    target = Vector((0.45, -0.05, 2.1))
    direction = target - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 48
    scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(-4.5, -6.0, 9.0))
    key = bpy.context.object
    key.name = "Key_Softbox"
    key.data.energy = 1500
    key.data.shape = "DISK"
    key.data.size = 7
    key.rotation_euler = (math.radians(25), 0, math.radians(-25))

    bpy.ops.object.light_add(type="AREA", location=(4.5, 3.5, 6.0))
    fill = bpy.context.object
    fill.name = "Warm_Rim"
    fill.data.energy = 900
    fill.data.color = (1.0, 0.72, 0.42)
    fill.data.size = 5
    fill.rotation_euler = (math.radians(20), 0, math.radians(150))

    world = bpy.data.worlds.new("Render_Test_World") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.27, 0.30, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45


def make_materials():
    return {
        "hare": material("MAT_Mmutla_Warm_Brown", (0.34, 0.18, 0.09)),
        "cream": material("MAT_Cream", (0.82, 0.68, 0.48)),
        "ear_inner": material("MAT_Ear_Inner", (0.52, 0.20, 0.18)),
        "nose": material("MAT_Nose", (0.16, 0.07, 0.06)),
        "dark": material("MAT_Dark_Details", (0.035, 0.025, 0.02), roughness=0.45),
        "white": material("MAT_Eye_Glint", (0.95, 0.90, 0.75), roughness=0.25),
        "lion": material("MAT_Tau_Golden", (0.67, 0.37, 0.10)),
        "mane": material("MAT_Tau_Mane", (0.32, 0.13, 0.045)),
        "ground": material("MAT_Savanna_Ground", (0.28, 0.22, 0.12)),
        "thatch": material("MAT_Thatch_Blockout", (0.48, 0.34, 0.16)),
        "wood": material("MAT_Wood", (0.22, 0.12, 0.055)),
        "pot": material("MAT_Cooking_Pot", (0.12, 0.13, 0.13), metallic=0.25),
        "flame": material("MAT_Fire_Placeholder", (0.95, 0.23, 0.025), roughness=0.35),
    }


def build_scene():
    reset_scene()
    mats = make_materials()
    build_environment(mats)
    # Mmutla stays at ground level; Tau is staged on the roof to test spatial continuity.
    hare = make_hare((-2.25, -0.65, 0.0), mats)
    lion = make_lion((1.20, 0.55, 3.05), mats)

    scene = bpy.context.scene
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.fps = FPS
    scene.render.resolution_x = RENDER_X
    scene.render.resolution_y = RENDER_Y
    scene.render.resolution_percentage = 60
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = "//proof/frame_"

    # Slow head/ear performance, then smile reveal and swallow. This is timing proof, not final acting.
    hare["performance_note"] = "Smile reveal at frame 80; hold through frame 105; swallow peaks at frame 91–94."
    hare["shot_note"] = "One-beat smile hold with visible nervous throat swallow."
    hare["body"].rotation_euler[2] = math.radians(-3)
    hare["body"].keyframe_insert(data_path="rotation_euler", frame=1)
    hare["body"].rotation_euler[2] = math.radians(0)
    hare["body"].keyframe_insert(data_path="rotation_euler", frame=80)
    hare["body"].rotation_euler[2] = math.radians(1.5)
    hare["body"].keyframe_insert(data_path="rotation_euler", frame=105)

    # Tiny ear twitch at the end of the smile beat.
    ear = hare["ears"][1]
    for frame, angle in ((80, 10), (92, 13), (98, 10), (105, 10)):
        ear.rotation_euler[1] = math.radians(angle)
        ear.keyframe_insert(data_path="rotation_euler", frame=frame)

    setup_camera_and_lighting(scene, mats)
    scene.frame_set(1)

    required_objects = (
        "Mmutla_PROXY_Body",
        "Tau_PROXY_Body",
        "Roof_Ridge_Beam",
        "Roof_Thatch_Slope_Near",
        "Roof_Thatch_Slope_Far",
        "Ladder_Rail_L",
        "Cooking_Pot_PROXY",
        "Mmutla_Nervous_Swallow_Control",
        "Camera_Blockout",
    )
    missing = [name for name in required_objects if bpy.data.objects.get(name) is None]
    if missing:
        raise RuntimeError("Blockout validation failed; missing objects: " + ", ".join(missing))
    if scene.frame_end != FRAME_END or scene.render.fps != FPS:
        raise RuntimeError("Blockout validation failed; unexpected frame rate or duration.")
    print("Blockout validation: PASS — required proxy objects and timeline are present.")
    return scene


def main():
    args = cli_args()
    output_dir = os.path.abspath(args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    scene = build_scene()
    blend_path = os.path.join(output_dir, "mmutla_le_tau_blockout.blend")
    scene.render.filepath = os.path.join(output_dir, "mmutla_le_tau_frame_")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender blockout: {blend_path}")
    print(f"Frames: {FRAME_START}-{FRAME_END} at {FPS} fps")
    print("NOTE: proxy geometry only; no final character design or animation approval implied.")

    if args.render:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
        scene.render.filepath = os.path.join(output_dir, "mmutla_le_tau_blockout.mp4")
        bpy.ops.render.render(animation=True)
        print(f"Rendered preview: {scene.render.filepath}")


if __name__ == "__main__":
    main()
