"""Scene 2C: the canal reaches the Youth Tunnel (青年洞) portal.

A shorter canal run with a rock buttress across the gorge, a dark tunnel mouth,
a stone arch ring and the painted name above it. Run:
  blender -b --factory-startup --python hongqiqu/blender/build_scene2_portal.py
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


PORTAL_X = -40.0
CANAL_X0 = -40.0
CANAL_X1 = 82.0
ARCH_CENTER_Z = 39.6
ARCH_CENTER_Y = -5.6
ARCH_RADIUS = 4.0
FLOOR_Z = 35.6
SPRING_Z = 39.6


def add_dark_arch(name, x, material, segments=48):
    """Semicircular tunnel mouth with vertical jambs, in the world YZ plane."""
    verts = [
        (x, -9.6, FLOOR_Z),
        (x, -1.6, FLOOR_Z),
        (x, -1.6, SPRING_Z),
    ]
    # upper semicircle from right to left
    for i in range(1, segments):
        t = math.pi * i / segments
        verts.append((x, ARCH_CENTER_Y + ARCH_RADIUS * math.cos(t), SPRING_Z + ARCH_RADIUS * math.sin(t)))
    verts.append((x, -9.6, SPRING_Z))
    faces = [tuple(range(len(verts)))]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def add_top_relief(obj, z_low, z_high, amount=6.5, seed=0.0):
    """Make the top edge of a cliff sheet rise and fall like a rock spur."""
    mesh = obj.data
    for v in mesh.vertices:
        t = (v.co.z - z_low) / (z_high - z_low)
        if t <= 0.0:
            continue
        t = min(t, 1.0)
        n1 = noise.noise(Vector((v.co.x * 0.048, seed, 0.0)))
        n2 = noise.noise(Vector((v.co.x * 0.15, seed + 2.0, 4.0)))
        rise = amount * (0.65 * n1 + 0.35 * n2)
        v.co.z += (t ** 4) * rise + (t ** 2) * (0.25 * amount)


def build():
    H.reset_scene()
    scene = H.setup_render(str(H.RENDERS / "scene2_portal_v01.png"), 1600, 900, 48)
    H.set_world_gradient(horizon=(0.52, 0.48, 0.40), zenith=(0.16, 0.23, 0.32), strength=0.85)

    rock = H.make_textured_rock_mat(
        "CliffRock", "cliff_side", saturation=0.28, value=0.82,
        tint=(0.82, 0.80, 0.75), normal_strength=0.7, bump_strength=0.4,
    )
    base_rock = H.make_rock_cracked_mat(
        "BaseRock", (0.12, 0.12, 0.11), (0.27, 0.24, 0.20),
        scale=0.12, crack_scale=0.5, crack_width=0.009,
    )
    masonry = H.make_masonry_mat("CanalMasonry", (0.16, 0.145, 0.12), (0.28, 0.255, 0.21), mortar=(0.07, 0.06, 0.05), scale=1.0)
    masonry_dark = H.make_masonry_mat("CanalMasonryDark", (0.12, 0.11, 0.095), (0.23, 0.21, 0.17), mortar=(0.055, 0.05, 0.04), scale=1.0)
    coping = H.make_noise_mat("Coping", (0.17, 0.15, 0.12), (0.30, 0.27, 0.22), scale=0.08, roughness=0.95, bump=0.3)
    arch_stone = H.make_noise_mat("ArchStone", (0.27, 0.25, 0.21), (0.43, 0.39, 0.32), scale=0.45, roughness=0.9, bump=0.25)
    water = H.make_water_mat("CanalWater")
    tunnel_dark = H.make_mat("TunnelDark", (0.002, 0.002, 0.002), 1.0)

    # the main cliff (right side of the canal)
    cliff = H.build_cliff_variable(
        "Cliff", -200, 180, 0, 160, 0.0, seed=3.0,
        amp_low=1.2, amp_high=18.0, nx=300, nz=40, transition=(42.0, 75.0),
    )
    cliff.data.materials.append(rock)

    # rock buttress closing the gorge; it is the face the canal tunnels into.
    # Build in the standard XZ wall orientation, then rotate to face +X.
    buttress = H.build_cliff_variable(
        "PortalButtress", -60, 8, -15, 56, 0.0, seed=8.0,
        amp_low=0.12, amp_high=16.0, nx=240, nz=46, transition=(49.0, 85.0),
    )
    add_top_relief(buttress, -15.0, 56.0, amount=7.0, seed=2.7)
    buttress.rotation_euler[2] = math.pi / 2
    buttress.location.x = PORTAL_X
    buttress.data.materials.append(rock)

    # canal shelf and channel, ending at the tunnel portal
    x0, x1 = CANAL_X0, CANAL_X1
    H.add_box("RetainingWall", (x1 - x0, 1.6, 7.0), ((x0 + x1) / 2, -11.4, 31.1), material=base_rock, bevel=0.12)
    H.add_box("CanalShelf", (x1 - x0 + 2, 13.7, 0.9), ((x0 + x1) / 2, -5.35, 35.05), material=masonry_dark, bevel=0.12)
    H.add_box("InnerWall", (x1 - x0, 0.6, 4.3), ((x0 + x1) / 2, -1.3, 37.65), material=masonry, bevel=0.06)
    H.add_box("OuterWall", (x1 - x0, 1.2, 4.3), ((x0 + x1) / 2, -10.2, 37.65), material=masonry, bevel=0.06)
    H.add_box("CanalFloor", (x1 - x0, 8.0, 0.25), ((x0 + x1) / 2, -5.4, 35.625), material=masonry_dark, bevel=0.02)
    H.add_box("CanalWater", (x1 - x0, 8.0, 0.05), ((x0 + x1) / 2, -5.4, 39.10), material=water, bevel=0.0)
    H.add_box("Walkway", (x1 - x0, 1.6, 0.25), ((x0 + x1) / 2, -9.9, 39.925), material=coping, bevel=0.05)
    H.add_box("Parapet", (x1 - x0, 0.30, 0.55), ((x0 + x1) / 2, -10.65, 40.32), material=masonry, bevel=0.04)

    # dark tunnel mouth, just proud of the rock face
    add_dark_arch("TunnelMouth", PORTAL_X + 0.16, tunnel_dark)
    # stone arch ring made of individual voussoir blocks
    n_blocks = 15
    radius_mid = ARCH_RADIUS + 0.34
    radial_thickness = 0.64
    depth = 0.55
    for i in range(n_blocks):
        theta = math.pi * (i + 0.5) / n_blocks
        arc_len = (math.pi * radius_mid / n_blocks) * 0.86
        bx = PORTAL_X + 0.50
        by = ARCH_CENTER_Y + radius_mid * math.cos(theta)
        bz = ARCH_CENTER_Z + radius_mid * math.sin(theta)
        H.add_box(
            f"ArchBlock_{i:02d}",
            (depth, arc_len, radial_thickness),
            (bx, by, bz),
            rotation=(theta - math.pi / 2, 0, 0),
            material=arch_stone,
            bevel=0.035,
        )

    # painted tunnel name above the arch; faces the camera (+X)
    text_mat = H.make_emission_mat("PortalTextMat", (0.88, 0.84, 0.72), 0.9)
    H.add_text(
        "PortalName", "青年洞",
        location=(PORTAL_X + 0.55, ARCH_CENTER_Y, 47.6),
        size=2.2,
        material=text_mat,
        font_path="/System/Library/Fonts/Supplemental/Songti.ttc",
        rotation=(math.pi / 2, 0, math.pi / 2),
    )

    # maintainers and a bucket on the walkway, for scale
    H.build_person("Worker0", (10, -9.85, 40.05), facing=0.2, shirt=(0.12, 0.17, 0.22), trousers=(0.08, 0.08, 0.08), scale=1.0, bent_arm=False)
    H.build_person("Worker1", (21, -9.75, 40.05), facing=2.8, shirt=(0.19, 0.15, 0.11), trousers=(0.07, 0.07, 0.06), scale=0.97, bent_arm=True)
    H.build_person("Worker2", (-26, -9.8, 40.05), facing=0.1, shirt=(0.14, 0.15, 0.12), trousers=(0.08, 0.07, 0.07), scale=0.99, bent_arm=False)
    H.build_person("Worker3", (35.5, -9.8, 40.05), facing=0.3, shirt=(0.18, 0.14, 0.10), trousers=(0.07, 0.07, 0.07), scale=1.0, bent_arm=True)
    H.build_bucket("WorkBucket", (13.0, -9.55, 40.05), rotation_z=0.4, scale=0.9)

    # camera: look along the canal into the tunnel mouth
    H.add_camera(
        "Camera_Cliff",
        location=(52, -6.0, 43.0),
        target=(-39, -4.4, 41.3),
        lens=35,
        dof={"focus_distance": 55.0, "fstop": 8.0},
    )
    H.add_sun("Sun_Cliff", (160, -180, 120), (0, 0, 45), energy=5.0, color=(1.0, 0.79, 0.60), angle=2.2)
    H.add_area("Fill_Cliff", (90, -80, 80), (0, 0, 40), energy=1200, color=(0.55, 0.70, 1.0), size=100)

    bpy.ops.wm.save_as_mainfile(filepath=str(H.SCENES / "05-youth-tunnel-v01.blend"))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", H.RENDERS / "scene2_portal_v01.png")


if __name__ == "__main__":
    build()
