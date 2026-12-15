"""Slow push-in toward the Youth Tunnel portal.

Usage:
  blender -b hongqiqu/blender/scenes/05-youth-tunnel-v01.blend \
      --python hongqiqu/blender/make_portal_animation.py -- render
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


FRAMES_DIR = H.RENDERS / "portal_anim_frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
BLEND_PATH = H.SCENES / "06-youth-tunnel-pushin-v01.blend"
FPS = 24
FRAME_END = 96  # 4 seconds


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


def main():
    mode = sys.argv[-1] if sys.argv else "render"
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
    scene.render.filepath = str(FRAMES_DIR / "portal_anim_")
    scene.render.use_file_extension = True

    cam = bpy.data.objects.get("Camera_Cliff")
    if cam:
        start = Vector(cam.location)
        # camera target of the current camera setup
        target = Vector((-39.0, -4.4, 41.3))
        direction = (target - start).normalized()
        end = start + direction * 14.0
        cam.location = start
        cam.keyframe_insert("location", frame=1)
        cam.location = end
        cam.keyframe_insert("location", frame=FRAME_END)
        linearize(cam)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    if mode == "render":
        bpy.ops.render.render(animation=True)
        print("PORTAL FRAMES DONE", FRAMES_DIR)
    else:
        scene.frame_set(96)
        scene.render.resolution_x = 960
        scene.render.resolution_y = 540
        scene.eevee.taa_render_samples = 16
        scene.render.filepath = str(H.RENDERS / "portal_anim_preview.png")
        bpy.ops.render.render(write_still=True)
        print("PORTAL PREVIEW DONE", H.RENDERS / "portal_anim_preview.png")


if __name__ == "__main__":
    main()
