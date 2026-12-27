# 成就系统与僵尸击杀统计

根据 PGvZ 1.4.5 的反编译源码，游戏保留了成就判定、存档字段和界面，但正常流程无法授予成就。僵尸击杀数仍会独立累计。

## 僵尸死亡

`Lawn/Zombie.cs` 的 `DieNoLoot(bool giveAchievements)` 用这个参数控制两件事。

- 有玩家档案且僵尸来自非 UI 波次时，传入 `true` 会让 `mPlayerInfo.mZombiesKilled` 加一。这个计数由 `PlayerInfo` 单独存档。
- 僵尸类型为 `Gargantuar` 且 `mBoard` 存在时，传入 `true` 还会尝试授予 `CrashoftheTitan`（Crash of the Titan）。这项判定与击杀计数分别执行。

传入 `false` 会跳过上述两项，但仍会调用 `TrySpawnLevelAward()`。普通掉落由 `DieWithLoot()` 在调用 `DieNoLoot(true)` 后根据 `doLoot` 另行处理。

## 18 项成就的判定

按 `Sexy/AchievementId.cs` 的编号排列，名称沿用 `Sexy/Achievements.cs` 的原始键名。18 项都保留了条件判断和发奖调用。下表描述游戏何时尝试发奖。

| ID | 成就键 | 触发条件 | 判定位置 |
| ---: | --- | --- | --- |
| 0 | Home Lawn Security | 冒险模式第 50 关结算时，`mFinishedAdventure < 1`。 | `Board.CheckForPostGameAchievements` |
| 1 | Master of Mosticulture | 商店购买后，编号 0～53（豌豆射手至模仿者）全部通过 `HasSeedType`，且 `mShownAchievements[1]` 为假。 | `StoreScreen.PurchasePendingItem` |
| 2 | Better Off Dead | 在「我是僵尸-（无限）」中连过至少 10 轮（`mSurvivalStage >= 9`）。 | `Board.FadeOutLevel` |
| 3 | China Shop | 在「花瓶终结者(无限)」中连过至少 15 轮（`mSurvivalStage >= 14`）。 | `Board.FadeOutLevel` |
| 4 | Beyond the Grave | 更新通关档案时，小游戏页奖杯数恰好为 20。 | `LawnApp.UpdatePlayerProfileForFinishingLevel` |
| 5 | Crash of the Titan | 巨人僵尸死亡，`giveAchievements` 为真且棋盘存在。红眼巨人僵尸和机械巨人僵尸不计。 | `Zombie.DieNoLoot` |
| 6 | Soil Your Plants | 种下普通豌豆射手后，静态计数 `mPeashootersPlanted >= 10`。试玩模式另走解锁提示。 | `Board.AddPlant` |
| 7 | Explodonator | 一颗樱桃炸弹让至少 10 只僵尸新进入死亡或濒死状态。排除「小小大僵尸」、冒险第 25 关和快速游戏第 25 关。 | `Plant.DoSpecial` |
| 8 | Close Shave | 结算时没有剩余可用割草机。普通屋顶还要求买过屋顶清洁车，另排除「僵尸迷阵」和「僵尸迷阵 旋风」。 | `Board.FadeOutLevel`、`AwardCloseShave` |
| 9 | Shopaholic | 商店购买后累计消费 `mMoneySpent >= 2500`，按界面金额为 25,000。 | `StoreScreen.PurchasePendingItem` |
| 10 | Nom Nom Nom | 结算时只种过向日葵、坚果、大嘴花中的植物，不要求三种都种。 | `Board.FadeOutLevel` |
| 11 | No Fungus Among Us | 夜间场景结算时未种过 `IsFungus` 认定的蘑菇，浓雾也算夜间。 | `Board.FadeOutLevel` |
| 12 | Dont Pea in the Pool | 泳池、浓雾或大泳池结算时，未种过豌豆射手、寒冰射手、双发射手、三线射手、裂荚射手、机枪射手。 | `Board.FadeOutLevel` |
| 13 | Grounded | 屋顶场景结算时未种过卷心菜投手、玉米投手、西瓜投手或冰西瓜。 | `Board.FadeOutLevel` |
| 14 | Good Morning | 仅限白天草地（`Num1Day`），结算时只种过 `IsFungus` 认定的蘑菇和咖啡豆。 | `Board.FadeOutLevel` |
| 15 | Popcorn Party | 同一棋盘上，按玉米加农炮炮弹落地前后的存活数量差计算，累计消灭至少 2 只巨人僵尸或红眼巨人僵尸，可分多炮。 | `Projectile.UpdateLobMotion` |
| 16 | Roll Some Heads | 坚果保龄球系列中同一颗普通坚果累计撞击至少 5 次。首次冒险前 10 关不计，不要求击杀。 | `Plant.UpdateBowling` |
| 17 | Disco is Undead | 舞者僵尸开始啃咬未被禁用的魅惑菇，此时尚未检查魅惑是否成功。 | `Zombie.EatPlant` |

### 判定细节

- **结算范围**。第 8、10～14 项共用 `FadeOutLevel` 的分支，排除花瓶终结者、我是僵尸、快速游戏、传送带和「打僵尸」关卡。判定发生在换轮处理之前，生存模式中途也能触发。
- **种植记录**。第 6、10～14 项由 `Board.AddPlant` 按种下时的类型统计，模仿者按目标类型算。铲掉植物不会撤销记录。第 6 项的计数为静态字段，随棋盘存读档，`InitLevel` 没有将其清零，不能理解为一局内同时存在 10 株。
- **蘑菇范围**。`Board.IsFungus` 只认小喷菇、阳光菇、大喷菇、魅惑菇、胆小菇、寒冰菇、毁灭菇、磁力菇、海蘑菇和忧郁菇。火蘑菇不在其中。
- **商店提示**。第 1 项即使发奖失败也会设置 `mShownAchievements[1] = true` 并触发戴夫对白。这个标记只说明提示已经处理。

## 发奖流程

- `Board.GrantAchievement()` 将请求转给 `Sexy/ReportAchievement.cs` 的 `GiveAchievement()`。没有已登录玩家或成就集合尚未加载时，它会返回 `false`。`Initialise()` 为空，没有注册启动成就加载的登录回调。即使走到平台发奖步骤，`Microsoft.Xna.Framework.GamerServices/SignedInGamer.cs` 的 `DoAwardAchievement()` 也是空方法。
- `PlayerInfo` 保存 18 项获得标记 `mEarnedAchievements` 和展示标记 `mShownAchievements`。`UpdateAchievementInfo()` 从平台条目的 `IsEarned` 更新获得标记，缺少条目时写入 `false`。这条同步路径不会用本地标记创建平台条目。
- 结算时 `LawnApp.CheckForGameEnd()` 把成就检查结果重新设为 `false`。`AwardScreen` 构造函数也直接把 `theShowAchievements` 设为 `false`，跳过按获得和展示标记生成奖励列表的代码。

本地留存的 10 个版本（1.0.1 至 1.4.5）中，`ReportAchievement.Initialise()` 均为空，`AwardScreen` 均强制关闭成就展示。现有源码无法证明 PGvZ 曾经开放过成就功能。

## 从调试页查看成就页

回到主菜单，关闭弹窗，等菜单动画结束。在修改器网页「调试」页整段发送以下代码，再切回游戏。代码借用「更多玩法」的返回逻辑，将主菜单移动到游戏自带的成就滚动页，不修改成就数据。

```python
import Lawn
from pgvz import GetLawnApp, script_manager, ScriptRunMode

def achievement_page(show=True):
    def once():
        app = GetLawnApp()
        menu = app.mGameSelector
        if (app.mGameScene != Lawn.GameScenes.Menu or menu is None
                or app.mPlayerInfo is None or app.mBoard is not None
                or app.GetDialogCount() or menu.mSlideCounter):
            return
        if show:
            page = menu.mAchievementsScrollWidget
            menu.SwitchToMoreGames()
            page.SetDisabled(False)
            page.ScrollToMin(False)
            menu.SlideTo(-page.mX, -page.mY)
        else:
            menu.SwitchToMain()
        yield

    script_manager.Register(once, runmode=ScriptRunMode.GLOBAL)

achievement_page()
```

上下拖动浏览。等动画结束后，在同一调试页发送 `achievement_page(False)` 返回主菜单。成就页顶部自带的返回图案会触发编号 118，PGvZ 1.4.5 将它用于打开 `ChallengePage.Limbo`。

## 成就页如何判断图标亮暗

`GameSelector` 创建了成就页，但禁用了它的滚动控件。即使强制进入，`AchievementsWidget.Draw()` 也只查询 `Achievements.GetAchievementItem((AchievementId)j)`。它既不读取玩家档案的两个数组，也不检查条目的 `IsEarned`。

| 平台列表中的同键条目 | 成就页绘制行为 |
| --- | --- |
| 不存在（正常流程） | 将图标透明度设为 100/255。即使存档已标记获得，也仍然变暗。 |
| 存在，未获得 | 跳过变暗处理。 |
| 存在，已获得 | 同样跳过变暗处理，没有额外的已获得标记。 |

此外还有两处映射问题。

- **标题**。`AchievementsWidget` 只循环下标 0～12。对照 `GameConstants.AchievementInfo`，只有第 0 项的标题与同下标成就键相符。例如下标 5 查询 Crash of the Titan，标题却是 Roll Some Heads。编号 13～17 的获得状态根本不会被查询。
- **图片**。`GameConstants.AchievementInfo` 使用 10223～10235。`AtlasResources.GetImageInAtlasById` 在 1.4.5 中把这些编号映射到了其他素材，例如 10228 是旗帜进度条部件。成就图标实际位于 10005～10017。
