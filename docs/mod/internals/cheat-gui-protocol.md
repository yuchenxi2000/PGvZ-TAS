# 修改器通信协议

## 整体架构

游戏内面板和网页共用游戏主线程上的开关、放置器和动作表。面板在本地直接调用，无需 HTTP 会话。网页通过本机服务提交请求。

```
浏览器 (gui/index.html + gui/js/)
    ├─ 本机 HTTP (58080–58089) → 静态文件和 JSON API
    │                                  ↕ 请求 / 结果
    │                             GuiDispatcher
    │                                  ↕ 游戏主线程 run_pending()
    │                     CheatActions / Placer / SyncRegistry
    └─ Python 调试（手动发送时）→ 游戏内置 WebSocket /Py
```

- `gui/js/connection.js` 负责 HTTP 请求、页面会话和状态同步。
- `gui/js/debug.js` 负责调试页的自定义 Python 代码。它只在用户发送代码时建立 WebSocket。
- `gui/js/options.js` 定义网页开关分组和连接前的默认值，`gui/js/app.js` 负责 Vue 界面与业务交互，
  `gui/js/terrain.js` 负责地形草稿与拖选。
- `pgvztool/ingame_ui.py` 处理面板布局、输入和事件，`pgvztool/ingame_pages.py` 定义分页并读取共用列表。`pgvztool/settings.py` 负责启动恢复和设置写入。
- `pgvztool/gui_http.py` 提供静态文件、启动状态以及 JSON 请求和轮询接口。
- `pgvztool/dispatcher.py` 管理请求队列、动作映射和结果，`pgvztool/sync.py` 管理会话与状态版本。
- `pgvztool/hook.py` 提供主线程执行入口。动作在 `cheat_actions.py`、`placer.py` 和 `speed.py` 中同步执行。

网页普通按钮调用 `sendAction(name, args)`，开关与放置器选项调用 `applyState(state)`。
HTTP 线程只读已发布的响应数据。读取或修改游戏对象的业务逻辑均由主线程执行。

## 启动就绪探测

游戏在 `Main.Initialize()` 中执行顶层模组，随后才通过 `base.Initialize()` 进入
`Main.LoadContent()`。正式入口 `cheat-gui.py` 在主线程配置搜索路径并启动后台线程。
HTTP 模块加载、版本文件读取和端口监听均在后台进行。模组加载线程每 100 毫秒检查
`Sexy.GlobalStaticVars.gSexyAppBase.mLoadingThreadStarted`。
该标志晚于 `Constants.Load*()`、`GlobalStaticVars.initialize()` 和 `LawnApp.Init()/Start()`。
观察到它之后才导入 `pgvztool`、加载 `pgvz` 和安装钩子。具体顺序见
[游戏启动与模组加载机制](game-startup-and-mod-loading.md#pgvztool-的延迟加载)。

`/api/status` 返回本次启动的 `instance`、Python 调试端口 `debugPort` 及其读取错误 `debugPortError`、
加载是否结束的 `ready`、`error`（导入失败的完整调用栈）、
`version`、`modVersion` 和 `supportedVersions`。版本声明从 `pgvz/version.py` 独立读取，因此包导入
失败时仍可提示游戏与模组版本是否匹配。网页在 `ready:false` 时继续询问，加载失败时显示错误。

### 启动错误日志

`cheat-gui.py` 在加载 HTTP 模块前定义 `_log_error()`，并通过 `create_server()` 传给
`GuiRuntime`。入口启动、HTTP 服务、版本读取、Python 调试端口读取或模组导入出错时，
按本地时间将阶段和异常调用栈追加到 `mods/pgvztool-error.log`，同时尝试输出到游戏控制台。
若标准库无法格式化调用栈，则记录异常类型和消息。写日志失败不影响网页返回原始错误。

启动时不遍历安装目录。HTTP 端口依次尝试绑定，全部失败才记录最后一次异常。
无论绑定是否成功，都会启动模组加载线程。`/api/status` 只读取状态，不触发加载。

## HTTP 接口

HTTP 服务在 `127.0.0.1` 依次尝试绑定 `58080` 至 `58089`，成功后停止尝试，并在该端口提供静态文件和 JSON API。网页在同一地址使用相对路径访问接口。
`Host` 仅接受 `localhost` 和 `127.0.0.1` 的实际监听端口，并检查请求携带的 `Origin`。
POST 接口要求 JSON 和 `X-PGvZ-Instance`，旧进程的请求到达新进程时返回 HTTP 409。

| 接口 | 用途 |
|---|---|
| `GET /api/status` | 查询启动状态、版本和 Python 调试端口 |
| `POST /api/request` | 提交动作、设置、会话或快照请求，返回入队确认 |
| `POST /api/poll` | 按 `_clientId` 领取结果和 `revision` 之后的状态更新，可附带 `acknowledged` 与 `cancelled` 请求 ID |

`/api/poll` 返回 `results` 和 `updates`。网页有待处理动作时每 100 毫秒轮询一次，
已连接且空闲时每秒轮询一次，同一时刻最多一个轮询在途。

## Python 调试通道

PGvZ 1.4.5 的 `IronPyInteractive.Serve()` 调用 `FindAvailablePort()` 从 `8080` 开始选择可用端口，
创建私有静态字段 `mWS` 指向的 WebSocket 服务，再调用 `PyHub.Initialize()` 加载顶层模组。
此时端口已确定，服务要等模组加载结束后才调用 `mWS.Start()` 开始监听。
`WebSocketServer.Port` 只返回构造期间由 `init()` 写入的整数 `_port`，启动监听时不会修改它。

`gui_http.py` 的 `create_server()` 在尝试绑定 HTTP 端口前创建一个 `GuiRuntime`。
构造函数通过反射读取一次 `mWS.Port`，将结果存入 `debug_port`，失败时将原因存入
`debug_port_error`。正式入口在后台线程完成这一步。即使修改器仍在加载或导入失败，
`/api/status` 也可以返回 `debugPort`。端口读取失败时该字段为 `null`，原因由 `debugPortError`
单独返回，不影响 HTTP 服务启动和普通操作。端口读取成功时 `debugPortError` 为 `null`。

首次查询期间网页提示正在获取端口，获取成功后用一行文字显示当前端口。网页只判断是否取得
`debugPort`，不再校验类型和范围。状态请求或端口读取失败时显示原因，取得端口前禁用「发送代码」。
只有点击「发送代码」才连接游戏报告的本机端口，网页不探测其他端口。
HTTP 连接失效时关闭旧调试连接并丢弃待发代码，重连后重新获取端口。

PGvZ 1.4.3 的顶层模组由 `RunAllModules()` 创建独立作用域，`PyHub.OnMessage()` 在回调线程
使用共享的交互作用域 `mPyScope`。两条路径共享 `sys.modules`。调试页可在修改器就绪后
向交互作用域导入 `pgvz` 和 `pgvztool` 的辅助接口。调试服务返回 `execution` 事件，
表达式结果是 Python 的 `repr()` 文本，异常正文在 `result`，另有独立的 `output` 日志事件。
Python 调试代码调用游戏对象时仍需遵守主线程约束。

## 应用层协议

### HTTP 静态文件边界

HTTP 服务以 `mods/gui/` 为 URL 根目录。URL 解码后统一斜杠，通过 `abspath()`
规范化路径，再用 `normcase()` 比较目录边界，允许 `gui` 本身及其子路径，拒绝穿越到父目录
或同名前缀的相邻目录。越界的 GET/HEAD 请求返回 403；查询参数不参与文件定位。

目录检查不解析符号链接或 Windows junction，用户可自行通过链接访问其他位置的文件。
路径段末尾的点、空格等由操作系统处理，不添加专门限制。

### GUI 多页面会话

同一设备可同时打开多个页面，每个页面实例生成唯一 `_clientId`。连接和释放在主线程
调用 `SyncRegistry.connect()` 和 `release()`，释放只影响发起该请求的页面。游戏后台暂停、
网页后台挂起和空闲期间，页面可以继续领取其结果。动作在主线程按服务器入队顺序执行，
同一字段连续收到多个修改时，最后执行的值生效。窗口失焦导致游戏暂停时，连接请求可以
先于等待常规更新的其他请求完成，快照反映连接执行时的游戏状态。

所有页面通过 `connect` 读取游戏当前快照。首次连接、重连和所有页面关闭后的再次连接都不写入开关。

主线程在执行网页提交的动作、选项和快照请求前校验页面是否已加入。未加入或已释放的页面收到
`SessionRejected`。结果队列按页面 ID 隔离，各页可以领取自己的初始化和动作结果。
网络线程只领取已生成的共享状态更新与页面结果。

### 请求、执行和结果交接

网络线程只调用 `gui_dispatcher.submit(json_str)`、`poll(client_id)`、
`acknowledge(client_id, json_ids)` 和 `cancel(client_id, json_ids)`，后两者仅处理队列元数据。
`submit()` 验证请求外壳后入队，立即返回 `queued`；网页请求涉及的会话、状态和业务调用都在
`run_pending()` 中执行。请求格式如下：

```json
{"_clientId":"client-id","id":"client-id:1","kind":"action","name":"placeZombie","args":{"row":0,"col":2,"zombieType":"Normal","mindCtrl":false}}
```

| kind | 附加数据 | 主线程处理 |
|---|---|---|
| `connect` | 无 | 加入会话并返回状态快照，忽略旧网页提交的 `state` |
| `apply` | `state` | 验证会话并应用选项，返回请求字段的实际状态 |
| `snapshot` | 无 | 验证会话并读取完整状态 |
| `action` | `name`、`args` | 按白名单转换参数，同步调用业务方法 |
| `release` | 无 | 释放会话并清理该页面未领取的结果，不等待完成回包 |

动作映射及参数类型定义在 `GuiDispatcher._actions`。分发器只做协议适配，游戏字段访问
留在 `CheatActions`、`Placer` 和框架 API 中。参数名必须匹配，布尔值、整数和枚举名称经过
类型转换后才调用 `handler(*values)`；没有装饰器绕过或第二次排队。

```json
{"action":"queued","id":"client-id:1"}
```

`queued` 只表示入队，界面显示“已发送，切回游戏后生效”。存在待完成请求时，网页以 100 毫秒
间隔调用 `poll()`；同一时间最多有一次结果轮询在途。首次连接也用这一机制，不能等到
`connected` 为真后才开始轮询。结果格式如下，`value` 为可 JSON 序列化的返回值：

```json
{"action":"results","results":[{"id":"client-id:1","kind":"action","name":"placeZombie","ok":true,"value":null}],"updates":[]}
```

执行异常保留请求 ID、kind 和 name，并返回 `ok: false`、`errortype` 和 `error`。
结果不会在 `poll()` 时删除，网页处理后通过 `acknowledge()` 确认，确认后不再主动回传；
因此页面后台挂起后仍能领取结果。未确认结果没有时间过期；已确认或放弃的完成记录在
完成至少 60 秒后清理。在这段缓存期内，同一页面重复提交相同 ID 和内容只重新领取结果，
不会重复执行；同一 ID 携带不同内容会报错。页面重连不重放旧操作，也不在缓存过期后自动
重试原动作。

请求排队和结果等待没有 30 秒限制。等待期间不额外显示后台暂停提示，不自动取消
请求、重发操作或重置初始化。首次同步完成前，业务控件禁用；即使调用前端 API 也会拒绝
发送，不建立引导期间的本地待发队列。调试代码仍允许在未初始化时直接发送。

提交按页面顺序发送。网页在提交后开始轮询，结果回包附带请求 ID，重复或迟到的结果会确认，
界面仅应用一次。页面退出时用 `fetch(..., {keepalive: true})` 尽力发送 `release`。
服务器在收到退出请求时同时撤销该页面已排队的动作，并拒绝随后才到达的普通请求。
主线程随后释放该页面的会话。已经开始执行的游戏操作继续完成，其他页面仍可操作。

### 后台暂停等待与连接恢复

PGvZ 1.4.3 在窗口失焦且关闭「后台运行」时，`Sexy.Main.Update()` 在调用 `UpdateApp()` 前返回。
`UpdateApp()` 下游的 `SexyAppBase.DoUpdateFrames()` 钩子因此无法消费普通请求。
HTTP 监听和处理请求的 IronPython 线程独立于这条更新路径。只要系统仍调度游戏进程，
`/api/status` 可以返回 `ready: true`，`/api/request` 也可将 `connect` 入队并返回 `queued`，
但 `/api/poll` 要等主线程执行 `connect` 后才会返回初始化结果。游戏原生的 `/Py` 调试接口也独立于
游戏帧更新，`PyHub.OnMessage()` 直接在 WebSocket 消息回调中执行 IronPython 代码。

启动时恢复设置可写入 `LawnApp`、`Board` 或启停脚本，连接快照会读取无冷却、彩蛋模式和当前 `Board` 的速度。这些访问在主线程执行，HTTP 线程只读取已生成的结果。

Windows 实测时，游戏最小化且 `RunWhenLocked` 为 `false`，前台与失焦时的 `Main.Update()`
入口由同一条主线程执行。修改器在失焦且关闭「后台运行」时从该入口仅处理 `connect`，
随后由原方法判断是否执行游戏更新。该入口依赖平台继续调度游戏循环。

排队中的请求可长期等待，空轮询不触发重连或重发。手机系统也可能挂起整个游戏进程，
此时正在进行的 HTTP 请求可能停住，至恢复后继续。
网页在初始化期间提示「初始化中，请切回游戏」，收到首次状态同步结果后即可操作。

HTTP 连接失败或服务实例变更时，网页约 3 秒后重新查询状态，并用原有页面 ID 重新申请会话。
旧动作不自动重放，已经提交但没有回包的动作显示为执行结果未确认。
启动导入和会话初始化错误直接显示，便于排查。

网络线程入队、读取或确认回包时短暂持有队列锁。主线程执行会话校验、参数转换、游戏调用和
状态序列化期间不持此锁。

### 状态快照和选项应用

`SyncRegistry` 注册 `cheat`（`CheatOption`）、`placer`（`Placer`）、`weather`
（`WeatherControl`）和只读的 `speed`、`waves`。`Serializable.to_dict()` 自动读取公开的简单实例属性和 `@property`，
不需要登记字段表。`from_dict()` 按现有属性逐项应用：简单属性直接赋值，.NET 枚举通过
`System.Enum.Parse()` 转换，不额外校验类型或范围。不存在、私有或不支持的属性会跳过；
枚举转换失败、属性只读或赋值时出现类型转换错误，也跳过该项并继续处理其余选项。
未知状态对象和非字典的对象数据同样忽略，不做整份请求预校验。

这些操作都在主线程完成。`cheat.noCooldown` 读取原生 `ZBCheatDialog.EnableNoCoolDownPlanting`，开启时先刷新当前卡槽，再启用原生钩子。`cheat.freePlant` 独立控制卡片费用。两个入口都不改写 `mEasyPlantingCheat`。
会话校验保持不变；其他游戏运行时异常仍按请求 ID 回传。

`connect` 和 `snapshot` 请求的 `value` 是完整的 `sync` 消息。`apply` 返回相同结构，`state` 仅含请求涉及的可序列化字段，字段值在全部写入完成后从游戏重新读取。没有可返回的字段时，`apply` 的 `value` 为 `null`。

```json
{
  "action": "sync",
  "revision": 1,
  "modVersion": "2.0.0",
  "gameVersion": "1.4.5",
  "state": {
    "cheat": {"freePlant": false, "autoCollect": true, "noCooldown": false},
    "placer": {"seedType": "Peashooter", "easyPlaceEnabled": true},
    "weather": {"enabled": false, "rain": false, "storm": false}
  }
}
```

天气的五档前端选项映射为 `enabled`、`rain` 和 `storm`；`enabled` 为 false 时使用关卡
默认天气。界面通过 `applyState({ cheat: { [key]: value } })` 或
`applyState({ placer: { [key]: value } })` 提交修改，分发器加入会话 ID 后交给同步注册表。

### 模组主动推送状态

脚本对开关的临时赋值不会自动写入设置文件。要让已生效的开关在重启后恢复，并通知当前网页，在游戏主线程调用 `sync_reg.push_state(**groups)`。形参名是注册的状态组，字符串选一个字段，字段名序列选多个字段，`None` 读取整组：

```python
from pgvztool import cheat_option, sync_reg

cheat_option.freePlant = True
sync_reg.push_state(cheat='freePlant')

# 同一条消息可包含多个组，由 API 读取它们在游戏里的当前值。
sync_reg.push_state(cheat=('daisyMode', 'danceMode'), weather=None)
```

未注册的组，以及未知、私有或不可序列化的字段自动跳过。没有活动网页会话时仍读取开关组以保存设置，不缓存推送。已有网页重新连接时，会通过 `connect` 取得完整快照。新增组可沿用 `SyncRegistry.register()`，若要影响官方网页的控件，还需在 `applySyncState()` 接入相应的界面状态。

主线程保存每个字段最近一次更新及其原始 `revision`，包括网页提交的选项及速度变化。
所有活动网页各自按 HTTP 轮询的修订号领取变化，按组和字段比较版本，再与快照、动作回包合并。
部分天气状态沿用之前收到的字段。
远端更新不会触发网页回发 `apply`，各页面只更新自己的显示。

### 游戏内修改器与网页同步

`pgvztool/hook.py` 在模组导入时安装 `ZBCheatDialog` 的 IL 钩子，首次展开时用 `ConditionalWeakTable` 为对话框关联一个 `pgvztool/ingame_ui.py` 中的 `InGameMenu`。原生逻辑仍处理悬浮窗的拖动、展开和最小化。游戏主线程根据 `mScroll.mParent` 判断展开状态。`Update()` 执行到 `SetVisible()` 后直接刷新新面板，跳过原版控件更新。

- 展开时隐藏原生滚动区及高度调整按钮，按 `WidgetManager` 的逻辑尺寸布局，左右各留 12、上下各留 10。最小化时解除控件挂载，若焦点还在修改器中则交还之前的控件。
- 左上角显示 `pgvz.version.MOD_VERSION`。右上角「打开网页端」沿用「关于」中「庄不纯」链接的 `Sexy.HyperlinkWidget`，切换语言时按文字宽度重新计算点击范围并保持右对齐。石质按钮的背景按贴图原高绘制，无法随控件高度缩小。
- 点击链接后，`open_web_console()` 读取 `_pgvz_gui_http.bound_port` 并调用 `LawnApp.OpenUrl()`。面板底部显示实际地址或服务未启动提示，保留当前页、列表和战斗暂停状态。
- [展开修改器时的战斗暂停](../../game-mechanics/other/built-in-cheat-menu.md#展开修改器时的战斗暂停)只影响当前战斗。手动暂停标记不进入网页状态，也不写入页码偏好。
- `pgvztool/ingame_pages.py` 定义八个主页面。翻页和切换语言通过 `SwitchSettings.set_panel()` 写入同一份设置。切换语言会重绘当前页面或弹出的列表，保留搜索词和输入草稿，取消待确认操作。
- 面板复用 `NewLawnButton` 和两个[输入框](keyboard-input.md#修改器输入框)。开关在松手确认后用 `SyncRegistry.set_local_state()` 更新 `cheat`、`placer` 或 `weather`。从游戏状态回填图标和选项不产生第二次写入。出怪种类和布阵码保留在本地，点击动作才会提交。
- 主面板翻页和复选框沿用[游戏图集](../../game-mechanics/other/rendering.md#面板图标与图集加载)。下拉框将名称与 `▼` 一起居中，截断名称前先预留符号宽度。列表用 `◀`、`▶` 翻页，`⏎` 返回。搜索框旁的方形 `×` 清空搜索词并回到列表第一页。
- 网页与面板的植物、僵尸、关卡、布阵预设等列表共用 `gui/js/data.js`。保留 `window.PGvZData = ` 赋值前缀，右侧必须为标准 JSON。`catalog()` 首次创建面板时按模组目录读取并缓存，使用 `json.loads()` 解析。macOS 版 IronPython 缺少 `os.readlink`，定位文件时避免调用 `Path.resolve()`。选择器每组最多 15 项。切换资源后清空数值草稿。
- 两个入口共用 `GuiDispatcher.invoke_action()` 的动作表、参数校验和枚举转换。游戏内调用直接在主线程执行，收到同步结果后调用 `publish_state()`。网页仍先走会话校验。面板读取实时速度用 `SpeedControl.current()`，不会改变网页的推送基准。
- 游戏内开关与网页共用[修改器设置文件](#修改器设置文件)。

安装钩子时关闭已有的原生自动收集、房主无敌钩子，并拦截玩家资料载入时重新开启原生自动收集的调用。后台运行字段立即写入 `Main.RunWhenLocked`，失焦时仍通过现有钩子应用。

原版复选框和速度标签不参与网页同步。创建或刷新面板失败时记录错误，卸下已挂载的面板并释放其施加的暂停，再通过 `ButtonDepress(1000)` 收起悬浮窗。下次点击悬浮 `+` 时重新创建面板。

### 彩蛋状态

游戏内第 5 页「显示与彩蛋」和网页「关卡与显示」的六个彩蛋开关以 `cheat` 属性同步。`cheat_option` 读取 `LawnApp` 的全局字段，网页写入时同时应用到当前 `Board`，无需通过键盘口令的智慧树高度检查。`Board.LoadGame()` 成功后，挂钩用当前 `cheat_option` 恢复关卡的彩蛋状态，并在应用期间暂时静音。音效按钮使用独立的 `playKonamiSound` 动作，由主线程调用 `LawnApp.PlayFoley(FoleyType.Drop)`。

`Board.DoTypingCheck()` 和 `GameSelector.KeyDown()` 对比原生按键处理前后的彩蛋状态，通过 `push_state()` 发送实际变化的字段。

### 速度控制

连接快照包含只读的 `speed` 组。`global` 和 `board` 各自以 `{numerator, denominator}`
表示实际速度，`board` 另带当前 Board 的 `id`。没有 Board 时 `board` 为 `null`，全局速度字段
无法表示有效值时 `global` 为 `null`。每个比例作为一个字段参与版本合并，分子和分母始终一起更新。
速度使用当前游戏状态，PC 和手机均不保存或恢复这些字段。

`setGlobalSpeed` 接收 `{value}`，`setBoardSpeed` 接收 `{boardId, value}`，其中 `value` 为整数、
小数或分数字符串。全局入口只接受可精确表达的整数倍和整数倒数倍。关卡入口原样写入分数，
小数则通过框架的连分数转换。关卡动作在执行时核对 Board 标识，换关后返回 `SpeedBoardChanged`，
无效速度返回 `InvalidSpeed`。成功回包携带对应字段的 `sync` 消息，沿用推送的版本顺序。

有活动网页时，`DoUpdateFrames()` 在原方法返回后比较两项实际速度与最近发送的状态，按变化字段
推送。脚本和直接写游戏字段的调试代码通过这条路径更新网页。面板调速成功时还会直接发布动作返回的同步消息。网页更新当前值和快捷档，
输入草稿由用户编辑，提交中的动作由对应回包确认。相关底层限制见[游戏速度控制机制](../../game-mechanics/other/speed-control.md)。

### 出怪列表

`waves.status` 在无可用出怪表时为 `null`，否则包含关卡与轮次标识 `id` 和当前波号
`current`。有活动网页时，主线程在 `DoUpdateFrames()` 之后检查变化，只推送状态。
网页随时可打开弹窗。未连接或无可用出怪表时只显示提示，不请求游戏数据。
换关、换轮、退出关卡或断线时网页清空旧表，保留弹窗的开关状态。弹窗打开且有可用
关卡时，网页自动发送一次 `getZombieWaves`，不会自动重填。读取期间手动关闭弹窗，
回包不会重新打开弹窗。

`getZombieWaves` 和 `refillZombieWaves` 均接收 `{levelId}`。主线程在执行时重新校验
标识和场景，关卡不匹配或不支持时返回 `WavesUnavailable`。选卡和战斗阶段均可重填。
战斗中以主线程执行时的 `mCurrentWave` 为准，只更新尚未刷出的波次。
成功时返回含 `status` 和 `table` 的只读同步消息。表格按请求统计，
`table.levelId` 用于排除旧轮次数据，`types` 为僵尸枚举名数组，`rows` 依波次顺序保存
与各列对应的数量。`flagWaves` 是与 `rows` 逐行对应的布尔数组，取自
`Board.IsFlagWave(零基波号)`。网页仅在显示时将 0 留空，排序和合计仍使用原始数量。
统计范围见[查看与重新填充出怪列表](../../game-mechanics/levels/zombie-wave-selection.md#查看与重新填充出怪列表)。

### 布阵码

`sendAction('getLineup')` 在主线程调用 `cheat_actions.GetLineup()`，返回布阵码字符串。
`sendAction('applyLineup', { code })` 调用 `cheat_actions.LineUpOnBoard(code)`。
前端不访问 `Board`，也不构造包含用户输入的 Python 表达式。

### 场地移除

「杀死僵尸」和「杀死僵尸（敌方）」共用 `removeZombies` 动作，分别传入
`{ enemyOnly: false }` 和 `{ enemyOnly: true }`。分发器在主线程调用
`Placer.RemoveZombieOnBoard()`。两者都只处理存活且有头的僵尸，并调用 `DieNoLoot(False)`。
仅移除敌方时，根据 `mMindControlled` 保留魅惑僵尸。

「坚果保龄球：地狱」的[僵王入场和开战提示](../../game-mechanics/levels/zombie-spawning.md#坚果保龄球地狱)
需要持续读取僵王动画。清场按 `mChallengeState` 判断入场阶段，期间跳过僵王，照常清除其他目标，不排队补杀。
开战提示消失后再点一次即可立即移除僵王，即使「暂停出怪」使波数停在 29 也生效。
若此时移除僵王，恢复出怪时原版 `SpawnZombieWave()` 会因场上没有僵王而再次触发入场。

末波刷出前仅清敌方时，在调用该关僵王的 `DieNoLoot(False)` 期间临时将其波号设为 `ZOMBIE_WAVE_CUTSCENE`，
避免 `BossDie()` 连带杀死友方。末波刷出后沿用原生死亡流程，确保只剩僵王时也能发放通关奖励。
「直接过关」和「跳到下一轮」仍先结束入场，再立即结算关卡。

### 地形编辑

“地形”页只在点击“读取当前地形”时用 `sendAction('getTerrain')` 读取当前关卡，可丢弃
草稿并重新读取；打开页面、换关或生存换轮不会自动读取。返回值包含背景枚举名 `background`、行优先的 `grid`（6×9）
及 `rows`（六个行类型名）。后端负责将网页的 `grid[row][col]` 转换为游戏的 `[col, row]`。
页面初始和断线重置后均显示默认草稿：白天、前五行 `Grass` / `Normal`、第六行九格及行类型均为 `Dirt`；未进入关卡
或尚未连接时也显示完整编辑器，并允许本地编辑。无 Board 时手动读取返回同一默认设置。

`terrain.js` 保存一份独立草稿和读取时的基准值。背景选择、单格点击、键盘 Enter/Space
及矩形拖选只更新草稿；拖选期间预览选区，松开指针后填色，取消指针则放弃选区。
两侧共用外层指针捕获和选区，格子列为 0..8、右侧行类型为第 9 列，拖选可跨越两部分，
也可从行类型反向拖至格子。中间间隔不作为单元格，不可在间隔起选；拖入间隔但尚未
到达另一侧时，不选中另一侧。选区行号按对齐后的六行计算。
格子与行类型共用一组画笔：草地、裸地、泳池、高地、浅水。“草地”写格子时为 `Grass`，
写行类型时为 `Normal`，其余同名对应；画格子和画行类型仍独立修改对应数组。
不提供 `None` 画笔，但手动读取到的既有 `None` 格子保留原值并显示为“—”。
“实施修改”调用 `sendAction('applyTerrain', { background, grid, rows })`。
`connection.js` 将已确认、尚未处理的动作结果通过 `onActionResult` 交给编辑器，成功时
采用后端返回的最新快照；失败时保留草稿，断线或失去会话时恢复默认草稿并清除等待状态。

动作执行前，分发器完整验证背景、格子和行类型的枚举名与数组尺寸，再调用业务方法。
`CheatActions` 在请求执行时取得当前 Board 并写入，不绑定读取时的关卡或生存轮次；
换关后仍可将网页草稿实施到当前关卡，不会因关卡已变化而报错。
背景改变时先赋值并调用 `LoadBackgroundImages()`，加载失败则恢复背景且不写地形数组。
成功后写入两组地形，再对有效格子内存活且 `NotOnGround()` 为假的植物调用
`Challenge.MovePlant(plant, plant.mPlantCol, plant.mRow)`，按新地形原地校正坐标与相关特效；
保龄球关卡跳过这一步，避免把滚动植物移回原始格子。血量、攻击计时和睡眠状态保留，
不额外调用 `UpdateReanim()` 推进动画，也不修改已有子弹。
随后返回实际快照，不调用 `PickBackground()`、出怪重建或已有对象重建。

地形不注册到 `SyncRegistry`，也不写入开关设置文件。没有逐帧重设地形的脚本。这是对当前 Board 的一次赋值，后续游戏自身的存档或换轮行为仍按原生
逻辑处理。具体字段的影响见[场景、格子地形与行类型](../../game-mechanics/other/background-and-terrain.md)。

### 主线程处理入口

`hook.py` 挂钩 `Sexy.SexyAppBase.DoUpdateFrames()`，先调用
`gui_dispatcher.run_pending()`，再原样调用 `orig(app)` 并返回原结果。此入口在 Board 更新
及全局快慢速分帧之前，因此主菜单、选卡界面、TAS 暂停或 Board 速度为零时都能处理请求。
窗口失焦导致该入口被跳过时，`Sexy.Main.Update()` 的钩子仅处理 `connect`，见
[后台暂停等待与连接恢复](#后台暂停等待与连接恢复)。
不要将请求队列放到 `Board.UpdateGame()` 驱动的普通脚本中：`Board.Update()` 会在
`mManualPaused` 或 `mAccelerationNumerator == 0` 时提前返回，无法处理暂停中的请求。

入口选择依据本地 PGvZ 1.4.3 反编译源码的 `SexyAppBase.UpdateApp()` →
`LawnApp.DoUpdateFrames()` → `SexyAppBase.DoUpdateFrames()` → `LawnApp.UpdateFrames()`
调用链。`LawnApp.DoUpdateFrames()` 只是一个很短的转发，可能被内联；基类实现包含加载
收尾步骤。原有框架更新钩子及脚本调度规则保持不变。

`Main.Update()` 在处理窗口输入后调用 `UpdateApp()`，后者处理音频与触控后才进入
`DoUpdateFrames()`。常规请求在此时执行，速度变化在帧更新后读取。反编译源码中，
`Sexy.Dialog.WaitForResult(bool)` 也有独立的 `UpdateApp()` 循环，该路径由同一个
`DoUpdateFrames()` 钩子覆盖。

## 状态同步策略

### 修改器设置文件

`pgvztool/settings.py` 的 `SwitchSettings` 管理 `applicationStoragePath/docs/userdata/pgvztool-settings.json`。同一存档目录的所有玩家共用该文件。后台导入仅绑定对象。主线程首次调用 `GuiDispatcher.run_pending()` 时，在处理队列之前加载一次，即使没有任何网页请求或当前只能处理连接也会执行。

- `cheat` 保存 `CheatOption.to_dict()` 中的布尔开关，`placer` 仅保存 `PLACER_FLAGS` 中的 `imitater`、`mindCtrl`、`potReverse`、`easyPlaceEnabled`。恢复时跳过未知字段、非布尔值及与默认值相同的字段。设置文件缺失或无法解析时保留模组默认值。
- `panel.page` 保存页面的稳定英文标识，按当前页面顺序为 `common`、`traits`、`place`、`tools`、`display`、`stage`、`spawn`、`lineup`。调整顺序后仍按标识定位。缺失或无效时使用首页。`panel.language` 保存手动选择的 `zh` 或 `en`，未指定或无效时跟随游戏语言。两项不参与网页状态同步，不读取旧页码文件。
- 网页提交 `apply`，面板调用 `set_local_state()`，键盘彩蛋通过 `push_state()` 报告变化。注册表回读已生效的值，按字段更新缓存。开关变更、翻页或切换面板语言时写入同目录临时文件，关闭后调用 `File.Move(temp, path, True)` 替换。读写异常由 `Sexy.Debug.Log` 记录，前缀为 `[pgvztool.settings]`。写入失败时当前操作仍生效，下次更新开关、翻页或切换语言时重试。
- 电脑与手机网页首次连接和重连时都只读取游戏快照。旧 `localStorage` 项 `pgvz-gui-checkbox-state` 不再读写或导入。网页语言仍保存在浏览器的 `pgvz-gui-language` 中。

下面的设置示例让面板以英文打开第 3 页，并在启动时开启无冷却种植，保留阳光费用。省略的字段使用默认值。

```json
{
  "cheat": {"noCooldown": true, "freePlant": false},
  "placer": {"imitater": false},
  "panel": {"page": "place", "language": "en"}
}
```

## 如何新增一个修改选项

### 1. 添加属性 (pgvztool/cheat.py)

在 `CheatOption.__init__` 中添加属性：

```python
self.xxx = False
```

如果新选项对应脚本单例（有 On/Off 方法），在 `CheatOption` 类末尾加 `@property`：

```python
@property
def xxx(self):
    return script_xxx.enabled
@xxx.setter
def xxx(self, value):
    script_xxx.On() if value else script_xxx.Off()
```

`Serializable.to_dict()` 会自动发现公开简单属性及 `@property` 并包含在序列化中，无需登记字段表。

### 2. GUI 端：注册选项

在 `gui/js/options.js` 的对应 `switchGroups` 分组中添加 `'xxx'`。`optionConfig` 会自动从所有分组生成，`CheckGroupCard` 也会自动创建复选框，因此不需要再手写一份控件。随后在 `gui/js/i18n.js` 的中英文 `options` 中分别添加显示名称。

`createCheatOptions(isMobile)` 在生成完整 `optionConfig` 后按平台过滤显示
分组：手机端隐藏不起作用的“后台运行”，电脑端隐藏原生没有遮挡的“去除立绘遮挡”。
隐藏不移除同步字段。“去除立绘遮挡”属于“常用修改”，前后端均默认开启；连接时各平台均拉取游戏当前选项。原生平台和立绘范围见[图鉴立绘遮挡](../../game-mechanics/other/almanac-portrait-censorship.md)。

### 3. 游戏内面板与持久化

在 `pgvztool/ingame_pages.py` 对应分组加入 `('xxx', '中文名称', 'English label')`。`_toggles()` 每页排四列，每列最多六项。已满的分组需先调整布局，避免新增项目被截掉。安卓用 `MOBILE_OPTION` 替换「后台运行」所在格，桌面端保留「后台运行」。

新增的公开布尔型 `cheat` 属性默认参与启动恢复。属性的 setter 可能在尚无关卡时调用，应能处理空 Board。放置器的新开关需列入 `PLACER_FLAGS` 才会持久化。用 `tests/test_builtin_cheat_menu.py` 核对两端开关覆盖和布局，用 `tests/test_gui_dispatcher.py` 检查读写与恢复。

### 4. 两个入口的通信流程

面板勾选后直接调用 `sync_reg.set_local_state('cheat', 'xxx', value)`。注册表回读实际值，更新设置，有活动网页时发布状态。网页操作的路径如下。

```
用户勾选复选框
  → Vue watch 检测 cheatOption.xxx 变化
  → setCheatOption('xxx', true)
  → applyState({cheat: {xxx: true}})
  → POST /api/request 提交 JSON
  → gui_dispatcher.submit(...) 将 apply 请求入队
  → hook.py 主线程入口 → SyncRegistry.apply(...)
  → json.loads → obj.from_dict → setattr(cheat_option, 'xxx', True)
  → 回读实际值、更新设置文件并发布状态，网页按 revision 合并结果
```

## 如何新增一个一次性动作

1. 在 `CheatActions` 或 `Placer` 中实现同步方法，在 `GuiDispatcher._actions` 登记动作名、
   后端方法及有序参数转换器。业务方法不处理网络、会话、排队或 JSON 包装。
2. 页面用 `sendAction('actionName', { argument: value })` 发送数据，不拼接 Python。
   如需返回数据，业务方法返回可以 JSON 序列化的值，连接模块读取结果的 `value`。
3. 若动作也供面板使用，在对应页面登记中英文控件，通过 `InGameMenu._invoke()` 调用相同的动作名和参数。`_invoke()` 会将返回的 `sync` 消息发布给网页。一次性操作不加入开关设置文件。
4. 挂钩操作只写在 `hook.py`；业务方法由现有入口在主线程直接调用，不添加 `@main_thread`，
   不通过 `__wrapped__` 绕过调度。主线程脚本可直接调用 `cheat_actions` 或 `placer`。

回归检查：`python -m unittest discover -s tests` 和 `node --test tests/test_gui.js`。
后者使用浏览器和 Vue 的最小模拟，验证协议与模块连接，不替代游戏内的 Hook 和 GUI 实测。
