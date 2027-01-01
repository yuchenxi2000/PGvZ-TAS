# 游戏渲染与坐标系统

依据 PGvZ 1.4.3 的反编译源码核对。战斗道具绘制批次与种子栏叠加绘制已按 1.4.5 复核。

## 三种坐标系统

- **逻辑屏幕坐标与界面局部坐标**。窗口中的鼠标或触摸位置先映射到游戏逻辑画面，再由控件系统转换到 Board 局部。`Board.mX/mY` 是 Board 控件的平移，铲子、进度条等使用未应用 Camera 的局部界面坐标。
- **场地/世界坐标 (Board/World)**：`Plant.mX/Y`、`Zombie.mPosX/Y`（float）、`Zombie.mX/Y`（int，`= (int)mPosX/Y`）。由 `GridToPixel` 返回。Camera 变换连接屏幕坐标和场地坐标。
- **格子坐标 (Grid)**：离散 `(col, row)`。范围 `col∈[0,8]`，`row∈[0,4]`（5行）或 `row∈[0,5]`（6行）。`PixelToGrid` 将场地坐标转为格子坐标。

## Camera 变换

`Board.Camera` 使用以下公式。`halfW`、`halfH` 分别是相机逻辑宽高的一半，
`offsetX` 是 `Constants.Board_Offset_AspectRatio_Correction`，只作用于 X 轴。

```text
boardX = (screenX - Camera.X - halfW + offsetX) / Zoom + halfW - offsetX
boardY = (screenY - Camera.Y - halfH) / Zoom + halfH

screenX = (boardX - halfW + offsetX) * Zoom + halfW - offsetX + Camera.X
screenY = (boardY - halfH) * Zoom + halfH + Camera.Y
```

相机的 `ScreenToBoard()` 和整数重载会截断计算结果，浮点 `ScreenToBoardReplace()` 保留小数。
公式中的屏幕参数属于游戏逻辑画面，调用者还应按输入或绘制入口处理 Board 的 Widget 平移
和分辨率缩放。`Camera.Zoom` 基于场景和设备配置，还会随[格子放大](grid-focus.md)变化。
绘制端通过 `ApplyTransform()` 和 `ResetTransform()` 操作 Graphics 变换栈。

### 各对象坐标归属

| 对象 | 字段 | 坐标系统 |
|---|---|---|
| Board Widget | `mX`, `mY` | 屏幕 |
| Plant | `mX`, `mY` | 场地 |
| Zombie | `mPosX`, `mPosY` (float) | 场地 |
| Zombie | `mX`, `mY` (int) | 场地（`(int)mPosX/Y`，每帧同步） |
| GridItem | `mPosX`, `mPosY` | 场地 |
| GridItem | `mGridX`, `mGridY` | 格子 |
| Camera | `X`, `Y` | 平移量 |
| Camera | `Zoom` | 缩放 |

`Zombie.mX = (int)Zombie.mPosX`，差值 `mPosX - mX` 为亚像素偏移，由 `GetDrawPos` 用于平滑渲染。PC 上两者数值看起来一样是因为小数部分很小。

## 绘制钩子的层级

`LawnApp.DrawGame()` 调用 `WidgetManager.DrawScreen()` 按 Widget 顺序绘制。
`Board.Draw()` 在 Camera 生效时绘制场地并恢复变换，商店或图鉴对话框打开时会直接返回。
`DrawGameObjects()` 按渲染列表绘制。`BottomUi` 和 `TopUi` 都会暂时恢复到未应用
Camera 的界面坐标。铲子和手套在 `BottomUi` 的 `Board.DrawShovel()` 中绘制，修改器
在同一入口追加轻松放置按钮。正常战斗中，`BottomUi` 在植物和僵尸之前。时停会把
`BottomUi` 提到场地对象之后，格子放大及恢复期间会跳过两批界面绘制。

其他叠加层在 `Board.Draw()` 原方法之后绘制。先应用 Camera，绘制植物与僵尸血条、
植物和弹坑冷却、松鼠提示、轻松放置的传送门选中框。随后恢复界面坐标，绘制波次信息及 TAS 控件。
此时仍处于 Board 的 Widget 绘制上下文，后续对话框可覆盖这些叠加层。

绘制辅助函数位于 `pgvztool/overlay.py`。`pgvztool/hook.py` 管理 `Board.Draw()`、
`SeedBank.Draw()` 等挂钩及 Camera 变换。

### 面板图标与图集加载

Windows 版 PGvZ 1.4.5 中，`Sexy.AtlasResources` 的 5,172 个图块来自 91 张图集。
`Sexy.AtlasResources_600x1000` 的 `UNPACK_INFO` 描述图块在纹理中的起点、逻辑宽高、分帧行列数和
`mInvScale`。按 `PrimitiveBatch.Draw()` 的取样规则，起点直接使用纹理坐标，取样宽高为逻辑宽高乘以
`mInvScale`（默认 1）。`Sexy.Resources` 同时包含整张图集和独立图片，例如 `IMAGE_CLASSIC_CARD_GROUP`。
可用 `Content/resources.xml` 核对所属资源组及是否随语言变化，字段声明本身无法说明当前场景是否已加载。

`GameSelector` 的「更多玩法」返回箭头使用 `IMAGE_REANIM_SELECTORSCREEN_MOREWAYS_BACK`
（55 × 43），来自 `IMAGE_DIALOG`，不含文字。图鉴的 `IMAGE_ALMANAC_BACKBUTTON`（123 × 47）
来自随语言切换的 `IMAGE_LOC_EN`，文字已经画在图中。两者都属于 `LoadingImages`。

1.4.5 的 `DrawImageMirror(image, 目标矩形, 源矩形, mirror)` 始终水平镜像，忽略最后一个参数。
需要控制方向时用接受 `x, y` 的重载。

PGvZ 1.4.5 的 `Resources.ExtractLoadingImagesResources()` 在启动时加载 `IMAGE_SEEDATLAS`。
其中的 `IMAGE_ACCELERATION_01` 是 38 × 38 的单箭头。面板用
`Graphics.DrawImageMirror(image, x, y, mirror)` 在控件局部坐标绘制，只有向左时才镜像。

`GameButton.DrawStoneButton()` 从控件顶部按原高绘制 45 像素高的石质底图。面板翻页按钮的
点击区域高 60 像素，按点击区域居中会让箭头偏低。`Board.DrawTopRightUI()` 在宽 45 像素的
加速按钮上从 `(4, 0)` 绘制单箭头。面板沿用同一纵向位置，横向按按钮宽度居中，按下时向右下各移 1 像素。

禅境花园的 `IMAGE_ZEN_PREV_GARDEN` 和 `IMAGE_ZEN_NEXT_GARDEN` 属于另一组资源。
低内存设备上，`LawnApp.DelayLoadZenGardenResources()` 会按场景加载或卸载这组资源，主菜单和战斗中不能依赖它们。

### 面板字体与符号居中

PGvZ 1.4.5 的 `Content/resources.xml` 将 `FONT_HOUSEOFTERROR16` 指向思源黑体
`SourceHanSansSC-Heavy.otf`，字号 24，描边 2。关卡名称、种植提示和商店升级数量都用这份字体。
面板正文用的 `FONT_DWARVENTODCRAFT15` 缺少 `◀`、`▶` 和 `⏎`。游戏逐个创建字体资源，
没有给这份正文字体添加后备字库。

`StashFont.Duplicate()` 返回原对象，`Graphics.SetFont()` 会写入字体缩放。面板为符号单独创建
`StashFont`，复用思源黑体的 `mSystem` 和 `mEffects`。按 `ResourceManager` 的换算规则用字号的
4/3 向 FontStashSharp 请求字形。下拉三角跟随正文使用 23 或 18 像素。列表翻页和返回符号用
36 像素，清除搜索用 28 像素，矮行按可用高度缩小。

左右三角的字宽相同，字形左右留白却不同。布局时用 `GetGlyphs()` 取包含描边的 `Bounds`，
计入 `StashFont.DrawStringLayer()` 将绘制原点向左上偏移的描边宽度，再按实际边界居中。

### 血条显示条件

PGvZ 1.4.5 安卓版的 `WidgetContainer.DrawAll()` 通过虚方法调用 `Board.Draw()`。
普通战斗中，Board 创建并挂上 Camera，绘制场地后恢复变换。修改器在同一钩子里重新应用
Camera 后画血条和产阳光冷却条，恢复变换后画波数信息。卡槽数字另走 `SeedBank.Draw()`。

满血时没有血条。`DrawPlantHpAll()` 按格查询啃食层和投掷层，`DrawPlantHp()` 仅在
`mPlantHealth < mPlantMaxHealth` 时画条。僵尸的本体、头盔、飞行物或盾牌至少有一项符合
受损条件才画条。测试时可关闭双方无敌和「只显示精英怪」，观察被啃的坚果和被豌豆击中、
仍有头的普通僵尸。向日葵的蓝色产阳光冷却条可单独检验同一坐标系的矩形绘制。

### 僵尸血条

`DrawZombieHpAll()` 直接扫描 `Board.mZombies`，绘制存活且有头的对象，包括魅惑僵尸。
友方本体用绿色，额外的护具颜色用青色，与敌方的紫红色区分。「血量只显示精英怪」
对敌我均按类型筛选。开启竖向血条时，屋顶及六行场景以六行格高限制长度，其余使用五行格高。
脚本的 `IterAliveZombies()` 只枚举敌方。场地移除的敌我筛选见[GUI 协议](../../mod/internals/cheat-gui-protocol.md#场地移除)。

PGvZ 1.4.5 经典布局下，首行普通僵尸在平地的碰撞框顶端约为 `y=50`，横向血条从 `y=70` 起绘。
经典卡槽底座高 87 像素。僵尸移动到卡槽下方并满足血条显示条件时，`Board.Draw()` 之后绘制的血条会叠到卡槽上。

### 种子栏叠加绘制

`SeedBank.Draw()` 在正常关卡中按以下顺序定位每张卡片：

1. `SeedBank.BeginDraw()` 叠加种子栏的 `mX/mY`；
2. 手机版布局在正式游戏场景中再减去 `Board_Offset_AspectRatio_Correction`；
3. `SeedPacket.BeginDraw()` 叠加卡片的 `mX/mY`；
4. 传送带卡片在手机版布局使用纵向的 `mOffsetY`，在电脑版（经典）布局使用横向的 `mClassicOffsetX`。

卡槽编号在 `SeedBank.Draw` 钩子的 `orig` 之后绘制，沿用种子栏局部坐标。原生方法返回前会清除裁剪，
因此绘制编号时要在 `SeedPacket.BeginDraw()` 之前重新应用对应布局的传送带裁剪。手机版使用
`Constants.ConveyorBeltClipRect`。电脑版使用 `(90, 0, IMAGE_CLASSIC_CONVEYORBELT.GetCelWidth() - 1, BOARD_HEIGHT)`。
编号绘制完成后恢复原裁剪区。
「拉霸」关卡会在 `SeedPacket.DrawBackground()` 中改用 `Challenge.SlotMachineRect()` 的横向布局，
不适用普通种子栏坐标。
