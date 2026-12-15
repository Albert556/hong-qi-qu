# Blender 场景与 v01.2 风格验证

本目录已经从“建模方案”推进到可以运行的 **白模/风格验证场景**。v01.1 接入 Poly Haven 岩石贴图并做了 5 秒地图路线动画；v01.2 增加青年洞隧道口、4 秒推镜和地图→青年洞转场。

## 当前场景

| 文件 | 内容 | 渲染 |
|---|---|---|
| `scenes/01-pre-canal-well-v01.blend` | Scene 1：修渠前井台长焦 | `renders/scene1_well_v01.png` |
| `scenes/02-canal-map-v01.blend` | Scene 2A：SRTM + OSM 的 3D 沙盘地图 | `renders/scene2_map_v01.png` |
| `scenes/03-canal-cliff-v01.blend` | Scene 2B：崖壁渠段（渠内视角，岩石贴图） | `renders/scene2_cliff_v01.png` |
| `scenes/04-map-route-animation-v01.blend` | 地图路线动画（5 秒 / 24fps） | `renders/map_route_animation_v01.mp4` |
| `scenes/05-youth-tunnel-v01.blend` | Scene 2C：青年洞隧道口（岩石 + 石砌拱圈 + 3D 名称） | `renders/scene2_portal_v01.png` |
| `scenes/06-youth-tunnel-pushin-v01.blend` | 青年洞 4 秒推镜 | `renders/portal_anim_frames/` |

总览：`renders/style_tests_v02_contact_sheet.jpg`
地图动画分镜预览：`renders/map_anim_preview/contact_sheet.jpg`
地图→青年洞转场：`renders/map_to_tunnel_transition_v01.mp4`、`renders/map_to_tunnel_frames/contact_sheet.jpg`

当前静帧为 EEVEE、1600×900 的风格验证图，不是最终成片画质；地图动画为 5 秒预演，转入青年洞后的推镜为 4 秒，转场总长 8.33 秒。

## 如何重新生成

在项目根目录（`hongqiqu/` 的上一级）执行：

```bash
blender -b --factory-startup --python hongqiqu/blender/build_scene1_well.py
blender -b --factory-startup --python hongqiqu/blender/build_scene2_map.py
blender -b --factory-startup --python hongqiqu/blender/build_scene2_cliff.py
blender -b --factory-startup --python hongqiqu/blender/build_scene2_portal.py
# 地图路线动画（从 02-canal-map-v01.blend 生成动画场景）
blender -b hongqiqu/blender/scenes/02-canal-map-v01.blend --python hongqiqu/blender/make_map_animation.py -- preview
blender -b hongqiqu/blender/scenes/02-canal-map-v01.blend --python hongqiqu/blender/make_map_animation.py -- render
# 青年洞推镜（从 05-youth-tunnel-v01.blend 生成动画场景）
blender -b hongqiqu/blender/scenes/05-youth-tunnel-v01.blend --python hongqiqu/blender/make_portal_animation.py -- render
# 合并地图 → 青年洞叠化
python3 hongqiqu/blender/combine_map_portal.py
bash hongqiqu/blender/encode_map_portal.sh
```

地图动画的 `render` 会输出 120 张 1280×720 PNG 到 `renders/map_anim_frames/`；青年洞推镜输出 96 张到 `renders/portal_anim_frames/`；叠化输出 200 张到 `renders/map_to_tunnel_frames/`。本环境用系统内可用的 ffmpeg（`/Applications/CapCut.app/Contents/Resources/ffmpeg`）编码为 MP4，编码命令见 `encode_map_animation.sh`、`encode_map_portal.sh`。

脚本会重建场景、保存 `.blend` 并渲染到 `blender/renders/`。

> 环境：Blender 5.3.1；使用 macOS 系统字体 `/System/Library/Fonts/STHeiti Medium.ttc`、`Supplemental/Songti.ttc`。换机器需要改字体路径。

## 脚本结构

- `lib/hqq_lib.py`：材质、灯光、相机、石板房、井、人物、石砌渠道、岩壁、山脊等程序化资产与渲染设置。
- `build_scene1_well.py`：井台长焦场景（修渠前）的布局、资产、灯光、相机。
- `build_scene2_map.py`：读取 `reference/dem/hongqiqu_route_dem_30m.npy` 和 `data/canal_network.geojson`，生成 3D 沙盘地图。
- `build_scene2_cliff.py`：生成悬崖、渠槽、水面、步道、工人和天空，渲染渠内视角；崖壁使用 Poly Haven `cliff_side` 贴图。
- `build_scene2_portal.py`：生成青年洞隧道口（横向岩体、石砌拱圈、暗洞口、名称、推镜场景）。
- `make_map_animation.py`：在静态地图场景上做水线生长、10 个工程节点弹出、缓慢推镜；输出 120 帧 PNG 序列。
- `make_portal_animation.py`：青年洞 4 秒推镜，输出 96 帧 PNG 序列。
- `combine_map_portal.py`：把 5 秒地图动画与 4 秒青年洞推镜用 16 帧叠化合并。
- `encode_map_animation.sh`：把 PNG 序列编码为 MP4（优先系统 ffmpeg，找不到时回退到本机 CapCut 自带 ffmpeg）。
- `encode_map_portal.sh`：编码地图→青年洞转场。

数据来源与授权见项目 `reference/README.md`、`research/sources.md`。崖壁材质引用 `reference/textures/polyhaven/cliff_side/`；移动项目时需保留这个目录（或把贴图打包进 `.blend`）。

项目总体路线图（成片叙事 / 制作里程碑 / 渠线走向）：[`../ROADMAP.md`](../ROADMAP.md)。

## v01.2 的定位

这是**风格验证/白模**，不是最终资产：

- 已验证：空间关系、尺度（渠宽 8 m / 墙高 4.3 m / 水位 3.6 m）、长焦井台构图、3D 地图可读性、渠内视角的透视。
- v01.1 已完成：崖壁接入 Poly Haven CC0 岩石贴图（降饱和/暖灰调整）；地图水线生长 + 10 节点点亮 5 秒动画。
- v01.2 已完成：青年洞隧道口（横向岩体 + 石砌拱圈 + 暗洞口 + 名称）、4 秒推镜、地图→青年洞 8.33 秒转场。
- 尚未完成：隧洞内部进深/衬砌、洞口近景大形、植被/碎石、石板房细节、人物面部/服装、远景山体、字幕/声音；3D“青年洞”文字目前是占位，可后期换历史题字。
- 地图是当前完成度最高的：真实 DEM + 真实渠线，已进入镜头动画和转场。

本轮评估见 [`style_test_v02.md`](style_test_v02.md)，上一轮评估见 [`style_test_v01.md`](style_test_v01.md)。

## 下一步建议

1. **青年洞内部与洞口近景**：洞内衬砌/水面进深、滴水、青苔、灌木、碎石。
2. **正面岩体大形**：把平直大面切成岩柱/岩层，增加悬挑和遮挡；保留现有贴图。
3. **井台细化**：替换人物/房屋/道具，增加干裂地面、井绳、驴、荒年碑等叙事资产。
4. 按 `modeling_brief.md` 扩展到 Scene 3/4，再进入 5 分钟成片。
