# DEM 与高度图

## 数据来源

- SRTM 1 arc-second（约 30 m 分辨率）全球高程数据；
- 经 AWS Open Data 的 `elevation-tiles-prod/skadi` 获取；
- 瓦片：`N36E113`、`N36E114`、`N35E113`、`N35E114`（每幅 3601 × 3601，Big-endian int16，单位米）；
- 区域：约 113°E–115°E，35°N–37°N。

## 派生文件

| 文件 | 尺寸/范围 | 说明 |
|---|---|---|
| `hongqiqu_route_dem_30m.npy` | 1765 行 × 1693 列；lon 113.55–114.02，lat 35.93–36.42 | float32，单位米；渠线/三条干渠重点区 |
| `hongqiqu_route_dem_30m.json` | 元数据 | bbox、实际 bbox、形状、高程范围等 |
| `hongqiqu_county_dem_30m.npy` | 2809 行 × 1801 列；lon 113.60–114.10，lat 35.64–36.42 | float32，单位米；林州及周边 |
| `hongqiqu_county_dem_30m.json` | 元数据 | 同上 |
| `hongqiqu_route_heightmap_16bit.png` | 1693 × 1765，16-bit 灰度 | 路线区归一化高度图，供 Blender 置换；**0 = 100 m，65535 = 1800 m** |
| `hongqiqu_county_heightmap_16bit.png` | 1801 × 2809，16-bit 灰度 | 全县区归一化高度图，供 Blender 置换；**0 = 100 m，65535 = 1800 m** |

当前项目的地形统计：

- 路线区：最低约 163 m，最高约 1765 m（SRTM 采样）
- 全县区：最低约 135 m，最高约 1750 m

> SRTM 数据在陡峭崖壁处会把 30 m 像元平均成缓坡；太行山“阶梯状绝壁”和 50–200 m 的崖壁细节，需要在中近景用程序化/几何节点/手工模型补充。DEM 只负责大轮廓和山—谷—盆地的空间关系。

## 在 Blender 中使用

### 方式 A：读取 `.npy`（推荐，保留真实高程）

```python
import numpy as np
elev = np.load("hongqiqu/reference/dem/hongqiqu_route_dem_30m.npy")
# 行 = 北→南，列 = 西→东；30m 网格
# 1 个像元 ≈ 30.87 m（纬度方向）/ 24.97 m（经度方向，36°N）
```

用 Python 生成网格，顶点 z = elevation * vertical_exaggeration；建议先 1.0 倍，做戏剧化鸟瞰时最多 1.2–1.4 倍，并明确告知观众这是视觉夸张。

### 方式 B：高度图 + Displace

- 取 `hongqiqu_route_heightmap_16bit.png` 作为纹理；
- Displace Strength 设为 1700 m（对应 100–1800 m 的线性映射），Midlevel 0；
- 或者用脚本把纹理值读到顶点组再乘 1600 + 200。

## 使用限制

- 这不是测绘级 DEM。用于视觉复原可以，不能用于工程选址、坡度计算或渠道纵坡设计。
- 南谷洞水库等水体在 DEM 中不是“水面”，而是库盆地形；做镜头时需另建水面。
- 高程绝对值有数十米级不确定性，但相对高差、山—谷形态是可靠的。
- SRTM 有少量数据空洞/噪声；本地裁剪范围内已检查无大面积空洞（最小值 135 m 属正常低地）。

## 授权

- SRTM 为 NASA/USGS 公共领域数据；AWS 地形瓦片由 Mapzen/Amazon 分发。
- 如公开发布地图或模型，建议标注：“Terrain data: SRTM (NASA/USGS), via AWS elevation-tiles-prod”。
