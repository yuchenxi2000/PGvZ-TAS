# 游戏启动与模组加载机制

PGvZ 1.4.5 在配置场地尺寸之前就会执行顶层模组。此时 IronPython 已经能导入游戏类型，
但依赖场地尺寸的代码还不能安全运行。PGvZTool 的入口脚本先配置路径并启动
后台服务，等游戏启动资源加载线程后再导入框架和修改器。

本文依据 Windows 版和安卓 APK 的 `Lawn.dll` 及 PGvZ-Mac 移植源码整理。
安装位置和操作步骤见[安装与故障排查](../user-guide/install.md#安装)。

## 游戏启动顺序

默认开启 IronPython 时，游戏主线程按以下顺序执行。图中只列出影响模组加载的调用。

```text
Sexy.Main.Initialize()
├─ IronPyInteractive.Serve()
│  ├─ 创建 mWS，注册 /Py
│  ├─ PyHub.Initialize()
│  │  ├─ 创建 IronPython 运行时，配置工作目录和标准库
│  │  ├─ clr.AddReference(...)            引用游戏程序集 Lawn
│  │  ├─ RunAllCustModules()              扫描 cust/mods/
│  │  └─ RunAllModules()                  扫描普通 mods/
│  └─ mWS.Start()                        开始接受调试连接
└─ base.Initialize()
   └─ Main.LoadContent()
      ├─ SetupForResolution()             设置场地尺寸等常量
      ├─ GlobalStaticVars.initialize()    创建 LawnApp，调用 Init() 和 Start()
      ├─ LoadSplashScreen()               加载启动画面
      └─ gSexyAppBase.StartLoadingThread() 启动资源加载线程
```

顶层脚本执行时，游戏已经选定调试端口，尚未开始监听。即使稍后能连接 `/Py`，
也只能说明模组扫描已结束，不能据此判断 `LoadContent()` 的进度。

关闭 IronPython 时，`Main.Initialize()` 直接调用 `PyHub.Initialize(runModules: false)`。
这条路径仍会创建运行时并扫描 `cust/mods/`，但跳过普通 `mods/`，也不启动 `/Py` 服务。

## 模组目录

`PyHub` 先在 `CustRoot` 下查找 `cust/mods/`，再按平台规则查找普通模组。
前者不存在时直接跳过，后者在启用扫描且目录缺失时会自动创建。

| 平台 | 内置模组目录 | 普通模组目录 |
|---|---|---|
| Windows | `<游戏程序目录>\cust\mods` | 工作目录下的 `mods`，通常为 `%APPDATA%\ZBC\PlantGirlsVsZombies\mods` |
| 安卓 | 内部 `<LocalApplicationData>/cust/mods/` | 外部 `Android/data/<包名>/files/mods/` |
| PGvZ-Mac | `<应用存储目录>/cust/mods/` | `~/Library/Application Support/ZBC/PlantGirlsVsZombies/mods/` |

### 安卓内置模组

`Sexy.Main.IronPythonConfigureWorkDir()` 先调用 `PvZActivity.ExtractCustoms()`，
再把工作目录设为应用的外部文件目录。APK 中的 `assets/cust/mods/` 会被复制到内部
`/data/user/0/<包名>/files/cust/mods/`，从那里执行的脚本仍使用外部工作目录。

`CopyAssetsFolder()` 递归复制整个 `cust`，包括网页资源。若内部 `cust/info.txt`
记录的游戏版本和应用最后更新时间都匹配，游戏直接复用已有副本。这里的递归复制
只负责把文件写入内部存储，后续加载器仍只扫描模组目录的顶层。
IronPython 标准库单独解压到外部 `files/IronPython/Libs/`。

因此，入口脚本要分别定位同包文件和标准库。按工作目录拼接 `mods/pgvztool/gui_http.py`
会让内置模组去外部目录找文件。PGvZTool 用入口的 `__file__` 确定同包文件的目录，
仍从外部工作目录查找安卓标准库。

## 脚本与程序集加载

`PyHub.Initialize()` 在扫描前调用 `clr.AddReference`，传入当前执行程序集的名称。
游戏已引用 `Lawn`，脚本可以按需导入 `Lawn`、`LawnMod` 和 `Sexy` 等命名空间。

两个目录都由 `RunAllModules()` 处理。它用 `Directory.EnumerateFiles()` 枚举顶层文件，
不递归，也没有显式排序。同一目录中的模组不能依赖文件名顺序。单个文件加载失败时，
游戏记录异常类型和消息，继续处理后续文件。

| 文件 | 加载行为 |
|---|---|
| `.py` | 用不含扩展名的文件名创建模块，设置 `__name__` 和 `__file__`，编译并执行顶层代码，再按模块名调用 `Runtime.ImportModule()`。 |
| `.dll` | 调用 `Assembly.LoadFrom(path)` 和 `Runtime.LoadAssembly(assembly)`，再按程序集名称调用 `Runtime.ImportModule()`。加载器没有显式调用普通 C# 类的 `Main()` 或 `Init()`。 |
| 其他文件和子目录 | 不自动执行。包内模块由脚本显式导入，图片和网页等资源由模组自行读取。 |

例如，游戏扫描时只会执行 PGvZTool 的 [`cheat-gui.py`](../../../cheat-gui.py)。
`pgvz/` 和 `pgvztool/` 何时初始化，取决于第一次导入它们的代码。

## 游戏初始化与就绪标志

`SetupForResolution()` 显式调用 `Constants.Load*()` 设置场地尺寸。随后
`GlobalStaticVars.initialize()` 创建 `LawnApp` 并调用它的 `Init()` 和 `Start()`。
`LawnApp` 将 `mAutoStartLoadingThread` 设为 `false`，因此 `Start()` 不会立即启动资源加载。
游戏先加载启动画面，再由 `Main.LoadContent()` 调用 `StartLoadingThread()`。

| 观察到的状态 | 此时能确定的事实 |
|---|---|
| `Constants.Loaded` 为真 | 常量赋值已经开始。该字段早于 `GRIDSIZEX` 和 `MAX_GRIDSIZEY` 赋值，仍可能读到零。 |
| `gSexyAppBase` 非空 | 已创建应用对象，`Init()` 和 `Start()` 可能仍在执行。 |
| `gSexyAppBase.mLoadingThreadStarted` 为真 | 场地常量已赋值，应用初始化和启动画面加载已完成。此时可以导入框架并注册钩子。 |
| `gSexyAppBase.mLoaded` 为真 | 后台资源加载及后续处理均已完成。仅需场地常量的代码无需等到这里。 |

PGvZTool 选用 `mLoadingThreadStarted`，既不依赖设备启动速度，也能在资源加载期间完成导入。
该标志不保证已经进入关卡。访问场上对象仍须在游戏主线程确认当前有可用的 `Board`。
适配新版本时，应复核常量赋值和启动资源加载线程的先后顺序。

## PGvZTool 的延迟加载

1. 游戏主线程执行 `cheat-gui.py`，用 `Path.GetDirectoryName(Path.GetFullPath(__file__))`
   定位模组目录，配置搜索路径并启动后台线程，随即把控制权交还游戏。若在这里同步等待
   `mLoadingThreadStarted`，主线程就无法继续进入 `LoadContent()`。
2. 后台线程按文件加载 [`pgvztool/gui_http.py`](../../../pgvztool/gui_http.py)，
   单独读取 `pgvz/version.py`，避免通过常规导入提前执行两个包的 `__init__.py`。
   HTTP 端口绑定尝试结束后，即使所有端口都被占用，仍会启动模组加载线程。
3. 模组加载线程在 `GuiRuntime._load_mod()` 中导入 `Sexy`，每 100 毫秒检查一次应用对象和
   `mLoadingThreadStarted`。满足条件后导入 `Lawn` 并读取游戏版本，再导入 `pgvztool`。
   包初始化会加载 `pgvz`、注册同步状态，最后导入 `pgvztool.hook` 安装修改器钩子。

整个过程无需打开浏览器。网页通过 [`/api/status`](cheat-gui-protocol.md#启动就绪探测)
查询导入结果。`ready` 表示导入尝试已经结束，成功时还应有 `error: null`。

### Board 静态初始化与墓碑关卡越界

旧版修改器曾在进入墓碑关卡时抛出以下异常。

```text
System.IndexOutOfRangeException: Index was outside the bounds of the array.
   at Lawn.Board.PickSpecialGraveStone()
   at Lawn.Board.PickBackground()
   at Lawn.Board.InitLevel()
```

`Board` 的静态构造函数按当时的场地尺寸分配墓碑候选数组。
正常情况下，`MAX_GRAVE_STONES = Constants.GRIDSIZEX * Constants.MAX_GRIDSIZEY`，
即 9 × 6 = 54。若静态构造发生在常量赋值前，`aPicks` 的长度就是 0。
之后即使场地尺寸已正确赋值，静态构造函数也不会再次执行。没有墓碑时数组不会被写入，
遇到第一块墓碑时，`PickSpecialGraveStone()` 写入 `aPicks[0]` 才会越界。

1.4.3 版修改器的顶层 `cheat.py` 直接导入 `pgvz` 并注册钩子，可能提前触发静态构造。
后来改由网页连接后引导加载，若连接早于场地常量赋值，仍可能复现。现在修改器等待上述
就绪标志，但其他模组和调试客户端仍可能提前访问 `Board`。

排查同一堆栈时，先移出旧入口 `cheat.py`，检查其他顶层模组和启动时连接 `/Py` 的工具。
每次验证都要彻底退出游戏，重新启动后进入有墓碑的关卡。重连网页或重新进入关卡都不会
重建已经分配的静态数组。
