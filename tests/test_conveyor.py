import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


class FastConveyorTests(unittest.TestCase):
    def test_clears_both_offsets_after_native_update_when_enabled(self):
        hook_file = Path(__file__).resolve().parents[1] / 'pgvztool' / 'hook.py'
        tree = ast.parse(hook_file.read_text(encoding='utf-8'))
        hook = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'Challenge__UpdateConveyorBelt')
        hook.decorator_list = []
        options = SimpleNamespace(conveyorNoCooling=False)
        namespace = {'Lawn': SimpleNamespace(Challenge=object), 'cheat_option': options}
        exec(compile(ast.Module(body=[hook], type_ignores=[]), str(hook_file), 'exec'), namespace)
        update = namespace[hook.name]

        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                options.conveyorNoCooling = enabled
                existing_card = SimpleNamespace(mOffsetY=150, mClassicOffsetX=220)
                new_card = SimpleNamespace(mOffsetY=0, mClassicOffsetX=0)
                seed_bank = SimpleNamespace(mNumPackets=2, mSeedPackets=[existing_card, new_card])
                challenge = SimpleNamespace(mConveyorBeltCounter=240,
                                            mBoard=SimpleNamespace(mSeedBank=seed_bank))
                counters = []

                def native_update(current):
                    counters.append(current.mConveyorBeltCounter)
                    if current.mConveyorBeltCounter <= 1:
                        new_card.mOffsetY = 200
                        new_card.mClassicOffsetX = 515

                update(native_update, challenge)

                self.assertEqual(counters, [0 if enabled else 240])
                self.assertEqual((existing_card.mOffsetY, existing_card.mClassicOffsetX),
                                 (0, 0) if enabled else (150, 220))
                self.assertEqual((new_card.mOffsetY, new_card.mClassicOffsetX), (0, 0))
