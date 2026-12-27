# 萝丝（钉耙）的选用与放置

在游戏代码中，萝丝的选卡按钮叫 `mRoseButton`，库存对应 `StoreItem.STORE_ITEM_RAKE`，场上的物件类型是 `GridItemType.Rake`。以下流程依据 PGvZ 1.4.3 的反编译源码核对。

## 原版禁用范围

`Board.CanPlaceRake()` 优先允许花瓶终结者模式。其余模式根据 `StageHasZombieWalkInFromRight()` 等检查排除下列关卡：

- 「僵尸博士的复仇」和「僵尸博士的复仇2」，以及冒险和快速游戏的第 50 关。
- 「打僵尸」、冒险和快速游戏的第 15 关，以及使用 `CSWhackAZombieLevel` 的自定义关卡。
- 「我是僵尸」系列的前九关和「我是僵尸-（无限）」，以及使用 `CSIZombieLevel` 的自定义关卡。
- 急冻先锋、松鼠、僵尸水族馆、休闲花园和智慧树。
- 另行排除「僵尸迷阵」和「僵尸迷阵 旋风」。

## 选用和放置流程

- 选卡界面用 `CanPlaceRake()` 初始化和切换萝丝按钮，库存为零时隐藏按钮。`SeedChooserScreen.CloseSeedChooser()` 将选中状态写入 `Board.mDoPlaceRose`。
- 在 PGvZ 1.4.5 中，电脑版选卡界面的萝丝卡面来自 `Resources.IMAGE_CLASSIC_SEEDPACKET_ZORROSE`，手机版布局来自 `AtlasResources.IMAGE_SEEDPACKET_ZORROSE`。轻松放置的钉耙图标使用当前布局的卡面。
- 僵尸博士关在 `CutScene.StartLevelIntro()` 就调用 `PlaceLawnItems()`。此时玩家尚未确认选卡，`mDoPlaceRose` 仍为假，而 `mPlacedLawnItems` 已置为真，之后原版不会再次布置场地。开启“解锁萝丝”时，修改器在确认选卡后检查这个标记，已完成布置且选中了萝丝时调用 `Board.PlaceRake()`。已经有萝丝或处于生存换轮选卡时跳过补放。
- 无选卡关卡通过 `CutScene.Update()` 或 `CancelIntro()` 显示原生确认框。若场地已经布置，`LawnMessageBoxDone()` 在确认使用后直接调用 `Board.PlaceRake()`。
- `Board.PlaceRake()` 检查库存和选中状态，非花瓶终结者模式还会检查 `CanPlaceRake()`。原生选址只取前五行中的普通陆地、浅水和高地，选址成功后才扣库存并创建萝丝。全水行的大泳池等场地没有候选行，解锁后仍不会生成萝丝。
