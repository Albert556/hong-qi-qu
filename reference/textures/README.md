# 岩石纹理（Poly Haven，CC0）

为了让“写实山河”的崖壁从纯程序化噪声提升到可用的岩石细节，本项目下载了 Poly Haven 的 CC0 岩石纹理。

## 已使用

### `cliff_side`

- 名称：Cliff Side
- 作者：James Ray Cock、Dario Barresi（摄影）；Jenelle van Heerden（处理）
- 来源：https://polyhaven.com/a/cliff_side
- 授权：CC0
- 已下载：`polyhaven/cliff_side/{diffuse,normal_gl,rough,displacement,ao}_2k.jpg`
- 使用位置：Scene 1 背景崖壁、Scene 2B 崖壁渠段
- 处理：UV 每 16 m 平铺一次；在材质里降饱和、压暗、乘以暖灰色调，使其从红砂岩接近太行灰褐色石灰岩。

### 备选：`quarry_wall_02`

- 名称：Quarry Wall 02
- 作者：Dimitrios Savva
- 来源：https://polyhaven.com/a/quarry_wall_02
- 授权：CC0
- 已下载：`polyhaven/quarry_wall_02/` 的 2K 贴图
- 当前未使用；画面更偏深褐/采石场质感，可留作岩壁暗部或隧道口备选。

## 研究用缩略图

- `candidates_contact_sheet.jpg`：岩石纹理候选（含 cliff_side、quarry_wall_02、rock_face 等）。
- `hdri_candidates_contact_sheet.jpg`：环境贴图候选（仅研究，未下载/未使用）。
- `hdri_thumbs/`：HDRI 候选缩略图。
- `*_thumb.png`：候选岩石纹理缩略图。

这些缩略图仅作选材参考；正式文件只有已下载的 `cliff_side` 与 `quarry_wall_02` 贴图。

## 授权说明

Poly Haven 资产为 CC0（公共领域贡献），可商用、可修改、无需署名；本项目仍记录作者与来源，便于追溯。

> 若未来替换为其他来源的纹理，请先确认许可，并在 `research/sources.md` 与本节更新署名。
