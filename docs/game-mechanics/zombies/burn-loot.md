# 燃烧致死时的掉落位置

PGvZ 2.0.2 中，火爆辣椒烧死正在入水的海豚骑士、跃起的海豚骑士或正在入水的潜水僵尸时，可能在清行中途弹出空引用异常。用原版程序集离线调用 `Plant.BurnRow()`，开启和关闭高级画面均能复现。截图中 `Zombie.GetDrawPos()` 的原始源码第 3133 行对应海豚骑士入水分支。

## 动画与判定框

`Zombie.Update()` 开始时会让判定框缓存失效。火爆辣椒按行筛选目标，`EffectedByDamage()` 在这三个阶段直接检查伤害范围标志的第 4 位（从 0 起算），可以跳过通常会计算判定框的屏幕边界检查。

`ApplyBurn()` 通过 `DieWithLoot()` 结算死亡。`DieNoLoot(true)` 先移除身体动画并将 `mBodyReanimID` 置空，再检查是否生成通关奖励。随后 `DropLoot()` 检查普通掉落。两种奖励都可能调用 `GetZombieRect()` 计算位置。

如果已有缓存，游戏会直接使用判定框。缓存无效时，`GetDrawPos()` 在 `DolphinIntoPool`、`DolphinInJump` 和 `SnorkelIntoPool` 三个阶段需要读取身体动画的 `mAnimTime` 来计算水面裁剪高度，此时动画已经移除，因而报错。正常骑行的 `DolphinRiding` 不依赖动画进度。

## 修改器处理

[`Zombie__ApplyBurn`](../../../pgvztool/hook.py) 在检查僵尸无敌后，仅对上述三个阶段中仍存活且有身体动画的目标提前调用 `GetZombieRect()`。原版死亡结算复用该缓存，普通掉落取判定框水平中心和四分之一高度处，通关奖励取中心。重复燃烧已死亡目标时仍由原版提前返回。
