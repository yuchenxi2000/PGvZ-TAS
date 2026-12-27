# 「花瓶终结者」和「打僵尸」跨布局读档时卡槽异常

这是 PGvZ 1.4.5 的原生读档缺陷，已在未安装模组的游戏中复现。

## 复现条件

1. 使用电脑版（经典）布局进入「花瓶终结者」或「打僵尸」，在卡槽仍隐藏时保存关卡进度并返回主菜单。
2. 将游戏切换到手机版布局，再继续该关卡。
3. 获得阳光后，卡槽仍可能留在屏幕上方，无法按手机版布局从左侧滑入。

## 原生原因

经典布局的 `SeedBank.MoveToHidden()` 将卡槽放到屏幕上方，此时 `mY < 0`，`mX >= 0`。
原生存档通过 `GameObject.Sync()` 保存这两个坐标。「花瓶终结者」和「打僵尸」属于 `IsChallengeWithoutSeedBank()`
判定为真的玩法，但分别有 1 个和 3 个卡槽。

切到手机版布局后读档，`SeedBank.Sync()` 会按当前布局重算卡片位置和尺寸。
`SeedBank.RestorePositionAfterLoad()` 在这两种玩法中保留了存档里的种子栏坐标。
随后 `Challenge.Update()` 在已有阳光或阳光正在被收集时调用 `SeedBank.UpdateSlideIn()`，
而手机版分支只会在 `mX < 0` 时沿 X 轴移动卡槽。因此残留的负 `mY` 无法通过正常的滑入逻辑归零。

源码入口为 PGvZ 1.4.5 的 `Lawn/SeedBank.cs`、`Lawn/GameObject.cs`、`Lawn/Challenge.cs`、
`Lawn/LawnApp.cs` 中的 `IsChallengeWithoutSeedBank()` 和 `Lawn/Board.cs` 中的 `GetNumSeedsInBank()`。
