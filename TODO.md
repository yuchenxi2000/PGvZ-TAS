# TODO

## 等待官方更新

更新游戏版本时，先在不加载修改器的情况下复查原版行为。确认官方修复后，移除对应的临时处理和已完成的待办，更新相关测试与机制文档，并在更新日志中注明官方修复和修改器移除的内容。

- [ ] **官方修复普通胜利音乐音量过低后，移除音量修正**
  - 2.0.2 的 [`Winmusic` 音量计算](docs/game-mechanics/levels/victory-music.md)仍重复乘以音效音量。固定音乐音量，分别用默认和较低的非零音效音量过关，检查胜利短曲的响度、静音和窗口焦点切换。
  - 确认修复后，一并移除 [`TodFoley__ApplyMusicVolume` 和 `XNASoundInstance__SetMasterVolume`](pgvztool/hook.py)，保留「后台运行」的音频处理。

- [ ] **关闭彩蛋时原版能恢复割草机外观后，移除动画重置**
  - 2.0.2 的 `LawnMower.EnableSuperMower(false)` 仍播放改装动画。在同一局连续输入两次 [`trickedout`](docs/game-mechanics/other/keyboard-easter-eggs.md#修改器入口)，检查场上已有的普通草坪割草机能否恢复原貌。
  - 确认修复后，移除 [`RestoreNormalMowerAnimation`](pgvztool/cheat.py) 及其在彩蛋设置和[键盘口令同步](pgvztool/hook.py)中的调用。复查面板切换和读档，保留彩蛋开关与同步。

- [ ] **普通关卡的花瓶能正常砸开且不再误判胜利后，分别移除对应补丁**
  - 2.0.2 在[非花瓶关卡](docs/game-mechanics/levels/scary-potter.md#普通关卡为什么不能砸花瓶)中不响应花瓶点击。原版支持空手和持铲开罐、内容正常掉落后，移除 [`Challenge__MouseDown`](pgvztool/hook.py) 的普通关卡补充逻辑，保留「砸花瓶无间隔」。
  - 另在普通关卡还有后续波次、场上暂时没有敌人时砸开最后一个阳光罐。确认原生 `ScaryPotterOpenPot()` 不再提前发放通关奖励后，移除 `Challenge__ScaryPotterIsCompleted`。回归检查批量砸罐和花瓶关卡正常通关。

- [ ] **官方解决非英文输入法拦截原生快捷键的问题后，移除重复的按键处理**
  - 2.0.2 的玉米炮字母键和卡槽数字键仍走 [`Board.KeyChar()`](docs/mod/internals/keyboard-input.md)。桌面端切换中英文输入法，检查原生快捷键能否单次触发、是否弹出候选框，以及切换焦点后文本框能否正常输入。
  - 原版能独立处理后，移除 [`KeybindHandler`](pgvztool/keybinds.py) 中多余的默认键转发、字符去重和输入法干预，保留自定义改键和修改器专用快捷键所需的逻辑。

- [ ] **等待维护者实测 Windows 控制台版断言日志过多时的卡顿**
  - 2.0.2 的 `Sexy.Debug.ASSERT(false)` 仍逐次打印调用栈。[`Debug__ASSERT`](pgvztool/hook.py) 目前跳过全部断言，原先记录的控制台卡死现象尚未在此版本实测。
  - 由维护者使用 [`Lawn.Console.exe`](docs/mod/user-guide/windows-console-game.md) 实测。适配新版本时等待维护者反馈，确认原版能正常处理大量日志后再移除此钩子，恢复断言诊断。

- [ ] **官方修复巨型坚果的滚动、命中和投影后，分别移除修改器的临时修复**
  - 更新游戏版本时，不加载修改器，在屋顶、月夜和高地从不同列放置[巨型坚果](docs/game-mechanics/plants/giant-wallnut.md)。确认它能沿坡面滚动、跨越高低地交界，并在途中正常撞击同行僵尸后，移除 [`_bowling_height_hook`](pgvztool/hook.py) 及相关逻辑。
  - 单独开启高级画面，检查屋顶和月夜中巨型坚果从斜坡滚到平坡时[影子是否始终跟随本体](docs/game-mechanics/plants/giant-wallnut.md#屋顶与月夜的投影)。确认官方修复后，移除 [`_bowling_shadow_hook`](pgvztool/hook.py) 及相关逻辑。
  - 若官方仅修复部分问题，保留仍需的修正，同步更新[回归测试](tests/test_giant_wallnut.py)和机制文档。

- [ ] **官方修复火爆辣椒清行时的掉落异常后，移除修改器的临时修复**
  - 2.0.2 中，火爆辣椒烧死入水或跃起的海豚骑士、入水的潜水僵尸时，[计算掉落位置可能触发空引用异常](docs/game-mechanics/zombies/burn-loot.md)。开启和关闭高级画面均可复现。
  - 更新游戏版本时，不加载修改器，在判定框尚未缓存的情况下复查这三个动作，确认清行、普通掉落和最后一只僵尸的通关奖励均正常。
  - 确认官方修复后，移除 [`Zombie__ApplyBurn`](pgvztool/hook.py) 中提前缓存判定框的逻辑，保留僵尸无敌判定和原版调用，同步更新[回归测试](tests/test_zombie_burn.py)和机制文档。

- [ ] **等官方实装植物好感度后，新增「一键满好感」功能**
  - 2.0.2 已支持[植物好感度](docs/game-mechanics/plants/zen-garden-potted-plants.md#植物好感度)的存读，但花园喂食和触摸互动尚未接入。
  - 官方实装后，核对支持好感度的植物种类和数值上限，再提供一键将所有适用植物的好感度设为上限的功能。用测试存档验证界面显示及重新载入后的数值。

- [ ] **等待官方修复休闲花园中巨型坚果盆栽无法选取的问题**
  - 早期版本中，休闲花园里只要存在巨型坚果盆栽，游戏就会崩溃。后来已不再出现，具体从哪个版本开始恢复正常尚不清楚。
  - 2.0.2 实测可以显示，但无法用手套或推车移动、出售或点击进入放大视角。[`GiveAllPottedPlants()`](pgvztool/cheat_actions.py) 继续排除 `GiantWallnut`，修改器不干预花园选取。
  - [离线核对养护工具](docs/game-mechanics/plants/zen-garden-potted-plants.md#巨型坚果的工具选取)时，普通水壶、肥料、杀虫剂、唱片机和巧克力也选不中巨型坚果。黄金水壶覆盖花盆或钻石水壶全场浇水时，结算可能因花盆索引为 `-1` 而越界。
  - 官方修复后，用测试存档复查移动、出售、点击放大、三种水壶及其他养护工具，以及夜间温室中左右朝向盆栽的保存和重新载入。

- [ ] **等待官方补全僵尸类型和魅惑僵尸类型卡片的费用**
  - 2.0.2 中两类卡片各有 15 种能正常[读取费用](docs/game-mechanics/zombies/zombie-seed-type-flags.md#5-原生费用表的不完整支持)，其余各 25 种仍会数组越界。临时补上费用后卡片会写入存档，玩家移除修改器后仍可能无法读档。
  - 在官方修复前，暂不新增涉及这两类卡片的功能。修复后，用测试存档确认不加载修改器也能正常读取两类卡片的费用、保存并重新载入，再考虑开发。

- [ ] **等待官方修复经典布局中魅惑僵尸卡面偏右下的问题**
  - 2.0.2 实测仍有偏移。复查时对照同种僵尸的[经典卡面缩放和偏移](docs/game-mechanics/zombies/zombie-seed-type-flags.md#经典布局中的卡面偏移)，暂不由修改器调整。

- [ ] **跟踪魅惑香蒲尖刺的帧伤特性**
  - 保留 2.0.2 的[原版行为](docs/game-mechanics/plants/hypno-cattail.md#无法魅惑目标时的帧伤)。若官方修复，验证后更新机制文档并记录变更。

## 已知问题（不计划修复）

- 「我是僵尸」系列关卡中，[手套放下植物时会生成普通僵尸](docs/game-mechanics/zombies/zombie-seed-type-flags.md#32-我是僵尸中的手套)，无法移栽植物。这类关卡很少需要移栽，保留原版行为。

## 待开发

## 待修复

- [ ] **某些关卡如坚果保龄球地狱模式里显示关卡信息文字反复横跳的问题**

## 待研究
