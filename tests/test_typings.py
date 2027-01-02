import ast
import unittest
from pathlib import Path


TYPINGS = Path(__file__).resolve().parents[1] / 'typings'


class TypingsTests(unittest.TestCase):
    def test_stubs_compile(self):
        for path in TYPINGS.rglob('*.pyi'):
            with self.subTest(path=path.relative_to(TYPINGS)):
                compile(path.read_bytes(), str(path), 'exec')

    def test_manual_generic_annotations(self):
        def methods(module, name):
            cls = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == name)
            return {node.name: node for node in cls.body if isinstance(node, ast.FunctionDef)}

        system = ast.parse((TYPINGS / 'System/__init__.pyi').read_bytes())
        generic = ast.parse((TYPINGS / 'System/Collections/Generic/__init__.pyi').read_bytes())
        typevar = next(node.value for node in system.body if isinstance(node, ast.Assign)
                       and getattr(node.targets[0], 'id', None) == 'Array_1_T')
        self.assertFalse(any(kw.arg == 'covariant' and kw.value.value for kw in typevar.keywords))
        array = methods(system, 'Array_1')
        self.assertEqual(array['__getitem__'].returns.id, 'Array_1_T')
        self.assertEqual(array['__setitem__'].args.args[-1].annotation.id, 'Array_1_T')
        items = methods(generic, 'List_1')
        self.assertEqual(items['__getitem__'].returns.id, 'List_1_T')
        func = methods(system, 'Func_2')
        self.assertEqual(len(func['__call__'].args.args), 2)
