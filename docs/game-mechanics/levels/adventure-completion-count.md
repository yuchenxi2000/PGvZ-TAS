# 冒险模式通关周目计数

本文依据 PGvZ 1.4.3 的反编译源码，记录 `PlayerInfo.mFinishedAdventure` 的含义和边界。

`mFinishedAdventure` 是 C# `int`，表示已经完成的冒险模式周目数，新档案初始值为 0。玩家通关冒险模式第 50 关后，`LawnApp` 将关卡重置为 1，并对该字段加一。游戏在存档中通过 `SyncInt` 保存该字段，旧格式读取路径使用 `ReadLong`；此处的 `Long` 仍对应 32 位整数。

因此可以直接设置为 `int.MaxValue`，即 `2147483647`。修改器的“冒险已通关周目”输入范围为 0 至此值，默认输入 2。设置后在主菜单刷新关卡选择界面。这个默认值只是输入框初始值，点击按钮时才会修改存档。

`LawnApp.HasFinishedAdventure()` 直接判断 `mFinishedAdventure > 0`，没有另一个专门存储“首周目完成”的布尔值。但模式入口有独立的 `mHasUnlockedMinigames`、`mHasUnlockedPuzzleMode`、`mHasUnlockedSurvivalMode` 标志，关卡开放进度还由 `mMiniGamesUnlocked`、`mMiniGamesUnlockable`、`mVasebreakerUnlocked`、`mIZombieUnlocked` 控制。新档案仅修改通关次数不会更新这些值，所以部分模式仍锁定。

`LawnApp` 会在冒险完成第 22 关后解锁首批小游戏，在完成第 36 关后解锁益智入口。初次解锁时，小游戏开放 3 关，花瓶终结者与我是僵尸各开放 1 关。首周目通关会将小游戏可逐步开放数设为 20，并按已通关的前三个小游戏增加开放数。若通关时仍未解锁某个模式，也会补做该模式的初次解锁。“冒险已通关周目”只修改 `mFinishedAdventure`，不修改这些独立的模式解锁标志或开放关卡数。

黄金向日葵奖杯另由 `LawnApp.EarnedGoldTrophy()` 判断：只要已完成至少一周目，并且小游戏、益智、生存模式的奖杯合计达到 48 枚。这个判断本身不以二周目为门槛；设置 `mFinishedAdventure` 为 2 或更高也不会自动获得奖杯。各模式的奖杯由独立的 `mChallengeRecords` 存储，周目设置不会修改它们。

1.4.3 的 `Lawn.csproj` 关闭了溢出检查。若在计数为 `2147483647` 时再次通关冒险模式，`mFinishedAdventure++` 会回绕到负数，使依赖已通关周目数的判断失真。`Board.GetLevelRandSeed()` 也把该字段乘以 101 参与关卡随机种子计算，大数时该计算会回绕；这不妨碍字段存储为 `int.MaxValue`。

## 反编译源码导航

| 文件 | 位置 |
|---|---|
| `Lawn/PlayerInfo.cs` | 周目及模式解锁字段、`UnlockFirstMiniGames`、`UnlockPuzzleMode`、`Sync` |
| `Lawn/LawnApp.cs` | `HasFinishedAdventure`、`GetNumTrophies`、`EarnedGoldTrophy`、`TrophiesNeedForGoldSunflower`、冒险模式通关与解锁 |
| `Lawn/ChallengeScreen.cs` | `gChallengeDefs` 定义奖杯所属页面和模式 |
| `Lawn/GameSelector.cs` | 益智模式入口按标志判断，生存模式入口按通关次数判断 |
| `Lawn/Board.cs` | `GetLevelRandSeed` 使用字段 |
| `Lawn.csproj` | `CheckForOverflowUnderflow` 为 `False` |
