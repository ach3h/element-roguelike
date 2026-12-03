# 0x72 DungeonTileset II — 来源与许可

- 作品：**16x16 DungeonTileset II** v1.7，作者 Robert (0x72)
- 来源：https://0x72.itch.io/dungeontileset-ii （itch.io 免费下载，"name your own price"，$0 下载）
- 许可：**CC0 1.0 Universal（公共领域）**——itch 页面标注 "Creative Commons Zero v1.0 Universal"；可商用、可修改、无需署名（我们仍在 credits 中致谢）。
- 原始包：`/workspace/tools/0x72/0x72_DungeonTilesetII_v1.7.zip`（工具目录，不入游戏仓库）
- 本目录：`map_0x72.py` 把地板/墙/柱/门/骷髅/箱子/药瓶等环境帧 1:1 重映射到 ER-48 色板（石材用固定对照表保持原明暗阶，其余就近取色），输出在 `mapped/`。像素网格未缩放、未插值。
- 角色/怪物没有用 0x72 的，全部是 claude-pxl 自绘（`../sprites_pxl/`）。
