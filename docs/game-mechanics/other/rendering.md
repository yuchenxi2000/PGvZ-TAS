# 游戏渲染与坐标系统

依据 PGvZ 1.4.3 的反编译源码核对。战斗道具绘制批次已按 1.4.5 复核。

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

### 僵尸血条

`DrawZombieHpAll()` 直接扫描 `Board.mZombies`，绘制存活且有头的对象，包括魅惑僵尸。
友方本体用绿色，额外的护具颜色用青色，与敌方的紫红色区分。「血量只显示精英怪」
对敌我均按类型筛选。开启竖向血条时，屋顶及六行场景以六行格高限制长度，其余使用五行格高。
脚本的 `IterAliveZombies()` 只枚举敌方。场地移除的敌我筛选见[GUI 协议](../../mod/internals/cheat-gui-protocol.md#场地移除)。

### 种子栏叠加绘制

`SeedBank.Draw()` 在正常关卡中按以下顺序定位每张卡片：

1. `SeedBank.BeginDraw()` 叠加种子栏的 `mX/mY`；
2. 正式游戏场景中再减去 `Board_Offset_AspectRatio_Correction`；
3. `SeedPacket.BeginDraw()` 叠加卡片的 `mX/mY`；
4. 传送带卡片还会在局部绘制坐标中使用 `mOffsetY`。

卡槽叠加层应在 `SeedBank.Draw` 钩子的 `orig` 之后绘制。此时仍位于种子栏局部坐标，
可直接使用 `SeedPacket.mX/mY/mOffsetY`；传送带模式需重新设置 `ConveyorBeltClipRect`，绘制后清除。
不要在 `Board.Draw` 末尾复现种子栏变换，否则编号会脱离传送带的裁剪与绘制批次。
老虎机关卡会在 `SeedPacket.DrawBackground()` 中改用 `Challenge.SlotMachineRect()` 的横向布局，
不适用普通种子栏坐标。
