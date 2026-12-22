"""
PGvZTool 钩子集中管理
所有 @HookTo 装饰的函数统一放在此文件中
"""
import Lawn
import LawnMod
import Sexy
import Sexy.TodLib
import sys
import System
from System.Runtime.CompilerServices import ConditionalWeakTable
import clr
import MonoMod.Cil
from Mono.Cecil import GenericInstanceMethod
from Mono.Cecil.Cil import OpCodes, VariableDefinition
from MonoMod.RuntimeDetour import ILHook
from System.Reflection import BindingFlags
from pgvz import *
from pgvz.rng import rng_manip
from .cheat import ApplyEasterEggModesToBoard, GetEasterEggModes, RestoreNormalMowerAnimation, cheat_option, weather
from .placer import placer
from .tas import tas_manager
from .keybinds import KeybindHandler
from .dispatcher import gui_dispatcher
from .speed import speed_control
from .zombie_waves import zombie_waves
from .sync import sync_reg
from .overlay import (
    DrawPlantHpAll, DrawPlantCooldowns, DrawZombieHpAll, DrawCraterCooldowns,
    DrawEasyPlaceUI, DrawEasyPlacePortalSelection, DrawSeedPacketNumbers, DrawWaveInfo, DrawSquirrel,
    DrawTasUI,
    GetCombatToolRects, IsNativeBattleButtonAt, MovePlantSkillBelowEasyPlace,
)

_BUILTIN_CHEAT_FIELDS = {5: 'autoCollect', 8: 'wontLose', 11: 'runBackground'}


def _install_builtin_cheat_menu_hooks():
    # ZBCheatDialog 和 Checkbox 都是 internal。用 ILHook 和反射访问，
    # 避免依赖 IronPython 的类型绑定或短方法的 JIT 内联行为。
    assembly = clr.GetClrType(Lawn.LawnApp).Assembly
    menu_type = assembly.GetType('Lawn.ZBCheatDialog', True)
    checkbox_type = assembly.GetType('Sexy.Checkbox', True)
    panel_field = menu_type.GetField('mPanel')
    speed_label_field = menu_type.GetField('mGameSpeedLabel')
    get_speed_string = menu_type.GetMethod('GetGameSpeedString')
    id_field = checkbox_type.GetField('mId')
    checked_field = checkbox_type.GetField('mChecked')
    set_checked = checkbox_type.GetMethod('SetChecked', (System.Boolean, System.Boolean))
    native_auto_collect = menu_type.GetProperty('EnableCoinAutoCollect')
    native_wont_lose = menu_type.GetProperty('EnableNoZombieInHouse')

    last_menu = None
    last_values = None
    last_speed = None

    def apply_checkbox(checkbox_id, enabled):
        field = _BUILTIN_CHEAT_FIELDS.get(checkbox_id)
        if field is None:
            return False
        sync_reg.set_local_state('cheat', field, enabled)
        return True

    def refresh_menu(menu):
        nonlocal last_menu, last_values, last_speed
        same_menu = last_menu is not None and System.Object.ReferenceEquals(last_menu.Target, menu)
        values = {key: getattr(cheat_option, field) for key, field in _BUILTIN_CHEAT_FIELDS.items()}
        if not same_menu or values != last_values:
            for row in panel_field.GetValue(menu).mWidgets:
                for widget in row.mWidgets:
                    if not checkbox_type.IsInstanceOfType(widget):
                        continue
                    checkbox_id = id_field.GetValue(widget)
                    if checkbox_id in values and checked_field.GetValue(widget) != values[checkbox_id]:
                        set_checked.Invoke(widget, System.Array[System.Object]([values[checkbox_id], False]))
            last_menu = System.WeakReference(menu)
            last_values = values

        global_state = Sexy.GlobalStaticVars
        is_slow = global_state.gSlowMo
        factor = global_state.gFastSlowMoNum
        speed = global_state.gFastMo, is_slow, factor
        if same_menu and speed == last_speed:
            return
        last_speed = speed
        try:
            # 网页和脚本直接写全局速度字段，不经过原生按钮的文字更新。
            weak_label = speed_label_field.GetValue(menu)
            label = clr.Reference[Lawn.Label]()
            if weak_label is not None and weak_label.TryGetTarget(label):
                widget = label.Value
                speed_text = '速度控制 当前:{}x'.format(get_speed_string.Invoke(menu, None))
                # StashFont 在 IronPython 中只暴露实现的 StringWidth，没有接口的默认 MeasureString。
                if is_slow and factor > 0 and widget.mFont.StringWidth(speed_text) > widget.mWidth:
                    speed_text = '速度控制 当前:1/{}x'.format(factor)
                widget.mText = speed_text
        except Exception as error:
            Sexy.Debug.Log(Sexy.DebugType.Error, '[pgvztool] cannot refresh built-in speed label: {}'.format(error))

    click_type = System.Func[System.Int32, System.Boolean, System.Boolean]
    click_callback = click_type(apply_checkbox)
    refresh_type = System.Action[System.Object]
    refresh_callback = refresh_type(refresh_menu)

    def route_checkbox_click(il):
        cursor = MonoMod.Cil.ILCursor(il)
        # 保留按钮音效。未接管的复选框继续执行原生 switch。
        play_sample = next(ins for ins in il.Body.Instructions
                           if ins.OpCode == OpCodes.Callvirt and ins.Operand.Name == 'PlaySample')
        cursor.Goto(play_sample, MonoMod.Cil.MoveType.After)
        original_switch = cursor.DefineLabel()
        cursor.Emit(OpCodes.Ldarg_1)
        cursor.Emit(OpCodes.Ldarg_2)
        cursor.EmitDelegate[click_type](click_callback)
        cursor.Emit(OpCodes.Brfalse, original_switch)
        cursor.Emit(OpCodes.Ret)
        cursor.MarkLabel(original_switch)

    def replace_menu_refresh(il):
        cursor = MonoMod.Cil.ILCursor(il)
        # Update 的前半段维护放大模式的按钮和可见性。后半段只刷新旧开关。
        set_disabled = next(ins for ins in il.Body.Instructions
                            if ins.OpCode == OpCodes.Stfld and ins.Operand.Name == 'mDisabled')
        cursor.Goto(set_disabled, MonoMod.Cil.MoveType.After)
        cursor.Emit(OpCodes.Ldarg_0)
        cursor.EmitDelegate[refresh_type](refresh_callback)
        cursor.Emit(OpCodes.Ret)

    def allow_native_auto_collect_disable_only(il):
        cursor = MonoMod.Cil.ILCursor(il)
        # 切换玩家资料时仍会调用原生 setter。允许关闭以卸掉已有的钩子。
        original_setter = cursor.DefineLabel()
        cursor.Emit(OpCodes.Ldarg_0)
        cursor.Emit(OpCodes.Brfalse, original_setter)
        cursor.Emit(OpCodes.Ret)
        cursor.MarkLabel(original_setter)

    hooks = []
    try:
        for method, edit in (
            (menu_type.GetMethod('CheckboxChecked'), route_checkbox_click),
            (menu_type.GetMethod('Update'), replace_menu_refresh),
            (native_auto_collect.GetSetMethod(), allow_native_auto_collect_disable_only),
        ):
            hooks.append(ILHook(method, MonoMod.Cil.ILContext.Manipulator(edit)))
        native_auto_collect.SetValue(None, False)
        native_wont_lose.SetValue(None, False)
    except Exception:
        for hook in reversed(hooks):
            hook.Dispose()
        raise
    return hooks


_builtin_cheat_hooks = _install_builtin_cheat_menu_hooks()


_keep_audio_for_focus_cycle = False
_focus_loss_autosave = False


@LawnMod.MonoModUtils.HookTo(Lawn.LawnApp.AppEnteredBackground)
def LawnApp__AppEnteredBackground(orig, app: Lawn.LawnApp):
    global _focus_loss_autosave
    previous = _focus_loss_autosave
    _focus_loss_autosave = _keep_audio_for_focus_cycle
    try:
        return orig(app)
    finally:
        _focus_loss_autosave = previous


def _install_focus_audio_hooks():
    condition_type = System.Func[System.Boolean]
    use_native_focus_audio = condition_type(lambda: not _keep_audio_for_focus_cycle)
    pause_during_save = condition_type(lambda: not _focus_loss_autosave)

    def skip_call(declaring_type, name, keep_call=use_native_focus_audio):
        def edit(il):
            call = next(ins for ins in il.Body.Instructions
                        if ins.OpCode in (OpCodes.Call, OpCodes.Callvirt)
                        and ins.Operand.Name == name
                        and ins.Operand.DeclaringType.FullName == declaring_type)
            cursor = MonoMod.Cil.ILCursor(il)
            cursor.Goto(call, MonoMod.Cil.MoveType.AfterLabel)
            original = cursor.DefineLabel()
            after = cursor.DefineLabel()
            cursor.EmitDelegate[condition_type](keep_call)
            cursor.Emit(OpCodes.Brtrue, original)

            # 跳过 void 实例方法时，消耗原调用的参数和实例。
            for _ in range(call.Operand.Parameters.Count + 1):
                cursor.Emit(OpCodes.Pop)

            cursor.Emit(OpCodes.Br, after)
            cursor.MarkLabel(original)
            cursor.Goto(call, MonoMod.Cil.MoveType.After)
            cursor.MarkLabel(after)

        return MonoMod.Cil.ILContext.Manipulator(edit)

    main = clr.GetClrType(Sexy.Main)
    app = clr.GetClrType(Lawn.LawnApp)
    board = clr.GetClrType(Lawn.Board)
    protected = BindingFlags.Instance | BindingFlags.NonPublic
    hooks = []
    try:
        for method, edit in (
            (main.GetMethod('OnDeactivated', protected), skip_call('Sexy.MusicInterface', 'PauseMusic')),
            (main.GetMethod('OnActivated', protected), skip_call('Sexy.MusicInterface', 'ResumeMusic')),
            (app.GetMethod('LostFocus'), skip_call('Sexy.SoundManager', 'SetMasterVolume')),
            (app.GetMethod('GotFocus'), skip_call('Sexy.SoundManager', 'SetMasterVolume')),
            (board.GetMethod('TryToSaveGame'), skip_call('Lawn.Music', 'GameMusicPause', pause_during_save)),
        ):
            hooks.append(ILHook(method, edit))
    except Exception:
        for hook in reversed(hooks):
            hook.Dispose()
        raise
    return hooks


_focus_audio_hooks = _install_focus_audio_hooks()


@LawnMod.MonoModUtils.HookTo(Sexy.TodLib.TodFoley.ApplyMusicVolume)
def TodFoley__ApplyMusicVolume(orig, foley, instance):
    sound = instance.mInstance
    if sound.SoundId != Sexy.Resources.SOUND_WINMUSIC:
        return orig(foley, instance)

    # 原生增益为 0.65 × M × S²。固定用新档默认 S = 0.8 校准，让胜利音乐只跟随 M。
    app = GetLawnApp()
    sound.SetVolume(0.416 * app.mMusicVolume)
    if sound.IsPlaying():
        # SetVolume 只写缓存。播放中调节音乐滑块时，立即刷新此实例。
        sound.SetMasterVolume(app.mSoundManager.GetMasterVolume())


@LawnMod.MonoModUtils.HookTo(Sexy.XNASoundInstance.SetMasterVolume)
def XNASoundInstance__SetMasterVolume(orig, sound, volume):
    # 创建实例、调节音效和恢复焦点都会重设总音量。胜利音乐只继承静音。
    if volume > 0 and sound.SoundId == Sexy.Resources.SOUND_WINMUSIC:
        volume = 1.0
    return orig(sound, volume)


_MODIFIER_BUTTON_ID = 58080
_GUI_OPEN_FAILED_DIALOG_ID = 901
_modifier_buttons = ConditionalWeakTable[Lawn.GameSelector, Lawn.MainMenuButton]()


@LawnMod.MonoModUtils.HookTo(Lawn.GameSelector.UpdateSmallButtonPosition)
def GameSelector__UpdateSmallButtonPosition(orig, selector: Lawn.GameSelector):
    orig(selector)
    online_button = selector.mOnlineLevelsButton
    row_spacing = online_button.mY - selector.mCommunityButton.mY
    x, y = online_button.mX, online_button.mY + row_spacing
    found, button = _modifier_buttons.TryGetValue(selector)
    if found:
        button.Move(x, y)
        return

    # 缩小 atlas 子图并保留完整的采样区域，沿用原生按钮的图标绘制。
    taco = Sexy.AtlasResources.IMAGE_BUNGEETARGET
    icon_size = 54
    icon = Sexy.Image(taco, taco.mS, taco.mT, icon_size, icon_size)
    icon.mInvScale = taco.mInvScale * taco.mWidth / icon_size
    button = Lawn.MainMenuButton.MakeNewButton(
        _MODIFIER_BUTTON_ID, selector, '修改器', None, icon, 7, -5,
    )
    button.Move(x, y)
    selector.AddWidget(button)
    _modifier_buttons.Add(selector, button)


@LawnMod.MonoModUtils.HookTo(Lawn.GameSelector.ButtonDepress)
def GameSelector__ButtonDepress(orig, selector: Lawn.GameSelector, button_id: int):
    if button_id != _MODIFIER_BUTTON_ID:
        return orig(selector, button_id)
    if selector.mApp.mPlayerInfo is not None and selector.mSlideCounter == 0:
        port = getattr(sys.modules.get('_pgvz_gui_http'), 'bound_port', None)
        if port is not None:
            Lawn.LawnApp.OpenUrl('http://localhost:{}'.format(port))
        else:
            lawnapp = selector.mApp
            # 2901 走 LawnApp.ButtonDepress 的默认关闭分支。
            lawnapp.KillDialog(_GUI_OPEN_FAILED_DIALOG_ID)
            lawnapp.DoDialog(
                _GUI_OPEN_FAILED_DIALOG_ID, True, '无法打开网页',
                '端口绑定失败，请查看错误日志。\nmods/pgvztool-error.log', '好的', 3,
            )


# 失焦暂停会跳过 DoUpdateFrames，在主线程入口先完成网页连接。
@LawnMod.MonoModUtils.HookTo(Sexy.Main.Update)
def Main__Update(orig, main, game_time):
    if not main.IsActive and not Sexy.Main.RunWhenLocked:
        gui_dispatcher.run_pending(connections_only=True)
    return orig(main, game_time)


# 在 Board 暂停、尚无 Board 或全局慢速跳过逻辑更新时，也处理网页动作。
# 选择包含加载收尾逻辑的基类实现，避免较短的 LawnApp.DoUpdateFrames 被内联。
@LawnMod.MonoModUtils.HookTo(Sexy.SexyAppBase.DoUpdateFrames)
def SexyAppBase__DoUpdateFrames(orig, app: Sexy.SexyAppBase):
    gui_dispatcher.run_pending()
    result = orig(app)
    if sync_reg.has_active_client:
        changed = speed_control.changed_fields()
        if changed:
            sync_reg.push_state(speed=changed)
        if zombie_waves.changed():
            sync_reg.push_state(waves='status')
    return result

# 关闭assertion，不然启动带命令行的游戏（Lawn.Console.exe）在输出过多时会卡死
@LawnMod.MonoModUtils.HookTo(Sexy.Debug.ASSERT)
def Debug__ASSERT(orig, value: bool):
    return

# 后台运行。如果直接设置Sexy.Main.RunWhenLocked，切换用户时会失效，因此得挂钩子
@LawnMod.MonoModUtils.HookTo(Lawn.LawnApp.LostFocus)
def LawnApp__LostFocus(orig, lawnapp: Lawn.LawnApp):
    global _keep_audio_for_focus_cycle
    # 切回时沿用失焦时的设置，保证原生暂停和恢复成对执行。
    _keep_audio_for_focus_cycle = cheat_option.runBackground
    Sexy.Main.RunWhenLocked = _keep_audio_for_focus_cycle
    orig(lawnapp)

# 图鉴创建立绘时判断是否叠加遮挡补丁，切换后重新打开立绘生效。
@LawnMod.MonoModUtils.HookTo(Lawn.LawnApp.ShouldCensorTachie)
def LawnApp__ShouldCensorTachie(orig, app: Lawn.LawnApp):
    if cheat_option.disableTachieCensor:
        return False
    return orig(app)

# 在原生生产状态机前后更改待掉落结果，避免依赖可能被内联的随机数方法。
# 原生方法仍负责生产计时、末波规则和实际掉落；新生产使用钻石动画与语音。
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.UpdateProductionPlant)
def Plant__UpdateProductionPlant(orig, plant: Lawn.Plant):
    if not cheat_option.marigoldAlwaysThreeDiamonds or plant.mSeedType != Lawn.SeedType.Marigold:
        return orig(plant)
    was_producing = plant.mState == Lawn.PlantState.MarigoldProducing
    if was_producing:
        plant.mGravebusterDrop = Lawn.DropLootType.ThreeDiamonds
    result = orig(plant)
    if not was_producing and plant.mState == Lawn.PlantState.MarigoldProducing:
        was_diamonds = plant.mGravebusterDrop == Lawn.DropLootType.ThreeDiamonds
        plant.mGravebusterDrop = Lawn.DropLootType.ThreeDiamonds
        reanim = plant.mApp.ReanimationTryToGet(plant.mBodyReanimID)
        if reanim is not None:
            anim_time = reanim.mAnimTime
            reanim.PlayReanim('anim_producing3', Sexy.TodLib.ReanimLoopType.PlayOnceAndHold, 0, 0.0)
            reanim.mAnimTime = anim_time
        if not was_diamonds:
            Lawn.PlantVoice.Play(plant.mSeedType, plant.mImitaterType, Lawn.PlantVoice.VoiceType.Diamond)
    return result

# 去掉收集阳光时的上限。AddSunMoney(int) 已实测会被内联，改挂收集结算入口。
@LawnMod.MonoModUtils.HookTo(Lawn.Coin.ScoreCoin)
def Coin__ScoreCoin(orig, coin: Lawn.Coin):
    if not cheat_option.noSunLimit or not coin.IsSun():
        return orig(coin)

    board = coin.mBoard
    total = int(board.mSunMoney) + int(coin.GetSunValue())
    orig(coin)
    board.mSunMoney = min(total, 2147483647)

# 免费用卡
# 第二个hook为了让无尽里紫卡阳光仍为0
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.GetCost)
def Plant__GetCost(orig, plantType: Lawn.SeedType, plantImitaterType: Lawn.SeedType):
    if cheat_option.freePlant:
        return 0
    else:
        return orig(plantType, plantImitaterType)
@LawnMod.MonoModUtils.HookTo(Lawn.Board.GetCurrentPlantCost)
def Board__GetCurrentPlantCost(orig, board: Lawn.Board, plantType: Lawn.SeedType, plantImitaterType: Lawn.SeedType):
    if cheat_option.freePlant:
        return 0
    else:
        return orig(board, plantType, plantImitaterType)

# 解锁被禁止卡片
@LawnMod.MonoModUtils.HookTo(Lawn.SeedChooserScreen.SeedNotAllowedToPick)
def SeedChooserScreen__SeedNotAllowedToPick(orig, seedChooser: Lawn.SeedChooserScreen, seedType: Lawn.SeedType):
    if cheat_option.unlockBannedSeeds:
        return False
    return orig(seedChooser, seedType)

# 选卡和开场放置共用此判定；库存和选中状态由原版处理。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.CanPlaceRake)
def Board__CanPlaceRake(orig, board: Lawn.Board):
    if cheat_option.unlockRake:
        return True
    return orig(board)

# 僵王等关卡在选卡前已布置场地，确认选卡后需要补放萝丝。
@LawnMod.MonoModUtils.HookTo(Lawn.SeedChooserScreen.CloseSeedChooser)
def SeedChooserScreen__CloseSeedChooser(orig, seed_chooser: Lawn.SeedChooserScreen):
    orig(seed_chooser)
    if not cheat_option.unlockRake:
        return

    board = seed_chooser.mBoard
    cutscene = board.mCutScene
    if (board.mDoPlaceRose and cutscene.mPlacedLawnItems
            and not cutscene.IsSurvivalRepick() and board.GetRake() is None):
        board.PlaceRake()

# 房主无敌
@LawnMod.MonoModUtils.HookTo(Lawn.Board.ZombiesWon)
def Board__ZombiesWon(orig, board: Lawn.Board, zombie: Lawn.Zombie):
    if cheat_option.wontLose:
        if zombie is not None:
            zombie.DieNoLoot(False)
    else:
        orig(board, zombie)

# 随意种植
@LawnMod.MonoModUtils.HookTo(Lawn.Board.CanPlantAt)
def Board__CanPlantAt(orig, board: Lawn.Board, gridX: int, gridY: int, seedtype: Lawn.SeedType, ismove: bool):
    if cheat_option.plantAnyWhere:
        return Lawn.PlantingReason.Ok
    else:
        return orig(board, gridX, gridY, seedtype, ismove)

# 路灯花变身概率锁定为100%
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.PlantInitialize)
def Plant__PlantInitialize(orig, plant: Lawn.Plant, gridX: int, gridY: int, seedType: Lawn.SeedType, imitaterType: Lawn.SeedType):
    if seedType != Lawn.SeedType.Plantern or not cheat_option.planternAlwaysTransform:
        return orig(plant, gridX, gridY, seedType, imitaterType)

    had_override = 100 in rng_manip.forced_int_by_ceiling
    old_value = rng_manip.forced_int_by_ceiling.get(100)
    rng_manip.forced_int_by_ceiling[100] = 0
    try:
        return orig(plant, gridX, gridY, seedType, imitaterType)
    finally:
        if had_override:
            rng_manip.forced_int_by_ceiling[100] = old_value
        else:
            del rng_manip.forced_int_by_ceiling[100]

@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.CanPlantAt)
def Challenge__CanPlantAt(orig, challenge: Lawn.Challenge, gridX: int, gridY: int, seedtype: Lawn.SeedType):
    if cheat_option.plantAnyWhere:
        return Lawn.PlantingReason.Ok
    else:
        return orig(challenge, gridX, gridY, seedtype)

# 更好的自动收集，包括盆栽。PGvZ-TAS自带，只需引入pgvz模块。关闭只需把下面一句取消注释。
# auto_collector.Off()

# 传送带无冷却
@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.UpdateConveyorBelt)
def Challenge__UpdateConveyorBelt(orig, challenge: Lawn.Challenge):
    if cheat_option.conveyorNoCooling:
        challenge.mConveyorBeltCounter = 0
        orig(challenge)
        seedbank = challenge.mBoard.mSeedBank
        for i in range(seedbank.mNumPackets):
            packet = seedbank.mSeedPackets[i]
            packet.mOffsetY = 0
            packet.mClassicOffsetX = 0
    else:
        orig(challenge)

# 启用手套
@LawnMod.MonoModUtils.HookTo(Lawn.Board.HasGlove)
def Board__HasGlove(orig, board: Lawn.Board):
    if cheat_option.enableGlove:
        # 1.3.0 开始我是僵尸模式用手套不再崩溃
        return board.mApp.mGameMode not in (Lawn.GameMode.ChallengeZenGarden, Lawn.GameMode.TreeOfWisdom, Lawn.GameMode.Upsell, Lawn.GameMode.Intro)
    else:
        return orig(board)

# 手套无冷却
@LawnMod.MonoModUtils.HookTo(Lawn.Board.MouseUpWithPlant)
def Board__MouseUpWithPlant(orig, board: Lawn.Board, x: int, y: int, theClickCount: int):
    orig(board, x, y, theClickCount)
    if cheat_option.gloveNoCooling:
        # 冷却在 MovePlant 返回后由 Board 写入；融合分支也在这里设置冷却。
        board.mChallenge.mGloveCounter = 0

# 僵尸停滞不前
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombieWalking)
def Zombie__UpdateZombieWalking(orig, zombie: Lawn.Zombie):
    if not cheat_option.zombieStop:
        orig(zombie)

# 暂停出怪
@LawnMod.MonoModUtils.HookTo(Lawn.Board.UpdateZombieSpawning)
def Board__UpdateZombieSpawning(orig, board: Lawn.Board):
    if not cheat_option.stopSpawning:
        orig(board)

# 僵尸无敌
_squash_head_finishing_attack = None


def _zombie_damage_is_blocked(zombie):
    return cheat_option.zombieNoDie and (
        _squash_head_finishing_attack is None
        or not System.Object.ReferenceEquals(zombie, _squash_head_finishing_attack)
    )


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.TakeDamage)
def Zombie__TakeDamage(orig, zombie: Lawn.Zombie, theDamage: int, theDamageFlags: int):
    if not _zombie_damage_is_blocked(zombie):
        orig(zombie, theDamage, theDamageFlags)


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombieSquashHead)
def Zombie__UpdateZombieSquashHead(orig, zombie: Lawn.Zombie):
    if (not cheat_option.zombieNoDie or zombie.mZombiePhase != Lawn.ZombiePhase.SquashDoneFalling
            or zombie.mPhaseCounter > 0):
        return orig(zombie)

    # 这条原生分支只清除窝瓜头动画并结算自身伤害。
    global _squash_head_finishing_attack
    previous = _squash_head_finishing_attack
    _squash_head_finishing_attack = zombie
    try:
        return orig(zombie)
    finally:
        _squash_head_finishing_attack = previous


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.TakeHelmDamage)
def Zombie__TakeHelmDamage(orig, zombie: Lawn.Zombie, theDamage: int, theDamageFlags: int):
    # 打地鼠、保龄球会跳过 TakeDamage。读档用零伤害恢复外观。
    if theDamage > 0 and _zombie_damage_is_blocked(zombie):
        return 0
    return orig(zombie, theDamage, theDamageFlags)


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.TakeShieldDamage)
def Zombie__TakeShieldDamage(orig, zombie: Lawn.Zombie, theDamage: int, theDamageFlags: int):
    if theDamage > 0 and _zombie_damage_is_blocked(zombie):
        return 0
    return orig(zombie, theDamage, theDamageFlags)


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.ApplyBurn)
def Zombie__ApplyBurn(orig, zombie: Lawn.Zombie):
    if not cheat_option.zombieNoDie:
        orig(zombie)


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombiePosition)
def Zombie__UpdateZombiePosition(orig, zombie: Lawn.Zombie):
    if cheat_option.zombieNoDie and zombie.mBlowingAway:
        zombie.mBlowingAway = False
    orig(zombie)


def _update_chomper(orig, plant):
    if (cheat_option.zombieNoDie and plant.mState == Lawn.PlantState.ChomperBiting
            and plant.mStateCountdown <= 0):
        plant.mApp.PlayFoley(Sexy.TodLib.FoleyType.Bigchomp)
        plant.mState = Lawn.PlantState.ChomperBitingMissed
        return
    orig(plant)


@LawnMod.MonoModUtils.HookTo(Lawn.Plant.UpdateChomper)
def Plant__UpdateChomper(orig, plant: Lawn.Plant):
    _update_chomper(orig, plant)


@LawnMod.MonoModUtils.HookTo(Lawn.Plant.UpdateSuperChomper)
def Plant__UpdateSuperChomper(orig, plant: Lawn.Plant):
    _update_chomper(orig, plant)


@LawnMod.MonoModUtils.HookTo(Lawn.Plant.UpdateTanglekelp)
def Plant__UpdateTanglekelp(orig, plant: Lawn.Plant):
    if not cheat_option.zombieNoDie or plant.mState == Lawn.PlantState.TanglekelpGrabbing:
        orig(plant)


def _release_tanglekelp_target(zombie):
    if not zombie.draggedByTangleKelp:
        return
    zombie.draggedByTangleKelp = False
    if zombie.mZombieHeight == Lawn.ZombieHeight.DraggedUnder:
        zombie.mZombieHeight = Lawn.ZombieHeight.InToPool
    attachment = zombie.mAttachmentID
    if attachment is not None and attachment.mActive:
        for i in range(attachment.mNumEffects):
            reanimation = attachment.mEffectArray[i].mEffectID
            if (isinstance(reanimation, Sexy.TodLib.Reanimation)
                    and reanimation.mActive and reanimation.mReanimationType == Sexy.TodLib.ReanimationType.Tanglekelp):
                reanimation.ReanimationDie()

# 原版 ApplyMindControl 仅限制目标类型；未通过时补做相同的魅惑效果。
def _ForceMindControl(zombie: Lawn.Zombie):
    related_zombie = zombie.mRelatedZombieID
    zombie.StartMindControlled()
    if zombie.mZombieType == Lawn.ZombieType.Bobsled:
        # 雪橇队仍共用载具；StartMindControlled 会断开队员与队长的关联。
        zombie.mRelatedZombieID = related_zombie
    zombie.mApp.AddTodParticle(zombie.mPosX + 60, zombie.mPosY + 40,
                               zombie.mRenderOrder + 1, Sexy.TodLib.ParticleEffect.MindControl)
    zombie.TrySpawnLevelAward()
    zombie.mAnimTicksPerFrame = 18
    zombie.UpdateAnimSpeed()


@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.ApplyMindControl)
def Zombie__ApplyMindControl(orig, zombie: Lawn.Zombie):
    if cheat_option.zombieNoDie:
        return
    orig(zombie)
    if (not cheat_option.allZombiesHypnotizable
            or zombie.mMindControlled or zombie.IsDeadOrDying()):
        return

    if zombie.IsBobsledTeamWithSled():
        leader = zombie.mBoard.ZombieTryToGet(zombie.mRelatedZombieID) or zombie
        team = [leader]
        for i in range(3):
            member = zombie.mBoard.ZombieTryToGet(leader.mFollowerZombieID[i])
            if member is not None:
                team.append(member)
        for member in team:
            if not member.mMindControlled and not member.IsDeadOrDying():
                _ForceMindControl(member)
    else:
        _ForceMindControl(zombie)

# 1. 僵尸无敌：不能被三叶草吹走
# 2. 特性修改：螺旋桨僵尸和空中小鬼僵尸可以被三叶草吹走
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.BlowAwayFliers)
def Plant__BlowAwayFliers(orig, plant: Lawn.Plant, x: int, row: int):
    if cheat_option.zombieNoDie:
        plant.mApp.PlaySample(Sexy.Resources.SOUND_BLOVER)
        plant.mBoard.mFogBlownCountDown = 4000
        return
    orig(plant, x, row)
    if cheat_option.blowAwayPropeller:
        for i in range(plant.mBoard.mZombies.Count):
            zombie = plant.mBoard.mZombies[i]
            if not zombie.mDead and zombie.mZombieType == Lawn.ZombieType.Propeller and zombie.mZombiePhase == Lawn.ZombiePhase.PropellerBlownAway:
                zombie.mBlowingAway = True
    if cheat_option.blowAwayThrownImp:
        for i in range(plant.mBoard.mZombies.Count):
            zombie = plant.mBoard.mZombies[i]
            if not zombie.mDead and zombie.mZombieType == Lawn.ZombieType.Imp and zombie.mZombiePhase == Lawn.ZombiePhase.ImpGettingThrown:
                zombie.mBlowingAway = True

# 魅惑香蒲刺命中时，将原版 NextNumber(20) == 0 的判定固定为成功。
@LawnMod.MonoModUtils.HookTo(Lawn.Projectile.DoImpact)
def Projectile__DoImpact(orig, projectile: Lawn.Projectile, zombie: Lawn.Zombie):
    if projectile.mProjectileType != Lawn.ProjectileType.HypnoCattailSpike or zombie is None:
        return orig(projectile, zombie)
    if cheat_option.zombieNoDie:
        # 魅惑分支会提前返回，必须让尖刺在这次碰撞时消失。
        projectile.PlayImpactSound(zombie)
        projectile.Die()
        return
    if not cheat_option.hypnoCattailAlwaysHypnotize:
        return orig(projectile, zombie)

    had_override = 20 in rng_manip.forced_int_by_ceiling
    old_value = rng_manip.forced_int_by_ceiling.get(20)
    rng_manip.forced_int_by_ceiling[20] = 0
    try:
        return orig(projectile, zombie)
    finally:
        if had_override:
            rng_manip.forced_int_by_ceiling[20] = old_value
        else:
            del rng_manip.forced_int_by_ceiling[20]

# 植物免疫小丑爆炸
@LawnMod.MonoModUtils.HookTo(Lawn.Board.KillAllPlantsInRadius)
def Board__KillAllPlantsInRadius(orig, board: Lawn.Board, theX: int, theY: int, theRadius: int):
    if not cheat_option.plantNoDie:
        orig(board, theX, theY, theRadius)

# 植物免疫压扁
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.Squish)
def Plant__Squish(orig, plant: Lawn.Plant):
    if cheat_option.plantNoDie:
        if plant.NotOnGround():
            return
        if not plant.IsDisabled():
            if plant.mSeedType in (Lawn.SeedType.Cherrybomb, Lawn.SeedType.Jalapeno, Lawn.SeedType.Doomshroom, Lawn.SeedType.Iceshroom, Lawn.SeedType.PickledPepper):
                plant.DoSpecial()
                return
            if plant.mSeedType == Lawn.SeedType.Potatomine and plant.mState != Lawn.PlantState.Notready:
                plant.DoSpecial()
                return
    else:
        orig(plant)

# 莴苣伞全屏防护：原版蹦极落地和投射物命中都通过此方法找伞。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.FindUmbrellaPlant)
def Board__FindUmbrellaPlant(orig, board: Lawn.Board, gridX: int, gridY: int):
    plant = orig(board, gridX, gridY)
    if plant is not None or not cheat_option.fullAreaUmbrella:
        return plant

    for i in range(board.mPlants.Count):
        plant = board.mPlants[i]
        if (not plant.mDead and plant.mSeedType == Lawn.SeedType.Umbrella
                and not plant.NotOnGround() and not plant.IsDisabled()):
            return plant
    return None

# 植物无法被蹦极偷走
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.BungeeStealTarget)
def Zombie__BungeeStealTarget(orig, zombie: Lawn.Zombie):
    if cheat_option.plantNoDie:
        zombie.PlayZombieReanim(Lawn.GlobalMembersReanimIds.ReanimTrackId_anim_grab, Sexy.TodLib.ReanimLoopType.PlayOnceAndHold, 20, 24.0)
    else:
        orig(zombie)

# 植物不能被墓碑顶掉
@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.GraveDangerSpawnGraveAt)
def Challenge__GraveDangerSpawnGraveAt(orig, challenge: Lawn.Challenge, x: int, y: int):
    if cheat_option.plantNoDie:
        challenge.mBoard.mEnableGraveStones = True
        grave_stone = challenge.mBoard.AddAGraveStone(x, y)
        if grave_stone is not None:
            grave_stone.AddGraveStoneParticles()
    else:
        orig(challenge, x, y)

# 钢地刺不死
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.SpikeRockTakeDamage)
def Plant__SpikeRockTakeDamage(orig, plant: Lawn.Plant):
    if cheat_option.plantNoDie:
        plant.mApp.ReanimationGet(plant.mBodyReanimID)
        plant.SpikeweedAttack()
    else:
        orig(plant)

# 1. 地刺不死
# 2. 全屏忧郁菇
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.DoRowAreaDamage)
def Plant__DoRowAreaDamage(orig, plant: Lawn.Plant, theDamage: int, theDamageFlags: int):
    if plant.mSeedType == Lawn.SeedType.Spikeweed and cheat_option.plantNoDie:
        damageRangeFlags = plant.GetDamageRangeFlags(Lawn.PlantWeapon.Primary)
        plantAttackRect = plant.GetPlantAttackRect(Lawn.PlantWeapon.Primary)
        for i in range(plant.mBoard.mZombies.Count):
            zombie = plant.mBoard.mZombies[i]
            if zombie.mDead:
                continue
            num = zombie.mRow - plant.mRow
            if zombie.mZombieType == Lawn.ZombieType.Boss:
                num = 0
            if num != 0:
                continue
            if zombie.mOnHighGround != plant.IsOnHighGround() or not zombie.EffectedByDamage(damageRangeFlags):
                continue
            zombieRect = zombie.GetZombieRect()
            if Lawn.GameConstants.GetRectOverlap(plantAttackRect, zombieRect) <= 0:
                continue
            theDamage2 = theDamage
            if zombie.mZombieType in (Lawn.ZombieType.Zamboni, Lawn.ZombieType.Catapult) and Sexy.TodLib.TodCommon.TestBit(theDamageFlags, 5):
                theDamage2 = 1800
            zombie.TakeDamage(theDamage2, theDamageFlags)
            plant.mApp.PlayFoley(Sexy.TodLib.FoleyType.Splat)
        return
    elif plant.mSeedType == Lawn.SeedType.Gloomshroom and cheat_option.fullAreaGloomshroom:
        for i in range(plant.mBoard.mZombies.Count):
            zombie = plant.mBoard.mZombies[i]
            if zombie.mDead:
                continue
            zombie.TakeDamage(theDamage, theDamageFlags)
            plant.mApp.PlayFoley(Sexy.TodLib.FoleyType.Splat)
        return
    orig(plant, theDamage, theDamageFlags)

# 全屏忧郁菇
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.FindTargetZombie)
def Plant__FindTargetZombie(orig, plant: Lawn.Plant, theRow: int, thePlantWeapon: Lawn.PlantWeapon):
    if plant.mSeedType == Lawn.SeedType.Gloomshroom and cheat_option.fullAreaGloomshroom:
        damageRangeFlags = plant.GetDamageRangeFlags(thePlantWeapon)
        for i in range(plant.mBoard.mZombies.Count):
            theZombieItem = plant.mBoard.mZombies[i]
            if theZombieItem.mDead:
                continue
            if not theZombieItem.EffectedByDamage(damageRangeFlags):
                continue
            return theZombieItem
        return None
    return orig(plant, theRow, thePlantWeapon)

# 玉米炮、大嘴花、土豆雷无冷却，植物无敌时莴苣挡车后存活
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.Update)
def Plant__Update(orig, plant: Lawn.Plant):
    if plant.mState == Lawn.PlantState.CobcannonArming and cheat_option.cobNoCooling:
        plant.mStateCountdown = 0
    elif plant.mState == Lawn.PlantState.ChomperDigesting and cheat_option.chomperNoCooling:
        plant.mStateCountdown = 0
    elif plant.mSeedType == Lawn.SeedType.Potatomine and cheat_option.potatoNoCooling:
        plant.mStateCountdown = 0
    elif plant.mState == Lawn.PlantState.UmbrellaDeathTriggered and cheat_option.plantNoDie:
        plant.mState = Lawn.PlantState.UmbrellaTriggered
    elif plant.mState == Lawn.PlantState.UmbrellaDeathReflecting and cheat_option.plantNoDie:
        plant.mState = Lawn.PlantState.UmbrellaReflecting
        plant.mStateCountdown = 0
    orig(plant)

# 天尸不得施法
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombieTalisman)
def Zombie__UpdateZombieTalisman(orig, zombie: Lawn.Zombie):
    if zombie.mZombiePhase == Lawn.ZombiePhase.TalismanAttacking and cheat_option.disableTalisman:
        zombie.mZombiePhase = Lawn.ZombiePhase.TalismanLeaving
    orig(zombie)

# 女忍者显形
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateNinja)
def Zombie_UpdateNinja(orig, zombie: Lawn.Zombie):
    orig(zombie)
    if zombie.mZombiePhase == Lawn.ZombiePhase.ZombieNormal and cheat_option.disableNinja:
        zombie.mZombiePhase = Lawn.ZombiePhase.NinjaShownByPlantern

# 玩偶匣僵尸不爆炸
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombieJackInTheBox)
def Zombie__UpdateZombieJackInTheBox(orig, zombie: Lawn.Zombie):
    if not cheat_option.jackInTheBoxNoExplode:
        orig(zombie)

# 辣椒僵尸不爆炸
@LawnMod.MonoModUtils.HookTo(Lawn.Zombie.UpdateZombieJalapenoHead)
def Zombie__UpdateZombieJalapenoHead(orig, zombie: Lawn.Zombie):
    if not cheat_option.jalapenoHeadNoExplode:
        orig(zombie)


def _install_invincibility_hooks():
    condition_type = System.Func[System.Boolean]
    bool_filter_type = System.Func[System.Boolean, System.Boolean]
    int_filter_type = System.Func[System.Int32, System.Int32]
    zombie_action_type = System.Action[Lawn.Zombie]
    protect_plants = condition_type(lambda: cheat_option.plantNoDie)
    protect_zombies = condition_type(lambda: cheat_option.zombieNoDie)
    zero_when_plants_invincible = int_filter_type(lambda value: 0 if cheat_option.plantNoDie else value)
    give_bite_sun = bool_filter_type(lambda is_i_zombie: is_i_zombie and not cheat_option.plantNoDie)
    bite_health = int_filter_type(lambda health: 1 if cheat_option.plantNoDie else health)
    release_kelp_target = zombie_action_type(_release_tanglekelp_target)

    def find_calls(il, declaring_type, *names):
        calls = [ins for ins in il.Body.Instructions
                 if ins.OpCode in (OpCodes.Call, OpCodes.Callvirt)
                 and ins.Operand.DeclaringType.FullName == declaring_type and ins.Operand.Name in names]
        if {ins.Operand.Name for ins in calls} != set(names):
            raise ValueError('Missing calls to {} in {}'.format(names, il.Method.FullName))
        return calls

    def prevent_plant_health_loss(il):
        # 扣血前栈顶是伤害值。只改写写回植物血量的减法。
        subtractions = [ins.Previous for ins in il.Body.Instructions
                        if ins.OpCode == OpCodes.Stfld and ins.Operand.Name == 'mPlantHealth'
                        and ins.Previous.OpCode == OpCodes.Sub]
        if not subtractions:
            raise ValueError('Missing plant damage in {}'.format(il.Method.FullName))
        cursor = MonoMod.Cil.ILCursor(il)
        for subtraction in subtractions:
            cursor.Goto(subtraction, MonoMod.Cil.MoveType.AfterLabel)
            cursor.EmitDelegate[int_filter_type](zero_when_plants_invincible)

    def protect_from_bite(il):
        prevent_plant_health_loss(il)
        cursor = MonoMod.Cil.ILCursor(il)
        # 首处 IsIZombieLevel 只判断向日葵被咬时是否掉阳光。
        cursor.Goto(find_calls(il, 'Lawn.LawnApp', 'IsIZombieLevel')[0], MonoMod.Cil.MoveType.After)
        cursor.EmitDelegate[bool_filter_type](give_bite_sun)
        # 最后一次读取血量用于 <= 0 的啃食死亡结算，原版反伤在这之前。
        health = next(ins for ins in reversed(list(il.Body.Instructions))
                      if ins.OpCode == OpCodes.Ldfld and ins.Operand.Name == 'mPlantHealth')
        cursor.Goto(health, MonoMod.Cil.MoveType.After)
        cursor.EmitDelegate[int_filter_type](bite_health)
        # 本方法唯一的成就调用对应舞王被魅惑。
        skip_calls(protect_zombies, 'Lawn.Board', 'GrantAchievement')(il)

    def prevent_eaten_count(il):
        increment = next(ins for ins in il.Body.Instructions
                         if ins.OpCode == OpCodes.Stfld and ins.Operand.Name == 'mPlantsEaten')
        if increment.Previous.OpCode != OpCodes.Add or increment.Previous.Previous.OpCode != OpCodes.Ldc_I4_1:
            raise ValueError('Missing plant death counter increment in {}'.format(il.Method.FullName))
        cursor = MonoMod.Cil.ILCursor(il)
        cursor.Goto(increment.Previous, MonoMod.Cil.MoveType.AfterLabel)
        cursor.EmitDelegate[int_filter_type](zero_when_plants_invincible)

    def skip_calls(condition, declaring_type, *names, on_block=None):
        def edit(il):
            cursor = MonoMod.Cil.ILCursor(il)
            for call in find_calls(il, declaring_type, *names):
                method = call.Operand
                return_type = method.ReturnType.FullName
                if (not method.HasThis or return_type not in ('System.Void', 'System.Boolean')
                        or (on_block is not None and method.HasParameters)):
                    raise ValueError('Unexpected call signature in {}'.format(il.Method.FullName))
                cursor.Goto(call, MonoMod.Cil.MoveType.AfterLabel)
                native_call = cursor.DefineLabel()
                done = cursor.DefineLabel()
                cursor.EmitDelegate[condition_type](condition)
                cursor.Emit(OpCodes.Brfalse, native_call)
                if on_block is None:
                    for _ in range(method.Parameters.Count + 1):
                        cursor.Emit(OpCodes.Pop)
                else:
                    cursor.EmitDelegate[zombie_action_type](on_block)
                if return_type == 'System.Boolean':
                    cursor.Emit(OpCodes.Ldc_I4_0)
                cursor.Emit(OpCodes.Br, done)
                cursor.MarkLabel(native_call)
                cursor.Goto(call, MonoMod.Cil.MoveType.After)
                cursor.MarkLabel(done)
        return edit

    guard_plant_death = skip_calls(protect_plants, 'Lawn.Plant', 'Die')
    guard_zombie_death = skip_calls(protect_zombies, 'Lawn.Zombie', 'DieWithLoot')
    guard_kelp_death = skip_calls(protect_zombies, 'Lawn.Zombie', 'DieWithLoot', on_block=release_kelp_target)

    def protect_from_hypnoshroom(il):
        # 魅惑菇已经播放一次性技能。剩下的是转换阵营和成功魅惑的结算。
        start_mind_control = find_calls(il, 'Lawn.Zombie', 'StartMindControlled')[0]
        cursor = MonoMod.Cil.ILCursor(il)
        cursor.Goto(start_mind_control, MonoMod.Cil.MoveType.AfterLabel)
        native_call = cursor.DefineLabel()
        cursor.EmitDelegate[condition_type](protect_zombies)
        cursor.Emit(OpCodes.Brfalse, native_call)
        cursor.Emit(OpCodes.Pop)
        cursor.Emit(OpCodes.Ret)
        cursor.MarkLabel(native_call)

    def protect_from_jalapeno(il):
        prevent_eaten_count(il)
        guard_plant_death(il)

    hooks = []
    try:
        for game_type, method, edit in (
            (Lawn.Zombie, 'EatPlant', protect_from_bite),
            (Lawn.Zombie, 'AnimateChewSound', protect_from_hypnoshroom),
            (Lawn.Projectile, 'CheckForCollision', prevent_plant_health_loss),
            (Lawn.Projectile, 'UpdateLobMotion', prevent_plant_health_loss),
            (Lawn.Zombie, 'SquishAllInSquare', prevent_eaten_count),
            (Lawn.Zombie, 'UpdateZombieJalapenoHead', protect_from_jalapeno),
            (Lawn.Challenge, 'WhackAZombiePlaceGraves', guard_plant_death),
            (Lawn.Plant, 'DoSpecial', skip_calls(protect_plants, 'Lawn.Plant', 'KillAllPlantsNearDoom')),
            (Lawn.Challenge, 'MouseDownWhackAZombie', guard_zombie_death),
            (Lawn.LawnMower, 'MowZombie', skip_calls(protect_zombies, 'Lawn.Zombie', 'DieWithLoot', 'MowDown')),
            (Lawn.Zombie, 'BossBungeeLeave', guard_zombie_death),
            (Lawn.Plant, 'Die', guard_kelp_death),
            (Lawn.Plant, 'UpdateTanglekelp', guard_kelp_death),
        ):
            hooks.append(ILHook(clr.GetClrType(game_type).GetMethod(method), MonoMod.Cil.ILContext.Manipulator(edit)))
    except Exception:
        for hook in reversed(hooks):
            hook.Dispose()
        raise
    return hooks


_invincibility_hooks = _install_invincibility_hooks()


def _install_invisible_zombie_hooks():
    flag_type = System.Func[System.Boolean]
    should_reveal = flag_type(lambda: cheat_option.visibleGhoul)

    def invisible_component_calls(il):
        return [ins for ins in il.Body.Instructions
                if ins.OpCode in (OpCodes.Call, OpCodes.Callvirt)
                and isinstance(ins.Operand, GenericInstanceMethod)
                and ins.Operand.DeclaringType.FullName == 'Lawn.Creative.CreativeLevel'
                and ins.Operand.Name == 'GetComponent'
                and ins.Operand.GenericArguments[0].FullName == 'Lawn.Creative.CSInvisibleZombie']

    def reveal_when_hidden(cursor, component_call, revealed=None):
        # 内置隐形关走分支，创意隐形关顺序执行，汇合后才检查 UI 僵尸。
        visible_branch = component_call.Next
        if visible_branch.OpCode not in (OpCodes.Brfalse, OpCodes.Brfalse_S):
            raise ValueError('Unexpected visibility branch in Zombie.{}'.format(cursor.Method.Name))
        cursor.Goto(visible_branch.Next, MonoMod.Cil.MoveType.AfterLabel)
        cursor.EmitDelegate[flag_type](should_reveal)
        if revealed is not None:
            cursor.Emit(OpCodes.Dup)
            cursor.Emit(OpCodes.Stloc, revealed)
        cursor.Emit(OpCodes.Brtrue, visible_branch.Operand)

    def reveal_body(il):
        body_component, butter_component = invisible_component_calls(il)
        revealed = VariableDefinition(il.Method.Module.TypeSystem.Boolean)
        il.Body.Variables.Add(revealed)
        cursor = MonoMod.Cil.ILCursor(il)
        reveal_when_hidden(cursor, body_component, revealed)

        # 保留植物僵尸的黄油贴图。显形后其余僵尸仅在没有黄油轨道时单独画贴图。
        before_butter_component = list(il.Body.Instructions)[:il.IndexOf(butter_component)]
        zombotany_call = next(ins for ins in reversed(before_butter_component)
                              if ins.OpCode == OpCodes.Call and ins.Operand.Name == 'IsZombotany'
                              and ins.Operand.DeclaringType.FullName == 'Lawn.Zombie')
        butter_branch = butter_component.Next
        if butter_branch.OpCode not in (OpCodes.Brtrue, OpCodes.Brtrue_S):
            raise ValueError('Unexpected butter branch in Zombie.Draw')
        cursor.Goto(butter_branch.Next)
        check_butter_track = cursor.MarkLabel()
        cursor.Goto(zombotany_call.Next.Next)
        cursor.Emit(OpCodes.Ldloc, revealed)
        cursor.Emit(OpCodes.Brtrue, check_butter_track)

    def reveal_shadow(il):
        component_call, = invisible_component_calls(il)
        reveal_when_hidden(MonoMod.Cil.ILCursor(il), component_call)

    zombie = clr.GetClrType(Lawn.Zombie)
    hooks = []
    try:
        for name, edit in (('Draw', reveal_body), ('HasShadow', reveal_shadow)):
            hooks.append(ILHook(zombie.GetMethod(name), MonoMod.Cil.ILContext.Manipulator(edit)))
    except Exception:
        for hook in reversed(hooks):
            hook.Dispose()
        raise
    return hooks


_invisible_zombie_hooks = _install_invisible_zombie_hooks()

# 设置天气
@LawnMod.MonoModUtils.HookTo(Lawn.Board.HasStorm)
def Board__HasStorm(orig, board: Lawn.Board):
    if weather.enabled:
        return weather.storm
    return orig(board)
@LawnMod.MonoModUtils.HookTo(Lawn.Board.HasRain)
def Board__HasRain(orig, board: Lawn.Board):
    if weather.enabled:
        return weather.rain
    return orig(board)

# 去除右侧遮挡
@LawnMod.MonoModUtils.HookTo(Lawn.Board.DrawCoverLayer)
def Board__DrawCoverLayer(orig, board: Lawn.Board, graphics: Sexy.Graphics, theRow: int):
    if not cheat_option.noCover:
        orig(board, graphics, theRow)

def NewGridItemZenTool(plant: Lawn.Plant):
    gridItem = Lawn.GridItem.GetNewGridItem()
    gridItem.mGridItemType = Lawn.GridItemType.ZenTool
    gridItem.mRenderOrder = 800000
    gridItem.mGridX = plant.mPlantCol
    gridItem.mGridY = plant.mRow
    gridItem.mPosX = plant.mX + 40
    gridItem.mPosY = plant.mY + 40
    return gridItem

# 全屏留声机、花肥、杀虫剂
@LawnMod.MonoModUtils.HookTo(Lawn.ZenGarden.MouseDownWithFeedingTool)
def ZenGarden__MouseDownWithFeedingTool(orig, zenGarden: Lawn.ZenGarden, x: int, y: int, theCursorType: Lawn.CursorType, isTouch: bool):
    if cheat_option.diamondZenTools and theCursorType in (Lawn.CursorType.Fertilizer, Lawn.CursorType.BugSpray, Lawn.CursorType.Phonograph):
        for i in range(zenGarden.mBoard.mPlants.Count):
            plant = zenGarden.mBoard.mPlants[i]
            if not plant.mDead and zenGarden.mBoard.GetTopPlantAt(plant.mPlantCol, plant.mRow, Lawn.TopPlant.ZenToolOrder) == plant:
                thePottedPlant = zenGarden.PottedPlantFromIndex(plant.mPottedPlantIndex)
                potPlantNeed = zenGarden.GetPlantsNeed(thePottedPlant)
                if potPlantNeed == Lawn.PottedPlantNeed.Fertilizer and theCursorType == Lawn.CursorType.Fertilizer and zenGarden.mApp.mPlayerInfo.mPurchases[14] > 1000:
                    newGridItem = NewGridItemZenTool(plant)
                    reanimation8 = zenGarden.mApp.AddReanimation(plant.mX, plant.mY, 0, Sexy.TodLib.ReanimationType.ZengardenFertilizer)
                    reanimation8.mLoopType = Sexy.TodLib.ReanimLoopType.PlayOnceAndHold
                    newGridItem.mGridItemReanimID = zenGarden.mApp.ReanimationGetID(reanimation8)
                    newGridItem.mGridItemState = Lawn.GridItemState.ZenToolFertilizer
                    zenGarden.mBoard.mGridItems.Add(newGridItem)
                    zenGarden.mApp.mPlayerInfo.mPurchases[14] -= 1
                elif potPlantNeed == Lawn.PottedPlantNeed.Bugspray and theCursorType == Lawn.CursorType.BugSpray and zenGarden.mApp.mPlayerInfo.mPurchases[15] > 1000:
                    newGridItem = NewGridItemZenTool(plant)
                    reanimation7 = zenGarden.mApp.AddReanimation(plant.mX + 54, plant.mY, 0, Sexy.TodLib.ReanimationType.ZengardenBugspray)
                    reanimation7.mLoopType = Sexy.TodLib.ReanimLoopType.PlayOnceAndHold
                    newGridItem.mGridItemReanimID = zenGarden.mApp.ReanimationGetID(reanimation7)
                    newGridItem.mGridItemState = Lawn.GridItemState.ZenToolBugSpray
                    zenGarden.mBoard.mGridItems.Add(newGridItem)
                    zenGarden.mApp.mPlayerInfo.mPurchases[15] -= 1
                elif potPlantNeed == Lawn.PottedPlantNeed.Phonograph and theCursorType == Lawn.CursorType.Phonograph:
                    newGridItem = NewGridItemZenTool(plant)
                    reanimation6 = zenGarden.mApp.AddReanimation(plant.mX + 20, plant.mY + 34, 0, Sexy.TodLib.ReanimationType.ZengardenPhonograph)
                    reanimation6.mAnimRate = 20.0
                    reanimation6.mLoopType = Sexy.TodLib.ReanimLoopType.Loop
                    newGridItem.mGridItemReanimID = zenGarden.mApp.ReanimationGetID(reanimation6)
                    newGridItem.mGridItemState = Lawn.GridItemState.ZenToolPhonograph
                    zenGarden.mBoard.mGridItems.Add(newGridItem)
        if theCursorType == Lawn.CursorType.Fertilizer:
            zenGarden.mApp.PlayFoley(Sexy.TodLib.FoleyType.Fertilizer)
        elif theCursorType == Lawn.CursorType.BugSpray:
            zenGarden.mApp.PlayFoley(Sexy.TodLib.FoleyType.Bugspray)
        elif theCursorType == Lawn.CursorType.Phonograph:
            zenGarden.mApp.PlayFoley(Sexy.TodLib.FoleyType.Phonograph)
        zenGarden.mBoard.ClearCursor()
    else:
        orig(zenGarden, x, y, theCursorType, isTouch)

# 移除迷雾
@LawnMod.MonoModUtils.HookTo(Lawn.Board.DrawFog)
def Board__DrawFog(orig, board: Lawn.Board, graphics: Sexy.Graphics):
    if not cheat_option.noFog:
        orig(board, graphics)

# 罐子透视
@LawnMod.MonoModUtils.HookTo(Lawn.GridItem.UpdateScaryPot)
def GridItem__UpdateScaryPot(orig, griditem: Lawn.GridItem):
    orig(griditem)
    if cheat_option.transScaryPot:
        griditem.mTransparentCounter = 50

# 砸罐子无间隔
# 挂载较大的鼠标调用者，避免 ScaryPotterMalletPot 被运行时内联后钩子失效。
# 直接开罐可以使 ChallengeState 保持 Normal，因此下一次 MouseHitTest
# 仍能命中罐子，也不会留下无人回收的锤子动画。
# 修复普通关卡无法砸开罐子的问题
@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.MouseDown)
def Challenge__MouseDown(orig, challenge: Lawn.Challenge, x: int, y: int, theClickCount: int, theHitResult: Lawn.HitResult):
    if (
        cheat_option.scaryPotterNoDelay
        and challenge.mApp.IsScaryPotterLevel()
        and challenge.mApp.mGameScene == Lawn.GameScenes.Playing
        and (
            not challenge.mBoard.IsScaryPotterDaveTalking()
            or challenge.mApp.mCrazyDaveMessageIndex == -1
        )
        and theHitResult.mObjectType == Lawn.GameObjectType.ScaryPot
    ):
        challenge.ScaryPotterOpenPot(theHitResult.mObject)
        return True
    handled = orig(challenge, x, y, theClickCount, theHitResult)
    if handled or challenge.mApp.IsScaryPotterLevel():
        return handled

    # 普通关卡的 MouseHitTest 不返回罐子；保留原生命中对象和小游戏操作的优先级。
    board = challenge.mBoard
    if (
        challenge.mApp.mGameScene != Lawn.GameScenes.Playing
        or theClickCount < 0
        or theHitResult.mObjectType != none_of(Lawn.GameObjectType)
        or not board.CanInteractWithBoardButtons()
        or board.mCursorObject.mCursorType not in (Lawn.CursorType.Normal, Lawn.CursorType.Shovel)
        or challenge.mApp.mGameMode in (Lawn.GameMode.ChallengeZenGarden, Lawn.GameMode.TreeOfWisdom)
    ):
        return handled

    # Challenge.MouseDown 的坐标已经过 Camera 转换，只需还原分辨率缩放。
    px, py = int(x * Sexy.Constants.IS), int(y * Sexy.Constants.IS)
    pot = board.GetScaryPotAt(board.PixelToGridX(px, py), board.PixelToGridY(px, py))
    if pot is None:
        return handled
    # 其他小游戏也使用 Challenge 的状态和动画字段，普通关卡直接开罐。
    challenge.ScaryPotterOpenPot(pot)
    return True


# 原生开罐会调用此判定并生成关卡奖励，普通关卡不应按剩余罐子数量判胜。
@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.ScaryPotterIsCompleted)
def Challenge__ScaryPotterIsCompleted(orig, challenge: Lawn.Challenge):
    if not challenge.mApp.IsScaryPotterLevel():
        return False
    return orig(challenge)

# 三线射手不浪费子弹

# 设置子弹偏移量，否则两个叠一起看不清
def ThreePeaterAddProjectile(plant: Lawn.Plant, theRow: int, offset: int):
    projectileType = Lawn.ProjectileType.Pea
    plant.mApp.PlayFoley(Sexy.TodLib.FoleyType.Throw)
    num2 = plant.mY + 10
    num = plant.mX + 45
    if plant.mBoard.GetFlowerPotAt(plant.mPlantCol, plant.mRow) is not None:
        num2 -= 5
    num2 += offset
    projectile = plant.mBoard.AddProjectile(num, num2, plant.mRenderOrder + -1, theRow, projectileType)
    projectile.mDamageRangeFlags = plant.GetDamageRangeFlags(Lawn.PlantWeapon.Primary)
    projectile.mFromPlant = plant.mSeedType

# 不论上下行有无僵尸，都播放射击动画。否则无法射击
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.LaunchThreepeater)
def Plant__LaunchThreepeater(orig, plant: Lawn.Plant):
    if cheat_option.featureThreePeater:
        theRow = plant.mRow - 1
        theRow2 = plant.mRow + 1
        flag = False
        if plant.FindTargetZombie(plant.mRow, Lawn.PlantWeapon.Primary) is not None:
            flag = True
        elif plant.mBoard.RowCanHaveZombies(theRow) and plant.FindTargetZombie(theRow, Lawn.PlantWeapon.Primary) is not None:
            flag = True
        elif plant.mBoard.RowCanHaveZombies(theRow2) and plant.FindTargetZombie(theRow2, Lawn.PlantWeapon.Primary) is not None:
            flag = True
        if flag:
            reanimation = plant.mApp.ReanimationGet(plant.mHeadReanimID)
            reanimation2 = plant.mApp.ReanimationGet(plant.mHeadReanimID2)
            reanimation3 = plant.mApp.ReanimationGet(plant.mHeadReanimID3)
            # if plant.mBoard.RowCanHaveZombies(theRow2):
            reanimation.StartBlend(10)
            reanimation.mLoopType = Sexy.TodLib.ReanimLoopType.PlayOnceAndHold
            reanimation.mAnimRate = 20.0
            reanimation.SetFramesForLayer(Lawn.GlobalMembersReanimIds.ReanimTrackId_anim_shooting1)
            reanimation2.StartBlend(10)
            reanimation2.mLoopType = Sexy.TodLib.ReanimLoopType.PlayOnceAndHold
            reanimation2.mAnimRate = 20.0
            reanimation2.SetFramesForLayer(Lawn.GlobalMembersReanimIds.ReanimTrackId_anim_shooting2)
            # if plant.mBoard.RowCanHaveZombies(theRow):
            reanimation3.StartBlend(10)
            reanimation3.mLoopType = Sexy.TodLib.ReanimLoopType.PlayOnceAndHold
            reanimation3.mAnimRate = 20.0
            reanimation3.SetFramesForLayer(Lawn.GlobalMembersReanimIds.ReanimTrackId_anim_shooting3)
            plant.mShootingCounter = 35
    else:
        orig(plant)

# 1. 三线射手加强：如果上下行不能出僵尸，子弹设置到本行
# 2. 玉米锁黄油
# 3. 机枪射手8颗豌豆
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.UpdateShooting)
def Plant__UpdateShooting(orig, plant: Lawn.Plant):
    if plant.mSeedType == Lawn.SeedType.Threepeater and cheat_option.featureThreePeater:
        if plant.mShootingCounter - 1 == 1:
            theRow = plant.mRow - 1
            theRow2 = plant.mRow + 1
            aLevelRow = 6 if plant.mBoard.StageHas6Rows() else 5
            reanimation = plant.mApp.ReanimationTryToGet(plant.mHeadReanimID)
            reanimation2 = plant.mApp.ReanimationTryToGet(plant.mHeadReanimID2)
            reanimation3 = plant.mApp.ReanimationTryToGet(plant.mHeadReanimID3)
            if reanimation.mLoopType == Sexy.TodLib.ReanimLoopType.PlayOnceAndHold:
                if theRow2 < aLevelRow:
                    plant.Fire(None, theRow2, Lawn.PlantWeapon.Primary)  # type: ignore
                else:
                    ThreePeaterAddProjectile(plant, plant.mRow, 20)
            if reanimation2.mLoopType == Sexy.TodLib.ReanimLoopType.PlayOnceAndHold:
                plant.Fire(None, plant.mRow, Lawn.PlantWeapon.Primary)  # type: ignore
            if reanimation3.mLoopType == Sexy.TodLib.ReanimLoopType.PlayOnceAndHold:
                if theRow >= 0:
                    plant.Fire(None, theRow, Lawn.PlantWeapon.Primary)  # type: ignore
                else:
                    ThreePeaterAddProjectile(plant, plant.mRow, -20)
            plant.mShootingCounter -= 1
            return
    elif plant.mSeedType == Lawn.SeedType.Kernelpult and cheat_option.butterPult:
        plant.mState = Lawn.PlantState.KernelpultButter
    elif plant.mSeedType == Lawn.SeedType.Gatlingpea and cheat_option.doubleGatlingpea:
        if plant.mShootingCounter - 1 in (18, 26, 35, 43, 51, 60, 68, 76):
            plant.Fire(None, plant.mRow, Lawn.PlantWeapon.Primary)  # type: ignore
            plant.mShootingCounter -= 1
            return
    orig(plant)

# 玉米炮投手
@LawnMod.MonoModUtils.HookTo(Lawn.Plant.Fire)
def Plant__Fire(orig, plant: Lawn.Plant, theTargetZombie: Lawn.Zombie, theRow: int, thePlantWeapon: Lawn.PlantWeapon):
    if plant.mSeedType == Lawn.SeedType.Kernelpult and cheat_option.cobPult:
        plant.mApp.PlayFoley(Sexy.TodLib.FoleyType.Throw)
        if thePlantWeapon == Lawn.PlantWeapon.Primary:
            num = plant.mX + 19
            num2 = plant.mY - 37
        else:
            num = plant.mX + 12
            num2 = plant.mY - 56
        if plant.mBoard.GetFlowerPotAt(plant.mPlantCol, plant.mRow) is not None:
            num2 -= 5
        projectile = plant.mBoard.AddProjectile(num, num2, plant.mRenderOrder + -1, theRow, Lawn.ProjectileType.Cobbig)
        projectile.mDamageRangeFlags = plant.GetDamageRangeFlags(thePlantWeapon)
        projectile.mFromPlant = plant.mSeedType
        if theTargetZombie is not None:
            zombieRect = theTargetZombie.GetZombieRect()
            num5 = theTargetZombie.ZombieTargetLeadX(50) - num - 30
            num6 = zombieRect.mY - num2
            if theTargetZombie.mZombiePhase == Lawn.ZombiePhase.DolphinRiding:
                num5 -= 60
            if theTargetZombie.mZombieType == Lawn.ZombieType.Pogo and theTargetZombie.mHasObject:
                num5 -= 60
            if theTargetZombie.mZombiePhase == Lawn.ZombiePhase.SnorkelWalkingInPool:
                num5 -= 40
            if theTargetZombie.mZombieType == Lawn.ZombieType.Boss:
                num6 = plant.mBoard.GridToPixelY(8, plant.mRow) - num2
        else:
            num5 = 700 - num
            num6 = 0
        if num5 < 40:
            num5 = 40
        projectile.mMotionType = Lawn.ProjectileMotion.Lobbed
        num7 = 120
        projectile.mVelX = num5 / num7
        projectile.mVelY = 0
        projectile.mVelZ = -7 + num6 / num7
        projectile.mAccZ = 0.115
    else:
        orig(plant, theTargetZombie, theRow, thePlantWeapon)

# 显示铲子。HasShovel 同时供按钮显示和铲子使用判断调用。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.HasShovel)
def Board__HasShovel(orig, board: Lawn.Board):
    if cheat_option.showShovel:
        return True
    return orig(board)

# 战斗道具的原生绘制和命中共用矩形入口。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.GetShovelButtonRect)
def Board__GetShovelButtonRect(orig, board: Lawn.Board):
    rect = GetCombatToolRects(board).get('shovel')
    if rect is not None:
        return rect
    return orig(board)

@LawnMod.MonoModUtils.HookTo(Lawn.Board.GetZenButtonRect)
def Board__GetZenButtonRect(orig, board: Lawn.Board, object_type: Lawn.GameObjectType):
    if object_type == Lawn.GameObjectType.Glove:
        rect = GetCombatToolRects(board).get('glove')
        if rect is not None:
            return rect
    return orig(board, object_type)

# 技能绘制与原生取消技能的点击共用这两个矩形。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.GetAgaveSkillRect)
def Board__GetAgaveSkillRect(orig, board: Lawn.Board):
    return MovePlantSkillBelowEasyPlace(board, orig(board))

@LawnMod.MonoModUtils.HookTo(Lawn.Board.GetEndoflameSkillRect)
def Board__GetEndoflameSkillRect(orig, board: Lawn.Board):
    return MovePlantSkillBelowEasyPlace(board, orig(board))

# 连续铲子
@LawnMod.MonoModUtils.HookTo(Lawn.Board.MouseDownWithTool)
def Board__MouseDownWithTool(orig, board: Lawn.Board, x: int, y: int, clickCnt: int, cursorType: Lawn.CursorType, posScaled: bool, isTouch: bool):
    orig(board, x, y, clickCnt, cursorType, posScaled, isTouch)
    if cheat_option.shovelNoReset and clickCnt >= 0 and cursorType == Lawn.CursorType.Shovel:
        board.mCursorObject.mCursorType = Lawn.CursorType.Shovel

# 水族馆原生投喂入口：只移除场上脑子数量检查，保留区域、缩放和阳光消耗。
@LawnMod.MonoModUtils.HookTo(Lawn.Challenge.ZombiquariumMouseDown)
def Challenge__ZombiquariumMouseDown(orig, challenge: Lawn.Challenge, x: int, y: int):
    if not cheat_option.zombiquariumNoBrainLimit:
        return orig(challenge, x, y)
    x = int(x * Sexy.Constants.IS)
    y = int(y * Sexy.Constants.IS)
    if x < 80 - Sexy.Constants.BOARD_EXTRA_ROOM or x > 720 or y < 90 or y > 430:
        return
    if challenge.mBoard.TakeSunMoney(5):
        challenge.ZombiquariumDropBrain(x, y)

# 轻松放置：点击处理
@LawnMod.MonoModUtils.HookTo(Lawn.Board.MouseDownInternal)
def Board__MouseDownInternal(orig, board: Lawn.Board, x: int, y: int, theClickCount: int, isTouch: bool):
    # 原生放大选择、放大中及恢复动画期间均由游戏消费点击（包括右键）。
    if placer.is_grid_focus_active(board) or placer.is_grid_focus_selecting(board):
        return orig(board, x, y, theClickCount, isTouch)
    if placer.active and theClickCount < 0:
        placer.active = False
        return
    combat_tool_rects = GetCombatToolRects(board)
    easy_place_rect = combat_tool_rects.get('easy_place')
    if easy_place_rect is not None and easy_place_rect.Contains(x, y) and placer.can_toggle(board):
        placer.toggle()
        return
    if placer.active and theClickCount >= 0 and not IsNativeBattleButtonAt(board, combat_tool_rects, x, y):
        if placer.easyPlaceMode == 'zoom':
            if placer.begin_grid_focus(board):
                # 原生入口接收屏幕坐标，由 HandleGridFocusClick 自己换算一次。
                return orig(board, x, y, theClickCount, isTouch)
            return
        # 没有这一行手机会出问题
        board_x, board_y = board.mCamera.ScreenToBoardReplace(x, y)  # type: ignore
        if placer.try_place(board, board_x, board_y):
            return
    # TAS 按钮点击
    if tas_manager.can_use(board, cheat_option.tasEnabled) and theClickCount >= 0:
        if tas_manager.buttons is not None:
            for i, btn in enumerate(tas_manager.buttons):
                if btn.mX <= x < btn.mX + btn.mWidth and btn.mY <= y < btn.mY + btn.mHeight:  # 必须要这样，不能用IsButtonDown()以及IsMouseOver()，不然手机上按按钮无效
                    tas_manager.run_action(i)
                    return
    orig(board, x, y, theClickCount, isTouch)
    if placer.active and board.mCursorObject.mCursorType not in (Lawn.CursorType.Normal, Lawn.CursorType.Hammer):
        placer.active = False

# 为了让轻松放置UI有卡槽类似的行为，能够被RefreshSeedPacketFromCursor重置
# 能修复一个bug，轻松放置选定状态下，用快捷键选卡槽时轻松放置状态不会重置，导致点击场地后进行轻松放置而不是放置选定卡槽的植物
@LawnMod.MonoModUtils.HookTo(Lawn.Board.RefreshSeedPacketFromCursor)
def Board__RefreshSeedPacketFromCursor(orig, board: Lawn.Board):
    placer.active = False
    orig(board)

@LawnMod.MonoModUtils.HookTo(Lawn.SeedBank.Draw)
def SeedBank__Draw(orig, seedbank: Lawn.SeedBank, g: Sexy.Graphics):
    orig(seedbank, g)
    if cheat_option.showSeedPacketNumbers:
        DrawSeedPacketNumbers(seedbank, g)

# 铲子和手套在 BottomUi 批次绘制，正常战斗中早于场地对象。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.DrawShovel)
def Board__DrawShovel(orig, board: Lawn.Board, g: Sexy.Graphics):
    orig(board, g)
    if placer.easyPlaceEnabled:
        DrawEasyPlaceUI(board, g)

# 垃圾桶。1.3.0 中方法未被内联优化，可直接挂钩。
@LawnMod.MonoModUtils.HookTo(Lawn.Board.HasTrashcan)
def Board__HasTrashcan(orig, board: Lawn.Board):
    if cheat_option.enableTrashcan:
        gamemode = board.mApp.mGameMode
        return gamemode not in (Lawn.GameMode.Upsell, Lawn.GameMode.Intro, Lawn.GameMode.ChallengeZenGarden, Lawn.GameMode.TreeOfWisdom)
    return orig(board)

keybind_handler = KeybindHandler(cheat_option, placer, tas_manager)

# 场地绘制统一钩子
@LawnMod.MonoModUtils.HookTo(Lawn.Board.Draw)
def Board__Draw(orig, board: Lawn.Board, g: Sexy.Graphics):
    keybind_handler.sync_desktop_ime_for_board(board)
    orig(board, g)
    # 进入Board坐标空间
    board.mCamera.ApplyTransform(g)
    if cheat_option.drawPlantHp:
        DrawPlantHpAll(board, g)
    if (board.mApp.mGameMode != Lawn.GameMode.ChallengeZenGarden
            and (cheat_option.drawPlantCooldown or cheat_option.drawSunProductionCooldown)):
        DrawPlantCooldowns(board, g, cheat_option.drawPlantCooldown, cheat_option.drawSunProductionCooldown)
    if cheat_option.drawZombieHp:
        DrawZombieHpAll(board, g)
    if cheat_option.showCraterCooldown:
        DrawCraterCooldowns(board, g)
    if cheat_option.drawSquirrel:
        DrawSquirrel(board, g)
    DrawEasyPlacePortalSelection(board, g)
    board.mCamera.ResetTransform(g)
    # 屏幕坐标空间
    if cheat_option.showWaveInfo:
        DrawWaveInfo(board, g)
    # TAS 按钮和计时
    if tas_manager.can_use(board, cheat_option.tasEnabled):
        DrawTasUI(board, g)

@LawnMod.MonoModUtils.HookTo(Sexy.WidgetManager.SetFocus)
def WidgetManager__SetFocus(orig, widget_manager: Sexy.WidgetManager, widget: Sexy.Widget):
    keybind_handler.set_focus(orig, widget_manager, widget)

@LawnMod.MonoModUtils.HookTo(Sexy.WidgetManager.GotFocus)
def WidgetManager__GotFocus(orig, widget_manager: Sexy.WidgetManager):
    keybind_handler.got_focus(orig, widget_manager)

@LawnMod.MonoModUtils.HookTo(Lawn.Board.KeyDown)
def Board__KeyDown(orig, board: Lawn.Board, theKey: Sexy.KeyCode):
    keybind_handler.key_down(orig, board, theKey)

def _sync_easter_eggs_after_key(orig, widget, theKey, board=None):
    previous = GetEasterEggModes()
    orig(widget, theKey)
    current = GetEasterEggModes()
    changed = tuple(key for key in current if current[key] != previous[key])
    if changed:
        if board is not None and previous['superMowerMode'] and not current['superMowerMode']:
            RestoreNormalMowerAnimation(board)
        sync_reg.push_state(cheat=changed)

@LawnMod.MonoModUtils.HookTo(Lawn.Board.DoTypingCheck)
def Board__DoTypingCheck(orig, board: Lawn.Board, theKey: Sexy.KeyCode):
    _sync_easter_eggs_after_key(orig, board, theKey, board)

@LawnMod.MonoModUtils.HookTo(Lawn.GameSelector.KeyDown)
def GameSelector__KeyDown(orig, selector: Lawn.GameSelector, theKey: Sexy.KeyCode):
    _sync_easter_eggs_after_key(orig, selector, theKey)

@LawnMod.MonoModUtils.HookTo(Lawn.Board.LoadGame)
def Board__LoadGame(orig, board: Lawn.Board, path: str):
    loaded = orig(board, path)
    if loaded:
        ApplyEasterEggModesToBoard(board)
    return loaded

@LawnMod.MonoModUtils.HookTo(Lawn.Board.KeyChar)
def Board__KeyChar(orig, board: Lawn.Board, theChar: Sexy.SexyChar):
    keybind_handler.key_char(orig, board, theChar)
