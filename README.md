# PGvZ-TAS

[English](README_EN.md) | 简体中文

植物娘大战僵尸自动脚本框架、修改器及 TAS 工具。by yuchenxi2000

> 植物娘大战僵尸（PlantGirls vs. Zombies，PGvZ）是植物大战僵尸的社区改版，游戏作者[庄不纯](https://space.bilibili.com/20530305)

## 快速开始

先下载适用于当前游戏版本的发布 ZIP。 [发布下载](https://github.com/yuchenxi2000/PGvZ-TAS/releases)

**PC**：运行 `cp-cheat-mods.bat` 自动安装，或手动将 `pgvz/`、`pgvztool/`、`gui/`、`cheat-gui.py` 复制到 mods 目录。启动游戏后，在主界面点击「修改器」，或在浏览器中打开 `http://localhost:58080`。

**安卓**：将以上文件复制到 mods 目录。启动游戏后，在主界面点击「修改器」，或在浏览器中打开 `http://localhost:58080`。（你可能需要一个文件管理器来复制文件，比如 MT 管理器）

mods 目录位置：

| 平台 | 路径 |
|---|---|
| PC | `C:\Users\{用户名}\AppData\Roaming\ZBC\PlantGirlsVsZombies\mods` |
| 安卓 | `/storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods` |

将 `{用户名}` 替换为 `C:\Users` 下当前 Windows 账户的文件夹名。`AppData` 默认隐藏，可将完整路径粘贴到文件资源管理器地址栏打开。

等网页页眉显示「可操作」后即可使用普通功能。 [安装步骤和故障排查](docs/mod/user-guide/install.md)

## 修改器功能、TAS 工具使用

- **常用修改**：免费用卡、随意种植、植物/僵尸无敌、暂停出怪等几十项开关
- **场地放置**：直接在网页里选择植物/僵尸/物品类型，点击按钮放置到场地
- **轻松放置**：在「场地」页打开「启用轻松放置」并设置「轻松放置模式」。进关后点击轻松放置按钮，图标随模式和所选对象更换。电脑版按钮在横向卡槽左侧。手机版通常在阳光栏与进度条之间，铲子和手套同时显示时在进度条与菜单之间。PC 左键放置、右键退出。安卓点按场地放置，再点按钮退出。选择传送门模式可移动传送门。
- **TAS 工具**：在「基础」页的「常用修改」中打开「启用 TAS」。右下角会显示 Save（存档）、Undo（回到上一个存档点，实时游玩时先存档）、Redo（前进到下一个存档点）、Adv（运行一帧后暂停）和游戏时间 `t`。
- **自定义快捷键**：可重新绑定选择种子包、铲子、手套、垃圾桶、轻松放置、TAS 按钮、暂停游戏等按键，已适配常见非英文输入法，详见 [docs/mod/user-guide/keybinds.md](docs/mod/user-guide/keybinds.md)

下面的游戏截图展示轻松放置与 TAS 工具的使用方法，注意游戏内的轻松放置图标会随放置模式、放置类型变化，玉米饼只是占位图标。

![轻松放置和 TAS 工具使用方法](docs/mod/user-guide/assets/PGvZTool_tips1.jpg)

## 脚本编写

`pgvz` 模块提供完整的脚本框架，包括选卡、时间控制、炮管理、脚本调度等。脚本可使用生成器安排时序，也可用普通函数逐帧检查场面。两种脚本都通过 `script_manager` 注册。

脚本编写与使用详见 [docs/mod/user-guide/scripting.md](docs/mod/user-guide/scripting.md)。

本地 DIY 关卡、在线关卡缓存、JSON 组件格式及运行机制见
[自定义关卡与在线关卡](docs/game-mechanics/levels/creative-levels.md)。

## 技术报告

[PGvZTool 技术报告](docs/technical-report.md)介绍 v1.19.2 的系统架构，以及脚本计时、网页通信和跨平台适配的设计思路。

## 开源协议

MIT License

## 致谢

布阵码数据来自 PvZToolkit（感谢 lmintlcx）。
