# PGvZ-TAS

[English](README_EN.md) | 简体中文

植物娘大战僵尸自动脚本框架、修改器及 TAS 工具。by yuchenxi2000

> 植物娘大战僵尸（PlantGirls vs. Zombies，PGvZ）是植物大战僵尸的社区改版，游戏作者[庄不纯](https://space.bilibili.com/20530305)

## 快速开始

1. 退出游戏，[下载与游戏版本匹配的 ZIP](https://github.com/yuchenxi2000/PGvZ-TAS/releases) 并解压。
2. 按平台安装。
   - **Windows**　双击 `cp-cheat-mods.bat`。
   - **安卓**　将 `cheat-gui.py`、`pgvz/`、`pgvztool/` 和 `gui/` 复制到 `/storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods`。
3. 启动游戏，按下图标注打开修改器。

① 点主界面左下角的花瓶打开「选项」 → ② 勾选「开启作弊」并点「确定」 → ③ 点左侧绿色的悬浮 `+`。

![主界面左下角的选项入口、开启作弊复选框和左侧悬浮加号](docs/mod/user-guide/assets/open-cheat-menu.jpg)

需要编辑地形或调试 Python 时，点面板右上角「打开网页端」，也可在本机浏览器访问 `http://localhost:58080`。等页眉显示「可操作」即可使用。

[手动安装](docs/mod/user-guide/install.md#安装) · [设置保存与重置](docs/mod/user-guide/install.md#开关设置) · [故障排查](docs/mod/user-guide/install.md#故障排查)

## 游戏内修改器

点左下角的左右箭头切换面板页面。下拉列表中，点蓝色 `◀`、`▶` 翻页，点红色 `×` 清除搜索词，点棕色 `⏎` 返回。点 `English` 或「中文」切换语言。重启游戏后会自动恢复开关、语言和上次打开的页面。

战斗中打开面板会暂停关卡，点「最小化」恢复之前的暂停状态。休闲花园和智慧树照常运行。

| 页面 | 常用操作 |
|---|---|
| 1 常用修改 | 修改阳光和金币、无冷却种植、植物免费、无敌 |
| 2 特性与玩法 | 强化植物、调整僵尸特性、启用 TAS |
| 3 场地放置 | 更换卡片、放置植物和僵尸、轻松放置 |
| 4 清理与工具 | 清场、移除指定物品、操作割草机 |
| 5 显示与彩蛋 | 调整天气、显示血量和计时、开启彩蛋 |
| 6 关卡与速度 | 选关、过关、修改存档、调整速度、播放曲目 |
| 7 出怪设置 | 设置出怪种类、查看和重新填充出怪列表 |
| 8 布阵 | 选择预设、读取和应用布阵码 |

## 常用操作

- **免费且无冷却**　在第 1 页同时勾选「植物免费」和「无冷却种植」。
- **只放慢当前关卡**　在第 6 页将全局速度设为 `1×`，关卡速度设为 `0.25×`。
- **轻松放置**　在第 3 页启用并选好模式和对象，收起面板后点场内的轻松放置图标。电脑左键放置、右键退出。安卓点按放置，再点图标退出。
- **TAS**　在第 2 页启用后，用右下角的 Save 存档、Undo 回退、Redo 前进、Adv 逐帧运行。

[详细操作指南](docs/mod/user-guide/install.md#修改器使用) · [自定义快捷键](docs/mod/user-guide/keybinds.md)

下图中，玉米卷图标是轻松放置按钮。实际图标随所选模式和对象变化。

![关卡中的轻松放置图标和右下角的 TAS 按钮](docs/mod/user-guide/assets/easy-place-and-tas.jpg)

## 脚本编写

`pgvz` 模块提供完整的脚本框架，包括选卡、时间控制、炮管理、脚本调度等。脚本可使用生成器安排时序，也可用普通函数逐帧检查场面。两种脚本都通过 `script_manager` 注册。

脚本编写与使用详见 [docs/mod/user-guide/scripting.md](docs/mod/user-guide/scripting.md)。

本地 DIY 关卡、在线关卡缓存、JSON 组件格式及运行机制见
[自定义关卡与在线关卡](docs/game-mechanics/levels/creative-levels.md)。

## 技术报告

[PGvZTool 技术报告](docs/technical-report.md)介绍当前系统架构，说明脚本如何计时、TAS 如何恢复战场，以及游戏内面板与网页如何共享操作和设置。

## 开源协议

MIT License

## 致谢

布阵码数据来自 PvZToolkit（感谢 lmintlcx）。
