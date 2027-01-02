# 僵尸波次刷新机制

依据 PGvZ 1.4.3 的反编译源码核对。框架如何记录刷新时刻及安排操作，见
[波次时间操作实现](../../mod/internals/wave-timing.md)。

相关游戏方法包括 `Board.UpdateGame`、`Board.UpdateZombieSpawning`、
`Board.SpawnZombieWave`、`Board.IsFlagWave`、`Board.PickZombieWaves` 和
`Challenge.UpdateZombieSpawning`。

## 1. 波次编号

`Board.mCurrentWave` 表示已经刷出的波数，同时也是下一波在
`mZombiesInWave` 中的零基索引。

`Board.SpawnZombieWave()` 按当前的 `mCurrentWave` 生成僵尸，完成后执行：

```csharp
mCurrentWave++;
mTotalSpawnedWaves++;
```

因此两套编号的对应关系是：

| 含义 | 编号 |
|---|---|
| 脚本 API 的第 `wave` 波 | 一基编号，从 1 开始 |
| 游戏内部的波数组索引 | `wave - 1` |
| 第 `wave` 波刷出以后 | `mCurrentWave == wave` |
| 判断第 `wave` 波是否为旗帜波 | `IsFlagWave(wave - 1)` |

总波数保存在 `Board.mNumWaves`。`PickZombieWaves()` 会根据关卡设置不同的总波数，
当前游戏中可见 4、6、8、10、12、20、30、40 和 60 波等配置；底层波次数组上限为
100。因此不能假定所有关卡都是 20 波。

## 2. 每个逻辑帧的刷新顺序

`Board.UpdateGame()` 在实际游戏状态下先增加 `mMainCounter`，然后调用
`UpdateZombieSpawning()`：

```text
mMainCounter += 1
    ↓
UpdateZombieSpawning()
    ↓
更新倒计时、判断刷新阈值、生成下一波
```

标准刷新流程使用两个计时器：

- `mZombieCountDown`：普通主倒计时；
- `mHugeWaveCountDown`：旗帜波警告阶段使用的大波倒计时。

`mZombieCountDownStart` 保存当前这段主倒计时的初始值，用于计算该段倒计时已经经过
多少时间。它不是波次刷出时刻。

## 3. 普通波的血量刷新阈值

标准流程每帧先令 `mZombieCountDown` 减一，然后执行以下判断：

```csharp
int elapsed = mZombieCountDownStart - mZombieCountDown;
if (mZombieCountDown > 5
    && elapsed > 400
    && TotalZombiesHealthInWave(mCurrentWave - 1) <= mZombieHealthToNextWave
    && mZombieCountDown > 200)
{
    mZombieCountDown = 200;
}
```

也就是说，满足以下条件时会触发提前刷新：

1. 当前倒计时已经运行超过 400 帧；
2. 上一波剩余僵尸血量不高于 `mZombieHealthToNextWave`；
3. 主倒计时仍大于 200。

触发后主倒计时不是继续按原值运行，而是直接跳到 200。这里的 200 是标准刷新策略的
阈值倒计时，不是实际波长。若僵尸清理较慢、直到倒计时自然进入 200 才满足血量条件，
则不会发生可见跳变，但此后同样不可能再次提前刷新。

非旗帜波在主倒计时为 5 时调用 `NextWaveComing()`，在主倒计时归零时调用
`SpawnZombieWave()`。因此刷新阈值触发以后，可以用：

```text
刷新点 = 当前 mMainCounter + 当前 mZombieCountDown
```

计算下一波的预计刷出时刻。

## 4. 刷新后的初始主倒计时

一波刷出后，游戏会为下一波设置新的 `mZombieCountDown` 和
`mZombieCountDownStart`。初始值随关卡和下一波类型变化：

| 情形 | 初始主倒计时 | 后续是否可能压到 200 |
|---|---:|---|
| 常规普通波 | `2500 + RandomNumbers.NextNumber(600)` | 是 |
| 下一波是旗帜波（保龄球、坚不可摧除外） | `4500` | 是 |
| `LittleTrouble`、`ChallengeColumn`、`ChallengeLastStand` 的普通分支 | `750` | 是 |
| 生存模式阶段最后一波刷出后 | `5500` | 不再对应下一波刷新 |

普通波开始时，`mZombieHealthToNextWave` 通常设为本波初始总血量的 50%～65%。下一波是
旗帜波且未命中例外分支时，该值设为 0，因此一般要把当前波清理完才会触发提前刷新。
保龄球和坚不可摧走普通分支。创意关卡的 `ManualZombieCountDown` 还可按刚刷出的波号
覆盖下一波的主倒计时和血量阈值，见[创意关卡波次组件](creative-levels.md#82-固定出怪和波次推进)。

## 5. 首波倒计时

首波没有上一波僵尸可用于血量判断，初始化时：

```text
mCurrentWave = 0
mZombieHealthToNextWave = -1
```

首波主倒计时也不是固定值：

- 通常为 1800；
- 首次冒险第二关为 5000；
- 生存模式后续阶段为 600；
- `Challenge.StartLevel()` 或教程状态还可能设为 100、200、99、999、2400、4000、
  4500、5500 等值。

所以首波不能固定使用某个模式下的 599。只有确认主倒计时已经实际开始逐帧递减后，
才能用当时的实时倒计时建立首波刷新点。

## 6. 旗帜波

`Board.IsFlagWave()` 接受零基波号。通常每 10 波一次。创意关卡可设置 `WavesPerFlag`。首次冒险且总波数不足 10 时，
`GetNumWavesPerFlag()` 返回总波数，使该关最后一波成为旗帜波。首次冒险第一关是例外，
没有旗帜波。

当即将刷出的波是旗帜波时，主倒计时到 5 后不会继续归零，而是：

```csharp
mHugeWaveCountDown = 750;
return;
```

随后大波倒计时每帧减一，主倒计时通常停在 5。1.4.3 在大波计数减到 726 时播放提示音，
该次更新也会使主倒计时减一。大波倒计时归零的同一帧，游戏将主倒计时设为 1，再减为 0 并刷新旗帜波。

因此旗帜波的可靠锚点是“大波倒计时刚刚启动”这一事件。事件发生后可以用：

```text
刷新点 = 当前 mMainCounter + 当前 mHugeWaveCountDown
```

计算刷出时刻。旗帜波不能只硬编码为第 10、20 波，也不需要在框架中复制 750；应读取
游戏实际启动的大波倒计时。

### 坚果保龄球：地狱

PGvZ 2.0.2 的 `ChallengeWallnutBowling3` 共 30 波。末波大波倒计时归零时，如果场上没有僵王，
`Board.SpawnZombieWave()` 先调用 `Challenge.StartBowlingBossIntro()`，已刷出的波数仍为 29。

1. `BowlingBossFadeOut` 持续 100 次入场更新，随后 `PlayBossEnter()` 单独添加一只僵王。
2. `BowlingBossEnter` 播放入场动画，`BowlingBossReady` 播放开战提示。两阶段每帧都会读取
   `GetBossZombie().mBodyReanimID`，中途移除僵王会导致空引用。
3. 提示结束时恢复 `Normal`，将主倒计时设为 1。下一个战斗逻辑帧才读取末波出怪数组并把波数推进到 30。

入场时 `Board.Update()` 跳过 `UpdateGame()`，`mMainCounter` 暂停。因此预判末波时只需额外计入
恢复后的一个逻辑帧。若大波倒计时归零时场上已有僵王，游戏跳过入场，沿用普通旗帜波的刷新公式。

## 7. 关闭或接管标准刷新的模式

`Challenge.UpdateZombieSpawning()` 可以阻止 `Board.UpdateZombieSpawning()` 继续执行
标准逻辑：

- 「打僵尸」使用独立的 `WhackAZombieSpawning()`；
- 僵尸博士关卡、急冻先锋、休闲花园、智慧树、僵尸水族馆、我是僵尸、松鼠、花瓶终结者和玉米轮盘赌关闭标准
  刷新流程；
- 坚不可摧在进入进攻阶段前暂停标准刷新，进入进攻阶段后恢复标准流程。

这些被挑战逻辑永久接管的模式没有统一的标准刷新阈值，框架的波次时间 API 不适用。
