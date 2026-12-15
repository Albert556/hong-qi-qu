# 红旗渠 · 三维复原与宣传片项目

> 本地研究底仓 / 2026-12-15
> 目标：用 Blender 还原 4 个场景，并制作一支约 5 分钟的红旗渠精神宣传片（另出 90 秒短版）。

> 项目总体路线图（成片叙事路线 / 制作里程碑 / 渠线走向速查）：[`ROADMAP.md`](ROADMAP.md)。

当前阶段完成的是：**资料研究、空间数据、参考图、专题地图、Blender 建模说明、分镜与旁白，以及 v01.2 风格验证**。v01.2 已接入 CC0 岩石贴图、完成 5 秒地图路线动画、青年洞隧道口与地图→青年洞转场；下一步进入洞口近景/洞内、井台/村庄 hero 资产。

> v01.2 风格验证：见 [`blender/renders/style_tests_v02_contact_sheet.jpg`](blender/renders/style_tests_v02_contact_sheet.jpg)、[`blender/renders/map_to_tunnel_transition_v01.mp4`](blender/renders/map_to_tunnel_transition_v01.mp4) 与 [`blender/style_test_v02.md`](blender/style_test_v02.md)。

![v01.2 风格验证总览](blender/renders/style_tests_v02_contact_sheet.jpg)

## 1. 四个场景与对应文件

| 场景 | 内容 | 研究文档 | 地图/数据 |
|---|---|---|---|
| Scene 1 | 修渠前：山体样式、村庄分布、缺水生活 | [`research/01-pre-canal.md`](research/01-pre-canal.md) | [`reference/maps/01-before-terrain-villages.png`](reference/maps/01-before-terrain-villages.png) |
| Scene 2 | 修建路线：总干渠、三条干渠、十大工程、建设现场 | [`research/02-route-and-engineering.md`](research/02-route-and-engineering.md) | [`reference/maps/02-canal-route.png`](reference/maps/02-canal-route.png) |
| Scene 3 | 建成后：通水、绿色、水网、田野 | [`research/03-after-completion.md`](research/03-after-completion.md) | DEM / 参考图 / 数据 |
| Scene 4 | 惠及村庄：14 公社 410 大队、代表性村庄、团结洞 | [`research/04-beneficiary-villages.md`](research/04-beneficiary-villages.md) | [`reference/maps/03-beneficiary-communes.png`](reference/maps/03-beneficiary-communes.png) |
| 全片 | 时间线、人物、精神、宣传片叙事 | [`research/05-story-timeline-spirit.md`](research/05-story-timeline-spirit.md) | [`blender/shot_list.md`](blender/shot_list.md) / [`blender/narration_5min.md`](blender/narration_5min.md) |

> Scene 2 目前在 Blender 中拆成 2A 地图、2B 崖壁渠内、2C 青年洞隧道口三个验证场景；v01.2 已用 8.33 秒预演把 2A 接到 2C。

## 2. 视频推荐口径（可直接上屏）

| 事实 | 推荐写法 |
|---|---|
| 总干渠 | 70.6 km；渠底宽 8 m、渠墙高 4.3 m、纵坡 1/8000、设计流量 20 m³/s（加大 23） |
| 三条干渠 | 一干渠 39.7 km / 二干渠 47.6 km / 三干渠 10.9 km |
| 渠系总长 | 1525.6 km（总干+干/分干+支+斗）；加农渠等超过 4000 km |
| 建设 | 1960-02-11 全面开工；1965-04-05 总干渠通水；1966-04-20 三条干渠通水；1969-07 配套基本完成 |
| 参与/牺牲 | 约 30 万人参与；81 位建设者牺牲在工地（最小 17 岁）；256 人重伤 |
| 工程代价 | 削平 1250 座山头、211 个隧洞、152 座渡槽、12408 座建筑物、2225 万 m³ 土石 |
| 投入 | 3740.2 万工日；6865.64 万元（国家补助约 14.94%） |
| 受益 | 14 个公社、410 个大队；56.7 万人、37 万头家畜饮水；设计灌溉 54 万亩 |
| 今天 | 2025 年有效灌溉 46.5 万亩；累计引水 130 亿 m³、灌溉 4700 余万亩次、增产粮食 80 亿斤 |
| 森林 | 不足 10% → 约 40%（2025 年林木覆盖率 48.3%） |

> 冲突口径、旧数据和不建议使用的说法见 [`research/06-data-caveats.md`](research/06-data-caveats.md)。最需要记住的三条：
> 1. **81 和 189 不要混用**，建议用“81 位建设者牺牲在工地上”；
> 2. **“世界灌溉工程遗产”未核实，不要使用**；
> 3. “红旗渠河南段”2025 年列入的是**世界文化遗产预备名单**，不是已列入《世界遗产名录》。

## 3. 本地资产一览

### 研究与数据

- [`research/01-pre-canal.md`](research/01-pre-canal.md)：山体形态、15 个公社、石板房、缺水村故事、Scene 1 镜头/资产
- [`research/02-route-and-engineering.md`](research/02-route-and-engineering.md)：渠线、三大干渠、断面、十大工程、建设时间、Scene 2 建模
- [`research/03-after-completion.md`](research/03-after-completion.md)：通水、长藤结瓜、造林、农作物、今天的水网
- [`research/04-beneficiary-villages.md`](research/04-beneficiary-villages.md)：14 公社/410 大队、分支渠受益、代表村庄、Scene 4
- [`research/05-story-timeline-spirit.md`](research/05-story-timeline-spirit.md)：人物、时间线、红旗渠精神、结尾方案
- [`research/06-data-caveats.md`](research/06-data-caveats.md)：口径表、敏感点、单位换算、术语
- [`research/sources.md`](research/sources.md)：S01–S49 来源清单与授权

### 结构化数据

- [`data/facts.json`](data/facts.json)：核心事实与冲突清单
- [`data/timeline.csv`](data/timeline.csv)：时间线
- [`data/key_sites.csv`](data/key_sites.csv)：渠首/青年洞/空心坝/南谷洞/分水岭/桃园/红英汇流/夺丰/曙光洞/曙光渡槽等坐标
- [`data/communes_1960.csv`](data/communes_1960.csv)：15 个公社
- [`data/representative_sites.csv`](data/representative_sites.csv)：缺水村/沿线村/建筑参考点
- [`data/approx_branch_waypoints.csv`](data/approx_branch_waypoints.csv)：二、三干渠示意走向
- [`data/canal_network.geojson`](data/canal_network.geojson)：可直接导入的渠系 GeoJSON（总干/一干渠部分为 OSM 实测，二/三干渠示意）

### 地图与地形

- [`reference/maps/01-before-terrain-villages.png`](reference/maps/01-before-terrain-villages.png)：修渠前地形+聚落
- [`reference/maps/02-canal-route.png`](reference/maps/02-canal-route.png)：总干渠+三干渠+十大工程
- [`reference/maps/03-beneficiary-communes.png`](reference/maps/03-beneficiary-communes.png)：14 公社/410 大队受益示意
- [`reference/maps/terrain-overview.jpg`](reference/maps/terrain-overview.jpg)：无标注地形总览
- [`reference/dem/`](reference/dem/)：SRTM 30 m DEM、16-bit 高度图、Blender 使用说明
- [`reference/README.md`](reference/README.md)：地图/OSM/DEM/图片的授权与限制

### Blender / 视频

- [`blender/modeling_brief.md`](blender/modeling_brief.md)：美术方向、场景拆解、资产、材质灯光、管线、工期
- [`blender/shot_list.md`](blender/shot_list.md)：5 分钟分镜表（约 40 个镜头）
- [`blender/narration_5min.md`](blender/narration_5min.md)：5 分钟旁白 + 90 秒短版旁白
- [`blender/README.md`](blender/README.md)：v01.2 场景、生成命令与当前限制
- [`blender/style_test_v01.md`](blender/style_test_v01.md)：v01.1 风格验证评估与下一步优先级
- [`blender/style_test_v02.md`](blender/style_test_v02.md)：v01.2 青年洞与地图→崖壁转场评估
- [`ROADMAP.md`](ROADMAP.md)：项目总体路线图（含渠线总体走向）
- [`blender/scenes/`](blender/scenes/)：6 个可打开的 `.blend` 场景（含地图/青年洞动画）
- [`blender/renders/`](blender/renders/)：4 张 1600×900 风格验证图 + 总览 contact sheet + 地图/转场动画 MP4

### 参考图片与贴图

- [`reference/images/`](reference/images/)：14 张精选参考图（崖壁渠、青年洞、太行山、石板房等）
- [`reference/images/LICENSES.md`](reference/images/LICENSES.md)：逐张授权/作者/来源
- [`reference/textures/`](reference/textures/)：Poly Haven CC0 岩石贴图（当前使用 `cliff_side`）与候选缩略图

## 4. 数据来源与精度

- 历史数据：杨贵回忆、《红旗渠志》、河南省水利厅、安阳市水利局、《林县志》等。
- 地形：SRTM 1″（30 m），4 幅瓦片。
- 渠线：OpenStreetMap relation 6705496（总干+一干渠部分）；二、三干渠为村点串联示意。
- 聚落：OSM 932 个点（733 个在林州市界内），现代数据，仅作分布参考。
- 图片：Wikimedia Commons，CC0/CC BY-SA。

> 这不是测绘成果。用于视觉复原、宣传片和信息图；不要用于工程选址或坡度计算。

## 5. 下一步

v01.2 已经回答了“空间关系、尺度、镜头是否成立”的问题，并完成地图→青年洞预演；接下来是把 hero 资产做到成片水平：

1. **P0：青年洞内部与洞口近景**：洞内衬砌/水面进深、滴水、青苔、灌木、碎石。
2. **P0：正面岩体大形**：把平直大面切成岩柱/岩层，增加悬挑和遮挡；保留现有贴图。
3. **P1：井台/村庄 hero**：石板房、人物、井绳、驴、荒年碑；把 Scene 1 从“舞台”变成有空气透视的山谷。
4. **P1：Scene 3/4 资产**：绿色山谷、水库塘堰、果园/麦田、村口水龙头与生活细节。
5. 按 `blender/shot_list.md` 推进 5 分钟主片 + 90 秒短版；主片 16:9 4K，短版可加 9:16 竖版。

> 风格方向已确认：继续“写实山河 + 风格化人物”。待确认的是输出规格与是否做 9:16 竖版。
