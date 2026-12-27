# GameSelector 隐藏的旧版选关界面

PGvZ 1.4.5 的主菜单 `GameSelector` 里仍保留小游戏、益智、生存和额外关卡四个旧版选关界面。它们共用 `MiniGamesWidget`，可以横向滚动浏览关卡卡片。现在从「更多玩法」点击这四个按钮时，游戏会关闭主菜单，通过 `ShowChallengeScreen()` 打开独立的 `ChallengeScreen`，因此从常规入口看不到旧版界面。

## 四个旧版选关界面

| 界面 | GameSelector 内嵌入口 | 旧版列表的特点 | 当前入口对应的 ChallengePage |
| --- | --- | --- | --- |
| 小游戏 | `SwitchToMiniGames()` | 按存档解锁进度显示最多 20 张卡片，已通关的带奖杯，未全部解锁时末尾还有一张带锁的卡片。 | `Challenge` |
| 益智 | `SwitchToPuzzle()` | 可切换「我是僵尸」「花瓶终结者」和「杂项」（Limbo）。 | `Puzzle` |
| 生存 | `SwitchToSurvival()` | 按生存关卡定义生成列表，`GetImageForSurvival()` 只为前 11 张卡片提供缩略图。 | `Survival` |
| 额外关卡 | `SwitchToCreativeLevel()` | 使用 `MiniGameMode.Extra`，固定显示 11 个关卡。 | `Extra` |

点击已解锁卡片时，`MiniGamesStageSelected()` 会启动对应关卡。点击返回按钮会回到「更多玩法」，再从那里点击同一模式就会进入当前的独立选关页。

## 从调试页查看旧版界面

回到游戏主菜单，关闭弹窗，等菜单动画结束。修改器显示「可操作」后，在「调试」页发送下面的函数定义。同一次游戏会话中只需定义一次。

```python
import Lawn
from pgvz import GetLawnApp, script_manager, ScriptRunMode

def open_old(page):
    global old_status
    old_status = "等待游戏更新"

    def once():
        global old_status
        app = GetLawnApp()
        menu = app.mGameSelector
        if (app.mGameScene != Lawn.GameScenes.Menu or menu is None
                or app.mBoard is not None or app.mPlayerInfo is None
                or app.GetDialogCount() or menu.mSlideCounter
                or menu.mQuickplaySlideCounter):
            old_status = "请回到主菜单，关闭弹窗，等动画结束后重试"
            return
        try:
            if page == "小游戏":
                menu.SwitchToMiniGames()
            elif page == "益智":
                if not app.mPlayerInfo.mHasUnlockedPuzzleMode:
                    old_status = "当前存档尚未解锁益智模式"
                    return
                menu.MoveToQuickplay(False, Lawn.GameSelectorButtons.IZombie)
            elif page == "生存":
                if not app.HasFinishedAdventure():
                    old_status = "当前存档尚未通关冒险模式"
                    return
                menu.SwitchToSurvival()
            elif page == "额外":
                menu.SwitchToCreativeLevel()
            else:
                old_status = "请填写小游戏、益智、生存或额外"
                return
            old_status = "已切换到" + page
        except Exception as exc:
            old_status = str(exc)
        yield

    script_manager.Register(once, runmode=ScriptRunMode.GLOBAL)
```

每次单独发送一条命令，再切回游戏窗口让主线程执行。点击页面上的返回按钮回到「更多玩法」，等动画结束后即可发送下一条。如果未跳转，在同一调试页单独发送 `old_status` 查看原因。

| 命令 | 打开的界面 |
| --- | --- |
| `open_old("小游戏")` | 小游戏选关页，显示当前存档已解锁的关卡。 |
| `open_old("益智")` | 益智选关页，默认选中「我是僵尸」。需要已解锁益智模式。 |
| `open_old("生存")` | 生存选关页。需要通关冒险模式。 |
| `open_old("额外")` | 额外关卡选关页。 |

代码只切换菜单，不修改解锁进度。益智入口传入具体分类 `IZombie`，因为 `MoveToQuickplay()` 收到 `GameSelectorButtons.Puzzle` 时不会切换页面。

## 示例：快速游戏通关后进入旧版小游戏页

从修改器进入任意快速游戏关卡（`Quickplay1` 至 `Quickplay50`）并通关，也能看到旧版小游戏列表。`LawnApp.CheckForGameEnd()` 在快速游戏结算时调用 `ShowGameSelectorQuickPlay(false)`。这个重载默认传入 `GameSelectorButtons.MiniGames`，因此 `GameSelector.MoveToQuickplay()` 总会调用 `SwitchToMiniGames()`，与刚通关的关号无关。本地留存的 10 份反编译源码（1.0.1 至 1.4.5）均保留了这条路径。

## 用 QuickPlayWidget 预览冒险模式的 50 关

游戏还保留了单独的冒险关卡列表 `QuickPlayWidget`。1.4.5 源码中没有找到调用 `AddLevel()` 填充这份列表的地方。名称相似的 `PopulateQuickPlayWidget()` 实际上调用的是 `mMiniGamesWidget.SwitchMode()`。

主菜单已经把 `mQuickplayWidget` 放进专用的横向滚动容器 `mQuickplayScrollWidget`。`ScrollWidget.AddWidget()` 只接受第一个内容控件，所以后续把它添加到已有小游戏列表的容器时不会生效。下面的代码借用旧版小游戏页的背景、切换动画和返回按钮，把小游戏列表换成填好关号的专用容器。`SizeToFit()` 更新卡片总宽度，`Resize()` 让滚动容器重新计算可滚动范围。

在主菜单等动画结束，关闭弹窗后将以下代码整段发送到调试页，再切回游戏。此示例可独立执行。

```python
import Lawn
from pgvz import GetLawnApp, script_manager, ScriptRunMode

quick_status = "等待游戏更新"

def preview_quickplay():
    global quick_status
    app = GetLawnApp()
    menu = app.mGameSelector
    if (app.mGameScene != Lawn.GameScenes.Menu or menu is None
            or app.mPlayerInfo is None or app.mBoard is not None
            or app.GetDialogCount() or menu.mSlideCounter
            or menu.mQuickplaySlideCounter):
        quick_status = "请回到主菜单，关闭弹窗，等动画结束后重试"
        return
    try:
        cards = menu.mQuickplayWidget
        scroll = menu.mQuickplayScrollWidget
        old = menu.mMiniGamesScrollWidget

        cards.Clear()
        for level in range(1, 51):
            cards.AddLevel(level)
        cards.SizeToFit()
        scroll.Resize(old.mX, 10, old.mWidth, cards.mHeight)
        scroll.ScrollToMin(False)

        menu.SwitchToMiniGames()
        menu.AddWidget(scroll)
        menu.RemoveWidget(old)
        quick_status = "已填入 50 关"
    except Exception as exc:
        quick_status = str(exc)
    yield

_quick_task = script_manager.Register(preview_quickplay, runmode=ScriptRunMode.GLOBAL)
```

左右拖动查看关卡缩略图，点击返回按钮回到「更多玩法」。若未切换，在调试页单独发送 `quick_status` 查看原因。列表只保留在当前主菜单实例中。

实机预览时，关卡缩略图的背景会超出卡片边框。

点击卡片会实际启动关卡。`QuickPlayStageSelected()` 将关号 1～50 换算为模式编号 72～121（`Quickplay1` 至 `Quickplay50`），通关后按上例回到旧版小游戏列表。

主菜单中其他隐藏页面的记录见[成就页](achievements.md)和[排行榜与僵尸堆](leaderboard.md)。
