# 花瓶的点击判定、锤击动画与普通关卡交互

本文依据 PGvZ 1.4.3 的反编译源码，记录用鼠标砸花瓶时的命中判定、动画和调用链。

## 原生调用链

1. `Board.MouseHitTest` 只在 `LawnApp.IsScaryPotterLevel()` 为真且 `Challenge.mChallengeState` 不是
   `ChallengeState.ScaryPotterMalleting` 时把鼠标下的花瓶返回为
   `GameObjectType.ScaryPot`。
2. `Challenge.MouseDown` 收到花瓶命中后调用
   `ScaryPotterMalletPot`。
3. `ScaryPotterMalletPot` 记录花瓶所在的格子，创建 `Hammer` 动画，把状态设为
   `ScaryPotterMalleting`。
4. `ScaryPotterUpdate` 等待动画 `mLoopCount > 0`，再调用
   `ScaryPotterOpenPot`，销毁锤子动画并把状态恢复为 `Normal`。

因此，鼠标间隔是用挑战状态锁住命中，并以锤击动画播放完毕为解锁条件。

## 修改器实现

`pgvztool/hook.py` 挂钩较大的 `Challenge.MouseDown`。开启「砸花瓶无间隔」后，
点击有效花瓶会直接调用 `ScaryPotterOpenPot`，不创建锤子动画，
也不进入 `ScaryPotterMalleting` 状态。花瓶破碎时的内容生成、破碎粒子、声音和
通关检查仍由原生 `ScaryPotterOpenPot` 处理。

不应只放宽 `Board.MouseHitTest` 的状态判断。原生挑战对象只有一组
`mChallengeGridX/Y` 和一个 `mReanimChallenge`；动画未结束时再砸花瓶会覆盖
上一个花瓶的坐标和动画引用，可导致前一个花瓶没有砸开且动画无法回收。

## 普通关卡为什么不能砸花瓶

PGvZ 1.4.3 有三处以 `IsScaryPotterLevel()` 限定的入口：

- `Board.MouseHitTest` 只在花瓶关卡中返回 `GameObjectType.ScaryPot`。
- `Challenge.MouseDown` 只在花瓶关卡中调用 `ScaryPotterMalletPot`。
- `Challenge.Update` 只在花瓶关卡中调用 `ScaryPotterUpdate`，回收锤子并实际砸开花瓶。

因此，仅让普通关卡进入锤击方法会留下无法完成的动画；强行更改关卡模式则会影响出怪、
阳光、种子栏和通关规则。除「花瓶终结者」系列外，`IsScaryPotterLevel()` 还包括冒险 4-5、快速游戏 4-5，
以及带 `CSVaseLevel` 组件的自定义关卡，不能只按小游戏枚举判断。

修改器在 `Challenge.MouseDown` 原生处理未消耗点击后，为普通关卡补充砸花瓶的逻辑：
仅在正式游戏中、允许交互、左键或触摸、空手或持铲且原生命中为空时，查找点击格子的花瓶，
直接调用 `ScaryPotterOpenPot`。卡槽、工具、植物和掉落物保持原生命中优先级，休闲花园和
智慧树不使用这条补充路径。轻松放置仍优先处理点击，需要先退出放置模式再砸开花瓶。

`Challenge.MouseDown` 接收到的坐标已在 `Board.MouseDownInternal` 中经过 Camera 转换，
补充路径只乘 `Constants.IS` 还原分辨率缩放，再调用 `PixelToGridX/Y`；不能再次转换 Camera。
普通关卡不借用 `mChallengeState`、`mChallengeGridX/Y` 或 `mReanimChallenge`，避免覆盖其他
小游戏状态，因此始终直接砸开花瓶，不依赖“砸花瓶无间隔”开关。原生内容掉落、音效和破碎粒子保留。

另一个陷阱是 `ScaryPotterOpenPot` 无条件调用 `ScaryPotterIsCompleted`；当场上没有花瓶
且没有敌方僵尸时，普通关卡也会进入 `SpawnLevelAward`，提前设定胜利和生成奖励。
修改器挂钩带有场地物品遍历的 `ScaryPotterIsCompleted`，在非花瓶关卡中返回 `False`。
这也覆盖游戏内第 4 页和网页「砸开花瓶」的批量操作。真正的花瓶关卡继续使用原生通关判定，普通关卡的
其他结算路径不受影响。

## 反编译源码导航

- `Lawn/Board.cs` 的 `Board.MouseHitTest`
- `Lawn/Challenge.cs` 的 `Challenge.MouseDown`
- `Lawn/Challenge.cs` 的 `Challenge.ScaryPotterMalletPot`
- `Lawn/Challenge.cs` 的 `Challenge.ScaryPotterUpdate`
- `Lawn/Challenge.cs` 的 `Challenge.ScaryPotterOpenPot`
- `Lawn/Challenge.cs` 的 `Challenge.ScaryPotterIsCompleted` 与 `Challenge.SpawnLevelAward`
- `Lawn/LawnApp.cs` 的 `LawnApp.IsScaryPotterLevel`
