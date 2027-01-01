"""
修改器内置服务端
从 58080 开始尝试绑定，游戏内面板的「打开网页端」使用实际监听地址。
"""
import sys
import System
import System.IO

# 安卓内置模组在内部 cust/mods，工作目录仍指向外部存储。
modsDirPath = System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(__file__))


def _log_error(stage, error):
    """即使 HTTP 模块无法加载，也能记录启动异常并返回网页所需的错误详情。"""
    try:
        import traceback
        detail = ''.join(traceback.format_exception(type(error), error, error.__traceback__))
    except Exception:
        detail = '{}: {}'.format(type(error).__name__, error)
    message = '[PGvZTool] {}\n{}\n'.format(stage, detail.rstrip())
    try:
        import time
        path = System.IO.Path.Combine(modsDirPath, 'pgvztool-error.log')
        with open(path, 'a', encoding='utf-8') as log:
            log.write('[{}] {}'.format(time.strftime('%Y-%m-%d %H:%M:%S'), message))
    except Exception:
        pass
    try:
        import Sexy
        Sexy.Debug.Log(Sexy.DebugType.Error, message)
    except Exception:
        pass
    return detail


def _serve_gui():
    try:
        # 按文件加载 HTTP 服务，游戏常量就绪前不执行 pgvztool/__init__.py。
        path = System.IO.Path.Combine(modsDirPath, 'pgvztool', 'gui_http.py')
        module = ModuleType('_pgvz_gui_http')
        with open(path, 'rb') as source:
            exec(compile(source.read(), path, 'exec'), module.__dict__)
        sys.modules[module.__name__] = module
        server = module.create_server(modsDirPath, 58080, System.Guid.NewGuid().ToString('N'), _log_error)
        try:
            server.serve_forever()
        finally:
            server.server_close()
    except Exception as error:
        _log_error('GUI HTTP 服务', error)


try:
    # Android 的标准库在 IronPython/Libs，Windows 在游戏主程序同目录的 lib。
    pyLibPath = System.IO.Path.Combine(System.Environment.CurrentDirectory, 'IronPython', 'Libs')
    if not System.IO.Directory.Exists(pyLibPath):
        pyLibPath = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(System.Environment.ProcessPath), 'lib')
    sys.path.append(pyLibPath)
    sys.path.append(modsDirPath)

    import threading
    from types import ModuleType
    threading.Thread(target=_serve_gui, daemon=True).start()
except Exception as error:
    _log_error('启动修改器入口', error)
