import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import Mock, patch


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_keybinds_module():
    sexy = types.ModuleType('Sexy')
    sexy.WidgetManager = type('WidgetManager', (), {})
    sexy.Widget = type('Widget', (), {})
    sexy.KeyCode = type('KeyCode', (), {})
    sexy.SexyChar = type('SexyChar', (), {})
    lawn = types.ModuleType('Lawn')
    lawn.Board = type('Board', (), {})
    reflection = types.SimpleNamespace(BindingFlags=types.SimpleNamespace(Instance=4, NonPublic=32))
    spec = importlib.util.spec_from_file_location(
        'test_keybinds_pgvztool.keybinds',
        ROOT / 'pgvztool' / 'keybinds.py',
    )
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {
        'Sexy': sexy, 'Lawn': lawn, 'System': types.ModuleType('System'),
        'System.Reflection': reflection, 'clr': Mock(),
    }):
        spec.loader.exec_module(module)
    return module


class KeybindPhysicalMapTests(unittest.TestCase):
    def setUp(self):
        self.keybinds = load_keybinds_module()
        self.binds = dict(self.keybinds.KeybindHandler.DEFAULT_BINDINGS)
        self.tas_manager = types.SimpleNamespace(
            ACTION_SAVE=0,
            ACTION_UNDO=1,
            ACTION_REDO=2,
            ACTION_ADVANCE=3,
        )

    def make_handler(self):
        return self.keybinds.KeybindHandler(None, None, self.tas_manager, self.binds)

    def test_default_map_covers_letters_digits_controls_and_punctuation(self):
        physical = self.make_handler()._physical_key_map

        self.assertEqual(physical[(ord('Q'), False)], 'q')
        self.assertEqual(physical[(ord('Q'), True)], 'q')
        self.assertEqual(physical[(ord('1'), False)], '1')
        self.assertEqual(physical[(97, False)], '1')
        self.assertEqual(physical[(97, True)], '1')
        self.assertEqual(physical[(32, False)], ' ')
        self.assertEqual(physical[(9, False)], '\t')
        self.assertEqual(physical[(192, False)], '`')
        self.assertEqual(physical[(189, False)], '-')
        self.assertEqual(physical[(187, False)], '=')

    def test_shifted_ascii_binding_uses_shift_specific_key(self):
        self.binds['pause'] = '!'
        handler = self.make_handler()
        physical = handler._physical_key_map

        self.assertEqual(physical[(ord('1'), True)], ' ')
        self.assertEqual(physical[(ord('1'), False)], '1')
        self.assertIn('!', handler._physical_input_chars)

    def test_common_ascii_bindings_allow_disabling_text_composition(self):
        # _load_config normally parses Enter to a newline before returning.
        self.binds['pause'] = '\n'
        self.binds['seed_1'] = '?'

        self.assertTrue(self.make_handler()._can_disable_text_composition)

    def test_unmappable_unicode_binding_keeps_text_composition_fallback(self):
        self.binds['seed_1'] = '中'

        self.assertFalse(self.make_handler()._can_disable_text_composition)

    def test_runtime_state_is_owned_by_each_handler(self):
        first = self.make_handler()
        second = self.make_handler()

        first._dispatching_physical_key = True
        first._desktop_board_ime_disabled = True

        self.assertFalse(second._dispatching_physical_key)
        self.assertFalse(second._desktop_board_ime_disabled)

    def test_trashcan_rebinding_releases_default_key(self):
        self.binds['trashcan'] = 'J'
        physical = self.make_handler()._physical_key_map
        for shifted in (False, True):
            self.assertEqual(physical[(ord('J'), shifted)], 'k')
            self.assertNotIn((ord('K'), shifted), physical)


class TrashcanKeyTests(unittest.TestCase):
    def setUp(self):
        module = load_keybinds_module()
        module.Lawn.GameScenes = types.SimpleNamespace(Playing=1)
        module.Lawn.CursorType = types.SimpleNamespace(Normal=0, PlantFromBank=1, PlantFromGlove=3)
        module.Lawn.GameMode = types.SimpleNamespace(ChallengeZenGarden=1, TreeOfWisdom=2)
        module.Lawn.GameObjectType = types.SimpleNamespace(Glove=1)
        self.lawn = module.Lawn
        self.discard = module._try_discard_held_object.Invoke
        flags = module.BindingFlags.Instance | module.BindingFlags.NonPublic
        module.clr.GetClrType.return_value.GetMethod.assert_called_once_with('TryDiscardHeldObject', flags)
        module.System.Char = chr
        module.Sexy.SexyChar = lambda ch: types.SimpleNamespace(value_type=ch)
        self.placer = Mock()
        self.placer.is_grid_focus_active.return_value = False
        self.placer.is_grid_focus_selecting.return_value = False
        self.handler = module.KeybindHandler(None, self.placer, Mock(), bindings={})
        self.board = Mock()
        self.board.mApp.mGameScene = module.Lawn.GameScenes.Playing
        self.board.mApp.mGameMode = 0
        self.board.mCursorObject.mCursorType = self.lawn.CursorType.PlantFromBank
        self.board.mWidgetManager.mKeyDown = [False] * 256
        self.board.CanInteractWithBoardButtons.return_value = True
        self.board.HasTrashcan.return_value = True
        self.original = Mock()
        self.board.KeyChar.side_effect = lambda ch: self.handler.key_char(self.original, self.board, ch)

    def press_k(self):
        self.handler.key_down(Mock(), self.board, ord('K'))
        self.board.KeyChar(types.SimpleNamespace(value_type='k'))
        self.original.assert_not_called()
        self.board.MouseUpWithPlant.assert_not_called()
        self.board.TrashcanHitTest.assert_not_called()

    def test_discards_once_through_native_trashcan(self):
        self.press_k()
        self.board.HasTrashcan.assert_called_once_with()
        self.discard.assert_called_once_with(self.board, None)

    def test_no_discard_when_trashcan_unavailable(self):
        self.board.HasTrashcan.return_value = False
        self.press_k()
        self.discard.assert_not_called()

    def test_glove_discard_respects_combat_tool_availability(self):
        self.board.mCursorObject.mCursorType = self.lawn.CursorType.PlantFromGlove
        self.board.HasGlove.return_value = False
        self.press_k()
        self.board.ClearCursor.assert_called_once_with()
        self.discard.assert_not_called()
        self.board.HasGlove.return_value = True
        self.board.CanUseCombatTool.return_value = False
        self.press_k()
        self.board.CanUseCombatTool.assert_called_once_with(self.lawn.GameObjectType.Glove)
        self.discard.assert_not_called()
        self.board.CanUseCombatTool.return_value = True
        self.press_k()
        self.discard.assert_called_once_with(self.board, None)

    def test_native_discard_handles_empty_cursor(self):
        self.board.mCursorObject.mCursorType = self.lawn.CursorType.Normal
        self.discard.return_value = False
        self.press_k()
        self.board.IsPlantInCursor.assert_not_called()
        self.discard.assert_called_once_with(self.board, None)
        self.board.ClearCursor.assert_not_called()

    def test_ignores_blocked_interaction(self):
        for method, blocked in (
            (self.board.CanInteractWithBoardButtons, False),
            (self.placer.is_grid_focus_active, True),
            (self.placer.is_grid_focus_selecting, True),
        ):
            method.return_value = blocked
            self.press_k()
            self.discard.assert_not_called()
            method.return_value = not blocked
        self.board.mApp.mGameScene = 0
        self.press_k()
        self.discard.assert_not_called()


if __name__ == '__main__':
    unittest.main()
