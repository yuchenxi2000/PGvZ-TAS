# 键盘输入与输入法

本文依据 PGvZ 1.4.3 的反编译源码记录键盘事件链，以及修改器为非英文输入法所做的适配。

## 游戏输入链

桌面版在 `Sexy.Main.HandleInput()` 中调用 MonoGame 的 `Keyboard.GetState()`。新按下的物理键依次传给：

```text
Keyboard.GetState
  -> WidgetManager.KeyDown(KeyCode)
  -> 当前焦点 Widget.KeyDown(KeyCode)
  -> Board.KeyDown(KeyCode)（关卡内）
```

这条链传递物理 `KeyCode`，不依赖当前输入法。游戏的字符输入则来自另一条链：

```text
SDL 文本输入/输入法
  -> SdlIMEHandler.TextInput
  -> WidgetManager.KeyChar(SexyChar)
  -> 当前焦点 Widget.KeyChar(SexyChar)
```

中文等输入法会先把字母放入组合串并显示选词框，因此字母不一定立即产生 `KeyChar`。数字还可能被候选词选择逻辑吞掉。游戏原生快捷键主要写在 `Board.KeyChar()` 中，所以也受该问题影响。

## 修改器适配

`pgvztool/keybinds.py` 中的 `KeybindHandler` 统一管理配置、物理映射、输入法状态和功能分发，并将常用 ASCII 字母、数字、控制键和美式键位标点转换为 `(KeyCode, Shift)`。`pgvztool/hook.py` 仅保留项目要求集中声明的 Hook，并将 `Board.KeyDown()` 等事件委托给处理类。

桌面 SDL 后端在 `Board` 获得焦点时关闭文本组合，因此按下字母快捷键前输入法不会建立组合串，也不会显示或闪烁选词框。焦点离开 `Board` 后立即恢复文本组合，用户名等文本框仍可正常输入。正式入口随游戏启动后台加载。`Board.Draw()` 还会补做状态同步，以覆盖挂钩安装前已经获得焦点的 Board。

安卓后端不会执行桌面 SDL 的开关操作。安卓软键盘仍走平台文本输入，外接物理键盘能否产生 `KeyDown` 由系统和 MonoGame 后端决定。

## 修改器输入框

PC 版 1.4.5 实测，IronPython 为原生 `Sexy.EditListener` 生成接口实现时在 `NewTypeMaker.StoreOverriddenMethod` 抛出索引越界异常。`pgvztool/ingame_ui.py` 中的 `TextInput` 直接继承 `Sexy.IMECompatibleWidget`。桌面端通过 `GotFocus()` 和 `LostFocus()` 维护 `WidgetManager.mIMEHotWidget`，热区使用控件的绝对逻辑坐标。

`KeyChar()` 按字段接收字符。资源和坐标限制为十位以内的整数，速度还接受小数点和斜杠，最多 40 个字符。布阵码会去掉空白，只允许 Base64 字符，最多 4096 个字符。搜索可输入中英文，最多 48 个字符。`KeyDown()` 处理光标、删除、全选和结束编辑。回车、Tab 或 Esc 结束编辑，不提交数值。

PGvZ 1.4.5 的 `WidgetManager` 将左右 Ctrl 合并到 `mKeyDown[17]`。macOS 重构版的 MonoGame 将左右 Command 映射为 `Keys.LeftWindows` 和 `Keys.RightWindows`。`Main.HandleInput()` 只提前分发 Shift、Ctrl 和 Alt，其余按键按键码升序分发。同一帧按下 Command 和 V 时，V（86）先于 Command（91 或 92）到达输入框。因此 macOS 输入框从 `Keyboard.GetState()` 读取 Command 状态，`KeyDown()` 和 `KeyChar()` 共用这一判断，避免漏掉快捷键或把字母写入输入框。

仅在主动复制或粘贴时，从 `AppContext.BaseDirectory` 加载游戏随附的 SDL2。Windows 使用 `SDL2.dll`，macOS 使用 `libSDL2.dylib`。剪贴板文本按 UTF-8 编解码，读完后调用同一库的 `SDL_free()` 释放缓冲区。

PC 的 `Sexy.Main.HandleInput()` 在 Delete 松开时先发 `KeyUp()`，随即调用 `WidgetManager.BackButtonPress()`。输入框记录松键时的更新帧号，`ZBCheatDialog.BackButtonPress()` 钩子在同一帧消费这次返回，避免删字时最小化。普通返回先收起下拉列表或结束编辑，其余情况交给游戏原逻辑。

### 安卓软键盘

以下依据安卓 1.4.5 APK 的 `Lawn.dll` 和 `MonoGame.IMEHelper.Common.dll` 静态分析，尚未在模拟器或真机验证。

- `Sexy.Main.Initialize()` 创建 `AndroidIMEHandler`。它用屏幕外的单行 `EditText` 接收文字，每次 `TextChanged` 逐字符发送后清空文本。可打印字符走 `KeyChar()`，控制字符走 `KeyDown()` 和 `KeyUp()`，退格由 `KeyPress` 中的 `Keycode.Del` 转发。输入法的组词、删除和完成键行为仍需实测。
- `WidgetManager.TouchBegan()` 先设置焦点，`TouchEnded()` 先调用 `HandleGlobalIME()`，再向按下时的控件派发局部触摸坐标。原版打开键盘后在后台等待 300 毫秒，再读取当时的 `mIMEHotWidget` 并移动它。此时焦点可能已切换，修改器也可能已复用该控件。
- 修改器在安卓上不将输入框注册为热控件。手指在同一输入框内松开时调用游戏的 `StartTextComposition()`，失焦时调用 `StopTextComposition()` 并复位。系统收起键盘后 `Enabled` 可能仍为真，再次点按会重启输入。原版停止输入会访问 `CurrentFocus.WindowToken`，Activity 失去焦点时跳过这一步。
- `AndroidGameActivityIME.OnGlobalLayout()` 以 `GetWindowVisibleDisplayFrame()` 更新矩形，`VirtualKeyboardHeight` 返回该矩形的**可见高度**。面板在游戏主线程用 `ScreenScales.InvMapTouchY()` 换算可见下边界，只在空间不足时上移输入框。
- `Sexy.EditWidget.ProcessKey()` 中复制、剪切和粘贴的分支仍为 `NotImplementedException`。APK 也不附带桌面 SDL2 库。安卓布阵页不显示复制、粘贴按钮，不调用桌面剪贴板。输入法自行提交的文本仍走普通字符通道。

## 兼容边界

- 常用 ASCII 键位使用物理映射，不受中英文输入法影响。
- 标点的物理映射采用 MonoGame `Keys.Oem*` 的常见美式布局。若特殊键盘布局仍拦截或改变键位，可切换英文输入法。
- 如果 `keybinds.txt` 使用无法映射的 Unicode 单字符，修改器不会在 `Board` 中完全关闭文本组合，而是保留 `KeyChar` 兼容路径。
- `WidgetManager.SetFocus()` 负责界面切换时同步状态；窗口重新获得焦点时由 `WidgetManager.GotFocus()` 再次同步。

## 反编译参考

- `Sexy/Main.cs`：`Initialize()` 中的 `SdlIMEHandler.TextInput` 注册，以及 `HandleInput()` 的物理键轮询。
- `Sexy/WidgetManager.cs`：`SetFocus()`、`GotFocus()`、`KeyDown()`、`KeyChar()` 和 `HandleGlobalIME()`。
- `Sexy/EditWidget.cs`：文本框获得和失去焦点时的 IME 热区状态。
- `Lawn/Board.cs`：关卡内 `KeyDown()` 与 `KeyChar()` 的原生快捷键逻辑。
