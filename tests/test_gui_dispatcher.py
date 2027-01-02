"""GUI dispatcher thread-boundary and domain integration regression tests."""
import ast
import enum
import importlib.util
import json
import pathlib
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import Mock, patch


ROOT = pathlib.Path(__file__).resolve().parents[1]


class WaveArray(dict):
    def GetLength(self, dimension):
        return (100, 50)[dimension]

    def Clone(self):
        return WaveArray(self)

    @staticmethod
    def Copy(source, start, target, offset, length):
        for i in range(length):
            target[divmod(offset + i, 50)] = source[divmod(start + i, 50)]


class GuiDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.request_counter = 0
        self.main_thread = False
        self.owner_thread = threading.get_ident()
        self.board = types.SimpleNamespace(
            mSunMoney=0, mChallenge=types.SimpleNamespace(mSurvivalStage=0),
            mAccelerationNumerator=1, mAccelerationDenominator=1, mAccelerationFrameIndex=0,
        )
        self.app = types.SimpleNamespace(mPlayerInfo=types.SimpleNamespace(mCoins=0), mBoard=self.board)
        self.lawn = types.ModuleType('Lawn')
        for name, members in {
            'SeedType': {'Peashooter': 0, 'Sunflower': 1},
            'GridItemType': {'Ladder': 0, 'ScaryPot': 1},
            'GridItemState': {'ScaryPotLeaf': 0},
            'CoinType': {'Silver': 0},
            'GameScenes': {'Menu': 0, 'LevelIntro': 1, 'Playing': 2, 'ZombiesWon': 3},
            'GameMode': {'Adventure': 0, 'Intro': 1, 'Upsell': 2, 'ChallengeIce': 3,
                         'ChallengeZenGarden': 4, 'TreeOfWisdom': 5, 'ChallengeZombiquarium': 6,
                         'ChallengeLastStand': 7, 'ChallengeWallnutBowling3': 153},
            'ScaryPotType': {'None': 0, 'Sun': 1, 'Seed': 2, 'Zombie': 3},
            'BackgroundType': {'Num1Day': 0, 'Num6Boss': 5},
            'GridSquareType': {'None': 0, 'Grass': 1, 'Dirt': 2, 'Pool': 3, 'HighGround': 4, 'Shallow': 5},
            'PlantRowType': {'Dirt': 0, 'Normal': 1, 'Pool': 2, 'HighGround': 3, 'Shallow': 4},
        }.items():
            setattr(self.lawn, name, enum.Enum(name, members))
        self.lawn.ZombieType = enum.IntEnum('ZombieType', {
            'Invalid': -1, 'Normal': 0, 'Flag': 1, 'Football': 2, 'Boss': 3, 'ZombieTypesCount': 4,
        })
        self.lawn.ZombieType.__str__ = lambda member: member.name
        self.app.mGameScene = self.lawn.GameScenes.Menu
        self.lawn.MusicTune = enum.IntEnum('MusicTune', {
            'DayGrasswalk': 1, 'TitleCrazyDaveMainTheme': 7, 'ZenGardenSH': 14, 'MainMusic': 15,
        })
        self.lawn.LawnApp = self.lawn.Board = self.lawn.PlayerInfo = self.lawn.GardenType = self.lawn.GameSelector = object
        self.lawn.PottedPlant = types.SimpleNamespace(FacingDirection=object)
        test = self

        class FakePlacer:
            def __getattr__(self, name):
                def method(instance, *args):
                    test.assertTrue(test.main_thread)
                    test.assertEqual(threading.get_ident(), test.owner_thread)
                    test.calls.append((name, args))
                method.__name__ = name
                return types.MethodType(method, self)

        def get_board():
            self.assertTrue(self.main_thread)
            self.assertEqual(threading.get_ident(), self.owner_thread)
            return self.board

        def get_app():
            self.assertTrue(self.main_thread)
            self.assertEqual(threading.get_ident(), self.owner_thread)
            return self.app

        def set_speed(value):
            self.assertTrue(self.main_thread)
            self.assertEqual(threading.get_ident(), self.owner_thread)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError('speed must be a number')
            self.calls.append(('SetGlobalSpeed', (value,)))
            return True, value

        self.placer = FakePlacer()
        self.sexy = types.ModuleType('Sexy')
        self.sexy.TodLib = types.SimpleNamespace(FoleyType=types.SimpleNamespace(Drop='Drop'))
        self.sexy.KeyCode = object
        self.sexy.Debug = types.SimpleNamespace(Log=lambda *args: None)
        self.sexy.DebugType = types.SimpleNamespace(Error='error')
        self.sexy.MusicInterface = types.SimpleNamespace(USER_MUSIC_PLAYING=False)
        self.sexy.GlobalStaticVars = types.SimpleNamespace(
            gFastMo=False, gSlowMo=False, gFastSlowMoNum=0, gSlowMoCounter=0,
        )
        namespace = {
            'Lawn': self.lawn, 'Sexy': self.sexy, 'GetBoard': get_board, 'GetLawnApp': get_app,
            'LineUp': types.SimpleNamespace(from_board=lambda board: types.SimpleNamespace(to_str=lambda: 'lineup-code')),
            'SetZombies': lambda *args: self.calls.append(('CheatSetZombies', args)),
            'none_of': lambda enum_type: getattr(enum_type, 'None'),
        }
        tree = ast.parse((ROOT / 'pgvztool/cheat_actions.py').read_text(encoding='utf-8'))
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
        exec(compile(ast.Module(body=classes, type_ignores=[]), 'cheat-actions', 'exec'), namespace)
        self.options = types.SimpleNamespace(wontLose=False)
        self.operations = namespace['CheatActions'](self.options)
        tree = ast.parse((ROOT / 'pgvztool/placer.py').read_text(encoding='utf-8'))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Placer')
        vase = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'PlaceGridItem')
        exec(compile(ast.Module(body=[vase], type_ignores=[]), 'vase-placement', 'exec'), namespace)
        self.placer.PlaceGridItem = types.MethodType(namespace['PlaceGridItem'], self.placer)

        pgvz = types.ModuleType('pgvz')
        pgvz.__path__ = [str(ROOT / 'pgvz')]
        pgvz.GetLawnApp = get_app
        pgvz.SetGlobalSpeed = set_speed
        pgvz.__game_version__ = '1.3.4'
        util = types.ModuleType('pgvz.util')
        util.GetBoard = get_board
        version = types.ModuleType('pgvz.version')
        version.MOD_VERSION = 'test'
        package_name = 'test_dispatcher_pgvztool'
        package = types.ModuleType(package_name)
        package.__path__ = [str(ROOT / 'pgvztool')]
        system = types.ModuleType('System')
        system.Array = WaveArray
        system.Enum = types.SimpleNamespace(ToObject=lambda cls, index: cls(index))
        system.Object = types.SimpleNamespace(ReferenceEquals=lambda left, right: left is right)
        system.WeakReference = lambda target: types.SimpleNamespace(Target=target)
        modules = {'Lawn': self.lawn, 'pgvz': pgvz, 'pgvz.util': util, 'pgvz.version': version,
                   'Sexy': self.sexy, 'System': system, package_name: package}
        for suffix, key, value in (
            ('cheat_actions', 'cheat_actions', self.operations), ('placer', 'placer', self.placer),
        ):
            module = types.ModuleType(package_name + '.' + suffix)
            setattr(module, key, value)
            modules[module.__name__] = module
        with patch.dict(sys.modules, modules):
            from pgvz import speed
            for name in speed.__all__:
                if name != 'SetGlobalSpeed':
                    setattr(pgvz, name, getattr(speed, name))
            spec = importlib.util.spec_from_file_location(package_name + '.sync', ROOT / 'pgvztool/sync.py')
            sync = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = sync
            spec.loader.exec_module(sync)
            self.sync_module = sync
            self.registry = sync.sync_reg
            self.option_namespace = dict(namespace, Serializable=sync.Serializable)

            class State(sync.Serializable):
                def __init__(self):
                    self._value = False

                @property
                def noCooldown(self):
                    test.assertTrue(test.main_thread, 'state getter ran on the network thread')
                    test.assertEqual(threading.get_ident(), test.owner_thread)
                    return self._value

                @noCooldown.setter
                def noCooldown(self, value):
                    test.assertTrue(test.main_thread, 'state setter ran on the network thread')
                    test.assertEqual(threading.get_ident(), test.owner_thread)
                    self._value = value

            self.state = State()
            self.registry.register('cheat', self.state)
            spec = importlib.util.spec_from_file_location(package_name + '.dispatcher', ROOT / 'pgvztool/dispatcher.py')
            self.dispatcher_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.dispatcher_module)
            self.dispatcher = self.dispatcher_module.gui_dispatcher
            self.speed_control = self.dispatcher_module.speed_control
            self.registry.register('speed', self.speed_control, read_only=True)
            self.waves = self.dispatcher_module.zombie_waves
            self.registry.register('waves', self.waves, read_only=True)
        self.main_thread = True
        self.registry.connect('client-1')
        self.main_thread = False

    def submit(self, kind, client_id='client-1', request_id=None, **details):
        self.request_counter += 1
        request_id = request_id or 'request-{}'.format(self.request_counter)
        return json.loads(self.dispatcher.submit(json.dumps(dict(
            details, _clientId=client_id, id=request_id, kind=kind,
        ))))

    def dispatch(self, name, args=None, client_id='client-1', request_id=None):
        return self.submit('action', client_id, request_id, name=name, args={} if args is None else args)

    def run_tasks(self):
        self.main_thread = True
        try:
            self.dispatcher.run_pending()
        finally:
            self.main_thread = False

    def results(self, client_id='client-1'):
        results = json.loads(self.dispatcher.poll(client_id))['results']
        self.dispatcher.acknowledge(client_id, json.dumps([result['id'] for result in results]))
        return results

    def test_game_state_is_only_accessed_when_main_thread_task_runs(self):
        queued = self.dispatch('setSun', {'value': 9990})
        self.assertEqual(queued, {'action': 'queued', 'id': 'request-1'})
        self.assertEqual(self.board.mSunMoney, 0)
        self.assertEqual(self.results(), [])
        self.run_tasks()
        self.assertEqual(self.board.mSunMoney, 9990)
        self.assertTrue(self.results()[0]['ok'])

    def wave_board(self, mode='Adventure'):
        app, board, zombie = self.app, self.board, self.lawn.ZombieType
        app.mGameScene = self.lawn.GameScenes.LevelIntro
        app.mGameMode = getattr(self.lawn.GameMode, mode)
        app.mCreativeLevel = None
        for name in ('IsWhackAZombieLevel', 'IsFinalBossLevel', 'IsIZombieLevel',
                     'IsSquirrelLevel', 'IsScaryPotterLevel', 'IsCornRouletteLevel'):
            setattr(app, name, lambda: False)
        board.mLevelComplete = False
        board.mNumWaves = 100
        board.mCurrentWave = 0
        board.IsFlagWave = lambda wave: wave in (3, 7)
        board.mZombieAllowed = [True, False, True, False]
        board.mZombiesInWave = WaveArray.fromkeys(((i, j) for i in range(100) for j in range(50)), zombie.Invalid)
        board.mZombiesInWave[0, 0] = board.mZombiesInWave[0, 1] = zombie.Normal
        board.mZombiesInWave[0, 2] = zombie.Invalid
        board.mZombiesInWave[0, 3] = zombie.Football
        for slot in range(50):
            board.mZombiesInWave[99, slot] = zombie.Flag
        board.mCutScene = types.SimpleNamespace(mPlacedZombies=True)
        board.RemoveCutsceneZombies = lambda: self.calls.append('preview')

        def reroll():
            self.calls.append('pick')
            board.mZombiesInWave[0, 0] = zombie.Football
            board.mZombiesInWave[2, 0] = zombie.Normal
            board.mZombiesInWave[2, 49] = zombie.Football
            board.mZombiesInWave[3, 0] = zombie.Football
            board.mZombiesInWave[99, 49] = zombie.Normal
        board.PickZombieWaves = reroll
        self.submit('snapshot')
        self.run_tasks()
        state = self.results()[0]['value']['state']['waves']
        self.assertEqual(set(state), {'status'})
        self.assertEqual(state['status']['current'], 0)
        return {'levelId': state['status']['id']}

    def test_wave_table_includes_unused_and_forced_types_and_stops_at_invalid(self):
        args = self.wave_board()
        self.dispatch('getZombieWaves', args)
        self.run_tasks()
        table = self.results()[0]['value']['state']['waves']['table']
        self.assertEqual(table['levelId'], args['levelId'])
        self.assertEqual(table['types'], ['Normal', 'Flag', 'Football'])
        self.assertEqual(len(table['rows']), 100)
        self.assertEqual(table['flagWaves'], [i in (3, 7) for i in range(100)])
        self.assertEqual(table['rows'][0], [2, 0, 0])
        self.assertEqual(table['rows'][1], [0, 0, 0])
        self.assertEqual(table['rows'][-1], [0, 50, 0])
        self.assertEqual(self.calls, [])

    def test_bowling_boss_is_counted_once_outside_the_final_wave_array(self):
        args = self.wave_board('ChallengeWallnutBowling3')
        self.board.mNumWaves = 30
        self.board.mZombiesInWave[29, 0] = self.lawn.ZombieType.Football
        for action in ('getZombieWaves', 'refillZombieWaves'):
            self.dispatch(action, args)
            self.run_tasks()
            table = self.results()[0]['value']['state']['waves']['table']
            self.assertEqual(table['types'], ['Normal', 'Football', 'Boss'])
            self.assertEqual(table['rows'][-1], [0, 1, 1])
            self.assertEqual(sum(row[-1] for row in table['rows']), 1)
            self.assertEqual(self.board.mZombiesInWave[29, 1], self.lawn.ZombieType.Invalid)

    def test_wave_refill_keeps_pool_and_returns_new_counts_including_fixed_rows(self):
        args = self.wave_board()
        class FixedRows(dict):
            ContainsKey = dict.__contains__
        self.lawn.Creative = types.SimpleNamespace(CSMustHaveZombie=object)
        fixed = FixedRows({0: [types.SimpleNamespace(Item1=self.lawn.ZombieType.Flag)]})
        self.app.mCreativeLevel = types.SimpleNamespace(GetComponent={
            object: lambda: types.SimpleNamespace(mZombiesInRow=fixed),
        })
        self.dispatch('refillZombieWaves', args)
        self.assertEqual(self.calls, [])
        self.run_tasks()
        table = self.results()[0]['value']['state']['waves']['table']
        self.assertEqual(table['rows'][0], [1, 1, 1])
        self.assertEqual(self.calls, ['pick', 'preview'])
        self.assertFalse(self.board.mCutScene.mPlacedZombies)
        self.assertEqual(self.board.mZombieAllowed, [True, False, True, False])

    def test_wave_refill_only_replaces_waves_after_the_current_wave_at_execution(self):
        args = self.wave_board()
        original = self.board.mZombiesInWave
        before = original.copy()
        self.dispatch('refillZombieWaves', args)
        self.app.mGameScene = self.lawn.GameScenes.Playing
        self.board.mCurrentWave = 3
        self.board.mZombieCountDown = 120
        self.board.mHugeWaveCountDown = 45
        self.run_tasks()
        waves = self.results()[0]['value']['state']['waves']
        self.assertEqual(waves['status'], {'id': args['levelId'], 'current': 3})
        self.assertIs(self.board.mZombiesInWave, original)
        self.assertTrue(all(original[i, j] == before[i, j] for i in range(3) for j in range(50)))
        self.assertEqual(waves['table']['rows'][0], [2, 0, 0])
        self.assertEqual(waves['table']['rows'][2], [0, 0, 0])
        self.assertEqual(waves['table']['rows'][3], [0, 0, 1])
        self.assertEqual(waves['table']['rows'][-1], [1, 49, 0])
        self.assertEqual(self.calls, ['pick'])
        self.assertTrue(self.board.mCutScene.mPlacedZombies)
        self.assertEqual((self.board.mZombieCountDown, self.board.mHugeWaveCountDown), (120, 45))

    def test_battle_refill_before_first_spawn_and_after_last_spawn(self):
        args = self.wave_board()
        self.app.mGameScene = self.lawn.GameScenes.Playing
        self.dispatch('refillZombieWaves', args)
        self.run_tasks()
        first = self.results()[0]['value']['state']['waves']['table']
        self.assertEqual(first['rows'][0], [1, 0, 1])
        self.assertEqual(first['rows'][-1], [1, 49, 0])
        self.board.mCurrentWave = self.board.mNumWaves
        self.dispatch('refillZombieWaves', args)
        self.run_tasks()
        self.assertEqual(self.results()[0]['value']['state']['waves']['table'], first)
        self.assertEqual(self.calls, ['pick'])

    def test_failed_battle_refill_leaves_original_table_and_wave_count_intact(self):
        args = self.wave_board()
        self.app.mGameScene = self.lawn.GameScenes.Playing
        self.board.mCurrentWave = 3
        original = self.board.mZombiesInWave
        before = original.copy()

        def fail():
            self.board.mNumWaves = 10
            self.board.mZombiesInWave[0, 0] = self.lawn.ZombieType.Flag
            self.board.mZombiesInWave[3, 0] = self.lawn.ZombieType.Flag
            raise RuntimeError('generation failed')

        self.board.PickZombieWaves = fail
        self.dispatch('refillZombieWaves', args)
        self.run_tasks()
        self.assertEqual(self.results()[0]['errortype'], 'RuntimeError')
        self.assertIs(self.board.mZombiesInWave, original)
        self.assertEqual(original, before)
        self.assertEqual(self.board.mNumWaves, 100)

    def test_wave_requests_reject_stale_round_or_missing_wave_list(self):
        args = self.wave_board()
        self.dispatch('refillZombieWaves', args)
        self.board.mChallenge.mSurvivalStage += 1
        self.run_tasks()
        self.assertEqual(self.results()[0]['errortype'], 'WavesUnavailable')
        for obj, name, value in (
                (self.app, 'IsWhackAZombieLevel', lambda: True),
                (self.app, 'IsScaryPotterLevel', lambda: True),
                (self.app, 'mGameMode', self.lawn.GameMode.ChallengeIce),
                (self.app, 'mGameScene', self.lawn.GameScenes.Menu),
                (self.board, 'mNumWaves', 0), (self.app, 'mBoard', None)):
            with self.subTest(field=name), patch.object(obj, name, value):
                self.submit('snapshot')
                self.dispatch('getZombieWaves', args)
                self.dispatch('refillZombieWaves', args)
                self.run_tasks()
                snapshot, view, refill = self.results()
                self.assertIsNone(snapshot['value']['state']['waves']['status'])
                self.assertEqual(view['errortype'], 'WavesUnavailable')
                self.assertEqual(refill['errortype'], 'WavesUnavailable')
        self.assertEqual(self.calls, [])

    def terrain_board(self):
        # .NET enums stringify to their member names.
        for enum_type in (self.lawn.BackgroundType, self.lawn.GridSquareType, self.lawn.PlantRowType):
            enum_type.__str__ = lambda member: member.name
        self.board.mGameID = 42
        self.board.mBackground = self.lawn.BackgroundType.Num1Day
        self.board.mGridSquareType = {(col, row): self.lawn.GridSquareType.Grass
                                      for row in range(6) for col in range(9)}
        self.board.mPlantRow = [self.lawn.PlantRowType.Normal] * 6
        self.board.mPlants = types.SimpleNamespace(Count=0)
        self.board.mApp = types.SimpleNamespace(IsWallnutBowlingLevel=lambda: False)
        def load_background():
            self.assertTrue(self.main_thread)
            self.calls.append(('LoadBackgroundImages', self.board.mBackground))
        self.board.LoadBackgroundImages = load_background
        self.dispatch('getTerrain')
        self.run_tasks()
        return self.results()[0]['value']

    def test_terrain_is_read_then_applied_once_on_main_thread_with_correct_axes(self):
        draft = self.terrain_board()
        self.assertEqual(draft['grid'], [['Grass'] * 9 for _ in range(6)])
        draft['background'] = 'Num6Boss'
        draft['grid'][1][7] = 'None'
        draft['grid'][5][0] = 'Shallow'
        draft['rows'][4] = 'Pool'
        self.assertEqual(self.board.mBackground, self.lawn.BackgroundType.Num1Day)
        self.dispatch('applyTerrain', draft)
        self.assertEqual(self.board.mGridSquareType[7, 1], self.lawn.GridSquareType.Grass)

        self.run_tasks()
        result = self.results()[0]
        self.assertTrue(result['ok'], result)
        self.assertEqual(self.board.mGridSquareType[7, 1], getattr(self.lawn.GridSquareType, 'None'))
        self.assertEqual(self.board.mGridSquareType[0, 5], self.lawn.GridSquareType.Shallow)
        self.assertEqual(self.board.mPlantRow[4], self.lawn.PlantRowType.Pool)
        self.assertEqual(self.calls, [('LoadBackgroundImages', self.lawn.BackgroundType.Num6Boss)])
        self.assertEqual(result['value']['grid'], draft['grid'])
        self.board.mGridSquareType[7, 1] = self.lawn.GridSquareType.Grass
        self.run_tasks()
        self.assertEqual(self.board.mGridSquareType[7, 1], self.lawn.GridSquareType.Grass)

    def test_read_terrain_without_board_returns_day_with_five_grass_rows_and_one_dirt_row(self):
        self.board = None
        self.dispatch('getTerrain')
        self.run_tasks()
        result = self.results()[0]
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['value'], {
            'background': 'Num1Day',
            'grid': [['Grass'] * 9 for _ in range(5)] + [['Dirt'] * 9],
            'rows': ['Normal'] * 5 + ['Dirt'],
        })
        self.assertEqual(self.calls, [])

    def test_terrain_repositions_grounded_plants_after_writing_all_terrain(self):
        draft = self.terrain_board()
        draft['background'] = 'Num6Boss'
        draft['grid'][2][3] = 'HighGround'
        draft['rows'][2] = 'HighGround'
        plants = [types.SimpleNamespace(
            mDead=False, mPlantCol=3, mRow=2, mX=0, mY=0,
            mPlantHealth=123, mLaunchCounter=456, mState='attacking',
            mIsAsleep=asleep, NotOnGround=lambda: False,
        ) for asleep in (False, True)]
        plants.extend([
            types.SimpleNamespace(mDead=True),
            types.SimpleNamespace(mDead=False, NotOnGround=lambda: True),
            types.SimpleNamespace(mDead=False, NotOnGround=lambda: False, mPlantCol=-1, mRow=0),
        ])
        class PlantList(list):
            @property
            def Count(self):
                return len(self)
        self.board.mPlants = PlantList(plants)
        moved = []
        def move_plant(plant, col, row):
            self.assertTrue(self.main_thread)
            self.assertEqual(self.board.mBackground, self.lawn.BackgroundType.Num6Boss)
            self.assertEqual(self.board.mPlantRow[2], self.lawn.PlantRowType.HighGround)
            self.assertEqual(self.board.mGridSquareType[3, 2], self.lawn.GridSquareType.HighGround)
            self.assertEqual(self.board.mGridSquareType[8, 5], self.lawn.GridSquareType.Grass)
            self.assertEqual((col, row), (3, 2))
            # 模拟原生 MovePlant 使用新背景和地形重新计算发射坐标。
            plant.mX, plant.mY = 80 * col, 85 * row - 40
            moved.append(plant)
        self.board.mChallenge.MovePlant = move_plant
        self.dispatch('applyTerrain', draft)
        self.assertEqual(moved, [])
        self.run_tasks()
        result = self.results()[0]
        self.assertTrue(result['ok'], result)
        self.assertEqual(len(moved), 2)
        for index, plant in enumerate(plants[:2]):
            self.assertIs(moved[index], plant)
            self.assertEqual((plant.mX, plant.mY), (240, 130))
            self.assertEqual((plant.mPlantHealth, plant.mLaunchCounter, plant.mState), (123, 456, 'attacking'))
            self.assertEqual(plant.mIsAsleep, bool(index))
        self.run_tasks()
        self.assertEqual(len(moved), 2)

    def test_terrain_does_not_snap_bowling_plants_back_to_their_grid(self):
        draft = self.terrain_board()
        self.board.mApp.IsWallnutBowlingLevel = lambda: True
        class RejectPlantAccess:
            @property
            def Count(self):
                raise AssertionError('bowling plants must not be repositioned')
        self.board.mPlants = RejectPlantAccess()
        draft['grid'][0][0] = 'Pool'
        self.dispatch('applyTerrain', draft)
        self.run_tasks()
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.board.mGridSquareType[0, 0], self.lawn.GridSquareType.Pool)

    def test_terrain_validates_entire_payload_before_any_game_write(self):
        draft = self.terrain_board()
        draft['background'] = 'Num6Boss'
        for field, invalid in (
            ('grid', [['Pool'] * 9] * 5),
            ('grid', [['Pool'] * 8] * 6),
            ('grid', [['INVALID'] * 9] * 6),
            ('rows', ['Pool'] * 5),
            ('rows', ['INVALID'] * 6),
            ('background', 'INVALID'),
        ):
            with self.subTest(field=field, invalid=invalid):
                self.dispatch('applyTerrain', dict(draft, **{field: invalid}))
                self.run_tasks()
                self.assertFalse(self.results()[0]['ok'])
                self.assertEqual(self.board.mBackground, self.lawn.BackgroundType.Num1Day)
                self.assertEqual(self.calls, [])
                self.assertTrue(all(value == self.lawn.GridSquareType.Grass
                                    for value in self.board.mGridSquareType.values()))

    def test_terrain_applies_draft_to_current_board_after_level_or_stage_changes(self):
        draft = self.terrain_board()
        draft['background'] = 'Num6Boss'
        original = self.board
        for change in ('board', 'stage', 'game_id'):
            with self.subTest(change=change):
                self.board = original
                self.board.mGameID = 42
                self.board.mChallenge.mSurvivalStage = 0
                self.board.mBackground = self.lawn.BackgroundType.Num1Day
                self.calls.clear()
                payload = dict(draft)
                if change == 'board':
                    # Apply targets the Board present when the queued request executes.
                    self.board = types.SimpleNamespace(**vars(original), replacement=True)
                elif change == 'stage':
                    self.board.mChallenge.mSurvivalStage = 1
                elif change == 'game_id':
                    self.board.mGameID = 43
                self.dispatch('applyTerrain', payload)
                self.run_tasks()
                self.assertTrue(self.results()[0]['ok'])
                self.assertEqual(self.board.mBackground, self.lawn.BackgroundType.Num6Boss)
                self.assertEqual(self.calls, [('LoadBackgroundImages', self.lawn.BackgroundType.Num6Boss)])

    def test_failed_background_load_does_not_change_terrain_or_background(self):
        draft = self.terrain_board()
        draft['background'] = 'Num6Boss'
        draft['rows'][0] = 'Pool'
        draft['grid'][0][0] = 'Pool'
        self.board.LoadBackgroundImages = lambda: (_ for _ in ()).throw(RuntimeError('load failed'))
        self.dispatch('applyTerrain', draft)
        self.run_tasks()
        self.assertFalse(self.results()[0]['ok'])
        self.assertEqual(self.board.mBackground, self.lawn.BackgroundType.Num1Day)
        self.assertEqual(self.board.mPlantRow[0], self.lawn.PlantRowType.Normal)
        self.assertEqual(self.board.mGridSquareType[0, 0], self.lawn.GridSquareType.Grass)

    def test_grid_only_edit_keeps_background_resources_and_wave_state(self):
        draft = self.terrain_board()
        waves = self.board.mZombiesInWave = object()
        self.board.mCurrentWave = 7
        self.board.mZombieCountDown = 123
        draft['grid'][0][8] = 'HighGround'
        self.dispatch('applyTerrain', draft)
        self.run_tasks()
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.calls, [])
        self.assertIs(self.board.mZombiesInWave, waves)
        self.assertEqual((self.board.mCurrentWave, self.board.mZombieCountDown), (7, 123))
        self.assertEqual(self.results(), [])

    def test_calls_synchronous_api_once(self):
        self.dispatch('placeZombie', {'row': -1, 'col': 2, 'zombieType': 'Football', 'mindCtrl': True})
        self.run_tasks()
        self.assertEqual(self.calls, [('ZombieOnBoard', (-1, 2, self.lawn.ZombieType.Football, True))])
        self.assertTrue(self.results()[0]['ok'])

    def test_registered_api_methods_match_real_method_signatures(self):
        classes = {}
        for api, filename, class_name in (
            (self.operations, 'cheat_actions.py', 'CheatActions'), (self.placer, 'placer.py', 'Placer'),
        ):
            tree = ast.parse((ROOT / 'pgvztool' / filename).read_text(encoding='utf-8'))
            cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
            classes[api] = {node.name: node for node in cls.body if isinstance(node, ast.FunctionDef)}
        for name, (handler, fields) in self.dispatcher._actions.items():
            owner = getattr(handler, '__self__', None)
            if owner not in classes:
                continue
            with self.subTest(action=name):
                method = classes[owner][handler.__name__]
                maximum = len(method.args.args) - 1
                minimum = maximum - len(method.args.defaults)
                self.assertLessEqual(minimum, len(fields))
                self.assertGreaterEqual(maximum, len(fields))

    def update_hook(self):
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        hook = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'SexyAppBase__DoUpdateFrames')
        hook.decorator_list = []

        namespace = {
            'gui_dispatcher': self.dispatcher, 'Sexy': types.SimpleNamespace(SexyAppBase=object),
            'speed_control': self.speed_control, 'sync_reg': self.registry,
            'zombie_waves': self.waves,
        }
        exec(compile(ast.Module(body=[hook], type_ignores=[]), 'gui-action-hook', 'exec'), namespace)
        return namespace['SexyAppBase__DoUpdateFrames']

    def test_wave_hook_pushes_only_status_when_wave_or_scene_changes(self):
        args = self.wave_board()
        update = self.update_hook()
        self.main_thread = True
        try:
            update(lambda app: setattr(app, 'mGameScene', self.lawn.GameScenes.Playing), self.app)
            message, = self.registry.poll_updates('client-1', 0)
            expected = {'id': args['levelId'], 'current': 0}
            self.assertEqual(message['state']['waves'], {'status': expected})
            update(lambda app: None, self.app)
            self.assertEqual(self.registry.poll_updates('client-1', message['revision']), [])
            update(lambda app: setattr(app.mBoard, 'mCurrentWave', 3), self.app)
            message, = self.registry.poll_updates('client-1', message['revision'])
            self.assertEqual(message['state']['waves'], {'status': dict(expected, current=3)})
            update(lambda app: setattr(app.mBoard, 'mLevelComplete', True), self.app)
            message, = self.registry.poll_updates('client-1', message['revision'])
            self.assertEqual(message['state']['waves'], {'status': None})
        finally:
            self.main_thread = False

    def test_update_hook_handles_paused_board_before_calling_original(self):
        self.board.mManualPaused = True
        self.board.mAccelerationNumerator = 0
        self.dispatch('setSun', {'value': 456})
        update = self.update_hook()

        def original(app):
            self.assertIs(app, self.app)
            self.assertEqual(self.board.mSunMoney, 456)
            self.assertTrue(self.board.mManualPaused)
            self.assertEqual(self.board.mAccelerationNumerator, 0)
            return False

        self.main_thread = True
        try:
            self.assertIs(update(original, self.app), False)
            self.assertIs(update(original, self.app), False)
        finally:
            self.main_thread = False
        update, = json.loads(self.dispatcher.poll('client-1', revision=0))['updates']
        state = update['state']
        self.assertEqual(tuple(state['speed']), ('board',))
        self.assertEqual(state['speed']['board']['numerator'], 0)

    def test_unfocused_update_completes_connections_and_defers_other_requests(self):
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        hook = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'Main__Update')
        hook.decorator_list = []
        main_type = types.SimpleNamespace(RunWhenLocked=False)
        namespace = {'gui_dispatcher': self.dispatcher, 'Sexy': types.SimpleNamespace(Main=main_type)}
        exec(compile(ast.Module(body=[hook], type_ignores=[]), 'gui-connect-hook', 'exec'), namespace)
        main = types.SimpleNamespace(IsActive=False)
        game_time = object()

        self.dispatch('setSun', {'value': 5}, request_id='before-connect')
        self.submit('connect', client_id='new', state={'cheat': {'noCooldown': True}}, request_id='connect')
        self.dispatch('setSun', {'value': 15}, client_id='new', request_id='after-connect')

        def original(instance, frame_time):
            self.assertIs(instance, main)
            self.assertIs(frame_time, game_time)
            self.registry.require_client('new')
            self.assertEqual(self.board.mSunMoney, 0)

        self.main_thread = True
        try:
            namespace['Main__Update'](original, main, game_time)
        finally:
            self.main_thread = False

        connect, = self.results('new')
        self.assertTrue(connect['ok'])
        self.assertFalse(connect['value']['state']['cheat']['noCooldown'])
        self.assertEqual(self.results(), [])
        self.run_tasks()
        self.assertEqual(self.board.mSunMoney, 15)
        self.assertEqual([result['id'] for result in self.results()], ['before-connect'])
        self.assertEqual([result['id'] for result in self.results('new')], ['after-connect'])

    def test_only_named_enum_members_are_accepted(self):
        for value in ('NotAZombie', '__class__', 'name', 0):
            with self.subTest(value=value):
                self.dispatch('placeZombie', {'row': 0, 'col': 0, 'zombieType': value, 'mindCtrl': False})
                self.run_tasks()
                self.assertFalse(self.results()[0]['ok'])
        self.assertEqual(self.calls, [])

    def test_type_and_argument_errors_return_correlated_results(self):
        invalid = [
            ('setSun', {'value': True}), ('setSun', {'value': 2**31}),
            ('setSun', {'value': '9990'}), ('setSun', {}),
            ('setSun', {'value': 1, 'field': 'anything'}), ('__dict__', {}),
            ('removeZombies', {'enemyOnly': 'false'}),
        ]
        for name, args in invalid:
            with self.subTest(name=name, args=args):
                self.dispatch(name, args)
                self.run_tasks()
                result = self.results()[0]
                self.assertTrue(result['id'].startswith('request-'))
                self.assertFalse(result['ok'])
                self.assertTrue(result['error'])
        self.assertEqual(self.board.mSunMoney, 0)

    def test_unconnected_client_is_rejected_on_main_thread_and_gets_own_result(self):
        self.dispatch('setMoney', {'value': 77})
        self.dispatch('winLevel', client_id='another')
        self.run_tasks()
        self.assertEqual(self.calls, [])
        self.assertFalse(self.results('another')[0]['ok'])
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.app.mPlayerInfo.mCoins, 77)
        with self.assertRaises(ValueError):
            self.dispatch('winLevel', client_id=None)

    def test_rechecks_session_before_execution(self):
        self.dispatch('winLevel')
        self.main_thread = True
        self.registry.release('client-1')
        self.registry.connect('client-2')
        self.main_thread = False
        self.run_tasks()
        self.assertEqual(self.calls, [])
        self.assertFalse(self.results()[0]['ok'])
        self.assertEqual(self.results('client-2'), [])

    def test_lineup_and_speed_results_are_json_data(self):
        self.dispatch('getLineup', request_id='lineup')
        self.dispatch('setSpeed', {'value': 2}, request_id='speed')
        self.run_tasks()
        results = self.results()
        self.assertEqual(results[0]['value'], 'lineup-code')
        self.assertEqual(results[1]['value'], [True, 2])

    def test_speed_actions_return_exact_state_and_reject_unrepresentable_global_values(self):
        self.submit('snapshot')
        self.run_tasks()
        board_id = self.results()[0]['value']['state']['speed']['board']['id']
        self.dispatch('setGlobalSpeed', {'value': '1/4'})
        self.dispatch('setGlobalSpeed', {'value': '1.5'})
        self.dispatch('setBoardSpeed', {'boardId': board_id, 'value': '1.5'})
        self.dispatch('setBoardSpeed', {'boardId': board_id, 'value': '6/4'})
        self.run_tasks()
        global_result, invalid, board_decimal, board_fraction = self.results()
        self.assertEqual(global_result['value']['state']['speed']['global'], {'numerator': 1, 'denominator': 4})
        self.assertEqual((self.sexy.GlobalStaticVars.gSlowMo, self.sexy.GlobalStaticVars.gFastSlowMoNum), (True, 4))
        self.assertEqual(invalid['errortype'], 'InvalidSpeed')
        self.assertEqual(board_decimal['value']['state']['speed']['board'],
                         {'id': board_id, 'numerator': 3, 'denominator': 2})
        self.assertEqual(board_fraction['value']['state']['speed']['board'],
                         {'id': board_id, 'numerator': 6, 'denominator': 4})

    def test_quarter_speed_presets_change_only_the_target_scope(self):
        self.submit('snapshot')
        self.run_tasks()
        initial = self.results()[0]['value']['state']['speed']
        board_id = initial['board']['id']
        self.dispatch('setBoardSpeed', {'boardId': board_id, 'value': '0.25'})
        self.submit('snapshot')
        self.dispatch('setGlobalSpeed', {'value': '0.25'})
        self.submit('snapshot')
        self.run_tasks()
        _, board_only, _, both = self.results()
        quarter = {'numerator': 1, 'denominator': 4}
        self.assertEqual(board_only['value']['state']['speed'],
                         {'global': initial['global'], 'board': dict(quarter, id=board_id)})
        self.assertEqual(both['value']['state']['speed'],
                         {'global': quarter, 'board': dict(quarter, id=board_id)})

    def test_speed_snapshot_tracks_board_changes_and_rejects_state_writes(self):
        self.submit('snapshot')
        self.run_tasks()
        board_id = self.results()[0]['value']['state']['speed']['board']['id']
        self.dispatch('setBoardSpeed', {'boardId': board_id, 'value': '3'})
        self.app.mBoard = types.SimpleNamespace(mAccelerationNumerator=1, mAccelerationDenominator=1)
        self.submit('connect', client_id='other')
        self.submit('apply', client_id='other', state={'speed': {'global': 8, 'board': 9}})
        self.run_tasks()
        self.assertEqual(self.results()[0]['errortype'], 'SpeedBoardChanged')
        snapshot, ignored_apply = self.results('other')
        self.assertIsNone(ignored_apply['value'])
        new_speed = snapshot['value']['state']['speed']
        self.assertNotEqual(new_speed['board']['id'], board_id)
        self.assertEqual(new_speed['board']['numerator'], 1)
        self.assertEqual(new_speed['global'], {'numerator': 1, 'denominator': 1})

        self.app.mBoard = None
        self.submit('snapshot', client_id='other')
        self.run_tasks()
        self.assertIsNone(self.results('other')[0]['value']['state']['speed']['board'])

    def test_missing_board_returns_error_without_stopping_other_actions(self):
        self.board = None
        self.dispatch('getLineup', request_id='missing-board')
        self.dispatch('setMoney', {'value': 123}, request_id='money')
        self.run_tasks()
        results = self.results()
        self.assertFalse(results[0]['ok'])
        self.assertEqual(results[0]['errortype'], 'RuntimeError')
        self.assertTrue(results[1]['ok'])
        self.assertEqual(self.app.mPlayerInfo.mCoins, 123)

    def test_scary_pot_ui_variants_are_mapped_on_the_backend(self):
        for pot_type, count in [('None', 0), ('Sun1', 1), ('Sun2', 2), ('Sun3', 3), ('Seed', 0), ('Zombie', 0)]:
            with self.subTest(pot_type=pot_type):
                self.dispatch('placeGridItem', {
                    'row': -1, 'col': -1, 'gridItemType': 'ScaryPot', 'potType': pot_type,
                    'appearance': 'ScaryPotLeaf', 'zombieType': 'Normal', 'seedType': 'Peashooter',
                })
                self.run_tasks()
                self.assertTrue(self.results()[0]['ok'])
                method, args = self.calls[-1]
                self.assertEqual(method, 'AddScaryPotOnBoard')
                self.assertEqual(args[2], getattr(self.lawn.ScaryPotType, 'Sun' if count else pot_type))
                self.assertEqual(args[-1], count)

    def test_zombie_spawn_mode_and_enemy_only_flags_are_preserved(self):
        self.dispatch('setZombies', {'types': ['Normal', 'Football'], 'natural': True})
        self.dispatch('removeZombies', {'enemyOnly': True}, request_id='remove')
        self.run_tasks()
        self.assertEqual(self.calls, [
            ('CheatSetZombies', ([self.lawn.ZombieType.Normal, self.lawn.ZombieType.Football], True)),
            ('RemoveZombieOnBoard', (True,)),
        ])

    def test_state_read_write_and_snapshot_only_happen_on_main_thread(self):
        self.submit('apply', state={'cheat': {'noCooldown': True}}, request_id='apply')
        self.submit('snapshot', request_id='snapshot')
        self.assertFalse(self.state._value)
        self.assertEqual(self.results(), [])
        self.run_tasks()
        results = self.results()
        self.assertTrue(self.state._value)
        self.assertTrue(results[0]['ok'])
        self.assertTrue(results[1]['value']['state']['cheat']['noCooldown'])

    def test_first_pc_connect_ignores_old_settings_and_matches_mobile(self):
        registry = self.sync_module.SyncRegistry()
        registry.register('cheat', self.state)
        with patch.object(self.dispatcher_module, 'sync_reg', registry):
            self.submit('connect', client_id='pc',
                        state={'cheat': {'noCooldown': True}}, request_id='pc')
            self.assertFalse(self.state._value)
            self.run_tasks()
            self.assertFalse(self.results('pc')[0]['value']['state']['cheat']['noCooldown'])
            self.submit('connect', client_id='mobile', request_id='mobile')
            self.run_tasks()
            self.assertFalse(self.results('mobile')[0]['value']['state']['cheat']['noCooldown'])

    def prepare_settings(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.sexy.GlobalStaticVars.gSexyAppBase = types.SimpleNamespace(applicationStoragePath=folder.name)
        self.path = pathlib.Path(folder.name) / 'docs' / 'userdata' / 'pgvztool-settings.json'
        self.sexy.Debug.Log = Mock()
        self.io = types.ModuleType('System.IO')
        self.io.Directory = types.SimpleNamespace(CreateDirectory=lambda p: pathlib.Path(p).mkdir(parents=True, exist_ok=True))
        self.io.File = types.SimpleNamespace(Move=Mock(side_effect=lambda src, dst, overwrite: pathlib.Path(src).replace(dst)),
                                             Delete=lambda p: pathlib.Path(p).unlink(missing_ok=True))
        package = types.ModuleType('settings_test')
        package.__path__ = [str(ROOT / 'pgvztool')]
        with patch.dict(sys.modules, {'Sexy': self.sexy, 'System.IO': self.io, 'settings_test': package}):
            from settings_test.settings import SwitchSettings
        self.flags = self.sync_module.Serializable()
        self.flags.imitater = False
        self.flags.easyPlaceEnabled = True
        self.flags.active = True
        self.flags.seedType = 'Peashooter'
        self.state.freePlant = False
        self.registry.register('placer', self.flags)
        self.registry.release('client-1')
        self.registry.settings = SwitchSettings(self.state, self.flags)

    def test_panel_and_switches_share_one_file_and_ignore_old_page_file(self):
        self.prepare_settings()
        old = self.path.parents[2] / 'pgvztool-page.txt'
        old.write_text('lineup')
        self.run_tasks()
        self.assertEqual(self.registry.settings.panel, {})
        self.assertFalse(self.path.exists())
        self.registry.set_local_state('cheat', 'freePlant', True)
        self.registry.settings.set_panel(page='place', language='en')
        self.registry.settings.set_panel(page='tools')
        self.registry.set_local_state('placer', 'imitater', True)
        data = json.loads(self.path.read_text())
        self.assertEqual(data['panel'], {'page': 'tools', 'language': 'en'})
        self.assertTrue(data['cheat']['freePlant'])
        self.assertTrue(data['placer']['imitater'])
        self.assertEqual(old.read_text(), 'lineup')
        self.registry.settings = type(self.registry.settings)(self.state, self.flags)
        self.run_tasks()
        self.assertEqual(self.registry.settings.panel, data['panel'])

    def test_offline_switches_and_web_changes_restore_before_first_connection(self):
        self.prepare_settings()
        self.run_tasks()
        self.assertFalse(self.path.exists())
        self.registry.set_local_state('placer', 'imitater', True)
        self.assertTrue(json.loads(self.path.read_text())['placer']['imitater'])
        self.state.freePlant = True
        self.registry.push_state(cheat='freePlant')
        self.assertTrue(json.loads(self.path.read_text())['cheat']['freePlant'])
        self.submit('connect')
        self.submit('apply', state={'cheat': {'noCooldown': True}, 'placer': {'easyPlaceEnabled': False}})
        self.run_tasks()
        self.assertEqual(json.loads(self.path.read_text()), {
            'cheat': {'noCooldown': True, 'freePlant': True},
            'placer': {'imitater': True, 'easyPlaceEnabled': False},
        })
        self.registry.release('client-1')
        self.state._value = self.state.freePlant = self.flags.imitater = False
        self.flags.easyPlaceEnabled = True
        self.registry.settings = type(self.registry.settings)(self.state, self.flags)
        self.run_tasks()
        self.assertFalse(self.registry.has_active_client)
        self.assertTrue(self.state._value and self.state.freePlant and self.flags.imitater)
        self.assertFalse(self.flags.easyPlaceEnabled)
        self.state.freePlant = False
        self.submit('connect', state={'cheat': {'freePlant': True}})
        self.run_tasks()
        self.assertFalse(self.state.freePlant)

    def test_restore_only_known_switches_and_do_not_save_transient_state(self):
        self.prepare_settings()
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({
            'cheat': {'noCooldown': 'false', 'freePlant': True, 'unknown': True},
            'placer': {'imitater': 1, 'active': False, 'seedType': 'Sunflower'},
            'panel': {'page': 'unknown', 'language': 'unknown'},
            'speed': {'global': True},
        }))
        self.run_tasks()
        self.assertTrue(self.state.freePlant)
        self.assertEqual(self.registry.settings.panel, {})
        self.assertFalse(self.state._value)
        self.assertFalse(hasattr(self.state, 'unknown'))
        self.assertTrue(self.flags.active)
        self.assertFalse(self.flags.imitater)
        self.assertEqual(self.flags.seedType, 'Peashooter')
        self.registry.set_local_state('placer', 'seedType', 'Sunflower')
        self.registry.set_local_state('cheat', 'freePlant', True)
        self.io.File.Move.assert_not_called()

    def test_broken_settings_keep_defaults_and_write_failure_keeps_previous_file(self):
        self.prepare_settings()
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{')
        self.run_tasks()
        self.sexy.Debug.Log.assert_called_once()
        self.assertFalse(self.state.freePlant)
        self.registry.set_local_state('cheat', 'freePlant', True)
        before = self.path.read_bytes()
        with patch.object(self.io.File, 'Move', side_effect=OSError('read only')):
            self.submit('connect')
            self.submit('apply', state={'cheat': {'freePlant': False}})
            self.run_tasks()
            self.assertTrue(self.results()[-1]['ok'])
        self.assertFalse(self.state.freePlant)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.path.with_suffix('.json.tmp').exists())
        self.registry.set_local_state('placer', 'imitater', True)
        self.assertFalse(json.loads(self.path.read_text())['cheat']['freePlant'])

    def prepare_cheat_options(self):
        tree = ast.parse((ROOT / 'pgvztool/cheat.py').read_text(encoding='utf-8'))
        names = {'_get_easter_egg_mode', '_set_easter_egg_mode', '_apply_easter_egg_mode',
                 'RestoreNormalMowerAnimation', 'CheatOption', 'GetEasterEggModes', 'ApplyEasterEggModesToBoard'}
        nodes = [node for node in tree.body if getattr(node, 'name', None) in names or (
            isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in ('EASTER_EGG_MODES', 'cheat_option'))]
        exec(compile(ast.Module(body=nodes, type_ignores=[]), 'cheat-options', 'exec'), self.option_namespace)
        self.registry.register('cheat', self.option_namespace['cheat_option'])
        self.app.mEasyPlantingCheat = False
        self.native_cooldown = Mock()
        self.native_cooldown.GetValue.return_value = False
        self.option_namespace['_no_cooldown_planting'] = self.native_cooldown
        self.app.mMuteSoundsForCutscene = False
        self.board.mApp = self.app
        self.board.mLawnMowers = []
        self.lawn.LawnMowerType = types.SimpleNamespace(Lawn='lawn')
        self.lawn.GlobalMembersReanimIds = types.SimpleNamespace(ReanimTrackId_anim_normal='anim_normal')
        for name in ('auto_collector', 'script_inf_sun', 'script_skill_nocooling', 'script_mushroom_awake',
                     'script_auto_restock', 'script_freeze_portal'):
            self.option_namespace[name] = types.SimpleNamespace(enabled=False)

        modes = ('DaisyMode', 'DanceMode', 'PinataMode', 'MustacheMode', 'SuperMowerMode', 'FutureMode')

        def native_setter(mode):
            def set_mode(enabled):
                self.assertTrue(self.main_thread)
                self.calls.append(('Set' + mode, enabled))
                setattr(self.board, 'm' + mode, enabled)
                setattr(self.app, 'm' + mode, enabled)
                if mode == 'SuperMowerMode':
                    self.mower_animation = 'anim_tricked'
            return set_mode

        for mode in modes:
            setattr(self.app, 'm' + mode, False)
            setattr(self.board, 'm' + mode, False)
            setattr(self.board, 'Set' + mode, native_setter(mode))
        return modes

    def test_no_cooldown_refreshes_packets_and_keeps_free_plant_independent(self):
        self.prepare_cheat_options()
        self.board.mSeedBank = Mock()
        self.board.mSeedBank.RefreshAllPackets.side_effect = lambda: self.calls.append('refresh')

        def set_native(target, value):
            self.assertTrue(self.main_thread)
            self.assertIsNone(target)
            self.calls.append(value)
            self.native_cooldown.GetValue.return_value = value

        self.native_cooldown.SetValue.side_effect = set_native
        for cooldown, free in ((True, False), (True, True), (False, True), (False, False)):
            self.submit('apply', state={'cheat': {'noCooldown': cooldown, 'freePlant': free}})
            self.run_tasks()
            self.assertEqual(self.results()[0]['value']['state']['cheat'],
                             {'noCooldown': cooldown, 'freePlant': free})
            self.assertFalse(self.app.mEasyPlantingCheat)
        self.assertEqual(self.calls, ['refresh', True, 'refresh', True, False, False])

    def test_no_cooldown_without_seed_bank_and_native_readback(self):
        self.prepare_cheat_options()
        self.board.mSeedBank = None
        self.app.mEasyPlantingCheat = True
        self.submit('apply', state={'cheat': {'noCooldown': True}})
        self.run_tasks()
        self.native_cooldown.SetValue.assert_called_once_with(None, True)
        self.assertFalse(self.results()[0]['value']['state']['cheat']['noCooldown'])
        self.board = self.app.mBoard = None
        self.native_cooldown.GetValue.return_value = True
        self.submit('apply', state={'cheat': {'noCooldown': True}})
        self.run_tasks()
        self.assertTrue(self.results()[0]['value']['state']['cheat']['noCooldown'])
        self.assertTrue(self.app.mEasyPlantingCheat)

    def test_easter_egg_options_read_native_modes_and_restore_mower_animation(self):
        modes = self.prepare_cheat_options()
        keys = self.option_namespace['EASTER_EGG_MODES']
        self.app.mBoard = None
        self.submit('apply', state={'cheat': {'danceMode': True}})
        self.submit('snapshot')
        self.run_tasks()
        applied, snapshot = [result['value'] for result in self.results()]
        self.assertEqual(applied['state'], {'cheat': {'danceMode': True}})
        self.assertLess(applied['revision'], snapshot['revision'])
        self.assertEqual(self.calls, [])

        self.app.mBoard = self.board
        self.submit('apply', state={'cheat': dict.fromkeys(keys, True)})
        self.submit('snapshot')
        self.run_tasks()
        self.assertEqual(self.calls, [('Set' + mode, True) for mode in modes])
        snapshot = self.results()[1]['value']['state']['cheat']
        self.assertTrue(all(snapshot[key] for key in keys))

        self.board.mLawnMowers = [types.SimpleNamespace(mDead=False, mMowerType='lawn', mReanimID=1)]

        def set_frames(layer):
            self.calls.append((1, layer))
            self.mower_animation = layer

        self.app.ReanimationTryToGet = lambda anim_id: types.SimpleNamespace(SetFramesForLayer=set_frames,
            IsAnimPlaying=lambda layer: self.mower_animation == layer)
        self.submit('apply', state={'cheat': {'superMowerMode': False}})
        self.submit('apply', state={'cheat': {'superMowerMode': False}})
        self.run_tasks()
        self.assertTrue(all(result['ok'] for result in self.results()))
        self.assertEqual(self.calls[len(modes):], [('SetSuperMowerMode', False), (1, 'anim_normal')])

    def test_easter_egg_hooks_preserve_option_state_on_load_and_push_keyboard_changes(self):
        self.prepare_cheat_options()
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        names = {'_sync_easter_eggs_after_key', 'Board__DoTypingCheck', 'GameSelector__KeyDown', 'Board__LoadGame'}
        nodes = [node for node in tree.body if getattr(node, 'name', None) in names]
        for node in nodes:
            node.decorator_list = []
        hooks = dict(self.option_namespace, sync_reg=self.registry)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), 'easter-egg-hooks', 'exec'), hooks)
        self.main_thread = True
        options = hooks['cheat_option']
        self.app.mDanceMode = True

        def read_old_save(board, path):
            board.mDanceMode = False
            board.mFutureMode = True
            return True

        self.assertTrue(hooks['Board__LoadGame'](read_old_save, self.board, 'old.dat'))
        self.assertTrue(self.board.mDanceMode)
        self.assertFalse(self.board.mFutureMode)
        self.assertTrue(options.danceMode)
        self.assertFalse(options.futureMode)
        self.assertFalse(self.app.mMuteSoundsForCutscene)
        self.assertEqual(self.calls, [('SetDanceMode', True), ('SetFutureMode', False)])
        self.board.mDanceMode = False
        self.assertFalse(hooks['Board__LoadGame'](lambda board, path: False, self.board, 'bad.dat'))
        self.assertFalse(self.board.mDanceMode)

        hooks['Board__DoTypingCheck'](lambda board, key: None, self.board, 'X')
        hooks['Board__DoTypingCheck'](lambda board, key: board.SetFutureMode(True), self.board, 'E')
        hooks['GameSelector__KeyDown'](lambda selector, key: setattr(self.app, 'mDaisyMode', True), object(), 'S')
        first, second = self.registry.poll_updates('client-1', 0)
        self.assertEqual(second['action'], 'sync')
        self.assertLess(first['revision'], second['revision'])
        self.assertTrue(options.futureMode and options.daisyMode)
        self.assertEqual(first['state'], {'cheat': {'futureMode': True}})
        self.assertEqual(second['state'], {'cheat': {'daisyMode': True}})

    def test_konami_action_plays_native_sound_without_a_board(self):
        self.app.mBoard = None
        self.app.PlayFoley = self.calls.append
        self.dispatch('playKonamiSound')
        self.assertEqual(self.calls, [])
        self.run_tasks()
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.calls, ['Drop'])

    def test_background_music_uses_loaded_native_tracks_with_or_without_a_board(self):
        tunes = self.lawn.MusicTune
        self.lawn.Music = types.SimpleNamespace(MusicIsInMo3=lambda tune: tune == tunes.DayGrasswalk)
        loaded = {int(tunes.TitleCrazyDaveMainTheme), int(tunes.MainMusic)}

        def record(*args):
            self.assertTrue(self.main_thread)
            self.calls.append(args)

        self.app.mLoadingThreadCompleted = True
        self.app.mMusic = music = types.SimpleNamespace(
            mMusicDisabled=False, mPaused=False,
            mMusicInterface=types.SimpleNamespace(HasMusic=lambda song: song in loaded),
            StopAllMusic=lambda: record('stop'), PlayMusic=lambda *args: record('play', *args),
            GameMusicPause=lambda value: record('pause', value),
        )
        self.app.mBoard = None
        self.dispatch('playBackgroundMusic', {'tune': 'TitleCrazyDaveMainTheme'})
        self.assertEqual(self.calls, [])
        self.run_tasks()
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.calls, [('stop',), ('play', tunes.TitleCrazyDaveMainTheme, -1, -1)])

        self.calls.clear()
        self.app.mBoard = self.board
        music.mPaused = True
        self.dispatch('playBackgroundMusic', {'tune': 'DayGrasswalk'})
        self.run_tasks()
        self.assertTrue(self.results()[0]['ok'])
        self.assertEqual(self.calls, [('stop',), ('play', tunes.DayGrasswalk, -1, -1), ('pause', True)])

        self.calls.clear()
        self.dispatch('playBackgroundMusic', {'tune': 'ZenGardenSH'})
        self.dispatch('playBackgroundMusic', {'tune': 'MainMusic'})
        self.run_tasks()
        self.assertEqual([result['errortype'] for result in self.results()], ['MusicUnavailable', 'ValueError'])
        self.assertEqual(self.calls, [])

    def test_later_connect_reads_state_without_applying_its_saved_settings(self):
        self.submit('connect', client_id='other', state={'cheat': {'noCooldown': True}})
        self.run_tasks()
        result = self.results('other')[0]
        self.assertTrue(result['ok'])
        self.assertEqual(result['value']['action'], 'sync')
        self.assertFalse(self.state._value)

    def test_release_is_a_main_thread_control_request_and_cancels_later_work(self):
        self.dispatch('setMoney', {'value': 3})
        self.run_tasks()
        self.submit('release', request_id='release')
        self.dispatch('placeMower', request_id='after-release')
        self.registry.require_client('client-1')
        self.run_tasks()
        self.assertFalse(self.registry.has_active_client)
        self.assertEqual(self.results(), [])
        self.assertEqual(self.calls, [])

    def test_connected_pages_execute_in_order_and_poll_their_own_results(self):
        self.submit('connect', client_id='new')
        self.dispatch('setSun', {'value': 5}, request_id='same')
        self.dispatch('setSun', {'value': 15}, client_id='new', request_id='same')
        self.run_tasks()
        self.assertEqual(self.board.mSunMoney, 15)
        self.assertEqual([result['id'] for result in self.results()], ['same'])
        connect, action = self.results('new')
        self.assertEqual(connect['value']['action'], 'sync')
        self.assertTrue(action['ok'])
        self.assertEqual(action['id'], 'same')

    def test_pages_receive_shared_state_and_closing_one_leaves_the_other_active(self):
        self.submit('connect', client_id='new')
        self.submit('apply', state={'cheat': {'noCooldown': True}})
        self.run_tasks()
        origin_result, = self.results()
        update = origin_result['value']
        origin_updates = json.loads(self.dispatcher.poll('client-1', revision=0))['updates']
        other_updates = json.loads(self.dispatcher.poll('new', revision=0))['updates']
        self.assertEqual(origin_updates, other_updates)
        self.assertEqual(other_updates[0]['revision'], update['revision'])
        self.assertEqual(other_updates[0]['state'], update['state'])

        close = json.dumps({'_clientId': 'client-1', 'kind': 'release', 'id': 'release'})
        self.dispatcher.submit(close, close_on_release=True)
        self.submit('apply', client_id='new', state={'cheat': {'noCooldown': False}})
        self.run_tasks()
        self.assertFalse(self.state._value)
        self.assertEqual(json.loads(self.dispatcher.poll('client-1', revision=0))['updates'], [])
        newer, = json.loads(self.dispatcher.poll('new', revision=update['revision']))['updates']
        self.assertEqual(newer['state'], {'cheat': {'noCooldown': False}})

    def test_http_page_release_cancels_old_actions_and_rejects_late_submissions(self):
        self.dispatch('placeMower', request_id='pending')
        close = json.dumps({'_clientId': 'client-1', 'kind': 'release', 'id': 'release'})
        self.dispatcher.submit(close, close_on_release=True)
        self.dispatcher.submit(close, close_on_release=True)
        late_connect = json.dumps({'_clientId': 'client-1', 'kind': 'connect', 'id': 'late'})
        with self.assertRaisesRegex(ValueError, 'page has closed'):
            self.dispatcher.submit(late_connect, close_on_release=True)
        self.registry.require_client('client-1')
        self.run_tasks()
        self.assertFalse(self.registry.has_active_client)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results(), [])

    def test_business_execution_does_not_hold_the_queue_lock(self):
        def probe():
            self.assertFalse(self.dispatcher._lock.locked())
            thread = threading.Thread(target=lambda: self.submit('snapshot', request_id='worker'))
            thread.start()
            thread.join(timeout=1)
            self.assertFalse(thread.is_alive())
        self.dispatcher._actions['probe'] = (probe, ())
        self.dispatch('probe')
        self.run_tasks()
        self.assertEqual([item['id'] for item in self.results()], ['request-1'])
        self.run_tasks()
        self.assertEqual([item['id'] for item in self.results()], ['worker'])


    def test_failed_new_connection_leaves_existing_page_connected(self):
        with patch.object(self.registry, 'serialize', side_effect=RuntimeError('state unavailable')):
            self.submit('connect', client_id='new')
            self.run_tasks()
        self.assertFalse(self.results('new')[0]['ok'])
        self.registry.require_client('client-1')
        self.assertTrue(self.registry.has_active_client)

    def test_option_class_only_contains_initialization_and_properties(self):
        tree = ast.parse((ROOT / 'pgvztool/cheat.py').read_text(encoding='utf-8'))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'CheatOption')
        for method in cls.body:
            if isinstance(method, ast.FunctionDef) and method.name != '__init__':
                self.assertTrue(method.decorator_list, method.name)
                self.assertTrue(all((isinstance(d, ast.Name) and d.id == 'property')
                                    or (isinstance(d, ast.Attribute) and d.attr == 'setter')
                                    for d in method.decorator_list), method.name)

    def test_duplicate_request_executes_once_and_replays_cached_result(self):
        for _ in range(2):
            self.dispatch('placeMower', request_id='same')
        self.run_tasks()
        self.assertEqual(len(self.calls), 1)
        first = self.results()
        self.dispatch('placeMower', request_id='same')
        self.run_tasks()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.results(), first)
        with self.assertRaises(ValueError):
            self.dispatch('startMower', request_id='same')

    def test_poll_repeats_results_until_client_acknowledges(self):
        self.dispatch('placeMower')
        self.run_tasks()
        first = json.loads(self.dispatcher.poll('client-1'))
        self.assertEqual(json.loads(self.dispatcher.poll('client-1')), first)
        self.dispatcher.acknowledge('other', json.dumps([first['results'][0]['id']]))
        self.assertEqual(json.loads(self.dispatcher.poll('client-1')), first)
        self.results()
        self.assertEqual(json.loads(self.dispatcher.poll('client-1'))['results'], [])

    def test_pending_request_survives_long_background_pause(self):
        with patch.object(self.dispatcher_module.time, 'monotonic', return_value=100):
            self.dispatch('placeMower')
        with patch.object(self.dispatcher_module.time, 'monotonic', return_value=10000):
            self.run_tasks()
            result = self.results()[0]
        self.assertTrue(result['ok'])
        self.assertEqual(len(self.calls), 1)

    def test_only_acknowledged_results_expire_and_background_page_can_collect_later(self):
        with patch.object(self.dispatcher_module.time, 'monotonic', return_value=100):
            self.dispatch('placeMower', request_id='acknowledged')
            self.run_tasks()
            self.results()
            self.dispatch('startMower', request_id='orphan')
            self.run_tasks()
        with patch.object(self.dispatcher_module.time, 'monotonic', return_value=161):
            self.run_tasks()
        self.assertEqual(list(self.dispatcher._records), [('client-1', 'orphan')])
        with patch.object(self.dispatcher_module.time, 'monotonic', return_value=10000):
            self.assertEqual(self.results()[0]['id'], 'orphan')
            self.run_tasks()
        self.assertEqual(self.dispatcher._records, {})
        self.assertEqual(self.dispatcher._pending, [])

    def test_cancelled_pending_request_cannot_run_or_affect_other_clients(self):
        self.dispatch('placeMower', request_id='cancel-me')
        self.dispatcher.cancel('other', '["cancel-me"]')
        self.assertEqual(self.dispatcher._records[('client-1', 'cancel-me')]['status'], 'pending')
        self.dispatcher.cancel('client-1', '["cancel-me"]')
        self.run_tasks()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results(), [])
        # 即使取消响应丢失后重复提交，也只取回取消结果。
        self.dispatch('placeMower', request_id='cancel-me')
        self.run_tasks()
        self.assertEqual(self.results()[0]['errortype'], 'RequestCancelled')
        self.assertEqual(self.calls, [])

    def test_cancelling_running_request_discards_reply_without_interrupting_game_code(self):
        def operation():
            thread = threading.Thread(target=lambda: self.dispatcher.cancel('client-1', '["running"]'))
            thread.start()
            thread.join(timeout=1)
            self.assertFalse(thread.is_alive())
            self.calls.append(('completed', ()))
        self.dispatcher._actions['operation'] = (operation, ())
        self.dispatch('operation', request_id='running')
        self.run_tasks()
        self.assertEqual(self.calls, [('completed', ())])
        self.assertEqual(self.results(), [])
        self.assertEqual(self.dispatcher._records[('client-1', 'running')]['status'], 'done')


if __name__ == '__main__':
    unittest.main()
