# 全屏按钮与快捷键

本文依据 PGvZ 1.4.3 的反编译源码记录全屏入口，并对照历史版本。

## 主菜单入口

1.4.3 的 `GameSelector` 没有全屏按钮。`GameSelectorButtons.FullScreen` 仍保留，
但 `ButtonDepress()` 的对应分支只执行 `break`。1.2.6 曾在 `InitMainSmallButton()`
创建 ID 127 的全屏按钮并调用 `ToggleFullscreen()`。本地 1.3.0 和 1.3.1 样本也已移除按钮。

## 全屏功能保留

1.4.3 的 `Sexy.WidgetManager.KeyDown()` 检查 Return 和 Alt 状态
（`mKeyDown[18]`，合并左右 Alt），随后直接调用 `mApp.ToggleFullscreen()`。
因此 Alt+Enter 是控件分发前处理的全局快捷键，不依赖旧主菜单按钮。

`Sexy.SexyAppBase.ToggleFullscreen()` 委托给 `Sexy.Main.ToggleFullscreen()`，后者
处理显示模式、窗口尺寸、缩放和 `mGameConfig.mFullscreen` 配置。需要直接切换全屏时
可调用 `GetLawnApp().ToggleFullscreen()`，仍须在游戏主线程执行。

`NewOptionsDialog.CheckboxChecked()` 也残留了 ID 14 调用 `ToggleFullscreen()` 的
分支，但构造与 `AddedToManager()` 中没有对应的全屏复选框，并不是一个可以直接
取消隐藏的现成控件。

## 修改器入口

游戏内第 5 页「显示与彩蛋」、第 6 页「关卡与速度」和网页「快捷操作」都提供「切换全屏」按钮。GUI 分发器在游戏主线程调用
`cheat_actions.ToggleFullscreen()`，由该方法同步调用 `GetLawnApp().ToggleFullscreen()`。
此操作不依赖 Board，可用于主菜单或关卡内；不依赖旧主菜单按钮及其图标资源。

## 源码导航

- `Lawn/GameSelector.cs`：`InitMainSmallButton`、`AddedToManager`、布局方法、`ButtonDepress`。
- `Lawn/GameSelectorButtons.cs`：保留的 `FullScreen` 枚举值。
- `Lawn/NewOptionsDialog.cs`：构造方法、`AddedToManager`、`CheckboxChecked`。
- `Sexy/WidgetManager.cs`：`KeyDown` 中的 Alt+Enter 分支。
- `Sexy/SexyAppBase.cs`、`Sexy/Main.cs`：`ToggleFullscreen`。
