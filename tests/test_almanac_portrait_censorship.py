"""Platform-dependent Almanac portrait censorship."""
import ast
import pathlib
import types
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
NS = types.SimpleNamespace


class AlmanacPortraitCensorshipTests(unittest.TestCase):
    def setUp(self):
        self.options = NS(disableTachieCensor=False)
        namespace = {'Lawn': NS(LawnApp=object), 'cheat_option': self.options}
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        hook = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'LawnApp__ShouldCensorTachie')
        hook.decorator_list = []
        exec(compile(ast.Module(body=[hook], type_ignores=[]), 'almanac-portrait-censorship', 'exec'), namespace)
        self.censor = namespace[hook.name]

    def test_portrait_option_keeps_native_platform_result_until_enabled(self):
        calls = []
        for native in (False, True):
            def original(app):
                calls.append(app)
                return native
            self.assertEqual(self.censor(original, 'app'), native)
            self.options.disableTachieCensor = True
            self.assertFalse(self.censor(original, 'app'))
            self.options.disableTachieCensor = False
            self.assertEqual(self.censor(original, 'app'), native)
        self.assertEqual(calls, ['app'] * 4)

if __name__ == '__main__':
    unittest.main()
