# 僵尸魅惑的目标限制

本文依据 PGvZ 1.4.3 的反编译源码，记录 `Zombie.ApplyMindControl()` 的目标筛选和“所有僵尸可被魅惑”选项。

## 原版行为

`Zombie.ApplyMindControl()` 对已经魅惑、死亡或正在死亡的目标直接返回；它还排除 `Boss`、`RobotTitan`、`RedeyeRobotTitan`、`Gargantuar`、`RedeyeGargantuar`、`Zamboni`、`Catapult`、`Bungee` 和仍带雪橇的 `Bobsled` 小队。通过检查后，它调用 `StartMindControlled()`，生成魅惑粒子，检查关卡奖励，并刷新动画速度。`StartMindControlled()` 设置 `mMindControlled = true`，还会处理舞者僵尸和伴舞僵尸及其他僵尸的关联引用。

魅惑香蒲子弹和魅惑香蒲落地时的范围效果都会调用 `ApplyMindControl()`。魅惑菇被啃食时，`Zombie.AnimateChewSound()` 在发动植物技能后直接调用 `StartMindControlled()`，不经过上述类型筛选。

## 修改器实现

“所有僵尸可被魅惑”是“特性修改”中的独立开关。`pgvztool/hook.py` 挂钩 `Zombie.ApplyMindControl()`：先执行原方法；若它没有转换存活目标且开关已开启，则补做与原方法一致的魅惑效果。已经魅惑、死亡或正在死亡的僵尸仍按原版处理。此开关适用于所有调用 `ApplyMindControl()` 的效果，与“魅惑香蒲必能魅惑”的概率开关互不依赖。

雪橇车僵尸小队仍在载具上时，钩子会一起转换队长和队员，并在调用 `StartMindControlled()` 后恢复队员与队长的关联，避免原方法断开引用后破坏小队的更新逻辑。

「僵尸无敌」优先于两个魅惑开关。`ApplyMindControl()` 在阵营切换前返回。魅惑菇仍会在被咬时消耗，`AnimateChewSound()` 跳过阵营切换及后续成功结算，`EatPlant()` 也跳过对应的舞者僵尸相关成就。已被魅惑的僵尸和使用魅惑僵尸卡直接放置的友方僵尸保留其阵营。

该选项解除的是**魅惑状态的类型限制**。僵尸博士、投石车僵尸、巨人僵尸等的专属技能仍由原版 AI 控制；游戏没有为这些原本免疫魅惑的类型定义完整的友方技能行为，因此它们进入魅惑状态后，部分技能仍可能影响植物或召唤敌方僵尸。

友方状态如何应用于血条和移除操作，见[僵尸血条](../other/rendering.md#僵尸血条)
和[场地移除接口](../../mod/internals/cheat-gui-protocol.md#场地移除)。

## 反编译源码导航

- `Lawn/Zombie.cs`：`ApplyMindControl`、`StartMindControlled`、`AnimateChewSound`、`EatPlant`、`IsBobsledTeamWithSled`、`GetBobsledPosition`、`UpdateActions`、`UpdateBoss`。
- `Lawn/Projectile.cs`：`DoImpact` 中的魅惑香蒲刺命中路径。
- `Lawn/Plant.cs`：`Update` → `UpdateAbilities` 中的魅惑香蒲落地范围效果。
