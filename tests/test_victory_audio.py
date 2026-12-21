import ast
import pathlib
import types
import unittest
from unittest.mock import Mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
NS = types.SimpleNamespace


class VictoryAudioTests(unittest.TestCase):
    def setUp(self):
        self.app = NS(mSoundManager=Mock())
        self.orig = Mock()
        self.set_master = Mock()
        self.sound = Mock(SoundId=58)
        self.sound.IsPlaying.return_value = False
        self.instance = NS(mInstance=self.sound)
        self.foley = NS()
        namespace = {
            'Sexy': NS(Resources=NS(SOUND_WINMUSIC=58), TodLib=NS(TodFoley=NS(ApplyMusicVolume=object())),
                       XNASoundInstance=NS(SetMasterVolume=object())),
            'LawnMod': NS(MonoModUtils=NS(HookTo=lambda method: lambda callback: callback)),
            'GetLawnApp': lambda: self.app,
        }
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        names = {'TodFoley__ApplyMusicVolume', 'XNASoundInstance__SetMasterVolume'}
        hooks = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
        exec(compile(ast.Module(body=hooks, type_ignores=[]), 'victory-audio', 'exec'), namespace)
        self.apply = namespace['TodFoley__ApplyMusicVolume']
        self.sound.SetMasterVolume.side_effect = lambda volume: namespace['XNASoundInstance__SetMasterVolume'](
            self.set_master, self.sound, volume)

    def start_winmusic(self, music, sfx):
        self.app.mMusicVolume, self.app.mSfxVolume = music, sfx
        self.sound.SetMasterVolume(0.65 * sfx)
        self.apply(self.orig, self.foley, self.instance)
        return self.sound.SetVolume.call_args.args[0] * self.set_master.call_args.args[1]

    def test_default_gain_matches_original_game(self):
        self.assertAlmostEqual(self.start_winmusic(0.8, 0.8), 0.65 * 0.8 * 0.8 ** 2)

    def test_winmusic_tracks_music_only_except_when_muted(self):
        for music in (0, 0.13, 0.8, 1):
            for sfx in (0, 0.001, 0.15, 1):
                with self.subTest(music=music, sfx=sfx):
                    self.assertAlmostEqual(self.start_winmusic(music, sfx), 0.416 * music if sfx else 0)
        self.orig.assert_not_called()

    def test_live_slider_refresh_and_focus_restore(self):
        self.start_winmusic(0.8, 0.4)
        self.sound.IsPlaying.return_value = True
        self.app.mMusicVolume = 0.2
        for master in (0.4, 0.0):
            self.app.mSoundManager.GetMasterVolume.return_value = master
            self.apply(self.orig, self.foley, self.instance)
            self.sound.SetVolume.assert_called_with(0.416 * 0.2)
            self.set_master.assert_called_with(self.sound, 1.0 if master else 0.0)
        self.sound.SetMasterVolume(0.65 * 0.4)
        self.set_master.assert_called_with(self.sound, 1.0)
        self.app.mSoundManager.SetMasterVolume.assert_not_called()

    def test_unrelated_sound_keeps_native_handling(self):
        self.sound.SoundId = 100
        self.apply(self.orig, self.foley, self.instance)
        self.orig.assert_called_once_with(self.foley, self.instance)
        self.sound.SetVolume.assert_not_called()
        self.sound.SetMasterVolume(0.26)
        self.set_master.assert_called_once_with(self.sound, 0.26)
