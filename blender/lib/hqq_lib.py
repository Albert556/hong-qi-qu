"""Small reusable helpers for the Hongqi Canal Blender style tests.

Everything is intentionally procedural: the point of the first pass is to
validate composition / light / scale before spending time on hero assets.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise


ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "blender" / "scenes"
RENDERS = ROOT / "blender" / "renders"
SCENES.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Scene / render / camera / light
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(filepath: str, x: int = 1600, y: int = 900, samples: int = 64):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.filepath = filepath
    scene.render.use_file_extension = False
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_shadows = True
    scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    return scene


def set_world(color=(0.25, 0.29, 0.34), strength=0.75):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("HQQ_World") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    return world


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera(name, location, target, lens=85.0, sensor=36.0, dof=None):
    cam_data = bpy.data.cameras.new(name + "_data")
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(location)
    look_at(cam, target)
    cam_data.lens = lens
    cam_data.sensor_width = sensor
    cam_data.clip_start = 0.1
    cam_data.clip_end = 30000.0
    if dof:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = dof.get("focus_object")
        cam_data.dof.focus_distance = dof.get("focus_distance", 10.0)
        cam_data.dof.aperture_fstop = dof.get("fstop", 4.0)
    bpy.context.scene.camera = cam
    return cam


def add_sun(name, location, target, energy=4.0, color=(1.0, 0.86, 0.72), angle=2.0):
    data = bpy.data.lights.new(name + "_data", "SUN")
    data.energy = energy
    data.color = color
    data.angle = math.radians(angle)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    look_at(obj, target)
    return obj


def add_area(name, location, target, energy=300.0, color=(0.7, 0.82, 1.0), size=8.0):
    data = bpy.data.lights.new(name + "_data", "AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    look_at(obj, target)
    return obj


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_mat(name, color, roughness=0.8, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_noise_mat(name, color_a, color_b, scale=2.0, roughness=0.9, bump=0.25, detail=4.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*color_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*color_b, 1.0)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if bump > 0:
        bump_node = nt.nodes.new("ShaderNodeBump")
        bump_node.inputs["Strength"].default_value = bump
        bump_node.inputs["Distance"].default_value = 0.3
        nt.links.new(tex.outputs["Fac"], bump_node.inputs["Height"])
        nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_rock_mat(name="Rock", color_a=(0.22, 0.20, 0.17), color_b=(0.40, 0.35, 0.28), scale=0.16):
    """Noise-driven rock colour; a subtle wave bump suggests horizontal strata."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 7.0
    tex.inputs["Roughness"].default_value = 0.62
    nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (*color_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (*color_b, 1.0)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    # rough micro-relief, no synthetic horizontal stripes
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 0.55
    noise2.inputs["Detail"].default_value = 5.0
    nt.links.new(coord.outputs["Object"], noise2.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 1.5
    nt.links.new(noise2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def make_earth_mat(name="Earth"):
    return make_noise_mat(
        name,
        (0.22, 0.16, 0.09),
        (0.48, 0.36, 0.21),
        scale=0.045,
        roughness=1.0,
        bump=0.45,
    )


def make_stone_mat(name="Stone"):
    return make_noise_mat(
        name,
        (0.19, 0.17, 0.14),
        (0.43, 0.38, 0.30),
        scale=0.14,
        roughness=0.95,
        bump=0.35,
    )


def make_roof_mat(name="SlateRoof"):
    return make_noise_mat(
        name,
        (0.08, 0.08, 0.075),
        (0.22, 0.21, 0.19),
        scale=0.3,
        roughness=0.95,
        bump=0.25,
    )


def make_wood_mat(name="Wood", dark=False):
    if dark:
        return make_noise_mat(name, (0.06, 0.035, 0.02), (0.16, 0.09, 0.04), scale=0.25, bump=0.25)
    return make_noise_mat(name, (0.12, 0.075, 0.04), (0.30, 0.18, 0.09), scale=0.22, bump=0.25)


# ---------------------------------------------------------------------------
# Primitive helpers
# ---------------------------------------------------------------------------

def add_box(name, dims, location, rotation=(0, 0, 0), material=None, bevel=0.05, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    if bevel and bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    if parent:
        obj.parent = parent
    return obj


def add_cylinder(name, radius, depth, location, rotation=(0, 0, 0), material=None, vertices=12, parent=None, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def add_sphere(name, radius, location, material=None, parent=None, segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=radius, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def add_cone(name, radius1, radius2, depth, location, rotation=(0, 0, 0), material=None,
             vertices=12, parent=None, smooth=True):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius1, radius2=radius2, depth=depth,
        location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def empty(name, location=(0, 0, 0), rotation=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


# ---------------------------------------------------------------------------
# Simple village assets
# ---------------------------------------------------------------------------

def build_bucket(name, location, rotation_z=0.0, scale=1.0):
    root = empty(name, location, (0, 0, rotation_z))
    wood = make_wood_mat("BucketWood")
    dark = make_mat("BucketInside", (0.015, 0.012, 0.008), 1.0)
    add_cylinder(name + "_body", 0.20, 0.34, (0, 0, 0.17), material=wood, vertices=12, parent=root)
    add_cylinder(name + "_water", 0.165, 0.02, (0, 0, 0.345), material=dark, vertices=12, parent=root)
    # two short handle posts / rope hint
    add_box(name + "_handle", (0.44, 0.035, 0.035), (0, 0, 0.38), material=wood, bevel=0.01, parent=root)
    root.scale = (scale, scale, scale)
    return root


def build_person(name, location, facing=0.0, shirt=(0.15, 0.20, 0.28), trousers=(0.10, 0.10, 0.11),
                 scale=1.0, hat=True, cap_color=(0.06, 0.06, 0.06), bent_arm=False):
    root = empty(name, location, (0, 0, facing))
    skin = make_mat(name + "_skin", (0.46, 0.30, 0.20), 0.9)
    cloth = make_mat(name + "_shirt", shirt, 0.95)
    pants = make_mat(name + "_pants", trousers, 0.95)
    shoes = make_mat(name + "_shoes", (0.035, 0.03, 0.026), 0.9)
    cap = make_mat(name + "_cap", cap_color, 0.95)
    # legs and shoes
    for side in (-1, 1):
        add_cylinder(name + f"_leg{side}", 0.085, 0.78, (side * 0.10, 0, 0.39), material=pants, vertices=10, parent=root)
        add_box(name + f"_shoe{side}", (0.20, 0.34, 0.10), (side * 0.10, 0.06, 0.05), material=shoes, bevel=0.04, parent=root)
    # torso (a slightly tapered cylinder reads as a padded jacket)
    add_cone(name + "_torso", 0.22, 0.17, 0.66, (0, 0, 1.09), material=cloth, vertices=14, parent=root)
    # belt
    add_cylinder(name + "_belt", 0.205, 0.06, (0, 0, 0.79), material=pants, vertices=14, parent=root)
    # head and neck
    add_cylinder(name + "_neck", 0.065, 0.10, (0, 0, 1.46), material=skin, vertices=10, parent=root)
    add_sphere(name + "_head", 0.115, (0, 0, 1.56), material=skin, parent=root)
    add_sphere(name + "_nose", 0.028, (0, 0.112, 1.55), material=skin, parent=root, segments=8, rings=4)
    # arms
    arm_rot = (math.radians(28 if bent_arm else 5), 0, 0)
    for side in (-1, 1):
        add_cylinder(
            name + f"_arm{side}", 0.047, 0.56,
            (side * 0.24, 0.02 if bent_arm else 0, 1.15),
            rotation=arm_rot, material=cloth, vertices=8, parent=root,
        )
    if hat:
        # cloth cap / head-wrap silhouette (no conical hats)
        cap_obj = add_sphere(name + "_cap", 0.128, (0, 0, 1.66), material=cap, parent=root, segments=14, rings=7)
        cap_obj.scale = (1.12, 1.10, 0.58)
        add_cylinder(name + "_cap_band", 0.133, 0.055, (0, 0, 1.615), material=cap, vertices=14, parent=root)
    root.scale = (scale, scale, scale)
    return root



def build_gable_roof(name, width, depth, eave_z, rise=1.25, overhang=0.55, material=None, parent=None):
    half_w = width / 2 + overhang
    half_d = depth / 2 + overhang
    ridge = eave_z + rise
    verts = [
        (-half_w, -half_d, eave_z), (half_w, -half_d, eave_z), (half_w, 0, ridge), (-half_w, 0, ridge),
        (-half_w, half_d, eave_z), (half_w, half_d, eave_z), (half_w, 0, ridge), (-half_w, 0, ridge),
    ]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    solid = obj.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.24
    solid.offset = -1.0
    if parent:
        obj.parent = parent
    return obj


def build_gable_wall(name, width, depth, eave_z, rise, material, parent=None):
    half_w = width / 2
    half_d = depth / 2
    ridge = eave_z + rise
    verts = []
    faces = []
    for side in (-1, 1):
        x = side * half_w
        base = len(verts)
        verts.extend([(x, -half_d, eave_z), (x, half_d, eave_z), (x, 0, ridge)])
        faces.append((base, base + 1, base + 2))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def build_house(name, location, rotation_z=0.0, size=(6.2, 4.4, 3.2), stone=None, roof=None, seed=0):
    root = empty(name, location, (0, 0, rotation_z))
    stone = stone or make_stone_mat(name + "_stone")
    roof = roof or make_roof_mat(name + "_roof")
    dark = make_mat(name + "_dark", (0.015, 0.012, 0.01), 1.0)
    timber = make_wood_mat(name + "_timber", dark=True)
    w, d, h = size
    # body
    add_box(name + "_body", (w, d, h), (0, 0, h / 2), material=stone, bevel=0.06, parent=root)
    # pitched stone-slab roof
    rise = 1.15
    build_gable_roof(name + "_roof", w, d, h, rise=rise, material=roof, parent=root)
    build_gable_wall(name + "_gable", w, d, h, rise, stone, parent=root)
    add_cylinder(name + "_ridge", 0.11, w + 1.4, (0, 0, h + rise + 0.10), rotation=(0, math.pi / 2, 0), material=roof, vertices=8, parent=root)
    # door
    add_box(name + "_door", (1.0, 0.08, 2.05), (0, -d / 2 - 0.045, 1.02), material=timber, bevel=0.02, parent=root)
    add_box(name + "_lintel", (1.25, 0.14, 0.12), (0, -d / 2 - 0.07, 2.13), material=stone, bevel=0.02, parent=root)
    # windows
    for side in (-1, 1):
        add_box(name + f"_win{side}", (0.72, 0.06, 0.70), (side * 1.75, -d / 2 - 0.045, 1.75), material=dark, bevel=0.02, parent=root)
        add_box(name + f"_win_frame_top{side}", (0.84, 0.12, 0.10), (side * 1.75, -d / 2 - 0.07, 2.14), material=stone, bevel=0.02, parent=root)
    # a tiny chimney / vent
    add_box(name + "_vent", (0.32, 0.32, 0.55), (w * 0.30, d * 0.25, h + 0.40), material=stone, bevel=0.03, parent=root)
    return root


def build_well(name, location, rotation_z=0.0, stone=None, wood=None):
    root = empty(name, location, (0, 0, rotation_z))
    stone = stone or make_stone_mat(name + "_stone")
    wood = wood or make_wood_mat(name + "_wood")
    dark = make_mat(name + "_water", (0.012, 0.03, 0.035), 0.15)
    # ring of stone blocks
    n = 16
    radius = 1.05
    for i in range(n):
        a = i * math.tau / n
        x, y = radius * math.cos(a), radius * math.sin(a)
        block = add_box(name + f"_ring{i}", (0.46, 0.34, 0.82), (x, y, 0.41), material=stone, bevel=0.03, parent=root)
        block.rotation_euler[2] = a + math.pi / 2
    # dark water surface inside
    add_cylinder(name + "_water", 0.92, 0.03, (0, 0, 0.50), material=dark, vertices=24, parent=root)
    # posts and crossbeam
    for side in (-1, 1):
        add_cylinder(name + f"_post{side}", 0.075, 2.45, (side * 1.18, 0, 1.22), material=wood, vertices=10, parent=root)
    add_cylinder(name + "_crossbeam", 0.065, 2.9, (0, 0, 2.45), rotation=(0, math.pi / 2, 0), material=wood, vertices=10, parent=root)
    add_cylinder(name + "_rope", 0.018, 1.55, (0, 0.0, 1.65), material=make_mat(name + "_rope_mat", (0.20, 0.15, 0.08), 1.0), vertices=6, parent=root)
    return root


def add_bucket_to_well(name, root, location=(0, 0, 0.88)):
    b = build_bucket(name, location)
    b.parent = root
    return b


def build_tree(name, location, height=3.2, spread=1.2, material=None):
    root = empty(name, location)
    bark = material or make_wood_mat(name + "_bark", dark=True)
    # trunk
    add_cylinder(name + "_trunk", 0.11, height, (0, 0, height / 2), material=bark, vertices=8, parent=root)
    # a few angular branches
    for i, (dx, dy, ang) in enumerate([(0.65, 0.1, 28), (-0.6, 0.2, -32), (0.2, 0.55, 20), (-0.2, -0.5, 130)]):
        br = add_cylinder(
            name + f"_branch{i}", 0.035, spread,
            (dx * 0.55, dy * 0.55, height * 0.75 + 0.1 * i),
            material=bark, vertices=6, parent=root,
        )
        br.rotation_euler[1] = math.radians(ang)
        br.rotation_euler[0] = math.radians(15 if i % 2 else -18)
        # second order twig
        twig = add_cylinder(
            name + f"_twig{i}", 0.018, spread * 0.55,
            (dx * 0.95, dy * 0.95, height * 0.78 + 0.1 * i),
            material=bark, vertices=5, parent=root,
        )
        twig.rotation_euler[1] = math.radians(ang * 0.55)
        twig.rotation_euler[0] = math.radians(35 if i % 2 else -25)
    return root


# ---------------------------------------------------------------------------
# Terrain / cliff from a vertical strata grid
# ---------------------------------------------------------------------------

def build_cliff_layer(name, x0, x1, z0, z1, y_front, depth, seed=0, nx=90, nz=7, amp=2.2):
    """A rough vertical sheet plus top shelf, enough to read as a cliff."""
    verts = []
    faces = []
    # front grid
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * iz / nz
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * ix / nx
            n = noise.noise(Vector((x * 0.022, z * 0.05, seed * 2.3)))
            n2 = noise.noise(Vector((x * 0.07, z * 0.11, seed * 5.1)))
            y = y_front + amp * n + 0.35 * amp * n2
            verts.append((x, y, z))
    for iz in range(nz):
        for ix in range(nx):
            a = iz * (nx + 1) + ix
            b = a + 1
            c = a + nx + 1
            d = c + 1
            faces.append((a, b, d, c))
    # top shelf, going back (positive y) from the top front row
    top_start = len(verts)
    ny = 6
    for iy in range(ny + 1):
        t = iy / ny
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * ix / nx
            n = noise.noise(Vector((x * 0.022, z1 * 0.05, seed * 2.3)))
            n2 = noise.noise(Vector((x * 0.07, z1 * 0.11, seed * 5.1)))
            yf = y_front + amp * n + 0.35 * amp * n2
            y = yf + depth * t
            zz = z1 + 1.2 * t + 0.6 * t * noise.noise(Vector((x * 0.035, y * 0.025, seed * 1.4)))
            verts.append((x, y, zz))
    # connect top shelf
    top_front = 0
    for iy in range(ny):
        for ix in range(nx):
            a = top_start + iy * (nx + 1) + ix
            b = a + 1
            c = a + nx + 1
            d = c + 1
            faces.append((a, b, d, c))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            vx, vy, vz = verts[vi]
            uv_layer.data[li].uv = (vx / 16.0, vz / 16.0)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_cliff(name, x0, x1, y_front, z_layers, depth, material, seed=0, amp=26.0):
    """Stack several ledges to make a stepped cliff. z_layers = [(z0,z1), ...]."""
    layers = []
    for i, (z0, z1) in enumerate(z_layers):
        yf = y_front + i * 8.5
        obj = build_cliff_layer(
            f"{name}_layer{i}", x0, x1, z0, z1, yf, depth, seed=seed + i, amp=amp, nx=140, nz=9
        )
        obj.data.materials.append(material)
        layers.append(obj)
    return layers


def build_ground_plane(name, size=600, z=0.0, material=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    return obj



def build_grass_clump(name, location, material, scale=1.0, seed=0):
    rng = random.Random(seed)
    root = empty(name, location)
    for i in range(7):
        h = rng.uniform(0.22, 0.55) * scale
        obj = add_cylinder(
            name + f"_blade{i}", 0.012 * scale, h,
            (rng.uniform(-0.10, 0.10) * scale, rng.uniform(-0.10, 0.10) * scale, h / 2),
            rotation=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, 3.14)),
            material=material, vertices=4, parent=root, smooth=False,
        )
    return root


def add_rock(name, location, scale, material):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = (random.random() * 0.8, random.random() * 0.8, random.random() * 3.14)
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def add_village_smoke(name, location, material=None, height=12.0):
    """A simple translucent cone to suggest low smoke/haze (stylized)."""
    mat = material or make_mat(name + "_mat", (0.55, 0.52, 0.45), 1.0)
    bpy.ops.mesh.primitive_cone_add(
        vertices=16, radius1=0.4, radius2=3.0, depth=height, location=(location[0], location[1], location[2] + height / 2)
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj



def make_emission_mat(name, color, strength=3.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        nt.nodes.remove(node)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_text(name, body, location, size, material, font_path=None, rotation=None, align_x="CENTER"):
    curve = bpy.data.curves.new(name + "_data", "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = align_x
    curve.align_y = "CENTER"
    if font_path:
        curve.font = bpy.data.fonts.load(font_path)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if rotation:
        obj.rotation_euler = rotation
    obj.data.materials.append(material)
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    return obj


def make_masonry_mat(name, color1=(0.22, 0.21, 0.18), color2=(0.38, 0.35, 0.29),
                     mortar=(0.10, 0.09, 0.075), scale=1.0, mortar_size=0.035):
    """Rough stone blocks projected onto the XZ plane (object coordinates, metres)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.squash = 1.0
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Brick Width"].default_value = 1.2
    brick.inputs["Row Height"].default_value = 0.45
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Color1"].default_value = (*color1, 1.0)
    brick.inputs["Color2"].default_value = (*color2, 1.0)
    brick.inputs["Mortar"].default_value = (*mortar, 1.0)
    nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.6
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 0.25
    nt.links.new(brick.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(noise.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.4
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    return mat


def make_water_mat(name="Water", color=(0.012, 0.06, 0.07), roughness=0.06):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    try:
        bsdf.inputs["IOR"].default_value = 1.33
    except Exception:
        pass
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.7
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.5
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.15
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_cliff_variable(name, x0, x1, z0, z1, y_front, seed=0.0, amp_low=0.9, amp_high=16.0,
                         nx=240, nz=28, transition=(50.0, 95.0)):
    """One continuous vertical cliff face; noise grows above the canal zone."""
    verts = []
    faces = []
    lo, hi = transition
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * iz / nz
        t = min(max((z - lo) / (hi - lo), 0.0), 1.0)
        t = t * t * (3 - 2 * t)
        amp = amp_low + (amp_high - amp_low) * t
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * ix / nx
            n1 = noise.noise(Vector((x * 0.018, z * 0.026, seed * 2.1)))
            n2 = noise.noise(Vector((x * 0.055, z * 0.070, seed * 5.3)))
            # a little vertical ribbing so the cliff reads as rock faces, not cloth
            rib = math.sin(x * 0.11 + 1.7 * noise.noise(Vector((x * 0.006, z * 0.012, seed))))
            y = y_front + amp * (0.72 * n1 + 0.28 * n2) + 0.12 * amp * rib
            verts.append((x, y, z))
    for iz in range(nz):
        for ix in range(nx):
            a = iz * (nx + 1) + ix
            b = a + 1
            c = a + nx + 1
            d = c + 1
            faces.append((a, b, d, c))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # planar UVs in metres, tiled every 16 m (front face x/z)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            vx, vy, vz = verts[vi]
            uv_layer.data[li].uv = ((vx - x0) / 16.0, (vz - z0) / 16.0)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def set_world_gradient(horizon=(0.55, 0.52, 0.45), zenith=(0.18, 0.26, 0.36), strength=0.9):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("HQQ_WorldGradient") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.22
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return world


def build_ridge(name, y, x0, x1, base_z, height, material, seed=0.0, nx=140, freq=0.006):
    verts = []
    faces = []
    for ix in range(nx + 1):
        x = x0 + (x1 - x0) * ix / nx
        n = noise.noise(Vector((x * freq, y * 0.0001, seed)))
        n2 = noise.noise(Vector((x * freq * 2.7, 1.7, seed * 3.1)))
        z = base_z + height * (0.35 + 0.45 * n + 0.20 * n2)
        verts.append((x, y, base_z - 15))
        verts.append((x, y, z))
    for ix in range(nx):
        a = ix * 2
        faces.append((a, a + 2, a + 3, a + 1))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def make_rock_cracked_mat(name="CliffRock", color_a=(0.15, 0.14, 0.12), color_b=(0.32, 0.28, 0.23),
                          scale=0.12, crack_scale=0.22, crack_width=0.025):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 8.0
    tex.inputs["Roughness"].default_value = 0.65
    nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.27
    ramp.color_ramp.elements[0].color = (*color_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.73
    ramp.color_ramp.elements[1].color = (*color_b, 1.0)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    # fracture network
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    try:
        vor.voronoi_dimensions = "3D"
    except Exception:
        pass
    vor.inputs["Scale"].default_value = crack_scale
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(coord.outputs["Object"], vor.inputs["Vector"])
    crack = nt.nodes.new("ShaderNodeValToRGB")
    crack.color_ramp.elements[0].position = 0.0
    crack.color_ramp.elements[0].color = (1, 1, 1, 1)
    crack.color_ramp.elements[1].position = crack_width
    crack.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs["Distance"], crack.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
    mix.inputs["Color2"].default_value = (0.025, 0.022, 0.018, 1.0)
    nt.links.new(crack.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    # bump: combines large noise with the fracture network
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 0.55
    noise2.inputs["Detail"].default_value = 5.0
    nt.links.new(coord.outputs["Object"], noise2.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 1.2
    nt.links.new(noise2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def load_image(path, colorspace="sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_textured_rock_mat(name, tex_id="cliff_side", saturation=0.35, value=0.85,
                           tint=(0.85, 0.83, 0.78), normal_strength=0.65, bump_strength=0.35,
                           rough_mix=1.0):
    """Poly Haven CC0 rock texture set mapped by UV (front-face x/z tiling)."""
    tex_dir = ROOT / "reference" / "textures" / "polyhaven" / tex_id
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    uv = nt.nodes.new("ShaderNodeTexCoord")
    # diffuse
    img = load_image(tex_dir / "diffuse_2k.jpg", "sRGB")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = saturation
    hsv.inputs["Value"].default_value = value
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    tint_node = nt.nodes.new("ShaderNodeMixRGB")
    tint_node.blend_type = "MULTIPLY"
    tint_node.inputs["Fac"].default_value = 0.85
    nt.links.new(hsv.outputs["Color"], tint_node.inputs["Color1"])
    tint_node.inputs["Color2"].default_value = (*tint, 1.0)
    # AO multiply
    img_ao = load_image(tex_dir / "ao_2k.jpg", "Non-Color")
    ao = nt.nodes.new("ShaderNodeTexImage")
    ao.image = img_ao
    nt.links.new(uv.outputs["UV"], ao.inputs["Vector"])
    ao_mix = nt.nodes.new("ShaderNodeMixRGB")
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Fac"].default_value = 0.75
    nt.links.new(tint_node.outputs["Color"], ao_mix.inputs["Color1"])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs["Color2"])
    nt.links.new(ao_mix.outputs["Color"], bsdf.inputs["Base Color"])
    # roughness
    img_r = load_image(tex_dir / "rough_2k.jpg", "Non-Color")
    rough = nt.nodes.new("ShaderNodeTexImage")
    rough.image = img_r
    nt.links.new(uv.outputs["UV"], rough.inputs["Vector"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    # normal + displacement bump
    img_n = load_image(tex_dir / "normal_gl_2k.jpg", "Non-Color")
    normal_tex = nt.nodes.new("ShaderNodeTexImage")
    normal_tex.image = img_n
    nt.links.new(uv.outputs["UV"], normal_tex.inputs["Vector"])
    normal_map = nt.nodes.new("ShaderNodeNormalMap")
    normal_map.inputs["Strength"].default_value = normal_strength
    nt.links.new(normal_tex.outputs["Color"], normal_map.inputs["Color"])
    img_d = load_image(tex_dir / "displacement_2k.jpg", "Non-Color")
    disp = nt.nodes.new("ShaderNodeTexImage")
    disp.image = img_d
    nt.links.new(uv.outputs["UV"], disp.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 1.0
    nt.links.new(disp.outputs["Color"], bump.inputs["Height"])
    nt.links.new(normal_map.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
