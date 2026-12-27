# 僵尸水族馆的投喂、游动与失败判定

本文依据本地 PGvZ 1.4.3 反编译源码核对。早期版本 1.3.0、1.3.1 的僵尸列表清空判负逻辑相同。

## 投喂范围

`Board.MouseDownInternal()` 在启用相机时将点击转换到场地坐标，再传给 `Challenge.ZombiquariumMouseDown()`。投喂方法将坐标乘以 `Constants.IS` 并截断，只接受 `80 - BOARD_EXTRA_ROOM ≤ X ≤ 720`、`90 ≤ Y ≤ 430`。边界值包含在内。原版入口还要求场上脑子少于 3 个并成功扣除 5 阳光。

PGvZ 1.4.3 的 `Main.SetupForResolution()` 和 `LawnApp.ApplyInterfaceLayout()` 都使用 `Constants.Load480x800()`，其中 `IS = 1`、`BOARD_EXTRA_ROOM = 0`。这个布局下的比较如下，坐标均为场地坐标。

| 范围 | X | Y |
|---|---|---|
| 水族馆允许投喂 | 80 至 720 | 90 至 430 |
| 普通 9 列 × 5 行网格的几何范围 | 40 至 760，右边界不含 | 80 至 580，下边界不含 |

普通网格每列宽 80、每行高 100。水族馆投喂的左右边界落在普通网格第一列和第九列的中心线，Y 范围也小于完整的五行。投喂的坐标检查只判断矩形范围，矩形内的落点保留连续坐标。

`ZombiquariumDropBrain()` 将脑子放到 `(点击 X − 15, 点击 Y − 15)`，以该位置绘制，追踪时再加回 `(15, 15)` 作为中心。脑子每次更新的 Y 增加 `0.15`，达到 `500` 时移除。`GridItem.mGridX/mGridY` 都填 `0`，实际位置由 `mPosX/mPosY` 表示。

修改器「水族馆脑子无上限」默认关闭，支持选项同步及跨启动恢复。开启后只跳过 3 个脑子的数量检查，沿用原来的区域、缩放、阳光消耗与创建方法。关闭开关时，已有脑子会继续存在，场上数量回到 3 个以下后才可再次投喂。通用场地物品列表没有脑子选项。

## 潜水僵尸的游动

`Challenge.ZombiquariumSpawnSnorkel()` 通过 `AddZombieInRow(ZombieType.Snorkel, 0, 0)` 创建一只潜水僵尸，再将 `mPosX` 随机设为 `50` 至 `650`、`mPosY` 设为 `100` 至 `400`。初始状态为 `ZombiquariumDrift`，速度为零，方向角为零，阶段计数为 200。

`Zombie.UpdateZombiquarium()` 用 `mVelZ` 存方向角，用 `mVelX` 存速度大小。每个游动逻辑帧用 `cos(方向) × 速度` 和 `sin(方向) × 速度` 更新 `mPosX/mPosY`。速度每帧最多增加 `0.01`，加速巡游和追食的速度上限为 `0.5`，水平往返为 `0.3`，漂移和进食为 `0.05`。

- 阶段计数归零且没有脑子可追时，随机数 `0–4` 选任意角度加速巡游，`5–6` 选向右或向左开始水平往返，新阶段持续 `300–1000` 帧。水平往返越过 `X = 200` 或 `X = 550` 且仍在向外游时换向。源码中单独抽到 `4` 时向上漂移的分支，被前面的 `<= 4` 条件覆盖。
- 身体锚点向外越过 `X = -BOARD_EXTRA_ROOM`、`X = 680`、`Y = 100` 或 `Y = 400` 后，速度每帧降为上一帧的 30%，阶段剩余时间最多保留 `100` 帧。位置可以略微越过阈值，然后换方向或追着食物游回来。Windows 的水平阈值为 `0` 和 `680`，以身体锚点计。
- 本体血量不高于 `150` 时，从已存在至少 `15` 帧的脑子中按距离选最近的一颗。追踪参考点是 `(mPosX + 50, mPosY + 40)`，目标是脑子中心，方向每次重新计算。距离小于 `50` 时吃掉脑子并恢复 `200` 点血，最多恢复到原生上限 `300`。咬食动画结束后漂移 `100` 帧，期间若仍饿且找到下一颗脑子，会改为追食。

身体锚点加 `50` 后，左右游动阈值对应的进食参考点约为 `X = 50` 和 `X = 730`，与投喂矩形的 `80–720` 接近。比较屏幕上看到的身体和鼠标落点时，需要计入这个偏移。

## 僵尸所处的格子

原生潜水僵尸的 `mRow` 为 `0`，在内部按第 1 行登记。游动只更新连续坐标，普通 `UpdateZombiePosition()` 遇到 `ZombieHeight.Zombiquarium` 会直接返回。因此僵尸能游过多个视觉上的行，其内部行号维持 `0`，也没有与其游动同步的列号。

如需按画面位置查格，可选一个位置点交给 `Board.PixelToGridX/Y()`。水族馆挑战本身沿用普通五行转换，每列 `80`、每行 `100`，起点为 `(40, 80)`。例如用进食参考点查格，点 `(400, 300)` 会得到从零开始的 `(列 4, 行 2)`，即第 3 行第 5 列。这个换算用于定位，游动和投喂仍使用连续距离。水族馆的地形数组另外把内部行 `2`、`3` 标为泳池，这会影响某些额外放入的普通僵尸。

## 失败条件

水族馆既有专用的僵尸列表清空判负，也可能进入普通僵尸的左边界判负。
“还有健康僵尸”只能排除列表清空，不能排除后一条路径。

### 僵尸列表清空

`Challenge.ZombiquariumUpdate()` 开头直接检查场地僵尸列表是否为空：

```csharp
if (mApp.mBoard.mZombies.Count == 0 && !mBoard.HasLevelAwardDropped())
{
    mBoard.ZombiesWon(null);
    return;
}
```

这里没有检查 `mZombieType`，也没有按潜水僵尸、敌我阵营、血量或死亡阶段筛选。
`Board.mZombies` 是 `List<Zombie>`，因此判断依据是列表内的对象数量，而不是存活潜水僵尸数量。

所以，通过修改器加入的其他种类僵尸，只要仍在 `mZombies` 中，也会阻止这条“僵尸耗尽”失败路径；
死亡但尚未移出列表的对象同样会暂时计入。此结论只针对这条失败判定。

`HasLevelAwardDropped()` 在 `mLevelAwardSpawned` 为真、`mNextSurvivalStageCounter > 0`
或 `mBoardFadeOutCounter >= 0` 时返回真。已生成过关奖励或进入这些结算状态后，列表为空也不会经此路径判负。

### 普通僵尸越过左边界

`Zombie.CheckForBoardEdge()` 仅对僵尸博士或 `mZombieHeight == ZombieHeight.Zombiquarium`
直接返回，没有按水族馆游戏模式整体跳过。其他僵尸达到其种类对应的左边界，且仍有头
或满足无头存活条件时，在非我是僵尸模式下调用 `mBoard.ZombiesWon(this)`。
这条路径不要求场上僵尸耗尽，也不要求生命值降到饥饿阈值。

`Board.ZombiesWon()` 按当前游戏模式选择提示语。水族馆模式一律使用
`[ZOMBIQUARIUM_DEATH_MESSAGE]`，没有根据调用者是列表清空还是越界区分提示。
因此看到水族馆失败提示不能反推所有僵尸已经饿死。

## 随机僵尸卡片全屏放置的风险

`Plant.ImitaterMorph()` 对 `ImitaterRandomZombie` 调用
`Challenge.IZombiePlaceZombie(GetRandomZombieType(), col, row)`；后者经
`AddZombieInRow()` 创建，再将一般僵尸放到 `GridToPixelX(col, row) - 30`。
随机池包含多种非潜水僵尸，并不只选适合水族馆的类型。

`ZombieInitialize()` 的水族馆分支会给在场僵尸设置
`mZombieHeight = Zombiquarium`、`mZombiePhase = ZombiquariumDrift`、本体血量 200。
这说明随机僵尸最初确实会获得水族馆状态，但它们后续仍执行常规检查与各类型行为。

一个明确的状态覆盖路径是：

1. 水族馆背景的地形初始化仍将第 3、4 行（内部索引 2、3）设为泳池格。
2. `Zombie.UpdatePlaying()` 依次执行 `UpdateActions()`、`UpdateZombiePosition()`、
   `CheckIfPreyCaught()`、`CheckForPool()`、`CheckForHighGround()` 和 `CheckForBoardEdge()`。
3. `CheckForPool()` 没有排除水族馆状态。普通僵尸、路障僵尸、铁桶僵尸等能入泳池的种类，在泳池格
   满足位置条件且 `!mInPool` 时，会改成 `mZombieHeight = InToPool`；随后可变为
   `ZombieNormal`。原生潜水僵尸因类型被该方法直接排除，不走这条覆盖路径。
4. 高度状态一旦被覆盖，左边界检查就不再以水族馆状态豁免它。全屏放置包含左侧格子，
   只需其中一只满足左边界条件便会调用失败，即使其本体血量仍高、其他僵尸也都存在。

这是能解释“随机僵尸全屏放置，过一会儿仍有健康僵尸却失败”的源码路径；
尚未捕获用户该次失败时具体触发判负的僵尸。模仿者先经历变身再生成僵尸，
所以放置和失败之间的延迟也不一定是饥饿倒计时。

正常水族馆游动状态下，`UpdateZombiquarium()` 每 100 个僵尸年龄计数造成 10 点伤害，
血量不高于 150 时可寻找饲料，血量低于 100 时有饥饿颜色提示。这些阈值不是直接的
关卡判负条件。高度状态被覆盖后，饥饿扣血、颜色及游动行为也可能不再沿水族馆路径执行。

## 源码导航

| 文件 | 方法 |
|---|---|
| `Lawn/Challenge.cs` | `ZombiquariumSpawnSnorkel`、`ZombiquariumMouseDown`、`ZombiquariumDropBrain`、`ZombiquariumUpdate`、`IZombiePlaceZombie` |
| `Lawn/Plant.cs` | `ImitaterMorph` |
| `Lawn/Zombie.cs` | `ZombieInitialize`、`UpdatePlaying`、`UpdateZombiePosition`、`UpdateZombiquarium`、`ZombiquariumFindClosestBrain`、`CheckForPool`、`CheckForBoardEdge` |
| `Lawn/Board.cs` | `MouseDownInternal`、`AddZombieInRow`、`StageHas6Rows`、`PixelToGridX`、`PixelToGridY`、`PickBackground`、`ZombiesWon`、`HasLevelAwardDropped` |
| `Sexy/Main.cs`、`Sexy/Constants.cs`、`Lawn/LawnApp.cs` | `SetupForResolution`、`Load480x800`、`ApplyInterfaceLayout` |
