"""Style test 1: a pre-canal village well, long lens.

Run:
  blender -b --factory-startup --python hongqiqu/blender/build_scene1_well.py
"""

import os
import sys
import math
import random
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


def build():
    H.reset_scene()
    scene = H.setup_render(str(H.RENDERS / "scene1_well_v01.png"), 1600, 900, 64)
    H.set_world_gradient(horizon=(0.50, 0.45, 0.37), zenith=(0.16, 0.23, 0.32), strength=0.85)

    # shared materials
    earth = H.make_earth_mat("Earth")
    stone = H.make_stone_mat("Stone")
    rock = H.make_textured_rock_mat("Rock", "cliff_side", saturation=0.26, value=0.80, tint=(0.82, 0.80, 0.75), normal_strength=0.6, bump_strength=0.35)
    slate = H.make_roof_mat("Slate")
    wood = H.make_wood_mat("Wood")

    # ground
    H.build_ground_plane("Ground", size=700, z=0, material=earth)

    # stepped Taihang cliff
    H.build_cliff(
        "Cliff",
        x0=-260, x1=260, y_front=82.0,
        z_layers=[(0, 4), (4, 9), (9, 15), (15, 23), (23, 34), (34, 49), (49, 70), (70, 96)],
        depth=55, material=rock, seed=4,
    )

    # a talus / rubble apron at the cliff foot
    rng = random.Random(8)
    for i in range(28):
        x = rng.uniform(-150, 150)
        y = rng.uniform(70, 86)
        s = rng.uniform(1.5, 6.0)
        H.add_rock(f"TalusRock_{i}", (x, y, s * 0.35), (s, s * 0.75, s * 0.5), rock)

    # village houses, set back behind the well
    houses = [
        (-13.5, 22.0, 0.16, (7.0, 4.6, 3.25)),
        (-2.5, 28.0, -0.10, (6.2, 4.2, 3.1)),
        (9.0, 23.0, 0.24, (5.8, 4.2, 2.95)),
        (19.0, 27.0, -0.16, (6.0, 4.0, 2.85)),
        (-24.0, 30.0, 0.05, (5.4, 3.8, 2.7)),
        (25.5, 18.5, 0.10, (5.2, 3.8, 2.7)),
    ]
    for i, (x, y, rz, size) in enumerate(houses):
        H.build_house(f"House_{i}", (x, y, 0), rz, size, stone=stone, roof=slate)
        # a thin chimney/smoke hint
        H.add_cylinder(
            f"House_{i}_smoke", 0.16, 2.0, (x + size[0] * 0.3, y + size[1] * 0.25, size[2] + 1.2),
            material=H.make_mat(f"Smoke_{i}", (0.42, 0.38, 0.32), 1.0), vertices=8,
        )

    # low stone walls framing the lane, with a gap for the queue
    for x0, x1 in [(-20, -6.5), (5.5, 24)]:
        W = x1 - x0
        for j in range(3):
            x = x0 + W * (j + 0.5) / 3
            H.add_box(f"Wall_{x0}_{j}", (W / 3, 0.55, 1.15), (x, 14.2 + 0.08 * j, 0.575), material=stone, bevel=0.04)

    # dry trees
    H.build_tree("Tree_0", (-13.5, 15.0, 0), height=3.0, spread=1.4)
    H.build_tree("Tree_1", (14.5, 17.0, 0), height=2.7, spread=1.2)
    H.build_tree("Tree_2", (-22.0, 23.0, 0), height=3.5, spread=1.5)

    # the well, slightly left of center and closest to camera
    well = H.build_well("Well", (-2.8, -2.0, 0), rotation_z=0.15, stone=stone, wood=wood)
    H.build_bucket("WellBucket", (-2.55, -1.9, 0.86), rotation_z=0.3, scale=0.95)
    H.build_bucket("Bucket_queue0", (-1.95, 1.35, 0.0), rotation_z=0.5)
    H.build_bucket("Bucket_queue1", (-0.35, 4.95, 0.0), rotation_z=1.0)
    H.build_bucket("Bucket_queue2", (0.75, 7.85, 0.0), rotation_z=0.2)

    # the queue: muted, slightly varied clothing; facing the well
    people = [
        ("P1", (-1.45, 0.30), 2.9, (0.11, 0.14, 0.19), (0.09, 0.085, 0.08), 1.02, False),
        ("P2", (-0.90, 1.90), 3.05, (0.19, 0.16, 0.12), (0.10, 0.10, 0.09), 0.98, True),
        ("P3", (-0.30, 3.50), 2.95, (0.13, 0.16, 0.13), (0.08, 0.08, 0.08), 1.00, False),
        ("P4", (0.25, 5.20), 3.10, (0.16, 0.13, 0.11), (0.09, 0.08, 0.075), 1.04, False),
        ("P5", (0.75, 6.90), 2.95, (0.10, 0.12, 0.16), (0.10, 0.10, 0.09), 0.96, True),
        ("P6", (1.35, 8.70), 3.0, (0.17, 0.15, 0.12), (0.085, 0.08, 0.08), 0.97, False),
    ]
    for name, (x, y), facing, shirt, trousers, scale, bend in people:
        H.build_person(
            name, (x, y, 0), facing=facing, shirt=shirt, trousers=trousers,
            scale=scale, bent_arm=bend,
        )

    # a seated / leaning figure by the wall
    H.build_person(
        "P7", (6.0, 12.0, 0), facing=4.2, shirt=(0.15, 0.13, 0.11),
        trousers=(0.08, 0.08, 0.08), scale=0.95, bent_arm=False,
    )

    # dry foreground: stones, grass clumps, a dirt path
    dry_grass = H.make_mat("DryGrass", (0.34, 0.27, 0.14), 1.0)
    rng = random.Random(11)
    for i in range(10):
        x = rng.uniform(-10, 10)
        y = rng.uniform(-13, 2)
        H.build_grass_clump(f"Grass_{i}", (x, y, 0), dry_grass, scale=rng.uniform(0.8, 1.4), seed=i)
    for i in range(18):
        x = rng.uniform(-15, 15)
        y = rng.uniform(-10, 10)
        s = rng.uniform(0.10, 0.35)
        H.add_rock(f"Pebble_{i}", (x, y, s * 0.3), (s, s * 0.7, s * 0.5), rock)

    # flat worn lane (no raised edge, so no hard shadow line)
    lane_mat = H.make_noise_mat("Lane", (0.22, 0.16, 0.10), (0.43, 0.31, 0.19), scale=0.03, roughness=1.0, bump=0.08)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-2.2, -8.0, 0.006), rotation=(0, 0, math.radians(-5)))
    lane = bpy.context.active_object
    lane.name = "Lane"
    lane.scale = (4.4, 30.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    lane.data.materials.append(lane_mat)
    # camera: 85mm, low and long
    H.add_camera(
        "Camera_Well",
        location=(6.8, -24.5, 1.45),
        target=(-2.0, 5.0, 1.35),
        lens=85,
        dof={"focus_distance": 23.0, "fstop": 4.0},
    )
    # late-afternoon hard light from camera-left, with a weak cool fill
    H.add_sun("Sun", (-85, -55, 75), (0, 10, 0), energy=5.2, color=(1.0, 0.80, 0.60), angle=1.8)
    H.add_area("Fill", (40, -30, 45), (0, 8, 2), energy=160, color=(0.62, 0.75, 1.0), size=35)

    # save + render
    bpy.ops.wm.save_as_mainfile(filepath=str(H.SCENES / "01-pre-canal-well-v01.blend"))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", H.RENDERS / "scene1_well_v01.png")


if __name__ == "__main__":
    build()
