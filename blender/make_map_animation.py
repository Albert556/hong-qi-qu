"""Turn the static 3D map into a short route-drawing shot.

Usage:
  blender -b hongqiqu/blender/scenes/02-canal-map-v01.blend --python hongqiqu/blender/make_map_animation.py -- preview
  blender -b hongqiqu/blender/scenes/02-canal-map-v01.blend --python hongqiqu/blender/make_map_animation.py -- render
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


ARK_PATH = H.SCENES / "04-map-route-animation-v01.blend"
PREVIEW_DIR = H.RENDERS / "map_anim_preview"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
FRAMES_DIR = H.RENDERS / "map_anim_frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
FPS = 24
FRAME_END = 120  # 5 seconds


def linearize(obj):
    animation = obj.animation_data
    if not animation or not animation.action:
        return
    action = animation.action
    fcurves = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    fcurves.extend(bag.fcurves)
    except Exception:
        fcurves = list(getattr(action, "fcurves", []))
    for fcu in fcurves:
        for k in fcu.keyframe_points:
            k.interpolation = "LINEAR"
        fcu.update()


def sec_frames(seconds):
    return max(1, int(round(seconds * FPS)))


def set_curve_growth(curve_obj, start_sec, end_sec):
    c = curve_obj.data
    f0, f1 = sec_frames(start_sec), sec_frames(end_sec)
    c.bevel_factor_end = 0.0
    c.keyframe_insert("bevel_factor_end", frame=1)
    c.bevel_factor_end = 0.0
    c.keyframe_insert("bevel_factor_end", frame=f0 - 1)
    c.bevel_factor_end = 1.0
    c.keyframe_insert("bevel_factor_end", frame=f1)
    linearize(curve_obj)


def set_marker_visibility(frame_reveal, names):
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        # hide from the start, pop in over 4 frames
        obj.scale = (0.0, 0.0, 0.0)
        obj.keyframe_insert("scale", frame=1)
        obj.keyframe_insert("scale", frame=max(2, frame_reveal - 4))
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=frame_reveal)
        # make sure it does not disappear later
        obj.keyframe_insert("scale", frame=FRAME_END)
        linearize(obj)


def main():
    mode = sys.argv[-1] if sys.argv else "preview"
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = FRAME_END
    scene.render.fps = FPS
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = str(FRAMES_DIR / "map_anim_")
    scene.render.use_file_extension = True

    # curve growth: main canal first, then the three branches
    for name, a, b in [
        ("Canal_总干渠", 0.15, 2.25),
        ("Canal_一干渠", 2.0, 3.35),
        ("Canal_二干渠", 2.55, 3.85),
        ("Canal_三干渠", 2.95, 4.25),
    ]:
        obj = bpy.data.objects.get(name)
        if obj:
            set_curve_growth(obj, a, b)

    # ten markers in route order; reveal roughly when the water reaches them
    marker_frames = {
        1: sec_frames(0.45),
        2: sec_frames(1.05),
        3: sec_frames(1.65),
        4: sec_frames(1.95),
        5: sec_frames(2.25),
        6: sec_frames(2.85),
        7: sec_frames(3.35),
        8: sec_frames(3.55),
        9: sec_frames(3.80),
        10: sec_frames(4.05),
    }
    for n, fr in marker_frames.items():
        set_marker_visibility(fr, [f"WorkMarker_{n}", f"WorkPin_{n}", f"WorkNum_{n}"])

    # slow push-in along the camera's local view axis (keeps text facing camera)
    cam = bpy.data.objects.get("Camera_Map")
    if cam:
        start = Vector(cam.location)
        direction = (Vector((0, 0, 8)) - start).normalized()
        end = start + direction * 52.0
        cam.location = start
        cam.keyframe_insert("location", frame=1)
        cam.location = end
        cam.keyframe_insert("location", frame=FRAME_END)
        linearize(cam)

    bpy.ops.wm.save_as_mainfile(filepath=str(ARK_PATH))

    if mode == "preview":
        # five representative frames for quick review
        for frame in [1, 20, 50, 80, 110]:
            scene.frame_set(frame)
            scene.render.resolution_x = 960
            scene.render.resolution_y = 540
            scene.eevee.taa_render_samples = 20
            scene.render.image_settings.file_format = "PNG"
            scene.render.filepath = str(PREVIEW_DIR / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE", PREVIEW_DIR)
    else:
        # full frame sequence; encode to MP4 with the external ffmpeg helper
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.eevee.taa_render_samples = 24
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.color_depth = "8"
        scene.render.filepath = str(FRAMES_DIR / "map_anim_")
        scene.render.use_file_extension = True
        bpy.ops.render.render(animation=True)
        print("FRAMES DONE", FRAMES_DIR)


if __name__ == "__main__":
    main()
