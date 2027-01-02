# 战斗界面道具布局

依据本地 PGvZ 2.0.2 Windows 版反编译源码。下文使用 Board 局部界面坐标，加上 `Board.mX/mY` 即得到游戏逻辑屏幕坐标。

## 原生道具的位置入口

| 道具 | 矩形入口 | 原生调用方 |
|---|---|---|
| 铲子 | `Board.GetShovelButtonRect()` | `DrawShovel()`、`MouseHitTest()`、铲子教学箭头、电脑版的原生手套基准位置 |
| 手套 | `Board.GetZenButtonRect(GameObjectType.Glove)` | `DrawZenButtons()` 以该矩形绘制底座、图标和冷却遮罩，`MouseHitTest()` 用它检测点击 |
| 龙舌兰、火红莲技能 | `Board.GetAgaveSkillRect()`、`Board.GetEndoflameSkillRect()` | `DrawAgaveInfo()`、`DrawEndoflameInfo()` 绘制图标与冷却遮罩，`MouseUpInternal()` 用对应矩形检测取消技能的点击 |

这些入口每次返回现算的 `TRect`。修改器挂钩矩形入口，由游戏处理绘制和命中。手套挂钩按 `Glove` 类型过滤，花园道具也调用同一个方法。铲子教学箭头只在进入教学状态时读取铲子的 X，教学阶段的战斗工具沿用原生矩形。

`GetCombatToolRects()` 按当前布局和可见道具计算三者的位置。轻松放置的绘制和点击都使用这个结果，切换开关后点击区即时更新。卡片、战斗道具、菜单、暂停和加速的点击交给游戏处理。

轻松放置按钮在 `DrawShovel()` 末尾追加，与铲子和手套共用 `BottomUi` 批次。正常战斗中，植物和僵尸可以从前方遮住按钮。传送门选中框随场地 Camera 绘制。 [渲染与坐标系统](rendering.md#绘制钩子的层级)

按钮读取当前放置模式及对象，两种布局都用 `SeedPacket.DrawSmallSeedPacket()` 绘制手机版植物和僵尸卡面。僵尸枚举通过 `ZombieCardFlag` 或 `MindControlledCardFlag` 转成种子类型，交给原生卡面绘制。魅惑香蒲和四种混种植物没有独立的小卡图块，使用 `IMAGE_SEEDPACKETS` 中机枪射手的紫色空卡。启用模仿者时使用同一图集的灰色空卡。卡面上的植物预览来自 `ReanimatorCache`，按可见范围裁切后缩放到卡面内。冰道图标沿用 `Board.DrawIce()` 的两张素材，将 `IMAGE_ICE_CAP` 叠在裁短的 `IMAGE_ICE` 左侧。

## 手机版布局

`Apply500pMode(true)` 关闭 `mClassicSeedChooser`。此时 `Load480x800()` 使用 1000×500 逻辑画幅和纵向卡槽。菜单从 `x=700` 开始，暂停和加速位于第二行。

- 卡槽平移归零时，独立阳光栏占 `[19, 162)`，进度条底图占 `[350, 587)`。中间有 188 像素，最多排两个 70 像素宽的道具底座并留出图标的突出部分。道具按铲子、手套、轻松放置的顺序排列。
- 三个同时显示时，铲子和手套留在中间。旗帜图块最多伸出进度条底图右缘 28 像素，预留后，轻松放置在 `[615, 700)` 内居中。铲子教学期间，轻松放置也使用此处。
- 传送带关卡省略独立阳光栏；修改器仍预留阳光栏与进度条的常规位置，使这些元素出现时道具位置保持稳定。
- 「显示波数信息」在右下角分三行显示波数、普通倒计时和大波倒计时。关卡名的右边界是 `UILevelPosition.X - Board_Offset_AspectRatio_Correction`，即局部 `x=791`。波数信息靠右对齐到 `x=890`，距画面右缘 10 像素。三行从底边上方 66 像素处开始，行距 20 像素。字号按末波位数和倒计时宽度调整，波数至少按两位测宽。

## Windows 电脑版布局

`Apply500pMode(false)` 开启 `mClassicSeedChooser`。此时使用 1000×600 逻辑画幅，阳光显示并入横向卡槽。进度条在右下，底图起点为 `(800 - 格宽, BOARD_HEIGHT - 格高)`。菜单从 `x=780` 开始，右缘至逻辑画幅只留 20 像素。

2.0.2 的经典布局在创建战斗 Board 时将场地镜头缩放设为 5/6。铲子、手套、轻松放置、卡槽和技能按钮都在撤销镜头变换后绘制。离线用宽 599 的卡槽和原生图块尺寸核对，三个道具同时启用时，轻松放置、铲子、手套底座的左上角分别为 `(-80, 4)`、`(616, 4)`、`(688, 4)`，技能按钮的顶边为 `y=82`。

- 卡槽左端为 `SeedBank.mX=10`，逻辑画幅左端为 Board 局部 `x=-100`。轻松放置在这 110 像素中居中。原生 Widget 命中使用 `Board.FullRect` 覆盖这块区域，交给 `Board.MouseDownInternal()` 的仍是局部坐标，点击这里时 X 可以为负。
- 轻松放置按钮显示时，龙舌兰和火红莲技能移到按钮下方 6 像素处，沿用原生横向顺序。关闭轻松放置后，技能图标和点击区域回到原位。
- 铲子在左、手套在右，排在卡槽右缘与菜单之间。卡槽宽度取 `SeedBank.mWidth`，覆盖十卡槽和横向传送带。两者的最大宽度都是 599，剩余 171 像素。此时手套图标的左沿最多盖到铲子绘制范围内 2 像素，两个底座和点击区仍分开。「拉霸」和「松鼠」从原生道具区 `x=600` 起留位。
- 「显示波数信息」将波数、普通倒计时和大波倒计时固定在逻辑屏幕左下角，左对齐到屏幕 `x=10`，从底边上方 66 像素处开始，行距 20 像素。`TodDrawString()` 会加上 `Graphics` 的平移量，绘制前先减去 `mTransX/Y`，使文字在场地震动时保持原位。
- `Board.DrawUICoinBank()` 在常规战斗中将钱栏画在屏幕 `x=138`，「拉霸」左移 50 像素，戴夫对话时则移到 `x=150`。修改器按战斗时钱栏的静止位置预留 8 像素间距。字号上限为原字号的 90%，用末波波数（至少两位）、普通倒计时初值（至少四位）和三位大波倒计时测宽。「拉霸」和超长倒计时按可用宽度缩小三行文字，倒计时减少时保持字号。
- 「启用垃圾桶」只改写 `Board.HasTrashcan()` 的判定。游戏在绘制垃圾桶前重新应用镜头，场地坐标为 `(0, 70)`，`TrashcanHitTest()` 使用 `(0, 70, 50, 80)`。按经典布局默认镜头换算，命中区左上角约为 Board 局部 `(67, 108)`，已低于高 87 像素的卡槽底座。

两种布局共用 `AtlasResources_600x1000`。铲子图标从底座左侧 7 像素处起绘；战斗手套图标宽 96 像素，从底座左侧 4 像素、上方 4 像素处起绘。修改器平时把底座顶边设为 `y=4`。原生震动仍会带动整组道具。

## 垃圾桶命中与丢弃

鼠标操作由 `MouseUpWithPlant()` 通过 `TrashcanHitTest()` 判断是否命中垃圾桶。[垃圾桶快捷键](../../mod/user-guide/keybinds.md)通过 `HasTrashcan()` 确认垃圾桶可用，检查战斗场景、按钮交互状态、格子放大状态和手套使用条件后，直接调用私有方法 `Board.TryDiscardHeldObject()`。修改器在加载时通过反射缓存该方法，两种布局均无需计算点击坐标。

`TryDiscardHeldObject()` 只处理以下三种光标，成功时清空光标。空手或其他光标类型直接返回 `false`，无需先调用 `IsPlantInCursor()`。该方法自身不检查垃圾桶和手套是否可用。

- `PlantFromBank` 调用 `SeedPacket.Discard()`。传送带移除该卡，普通卡槽停用卡片并开始冷却，「拉霸」只停用卡片。
- `PlantFromUsableCoin` 删除拾取的卡片对象。
- `PlantFromGlove` 解除抓取状态并删除植物。

## 源码入口

| 文件 | 相关实现 |
|---|---|
| `Lawn/Board.cs` | 构造函数、`SetFullRect`、`GetShovelButtonRect`、`GetZenButtonRect`、`MouseHitTest`、`DrawShovel`、`DrawZenButtons`、`DrawProgressMeter` |
| `Lawn/SeedBank.cs` | `MoveToShown`、`UpdateHeight`、`Draw`、`DrawSun`、`MouseHitTest` |
| `Lawn/LawnApp.cs`、`Sexy/WidgetContainer.cs` | `ApplyInterfaceLayout`、`MakeNewBoard`、`GetWidgetAtHelper` |
| `Sexy/Constants.cs`、`Sexy/AtlasResources_600x1000.cs` | `Load480x800`、阳光栏、进度条、道具底座及图标资源 |
