"""Style test 3: canal cut into a Taihang cliff.

A wide, elevated canal shelf with a tunnel-less cliff backdrop, used to judge
rock / masonry / water / scale before building hero geometry.

Run:
  blender -b --factory-startup --python hongqiqu/blender/build_scene2_cliff.py
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


def build():
    H.reset_scene()
    scene = H.setup_render(str(H.RENDERS / "scene2_cliff_v01.png"), 1600, 900, 48)
    H.set_world_gradient(horizon=(0.52, 0.48, 0.40), zenith=(0.16, 0.23, 0.32), strength=0.85)

    rock = H.make_textured_rock_mat("CliffRock", "cliff_side", saturation=0.28, value=0.82, tint=(0.82, 0.80, 0.75), normal_strength=0.7, bump_strength=0.4)
    base_rock = H.make_rock_cracked_mat("BaseRock", (0.12, 0.12, 0.11), (0.27, 0.24, 0.20), scale=0.12, crack_scale=0.5, crack_width=0.009)
    masonry = H.make_masonry_mat("CanalMasonry", (0.16, 0.145, 0.12), (0.28, 0.255, 0.21), mortar=(0.07, 0.06, 0.05), scale=1.0)
    masonry_dark = H.make_masonry_mat("CanalMasonryDark", (0.12, 0.11, 0.095), (0.23, 0.21, 0.17), mortar=(0.055, 0.05, 0.04), scale=1.0)
    coping = H.make_noise_mat("Coping", (0.17, 0.15, 0.12), (0.30, 0.27, 0.22), scale=0.08, roughness=0.95, bump=0.3)
    water = H.make_water_mat("CanalWater")

    # One continuous cliff face: quiet at the canal level, much more broken
    # above it. No intermediate "roof" shelf that would become a fake ceiling.
    cliff = H.build_cliff_variable(
        "Cliff", -200, 180, 0, 160, 0.0, seed=3.0,
        amp_low=1.2, amp_high=18.0, nx=300, nz=40, transition=(42.0, 75.0),
    )
    cliff.data.materials.append(rock)

    # dark gorge below

    # retaining wall and shelf
    x0, x1 = -132, 82
    H.add_box("RetainingWall", (x1 - x0, 1.6, 7.0), ((x0 + x1) / 2, -11.4, 31.1), material=base_rock, bevel=0.12)
    H.add_box("CanalShelf", (x1 - x0 + 2, 13.7, 0.9), ((x0 + x1) / 2, -5.35, 35.05), material=masonry_dark, bevel=0.12)
    # canal floor / inner and outer walls
    H.add_box("InnerWall", (x1 - x0, 0.6, 4.3), ((x0 + x1) / 2, -1.3, 37.65), material=masonry, bevel=0.06)
    H.add_box("OuterWall", (x1 - x0, 1.2, 4.3), ((x0 + x1) / 2, -10.2, 37.65), material=masonry, bevel=0.06)
    H.add_box("CanalFloor", (x1 - x0, 8.0, 0.25), ((x0 + x1) / 2, -5.4, 35.625), material=masonry_dark, bevel=0.02)
    # water surface: 8 m wide, 3.6 m deep
    H.add_box("CanalWater", (x1 - x0, 8.0, 0.05), ((x0 + x1) / 2, -5.4, 39.10), material=water, bevel=0.0)
    # walkway on top of the outer wall and a low parapet
    H.add_box("Walkway", (x1 - x0, 1.6, 0.25), ((x0 + x1) / 2, -9.9, 39.925), material=coping, bevel=0.05)
    H.add_box("Parapet", (x1 - x0, 0.30, 0.55), ((x0 + x1) / 2, -10.65, 40.32), material=masonry, bevel=0.04)

    # workers / maintainers on the outer walkway, for scale
    H.build_person("Worker0", (10, -9.85, 40.05), facing=0.2, shirt=(0.12, 0.17, 0.22), trousers=(0.08, 0.08, 0.08), scale=1.0, bent_arm=False)
    H.build_person("Worker1", (21, -9.75, 40.05), facing=2.8, shirt=(0.19, 0.15, 0.11), trousers=(0.07, 0.07, 0.06), scale=0.97, bent_arm=True)
    H.build_person("Worker2", (-26, -9.8, 40.05), facing=0.1, shirt=(0.14, 0.15, 0.12), trousers=(0.08, 0.07, 0.07), scale=0.99, bent_arm=False)
    H.build_person("Worker3", (35.5, -9.8, 40.05), facing=0.3, shirt=(0.18, 0.14, 0.10), trousers=(0.07, 0.07, 0.07), scale=1.0, bent_arm=True)
    H.build_bucket("WorkBucket", (13.0, -9.55, 40.05), rotation_z=0.4, scale=0.9)

    # camera: looking along the canal from across the gorge
    cam = H.add_camera(
        "Camera_Cliff",
        location=(52, -6.0, 43.0),
        target=(-40, -3.0, 41.0),
        lens=35,
        dof={"focus_distance": 55.0, "fstop": 8.0},
    )
    H.add_sun("Sun_Cliff", (-260, -35, 95), (0, 0, 45), energy=5.4, color=(1.0, 0.78, 0.58), angle=2.0)
    H.add_area("Fill_Cliff", (90, -80, 80), (0, 0, 40), energy=1700, color=(0.55, 0.70, 1.0), size=100)


    bpy.ops.wm.save_as_mainfile(filepath=str(H.SCENES / "03-canal-cliff-v01.blend"))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", H.RENDERS / "scene2_cliff_v01.png")


if __name__ == "__main__":
    build()
