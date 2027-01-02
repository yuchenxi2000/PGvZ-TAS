# 关于存根文件

本目录下存根文件（.pyi）由PythonNetStubGenerator根据动态库元数据提取而成，不包括具体实现。原API及版权归各作者所有，存根文件仅作为接口声明。

生成Python存根文件的方法：

```powershell
# 安装pyi生成工具
dotnet tool install --global PythonNetStubGenerator.Tool
# 生成stub，假设生成在stubs目录下
GeneratePythonNetStubs.exe --target-dlls Lawn.dll --dest-path stubs
```

先在临时目录生成，再与 `typings/` 对比。更新时保留以下手工调整。

- [clr.pyi](clr.pyi) 按游戏内 IronPython 手写，生成器不会生成这个模块。`clr.Reference[T]` 与 `clr.StrongBox[T]` 共用 `System.Runtime.CompilerServices.StrongBox_1[T]`，读写 `Value` 时保留类型 `T`。
- `None` 等与 Python 关键字冲突的成员和参数加后缀 `_`。运行时访问名为 `None` 的枚举成员仍用 `none_of(EnumType)`。
- 保留 `System.Array_1` 的可读写索引和不变类型参数、`System.Collections.Generic.List_1` 的索引返回类型，以及 `System.Func_2.__call__` 的挂钩参数。`System.Type.Assembly` 用 `_Assembly` 标注返回类型，避免与属性同名。
- 清理重复的 `self` 形参和无法作为 Python 标识符的编译器生成声明，例如 `Sexy.Main.SDL_Event` 内的 `<padding>e__FixedBuffer`。

用 `python -m unittest discover -s tests -p test_typings.py` 检查所有存根的语法和上述手工注解。

