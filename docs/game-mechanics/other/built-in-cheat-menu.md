# 内置作弊菜单

悬浮窗、控件事件与无冷却种植依据本地 PGvZ 1.4.5 源码和 PC 实测核对。可见控件和速度档位已按 1.4.5 构造函数复核。

本文记录游戏原生行为。加载 PGvZ-TAS 后，悬浮 `+` 直接展开修改器面板，原版菜单入口和高度调整按钮不再显示。见[游戏内修改器与网页同步](../../mod/internals/cheat-gui-protocol.md#游戏内修改器与网页同步)。

选项里的作弊菜单开关由 `NewOptionsDialog.CheckboxChecked(12)` 处理。打开时创建 `ZBCheatDialog`，初始缩成屏幕左侧的悬浮 `+`；点击可展开，拖动可挪位置。展开后底部的 `+`、`−` 每次调整面板高度 100，最小化按钮将面板缩回悬浮 `+`。在选项里关闭菜单会移除并释放面板，已生效的钩子、设置与全局速度仍保留。

## 拖动标题时的按钮布局

点击顶部骷髅会命中 `LawnDialog.MouseDown()` 的标题拖动区。`Dialog.MouseDrag()` 调用 `Widget.Move()`，即使位置没有变化也会进入 `ZBCheatDialog.Resize()`，把最小化按钮移到 `(95, mHeight - 70)`，宽度改为 `mWidth - 200`。因此只检查外窗位置和尺寸会漏掉这次重排。游戏内修改器在刷新时单独核对该按钮的坐标和尺寸。

## 原版功能对照

按 `ZBCheatDialog` 构造函数实际添加到 `mPanel` 的控件核对。仅在事件处理函数中存在、没有界面入口的功能不计入。

| 原版控件 | 游戏内修改器入口 |
| --- | --- |
| 自动收集资源、无冷却种植、房主无敌、后台运行 | 第 1 页「常用修改」。安卓将「后台运行」换为「去除立绘遮挡」。 |
| 速度控制 `0.25×`、`0.5×`、`1×` | 第 6 页「关卡与速度」的全局速度。另有独立的关卡速度快捷档。 |
| 跳关功能、直接过关 | 第 6 页「直接过关」。原版圆形按钮只负责启用过关按钮，修改器直接提供过关操作，沿用自身的关卡结算逻辑。 |
| 放大模式 | 第 3 页「场地放置」的轻松放置模式中选择「放大模式」。 |

## 悬浮窗与控件事件

`NewOptionsDialog.CheckboxChecked(12)` 将菜单设为 290 × 450，加入 `WidgetManager` 并置顶，再调用 `ButtonDepress(1000)` 缩成 45 × 50，最后存入 `LawnApp.mCheatHoverDialog`。取消勾选时依次调用 `RemoveWidget()` 和 `Dispose()`，没有清空该字段。只检查引用是否为空无法判断菜单是否仍在使用。

悬浮 `+` 由 `ZBCheatDialog.Draw()` 直接绘制。按下时 `MouseDown()` 记录原矩形，拖出该范围时 `MouseDrag()` 清除记录。松手时 `MouseUp()` 检查拖动状态和矩形记录，满足条件才恢复窗口大小并重新挂上 `mScroll` 和底部按钮。底部的 `+` 和 `−` 才是独立按钮，编号 1001 和 1002。放大草坪时，`Update()` 负责隐藏整个窗口。

展开后应抓住顶部的骷髅图案拖动。`LawnDialog.MouseDown()` 只在顶部居中的 `IMAGE_DIALOG_HEADER` 矩形内启动拖动。PC 经典布局实测该区域高 51 个逻辑像素，按住下方的标题文字无法拖动。

`Sexy.ScrollWidget` 只接收一个内容控件，原菜单用纵向 `Lawn.StackPanel` 作为 `mPanel`。切换整页时要先移除旧内容，再添加新内容。原地调整行数时，`StackPanel.RefreshSize()` 计算非空面板的宽高，`Resize()` 排列子控件，`ScrollWidget.ClientSizeChanged()` 更新滚动范围。

滚动容器会先把按下事件交给子控件，等移动超过滚动阈值后才取消点击。两种控件的响应时机不同。

- `Sexy.Checkbox.MouseDown()` 立即翻转状态并通知 `CheckboxChecked()`。从勾选框上开始滑动也可能触发开关。回填状态用 `SetChecked(value, false)` 可跳过通知。
- `Lawn.ToggleButton` 沿用 `Sexy.ButtonWidget` 的松手确认逻辑，滚动取消点击后不会触发 `ButtonDepress()`。它需要监听者调用 `SetToggled()` 更新显示。`MakeNewButton()` 默认还将选中图用于悬停和按下，使用勾选图标时要区分悬停和真实选中状态。

## 展开修改器时的战斗暂停

PGvZ 1.4.5 的空格键和战斗暂停按钮切换 `Board.mManualPaused`。`Board.Update()` 在该标记生效时仍更新光标和收取中的掉落物，随后在推进关卡逻辑前返回。原生弹窗使用另一套状态，`Board.Pause(bool)` 控制 `mPaused`，还会处理音效和音乐。

`LawnApp.MakeNewBoard()` 将关卡控件置于底层，战斗可能先于悬浮窗更新。PGvZ-TAS 在 `ZBCheatDialog.MouseUp()` 挂好展开控件后和 `ButtonDepress(1000)` 移除控件后立即同步暂停。面板只记录自己暂停的 Board 的弱引用，收起或从控件管理器移除时仅解除同一关卡的这次暂停。展开期间继续检查场景，避免把暂停带进结算或生存换轮。

## 自动收集资源

通过 `DynamicHookGen.On.Lawn.Coin.Update` 挂钩每个掉落物的更新。先执行原方法，再检查掉落物是否属于某个 `Board`、类型是否在收集名单内、是否尚未进入收集状态。满足条件就调用 `PlayCollectSound()` 和 `Collect()`，走游戏原有的收集动画、入账或物品领取流程。名单包括四种阳光（`Sun`、`Smallsun`、`Largesun`、`Tinysun`）、银币、金币、钻石、植物礼盒和巧克力。冒险首周目第 1 关还会更新收集提示。

原版切换时写入 `PlayerInfo.mCoinAutoCollect` 并保存玩家配置。加载玩家资料时，`LawnApp.mPlayerInfo` 的 setter 尝试恢复原生钩子。

加载 PGvZ-TAS 后，模组卸下原生自动收集钩子，阻止切换玩家时重新启用。第 1 页及网页的「自动收集」共同控制 `auto_collector`，其开关写入[修改器设置文件](../../mod/internals/cheat-gui-protocol.md#修改器设置文件)。

## 无冷却种植

打开时先调用当前卡槽的 `SeedBank.RefreshAllPackets()`，刷新正在冷却的卡片。随后挂钩 `SeedPacket.WasPlanted()` 和 `SeedPacket.SetPacketType()`，覆盖用卡后的冷却与设置卡种时的初始冷却。两处钩子都先运行原逻辑，再对原逻辑标为 `mRefreshing` 的卡片调用 `Activate()`。

`Activate()` 只将 `mActive` 设为 `true`。卡片可立即使用，即使 `mRefreshing` 仍为真。`CanPickUp()` 仍检查阳光和种植要求，落地流程仍按玩法扣费。传送带用卡后移除卡片的逻辑也照常执行。

勾选状态切换的是 `EnableNoCoolDownPlanting`，但菜单每次新建时用 `mApp.mEasyPlantingCheat` 初始化这个复选框。重新创建菜单后，勾选显示可能与实际钩子状态不同。

游戏内修改器与网页的 `CheatOption.noCooldown` 共用原生 `EnableNoCoolDownPlanting` 属性。关闭后，已激活的卡片仍可用，下一次使用后恢复正常冷却。`CheatOption.freePlant` 通过 `Plant.GetCost()` 和 `Board.GetCurrentPlantCost()` 独立将费用设为零。

这两个开关都不改写游戏调试字段 `mEasyPlantingCheat`。该字段会让 `SeedPacket.MouseDown()` 和 `CanPickUp()` 跳过卡片激活、阳光和升级前置检查，点击卡片时也会跳过辣椒封印检查。普通卡槽放置和“我是僵尸”放置流程会跳过扣费。`Board.CanPlantAt()` 会放宽空格的升级植物限制，玉米加农炮仍须通过两格位置检查。

## 房主无敌

用钩子替换 `Board.ZombiesWon(Zombie)`。若有触发判负的僵尸，就对该僵尸调用 `DieNoLoot(giveAchievements: false)`。普通僵尸越过左边界时因此会死亡，玩家不会进入原生失败流程。植物、房屋相关对象和其他单位的生命值照常处理。

该钩子也拦截没有具体僵尸的 `ZombiesWon(null)` 调用。例如僵尸水族馆僵尸耗尽或玉米轮盘赌达到失败条件时，这次判负会被跳过，调用前已经发生的玩法状态变化仍然有效。

PGvZ-TAS 加载时关闭原生房主无敌钩子，改由 `Board__ZombiesWon` 读取 `cheat_option.wontLose` 执行上述判负拦截。

## 后台运行

修改 `Main.RunWhenLocked`。窗口失活时，`Main.Update()` 仍可调用 `UpdateApp()`，`LawnApp.LostFocus()` 也会跳过自动打开暂停对话框。输入仍只在窗口激活时处理。该开关能覆盖游戏自己的失焦检查，实际运行仍取决于系统是否继续调度游戏更新。

原版菜单切换时写入 `PlayerInfo.mRunWhileLocked` 并保存玩家配置。模组在 `CheatOption.runBackground` 中设置 `Main.RunWhenLocked`，窗口失焦时再应用一次，避免切换玩家后丢失设置。

PGvZ-TAS 单独处理[窗口焦点与音频](window-focus-audio.md)。开启「后台运行」后，游戏在失焦期间继续更新并照常播放音乐和音效。

## 速度控制

`ChangeGameSpeed()` 写入全局的 `gFastMo`、`gSlowMo` 和 `gFastSlowMoNum`，并更新面板文字。[`LawnApp.UpdateFrames()` 的速度控制](speed-control.md)会在慢速档按计数器跳过部分应用更新。

原生速度标签在面板构造和 `ChangeGameSpeed()` 中使用 `GetGameSpeedString()` 生成文字。原生 `Update()` 不刷新这个标签。

| 按钮 | 实现 |
| --- | --- |
| `0.25x` | 打开 `gSlowMo`，分频值设为 4，每 4 次外层更新执行 1 次应用更新。 |
| `0.5x` | 打开 `gSlowMo`，分频值设为 2，每 2 次外层更新执行 1 次应用更新。 |
| `1x` | 关闭两个全局快慢速标志并把 `gFastSlowMoNum` 置 0，恢复每次外层更新执行 1 次应用更新。 |

## 跳关功能

允许跳关时，圆形按钮切换 `EnableSkipLevel`，开启后才显示并启用“直接过关”。`LawnApp.PreNewGame()` 在设置游戏模式后检查资格。冒险仅限首次通关前，内置五种无尽生存、休闲花园、智慧树、「花瓶终结者(无限)」、「我是僵尸-（无限）」、「购买完整版」`Upsell`、「巨人之怒1」至「巨人之怒3」 和「奇人异尸」 禁用；判定为禁用时也会关闭 `EnableSkipLevel`。

点击“直接过关”时，若当前有 `Board`，生存玩法先将 `Challenge.mSurvivalStage` 写成 5（轮次从 0 编号）。然后调用 `RemoveAllZombies()` 清理仍活着的僵尸，调用 `FadeOutLevel()` 进入原生结算，最后把 `mBoardFadeOutCounter` 设为 200。正常淡出路径倒计时归零时设置 `mLevelComplete`，随后由 `LawnApp.CheckForGameEnd()` 处理进度和场景切换。

固定轮次 5 依赖原生终轮判断。创意有限生存只有 `mSurvivalStage == mStages - 1` 才算终轮，创意无尽生存始终没有终轮；在允许点“直接过关”的相应创意生存中，仍可能走到换轮流程。

## 放大模式

按钮仅在 `Board.CanSelectGridFocus` 允许时可用。点击后全局速度恢复为 1×，调用 `Board.SelectGridFocus()` 进入放大镜选格状态，最小化菜单并把焦点交回关卡。点中有效格子后，镜头以该格中心平滑放大，放大和恢复期间隐藏悬浮菜单。再次点击或按 Esc／返回恢复原相机位置与缩放，全局速度保持 1×。详见[草坪格子放大模式](grid-focus.md)。

## 反编译源码导航

| 路径 | 入口 |
| --- | --- |
| `Lawn/NewOptionsDialog.cs` | `CheckboxChecked(12)` 创建或移除悬浮菜单。 |
| `Lawn/ZBCheatDialog.cs` | 构造函数、`CheckboxChecked()`、`ButtonDepress()`、`DoCheckGameModeCanSkipLevel()`。 |
| `Lawn/Coin.cs`、`Lawn/SeedPacket.cs`、`Lawn/SeedBank.cs` | 收集路径、卡片状态、卡槽刷新。 |
| `Lawn/Board.cs`、`Lawn/Challenge.cs`、`Lawn/Zombie.cs` | 判负入口及其调用点、结算、镜头聚焦。 |
| `Lawn/LawnApp.cs`、`Sexy/Main.cs` | 玩家配置恢复、全局更新、失焦、关卡结算。 |
