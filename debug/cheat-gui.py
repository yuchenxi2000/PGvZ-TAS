"""
PGvZTool 调试入口。

仅用于排查正式 cheat-gui.py 未能打开网页的问题。使用时将本文件复制到游戏
mods 目录并覆盖正式 cheat-gui.py；排查完成后必须恢复正式入口。
"""
import sys
import System
import System.IO


_GUI_PORT = 58080
_DIALOG_ID = 900


# Android: IronPython 库位于 CurrentDirectory/IronPython/Libs。
pyLibPath = System.IO.Path.Combine(
    System.Environment.CurrentDirectory,
    'IronPython',
    'Libs',
)
if not System.IO.Directory.Exists(pyLibPath):
    # Windows: IronPython 库位于游戏主程序同目录下的 lib。
    pyLibPath = System.IO.Path.Combine(
        System.IO.Path.GetDirectoryName(System.Environment.ProcessPath),
        'lib',
    )
modsDirPath = System.IO.Path.Combine(
    System.Environment.CurrentDirectory,
    'mods',
)
sys.path.append(pyLibPath)
sys.path.append(modsDirPath)


# 先启动 HTTP 服务，再访问任何游戏类型。Android 上游戏类型或弹窗不可用时，
# 诊断页面仍应当可访问。
try:
    import http.server
    import os
    import socketserver
    import threading
    import urllib.parse
    from types import ModuleType

    class _GUIHandler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            root = os.path.abspath(os.path.join(modsDirPath, 'gui'))
            decoded = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
            relative = decoded.replace('\\', '/').lstrip('/')
            candidate = os.path.abspath(os.path.join(root, relative))
            normalized_root = os.path.normcase(root)
            normalized_path = os.path.normcase(candidate)
            if normalized_path != normalized_root and not normalized_path.startswith(normalized_root + os.sep):
                raise PermissionError('path is outside the GUI directory')
            return candidate

        def send_head(self):
            try:
                return super().send_head()
            except (PermissionError, ValueError):
                self.send_error(403, 'Forbidden')
                return None

        def end_headers(self):
            self.send_header(
                'Cache-Control',
                'no-store, no-cache, must-revalidate, max-age=0',
            )
            self.send_header('Pragma', 'no-cache')
            self.send_header('Expires', '0')
            super().end_headers()

        def log_message(self, format, *args):
            pass

    class _ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = os.name != 'nt'
        allow_reuse_port = False

    _http_path = os.path.join(modsDirPath, 'pgvztool', 'gui_http.py')
    _http_module = ModuleType('_pgvz_gui_http')
    try:
        with open(_http_path, 'rb') as _source:
            exec(compile(_source.read(), _http_path, 'exec'), _http_module.__dict__)
    except Exception as error:
        _ports = range(_GUI_PORT, _GUI_PORT + 10)
        for _candidate in _ports:
            try:
                _server = _ThreadingServer(('127.0.0.1', _candidate), _GUIHandler)
            except OSError:
                if _candidate == _ports[-1]:
                    raise
            else:
                break
        _http_status = 'HTTP {}: 仅静态文件，GUI API 加载失败（{}）'.format(_server.server_port, error)
    else:
        # 调试入口通过 /api/status 触发首次加载。
        sys.modules[_http_module.__name__] = _http_module
        _server = _http_module.create_server(
            modsDirPath, _GUI_PORT, System.Guid.NewGuid().ToString('N'), load_on_request=True,
        )
        _http_status = 'HTTP {}: OK'.format(_server.server_port)
    threading.Thread(target=_server.serve_forever, daemon=True).start()
except Exception as error:
    _http_status = 'HTTP {}–{}: 失败（{}）'.format(_GUI_PORT, _GUI_PORT + 9, error)


def _join_mod_path(relative_path):
    result = modsDirPath
    for part in relative_path.split('/'):
        result = System.IO.Path.Combine(result, part)
    return result


def _component_status(name, directory, required_files):
    if not System.IO.Directory.Exists(_join_mod_path(directory)):
        return '{}: 目录缺失'.format(name)
    missing = [
        path for path in required_files
        if not System.IO.File.Exists(_join_mod_path(path))
    ]
    if missing:
        prefix_length = len(directory) + 1
        missing_names = [path[prefix_length:] for path in missing]
        return '{}: 缺 {}'.format(name, ', '.join(missing_names))
    return None


_pgvz_files = (
    'pgvz/__init__.py',
    'pgvz/card.py',
    'pgvz/cob_manager.py',
    'pgvz/global_var.py',
    'pgvz/lineup.py',
    'pgvz/rng.py',
    'pgvz/script.py',
    'pgvz/set_zb.py',
    'pgvz/smart.py',
    'pgvz/speed.py',
    'pgvz/time_operation.py',
    'pgvz/util.py',
    'pgvz/version.py',
)
_pgvztool_files = (
    'pgvztool/__init__.py',
    'pgvztool/cheat.py',
    'pgvztool/cheat_actions.py',
    'pgvztool/dispatcher.py',
    'pgvztool/easy_place_icons.py',
    'pgvztool/gui_http.py',
    'pgvztool/hook.py',
    'pgvztool/keybinds.py',
    'pgvztool/overlay.py',
    'pgvztool/placer.py',
    'pgvztool/speed.py',
    'pgvztool/sync.py',
    'pgvztool/tas.py',
)
_gui_files = [
    'gui/index.html',
    'gui/styles.css',
    'gui/js/app.js',
    'gui/js/connection.js',
    'gui/js/data.js',
    'gui/js/i18n.js',
    'gui/js/options.js',
    'gui/js/debug.js',
    'gui/js/terrain.js',
]
_gui_index_path = _join_mod_path('gui/index.html')
if System.IO.File.Exists(_gui_index_path):
    try:
        _gui_index = System.IO.File.ReadAllText(_gui_index_path)
        for _vendor_file in (
            'gui/vendor/vue/vue.global.prod.js',
            'gui/vendor/element-plus/index.full.min.js',
            'gui/vendor/element-plus/index.min.css',
        ):
            _reference = './' + _vendor_file[len('gui/'):]
            if _reference in _gui_index:
                _gui_files.append(_vendor_file)
    except Exception as error:
        _gui_file_status = 'gui: index.html 读取失败（{}）'.format(error)
    else:
        _gui_file_status = _component_status('gui', 'gui', _gui_files)
else:
    _gui_file_status = _component_status('gui', 'gui', _gui_files)

_file_errors = [status for status in (
    _component_status('pgvz', 'pgvz', _pgvz_files),
    _component_status('pgvztool', 'pgvztool', _pgvztool_files),
    _gui_file_status,
) if status is not None]
_file_status = (
    '文件检查：\n' + '\n'.join(_file_errors)
    if _file_errors else
    '文件检查：OK'
)


def _get_websocket_port():
    """读取 IronPyInteractive 已选定、将在模组加载完成后监听的端口。"""
    import System.Reflection

    binding_flags = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static  # type: ignore
    ironpy_type = None
    for assembly in System.AppDomain.CurrentDomain.GetAssemblies():
        ironpy_type = assembly.GetType('LawnMod.IronPyInteractive')
        if ironpy_type is not None:
            break
    if ironpy_type is None:
        raise RuntimeError('LawnMod.IronPyInteractive type was not found')
    server_field = ironpy_type.GetField('mWS', binding_flags)
    if server_field is None:
        raise RuntimeError('IronPyInteractive.mWS field was not found')
    websocket_server = server_field.GetValue(None)
    if websocket_server is None:
        raise RuntimeError('IronPyInteractive.mWS has not been created')
    return int(websocket_server.Port)


try:
    _websocket_port = _get_websocket_port()
    _websocket_status = 'Python 调试端口: {}'.format(_websocket_port)
except Exception as error:
    _websocket_status = 'Python 调试端口: 读取失败（{}）'.format(error)


_message = (
    '{}\n'
    '{}\n'
    '{}\n\n'
    '仅供故障排查；游玩前请恢复正式 cheat-gui.py。'
).format(_http_status, _websocket_status, _file_status)


_report_path = System.IO.Path.Combine(
    modsDirPath,
    'pgvztool-debug-report.txt',
)


def _write_report(message):
    try:
        System.IO.File.WriteAllText(_report_path, message)
    except Exception:
        pass


# 顶层模组在 Main.Initialize() 内加载，此时 LawnApp 还没有创建。通过
# LoadingCompleted 延后到游戏资源和对话框系统就绪后，再在主线程显示诊断结果。
try:
    import Lawn
    import LawnMod

    @LawnMod.MonoModUtils.HookTo(Lawn.LawnApp.LoadingCompleted)
    def LawnApp__LoadingCompleted(orig, lawnapp):
        orig(lawnapp)
        try:
            lawnapp.KillDialog(_DIALOG_ID)
            lawnapp.DoDialog(
                _DIALOG_ID,
                True,
                'PGvZTool 调试入口 / Debug',
                _message,
                '关闭 / Close',
                3,
            )
        except Exception as error:
            _write_report(
                _report_message + '\n游戏内弹窗：显示失败（{}）'.format(error),
            )
            try:
                import Sexy
                Sexy.Debug.Log(
                    '[PGvZTool debug loader] dialog failed: ' + str(error),
                )
            except Exception:
                pass
except Exception as error:
    _dialog_status = '游戏内弹窗：注册失败（{}）'.format(error)
else:
    _dialog_status = '游戏内弹窗：已注册，将在进入主界面时显示'

_report_message = _message + '\n' + _dialog_status


# Android 上若游戏内弹窗仍无法显示，可直接在 mods 目录读取这份报告。
_write_report(_report_message)

try:
    import Sexy
    Sexy.Debug.Log('[PGvZTool debug loader]\n' + _report_message)
except Exception:
    pass
