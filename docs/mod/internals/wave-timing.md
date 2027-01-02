# 波次时间操作实现

本文说明 PGvZ-TAS 如何实现 `Prejudge`、`Until` 和 `DelayA`。支持的游戏版本见[版本声明](../../../pgvz/version.py)。
游戏侧的倒计时和刷新流程见[僵尸波次刷新机制](../../game-mechanics/levels/zombie-spawning.md)。

## 1. 实现范围

当前实现在 `pgvz/time_operation.py` 中，仅支持使用标准
`Board.UpdateZombieSpawning()` 流程的关卡。

以下约束是有意保留的：

- `Prejudge`、`Until` 和 `DelayA` 的公开调用方式不变；
- 波号仍使用从 1 开始的一基编号；
- `refresh_point` 和 `prev_until_time` 仍为模块级状态；
- 不为并行脚本建立独立时间轴；
- 脚本管理器仍可同时加载多个脚本或动态插入脚本，波次记录不依赖某个脚本提前注册。

框架在关闭标准刷新的关卡中遇到 `Prejudge` 时，会立即结束等待，
设置 `gvar.timePassed = True` 并记录不支持警告。

## 2. 原实现的问题

重构前最后一个仍保留原 `refresh_time` 实现的仓库版本是 Git 短提交哈希
`d013427` 的版本（完整哈希 `d01342710a8ee4f28e2ae2ff6675fabc06c9a0ae`，提交时间
2026-08-15，提交说明 `发布1.10.1并新增工具快捷键`）。

可以用以下命令查看原始版本：

```bash
git show d013427:pgvz/time_operation.py
```

原实现使用固定数组：

```python
refresh_time = [
    599, 200, ..., 750,
    200, 200, ..., 750,
]
```

其中各项表示刷新阈值触发时使用的剩余倒计时，而不是完整波长。该实现存在以下问题：

1. 数组只有 20 项，30、40、60 波关卡会越界；
2. 只把第 10、20 波视为旗帜波；
3. 首波固定为无尽模式使用的 599，不能反映其他关卡的真实首波倒计时；
4. 旗帜波大波倒计时固定为 750，没有读取游戏运行时状态；
5. 非标准刷新模式可能被错误地当作标准旗帜波处理；
6. `wave > mNumWaves` 时可能永久等待。

原来的 `Prejudge` 还有一个独立问题。目标波已经刷出时，它使用：

```python
delta_time = board.mZombieCountDownStart - board.mZombieCountDown
refresh_point = board.mMainCounter - delta_time
```

反推该波的刷新点。但目标波刷出以后，当前计时器已经属于下一波；如果这个计时器曾从
较大值直接跳到 200，上述差值会把倒计时跳变误认为真实经过的帧数。进入下一旗帜波的
大波倒计时阶段时，主倒计时还会停在 5，也无法反映真实经过时间。因此已刷出波次必须
使用事先记录的真实刷新点，不能从当前倒计时反推。

## 3. `WaveClock` 保存的状态

当前实现新增了一个全局 `WaveClock`。它按对局保存两类数据：

```text
thresholds[wave] = (触发时的 mMainCounter, 剩余倒计时, 触发来源)
refresh_points[wave] = 该波实际刷出时的 mMainCounter
```

对局键由以下字段组成：

```text
(mGameID, 游戏模式, mLevel, mBoardRandSeed, mSurvivalStage)
```

加入 `mSurvivalStage` 是为了区分同一个生存模式对局中的不同阶段。记录器独立于脚本
对象存在，因此稍后动态插入的脚本也能读取此前已经记录的阈值和刷新点。

## 4. 记录器的驱动位置

项目原本已经 hook 了 `Board.UpdateGame` 来驱动 `script_manager`。当前实现复用这个 hook：

```python
script_manager.Manage()
snapshot = wave_clock.Snapshot(board)
orig(board)
wave_clock.ObserveUpdate(board, snapshot)
```

快照在所有脚本运行以后、游戏本帧逻辑运行以前取得。`orig(board)` 返回后，记录器比较
更新前后的：

- `mMainCounter`；
- `mCurrentWave`；
- `mZombieCountDown`；
- `mHugeWaveCountDown`。

这样既能看到脚本本帧操作所造成的血量变化，又能准确观察随后发生的刷新阈值和波次
切换。记录逻辑附着在游戏更新 hook 上，不要求 `Prejudge` 或某个脚本一直运行。

## 5. 阈值事件的识别

### 首波

当 `mCurrentWave == 0`、`mZombieHealthToNextWave == -1`，并且第一次观察到主倒计时与
`mMainCounter` 同步前进时，记录当时的实时主倒计时。由此计算出的首波刷新点为：

```text
触发帧的 mMainCounter + 触发帧的 mZombieCountDown
```

教程或关卡逻辑暂停倒计时时不会记录首波锚点，因为此时主计数器和倒计时没有同步
前进。

### 标准普通波

记录器先根据主计数器的增量计算正常情况下本帧结束后的倒计时：

```text
expected = before_countdown - (after_main_counter - before_main_counter)
```

若实际倒计时小于 `expected`，说明本帧发生了非线性下降，即刷新阈值触发。记录器保存
游戏实际写入的剩余倒计时。

如果没有发生跳变，但倒计时已经自然进入 200 或更小的稳定区间，并且本帧确实正常
递减，也会补记阈值。代码中的 `STANDARD_REFRESH_COUNTDOWN = 200` 表示
`Board.UpdateZombieSpawning()` 的标准规则，不再按波次重复展开为数组。

### 旗帜波

是否为旗帜波由 `board.IsFlagWave(wave - 1)` 判断。记录器在以下任一情形记录运行时大波
倒计时：

- `mHugeWaveCountDown` 从 0 变为正数，即本帧刚启动大波倒计时；
- 模组或脚本从已有大波倒计时的存档继续运行，并观察到它正常递减。

第 30、40、50、60 波以及不足 10 波关卡的最终旗帜波都按实际倒计时预判。
「坚果保龄球：地狱」的[末波入场](../../game-mechanics/levels/zombie-spawning.md#坚果保龄球地狱)暂停主计数器，
恢复后还要经过一个逻辑帧才刷怪。若预判时场上没有僵王，记录的剩余帧数加一。
预判后手动增删僵王可能改变是否播放入场动画，已经开始的等待不会重新计算。

### 实际刷出

若 `orig(board)` 返回后 `mCurrentWave` 增加，说明本帧有波次实际刷出。记录器直接把此时
的 `mMainCounter` 保存为该波真实刷新点。由于 `mMainCounter` 在调用
`UpdateZombieSpawning()` 前已经增加，这个值就是刷新发生的逻辑帧，不需要额外加减 1。

## 6. `Prejudge` 的执行流程

`Prejudge(rel_time, wave)` 现在按以下顺序运行：

1. 检查当前关卡是否使用标准刷新逻辑；
2. 检查 `1 <= wave <= board.mNumWaves`；
3. 若 `mCurrentWave > wave`，说明目标时间已经过去；
4. 若 `mCurrentWave == wave`，读取 `refresh_points[wave]`；
5. 若目标波尚未刷出，先等待 `mCurrentWave == wave - 1`，再等待该波的阈值记录；
6. 根据阈值记录计算 `refresh_point`；
7. 等待到 `refresh_point + rel_time`。

计算公式统一为：

```text
refresh_point = trigger_main_counter + trigger_remaining
wait_time = refresh_point + rel_time - current_main_counter
```

若请求的负时间早于阈值触发时刻，`wait_time` 已经为负，现有 `Delay` 会设置
`gvar.timePassed = True`。这与旧 API 的过时操作处理方式一致。

目标波已经刷出、但当前进程没有该波真实刷新点记录时，`Prejudge` 不再进行不可靠的
倒计时反推，而是标记操作已过时并输出缺少记录的警告。

## 7. `Until` 和 `DelayA`

`Until(t)` 与 `DelayA(t)` 的行为没有改变：

- `Prejudge` 先确定当前波的 `refresh_point`；
- `Until(t)` 等待到该刷新点后的相对时间 `t`；
- `DelayA(t)` 通过 `prev_until_time` 把相对延迟换算成下一个 `Until` 时间点。

因此脚本仍应遵循原来的调用方式：先调用 `Prejudge`，再调用 `Until` 或 `DelayA`。

## 8. 中途退出重进

游戏存档会保存 `mGameID`、`mMainCounter`、`mCurrentWave`、主倒计时和大波倒计时等字段。
同一进程内退出并重新进入同一存档时，`WaveClock` 可以通过对局键找到此前记录的真实
刷新点，避免使用当前倒计时反推。

如果游戏进程已经重启，或者模组在某波刷出以后才首次加载，内存中没有该波的真实
刷新点。此时无法从游戏现有字段可靠恢复历史刷新时刻，`Prejudge` 会明确报告缺少记录。

## 9. 验证覆盖

`tests/test_time_operation.py` 使用模拟 Board 状态覆盖了：

- 首波使用运行时倒计时；
- 普通波血量阈值导致的倒计时跳变；
- 普通波自然进入 200 稳定区间；
- 第 30 波使用运行时大波倒计时；
- 波次实际刷出时记录精确刷新点；
- 下一波倒计时跳到 200 后，`Prejudge` 仍使用已记录刷新点；
- 非法波号立即结束；
- 关闭标准刷新逻辑的模式被拒绝，包括「玉米轮盘赌」和「玉米轮盘赌(无尽)」。
