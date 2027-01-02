# 游戏渲染与坐标系统

依据 PGvZ 1.4.3 的反编译源码核对。战斗镜头、高级画质、道具绘制批次与种子栏叠加绘制已按 2.0.2 复核。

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
公式中的屏幕参数是 Board 局部界面坐标。若从逻辑屏幕坐标出发，先减去 Board 的 Widget 平移。
`MouseDownInternal()` 已收到局部坐标，道具按钮直接用它命中，场地放置再调用一次 `ScreenToBoardReplace()`。
2.0.2 经典布局下，`Board` 构造函数在休闲花园和智慧树中保留 1 倍缩放，其他模式使用 5/6 倍缩放。
镜头还会随[格子放大](grid-focus.md)变化。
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

## 高级画质

PGvZ 2.0.0 新增的「高级画质」控制战场表面的绘制。`PlayerInfo.mAdvancedGraphics` 默认开启，
随玩家档案保存。`LawnApp.AdvancedGraphicsEnabled` 在 `gLowFramerate` 为真时强制返回假。
关闭选项后，`Board.SyncWater()` 会释放整套表面渲染资源，包括非泳池场景的投影和光照。

### 逻辑帧与绘制帧

`Sexy.Main` 将目标更新间隔设为 10 毫秒，分别通过 `Update()` 和 `Draw()` 处理更新与绘制。
正常战斗中，`LawnApp.UpdateFrames()` 和 `Board.Update()` 的[两层倍速循环](speed-control.md)
决定一次更新内调用几次 `Board.UpdateGame()`。例如全局 1 倍、关卡 3 倍时，战斗逻辑连续推进三帧，
中间不会插入绘制。手动暂停时，战斗逻辑停止，`Main.Draw()` 仍可调用 `LawnApp.DrawGame()`
绘制当前状态。目标更新频率不能用来推断实际绘制帧率。

水波跨越两个阶段。逻辑帧收集水面冲击，`LawnApp.UpdateFrames()` 在全局倍速循环结束后调用一次
`Board.AdvanceWater()`，按条件推进水面时间线。`WaterSimulation.Advance()` 在绘制预处理时
消费队列中待处理的模拟步。一次绘制可以执行零步或多步波场计算。

### 垂直同步与刷新率

Windows 版 2.0.2 附带的 MonoGame DesktopGL 3.8.1.303 默认使用固定时间步。
`Game.Tick()` 等到累计时间够一个步长，再按每 10 毫秒一次执行所需的 `Update()`，最后至多调用一次
`Draw()`。因此正常运行时绘制上限约为 100 FPS。若垂直同步生效且屏幕为 60 Hz，游戏可以在
一次绘制前更新一到两次，维持每秒约 100 次外层更新和 60 次绘制。

`Main.graphics_DeviceCreated()` 虽然写入 `PresentInterval.Immediate`，但该属性赋值本身不会改变
OpenGL 的交换间隔。`Main.Initialize()` 随后设置后备缓冲区尺寸并调用 `ApplyChanges()`。
`GraphicsDeviceManager` 按默认开启的 `SynchronizeWithVerticalRetrace` 重新生成参数，
用 `PresentInterval.One` 重置设备。`GraphicsDevice.OnPresentationChanged()` 据此向 SDL 请求交换间隔 1。
最终是否同步还受驱动和显示环境影响。游戏没有将显示器刷新率设为 100 Hz。

### 每帧合成顺序

1. `LawnApp.DrawGame()` 在 `BeginFrame()` 前调用 `Board.PrepareSurfaceFrame()`。
   先生成本帧的绘制列表，再由 `BoardScene.Collect()` 提取精灵、Spine 骨骼网格、接触点和光源。
   `BoardSurfaceRenderer.Prepare()` 在离屏纹理上准备地面光照、投影和水面数据。
2. 画完背景图后，`BoardSurfaceRenderer.DrawBackdrop()` 依次叠加地面光照、阴影和水面。
   水面可以同时使用倒影图和阴影图。商店、图鉴、暴风雨全黑阶段等会跳过预处理。
3. `Board.DrawGameObjects()` 复用绘制列表，按原顺序画前景并在相应对象之后画光晕。
   `Reanimation.DrawSpineGroup()` 在绘制条件匹配时复用预处理算出的姿势。
   只有已画出投影的对象才通过 `HasProjectedShadow()` 跳过原有阴影。
   因此修改器在 `Board.Draw()` 之后追加的血条等叠加层不会出现在泳池倒影中。

### Shader 调用与纹理传递

`BoardSurfaceRenderer` 调度各阶段。以泳池倒影为例，`ProjectionPass` 加载 `shaders/LawnProjection`，
`BoardEffects.RequirePass("Mirror")` 按名称取出对应技术（Technique）中唯一的 `EffectPass`。
`ProjectionGeometry.AddVertex()` 把场地坐标、距接触线的有符号高度和水线裁剪标志写入 `Position`，
把纹理坐标和地形落差写入 `UV`。同一批顶点可供倒影和阴影使用。

`ProjectionPass.Render()` 将倒影纹理设为渲染目标，设置 `Target` 参数，调用 `mirrorPass.Apply()`。
`ProjectionBatches.Submit()` 将角色图集绑定到纹理槽 0，调用 `DrawUserIndexedPrimitives()` 提交三角形。
离屏阶段结束后，`EffectDeviceState` 切回屏幕并恢复图形设备状态。倒影纹理保留在 GPU 上供后续采样。

`DrawBackdrop()` 将倒影和阴影传给 `WaterPass.Draw()`。水面合成时，纹理槽 0 到 6 依次对应背景、
法线、冰层遮罩、倒影、阴影、波场和水流。若有波场、倒影和阴影且没有水流图，选中 `RippleShaded`。
`Sexy.Graphics.DrawEffectQuad()` 将泳池可见区域转为两个三角形，`DrawEffectQuads()` 暂停普通精灵批次，
应用所选通道、绑定纹理、提交绘制，再恢复普通绘制。

### 阴影、倒影与光源

`ProjectionGeometry` 用动画当前帧的顶点、纹理坐标和透明度构造投影，并记录脚下接触线与地形落差。
`ProjectionPass` 使用 `LawnProjection` 的普通阴影、屋顶阴影和镜像通道，目标纹理的宽高各为对应区域的两倍。
阴影重叠时取最大值，避免同一角色的多个部件叠出深色接缝。接触点与落差必须匹配，
见[巨型坚果在屋顶的投影偏移](../plants/giant-wallnut.md#屋顶与月夜的投影)。

以物体与水面等高的情况为例，`BoardLayout.MirrorY()` 计算倒影范围时，
接触线上方 100 像素的点映到线下 81 像素。水面合成还会用到波场和冰层遮罩。
火炬树桩、路灯花、火球等提供光源。`GroundLighting` 用 `LawnLighting` 在宽高各减半的纹理上累积地面光照，
`WaterSpecular` 用同一批光源计算水面高光。

### 水波与冰层

水中种植、投射物落水和泳池清洁车移动等事件调用 `WaterTimeline.Impact()`。
同一逻辑帧内距离小于 14 像素的冲击会合并，冰层覆盖率达到一半的位置不接受新冲击。
`WaterTimeline` 每推进 100 个时间刻对应 60 个模拟步，记录冲击、风场、速度及冰层状态。
`WaterSimulation` 用 GPU 读取上一张状态纹理、写入另一张纹理，再交换两者。
`WaterPass` 按平静、涟漪或流动选择 `LawnWater` 的绘制通道，结合背景、法线、倒影和阴影绘制泳池。

寒冰菇触发 `Board.FreezePool()` 时，冻结计数设为 300。`PoolIce` 按施放位置到各采样点的距离和多尺度噪声
生成冻结与融化时间表。`IcePass` 据此绘制冰晶、扩散边缘和冰面。最后 48 个计数内首次采样有效的
火炬树桩和火蘑菇，令附近冰面提前消融。这个局部变化影响冰层覆盖率和植物浮动幅度，
不会缩短全场的冻结计数。

### 右侧草丛

2.0.2 的 `Board.UpdateCoverLayer()` 独立于画质开关。`SwayFoliage()` 取草丛所在位置的全局风与局部风之和，
跳过底座，按叶片位置错开正弦摆动的相位。每次更新让 `mShakeX` 向目标值靠近差值的六分之一，
风停后逐渐回正。因此关闭高级画质后，草丛仍可随风摆动。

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

开启血量显示后，满血单位仍不显示血条。`DrawPlantHpAll()` 按格查询啃食层和投掷层，
`DrawPlantHp()` 仅在 `mPlantHealth < mPlantMaxHealth` 时绘制。僵尸的本体、头盔、
飞行物或盾牌中，至少有一项受损才会显示血条。

### 僵尸血条

`DrawZombieHpAll()` 直接扫描 `Board.mZombies`，绘制存活且有头的对象，包括魅惑僵尸。
友方本体用绿色，额外的护具颜色用青色，与敌方的紫红色区分。「血量只显示精英怪」
对敌我均按类型筛选。开启竖向血条时，屋顶及六行场景以六行格高限制长度，其余使用五行格高。
脚本的 `IterAliveZombies()` 只枚举敌方。场地移除的敌我筛选见[GUI 协议](../../mod/internals/cheat-gui-protocol.md#场地移除)。

经典布局下，首行普通僵尸在平地的碰撞框顶端约为场地 `y=50`，横向血条从场地 `y=70` 起绘。
按 2.0.2 默认战斗镜头换算，血条顶边约为界面 `y=108`，低于高 87 像素的经典卡槽底座。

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
