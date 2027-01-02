import ast
import pathlib
import types
import unittest
from unittest.mock import Mock


ROOT = pathlib.Path(__file__).resolve().parents[1]


class FakeCutScene:
    def __init__(self, choosing):
        self.mSeedChoosing = choosing
        self.time = 100 if choosing else 0

    def EndSeedChooser(self):
        self.mSeedChoosing = False

    def StartLevelIntro(self):
        # The game reuses this object and does not reset mSeedChoosing here.
        self.time = 0

    def Update(self):
        if not self.mSeedChoosing:
            self.time += 10


class FakeBoard:
    def __init__(self, app, stage):
        self.app = app
        self.mChallenge = types.SimpleNamespace(mSurvivalStage=stage, mChallengeState='Normal')
        self.mNumWaves = self.GetNumWavesPerSurvivalStage()
        self.mCurrentWave = 0
        self.mBoardFadeOutCounter = -1
        self.mNextSurvivalStageCounter = 0
        self.mLevelComplete = False
        self.mCutScene = FakeCutScene(app.mSeedChooserScreen is not None)

    def GetNumWavesPerSurvivalStage(self):
        if self.app.mode == 'normal':
            return 10
        if self.app.mode == 'hell' and self.mChallenge.mSurvivalStage >= 3:
            return 30
        return 20

    def IsFinalSurvivalStage(self):
        if self.app.component is not None:
            return (not self.app.component.mEndless
                    and self.mChallenge.mSurvivalStage == self.app.component.mStages - 1)
        return self.app.mode in ('normal', 'hard', 'hell') and self.mChallenge.mSurvivalStage >= 4

    def FadeOutLevel(self):
        if self.app.mGameScene != 'Playing':
            self.mLevelComplete = True
        elif self.app.IsSurvivalMode() and not self.IsFinalSurvivalStage():
            self.mNextSurvivalStageCounter = 500
        else:
            self.mBoardFadeOutCounter = 600

    def GetSurvivalFlagsCompleted(self):
        # Mirror native score accounting, including the last-flag deduction.
        flags = self.mChallenge.mSurvivalStage * self.GetNumWavesPerSurvivalStage() // 10
        if self.app.mode == 'hell' and self.mChallenge.mSurvivalStage >= 3:
            flags -= 3
        wave = self.mCurrentWave
        if wave % 10 == 0 and wave > 0 and self.mBoardFadeOutCounter < 0 and self.mNextSurvivalStageCounter == 0:
            wave -= 1
        return flags + wave // 10


class FakeComponents:
    def __init__(self, component):
        self.component = component

    def __getitem__(self, component_type):
        return lambda: self.component


class FakeApp:
    def __init__(self, mode='normal', stage=0, choosing=False, component=None):
        self.mode = mode
        self.component = component
        self.mGameMode = mode
        self.mGameScene = 'LevelIntro' if choosing else 'Playing'
        self.mSeedChooserScreen = object() if choosing else None
        self.mCreativeLevel = (types.SimpleNamespace(GetComponent=FakeComponents(component))
                               if component is not None else None)
        self.record = 0
        self.first_completion = False
        self.dialogs = []
        self.mBoard = FakeBoard(self, stage)
        self.zombies = []
        self.items = []
        self.tasks = []

    def IsSurvivalMode(self):
        return self.mode not in ('izombie', 'bowling3') and not self.IsCornRouletteLevel()

    def IsCornRouletteLevel(self):
        return self.mode in ('roulette', 'roulette_endless')

    def IsSurvivalEndless(self, mode):
        return mode == 'endless'

    def IsIZombieLevel(self):
        return self.mode == 'izombie'

    def KillDialog(self, dialog):
        self.dialogs.append(dialog)

    def finish_native_transition(self):
        board = self.mBoard
        # Finish the countdown; an intro completes immediately but can still
        # receive multiple updates before CheckForGameEnd when using speedup.
        for _ in range(4 if board.mLevelComplete else 600):
            if board.mBoardFadeOutCounter >= 0:
                board.mBoardFadeOutCounter -= 1
            if board.mNextSurvivalStageCounter > 0:
                board.mNextSurvivalStageCounter -= 1
        if board.IsFinalSurvivalStage():
            target = 5 if self.mode == 'normal' else 10
            self.first_completion = self.record < target
            self.record = max(self.record, board.GetSurvivalFlagsCompleted())
        else:
            # CheckForGameEnd kills/recreates the chooser, then InitSurvivalStage
            # calls StartLevelIntro on the existing CutScene.
            board.mChallenge.mSurvivalStage += 1
            self.mSeedChooserScreen = object()
            self.mGameScene = 'LevelIntro'
            board.mCutScene.StartLevelIntro()


def load_actions(app):
    # Load real domain methods without .NET imports or unrelated script registration.
    namespace = {
        'Lawn': types.SimpleNamespace(LawnApp=FakeApp, Board=FakeBoard,
                                     GameMode=types.SimpleNamespace(CornRoulette='roulette'),
                                     GameScenes=types.SimpleNamespace(LevelIntro='LevelIntro', Playing='Playing'),
                                     ChallengeState=types.SimpleNamespace(
                                         Normal='Normal', BowlingBossFadeOut='fade',
                                         BowlingBossEnter='enter', BowlingBossReady='ready'),
                                     GridItemType=types.SimpleNamespace(Gravestone='grave'),
                                     Creative=types.SimpleNamespace(CSSurvivalLevel=object)),
        'GetLawnApp': lambda: app,
        'IterAliveZombies': lambda: app.zombies,
        'IterAliveGridItems': lambda: app.items,
        'script_manager': types.SimpleNamespace(RunInThread=lambda func: app.tasks.append(func())),
    }
    source = ast.parse((ROOT / 'pgvztool/cheat_actions.py').read_text(encoding='utf-8'))
    cls = next(node for node in source.body if isinstance(node, ast.ClassDef) and node.name == 'CheatActions')
    cls.body = [node for node in cls.body if isinstance(node, ast.FunctionDef)
                and node.name in ('__init__', '_WinLevel', '_WinCornRoulette', 'WinLevel', 'NextStage')]
    waves = ast.parse((ROOT / 'pgvztool/zombie_waves.py').read_text(encoding='utf-8'))
    intro = [node for node in waves.body if isinstance(node, ast.FunctionDef)
             and node.name in ('is_bowling_intro', 'end_bowling_intro')]
    exec(compile(ast.Module(body=intro + [cls], type_ignores=[]), 'cheat-actions', 'exec'), namespace)
    return namespace['CheatActions'](types.SimpleNamespace(wontLose=False))


class CheatCompletionTests(unittest.TestCase):
    def run_action(self, app, action):
        cheat = load_actions(app)
        getattr(cheat, action)()
        self.assertEqual(app.record, 0, 'Save records through the native completion flow')

    def test_finish_bowling_exits_intro_before_removing_boss(self):
        for action in ('WinLevel', 'NextStage'):
            for state in ('fade', 'enter', 'ready'):
                with self.subTest(action=action, state=state):
                    app = FakeApp('bowling3')
                    challenge = app.mBoard.mChallenge
                    challenge.mChallengeState = state
                    animation = Mock() if state == 'ready' else None
                    challenge.mReanimChallenge = animation
                    if state != 'fade':
                        boss = Mock()
                        boss.DieNoLoot.side_effect = lambda _: self.assertEqual(challenge.mChallengeState, 'Normal')
                        app.zombies.append(boss)
                    self.run_action(app, action)
                    self.assertEqual(challenge.mChallengeState, 'Normal')
                    self.assertEqual(challenge.mChallengeStateCounter, 0)
                    self.assertIsNone(challenge.mReanimChallenge)
                    if animation:
                        animation.ReanimationDie.assert_called_once_with()
                    if state != 'fade':
                        boss.DieNoLoot.assert_called_once_with(False)
                    self.assertEqual(app.mBoard.mBoardFadeOutCounter, 600)

    def test_win_records_full_trophy_score_from_battle_and_chooser(self):
        for mode, score, waves in (('normal', 5, 10), ('hard', 10, 20), ('hell', 12, 30)):
            for choosing in (False, True):
                with self.subTest(mode=mode, choosing=choosing):
                    app = FakeApp(mode=mode, choosing=choosing)
                    self.run_action(app, 'WinLevel')
                    self.assertEqual(app.mBoard.mNumWaves, waves)
                    self.assertEqual(app.mBoard.mCurrentWave, waves)
                    app.finish_native_transition()
                    self.assertEqual(app.record, score)
                    self.assertTrue(app.first_completion)

    def test_next_stage_ends_old_chooser_before_restarting_intro(self):
        app = FakeApp(stage=1, choosing=True)
        self.run_action(app, 'NextStage')
        self.assertFalse(app.mBoard.mCutScene.mSeedChoosing)
        self.assertEqual(app.mBoard.mChallenge.mSurvivalStage, 1)
        app.finish_native_transition()
        self.assertEqual(app.mBoard.mChallenge.mSurvivalStage, 2)
        self.assertIsNotNone(app.mSeedChooserScreen)
        app.mBoard.mCutScene.Update()
        self.assertGreater(app.mBoard.mCutScene.time, 0)

    def test_next_stage_at_final_stage_also_records_trophy(self):
        for mode, score in (('normal', 5), ('hard', 10), ('hell', 12)):
            with self.subTest(mode=mode):
                app = FakeApp(mode=mode, stage=4, choosing=True)
                self.run_action(app, 'NextStage')
                app.finish_native_transition()
                self.assertEqual(app.record, score)

    def test_endless_actions_advance_exactly_one_stage(self):
        for action in ('WinLevel', 'NextStage'):
            for choosing in (False, True):
                with self.subTest(action=action, choosing=choosing):
                    app = FakeApp(mode='endless', stage=37, choosing=choosing)
                    self.run_action(app, action)
                    app.finish_native_transition()
                    self.assertEqual(app.mBoard.mChallenge.mSurvivalStage, 38)
                    self.assertFalse(app.mBoard.mCutScene.mSeedChoosing)

    def test_custom_finite_and_endless_stage_rules(self):
        for endless in (False, True):
            with self.subTest(endless=endless):
                app = FakeApp(mode='custom', choosing=True,
                              component=types.SimpleNamespace(mEndless=endless, mStages=8))
                self.run_action(app, 'WinLevel')
                self.assertEqual(app.mBoard.mChallenge.mSurvivalStage, 0 if endless else 7)
                self.assertEqual(app.mBoard.IsFinalSurvivalStage(), not endless)
                self.assertFalse(app.mBoard.mCutScene.mSeedChoosing)

    def roulette(self, mode='roulette', wins=0, losses=0):
        app = FakeApp(mode=mode, stage=wins + losses)
        board = app.mBoard
        board.mManualPaused = True
        board.mChallenge.mChallengeScore = wins
        board.mChallenge.mChallengeState = 'CornRouletteTurnZombie'
        board.mChallenge.CornRouletteCancelQueueCards = Mock()
        app.zombies = [Mock(mFromWave=1), Mock(mFromWave=2)]
        app.items = [Mock(mGridItemType=kind) for kind in ('grave', 'brain', 'grave')]
        return app

    def test_roulette_win_and_deciding_stage_finish_without_killing_either_side(self):
        for action, wins in (('WinLevel', 0), ('WinLevel', 1), ('NextStage', 1)):
            with self.subTest(action=action, wins=wins):
                app = self.roulette(wins=wins, losses=1)
                self.run_action(app, action)
                board = app.mBoard
                for zombie in app.zombies:
                    zombie.DieNoLoot.assert_not_called()
                self.assertEqual(board.mChallenge.mChallengeState, 'Normal')
                self.assertEqual(board.mChallenge.mChallengeScore, 2)
                self.assertEqual(board.mChallenge.mSurvivalStage, 3)
                self.assertEqual(board.mNextSurvivalStageCounter, 0)
                self.assertGreater(board.mBoardFadeOutCounter, 0)
                self.assertEqual(app.dialogs, [19])

    def test_roulette_nonfinal_win_leaves_scoring_and_streak_to_native_update(self):
        for mode, action, wins in (('roulette', 'NextStage', 0),
                                   ('roulette_endless', 'NextStage', 7),
                                   ('roulette_endless', 'WinLevel', 7)):
            with self.subTest(mode=mode, action=action):
                app = self.roulette(mode, wins, losses=1)
                self.run_action(app, action)
                board = app.mBoard
                for zombie in app.zombies:
                    zombie.DieNoLoot.assert_not_called()
                app.items[0].GridItemDie.assert_called_once_with()
                app.items[1].GridItemDie.assert_not_called()
                app.items[2].GridItemDie.assert_called_once_with()
                board.mChallenge.CornRouletteCancelQueueCards.assert_called_once_with()
                self.assertFalse(board.mManualPaused)
                self.assertEqual(app.dialogs, [19])
                self.assertNotEqual(board.mChallenge.mChallengeState, 'Normal')
                self.assertEqual(board.mChallenge.mChallengeScore, wins)
                self.assertEqual(board.mChallenge.mSurvivalStage, wins + 1)
                self.assertEqual(board.mBoardFadeOutCounter, -1)
                self.assertEqual(board.mNextSurvivalStageCounter, 0)

    def test_roulette_next_stage_during_transition_does_not_count_again(self):
        app = self.roulette(wins=1)
        app.mBoard.mChallenge.mChallengeState = 'Normal'
        app.mBoard.mNextSurvivalStageCounter = 200
        self.run_action(app, 'NextStage')
        self.assertEqual(app.mBoard.mChallenge.mChallengeScore, 1)
        self.assertEqual(app.mBoard.mBoardFadeOutCounter, -1)
        self.assertEqual(app.mBoard.mNextSurvivalStageCounter, 200)
        self.run_action(app, 'WinLevel')
        self.assertEqual(app.mBoard.mChallenge.mChallengeScore, 2)
        self.assertEqual(app.mBoard.mNextSurvivalStageCounter, 0)
        self.assertGreater(app.mBoard.mBoardFadeOutCounter, 0)

    def test_roulette_during_damage_clears_only_temporary_zombies(self):
        for action in ('WinLevel', 'NextStage'):
            with self.subTest(action=action):
                app = self.roulette()
                app.mBoard.mChallenge.mChallengeState = 'CornRouletteScoreZombie'
                app.zombies.append(Mock(mFromWave=0))
                self.run_action(app, action)
                app.zombies[2].DieNoLoot.assert_called_once_with(False)
                for zombie in app.zombies[:2]:
                    zombie.DieNoLoot.assert_not_called()

    def test_roulette_intro_waits_for_graves_only_on_original_board(self):
        for restarted in (False, True):
            with self.subTest(restarted=restarted):
                app = self.roulette('roulette_endless')
                app.mGameScene = 'LevelIntro'
                self.run_action(app, 'WinLevel')
                task, = app.tasks
                next(task)
                app.items[0].GridItemDie.assert_not_called()
                if restarted:
                    app.mBoard = FakeBoard(app, 0)
                app.mGameScene = 'Playing'
                with self.assertRaises(StopIteration):
                    next(task)
                self.assertEqual(app.items[0].GridItemDie.call_count, 0 if restarted else 1)

    def test_no_board_actions_are_noops(self):
        for action in ('WinLevel', 'NextStage'):
            app = FakeApp()
            app.mBoard = None
            self.run_action(app, action)
            self.assertEqual(app.dialogs, [])

    def test_lose_level_restores_option_when_native_call_fails(self):
        names = ('Normal', 'Gargantuar', 'RedeyeGargantuar', 'Polevaulter', 'Catapult',
                 'Football', 'Zamboni', 'BackupDancer', 'Dancer', 'Snorkel')
        zombie_types = types.SimpleNamespace(**{name: name for name in names})
        options = types.SimpleNamespace(wontLose=True)
        zombie = types.SimpleNamespace(mPosX=0)

        def fail(zombie):
            self.assertFalse(options.wontLose)
            raise RuntimeError('native failure')

        board = types.SimpleNamespace(AddZombie=lambda *args: zombie, ZombiesWon=fail)
        app = types.SimpleNamespace(mBoard=board, KillDialog=lambda *args: None,
                                    KillSeedChooserScreen=lambda: None)
        namespace = {
            'Lawn': types.SimpleNamespace(ZombieType=zombie_types),
            'Sexy': types.SimpleNamespace(Constants=types.SimpleNamespace(BOARD_EDGE=0)),
            'GetLawnApp': lambda: app,
        }
        tree = ast.parse((ROOT / 'pgvztool/cheat_actions.py').read_text(encoding='utf-8'))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'CheatActions')
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'LoseLevel')
        exec(compile(ast.Module(body=[method], type_ignores=[]), 'lose-level', 'exec'), namespace)
        with self.assertRaisesRegex(RuntimeError, 'native failure'):
            namespace['LoseLevel'](types.SimpleNamespace(options=options))
        self.assertTrue(options.wontLose)


if __name__ == '__main__':
    unittest.main()
