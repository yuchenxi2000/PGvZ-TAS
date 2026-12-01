# 路灯花变身机制

依据 PGvZ 1.4.3 的反编译源码核对。`Plant.PlantInitialize()` 使用
`RandomNumbers.NextNumber(100) < 5` 判定路灯花是否变身。战斗中命中时，进入
`PlanternHenshinBegin` 并设置 457 帧倒计时，倒计时结束后切换为 `PlanternHenshinOver`。
禅境花园中已在场上的路灯花会跳过进入变身状态的分支。

- 普通路灯花清雾半径为 4 格。变身倒计时不少于 50 帧时半径为 3 格，低于 50 帧后扩大到 18 格，变身完成后保持 18 格。
- 倒计时低于 50 帧或变身完成后，场上罐子会逐步达到全透明，无需在路灯花附近。
- 同样的状态会解除路灯花揭示女忍者僵尸的距离限制。

修改器的“路灯花必定变身”选项通过现有 RNG Hook，在路灯花初始化期间临时将 `RandomNumbers.NextNumber(100)` 固定为 0。这样会完整执行游戏原生变身分支，并在初始化结束后恢复原有 RNG 状态。

源码入口为 `Lawn/Plant.cs` 的 `PlantInitialize()` 和 `UpdatePlantern()`，以及
`Board.UpdateFog()`、`GridItem.UpdateScaryPot()` 和 `Zombie.UpdateNinja()`。
