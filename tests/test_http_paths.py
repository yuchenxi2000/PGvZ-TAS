import http.client
import http.server
import json
import os
import pathlib
import runpy
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import Mock, patch

ROOT = pathlib.Path(__file__).resolve().parents[1]


class GuiHttpPathTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.mods = pathlib.Path(self.directory.name)
        (self.mods / 'gui').mkdir()
        (self.mods / 'gui' / 'index.html').write_text('GUI index', encoding='utf-8')
        (self.mods / 'gui' / 'styles.css').write_text('GUI style', encoding='utf-8')
        (self.mods / 'secret.txt').write_text('PRIVATE OUTSIDE FILE', encoding='utf-8')
        (self.mods / 'gui-other').mkdir()
        (self.mods / 'gui-other' / 'secret.txt').write_text('PRIVATE OUTSIDE FILE', encoding='utf-8')

    def _startup_modules(self, *, embedded=False):
        io = types.ModuleType('System.IO')
        io.Path = types.SimpleNamespace(Combine=os.path.join, GetDirectoryName=os.path.dirname,
                                        GetFullPath=lambda path: os.path.abspath(self.mods / path))
        io.Directory = types.SimpleNamespace(Exists=lambda _: True)
        system = types.ModuleType('System')
        system.IO = io
        system.Environment = types.SimpleNamespace(CurrentDirectory=str(self.mods))
        system.Guid = types.SimpleNamespace(NewGuid=lambda: types.SimpleNamespace(ToString=lambda _: 'instance'))
        reflection = types.ModuleType('System.Reflection')
        reflection.BindingFlags = types.SimpleNamespace(NonPublic=32, Static=8)
        assembly = Mock()
        interactive = assembly.GetType.return_value
        field = interactive.GetField.return_value
        field.GetValue.return_value.Port = 8093
        clr = types.SimpleNamespace(GetClrType=lambda _: types.SimpleNamespace(Assembly=assembly))
        server = Mock()

        def bind(port, runtime):
            server.server_port = port
            server.runtime = runtime
            return server

        probe = types.SimpleNamespace(bind=Mock(side_effect=bind))
        modules = {'System': system, 'System.IO': io, 'System.Reflection': reflection,
                   'clr': clr, 'LawnMod': types.SimpleNamespace(MonoModUtils=object()), 'gui_startup_probe': probe}
        # 保留 create_server 和 GuiRuntime 构造流程，仅替换实际监听的服务器。
        mods_dir = self.mods / ('internal/cust/mods' if embedded else 'mods')
        source = mods_dir / 'pgvztool' / 'gui_http.py'
        source.parent.mkdir(parents=True)
        self.entry = mods_dir / 'cheat-gui.py'
        self.entry.write_bytes((ROOT / 'cheat-gui.py').read_bytes())
        (mods_dir / 'pgvz').mkdir()
        (mods_dir / 'pgvz' / 'version.py').write_text("MOD_VERSION = 'test'\n", encoding='utf-8')
        self.log = mods_dir / 'pgvztool-error.log'
        source.write_bytes((ROOT / 'pgvztool/gui_http.py').read_bytes()
                           + b'\nfrom gui_startup_probe import bind as _ThreadingServer\n')
        return modules, assembly, server

    def test_embedded_entry_loads_sibling_files_but_uses_external_stdlib(self):
        modules, _, server = self._startup_modules(embedded=True)
        with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)):
            with patch.object(threading, 'Thread') as thread:
                runpy.run_path(str(self.entry))
                self.assertIn(str(self.mods / 'IronPython' / 'Libs'), sys.path)
                self.assertIn(str(self.entry.parent), sys.path)
                thread.call_args.kwargs['target']()
                server.serve_forever.assert_called_once_with()
                self.assertEqual(server.runtime.mods_dir, str(self.entry.parent))
                self.assertEqual(server.runtime.status()['modVersion'], 'test')

    def test_entry_defers_debug_port_lookup_and_http_to_one_worker(self):
        filename = ROOT / 'cheat-gui.py'
        code = compile(filename.read_bytes(), str(filename), 'exec')
        modules, assembly, server = self._startup_modules()
        interactive = assembly.GetType.return_value
        field = interactive.GetField.return_value
        probe = modules['gui_startup_probe']

        with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)):
            with patch.object(threading, 'Thread') as thread, patch('builtins.open', wraps=open) as source:
                exec(code, {'__file__': 'mods/cheat-gui.py'})
                assembly.GetType.assert_not_called()
                field.GetValue.assert_not_called()
                source.assert_not_called()
                probe.bind.assert_not_called()
                thread.assert_called_once()
                thread.return_value.start.assert_called_once()
                self.assertTrue(thread.call_args.kwargs['daemon'])

                thread.call_args.kwargs['target']()
                assembly.GetType.assert_called_once_with('LawnMod.IronPyInteractive')
                interactive.GetField.assert_called_once_with('mWS', 40)
                field.GetValue.assert_called_once_with(None)
                mods_dir = str(self.mods / 'mods')
                source.assert_any_call(os.path.join(mods_dir, 'pgvztool', 'gui_http.py'), 'rb')
                probe.bind.assert_called_once_with(58080, server.runtime)
                self.assertEqual(server.runtime.instance, 'instance')
                self.assertEqual(server.runtime.debug_port, 8093)
                self.assertIsNone(server.runtime.debug_port_error)
                self.assertEqual(server.runtime.status()['debugPort'], 8093)
                self.assertIsNone(server.runtime.status()['debugPortError'])
                field.GetValue.assert_called_once_with(None)
                server.serve_forever.assert_called_once_with()
                server.server_close.assert_called_once_with()

                self.assertFalse(self.log.exists())
                field.GetValue.return_value = None
                exec(code, {'__file__': 'mods/cheat-gui.py'})
                thread.call_args.kwargs['target']()
                self.assertIsNone(server.runtime.debug_port)
                status = server.runtime.status()
                self.assertEqual(status['debugPortError'], 'IronPyInteractive.mWS has not been created')
                self.assertIsNone(status['error'])
                self.assertEqual(server.serve_forever.call_count, 2)
                self.assertIn(status['debugPortError'], self.log.read_text(encoding='utf-8'))

    def test_entry_and_version_failures_are_recorded_before_mod_import(self):
        modules, _, server = self._startup_modules()
        with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)):
            with patch.object(threading, 'Thread') as thread:
                thread.return_value.start.side_effect = RuntimeError('thread unavailable')
                runpy.run_path(str(self.entry))
                self.assertIn('thread unavailable', self.log.read_text(encoding='utf-8'))
                thread.return_value.start.side_effect = None
                (self.mods / 'mods' / 'pgvz' / 'version.py').write_text('bad syntax', encoding='utf-8')
                thread.call_args.kwargs['target']()
                server.serve_forever.assert_called_once_with()
                self.assertIn('SyntaxError', self.log.read_text(encoding='utf-8'))

    def test_http_startup_errors_append_tracebacks_and_success_leaves_log_untouched(self):
        modules, _, server = self._startup_modules()
        filename = ROOT / 'cheat-gui.py'
        code = compile(filename.read_bytes(), str(filename), 'exec')
        probe = modules['gui_startup_probe']
        with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)):
            with patch.object(threading, 'Thread') as thread:
                exec(code, {'__file__': str(self.entry)})
                serve = thread.call_args.kwargs['target']
                with patch.object(probe, 'bind', side_effect=OSError('occupied')) as bind:
                    serve()
                    self.assertEqual(bind.call_count, 10)
                first = self.log.read_text(encoding='utf-8')
                self.assertEqual(first.count('[PGvZTool]'), 1)
                self.assertIn('GUI HTTP 服务', first)
                self.assertIn('Traceback', first)
                self.assertIn('OSError: occupied', first)

                with patch.object(probe, 'bind', side_effect=[OSError('occupied'), server]):
                    serve()
                self.assertEqual(self.log.read_text(encoding='utf-8'), first)

                (self.mods / 'mods' / 'pgvztool' / 'gui_http.py').unlink()
                serve()
                errors = self.log.read_text(encoding='utf-8')
                self.assertTrue(errors.startswith(first))
                self.assertIn('FileNotFoundError', errors[len(first):])
                self.assertIn('gui_http.py', errors[len(first):])

    def test_mod_import_failure_reaches_status_even_when_logging_fails(self):
        modules, _, server = self._startup_modules()
        modules['Sexy'] = types.SimpleNamespace(GlobalStaticVars=types.SimpleNamespace(
            gSexyAppBase=types.SimpleNamespace(mLoadingThreadStarted=True)))
        modules['Lawn'] = types.SimpleNamespace(LawnApp=types.SimpleNamespace(AppVersionNumber='PGvZ 1.4.5'))
        modules['pgvztool'] = types.ModuleType('pgvztool')
        with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)):
            with patch.object(threading, 'Thread') as thread:
                runpy.run_path(str(self.entry))
                thread.call_args.kwargs['target']()
                thread.call_args.kwargs['target']()
                status = server.runtime.status()
                self.assertTrue(status['ready'])
                self.assertIn('Traceback', status['error'])
                self.assertIn('gui_dispatcher', status['error'])
                self.assertIn(status['error'].rstrip(), self.log.read_text(encoding='utf-8'))
                with patch('builtins.open', side_effect=PermissionError('log not writable')):
                    server.runtime._load_mod()
                self.assertIn('gui_dispatcher', server.runtime.status()['error'])

    def test_port_selection_publishes_first_success_and_stops_after_ten_attempts(self):
        for unavailable in (0, 1, 9, 10):
            with self.subTest(unavailable=unavailable):
                create_server = runpy.run_path(str(ROOT / 'pgvztool/gui_http.py'))['create_server']
                module = create_server.__globals__
                expected_port = 58080 + unavailable if unavailable < 10 else None
                runtime = Mock()
                runtime.start.side_effect = lambda: self.assertEqual(module['bound_port'], expected_port)

                def bind(port, _runtime):
                    if port < 58080 + unavailable:
                        raise OSError('Port is occupied')
                    return types.SimpleNamespace(server_port=port)

                with patch.dict(module, GuiRuntime=Mock(return_value=runtime), _ThreadingServer=Mock(side_effect=bind)):
                    if expected_port is None:
                        with self.assertRaises(OSError):
                            create_server(self.mods, 58080, 'instance', Mock())
                    else:
                        server = create_server(self.mods, 58080, 'instance', Mock())
                        self.assertEqual(server.server_port, expected_port)
                    attempts = [call.args[0] for call in module['_ThreadingServer'].call_args_list]
                    self.assertEqual(attempts, list(range(58080, 58080 + min(unavailable + 1, 10))))
                runtime.start.assert_called_once_with()

    def test_reject_escaped_paths_and_serve_gui_files(self):
        handler = runpy.run_path(str(ROOT / 'pgvztool/gui_http.py'))['_GUIHandler']
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        server.runtime = types.SimpleNamespace(mods_dir=str(self.mods))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for url in ('/../secret.txt', '/%2e%2e/secret.txt', '/..%5csecret.txt',
                        '/../gui-other/secret.txt'):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
                connection.request('GET', url)
                response = connection.getresponse()
                self.assertEqual(response.status, 403, url)
                self.assertNotIn(b'PRIVATE OUTSIDE FILE', response.read())
                connection.close()
            for url, expected in (('/', b'GUI index'), ('/styles.css?v=1#fragment', b'GUI style'),
                                  ('/js/../styles.css', b'GUI style')):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
                connection.request('GET', url)
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), expected)
                connection.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_link_targets_are_not_resolved_for_directory_check(self):
        cls = runpy.run_path(str(ROOT / 'pgvztool/gui_http.py'))['_GUIHandler']
        handler = cls.__new__(cls)
        handler.server = types.SimpleNamespace(runtime=types.SimpleNamespace(mods_dir=str(self.mods)))
        outside = str(self.mods / 'secret.txt')
        # Model a user-created link; translation keeps the path under gui without resolving its target.
        with patch.object(os.path, 'realpath', return_value=outside):
            self.assertEqual(handler.translate_path('/linked/secret.txt'),
                             str(self.mods / 'gui' / 'linked' / 'secret.txt'))

    def test_status_submit_and_poll_share_the_static_file_listener(self):
        namespace = runpy.run_path(str(ROOT / 'pgvztool/gui_http.py'))
        calls = []

        def submit(body, *, close_on_release):
            calls.append(('submit', json.loads(body), close_on_release))
            return '{"action":"queued","id":"one"}'

        def poll(client_id, *, revision):
            calls.append(('poll', client_id, revision))
            return '{"results":[],"updates":[]}'

        runtime = types.SimpleNamespace(
            mods_dir=str(self.mods), instance='current-game',
            status=lambda: {'ready': True, 'instance': 'current-game'},
            dispatcher=types.SimpleNamespace(submit=submit, poll=poll),
        )
        server = namespace['_ThreadingServer'](0, runtime)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        origin = 'http://127.0.0.1:{}'.format(server.server_port)
        headers = {'Origin': origin, 'X-PGvZ-Instance': 'current-game', 'Content-Type': 'application/json'}

        def request(method, path, body=None, request_headers=None):
            conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            try:
                conn.request(method, path, body, request_headers or {})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()

        self.assertEqual(request('GET', '/'), (200, b'GUI index'))
        status, body = request('GET', '/api/status')
        self.assertEqual((status, json.loads(body)['instance']), (200, 'current-game'))
        payload = '{"_clientId":"page","kind":"action","id":"one","name":"winLevel"}'
        self.assertEqual(request('POST', '/api/request', payload, dict(headers, Origin='https://example.org'))[0], 403)
        self.assertEqual(request('GET', '/api/status', request_headers={'Host': 'example.org'})[0], 403)
        self.assertEqual(request('POST', '/api/request', payload, {**headers, 'X-PGvZ-Instance': 'old'})[0], 409)
        self.assertEqual(calls, [])
        status, body = request('POST', '/api/request', payload, headers)
        self.assertEqual((status, json.loads(body)), (200, {'action': 'queued', 'id': 'one'}))
        status, body = request('POST', '/api/poll', '{"_clientId":"page","revision":3}', headers)
        self.assertEqual((status, json.loads(body)), (200, {'results': [], 'updates': []}))
        self.assertEqual(calls, [('submit', json.loads(payload), True), ('poll', 'page', 3)])

    def test_startup_status_preserves_version_metadata_when_dispatcher_import_fails(self):
        metadata = self.mods / 'pgvz' / 'version.py'
        metadata.parent.mkdir()
        metadata.write_text("MOD_VERSION = '1.18.1'\nSUPPORTED_GAME_VERSIONS = ('1.4.3',)\n", encoding='utf-8')
        namespace = runpy.run_path(str(ROOT / 'pgvztool/gui_http.py'))
        with patch.dict(namespace['GuiRuntime'].__init__.__globals__, _get_websocket_port=lambda: 8093):
            runtime = namespace['GuiRuntime'](str(self.mods), 'current-game', lambda stage, error: str(error))
        self.assertEqual(runtime.status()['debugPort'], 8093)
        sexy = types.ModuleType('Sexy')
        sexy.GlobalStaticVars = types.SimpleNamespace(
            gSexyAppBase=types.SimpleNamespace(mLoadingThreadStarted=True),
        )
        lawn = types.ModuleType('Lawn')
        lawn.LawnApp = types.SimpleNamespace(AppVersionNumber='PGvZ 1.4.3')
        broken_mod = types.ModuleType('pgvztool')
        with patch.dict(sys.modules, {'Sexy': sexy, 'Lawn': lawn, 'pgvztool': broken_mod}):
            runtime.start()
            self.assertTrue(runtime._done.wait(2))
            status = runtime.status()
        self.assertTrue(status['ready'])
        self.assertEqual(status['debugPort'], 8093)
        self.assertIsNone(runtime.dispatcher)
        self.assertIn('gui_dispatcher', status['error'])
        self.assertEqual((status['version'], status['modVersion'], status['supportedVersions']),
                         ('1.4.3', '1.18.1', ('1.4.3',)))


if __name__ == '__main__':
    unittest.main()
