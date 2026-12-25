# 图鉴立绘遮挡

依据 PGvZ 1.4.3 的反编译源码核对。

## 原生遮挡

`LawnApp.ShouldCensorTachie()` 按操作系统判断。Android 和 iOS 返回 `true`，其他平台
返回 `false`。`AlmanacDialog` 创建下列两种静态立绘时，会根据该结果设置 `IMAGE_TACHIE_PATCH`。

| 植物 | 补丁偏移 |
|---|---|
| 魅惑菇 `Hypnoshroom` | `(1523, 1485)` |
| 金盏花 `Marigold` | `(1656, 1264)` |

`TachieWidget.DrawPage()` 通过 `Graphics.DrawImageWithOpaquePatch()` 合成立绘。

## 修改器接入

安卓游戏内第 1 页和手机网页「常用修改」中的「去除立绘遮挡」对应 `CheatOption.disableTachieCensor`，默认开启。
桌面端原生没有这层遮挡，面板和网页均隐藏该选项。修改器直接挂钩 `LawnApp.ShouldCensorTachie()`。
开启时返回 `false`，关闭时沿用原方法。补丁在创建立绘时设置，因此切换后需要关闭并重新打开立绘。
该钩子已有游戏内验证记录。

## 源码导航

- `Lawn/LawnApp.cs` 的 `ShouldCensorTachie()` 检查平台。
- `Lawn/AlmanacDialog.cs` 的 `MouseUp()` 在处理立绘按钮时创建静态立绘并设置补丁。
- `Lawn/TachieWidget.cs` 的 `DrawPage()` 按立绘缩放绘制补丁。
- `pgvztool/hook.py` 的 `LawnApp__ShouldCensorTachie()` 应用修改器选项。
