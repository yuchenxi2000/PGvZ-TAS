"""Audio call-site patches for PGvZ 1.4.3 focus transitions."""
import ast
import pathlib
import types
import unittest
from unittest.mock import Mock, call


ROOT = pathlib.Path(__file__).resolve().parents[1]
NS = types.SimpleNamespace


class FocusAudioTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        functions = {'LawnApp__AppEnteredBackground', 'LawnApp__LostFocus', '_install_focus_audio_hooks'}
        variables = {'_keep_audio_for_focus_cycle', '_focus_loss_autosave', '_focus_audio_hooks'}
        nodes = [node for node in tree.body
                 if (isinstance(node, ast.FunctionDef) and node.name in functions)
                 or (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                     and node.targets[0].id in variables)]
        self.edits = {}
        self.cursor = Mock()
        self.delegate = Mock()

        def boolean_func(callback):
            return callback

        self.cursor.EmitDelegate = {boolean_func: self.delegate}
        self.ops = NS(**{name: name for name in ('Call', 'Callvirt', 'Pop', 'Brtrue', 'Br')})
        app = NS(AppEnteredBackground='AppEnteredBackground', LostFocus='LostFocus', GetMethod=lambda name: name)
        self.main = NS(GetMethod=lambda name, *_: name, RunWhenLocked=False)
        self.options = NS(runBackground=False)
        self.namespace = {
            'LawnMod': NS(MonoModUtils=NS(HookTo=lambda _: lambda wrapper: wrapper)),
            'Sexy': NS(Main=self.main), 'Lawn': NS(LawnApp=app, Board=app), 'cheat_option': self.options,
            'clr': NS(GetClrType=lambda native: native),
            'System': NS(Func={bool: boolean_func}, Boolean=bool),
            'BindingFlags': NS(Instance=4, NonPublic=32), 'OpCodes': self.ops,
            'MonoMod': NS(Cil=NS(ILCursor=lambda _: self.cursor, ILContext=NS(Manipulator=lambda edit: edit),
                                 MoveType=NS(AfterLabel='after-label', After='after'))),
            'ILHook': self.edits.setdefault,
        }
        exec(compile(ast.Module(body=nodes, type_ignores=[]), 'focus-audio-hooks', 'exec'), self.namespace)

    def get_audio_guard(self, caller, owner, callee, parameter_count):
        operand = NS(Name=callee, DeclaringType=NS(FullName=owner), Parameters=NS(Count=parameter_count))
        audio_call = NS(OpCode=self.ops.Callvirt, Operand=operand)
        other_call = NS(OpCode=self.ops.Call, Operand=NS(Name='NonAudioCall'))
        self.cursor.reset_mock()
        self.cursor.DefineLabel.side_effect = ['original', 'after']
        self.edits[caller](NS(Body=NS(Instructions=[other_call, audio_call])))
        self.cursor.Goto.assert_any_call(audio_call, 'after-label')
        self.cursor.Goto.assert_any_call(audio_call, 'after')
        self.assertEqual(
            self.cursor.Emit.call_args_list,
            [call(self.ops.Brtrue, 'original')] + [call(self.ops.Pop)] * (parameter_count + 1)
            + [call(self.ops.Br, 'after')],
        )
        self.assertEqual(self.cursor.MarkLabel.call_args_list, [call('original'), call('after')])
        self.cursor.Remove.assert_not_called()
        return self.delegate.call_args.args[0]

    def test_focus_handlers_use_setting_at_focus_loss(self):
        for caller, owner, callee, parameters in (
            ('OnDeactivated', 'Sexy.MusicInterface', 'PauseMusic', 0),
            ('OnActivated', 'Sexy.MusicInterface', 'ResumeMusic', 0),
            ('LostFocus', 'Sexy.SoundManager', 'SetMasterVolume', 1),
            ('GotFocus', 'Sexy.SoundManager', 'SetMasterVolume', 1),
        ):
            with self.subTest(caller=caller):
                use_native_audio = self.get_audio_guard(caller, owner, callee, parameters)
                lose_focus = self.namespace['LawnApp__LostFocus']
                for enabled in (False, True):
                    self.options.runBackground = enabled

                    def original(_):
                        self.assertEqual(self.main.RunWhenLocked, enabled)
                        self.assertEqual(use_native_audio(), not enabled)

                    lose_focus(original, object())
                    self.options.runBackground = not enabled
                    self.assertEqual(use_native_audio(), not enabled)

    def test_only_background_running_autosave_skips_music_pause(self):
        should_pause = self.get_audio_guard('TryToSaveGame', 'Lawn.Music', 'GameMusicPause', 1)
        autosave = self.namespace['LawnApp__AppEnteredBackground']
        lose_focus = self.namespace['LawnApp__LostFocus']
        app = object()

        def save(current_app):
            self.assertIs(current_app, app)
            self.assertEqual(should_pause(), not enabled)
            raise RuntimeError('save failed')

        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                self.options.runBackground = enabled
                lose_focus(lambda _: None, app)
                self.assertTrue(should_pause())
                with self.assertRaisesRegex(RuntimeError, 'save failed'):
                    autosave(save, app)
                self.assertTrue(should_pause())


if __name__ == '__main__':
    unittest.main()
