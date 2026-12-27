"""
持续作弊选项、天气状态及其逐帧脚本
"""
import Lawn
import Lawn.Creative
import Sexy
import clr
from pgvz import *
from .sync import Serializable

# 原版无冷却由 internal 的 ZBCheatDialog 管理，独立于免扣阳光的调试开关。
_no_cooldown_planting = clr.GetClrType(Lawn.LawnApp).Assembly.GetType(
    'Lawn.ZBCheatDialog', True
).GetProperty('EnableNoCoolDownPlanting')

# 天气控制
class WeatherControl(Serializable):
    def __init__(self) -> None:
        self.enabled = False
        self.rain = False
        self.storm = False

weather = WeatherControl()


EASTER_EGG_MODES = {
    'daisyMode': ('mDaisyMode', 'SetDaisyMode'),
    'danceMode': ('mDanceMode', 'SetDanceMode'),
    'pinataMode': ('mPinataMode', 'SetPinataMode'),
    'mustacheMode': ('mMustacheMode', 'SetMustacheMode'),
    'superMowerMode': ('mSuperMowerMode', 'SetSuperMowerMode'),
    'futureMode': ('mFutureMode', 'SetFutureMode'),
}


def _get_easter_egg_mode(key):
    field, _ = EASTER_EGG_MODES[key]
    return getattr(GetLawnApp(), field)


def _set_easter_egg_mode(key, enabled):
    if not isinstance(enabled, bool):
        raise TypeError('expected an Easter egg mode boolean')
    field, _ = EASTER_EGG_MODES[key]
    app = GetLawnApp()
    if app.mBoard is not None:
        _apply_easter_egg_mode(app.mBoard, key, enabled)
    setattr(app, field, enabled)


def _apply_easter_egg_mode(board, key, enabled):
    field, setter = EASTER_EGG_MODES[key]
    if getattr(board, field) != enabled:
        getattr(board, setter)(enabled)
    if key == 'superMowerMode' and not enabled:
        RestoreNormalMowerAnimation(board)


def RestoreNormalMowerAnimation(board):
    # 原生 EnableSuperMower(false) 仍使用改装动画。
    normal = Lawn.GlobalMembersReanimIds.ReanimTrackId_anim_normal
    for mower in board.mLawnMowers:
        if not mower.mDead and mower.mMowerType == Lawn.LawnMowerType.Lawn:
            reanimation = board.mApp.ReanimationTryToGet(mower.mReanimID)
            if reanimation is not None and not reanimation.IsAnimPlaying(normal):
                reanimation.SetFramesForLayer(normal)


# 持续作弊选项；一次性操作见 cheat_actions.py。
class CheatOption(Serializable):
    def __init__(self) -> None:
        self.wontLose = False
        self.freePlant = False
        self._noSunLimit = False
        self._unlockBannedSeeds = False
        self.unlockRake = False
        self.plantAnyWhere = False
        self.plantNoDie = False
        self.zombieNoDie = False
        self.cobNoCooling = False
        self.potatoNoCooling = False
        self.disableTalisman = False
        self.disableNinja = False
        self.jackInTheBoxNoExplode = False
        self.jalapenoHeadNoExplode = False
        self.blowAwayPropeller = False
        self.blowAwayThrownImp = False
        self.visibleGhoul = False
        self.diamondZenTools = False
        self.noFog = False
        self.transScaryPot = False
        self.scaryPotterNoDelay = False
        self.zombiquariumNoBrainLimit = False
        self.conveyorNoCooling = False
        self.featureThreePeater = False
        self.butterPult = False
        self.cobPult = False
        self.doubleGatlingpea = False
        self.fullAreaGloomshroom = False
        self.fullAreaUmbrella = False
        self.planternAlwaysTransform = False
        self.marigoldAlwaysThreeDiamonds = False
        self.disableTachieCensor = True
        self.hypnoCattailAlwaysHypnotize = False
        self.allZombiesHypnotizable = False
        self.enableGlove = False
        self.zombieStop = False
        self.chomperNoCooling = False
        self.noCover = False
        self.stopSpawning = False
        self.drawPlantHp = False
        self.drawPlantCooldown = False
        self.drawSunProductionCooldown = False
        self.drawZombieHp = False
        self.verticalZombieHp = True
        self.selectZombieHp = False
        self.shovelNoReset = False
        self.showShovel = False
        self._runBackground = False
        self.skipLevelIntro = False
        self.gloveNoCooling = False
        self.enableTrashcan = False
        self.showWaveInfo = False
        self.showSeedPacketNumbers = False
        self.showCraterCooldown = False
        self.drawSquirrel = False
        self.tasEnabled = False

    @property
    def noSunLimit(self):
        return self._noSunLimit

    @noSunLimit.setter
    def noSunLimit(self, value):
        self._noSunLimit = value
        if not value:
            board = GetBoard()
            if board is not None and board.mSunMoney > 9990:
                board.mSunMoney = 9990

    # ===== 脚本单例状态（通过 property 暴露给 sync） =====

    @property
    def autoCollect(self):
        return auto_collector.enabled
    @autoCollect.setter
    def autoCollect(self, value):
        auto_collector.On() if value else auto_collector.Off()

    @property
    def runBackground(self):
        return self._runBackground
    @runBackground.setter
    def runBackground(self, value):
        Sexy.Main.RunWhenLocked = value
        self._runBackground = value

    @property
    def unlockBannedSeeds(self):
        return self._unlockBannedSeeds
    @unlockBannedSeeds.setter
    def unlockBannedSeeds(self, value):
        self._unlockBannedSeeds = value
        script_unlock_crazydaveseed.On() if value else script_unlock_crazydaveseed.Off()

    @property
    def infSun(self):
        return script_inf_sun.enabled
    @infSun.setter
    def infSun(self, value):
        script_inf_sun.On() if value else script_inf_sun.Off()

    @property
    def skillNoCooling(self):
        return script_skill_nocooling.enabled
    @skillNoCooling.setter
    def skillNoCooling(self, value):
        script_skill_nocooling.On() if value else script_skill_nocooling.Off()

    @property
    def mushroomAwake(self):
        return script_mushroom_awake.enabled
    @mushroomAwake.setter
    def mushroomAwake(self, value):
        script_mushroom_awake.On() if value else script_mushroom_awake.Off()

    @property
    def autoRestock(self):
        return script_auto_restock.enabled
    @autoRestock.setter
    def autoRestock(self, value):
        script_auto_restock.On() if value else script_auto_restock.Off()

    @property
    def freezePortal(self):
        return script_freeze_portal.enabled

    @freezePortal.setter
    def freezePortal(self, value):
        script_freeze_portal.On() if value else script_freeze_portal.Off()

    @property
    def noCooldown(self):
        return _no_cooldown_planting.GetValue(None)

    @noCooldown.setter
    def noCooldown(self, value):
        if not isinstance(value, bool):
            raise TypeError('expected a noCooldown boolean')
        # 与 ZBCheatDialog.CheckboxChecked(1) 一致，先刷新现有卡片，再切换原生钩子。
        if value:
            board = GetBoard()
            if board is not None and board.mSeedBank is not None:
                board.mSeedBank.RefreshAllPackets()
        _no_cooldown_planting.SetValue(None, value)

    @property
    def daisyMode(self):
        return _get_easter_egg_mode('daisyMode')

    @daisyMode.setter
    def daisyMode(self, value):
        _set_easter_egg_mode('daisyMode', value)

    @property
    def danceMode(self):
        return _get_easter_egg_mode('danceMode')

    @danceMode.setter
    def danceMode(self, value):
        _set_easter_egg_mode('danceMode', value)

    @property
    def pinataMode(self):
        return _get_easter_egg_mode('pinataMode')

    @pinataMode.setter
    def pinataMode(self, value):
        _set_easter_egg_mode('pinataMode', value)

    @property
    def mustacheMode(self):
        return _get_easter_egg_mode('mustacheMode')

    @mustacheMode.setter
    def mustacheMode(self, value):
        _set_easter_egg_mode('mustacheMode', value)

    @property
    def superMowerMode(self):
        return _get_easter_egg_mode('superMowerMode')

    @superMowerMode.setter
    def superMowerMode(self, value):
        _set_easter_egg_mode('superMowerMode', value)

    @property
    def futureMode(self):
        return _get_easter_egg_mode('futureMode')

    @futureMode.setter
    def futureMode(self, value):
        _set_easter_egg_mode('futureMode', value)

cheat_option = CheatOption()


def GetEasterEggModes():
    return {key: getattr(cheat_option, key) for key in EASTER_EGG_MODES}


def ApplyEasterEggModesToBoard(board):
    modes = GetEasterEggModes()
    app = board.mApp
    was_muted = app.mMuteSoundsForCutscene
    app.mMuteSoundsForCutscene = True
    try:
        for key, enabled in modes.items():
            _apply_easter_egg_mode(board, key, enabled)
    finally:
        app.mMuteSoundsForCutscene = was_muted


# 跳过关卡入场动画。脚本始终运行并记录场景边沿，以支持修改器晚连接、
# 开关动态启用和同一 Board 的生存模式换轮。
_skip_level_intro_state = {
    'board': None,
    'scene': None,
    'enabled': False,
}

def ScriptSkipLevelIntro():
    lawnapp = GetLawnApp()
    board = lawnapp.mBoard
    scene = lawnapp.mGameScene
    enabled = cheat_option.skipLevelIntro
    is_level_intro = board is not None and scene == Lawn.GameScenes.LevelIntro
    entering_intro = is_level_intro and (
        _skip_level_intro_state['board'] is not board
        or _skip_level_intro_state['scene'] != Lawn.GameScenes.LevelIntro
    )
    enabled_during_intro = is_level_intro and enabled and not _skip_level_intro_state['enabled']

    # 先记录状态；CancelIntro 可能弹出 Rose 模态对话框并暂停 Board。
    _skip_level_intro_state['board'] = board
    _skip_level_intro_state['scene'] = scene
    _skip_level_intro_state['enabled'] = enabled

    if not enabled or not (entering_intro or enabled_during_intro):
        return
    if lawnapp.mGameMode in (Lawn.GameMode.Upsell, Lawn.GameMode.Intro):
        return
    cutscene = board.mCutScene
    if cutscene is None or cutscene.mSeedChoosing:
        return
    # 游戏原生会自动取消没有戴夫对话的非滚屏入场，不要重复调用。
    if cutscene.IsNonScrollingCutscene() and cutscene.mCrazyDaveTime == 0:
        return
    cutscene.CancelIntro()

script_manager.Register(ScriptSkipLevelIntro, runmode=ScriptRunMode.GLOBAL)

# 解锁戴夫卡片
def ScriptUnlockCrazyDaveSeed():
    lawnApp = GetLawnApp()
    seedChooser = lawnApp.mSeedChooserScreen
    if seedChooser is None:
        return
    for i in range(65):
        chosenSeed = seedChooser.mChosenSeeds[i]
        if chosenSeed is not None:
            chosenSeed.mCrazyDavePicked = False
script_unlock_crazydaveseed = script_manager.Register(ScriptUnlockCrazyDaveSeed, runmode=ScriptRunMode.FOREVER)
script_unlock_crazydaveseed.Off()

# 无限阳光
def ScriptInfSun():
    GetBoard().mSunMoney = 9990
script_inf_sun = script_manager.Register(ScriptInfSun, runmode=ScriptRunMode.FOREVER)
script_inf_sun.Off()

# 更好的自动收集，包括盆栽。PGvZ-TAS自带，只需引入pgvz模块。关闭只需把下面一句取消注释。
# auto_collector.Off()

# 技能无冷却
def ScriptSkillNoCooling():
    GetBoard().mAgavePowerfulCountdown = 0
    GetBoard().mEndoflamePowerfulCountdown = 0
script_skill_nocooling = script_manager.Register(ScriptSkillNoCooling, runmode=ScriptRunMode.FOREVER)
script_skill_nocooling.Off()

# 蘑菇清醒
def ScriptMushroomAwake():
    for plant in IterAlivePlants():
        plant.SetSleeping(False)
script_mushroom_awake = script_manager.Register(ScriptMushroomAwake, runmode=ScriptRunMode.FOREVER)
script_mushroom_awake.Off()

# 花园自动补货
def ScriptAutoRestock():
    player_info = GetLawnApp().mPlayerInfo
    for item, bulk_item in (
        (Lawn.StoreItem.STORE_ITEM_FERTILIZER, Lawn.StoreItem.STORE_ITEM_FERTILIZER_100),
        (Lawn.StoreItem.STORE_ITEM_BUG_SPRAY, Lawn.StoreItem.STORE_ITEM_BUG_SPRAY_100),
    ):
        index = int(item)
        if not 1000 <= player_info.mPurchases[index] <= 1015:
            continue

        bulk_price = Lawn.StoreScreen.GetItemCost(bulk_item)
        if player_info.mCoins >= bulk_price:
            player_info.mPurchases[index] += 100
            player_info.mCoins -= bulk_price
            continue

        price = Lawn.StoreScreen.GetItemCost(item)
        while player_info.mPurchases[index] <= 1015 and player_info.mCoins >= price:
            player_info.mPurchases[index] += 5
            player_info.mCoins -= price
conf_auto_restock = ScriptConf(
    runmode=ScriptRunMode.FOREVER,
    runcond=lambda: GetLawnApp().mGameMode in (
        Lawn.GameMode.ChallengeZenGarden,
        Lawn.GameMode.TreeOfWisdom,
    ),
)
script_auto_restock = script_manager.Register(ScriptAutoRestock, conf=conf_auto_restock)
script_auto_restock.Off()

# 传送门不移动
def ScriptFreezePortal():
    lawnApp = GetLawnApp()
    board = lawnApp.mBoard
    if lawnApp.mGameMode == Lawn.GameMode.ChallengePortalCombat:
        board.mChallenge.mChallengeStateCounter = 6000
        return

    creativeLevel = lawnApp.mCreativeLevel
    if creativeLevel is not None:
        component = creativeLevel.GetComponent[Lawn.Creative.CSSpawnPortal]()
        if component is not None and component.mRandomPortalTime >= 0:
            # Update() 会先减一、再于 <=0 时移动；至少留两帧。
            board.mChallenge.mRandomPortalCounter = max(2, component.mRandomPortalTime)
script_freeze_portal = script_manager.Register(ScriptFreezePortal, runmode=ScriptRunMode.FOREVER)
script_freeze_portal.Off()
