"""Style test 2: 3D relief map of the Red Flag Canal route.

Uses the local SRTM crop and the OSM-derived canal network.
Run:
  blender -b --factory-startup --python hongqiqu/blender/build_scene2_map.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import hqq_lib as H


ROUTE_BBOX = (113.55, 114.02, 35.93, 36.42)
SCALE_UNITS_PER_KM = 10.0  # 1 Blender unit = 100 m
VERTICAL_EXAG = 3.0


def load_dem():
    arr = np.load(H.ROOT / "reference" / "dem" / "hongqiqu_route_dem_30m.npy")
    meta = json.loads((H.ROOT / "reference" / "dem" / "hongqiqu_route_dem_30m.json").read_text())
    return arr, meta


def bilinear(arr, row, col):
    row = min(max(row, 0.0), arr.shape[0] - 1.001)
    col = min(max(col, 0.0), arr.shape[1] - 1.001)
    r0, c0 = int(row), int(col)
    fr, fc = row - r0, col - c0
    v = (
        arr[r0, c0] * (1 - fc) + arr[r0, c0 + 1] * fc
    ) * (1 - fr) + (
        arr[r0 + 1, c0] * (1 - fc) + arr[r0 + 1, c0 + 1] * fc
    ) * fr
    return float(v)


def build():
    H.reset_scene()
    scene = H.setup_render(str(H.RENDERS / "scene2_map_v01.png"), 1600, 900, 48)
    H.set_world((0.012, 0.016, 0.022), 0.5)

    arr, meta = load_dem()
    lon_min, lon_max, lat_min, lat_max = meta["bbox"]
    mean_lat = (lat_min + lat_max) / 2
    km_per_deg_lat = 111.32
    km_per_deg_lon = 111.32 * math.cos(math.radians(mean_lat))
    x_span = (lon_max - lon_min) * km_per_deg_lon * SCALE_UNITS_PER_KM
    y_span = (lat_max - lat_min) * km_per_deg_lat * SCALE_UNITS_PER_KM
    elev_min = float(arr.min())
    x_c = (lon_min + lon_max) / 2
    y_c = (lat_min + lat_max) / 2

    # downsample for the hero mesh
    ds = 4
    a = arr[::ds, ::ds]
    nrows, ncols = a.shape
    lats = np.linspace(lat_max, lat_min, nrows)
    lons = np.linspace(lon_min, lon_max, ncols)
    verts = []
    for ir, lat in enumerate(lats):
        y = (lat - y_c) * km_per_deg_lat * SCALE_UNITS_PER_KM
        for ic, lon in enumerate(lons):
            x = (lon - x_c) * km_per_deg_lon * SCALE_UNITS_PER_KM
            z = (a[ir, ic] - elev_min) / 100.0 * VERTICAL_EXAG
            verts.append((x, y, z))
    faces = []
    for ir in range(nrows - 1):
        for ic in range(ncols - 1):
            v0 = ir * ncols + ic
            faces.append((v0, v0 + 1, v0 + ncols + 1, v0 + ncols))
    mesh = bpy.data.meshes.new("ReliefMap_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("ReliefMap", mesh)
    scene.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True

    # clay/sand-table material, coloured by elevation
    mat = bpy.data.materials.new("ReliefClay")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Object"], sep.inputs["Vector"])
    mapping = nt.nodes.new("ShaderNodeMapRange")
    mapping.inputs["From Min"].default_value = 0.0
    mapping.inputs["From Max"].default_value = 55.0
    nt.links.new(sep.outputs["Z"], mapping.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = (0.055, 0.048, 0.040, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.62, 0.52, 0.38, 1.0)
    nt.links.new(mapping.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.05
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.25
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.82
    obj.data.materials.append(mat)

    # plinth and dark ground
    H.add_box("Plinth", (x_span + 14, y_span + 14, 3.6), (0, 0, -1.8), material=H.make_mat("Plinth", (0.018, 0.018, 0.018), 0.65), bevel=0.6)
    H.build_ground_plane("Floor", size=2000, z=-4.2, material=H.make_mat("Floor", (0.010, 0.010, 0.012), 0.9))

    # map sampling helpers
    nrows_full, ncols_full = arr.shape

    def geo_to_xy(lon, lat):
        x = (lon - x_c) * km_per_deg_lon * SCALE_UNITS_PER_KM
        y = (lat - y_c) * km_per_deg_lat * SCALE_UNITS_PER_KM
        return x, y

    def sample(lon, lat):
        col = (lon - lon_min) / (lon_max - lon_min) * (ncols_full - 1)
        row = (lat_max - lat) / (lat_max - lat_min) * (nrows_full - 1)
        return bilinear(arr, row, col)

    # canal network as glowing curves
    net = json.loads((H.ROOT / "data" / "canal_network.geojson").read_text())
    colors = {
        "总干渠": (0.02, 0.42, 1.0),
        "一干渠": (1.0, 0.33, 0.05),
        "二干渠": (0.0, 0.75, 0.62),
        "三干渠": (0.55, 0.25, 1.0),
    }
    widths = {"总干渠": 1.8, "一干渠": 1.25, "二干渠": 0.95, "三干渠": 0.95}
    for k, (branch, col) in enumerate(colors.items()):
        mat_line = H.make_emission_mat("CanalLine_" + branch, col, 4.2)
        curve = bpy.data.curves.new("Canal_" + branch, "CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 1
        curve.bevel_depth = widths.get(branch, 0.4)
        curve.bevel_resolution = 2
        for feat in net["features"]:
            if feat["properties"].get("branch") != branch:
                continue
            coords = feat["geometry"]["coordinates"]
            sp = curve.splines.new("POLY")
            sp.points.add(len(coords) - 1)
            for i, (lon, lat) in enumerate(coords):
                x, y = geo_to_xy(lon, lat)
                z = (sample(lon, lat) - elev_min) / 100.0 * VERTICAL_EXAG + 1.0
                sp.points[i].co = (x, y, z, 1.0)
        cobj = bpy.data.objects.new("Canal_" + branch, curve)
        scene.collection.objects.link(cobj)
        cobj.data.materials.append(mat_line)

    # markers for the ten major works (route order)
    markers = [
        ("1", 113.61860, 36.35929),
        ("2", 113.75993, 36.35641),
        ("3", 113.74380, 36.25580),
        ("4", 113.75580, 36.22390),
        ("5", 113.80910, 36.23170),
        ("6", 113.72750, 36.05210),
        ("7", 113.75004, 35.97674),
        ("8", 113.93410, 36.13440),
        ("9", 113.87330, 36.25610),
        ("10", 113.96610, 36.25710),
    ]
    # camera: a portrait map in a landscape frame, tilted from the south
    cam = H.add_camera(
        "Camera_Map",
        location=(0, -600, 680),
        target=(0, 0, 8),
        lens=32,
    )
    marker_mat = H.make_emission_mat("Marker", (1.0, 0.16, 0.05), 5.0)
    num_mat = H.make_emission_mat("WorkNumber", (1.0, 0.93, 0.78), 1.8)
    for name, lon, lat in markers:
        x, y = geo_to_xy(lon, lat)
        z = (sample(lon, lat) - elev_min) / 100.0 * VERTICAL_EXAG + 2.4
        H.add_sphere("WorkMarker_" + name, 2.4, (x, y, z + 1.4), material=marker_mat, segments=14, rings=7)
        H.add_cylinder("WorkPin_" + name, 0.22, 2.8, (x, y, z), material=marker_mat, vertices=8)
        H.add_text(
            "WorkNum_" + name, name, (x, y, z + 8.4), 17.0, num_mat,
            rotation=cam.rotation_euler, align_x="CENTER",
        )

    # warm key + cool fill
    H.add_sun("Sun_Map", (-500, -350, 650), (0, 0, 0), energy=4.2, color=(1.0, 0.80, 0.62), angle=2.5)
    H.add_area("Fill_Map", (350, -200, 520), (0, 0, 0), energy=2800, color=(0.50, 0.65, 1.0), size=350)

    # title, as a floating graphic element aligned to the camera
    # (kept off the terrain so the map remains readable)
    title_mat = H.make_emission_mat("TitleMat", (0.95, 0.88, 0.75), 1.7)
    title = H.add_text(
        "Title", "红旗渠", (-365, 205, 120), 52, title_mat,
        font_path="/System/Library/Fonts/Supplemental/Songti.ttc",
        align_x="LEFT",
    )
    title.rotation_euler = cam.rotation_euler
    sub_mat = H.make_emission_mat("SubTitleMat", (0.68, 0.72, 0.76), 1.0)
    sub1 = H.add_text(
        "SubTitle1", "总干渠 70.6 km", (-360, 150, 120), 17, sub_mat,
        align_x="LEFT",
    )
    sub1.rotation_euler = cam.rotation_euler
    sub2 = H.add_text(
        "SubTitle2", "纵坡 1/8000  ·  1960—1969", (-360, 125, 120), 15, sub_mat,
        align_x="LEFT",
    )
    sub2.rotation_euler = cam.rotation_euler

    bpy.ops.wm.save_as_mainfile(filepath=str(H.SCENES / "02-canal-map-v01.blend"))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", H.RENDERS / "scene2_map_v01.png")


if __name__ == "__main__":
    build()
