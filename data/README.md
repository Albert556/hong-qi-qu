# data/：结构化资料

这些文件是写脚本、做字幕、做信息图时的“机器可用”版本。每个数字都尽量在 `research/` 中能找到出处；冲突口径见 `research/06-data-caveats.md`。

| 文件 | 内容 | 用法 |
|---|---|---|
| `facts.json` | 项目核心事实、推荐上屏数字、设计要点、冲突清单 | 写旁白/字幕时先查它 |
| `timeline.csv` | 从 1959 到 2025 的关键时间线（日期、事件、来源） | 做时间轴动画/字幕 |
| `key_sites.csv` | 渠首、青年洞、空心坝、南谷洞、分水岭、桃园、红英汇流、夺丰、曙光洞、曙光渡槽等坐标 | Blender 定位/地图标记 |
| `communes_1960.csv` | 15 个公社、现代方位、受益状态、坐标 | Scene 1/4 的行政骨架 |
| `representative_sites.csv` | 缺水村示例、总干渠沿线、一/二/三干渠村庄、建筑参考点 | 选择 3D 村庄案例 |
| `approx_branch_waypoints.csv` | 二干渠、三干渠示意走向 | 仅做地图/动画示意，不是实测 |
| `key_sites.geojson` | 15 个关键工程/城镇点 | 可直接导入 GIS/Blender |
| `representative_sites.geojson` | 41 个代表点 | 可直接导入 GIS/Blender |
| `communes_1960.geojson` | 15 个公社点 | 可直接导入 GIS/Blender |
| `canal_network.geojson` | 总干+一干渠（OSM实测部分）+二/三干渠示意 | 只作视觉/空间关系参考 |

## 坐标说明

- 坐标为 WGS84（经纬度），与 OSM/现代地图一致。
- `coord_confidence`：high/medium/low；high 多来自实测点或明确地名点，medium 为村点/水库/工程附近，low 为示意/近似。
- 做 3D 时，不要把坐标直接当成“精确历史坐标”；它们用于相对位置和镜头构图。

## 来源字段

- `source_ids` 中的编号对应 `research/sources.md`（如 `S01`）。
- 如果某条数据没有来源编号，说明它是推断/示意，使用时要谨慎。

## 维护建议

- 修改数字时，先更新 `research/06-data-caveats.md`，再改 `facts.json` 和文档，避免多处不一致。
- 添加新村庄/新工程时，在 `representative_sites.csv` 或 `key_sites.csv` 增加来源字段。
- 坐标批量修正后，重跑 `scripts/make_reference_maps.py`，地标/标签会自动更新。
