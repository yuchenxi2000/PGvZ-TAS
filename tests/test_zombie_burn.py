"""火爆辣椒清行时，先缓存依赖身体动画的判定框。"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call


class ZombieBurnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'pgvztool' / 'hook.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        hook = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'Zombie__ApplyBurn')
        hook.decorator_list = []
        cls.phases = SimpleNamespace(DolphinIntoPool='enter', DolphinInJump='jump', SnorkelIntoPool='dive')
        cls.options = SimpleNamespace(zombieNoDie=False)
        env = {'Lawn': SimpleNamespace(Zombie=object, ZombiePhase=cls.phases), 'cheat_option': cls.options}
        exec(compile(ast.Module(body=[hook], type_ignores=[]), str(path), 'exec'), env)
        cls.burn = staticmethod(env[hook.name])

    def setUp(self):
        self.options.zombieNoDie = False
        self.zombie = SimpleNamespace(mZombiePhase=self.phases.DolphinIntoPool, mDead=False,
                                      mBodyReanimID=object(), GetZombieRect=Mock())

    def test_rectangle_available_before_death_and_loot(self):
        for phase in vars(self.phases).values():
            with self.subTest(phase=phase):
                self.zombie.mZombiePhase = phase
                calls = Mock()
                self.zombie.GetZombieRect = calls.rect
                self.burn(calls.original, self.zombie)
                self.assertEqual(calls.mock_calls, [call.rect(), call.original(self.zombie)])

    def test_other_phases_and_repeated_burn_use_native_path(self):
        for phase, dead in [('riding', False), (self.phases.DolphinIntoPool, True)]:
            self.zombie.mZombiePhase = phase
            self.zombie.mDead = dead
            if dead:
                self.zombie.mBodyReanimID = None
            original = Mock()
            self.burn(original, self.zombie)
            original.assert_called_once_with(self.zombie)
            self.zombie.GetZombieRect.assert_not_called()

    def test_invincibility_skips_burn_and_rectangle(self):
        self.options.zombieNoDie = True
        original = Mock()
        self.burn(original, self.zombie)
        original.assert_not_called()
        self.zombie.GetZombieRect.assert_not_called()
