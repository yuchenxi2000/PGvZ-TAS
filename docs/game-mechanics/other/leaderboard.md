# 排行榜与僵尸堆

根据 PGvZ 1.4.5 的反编译源码，`LawnApp.ShowLeaderboardScreen()` 切换到 `GameScenes.Leaderboard` 并创建独立的 `LeaderboardScreen`。主菜单仍保留 `GameSelectorButtons.Leaderboards`（110）的点击处理，但未找到对应按钮的创建和添加代码。

## 从修改器调试页查看僵尸堆

回到游戏主菜单，关闭弹窗，等菜单动画结束。修改器显示「可操作」后，在「调试」页的「输入 Python 代码」中粘贴以下代码，点击「发送代码」，再切回游戏窗口。

```python
import Lawn
from pgvz import GetLawnApp, script_manager, ScriptRunMode

pile_status = "等待游戏更新"

def open_zombie_pile():
    global pile_status
    app = GetLawnApp()
    menu = app.mGameSelector
    if (app.mGameScene != Lawn.GameScenes.Menu or menu is None
            or app.mPlayerInfo is None or app.mBoard is not None
            or app.GetDialogCount() or menu.mSlideCounter):
        pile_status = "请回到主菜单，关闭弹窗，等动画结束后重新发送"
        return
    try:
        menu.ButtonDepress(110)
        pile_status = "已打开，累计击杀 {}".format(app.mPlayerInfo.mZombiesKilled)
    except Exception as exc:
        pile_status = str(exc)
        if app.mGameSelector is None:
            app.KillLeaderboardScreen()
            app.ShowGameSelector()
    yield

_pile_task = script_manager.Register(open_zombie_pile, runmode=ScriptRunMode.GLOBAL)
```

脚本在游戏主线程模拟点击排行榜按钮，只执行一次。调试页显示发送成功时，游戏可能还没更新。切回游戏后如果没有跳转，在同一调试页单独发送 `pile_status` 查看结果。

进入后上下拖动查看僵尸堆，点击左下角的返回按钮回到主菜单。脚本不修改击杀数。僵尸堆至少有一层且首次显示引导箭头时，游戏会把档案中的 `mSeenLeaderboardArrow` 设为真。

三个排行榜按钮的图标贴图坐标有误，平移图标即可与背景对齐。

## 本地击杀数决定僵尸堆高度

`LeaderboardScreen` 把 `ZombiePileWidget` 放进纵向滚动控件，初始位置在底部。僵尸堆读取存档中的 `mZombiesKilled`，即 [`Zombie.DieNoLoot` 中受 `giveAchievements` 控制的击杀数](achievements.md)。每满 125 只增加一层，最多 200 层。达到 25,000 只后堆高封顶，击杀计数仍可增加。

| 累计击杀 | 层数 | 开始绘制的场景物件 |
| ---: | ---: | --- |
| 625 | 5 | 第一朵黄云 |
| 5,625 | 45 | 飞机 |
| 10,625 | 85 | 卫星 |
| 13,750 | 110 | 月亮 |
| 17,500 | 140 | 宇航员 |
| 25,000 | 200 | 黑洞 |

## 排行榜数据

页面有三个榜单按钮。点击后由 `ShowLeaderboardDialog()` 打开排名列表。

| 榜单 | 本地记录 | 更新条件 |
| --- | --- | --- |
| 累计击杀 | `mZombiesKilled` | 符合击杀统计条件的僵尸死亡 |
| 「花瓶终结者(无限)」 | `mVasebreakerScore` | 失败时取历史最高值和本次已通过轮数的较大值 |
| 「我是僵尸-（无限）」 | `mIZombieScore` | 同上 |

本地记录能随玩家档案保存。在线榜单依赖 `Microsoft.Xna.Framework.GamerServices`，其中 `LeaderboardReader.BeginRead()` 和 `LeaderboardWriter.GetLeaderboard()` 都直接抛出 `NotImplementedException`。没有已登录的平台玩家时，读写请求会提前返回。排名弹窗不会用本地存档生成替代排名。
