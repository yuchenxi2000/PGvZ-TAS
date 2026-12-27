# 其他隐藏界面与弹窗

本文按 PGvZ 1.4.5 的界面创建、按钮注册和调用路径整理。没有正常入口指玩家通过常规菜单、通关流程和默认按键无法到达。以下是代码核查结果，未实机验证强制打开后的表现。

[成就页](achievements.md)、[排行榜与僵尸堆](leaderboard.md)和 [GameSelector 隐藏的旧版选关界面](game-selector-legacy-pages.md)另有记录。

## 独立的 Limbo 挑战页

`LawnApp.ShowChallengeScreen(ChallengePage.Limbo)` 会打开独立的 `ChallengeScreen`，使用当前挑战页的网格布局。旧版益智页里的「杂项」则由 `MiniGamesWidget` 绘制横向卡片。

- `GameSelector` 创建了编号 118、文字为 `QUICK` 的按钮 `mChallengePageLimboButton`，但没有把它加入菜单。处理编号 118 的代码仍会关闭主菜单并打开 Limbo 页。
- `AchievementsWidget.MouseUp()` 在点击成就页顶部返回图案时也会触发编号 118。成就页本身没有正常入口。
- `ChallengeScreen` 内部还有一个编号 3002 的 `Limbo Page` 分页按钮。`ShowPageButtons()` 要求开启 `mTodCheatKeys`，默认隐藏。

`ChallengeScreen.gChallengeDefs` 中共有 6 条 Limbo 定义。下表的行、列从 0 开始。

| 模式编号 | GameMode | 行 | 列 |
| --- | --- | --- | --- |
| 41 | `ChallengeIce`（急冻先锋） | 1 | 1 |
| 42 | `ChallengeZenGarden`（休闲花园） | 1 | 2 |
| 48 | `ChallengeSquirrel`（松鼠） | 2 | 3 |
| 49 | `TreeOfWisdom`（智慧树） | 2 | 4 |
| 70 | `Upsell`（购买完整版） | 3 | 4 |
| 71 | `Intro`（介绍） | 2 | 3 |

`ChallengeSquirrel` 和 `Intro` 的按钮坐标重合，6 条定义只占 5 个位置。隐藏的是这个入口集合，其中休闲花园、智慧树和「介绍」（开场动画）都有其他正常入口。

另一个枚举值 `ChallengePage.Challenge2` 的关卡已并入普通小游戏页。`UpdateButtons()` 在显示 `Challenge` 时也显示这些按钮，布局时将它们下移 4 行。

## 旧版跳关弹窗

`LawnApp.DoCheatDialog()` 创建编号 35 的 `CheatDialog`。标题为 `CHEAT`，提示为 `Enter New Level:`。它有独立的关卡输入框和错误提示框，与[内置作弊菜单](built-in-cheat-menu.md)的 `ZBCheatDialog` 分开实现。

`Board.KeyChar()` 保留了小写 `l` 快捷键，但只有 `mTodCheatKeys` 或 `mIsCheatDown` 为真时才会进入相应分支。前者默认关闭，`ZBCheatDialog.CheckboxChecked()` 虽保留编号 7 的处理逻辑，界面却没有创建这项复选框。后者没有找到置为真的代码。

**确认输入会修改存档。** `CheatDialog.ApplyCheat()` 设置关卡和冒险通关次数，并调用 `WriteCurrentUserConfig()`。`FinishCheatDialog()` 随后重新开局。

## 试玩演示和注册提示

| 界面或流程 | 保留的内容 | 正常无法进入的原因 |
| --- | --- | --- |
| 试玩演示 `GameMode.Upsell` | `CutScene.UpdateUpsell()` 按戴夫对白切换泳池、浓雾和屋顶场景，最后显示菜单和购买按钮。 | `PreNewGame()` 中切换到该模式的分支要求试玩状态，另一个入口在 Limbo 页。 |
| 跳过教程提示（58） | 首轮冒险前 3 关且已有完成教程记录时，可以选择继续或跳至第 4 关。 | `PreNewGame()` 还要求处于试玩状态。 |
| 注册提示（5）和注册码错误提示（9） | `DoNeedRegisterDialog()` 创建带注册、退出按钮的弹窗，`DoRegisterError()` 创建无效注册码提示。 | `NeedRegister()` 固定返回 `false`，`DoRegister()` 为空，未找到调用错误提示的代码。 |

`Sexy.Main` 启动时关闭 `Guide.SimulateTrialMode`，首次更新时用 `Guide.IsTrialMode` 刷新试玩状态。当前的 `Guide` 实现中没有把实际试玩标志置为真的代码。

## 只剩部分实现的界面

- **独立购买页 `UpsellScreen`（54）** 与上面的试玩演示各自实现。`LawnApp.ShowUpsellScreen()` 能创建带返回和购买按钮的全屏弹窗，但未找到调用方。`DoUpsellScreen()`、页面的 `Draw()` 和推进戴夫对白的方法都是空的。返回按钮没有处理动作，购买最终调用空的 `Guide.ShowMarketplace()`。
- **其他游戏推荐列表 `MoreGamesListWidget`** 保留了木牌、图片和链接字段。`GameSelector` 把列表放进滚动容器，却没有把容器加入菜单。`LoadGames()` 为空，未找到 `AddRow()` 调用，点击也不会打开链接。当前「更多玩法」使用独立的模式按钮。

主菜单左侧的画廊按钮仅弹出 `ART_GALLERY_COMING_SOON` 提示，未找到独立画廊页面的实现。
