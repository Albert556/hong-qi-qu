# reference/：地图、地形与参考图片

这是项目的“素材底仓”。所有空间数据都带有授权与精度说明，**不要把它们当成测量成果**，它们服务于 3D 复原和镜头设计。

## 1. 地图

| 文件 | 内容 | 建议用途 |
|---|---|---|
| `maps/01-before-terrain-villages.png` | 修渠前：地形 + 现代聚落点 + 15 个公社 + 缺水村示例 | Scene 1 开场、地图动画、美术参考 |
| `maps/02-canal-route.png` | 总干渠 + 三条干渠 + 十大工程位置 | Scene 2 路线动画、分镜 |
| `maps/03-beneficiary-communes.png` | 14 个受益公社/410 个大队、示范村庄、渠系 | Scene 4 受益范围动画 |
| `maps/terrain-overview.jpg` | 林州及周边地形总览（无标注） | 概念设计、气氛参考 |

三张大图均为 2800 px 高：

- 01 / 03：1452 × 2800
- 02：2168 × 2800

**地图编号说明**：路线图上的 1–10 是“十大工程”按**渠线顺序**重排，方便沿水流观看，不是官方序号；官方顺序见 `research/02-route-and-engineering.md` 第 3 节。

地图中的历史数据来自本项目 `research/`；现代地形、聚落、边界与渠线来自 SRTM、OpenStreetMap。

## 2. 渠线数据

- `osm_hongqiqu_relation.json`：OSM relation 6705496 的原始 JSON（含节点、路径、关系成员）。
- `hongqiqu_osm_ways.geojson`：把 relation 的所有 way 导出为 GeoJSON。
- `osm_main_ordered.json`：从渠首到一干渠末端的连续线（OSM 线，约 102.41 km；其中到分水岭约 72.8 km，OSM 量算）。
- `osm_canal_elevation_profile.csv`：沿 OSM 线的链距、经纬度和 SRTM 采样高程。**仅作相对参考**：30 m DEM 对 8 m 宽渠道的采样误差很大，不能用来设计渠道纵坡；正式纵坡用“1/8000、渠首渠底 464.75 m、总落差约 9–15 m”这些工程数据。
- `data/approx_branch_waypoints.csv`（在 `data/`）：二干渠、三干渠的**示意**走向，由公开村名串联，未实测。

### 已知限制

- OSM relation 包含总干渠和一干渠的部分，**不含二干渠、三干渠**。
- 二、三干渠在图上用虚线表示“示意”；一干渠的末段（OSM 终点到红英汇流）也用虚线。
- OSM 线在局部崖壁/隧道处可能贴合不准；做近景资产时以工程尺寸和现场照片为准。
- 图上里程数字（70.6/39.7/47.6/10.9 km）采用官方/《红旗渠志》口径，不用 OSM 量算长度。

## 3. 聚落与边界

- `osm_places_region.json`：林州及周边 932 个 OSM `place` 点（含 village/hamlet/town 等）；733 个在 2025 年林州市界内（519 个 village、193 个 hamlet、15 个 town、4 个 suburb、1 个 city、1 个 locality）。
- `linzhou_boundary.geojson`：林州市行政边界（OSM relation 4433331，经 Nominatim 的 polygon 输出）。
- `geocoded_*.json`：地名检索原始结果，含部分噪声/错配（例如“红旗渠源”被匹配到一般水渠），只作线索。关键坐标以 `data/key_sites.csv` 为准。

> **重要**：这些是 2020 年代的现代数据，不是 1960 年逐村、逐大队的历史地图。用它们做“密度/位置参考”，不要直接生成“1960 年村庄分布图”并声称精确。

## 4. DEM

详见 `dem/README.md`。项目使用了 4 幅 SRTM 1″ 瓦片（N35E113/N35E114/N36E113/N36E114），生成 30 m 分辨率 DEM 和 16-bit 高度图。

## 5. 参考图片

`images/` 中有 14 张精选参考图：

- 渠贴崖壁、青年洞、洞内、渠内水面：用于“建成后”的形制/材质参考。
- 太行大峡谷、太行山、林州太行天路：用于山体/峡谷/植被参考。
- 朝阳村、石板岩、高家台：用于石板房/山村参考（高家台为文字资料，未下载图片）。

**授权**：见 `images/LICENSES.md`。CC BY-SA 图片需署名 + 相同方式共享；CC0 限制较少。**最终视频建议使用自制渲染，不直接搬运参考照片**；如使用，请逐张确认授权和署名。

`commons_thumbs/` 是检索时的额外缓存缩略图，`commons_search.json` 是它们的元数据；同样受各自授权约束。

## 6. 数据源与授权

- **OpenStreetMap**：© OpenStreetMap contributors，ODbL 1.0。管道/渠线/边界数据来自 OSM API（2026-12-15 获取）。
- **SRTM**：NASA/USGS SRTM 1 arc-second；经 AWS `elevation-tiles-prod/skadi` 获取；属公共领域/开放地形数据，具体使用请遵循来源说明。
- **Wikimedia Commons**：图片授权逐张记录在 `images/LICENSES.md`。
- 地图上的标注/版式由本项目生成；使用地图请保留页脚署名。

## 7. 重新生成

```bash
cd /Users/albert/Documents/deepseek-harness/default-workspace
/Users/albert/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3 \
  hongqiqu/scripts/make_reference_maps.py
```

脚本会重写 `maps/` 和 `dem/` 中的派生文件。需要保留的原始输入：

- `reference/dem/*.hgt`
- `reference/osm_main_ordered.json`
- `reference/osm_places_region.json`
- `reference/linzhou_boundary.geojson`
- `data/*.csv`

原始 `osm_hongqiqu_relation.json` 与抓取脚本不在自动化流程中（由研究过程生成）；如需更新，重新从 OSM API 获取 relation 6705496。

## 8. 离线保存的参考资料

- `hwcc_hongqiqu_intro.html`：海河水利委员会《红旗渠简介》旧页的离线保存（GBK 编码，直接用浏览器打开可能乱码；内容已抄入 `research/`）。
- `wikipedia_hongqiqu.json`：中文维基百科“红旗渠”条目摘要，含“炸毁事件”等争议内容，仅作线索，不作为宣传片事实基底。
- `nominatim_linzhou.json`：林州市边界检索原始结果。

## 9. 岩石纹理

`textures/` 内含 Poly Haven CC0 岩石贴图（当前使用 `cliff_side`）和候选缩略图，详见 `textures/README.md`。
