# 文档目录

[PGvZTool 技术报告](technical-report.md)概述当前系统架构、关键设计与兼容性限制。设计变更时直接更新这份报告，小版本沿用同一份文档。历次改动见[更新日志](../CHANGELOG.md)，旧稿可从 [Git 历史](https://github.com/yuchenxi2000/PGvZ-TAS/commits/main/docs/technical-report.md)查阅。

| 文件夹 | 内容 |
|---|---|
| [mod/user-guide/](mod/user-guide/) | [安装与故障排查](mod/user-guide/install.md)、[游戏内分页](mod/user-guide/install.md#游戏内分页)、[开关设置](mod/user-guide/install.md#开关设置)、快捷键配置和脚本编写。 |
| [mod/internals/](mod/internals/) | [游戏启动与模组加载机制](mod/internals/game-startup-and-mod-loading.md)、[游戏内修改器与网页同步](mod/internals/cheat-gui-protocol.md#游戏内修改器与网页同步)、[波次时间操作](mod/internals/wave-timing.md)、[植物与僵尸无敌](mod/internals/combat-invincibility.md)、输入适配、TAS 存读档、[发布打包](mod/internals/release-packaging.md)及故障修复的内部实现。 |
| [game-mechanics/plants/](game-mechanics/plants/) | 植物攻击、冷却、[巨型坚果的滚动与命中判定](game-mechanics/plants/giant-wallnut.md)、[休闲花园的盆栽类型与容量](game-mechanics/plants/zen-garden-potted-plants.md)、特殊能力及种植规则。 |
| [game-mechanics/zombies/](game-mechanics/zombies/) | 僵尸行为、特殊能力、类型表示、[舞者僵尸的舞步与暂停](game-mechanics/zombies/dancer-timing.md)、[雪橇车僵尸的冰道](game-mechanics/zombies/ice-trail.md)、[燃烧致死时的掉落位置](game-mechanics/zombies/burn-loot.md)及[隐形僵尸的绘制](game-mechanics/zombies/invisible-zombie-rendering.md)。 |
| [game-mechanics/levels/](game-mechanics/levels/) | 关卡流程、[僵尸波次刷新](game-mechanics/levels/zombie-spawning.md)、[背景音乐](game-mechanics/levels/level-music.md)、[胜利音乐](game-mechanics/levels/victory-music.md)、结算及小游戏机制。 |
| [game-mechanics/other/](game-mechanics/other/) | 子弹、[其他隐藏界面与弹窗](game-mechanics/other/hidden-interfaces.md)、[GameSelector 隐藏的旧版选关界面](game-mechanics/other/game-selector-legacy-pages.md)、[成就系统与僵尸击杀统计](game-mechanics/other/achievements.md)、[排行榜与僵尸堆](game-mechanics/other/leaderboard.md)、[拖尾](game-mechanics/other/trail-holder-capacity-crash.md)、渲染、[图鉴立绘遮挡](game-mechanics/other/almanac-portrait-censorship.md)、坐标、[场景与地形](game-mechanics/other/background-and-terrain.md)、速度、[战斗界面道具布局](game-mechanics/other/combat-tool-layout.md)、[传送带](game-mechanics/other/conveyor-belt.md)、[肥料与杀虫剂库存](game-mechanics/other/garden-supply-packs.md)、[键盘彩蛋口令](game-mechanics/other/keyboard-easter-eggs.md)、[内置作弊菜单](game-mechanics/other/built-in-cheat-menu.md)、[窗口焦点与音频](game-mechanics/other/window-focus-audio.md)、[存档格式](game-mechanics/other/save-format.md)及[跨布局读档时的卡槽异常](game-mechanics/other/seed-bank-cross-layout-load.md)等通用机制。 |
