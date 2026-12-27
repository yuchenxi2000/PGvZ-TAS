# 植物与僵尸无敌的结算入口

植物无敌和僵尸无敌用于挡住敌方伤害、秒杀和强制移除。植物无敌也保护毁灭菇爆炸格内的其他植物。铲除、种植替换、单位的自毁、主动清场和关卡结算照常处理。本文的游戏调用路径依据 PGvZ 1.4.3 的本地反编译源码。

## 死亡、失去行动能力与离场

`Plant.Die()` 会标记死亡、移除效果，并处理地格和缠绕水草的目标。`Zombie.DieNoLoot()` 会移除动画和附着效果、标记死亡，并清理雪橇车僵尸小队成员、飞贼僵尸的目标或僵尸博士的关联对象。`Zombie.DieWithLoot()` 先调用 `DieNoLoot(true)`，再按条件掉落战利品。`giveAchievements` 只控制部分结算和成就逻辑，无法区分伤害、自毁和流程清理。

行为被取消时，应在扣血、设置致死状态或移除动画之前拦截。`Zombie.IsDeadOrDying()` 也把 `ZombieMowered`、`ZombieBurned` 和 `ZombieDying` 算作死亡。植物进入 `mSquished`、`Dying` 或被飞贼僵尸提起的状态后，也可能已经无法正常行动。仅拦截最终死亡调用会留下这些状态。

## 植物无敌

| 来源 | 当前行为与边界 |
|---|---|
| 啃食 | 在 `Zombie.EatPlant()` 内把扣血值置零，跳过我是僵尸关卡中啃食向日葵的阳光结算，也让零血植物免受本次啃食的死亡结算。原版啃食和植物反伤仍会执行。 |
| 投射物 | `Projectile.CheckForCollision()` 和 `UpdateLobMotion()` 只在命中植物、扣血前把伤害置零。原版伤害查询和 `DoImpact()` 命中魅惑僵尸的流程独立执行。 |
| 压扁、地刺王磨损、小丑僵尸爆炸、萝卜伞挡车 | 通过 `Plant.Squish()`、`SpikeRockTakeDamage()`、`Board.KillAllPlantsInRadius()` 和 `Plant.Update()` 保护。压扁时仍允许灰烬植物和就绪的土豆雷发动一次性技能。`Zombie.SquishAllInSquare()` 跳过该次压扁的 `mPlantsEaten` 增量。`Plant.DoRowAreaDamage()` 保留普通地刺扎车的攻击并跳过地刺自身的死亡。 |
| 敌方辣椒僵尸 | `Zombie.UpdateZombieJalapenoHead()` 只跳过 `mPlantsEaten` 增量与 `Plant.Die()` 调用。火焰、音效和僵尸本身的结算照常执行。「辣椒僵尸不爆炸」则跳过整个方法。 |
| 墓碑覆盖 | `Challenge.GraveDangerSpawnGraveAt()` 只保留墓碑生成。「打僵尸」的 `Challenge.WhackAZombiePlaceGraves()` 跳过杀死选中格植物的调用，沿用原版选格和墓碑生成逻辑。 |
| 毁灭菇 | `Plant.DoSpecial()` 跳过 `KillAllPlantsNearDoom()` 的同格清除调用，保留毁灭菇对僵尸的攻击、弹坑和自身消耗。 |
| 飞贼僵尸偷走植物 | `Zombie.BungeeStealTarget()` 阻止新抓取。抓取后才开启时，既有目标仍由 `BungeeLiftTarget()`、`BungeeDie()` 或 `BungeeDropPlant()` 完成原版流程。 |

## 僵尸无敌

| 来源 | 当前行为与边界 |
|---|---|
| 普通伤害、护具与燃烧 | `Zombie.TakeDamage()` 和 `ApplyBurn()` 拦截普通受击。`TakeHelmDamage()` 与 `TakeShieldDamage()` 额外保护「打僵尸」与坚果保龄球中的护具。两个护具钩子允许 `LoadingComplete()` 用零伤害刷新读档外观。「打僵尸」对无头盔目标的 `DieWithLoot()` 也受到保护。 |
| 割草机 | `LawnMower.MowZombie()` 保留割草机启动和命中效果。泳池车的 `DieWithLoot()` 和陆地车的 `MowDown()` 分别跳过，因此僵尸不会因命中而掉头、掉护具或进入 `ZombieMowered`。开启前已进入死亡状态的僵尸继续结算。 |
| 大嘴花、缠绕水草 | 大嘴花和超级大嘴花在吞食结算帧直接判为咬空。缠绕水草跳过新抓取。已经抓住目标时，在 `Plant.Die()` 或 `UpdateTanglekelp()` 原来击杀目标的位置解除拖拽、清除水草的附着动画。 |
| 三叶草 | 播放原版音效并吹雾，跳过吹飞、清除僵尸方符咒和解除僵尸方封印。在吹飞途中开启时，于 `UpdateZombiePosition()` 清除通用吹飞标记。 |
| 玩法退场与自毁 | `DieWithLoot()` 由原版继续处理正常结算，包括气球因玩法规则落水时的离场。僵尸博士收回飞贼僵尸时，单独拦截由黄油定身导致的死亡调用。小丑僵尸和辣椒僵尸继续走原版自毁，窝瓜僵尸在落地收尾分支可对自身应用原版伤害。 |

魅惑免疫优先于「所有僵尸可被魅惑」和「魅惑香蒲必能魅惑」。[魅惑菇](../../game-mechanics/zombies/zombie-mind-control.md)被咬时仍会消耗，[魅惑香蒲尖刺](../../game-mechanics/plants/hypno-cattail.md)命中后销毁。魅惑香蒲落地范围效果也由 `ApplyMindControl()` 拦截。

## 验证要点

单位存活时，应能继续移动、攻击或被正常选中。泳池车和陆地车需要分别验证。还应覆盖火爆辣椒清行、「打僵尸」墓碑覆盖、两种坚果保龄球护具路径、零血啃食、僵尸豌豆击中魅惑僵尸和窝瓜僵尸落地自毁。范围型钩子还需核对开关关闭时的原版命中、音效和结算。

## 反编译源码导航

| 文件 | 方法 |
|---|---|
| `Lawn/Plant.cs` | `Die`、`Update`、`UpdateAbilities`、`Squish`、`SpikeRockTakeDamage`、`DoRowAreaDamage`、`UpdateUmbrella`、`UpdateChomper`、`UpdateSuperChomper`、`UpdateTanglekelp`、`BlowAwayFliers`、`UpdateBowling`、`DoSpecial`、`KillAllPlantsNearDoom` |
| `Lawn/Zombie.cs` | `EatPlant`、`DieNoLoot`、`DieWithLoot`、`IsDeadOrDying`、`TakeDamage`、`ApplyBurn`、`MowDown`、`UpdateMowered`、`LandFlyer`、`UpdateZombiePosition`、`BungeeStealTarget`、`BungeeLiftTarget`、`BungeeDie`、`BungeeDropPlant`、`UpdateZombieJackInTheBox`、`UpdateZombieJalapenoHead`、`UpdateZombieSquashHead`、`CheckForBoardEdge` |
| `Lawn/Projectile.cs`、`Lawn/LawnMower.cs` | `CheckForCollision`、`UpdateLobMotion`、`DoImpact`、`MowZombie` |
| `Lawn/Challenge.cs`、`Lawn/Board.cs` | `GraveDangerSpawnGraveAt`、`WhackAZombiePlaceGraves`、`MouseDownWhackAZombie`、`IZombieEatBrain`、`CornRouletteUpdate`、`RemoveAllZombies`、`RemoveZombiesForRepick` |
