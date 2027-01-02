"""主线程上的出怪列表和关卡状态。只有网页请求列表时才遍历各波。"""
import Lawn
import System
from pgvz import GetLawnApp


class WavesUnavailable(RuntimeError):
    pass


def is_bowling_intro(board):
    state = Lawn.ChallengeState
    return board.mChallenge.mChallengeState in (state.BowlingBossFadeOut, state.BowlingBossEnter, state.BowlingBossReady)


def end_bowling_intro(board):
    # 直接结算关卡时先退出入场，避免 Board.Update 继续读取已释放的动画。
    if not is_bowling_intro(board):
        return
    challenge = board.mChallenge
    if challenge.mReanimChallenge is not None:
        challenge.mReanimChallenge.ReanimationDie()
        challenge.mReanimChallenge = None
    challenge.mChallengeState = Lawn.ChallengeState.Normal
    challenge.mChallengeStateCounter = 0


def _uses_wave_list(app, board):
    if (board is None or app.mGameScene not in (Lawn.GameScenes.LevelIntro, Lawn.GameScenes.Playing)
            or board.mLevelComplete or not 0 < board.mNumWaves <= board.mZombiesInWave.GetLength(0)):
        return False
    # Challenge.UpdateZombieSpawning 在「打僵尸」中会直接推进游戏，不能用它做查询。
    mode = Lawn.GameMode
    return not (
        app.mGameMode in (mode.Intro, mode.Upsell, mode.ChallengeIce, mode.ChallengeZenGarden,
                          mode.TreeOfWisdom, mode.ChallengeZombiquarium)
        or app.IsWhackAZombieLevel() or app.IsFinalBossLevel() or app.IsIZombieLevel()
        or app.IsSquirrelLevel() or app.IsScaryPotterLevel() or app.IsCornRouletteLevel()
    )


def _wave_table(app, board):
    types = {i for i in range(int(Lawn.ZombieType.ZombieTypesCount)) if board.mZombieAllowed[i]}
    waves = board.mZombiesInWave
    slots = waves.GetLength(1)
    creative = app.mCreativeLevel
    fixed = creative.GetComponent[Lawn.Creative.CSMustHaveZombie]() if creative is not None else None
    rows = []
    for wave in range(board.mNumWaves):
        counts = {}
        for slot in range(slots):
            zombie = waves[wave, slot]
            if zombie == Lawn.ZombieType.Invalid:
                break
            index = int(zombie)
            counts[index] = counts.get(index, 0) + 1
        # 指定行的必出僵尸由 SpawnZombieWave 额外添加，普通必出僵尸已在数组里。
        if fixed is not None and fixed.mZombiesInRow.ContainsKey(wave):
            for entry in fixed.mZombiesInRow[wave]:
                index = int(entry.Item1)
                counts[index] = counts.get(index, 0) + 1
        # 末波前由 PlayBossEnter 单独生成，原生出怪数组里没有这只僵王。
        if wave == board.mNumWaves - 1 and app.mGameMode == Lawn.GameMode.ChallengeWallnutBowling3:
            boss = int(Lawn.ZombieType.Boss)
            counts[boss] = counts.get(boss, 0) + 1
        types.update(counts)
        rows.append(counts)
    columns = sorted(types)
    return {
        'types': [str(System.Enum.ToObject(Lawn.ZombieType, i)) for i in columns],
        'rows': [[counts.get(i, 0) for i in columns] for counts in rows],
        'flagWaves': [board.IsFlagWave(wave) for wave in range(board.mNumWaves)],
    }


class ZombieWaves:
    def __init__(self):
        self._board_ref = None
        self._round = None
        self._id = 0
        self._last_status = None

    def _status(self, app):
        board = app.mBoard
        if not _uses_wave_list(app, board):
            self._board_ref = None
            return None
        # 生存换轮会复用 Board。排队期间换关或换轮后，旧请求不能操作新列表。
        current_round = (app.mGameMode, board.mChallenge.mSurvivalStage)
        if (self._board_ref is None or not System.Object.ReferenceEquals(self._board_ref.Target, board)
                or current_round != self._round):
            self._id += 1
            self._board_ref = System.WeakReference(board)
            self._round = current_round
        return {'id': self._id, 'current': board.mCurrentWave}

    def changed(self):
        status = self._status(GetLawnApp())
        if status == self._last_status:
            return False
        self._last_status = status
        return True

    def to_dict(self, fields=None):
        app = GetLawnApp()
        status = self._status(app)
        state = {'status': status}
        if fields and 'table' in fields and status is not None:
            state['table'] = _wave_table(app, app.mBoard)
            state['table']['levelId'] = status['id']
        return state

    def require_level(self, level_id):
        app = GetLawnApp()
        status = self._status(app)
        if status is None or status['id'] != level_id:
            raise WavesUnavailable('no matching level with zombie waves')
        return app

    def refill(self, level_id):
        app = self.require_level(level_id)
        board = app.mBoard
        if app.mGameScene == Lawn.GameScenes.LevelIntro:
            board.PickZombieWaves()
            board.RemoveCutsceneZombies()
            board.mCutScene.mPlacedZombies = False
            return

        # mCurrentWave 是已刷出的波数，也是下一波的零基行号。
        start = board.mCurrentWave
        total = board.mNumWaves
        if start >= total:
            return

        # 原生方法从第 0 行开始填表。先在副本上生成，成功后只写回未刷出的整行。
        waves = board.mZombiesInWave
        draft = waves.Clone()
        board.mZombiesInWave = draft
        try:
            board.PickZombieWaves()
        finally:
            board.mZombiesInWave = waves
            board.mNumWaves = total
        slots = waves.GetLength(1)
        offset = start * slots
        System.Array.Copy(draft, offset, waves, offset, (total - start) * slots)


zombie_waves = ZombieWaves()
