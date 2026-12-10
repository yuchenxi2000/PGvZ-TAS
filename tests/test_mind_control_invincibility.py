"""Zombie invincibility takes precedence over both hypnosis options."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


class MindControlInvincibilityTests(unittest.TestCase):
    def setUp(self):
        self.options = SimpleNamespace(zombieNoDie=True, allZombiesHypnotizable=True,
                                       hypnoCattailAlwaysHypnotize=True)
        self.rng_overrides = {20: 7}
        self.force_mind_control = Mock()
        self.spike_type = object()
        path = Path(__file__).resolve().parents[1] / 'pgvztool' / 'hook.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        hooks = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ('Zombie__ApplyMindControl', 'Projectile__DoImpact')]
        for hook in hooks:
            hook.decorator_list = []
        self.namespace = {
            'Lawn': SimpleNamespace(Zombie=object, Projectile=object,
                                    ProjectileType=SimpleNamespace(HypnoCattailSpike=self.spike_type)),
            'cheat_option': self.options,
            'rng_manip': SimpleNamespace(forced_int_by_ceiling=self.rng_overrides),
            '_ForceMindControl': self.force_mind_control,
        }
        exec(compile(ast.Module(body=hooks, type_ignores=[]), str(path), 'exec'), self.namespace)

    def test_invincibility_blocks_native_hypnosis_and_the_type_override(self):
        original = Mock()
        zombie = SimpleNamespace(mMindControlled=False, IsDeadOrDying=lambda: False,
                                 IsBobsledTeamWithSled=lambda: False)
        apply_mind_control = self.namespace['Zombie__ApplyMindControl']
        apply_mind_control(original, zombie)
        original.assert_not_called()
        self.force_mind_control.assert_not_called()

        self.options.zombieNoDie = False
        apply_mind_control(original, zombie)
        original.assert_called_once_with(zombie)
        self.force_mind_control.assert_called_once_with(zombie)

    def test_spike_hits_once_and_skips_the_forced_roll_against_an_invincible_zombie(self):
        original = Mock()
        spike = Mock(mProjectileType=self.spike_type)
        zombie = object()
        self.namespace['Projectile__DoImpact'](original, spike, zombie)
        original.assert_not_called()
        spike.PlayImpactSound.assert_called_once_with(zombie)
        spike.Die.assert_called_once_with()
        self.assertEqual(self.rng_overrides, {20: 7})

    def test_other_impacts_use_native_logic_and_normal_spikes_restore_the_rng_override(self):
        original = Mock(side_effect=lambda *_: self.rng_overrides[20])
        spike = Mock(mProjectileType=self.spike_type)
        other_projectile = Mock(mProjectileType=object())
        zombie = object()
        impact = self.namespace['Projectile__DoImpact']
        self.assertEqual(impact(original, spike, None), 7)
        self.assertEqual(impact(original, other_projectile, zombie), 7)
        self.options.zombieNoDie = False
        self.assertEqual(impact(original, spike, zombie), 0)
        self.assertEqual(self.rng_overrides, {20: 7})
