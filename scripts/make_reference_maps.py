#!/usr/bin/env python3
"""Build the local Red Flag Canal reference atlas.

Inputs
------
reference/dem/*.hgt                     SRTM 1 arc-second tiles (AWS terrain tiles)
reference/osm_main_ordered.json          ordered OSM canal centreline
reference/osm_places_region.json         OSM place points in / around Linzhou
reference/linzhou_boundary.geojson       OSM administrative boundary
data/key_sites.csv, data/communes_1960.csv, data/representative_sites.csv

Outputs
-------
reference/dem/hongqiqu_county_dem_30m.npy
reference/dem/hongqiqu_route_dem_30m.npy
reference/dem/hongqiqu_route_heightmap_16bit.png
reference/maps/01-before-terrain-villages.png
reference/maps/02-canal-route.png
reference/maps/03-beneficiary-communes.png
reference/maps/terrain-overview.jpg

Run with the bundled Python that has numpy:
  /Users/albert/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3 \
      hongqiqu/scripts/make_reference_maps.py
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference"
DEM = REF / "dem"
MAPS = REF / "maps"
MAPS.mkdir(parents=True, exist_ok=True)

TILES = ["N36E113", "N36E114", "N35E113", "N35E114"]
S = 2  # supersampling factor for vector overlays

FONT_MED = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_LIGHT = "/System/Library/Fonts/STHeiti Light.ttc"
FONT_SERIF = "/System/Library/Fonts/Supplemental/Songti.ttc"

INK = (26, 31, 39, 255)
MUTED = (74, 82, 92, 255)
PAPER = (252, 248, 239, 238)
RED = (176, 31, 29, 255)
GREEN = (36, 112, 74, 255)
GREY = (99, 111, 124, 255)
MAIN_BLUE = (11, 99, 165, 255)
FIRST_ORANGE = (194, 65, 12, 255)
SECOND_TEAL = (15, 118, 110, 255)
THIRD_PURPLE = (109, 40, 217, 255)


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(8, int(size)))


def load_mosaic() -> np.ndarray:
    """2 x 2 SRTM mosaic: lat 35..37, lon 113..115."""
    data = {}
    for name in TILES:
        a = np.fromfile(DEM / f"{name}.hgt", dtype=">i2").astype(np.float32).reshape(3601, 3601)
        data[name] = a
    north = np.hstack([data["N36E113"], data["N36E114"][:, 1:]])
    south = np.hstack([data["N35E113"], data["N35E114"][:, 1:]])
    return np.vstack([north, south[1:]])


MOSAIC = load_mosaic()


def crop_bbox(bbox: tuple[float, float, float, float]) -> tuple[np.ndarray, dict]:
    """bbox = (lon_min, lon_max, lat_min, lat_max); returns elevation and grid info."""
    lon_min, lon_max, lat_min, lat_max = bbox
    r0 = int(round((37 - lat_max) * 3600))
    r1 = int(round((37 - lat_min) * 3600))
    c0 = int(round((lon_min - 113) * 3600))
    c1 = int(round((lon_max - 113) * 3600))
    r0, r1 = max(0, r0), min(MOSAIC.shape[0] - 1, r1)
    c0, c1 = max(0, c0), min(MOSAIC.shape[1] - 1, c1)
    elev = MOSAIC[r0 : r1 + 1, c0 : c1 + 1].copy()
    info = {
        "bbox": [lon_min, lon_max, lat_min, lat_max],
        "row_start": r0,
        "col_start": c0,
        "shape": list(elev.shape),
        "actual_bbox": [
            113 + c0 / 3600,
            113 + c1 / 3600,
            37 - r1 / 3600,
            37 - r0 / 3600,
        ],
    }
    return elev, info


def hillshade(elev: np.ndarray, lat: float = 36.15) -> np.ndarray:
    dy = 30.87
    dx = 24.97 * math.cos(math.radians(lat))
    gy, gx = np.gradient(elev, dy, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az = math.radians(315)
    alt = math.radians(45)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip((shade + 1) / 2, 0, 1)


def color_relief(elev: np.ndarray, shade: np.ndarray) -> np.ndarray:
    # Natural hypsometric tint: lower valley greens, mid slopes ochre, upper rock grey.
    stops = np.array(
        [
            [0.00, 0.72, 0.78, 0.55],
            [0.22, 0.74, 0.71, 0.49],
            [0.42, 0.67, 0.55, 0.39],
            [0.62, 0.58, 0.45, 0.33],
            [0.82, 0.59, 0.55, 0.49],
            [1.00, 0.77, 0.72, 0.66],
        ]
    )
    v = np.clip((elev - 200) / 1400, 0, 1)
    col = np.stack([np.interp(v, stops[:, 0], stops[:, i]) for i in (1, 2, 3)], axis=-1)
    rgb = (col * (0.33 + 0.67 * shade[..., None]) * 255).clip(0, 255).astype(np.uint8)
    return rgb


def relief_for_bbox(bbox: tuple[float, float, float, float], height: int):
    elev, info = crop_bbox(bbox)
    shade = hillshade(elev)
    rgb = color_relief(elev, shade)
    lon_span = bbox[1] - bbox[0]
    lat_span = bbox[3] - bbox[2]
    mean_lat = (bbox[2] + bbox[3]) / 2
    aspect = lon_span * math.cos(math.radians(mean_lat)) / lat_span
    width = int(round(height * aspect))
    base = Image.fromarray(rgb).resize((width, height), Image.LANCZOS)
    return base, info


def point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def lighten_outside(base: Image.Image, boundary: list[tuple[float, float]], bbox, amount=0.32) -> Image.Image:
    width, height = base.size
    lon_min, lon_max, lat_min, lat_max = bbox
    mask = Image.new("L", base.size, 0)
    d = ImageDraw.Draw(mask)
    pts = [
        ((x - lon_min) / (lon_max - lon_min) * width, (lat_max - y) / (lat_max - lat_min) * height)
        for x, y in boundary
    ]
    d.polygon(pts, fill=255)
    white = Image.new("RGB", base.size, (255, 255, 255))
    light = Image.blend(base, white, amount)
    return Image.composite(base, light, mask)


def dashed_line(draw: ImageDraw.ImageDraw, pts, fill, width, dash=10, gap=8):
    """Draw a dashed polyline. Coordinates are already in work pixels."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        if dist <= 0:
            continue
        ux, uy = dx / dist, dy / dist
        t = 0.0
        while t < dist:
            a = t
            b = min(dist, t + dash)
            draw.line(
                [(x0 + ux * a, y0 + uy * a), (x0 + ux * b, y0 + uy * b)],
                fill=fill,
                width=width,
            )
            t += dash + gap


def chaikin(points: list[tuple[float, float]], iterations: int = 2) -> list[tuple[float, float]]:
    pts = list(points)
    for _ in range(iterations):
        if len(pts) < 2:
            return pts
        new = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            new.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            new.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        new.append(pts[-1])
        pts = new
    return pts


class Map:
    def __init__(self, base: Image.Image, bbox, accent=MAIN_BLUE):
        self.base = base.convert("RGB")
        self.W, self.H = base.size
        self.bbox = bbox
        self.work = (self.W * S, self.H * S)
        self.bg = self.base.resize(self.work, Image.LANCZOS).convert("RGBA")
        self.layer = Image.new("RGBA", self.work, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.layer)
        self.accent = accent

    def xy(self, lon: float, lat: float) -> tuple[float, float]:
        lo0, lo1, la0, la1 = self.bbox
        return (
            (lon - lo0) / (lo1 - lo0) * self.W * S,
            (la1 - lat) / (la1 - la0) * self.H * S,
        )

    def line(self, coords, fill, width, dashed=False):
        pts = [self.xy(lon, lat) for lon, lat in coords]
        if dashed:
            dashed_line(self.d, pts, fill, int(width * S))
        else:
            self.d.line(pts, fill=fill, width=int(width * S), joint="curve")

    def marker(self, lon, lat, color=RED, radius=6, number=None, label=None, offset=(12, -10), font_size=19, panel=True):
        x, y = self.xy(lon, lat)
        r = radius * S
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 250), outline=color, width=max(2, int(2.2 * S)))
        if number is not None:
            f = font(FONT_MED, font_size * S)
            bbox = self.d.textbbox((0, 0), str(number), font=f)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            self.d.text((x - tw / 2, y - th / 2 - bbox[1] * 0.8), str(number), font=f, fill=color)
        if label:
            self.label(x + offset[0] * S, y + offset[1] * S, label, font_size=font_size, bg=PAPER, panel=panel)

    def label(self, x, y, text, font_size=19, color=INK, bg=(255, 255, 255, 235), panel=True, anchor="lm", pad=5, outline=None):
        f = font(FONT_MED, font_size * S)
        bbox = self.d.multiline_textbbox((0, 0), text, font=f, spacing=2 * S)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if panel:
            p = pad * S
            if anchor[0] == "l":
                x0 = x
            elif anchor[0] == "m":
                x0 = x - tw / 2
            else:
                x0 = x - tw
            if anchor[1] == "m":
                y0 = y - th / 2 - p
            elif anchor[1] == "t":
                y0 = y
            else:
                y0 = y - th - 2 * p
            box = (x0 - p, y0, x0 + tw + p, y0 + th + 2 * p)
            self.d.rounded_rectangle(box, radius=4 * S, fill=bg, outline=outline, width=max(1, S) if outline else 0)
            self.d.multiline_text((x0, y0), text, font=f, fill=color, spacing=2 * S)
        else:
            self.d.multiline_text((x, y), text, font=f, fill=color, spacing=2 * S)

    def panel(self, box, fill=PAPER, radius=8, outline=(255, 255, 255, 110)):
        x0, y0, x1, y1 = box
        self.d.rounded_rectangle(
            (x0 * S, y0 * S, x1 * S, y1 * S),
            radius=radius * S,
            fill=fill,
            outline=outline,
            width=max(1, S),
        )

    def text_block(self, x, y, lines, font_size=19, color=INK, width=None, line_gap=1.45, title_color=None):
        f = font(FONT_MED, font_size * S)
        cy = y * S
        for i, line in enumerate(lines):
            is_head = isinstance(line, tuple)
            if is_head:
                line, col = line
            else:
                col = color if i != 0 or title_color is None else title_color
            self.d.multiline_text((x * S, cy), line, font=f, fill=col, spacing=2 * S)
            bb = self.d.multiline_textbbox((0, 0), line, font=f, spacing=2 * S)
            cy += (bb[3] - bb[1]) + font_size * S * (line_gap - 1)
        return cy

    def scale_bar(self, x, y, km=10, font_size=17):
        lo0, lo1, la0, la1 = self.bbox
        mean_lat = (la0 + la1) / 2
        km_per_lat = 111.32
        px = km / (km_per_lat * (la1 - la0)) * self.H * S
        self.panel((x - 12, y - 34, x + px + 34, y + 20), fill=(252, 248, 239, 225))
        # alternating 5-km blocks
        half = px / 2
        self.d.rectangle((x * S, y * S, (x + half) * S, (y + 7) * S), fill=INK)
        self.d.rectangle((x * S + half * S, y * S, (x + px) * S, (y + 7) * S), fill=(255, 255, 255, 255), outline=INK, width=max(1, S))
        self.d.rectangle((x * S, y * S, (x + px) * S, (y + 7) * S), outline=INK, width=max(1, S))
        f = font(FONT_MED, font_size * S)
        self.d.text((x * S, y * S - 27 * S), "0", font=f, fill=INK)
        self.d.text(((x + half) * S, y * S - 27 * S), str(km // 2), font=f, fill=INK)
        self.d.text(((x + px) * S - 14 * S, y * S - 27 * S), f"{km} km", font=f, fill=INK)

    def north_arrow(self, x, y, size=62):
        self.panel((x - 38, y - 44, x + 38, y + 76), fill=(252, 248, 239, 225))
        cx, cy = x * S, y * S
        h = size * S
        self.d.polygon([(cx, cy - h * 0.72), (cx - h * 0.22, cy + h * 0.28), (cx, cy + h * 0.1), (cx + h * 0.22, cy + h * 0.28)], fill=INK)
        self.d.text((cx - 10 * S, cy + h * 0.32), "N", font=font(FONT_MED, 21 * S), fill=INK)

    def boundary(self, boundary, width=2.0, dashed=True, fill=(60, 70, 82, 170)):
        coords = [self.xy(lon, lat) for lon, lat in boundary]
        if dashed:
            dashed_line(self.d, coords, fill, int(width * S), dash=14 * S, gap=9 * S)
        else:
            self.d.line(coords, fill=fill, width=int(width * S), joint="curve")

    def finish(self) -> Image.Image:
        out = Image.alpha_composite(self.bg, self.layer)
        out = out.convert("RGB").resize((self.W, self.H), Image.LANCZOS)
        return out


def add_header(m: Map, title: str, subtitle: str, tag: str | None = None):
    f_tag = font(FONT_MED, 18 * S)
    f_title = font(FONT_SERIF, 41 * S)
    f_sub = font(FONT_MED, 18 * S)
    y0 = 30
    if tag:
        m.d.rounded_rectangle((34 * S, (y0 - 4) * S, (34 + 18 * 7) * S, (y0 + 28) * S), radius=4 * S, fill=RED)
        m.d.text((48 * S, (y0 - 1) * S), tag, font=f_tag, fill=(255, 255, 255, 255))
        y0 += 38
    m.panel((22, y0 - 10, min(m.W - 22, 980), y0 + 118), fill=(252, 248, 239, 236))
    m.d.text((40 * S, (y0 - 2) * S), title, font=f_title, fill=INK)
    m.d.text((41 * S, (y0 + 58) * S), subtitle, font=f_sub, fill=MUTED)
    return y0 + 130


def add_footer(m: Map, lines: list[str], font_size=13):
    f = font(FONT_LIGHT, font_size * S)
    y = m.H - 20 - len(lines) * 17
    m.panel((16, y - 10, m.W - 16, m.H - 14), fill=(252, 248, 239, 225), radius=5)
    for i, line in enumerate(lines):
        m.d.text((26 * S, (y + i * 17) * S), line, font=f, fill=(68, 74, 82, 255))


def draw_village_dots(m: Map, places, boundary, town_centres=None, alpha=150, radius_village=2.2, radius_hamlet=1.4, radius_town=5.0, max_size=10):
    town_names = {p.get("name") or p.get("name_1960") for p in (town_centres or [])}
    for p in places:
        if not point_in_poly(p["lon"], p["lat"], boundary):
            continue
        x, y = m.xy(p["lon"], p["lat"])
        typ = p["place"]
        if p["name"] in town_names or typ in ("town", "city"):
            r = radius_town
            m.d.ellipse((x - r * S, y - r * S, x + r * S, y + r * S), fill=(255, 255, 255, 230), outline=(38, 48, 58, 255), width=max(1, int(1.5 * S)))
        elif typ == "village":
            r = radius_village
            m.d.ellipse((x - r * S, y - r * S, x + r * S, y + r * S), fill=(92, 64, 37, alpha))
        elif typ == "hamlet":
            r = radius_hamlet
            m.d.ellipse((x - r * S, y - r * S, x + r * S, y + r * S), fill=(108, 78, 48, int(alpha * 0.85)))
        else:
            continue


def map_before():
    bbox = (113.60, 114.10, 35.64, 36.42)
    base, info = relief_for_bbox(bbox, 2800)
    boundary_geo = read_json(REF / "linzhou_boundary.geojson")
    boundary = [(x, y) for x, y in boundary_geo["coordinates"][0]]
    base = lighten_outside(base, boundary, bbox, 0.30)
    m = Map(base, bbox)
    places = read_json(REF / "osm_places_region.json")
    communes = read_csv(ROOT / "data" / "communes_1960.csv")
    story = [p for p in read_csv(ROOT / "data" / "representative_sites.csv") if p["category"] in ("缺水村示例", "建筑参考")]
    add_header(
        m,
        "修渠前：太行山地形与聚落分布",
        "林县（今林州）· 1960年前后 · 地形为现代SRTM DEM，聚落点为现代OSM数据，仅作空间分布复原参考",
        "SCENE 01",
    )
    draw_village_dots(m, places, boundary, communes, alpha=150)

    # broad geographical labels
    m.label(*m.xy(113.66, 36.20), "太\n行\n山", font_size=32, color=(50, 52, 50, 235), panel=False, anchor="mm")
    m.label(*m.xy(113.86, 36.00), "林州盆地", font_size=30, color=(50, 52, 50, 210), panel=False, anchor="mm")
    m.label(*m.xy(113.985, 36.17), "东部丘陵", font_size=30, color=(50, 52, 50, 210), panel=False, anchor="mm")

    # 15 communes, labels carefully offset
    offsets = {
        "城关": (18, 16),
        "合涧": (-18, -22),
        "原康": (-18, 14),
        "小店": (18, 16),
        "茶店": (-18, 20),
        "临淇": (18, 18),
        "泽下": (18, 8),
        "东姚": (18, 8),
        "采桑": (18, -20),
        "横水": (18, -8),
        "河顺": (18, -10),
        "东岗": (18, -12),
        "任村": (20, -18),
        "石板岩": (-20, 22),
        "姚村": (-20, -20),
    }
    for c in communes:
        x, y = m.xy(float(c["lon"]), float(c["lat"]))
        m.d.ellipse((x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S), fill=(255, 255, 255, 245), outline=(40, 48, 58, 255), width=max(1, S))
        name = c["name_1960"] + ("（今林州市区）" if c["name_1960"] == "城关" else "")
        dx, dy = offsets.get(c["name_1960"], (16, -10))
        m.label(x + dx * S, y + dy * S, name, font_size=17, anchor="lm", pad=4)

    # documented water-scarce / reference villages
    for p in story:
        if p["category"] == "缺水村示例":
            if p["name"] in ("东姚", "茶店"):
                continue
            m.marker(float(p["lon"]), float(p["lat"]), color=RED, radius=4.2, label=None)
            label_offsets = {
                "桑耳庄": (-14, -24),
                "牛岭山": (16, -26),
                "马家山": (16, 18),
                "东姚": (16, 20),
                "茶店": (-16, 22),
            }
            dx, dy = label_offsets.get(p["name"], (12, 14))
            x, y = m.xy(float(p["lon"]), float(p["lat"]))
            m.label(x + dx * S, y + dy * S, p["name"], font_size=16, color=RED, bg=(255, 250, 245, 235), panel=True, anchor="lm", pad=3)
        elif p["category"] == "建筑参考":
            if p["name"] == "石板岩":
                continue
            x, y = m.xy(float(p["lon"]), float(p["lat"]))
            m.d.rectangle((x - 4 * S, y - 4 * S, x + 4 * S, y + 4 * S), fill=(255, 255, 255, 240), outline=(146, 64, 14, 255), width=max(2, S))
            dx, dy = (-14, 22) if p["name"] == "高家台" else (14, 20)
            if p["name"] == "石板岩":
                dx, dy = (14, -26)
            m.label(x + dx * S, y + dy * S, p["name"] + "（石板房参考）", font_size=15, color=(146, 64, 14, 255), bg=(255, 250, 245, 235), anchor="lm", pad=3)

    # region border
    m.boundary(boundary, width=2.0, dashed=True, fill=(48, 58, 70, 190))

    # title/data card
    card_w, card_h = 520, 205
    x0, y0 = 30, m.H - 330
    m.panel((x0, y0, x0 + card_w, y0 + card_h), fill=(252, 248, 239, 235))
    m.text_block(
        x0 + 18,
        y0 + 16,
        [
            ("林县·修渠前", RED),
            "山地、丘陵占全县面积 86%",
            "大小山头 7658 个 / 大型冲沟 7845 条",
            "550 个行政村，其中 305 个村人畜饮水困难",
            "耕地 90 多万亩，水浇地仅 1 万多亩",
            "森林覆盖率不足 10%（1957年有林地 5.54%）",
            "每年远道取水误工约 300 万个工",
        ],
        font_size=17,
        color=INK,
        title_color=RED,
    )
    # legend card
    lx, ly = m.W - 280, m.H - 250
    m.panel((lx, ly, m.W - 24, m.H - 80), fill=(252, 248, 239, 232))
    m.d.ellipse((lx + 16 * S, ly + 20 * S, lx + 26 * S, ly + 30 * S), fill=(92, 64, 37, 170))
    m.d.text(((lx + 36) * S, (ly + 14) * S), "现代OSM聚落点", font=font(FONT_MED, 15 * S), fill=INK)
    m.d.ellipse((lx + 16 * S, ly + 50 * S, lx + 28 * S, ly + 62 * S), fill=(255, 255, 255, 245), outline=(40, 48, 58, 255), width=S)
    m.d.text(((lx + 36) * S, (ly + 44) * S), "1960年公社驻地", font=font(FONT_MED, 15 * S), fill=INK)
    m.d.ellipse((lx + 16 * S, ly + 82 * S, lx + 26 * S, ly + 92 * S), fill=RED)
    m.d.text(((lx + 36) * S, (ly + 76) * S), "文献提到的缺水村/事例", font=font(FONT_MED, 15 * S), fill=INK)
    m.d.rectangle((lx + 16 * S, ly + 112 * S, lx + 26 * S, ly + 122 * S), fill=(255, 255, 255, 240), outline=(146, 64, 14, 255), width=max(2, S))
    m.d.text(((lx + 36) * S, (ly + 106) * S), "石板房民居参考", font=font(FONT_MED, 15 * S), fill=INK)
    m.north_arrow(m.W - 72, 112)
    m.scale_bar(m.W / 2 - 170, m.H - 100, 10)
    add_footer(
        m,
        [
            "地形：SRTM 1″ DEM（NASA/USGS，经 AWS elevation-tiles-prod/skadi 获取）。聚落：© OpenStreetMap contributors（ODbL）。",
            "行政边界：林州市（OSM relation 4433331）。数据仅为复原空间关系，不代表1960年逐村精确位置；历史数据据《林县志》《红旗渠志》等。",
        ],
        font_size=12,
    )
    out = m.finish()
    out.save(MAPS / "01-before-terrain-villages.png", optimize=True)
    print("wrote", MAPS / "01-before-terrain-villages.png", out.size)


def load_main_line():
    d = read_json(REF / "osm_main_ordered.json")
    coords = d["coords"]
    cum = d["cum_km"]
    # split near 分水岭
    target = (113.80187, 36.23851)
    idx = min(range(len(coords)), key=lambda i: (coords[i][0] - target[0]) ** 2 + (coords[i][1] - target[1]) ** 2)
    main = coords[: idx + 1]
    first = coords[idx:]
    return main, first, cum[idx]


def read_boundary():
    g = read_json(REF / "linzhou_boundary.geojson")
    return [(x, y) for x, y in g["coordinates"][0]]


def map_route():
    bbox = (113.55, 114.02, 35.93, 36.42)
    base, info = relief_for_bbox(bbox, 2800)
    m = Map(base, bbox)
    boundary = read_boundary()
    places = read_json(REF / "osm_places_region.json")
    key_sites = {r["name"]: r for r in read_csv(ROOT / "data" / "key_sites.csv")}
    branch_pts = read_csv(ROOT / "data" / "approx_branch_waypoints.csv")
    main, first, first_start_chainage = load_main_line()

    add_header(
        m,
        "红旗渠渠系：挂在太行山腰的“人工天河”",
        "总干渠 70.6 km，三条干渠 98.2 km，渠系总长 1525.6 km（含支、斗渠）· 地形：SRTM 30 m",
        "SCENE 02",
    )
    # low-contrast modern villages
    draw_village_dots(m, places, boundary, None, alpha=85, radius_village=1.8, radius_hamlet=1.1, radius_town=4.2)
    m.boundary(boundary, width=1.4, dashed=True, fill=(70, 78, 90, 140))

    # main canal
    m.line(main, MAIN_BLUE, 7.0)
    # first branch: OSM surveyed part, then dashed continuation
    m.line(first, FIRST_ORANGE, 5.6)
    end_first = first[-1]
    hongying = (113.75004, 35.97674)
    m.line([end_first, hongying], FIRST_ORANGE, 5.0, dashed=True)

    # second and third branches: waypoint sketches
    b2 = [(float(r["lon"]), float(r["lat"])) for r in branch_pts if r["branch"] == "二干渠"]
    b3 = [(float(r["lon"]), float(r["lat"])) for r in branch_pts if r["branch"] == "三干渠"]
    m.line(chaikin(b2, 2), SECOND_TEAL, 4.8, dashed=True)
    m.line(chaikin(b3, 2), THIRD_PURPLE, 4.8, dashed=True)

    # river / province context
    m.label(*m.xy(113.63, 36.39), "山西省平顺县", font_size=17, color=(62, 70, 80, 220), panel=False, anchor="mm")
    m.label(*m.xy(113.83, 36.36), "河南省林州市", font_size=17, color=(62, 70, 80, 220), panel=False, anchor="mm")
    m.label(*m.xy(113.67, 36.22), "太\n行\n山", font_size=30, color=(50, 52, 50, 235), panel=False, anchor="mm")
    m.label(*m.xy(113.94, 36.10), "林州盆地", font_size=27, color=(50, 52, 50, 210), panel=False, anchor="mm")
    m.label(*m.xy(113.66, 36.37), "浊漳河（水源）", font_size=17, color=(40, 90, 120, 235), panel=False, anchor="mm")

    # ten major works with numbered markers
    works = [
        (1, "渠首（侯壁断）", 113.61860, 36.35929, (14, -28)),
        (2, "青年洞", 113.75993, 36.35641, (16, -22)),
        (3, "空心坝", 113.74380, 36.25580, (-12, -26)),
        (4, "南谷洞·十孔渡槽", 113.75580, 36.22390, (18, 24)),
        (5, "分水岭分水闸", 113.80910, 36.23170, (20, -30)),
        (6, "桃园渡桥", 113.72750, 36.05210, (18, -22)),
        (7, "红英汇流", 113.75004, 35.97674, (18, -20)),
        (8, "夺丰渡槽", 113.93410, 36.13440, (18, -24)),
        (9, "曙光洞", 113.87330, 36.25610, (18, -26)),
        (10, "曙光渡槽", 113.96610, 36.25710, (18, 18)),
    ]
    for num, name, lon, lat, offset in works:
        m.marker(lon, lat, color=RED, radius=6.2, number=num, label=name, offset=offset, font_size=17)

    # branch endpoints and towns
    for label, lon, lat, offset in [
        ("二干渠终点·马店", 113.97210, 36.06670, (16, 16)),
        ("三干渠终点·东卢寨", 113.88632, 36.26535, (16, 20)),
        ("林州市（原林县城）", 113.81054, 36.06739, (-18, 22)),
        ("任村镇", 113.80634, 36.27604, (-18, -26)),
        ("合涧镇", 113.73701, 35.97043, (18, 18)),
        ("东岗镇", 113.92015, 36.25754, (16, 22)),
        ("横水镇", 113.91500, 36.05430, (16, 18)),
    ]:
        x, y = m.xy(lon, lat)
        m.d.ellipse((x - 4 * S, y - 4 * S, x + 4 * S, y + 4 * S), fill=(255, 255, 255, 240), outline=(50, 60, 72, 255), width=S)
        m.label(x + offset[0] * S, y + offset[1] * S, label, font_size=15, color=(55, 62, 72, 255), pad=3)

    # canal labels
    m.label(*m.xy(113.754, 36.306), "总干渠 70.6 km", font_size=18, color=MAIN_BLUE, bg=(248, 252, 255, 235), anchor="mm")
    m.label(*m.xy(113.752, 36.132), "一干渠 39.7 km", font_size=17, color=FIRST_ORANGE, bg=(255, 250, 245, 235), anchor="mm")
    m.label(*m.xy(113.900, 36.160), "二干渠 47.6 km（示意）", font_size=16, color=SECOND_TEAL, bg=(246, 253, 251, 235), anchor="mm")
    m.label(*m.xy(113.874, 36.285), "三干渠 10.9 km（示意）", font_size=16, color=THIRD_PURPLE, bg=(250, 247, 255, 235), anchor="mm")

    # title/data card (top right)
    card_w, card_h = 500, 270
    x0, y0 = m.W - card_w - 26, 238
    m.panel((x0, y0, x0 + card_w, y0 + card_h), fill=(252, 248, 239, 235))
    m.text_block(
        x0 + 18,
        y0 + 16,
        [
            ("总干渠", MAIN_BLUE),
            "70.6 km · 渠底宽 8 m · 墙高 4.3 m",
            "纵坡 1/8000 · 设计流量 20 m³/s · 加大 23 m³/s",
            "渠首至分水岭落差约 9-15 m",
            "三条干渠：39.7 / 47.6 / 10.9 km",
            "削平 1250 座山头 · 211 个隧洞 · 152 座渡槽",
            "修建各类建筑物 12408 座 · 挖砌土石 2225 万 m³",
        ],
        font_size=15,
        color=INK,
        title_color=MAIN_BLUE,
    )

    # legend / note bottom left
    lx, ly = 30, m.H - 280
    m.panel((lx, ly, lx + 505, m.H - 80), fill=(252, 248, 239, 235))
    m.d.line([((lx + 18) * S, (ly + 26) * S), ((lx + 70) * S, (ly + 26) * S)], fill=MAIN_BLUE, width=int(6 * S))
    m.d.text(((lx + 82) * S, (ly + 14) * S), "总干渠（OSM实测线）", font=font(FONT_MED, 15 * S), fill=INK)
    m.d.line([((lx + 18) * S, (ly + 54) * S), ((lx + 70) * S, (ly + 54) * S)], fill=FIRST_ORANGE, width=int(5 * S))
    m.d.text(((lx + 82) * S, (ly + 42) * S), "一干渠（OSM实测段 + 末段示意）", font=font(FONT_MED, 15 * S), fill=INK)
    dashed_line(m.d, [((lx + 18) * S, (ly + 82) * S), ((lx + 70) * S, (ly + 82) * S)], SECOND_TEAL, int(5 * S), dash=10 * S, gap=7 * S)
    m.d.text(((lx + 82) * S, (ly + 70) * S), "二、三干渠（据沿线村名串联，示意）", font=font(FONT_MED, 15 * S), fill=INK)
    m.d.text(((lx + 18) * S, (ly + 108) * S), "编号 1-10 为“十大工程”按渠线顺序重排，非官方序号。", font=font(FONT_LIGHT, 14 * S), fill=MUTED)
    m.d.text(((lx + 18) * S, (ly + 132) * S), "二、三干渠及一干渠末段仅用于空间关系参考，不作工程测量依据。", font=font(FONT_LIGHT, 14 * S), fill=MUTED)
    m.d.text(((lx + 18) * S, (ly + 156) * S), "历史数据据《红旗渠志》、河南省水利厅、海河水利委员会、红旗渠干部学院等。", font=font(FONT_LIGHT, 14 * S), fill=MUTED)

    m.north_arrow(m.W - 72, 112)
    m.scale_bar(m.W / 2 - 170, m.H - 100, 10)
    add_footer(
        m,
        [
            "总干渠及一干渠：OpenStreetMap relation 6705496（© OpenStreetMap contributors, ODbL）。二、三干渠：据公开村名串联的示意线。",
            "地形：SRTM 1″ DEM（NASA/USGS，经 AWS elevation-tiles-prod/skadi）。历史工程数据详见 hongqiqu/research/02-渠线与工程.md。",
        ],
        font_size=12,
    )
    out = m.finish()
    out.save(MAPS / "02-canal-route.png", optimize=True)
    print("wrote", MAPS / "02-canal-route.png", out.size)


def map_beneficiaries():
    bbox = (113.60, 114.10, 35.64, 36.42)
    base, info = relief_for_bbox(bbox, 2800)
    boundary = read_boundary()
    base = lighten_outside(base, boundary, bbox, 0.37)
    m = Map(base, bbox)
    places = read_json(REF / "osm_places_region.json")
    communes = read_csv(ROOT / "data" / "communes_1960.csv")
    main, first, _ = load_main_line()
    branch_pts = read_csv(ROOT / "data" / "approx_branch_waypoints.csv")
    b2 = [(float(r["lon"]), float(r["lat"])) for r in branch_pts if r["branch"] == "二干渠"]
    b3 = [(float(r["lon"]), float(r["lat"])) for r in branch_pts if r["branch"] == "三干渠"]

    add_header(
        m,
        "建成后：14个公社、410个大队受益",
        "从“十年九旱”到“长藤结瓜”：渠水进入田间、村庄 · 1965年总干渠通水 / 1966年三条干渠通水",
        "SCENE 04",
    )
    draw_village_dots(m, places, boundary, None, alpha=70, radius_village=1.5, radius_hamlet=0.9, radius_town=4.0)
    m.boundary(boundary, width=1.4, dashed=True, fill=(70, 78, 90, 130))
    # canal network
    m.line(main, MAIN_BLUE, 4.2)
    m.line(first, FIRST_ORANGE, 3.6)
    m.line([first[-1], (113.75004, 35.97674)], FIRST_ORANGE, 3.2, dashed=True)
    m.line(chaikin(b2, 2), SECOND_TEAL, 3.2, dashed=True)
    m.line(chaikin(b3, 2), THIRD_PURPLE, 3.2, dashed=True)

    # communes
    offsets = {
        "城关": (18, 16),
        "合涧": (-22, -26),
        "原康": (-22, 18),
        "小店": (18, 18),
        "茶店": (-22, 18),
        "临淇": (18, 18),
        "泽下": (18, 10),
        "东姚": (18, 10),
        "采桑": (18, -22),
        "横水": (18, -10),
        "河顺": (18, -12),
        "东岗": (18, -12),
        "任村": (20, -20),
        "石板岩": (-20, 24),
        "姚村": (-20, -22),
    }
    for c in communes:
        x, y = m.xy(float(c["lon"]), float(c["lat"]))
        benefit = not c["beneficiary_status"].startswith("全社")
        col = GREEN if benefit else GREY
        r = 8.0 if benefit else 9.5
        m.d.ellipse(
            (x - r * S, y - r * S, x + r * S, y + r * S),
            fill=(255, 255, 255, 245),
            outline=col,
            width=max(2, int(2.3 * S)),
        )
        m.d.ellipse((x - 3.1 * S, y - 3.1 * S, x + 3.1 * S, y + 3.1 * S), fill=col)
        dx, dy = offsets.get(c["name_1960"], (16, -10))
        name = c["name_1960"] + ("（今林州市区）" if c["name_1960"] == "城关" else "")
        label = name + ("\n全社不直接受益" if not benefit else "")
        m.label(x + dx * S, y + dy * S, label, font_size=16, color=col if not benefit else INK, anchor="lm", pad=3)

    # story anchors
    extra = [
        ("桑耳庄", 113.80709, 36.26104, (-18, -24)),
        ("卢家拐", 113.77055, 36.35563, (16, -18)),
        ("白家庄", 113.74380, 36.25580, (-18, -24)),
        ("桃园", 113.72750, 36.05210, (-18, -22)),
        ("马店", 113.97210, 36.06670, (16, 18)),
        ("东卢寨", 113.88632, 36.26535, (16, 18)),
    ]
    for name, lon, lat, offset in extra:
        x, y = m.xy(lon, lat)
        m.d.ellipse((x - 3.2 * S, y - 3.2 * S, x + 3.2 * S, y + 3.2 * S), fill=RED)
        m.label(x + offset[0] * S, y + offset[1] * S, name, font_size=15, color=RED, bg=(255, 250, 245, 230), anchor="lm", pad=2)

    # data card
    x0, y0 = 26, m.H - 360
    card_w, card_h = 560, 236
    m.panel((x0, y0, x0 + card_w, y0 + card_h), fill=(252, 248, 239, 235))
    m.text_block(
        x0 + 18,
        y0 + 14,
        [
            ("受益账", RED),
            "14 / 15 个公社有大队受益，共 410 个大队",
            "饮水：56.7 万人、37 万头家畜",
            "灌溉：设计 54 万亩；2025年有效 46.5 万亩",
            "60年累计引水 130 亿 m³，灌溉 4700 余万亩次",
            "累计增产粮食 80 亿斤",
            "森林覆盖率：不足 10% → 约 40%（2025年林木覆盖率 48.3%）",
        ],
        font_size=16,
        color=INK,
        title_color=RED,
    )

    # legend / note
    lx, ly = m.W - 380, m.H - 300
    m.panel((lx, ly, m.W - 22, m.H - 82), fill=(252, 248, 239, 232))
    m.d.ellipse((lx + 16 * S, (ly + 20) * S, lx + 34 * S, (ly + 38) * S), fill=(255, 255, 255, 245), outline=GREEN, width=max(2, S))
    m.d.ellipse((lx + 22 * S, (ly + 26) * S, lx + 28 * S, (ly + 32) * S), fill=GREEN)
    m.d.text(((lx + 44) * S, (ly + 14) * S), "有受益大队的公社", font=font(FONT_MED, 14 * S), fill=INK)
    m.d.ellipse((lx + 16 * S, (ly + 50) * S, lx + 34 * S, (ly + 68) * S), fill=(255, 255, 255, 245), outline=GREY, width=max(2, S))
    m.d.ellipse((lx + 22 * S, (ly + 56) * S, lx + 28 * S, (ly + 62) * S), fill=GREY)
    m.d.text(((lx + 44) * S, (ly + 44) * S), "全社不直接受益（石板岩）", font=font(FONT_MED, 14 * S), fill=INK)
    m.d.ellipse((lx + 20 * S, (ly + 82) * S, lx + 30 * S, (ly + 92) * S), fill=RED)
    m.d.text(((lx + 44) * S, (ly + 74) * S), "示范村庄（非全部）", font=font(FONT_MED, 14 * S), fill=INK)
    m.d.text(((lx + 16) * S, (ly + 112) * S), "线色：蓝总干 / 橙一干 / 青二干 / 紫三干", font=font(FONT_LIGHT, 13 * S), fill=MUTED)
    m.d.text(((lx + 16) * S, (ly + 134) * S), "部分社队不直接受益，仍出工支援；", font=font(FONT_LIGHT, 13 * S), fill=MUTED)
    m.d.text(((lx + 16) * S, (ly + 156) * S), "如临淇民工承担团结洞施工。", font=font(FONT_LIGHT, 13 * S), fill=MUTED)

    m.north_arrow(m.W - 72, 112)
    m.scale_bar(m.W / 2 - 100, m.H - 100, 10)
    add_footer(
        m,
        [
            "受益数据：新华社2025年、安阳市水利局《红旗渠灌区年度工作报告》（2025-12-31）、河南省委党史方志等。",
            "渠线：OSM实测（总干/一干渠部分）+ 二、三干渠村点串联示意。地形：SRTM 1″ DEM。仅为分布示意，不是精确灌区边界。",
        ],
        font_size=12,
    )
    out = m.finish()
    out.save(MAPS / "03-beneficiary-communes.png", optimize=True)
    print("wrote", MAPS / "03-beneficiary-communes.png", out.size)


def save_dem_assets():
    # route-area DEM at native 30m resolution
    route_bbox = (113.55, 114.02, 35.93, 36.42)
    elev, info = crop_bbox(route_bbox)
    np.save(DEM / "hongqiqu_route_dem_30m.npy", elev.astype(np.float32))
    (DEM / "hongqiqu_route_dem_30m.json").write_text(
        json.dumps(
            {
                "source": "SRTM 1 arc-second via AWS elevation-tiles-prod/skadi",
                "attribution": "NASA/USGS SRTM; Mapzen/Amazon terrain tiles",
                "crs": "EPSG:4326",
                "pixel_degrees": 1 / 3600,
                "bbox": info["bbox"],
                "actual_bbox": info["actual_bbox"],
                "shape_rows_cols": info["shape"],
                "elevation_min_m": float(elev.min()),
                "elevation_max_m": float(elev.max()),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    # normalised 16-bit heightmaps for Blender displacement (same 100-1800 m mapping)
    lo, hi = 100.0, 1800.0
    norm = np.clip((elev - lo) / (hi - lo), 0, 1)
    hm = (norm * 65535).astype(np.uint16)
    Image.fromarray(hm).save(DEM / "hongqiqu_route_heightmap_16bit.png")
    # county DEM, native res
    county_bbox = (113.60, 114.10, 35.64, 36.42)
    elev2, info2 = crop_bbox(county_bbox)
    np.save(DEM / "hongqiqu_county_dem_30m.npy", elev2.astype(np.float32))
    (DEM / "hongqiqu_county_dem_30m.json").write_text(
        json.dumps(
            {
                "source": "SRTM 1 arc-second via AWS elevation-tiles-prod/skadi",
                "attribution": "NASA/USGS SRTM; Mapzen/Amazon terrain tiles",
                "crs": "EPSG:4326",
                "pixel_degrees": 1 / 3600,
                "bbox": info2["bbox"],
                "actual_bbox": info2["actual_bbox"],
                "shape_rows_cols": info2["shape"],
                "elevation_min_m": float(elev2.min()),
                "elevation_max_m": float(elev2.max()),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    # county 16-bit heightmap
    norm2 = np.clip((elev2 - lo) / (hi - lo), 0, 1)
    hm2 = (norm2 * 65535).astype(np.uint16)
    Image.fromarray(hm2).save(DEM / "hongqiqu_county_heightmap_16bit.png")
    # overview jpg for quick browsing
    base, _ = relief_for_bbox(county_bbox, 2000)
    base.save(MAPS / "terrain-overview.jpg", quality=88)
    print("wrote DEM assets")


def main():
    save_dem_assets()
    map_before()
    map_route()
    map_beneficiaries()


if __name__ == "__main__":
    main()
