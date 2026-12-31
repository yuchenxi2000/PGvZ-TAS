# 舞者僵尸的舞步与暂停

PGvZ 1.4.5 中，带读报僵尸的暂停弹窗会冻结舞步。延长暂停时间无法跳过前进或举手阶段。以下结论来自 macOS 和 Android 版的反编译代码，未在游戏中逐帧实测。

## 舞步周期

舞者和伴舞进入常规舞步后，`Zombie.GetDancerFrame()` 用整数除法计算
`(mBoard.mMainCounter % 460) / 20`。两者共用关卡计数器，舞步起点与各自的出场时间无关。
`GetDancerPhase()` 决定动作，`ZombieNotWalking()` 决定是否阻止行走。

| 判定时的 `mMainCounter % 460` | 舞步编号 | 动作 |
|---|---|---|
| 0–239 | 0–11 | 向前跳舞，允许行走 |
| 240–259 | 12 | 转入举手，停止行走 |
| 260–459 | 13–22 | 交替举手，停止行走 |

这张表只描述常规循环。入场、打响指召唤伴舞和伴舞出土有各自的动作逻辑。啃咬或定身也会影响整队能否行走。

## 暂停与恢复

`LawnApp.DoPauseDialog()` 先调用 `Board.Pause(true)`，再给弹窗添加读报僵尸动画。
`Board.Update()` 在 `mPaused` 为真时仍会调用 `Challenge.Update()`，但两者都会在执行
`Board.UpdateGame()` 前返回。局内暂停按钮使用另一字段 `mManualPaused`，同样跳过这一步。

正常战斗中，`Board.UpdateGame()` 先更新僵尸等场上对象，再执行 `mMainCounter++`。
例如暂停时计数器余数为 239，恢复后的第一次常规舞步判定仍用 239，下一次才用 240。
暂停期间经过的现实时间不计入舞步。
