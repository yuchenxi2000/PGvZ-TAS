"""修改器叠加绘制：血量、冷却、场地提示、轻松放置和 TAS UI。

挂钩注册和 Camera 变换由 hook.py 负责；本模块提供布局和绘制辅助函数。
"""
import clr
import Lawn
import Sexy
import Sexy.TodLib
from System import Array, Object
from pgvz import GridToPixel, SeedTypeNone
from .cheat import cheat_option
from .easy_place_icons import DrawEasyPlaceIcon
from .placer import placer
from .tas import tas_manager


# 显示植物/僵尸血量

ZOMBIE_HP_BAR_THICKNESS = 5
# 潜水僵尸入水时的血条 Y 轴补偿；正数向下。
# 入水动画的可视位置不会写回 GetZombieRect，需要在游戏内调整此值。
SNORKEL_IN_POOL_HP_OFFSET_Y = 90
# 潜水僵尸在水中啃食时会播放上浮动画，但碰撞箱不会跟随动画。
SNORKEL_EATING_IN_POOL_HP_OFFSET_Y = 70
# 海豚僵尸骑士在水中骑行
DOLPHIN_RIDING_HP_OFFSET_Y = 40
# 海豚僵尸骑士在水中行走
DOLPHIN_WALKING_IN_POOL_HP_OFFSET_Y = 60

def DrawPlantHp(plant: Lawn.Plant, g: Sexy.Graphics, marginX: int, offsetY: int, color1, color2):
    if plant.mPlantHealth < plant.mPlantMaxHealth:
        # 一格80x80，画60x5
        numGrid = 2 if plant.mSeedType == Lawn.SeedType.Cobcannon else 1
        totalWidth = 80 * numGrid - 2 * marginX
        x = plant.mX + marginX
        y = plant.mY + offsetY
        hpWidth = totalWidth * plant.mPlantHealth / plant.mPlantMaxHealth
        color_black = Sexy.SexyColor(0, 0, 0, 255).Color
        g.SetColor(color2)
        g.FillRect(x, y, totalWidth, 5)
        g.SetColor(color1)
        g.FillRect(x, y, int(hpWidth), 5)
        g.SetColor(color_black)
        g.DrawRect(x, y, totalWidth, 5)

def DrawPlantHpAll(board: Lawn.Board, g: Sexy.Graphics):
    g.SetColorizeImages(True)
    color1 = Sexy.SexyColor(255, 153, 51, 255).Color  # 橙色
    color2 = Sexy.SexyColor(204, 0, 0, 255).Color  # 深红
    color3 = Sexy.SexyColor(102, 204, 0, 255).Color  # 绿色
    color4 = Sexy.SexyColor(0, 153, 153, 255).Color  # 青色
    NRow = 6 if board.StageHas6Rows() else 5
    NCol = 9
    for gridX in range(NCol):
        for gridY in range(NRow):
            plant = board.GetTopPlantAt(gridX, gridY, Lawn.TopPlant.EatingOrder)
            if plant is None:
                # 只有咖啡豆时 EatingOrder 为空，但咖啡豆仍能被啃食。
                plant = board.GetTopPlantAt(gridX, gridY, Lawn.TopPlant.OnlyFlying)
            if plant is not None:
                if plant.mSeedType != Lawn.SeedType.Cobcannon:
                    DrawPlantHp(plant, g, 10, 60, color1, color2)
                elif gridX == plant.mPlantCol:
                    # 两格查询返回同一门炮，只在左格画；右格有南瓜头时也使用上层血条。
                    if board.GetTopPlantAt(gridX + 1, gridY, Lawn.TopPlant.OnlyPumpkin) is not None:
                        DrawPlantHp(plant, g, 10, 50, color3, color4)
                    else:
                        DrawPlantHp(plant, g, 10, 60, color1, color2)
                plant2 = board.GetTopPlantAt(gridX, gridY, Lawn.TopPlant.CatapultOrder)
                if (plant2 is not None and plant is not plant2
                        and (plant2.mSeedType != Lawn.SeedType.Cobcannon
                             or gridX == plant2.mPlantCol)):
                    DrawPlantHp(plant2, g, 10, 50, color3, color4)
    g.SetColorizeImages(False)


PRODUCTION_COOLDOWN_PLANTS = (
    Lawn.SeedType.Sunflower,
    Lawn.SeedType.Twinsunflower,
    Lawn.SeedType.Sunshroom,
    Lawn.SeedType.SunflowerPea,
    Lawn.SeedType.SunflowerWallnut,
    Lawn.SeedType.Marigold,
)


def ProductionCooldown(plant: Lawn.Plant):
    """用单株生产周期作分母，保留游戏随机缩短的效果。"""
    if (plant.mSeedType not in PRODUCTION_COOLDOWN_PLANTS
            or plant.mLaunchRate <= 0 or plant.mLaunchCounter <= 0):
        return None
    app = plant.mApp
    board = plant.mBoard
    if (not plant.IsInPlay() or app.IsIZombieLevel()
            or app.mGameMode in (Lawn.GameMode.Upsell, Lawn.GameMode.Intro)
            or board.HasLevelAwardDropped()
            or (app.mGameMode == Lawn.GameMode.ChallengeLastStand
                and board.mChallenge.mChallengeState != Lawn.ChallengeState.LastStandOnslaught)):
        return None
    if (plant.mSeedType == Lawn.SeedType.Marigold
            and plant.mState == Lawn.PlantState.MarigoldEnding
            and plant.mStateCountdown <= 0):
        return None
    return min(plant.mLaunchCounter, plant.mLaunchRate), plant.mLaunchRate


def PlantCooldown(plant: Lawn.Plant):
    """返回当前冷却剩余帧和本次冷却总帧数；未冷却时返回 None。"""
    state = plant.mState
    seed_type = plant.mSeedType
    remaining = plant.mStateCountdown
    if remaining <= 0:
        return None
    if seed_type == Lawn.SeedType.Cobcannon and state == Lawn.PlantState.CobcannonArming:
        # 初次种植只需 500 帧；发射后的装填需 3000 帧。
        total = 500 if plant.mTargetX == -1 else 3000
    elif seed_type == Lawn.SeedType.Chomper and state == Lawn.PlantState.ChomperDigesting:
        total = 4000
    elif seed_type == Lawn.SeedType.SuperChomper and state == Lawn.PlantState.ChomperDigesting:
        total = 2500
    elif seed_type == Lawn.SeedType.Potatomine and state == Lawn.PlantState.Notready:
        total = 1500
    elif (seed_type == Lawn.SeedType.Magnetshroom
            and state in (Lawn.PlantState.MagnetshroomSucking,
                          Lawn.PlantState.MagnetshroomCharging)):
        total = 1500
    else:
        return None
    return min(remaining, total), total


def DrawPlantCooldowns(board: Lawn.Board, g: Sexy.Graphics, show_plant: bool, show_sun: bool):
    blue = Sexy.SexyColor(51, 153, 255, 255).Color
    dark_blue = Sexy.SexyColor(0, 51, 153, 255).Color
    black = Sexy.SexyColor(0, 0, 0, 255).Color
    g.SetColorizeImages(True)
    for i in range(board.mPlants.Count):
        plant = board.mPlants[i]
        if plant.mDead:
            continue
        if plant.mSeedType in PRODUCTION_COOLDOWN_PLANTS:
            cooldown = ProductionCooldown(plant) if show_sun else None
        else:
            cooldown = PlantCooldown(plant) if show_plant else None
        if cooldown is None:
            continue
        remaining, total = cooldown
        width = 140 if plant.mSeedType == Lawn.SeedType.Cobcannon else 60
        x = plant.mX + 10
        # 血条位于 Y+50（投掷层）或 Y+60（主植物）；此处留至少 5 像素间距。
        y = plant.mY + 40
        g.SetColor(dark_blue)
        g.FillRect(x, y, width, 5)
        g.SetColor(blue)
        g.FillRect(x, y, int(width * remaining / total), 5)
        g.SetColor(black)
        g.DrawRect(x, y, width, 5)
    g.SetColorizeImages(False)

def DrawZombieHp(zombie: Lawn.Zombie, g: Sexy.Graphics, marginX: int, offsetY: int,
                 color1, color2, color3, color4, max_vertical_height: 'int | None'):
    rect = zombie.GetZombieRect()
    vertical = max_vertical_height is not None
    if vertical:
        height = min(rect.mHeight, max_vertical_height)
        if rect.mWidth <= 0 or height <= 0:
            return
        # DrawRect 包含末端像素，横条连边框实占 6 像素。
        width = ZOMBIE_HP_BAR_THICKNESS + 1
        x = rect.mX + (rect.mWidth - width) // 2
        y = rect.mY + (rect.mHeight - height) // 2
        primary_size = height
    else:
        x = rect.mX + marginX
        y = rect.mY + offsetY + 20
        width, height = rect.mWidth, ZOMBIE_HP_BAR_THICKNESS
        primary_size = width
        # 横向血条按特殊状态修正 Y 轴偏移，使位置和视觉一致。
        if zombie.mZombieType == Lawn.ZombieType.Snorkel:
            if zombie.mInPool and zombie.mIsEating:
                y += SNORKEL_EATING_IN_POOL_HP_OFFSET_Y
            elif zombie.mZombiePhase == Lawn.ZombiePhase.SnorkelIntoPool or zombie.mInPool:
                y += SNORKEL_IN_POOL_HP_OFFSET_Y
        elif zombie.mZombieType == Lawn.ZombieType.DolphinRider:
            if zombie.mZombiePhase == Lawn.ZombiePhase.DolphinWalkingInPool:
                y += DOLPHIN_WALKING_IN_POOL_HP_OFFSET_Y
            elif zombie.mZombiePhase == Lawn.ZombiePhase.DolphinRiding:
                y += DOLPHIN_RIDING_HP_OFFSET_Y

    # 无盾僵尸也可能保留 mHasShield，盾牌血量上限为正才有第二条。
    dual_vertical = vertical and zombie.mHasShield and zombie.mShieldMaxHealth > 0
    secondary_size = primary_size
    if dual_vertical:
        secondary_size = height // 2
        primary_size = height - secondary_size

    primary_length = None
    secondary_length = None
    # 画头盔/本体
    if zombie.mHasHead and zombie.mBodyHealth < zombie.mBodyMaxHealth:
        # 考虑血量临界值
        if zombie.CanLoseBodyParts():
            threshold = int(zombie.mBodyMaxHealth / 3)
        else:
            threshold = 0
        body_health = zombie.mBodyHealth - threshold
        primary_length = max(0, primary_size * body_health / (zombie.mBodyMaxHealth - threshold))
    if zombie.mHasHelm and zombie.mHelmHealth < zombie.mHelmMaxHealth:
        if not vertical and zombie.mZombieType == Lawn.ZombieType.Monk:
            secondary_length = secondary_size * zombie.mHelmHealth / zombie.mHelmMaxHealth
        else:
            primary_length = primary_size * zombie.mHelmHealth / zombie.mHelmMaxHealth
    # 画飞行物
    if zombie.IsFlying() and zombie.mFlyingHealth < zombie.mFlyingMaxHealth:
        primary_length = primary_size * zombie.mFlyingHealth / zombie.mFlyingMaxHealth
    # 铁网门、梯子等护具用第二条血条。
    if zombie.mHasShield and zombie.mShieldHealth < zombie.mShieldMaxHealth:
        secondary_length = secondary_size * zombie.mShieldHealth / zombie.mShieldMaxHealth
    if primary_length is None and secondary_length is None:
        return
    if dual_vertical:
        if primary_length is None:
            primary_length = primary_size
        if secondary_length is None:
            secondary_length = secondary_size

    bars = ((primary_length, primary_size, color1, color2),
            (secondary_length, secondary_size, color3, color4))
    black = Sexy.SexyColor(0, 0, 0, 255).Color
    for index, (length, size, color, background) in enumerate(bars):
        if length is None:
            continue
        length = int(length)
        if vertical:
            bar_height = size
            if bar_height == 0:
                continue
            bar_y = y + secondary_size if dual_vertical and index == 0 else y
            fill = (x, bar_y + bar_height - length, width, length)
        else:
            bar_height = height
            bar_y = y + index * 2 * height
            fill = (x, bar_y, length, height)
        g.SetColor(background)
        g.FillRect(x, bar_y, width, bar_height)
        g.SetColor(color)
        g.FillRect(*fill)
        if not vertical:
            g.SetColor(black)
            g.DrawRect(x, bar_y, width, height)
    if vertical and height > 2:
        g.SetColor(black)
        g.DrawRect(x, y, width - 1, height - 1)

selectZbList = [
    Lawn.ZombieType.Football,
    Lawn.ZombieType.Zamboni,
    Lawn.ZombieType.Gargantuar,
    Lawn.ZombieType.RedeyeGargantuar,
    Lawn.ZombieType.TallnutHead,
    Lawn.ZombieType.RobotTitan,
    Lawn.ZombieType.RedeyeRobotTitan,
    Lawn.ZombieType.Monk,
    Lawn.ZombieType.FootballPremium,
]

def DrawZombieHpAll(board: Lawn.Board, g: Sexy.Graphics):
    max_vertical_height = None
    if cheat_option.verticalZombieHp:
        grid = Sexy.Constants.New
        if board.StageHasRoof() or board.StageHas6Rows():
            max_vertical_height = grid.Board_GridCellSizeY_6Rows
        else:
            max_vertical_height = grid.Board_GridCellSizeY_5Rows
    g.SetColorizeImages(True)
    color5 = Sexy.SexyColor(255, 51, 255, 255).Color
    color6 = Sexy.SexyColor(127, 0, 255, 255).Color
    color7 = Sexy.SexyColor(255, 0, 127, 255).Color
    color8 = Sexy.SexyColor(153, 0, 76, 255).Color
    mind_color1 = Sexy.SexyColor(51, 204, 102, 255).Color
    mind_color2 = Sexy.SexyColor(0, 102, 51, 255).Color
    mind_color3 = Sexy.SexyColor(51, 204, 255, 255).Color
    mind_color4 = Sexy.SexyColor(0, 102, 153, 255).Color
    for i in range(board.mZombies.Count):
        zombie = board.mZombies[i]
        if not zombie.mHasHead or zombie.IsDeadOrDying():
            continue
        # 只显示精英怪
        if cheat_option.selectZombieHp and zombie.mZombieType not in selectZbList:
            continue
        if zombie.mMindControlled:
            DrawZombieHp(zombie, g, 0, 0, mind_color1, mind_color2, mind_color3, mind_color4, max_vertical_height)
        else:
            DrawZombieHp(zombie, g, 0, 0, color5, color6, color7, color8, max_vertical_height)
    g.SetColorizeImages(False)

CRATER_COOLDOWN_BAR_WIDTH = 60
CRATER_COOLDOWN_BAR_HEIGHT = 5

def DrawCraterCooldowns(board: Lawn.Board, g: Sexy.Graphics):
    bar_color = Sexy.SexyColor(192, 192, 192, 255).Color
    bar_background = Sexy.SexyColor(128, 128, 128, 255).Color
    max_counter = Lawn.GameConstants.CRATER_TIME

    for i in range(board.mGridItems.Count):
        crater = board.mGridItems[i]
        if (
            crater.mDead
            or crater.mGridItemType != Lawn.GridItemType.Crater
            or crater.mGridItemCounter <= 0
        ):
            continue
        grid_x, grid_y = GridToPixel(board, (crater.mGridX, crater.mGridY))
        bar_x = grid_x + 10
        bar_y = grid_y + 65
        remaining = min(crater.mGridItemCounter, max_counter)
        remaining_width = int(CRATER_COOLDOWN_BAR_WIDTH * remaining / max_counter)

        g.SetColorizeImages(True)
        g.SetColor(bar_background)
        g.FillRect(bar_x, bar_y, CRATER_COOLDOWN_BAR_WIDTH, CRATER_COOLDOWN_BAR_HEIGHT)
        g.SetColor(bar_color)
        g.FillRect(bar_x, bar_y, remaining_width, CRATER_COOLDOWN_BAR_HEIGHT)
        color_black = Sexy.SexyColor(0, 0, 0, 255).Color
        g.SetColor(color_black)
        g.DrawRect(bar_x, bar_y, CRATER_COOLDOWN_BAR_WIDTH, CRATER_COOLDOWN_BAR_HEIGHT)
        g.SetColorizeImages(False)

COMBAT_TOOL_GAP = 6

def _is_battle_ui_scene(board: Lawn.Board):
    return board.mApp.mGameScene == Lawn.GameScenes.Playing and board.mApp.mGameMode not in (
        Lawn.GameMode.ChallengeZenGarden, Lawn.GameMode.TreeOfWisdom,
        Lawn.GameMode.Upsell, Lawn.GameMode.Intro,
    )

def _layout_combat_tool_row(rects, tools, left, right, y, width, height):
    if not tools:
        return
    span = sum(end - start for _, start, end in tools)
    gap_count = len(tools) - 1
    gap = COMBAT_TOOL_GAP
    if gap_count:
        gap = min(gap, (right - left - span) // gap_count)
    x = (left + right - span - gap * gap_count) // 2
    for tool, start, end in tools:
        rects[tool] = Sexy.TRect(x - start, y, width, height)
        x += end - start + gap

def GetCombatToolRects(board: Lawn.Board):
    rects = {}
    if not _is_battle_ui_scene(board):
        return rects

    images = Sexy.AtlasResources
    constants = Sexy.Constants
    base = images.IMAGE_SHOVELBANK_ZEN
    width, height = base.mWidth, base.mHeight
    offset = constants.Board_Offset_AspectRatio_Correction
    glove_offset = constants.ZenGardenButton_Glove_Offset
    y = max(constants.UIShovelButtonPosition.Y, -glove_offset.Y)
    tutorial = board.mCutScene.IsInShovelTutorial()
    tools = []
    # 图标可伸出底座，拿起道具后也保留其绘制宽度。
    if not tutorial and board.IsCombatToolVisible(Lawn.GameObjectType.Shovel):
        tools.append(('shovel', -7, max(width, images.IMAGE_SHOVEL_PLANTGIRL.mWidth - 7)))
    if not tutorial and board.IsCombatToolVisible(Lawn.GameObjectType.Glove):
        glove_x = glove_offset.X
        tools.append(('glove', min(0, glove_x), max(width, glove_x + images.IMAGE_GLOVE_PLANTGIRL.mWidth)))
    easy_place = placer.easyPlaceEnabled and not placer.is_grid_focus_active(board)

    if board.mApp.mPlayerInfo.mClassicSeedChooser:
        seed_bank = board.mSeedBank
        if easy_place:
            rects['easy_place'] = Sexy.TRect((seed_bank.mX - offset - width) // 2, y, width, height)
        left = seed_bank.mX + seed_bank.mWidth
        if board.mApp.IsSlotMachineLevel() or board.mApp.IsSquirrelLevel():
            left = max(left, 600)  # 与原生铲子位置一起避开特殊玩法的上方界面。
        _layout_combat_tool_row(rects, tools, left, board.mMenuButton.mX, y, width, height)
        return rects

    # 预留阳光栏和进度条，避免传送带和进度条显示状态影响道具位置。
    left = constants.UISunBankPositionX - offset + images.IMAGE_DAN_SUNBANK.mWidth
    right = constants.UIProgressMeterPosition.X - offset
    if easy_place and (tutorial or len(tools) == 2):
        # 旗帜从进度条右缘前 10 像素起绘，图块可向右伸出。
        meter_end = right + images.IMAGE_FLAGMETER.GetCelWidth() + images.IMAGE_FLAGMETERPARTS.GetCelWidth() - 10
        rects['easy_place'] = Sexy.TRect((meter_end + board.mMenuButton.mX - width) // 2, y, width, height)
    elif easy_place:
        tools.append(('easy_place', 0, width))
    _layout_combat_tool_row(rects, tools, left, right, y, width, height)
    return rects

def MovePlantSkillBelowEasyPlace(board: Lawn.Board, skill_rect: Sexy.TRect):
    if board.mApp.mPlayerInfo.mClassicSeedChooser and placer.easyPlaceEnabled:
        easy_place = GetCombatToolRects(board).get('easy_place')
        if easy_place is not None:
            skill_rect.mY = easy_place.mY + easy_place.mHeight + COMBAT_TOOL_GAP
    return skill_rect

def IsNativeBattleButtonAt(board: Lawn.Board, rects, x: int, y: int):
    for button in (board.mMenuButton, board.mPauseButton, board.mAccelerateButton, board.mStoreButton):
        if (button is not None and not button.mBtnNoDraw
                and button.mX <= x < button.mX + button.mWidth and button.mY <= y < button.mY + button.mHeight):
            return True
    for tool, object_type in (('shovel', Lawn.GameObjectType.Shovel), ('glove', Lawn.GameObjectType.Glove)):
        rect = rects.get(tool)
        if rect is None and board.IsCombatToolVisible(object_type):
            # 铲子教学时仍按原生矩形交互。
            if tool == 'shovel':
                rect = board.GetShovelButtonRect()
            else:
                rect = board.GetZenButtonRect(object_type)
        if rect is not None and rect.Contains(x, y):
            return True
    if board.mApp.mPlayerInfo.mClassicSeedChooser and 'easy_place' in rects:
        if (board.mAgaveSkillDrawType != 0 and board.CanCancelAgaveSkill()
                and board.GetAgaveSkillRect().Contains(x, y)):
            return True
        if (board.mEndoflameSkillDrawType != 0 and board.CanCancelEndoflameSkill()
                and board.GetEndoflameSkillRect().Contains(x, y)):
            return True
    return board.mSeedBank.MouseHitTest(x, y, clr.Reference[Lawn.HitResult]())

def DrawEasyPlaceUI(board: Lawn.Board, g: Sexy.Graphics):
    rect = GetCombatToolRects(board).get('easy_place')
    if rect is None:
        return

    g.DrawImage(Sexy.AtlasResources.IMAGE_SHOVELBANK_ZEN, rect.mX, rect.mY)
    DrawEasyPlaceIcon(board, g, rect, placer)

def DrawEasyPlacePortalSelection(board: Lawn.Board, g: Sexy.Graphics):
    if (not placer.easyPlaceEnabled or placer.easyPlaceMode != 'portal'
            or not placer.portal_placer.isSelected() or not _is_battle_ui_scene(board)
            or placer.is_grid_focus_active(board)):
        return
    g.SetColorizeImages(True)
    g.SetColor(Sexy.SexyColor(255, 0, 0).Color)
    g.DrawRect(placer.portal_placer.select_portal_rect)
    g.SetColorizeImages(False)

def DrawSeedPacketNumbers(seedbank: Lawn.SeedBank, g: Sexy.Graphics):
    board = seedbank.mBoard
    app = board.mApp
    if app.mGameScene != Lawn.GameScenes.Playing or app.IsSlotMachineLevel():
        return
    if board.mCutScene is not None and board.mCutScene.IsBeforePreloading():
        return

    classic = app.mPlayerInfo.mClassicSeedChooser
    conveyor = board.HasConveyorBeltSeedBank()
    # SeedBank.Draw 返回时保留种子栏坐标，但已清除原生传送带裁剪。
    previous_clip = g.GetClipRect()
    if conveyor:
        if classic:
            width = Sexy.AtlasResources.IMAGE_CLASSIC_CONVEYORBELT.GetCelWidth() - 1
            g.ClipRect(90, 0, width, Sexy.Constants.BOARD_HEIGHT)
        else:
            g.ClipRect(Sexy.Constants.ConveyorBeltClipRect)
    font = Sexy.Resources.FONT_DWARVENTODCRAFT12
    shadow_color = Sexy.SexyColor(0, 0, 0, 220)
    text_color = Sexy.SexyColor(255, 255, 255)
    justification = Sexy.TodLib.DrawStringJustification.LeftVerticalMiddle
    try:
        for i in range(seedbank.mNumPackets):
            packet = seedbank.mSeedPackets[i]
            if packet.mPacketType == SeedTypeNone or not packet.BeginDraw(g):
                continue
            try:
                text = str(packet.mIndex + 1)
                x = 3 + packet.mClassicOffsetX if classic else 3
                y = 0 if classic else packet.mOffsetY
                Sexy.TodLib.TodCommon.TodDrawString(g, text, x + 1, y + 1, font, shadow_color, justification)
                Sexy.TodLib.TodCommon.TodDrawString(g, text, x, y, font, text_color, justification)
            finally:
                packet.EndDraw(g)
    finally:
        if conveyor:
            g.mClipRect = previous_clip

_translate_level_name = clr.GetClrType(Lawn.Board).Assembly.GetType(
    'Sexy.TodLib.TodStringFile'
).GetMethod('TodStringTranslate')

MOBILE_WAVE_INFO_HEIGHT = 66


def _desktop_wave_info_position(board, g, meter_width, text_width):
    constants = Sexy.Constants
    coin_bank = Sexy.AtlasResources.IMAGE_COINBANK
    coin_x = constants.UICoinBankPosition.X
    if board.mApp.mCrazyDaveState != Lawn.CrazyDaveState.Off:
        coin_x = 150 - board.mX
    elif board.mApp.IsSlotMachineLevel():
        coin_x -= 50
    coin_right = coin_x + coin_bank.mWidth
    coin_top = constants.UICoinBankPosition.Y - coin_bank.mHeight - 1

    # DrawLevel 将关卡名靠右对齐到进度条左端前 7 像素。
    meter_left = 800 - meter_width
    level_name = board.mLevelStr or ''
    if len(level_name) >= 3 and level_name.startswith('['):
        level_name = _translate_level_name.Invoke(None, Array[Object]([level_name]))
    level_left = meter_left - 7 - Sexy.Resources.FONT_HOUSEOFTERROR16.StringWidth(level_name)
    available_width = level_left - coin_right - 16
    if available_width >= text_width * 0.75:
        return (coin_right + level_left) // 2, coin_top + 4, available_width, False

    # 裁剪矩形使用屏幕坐标，换算成钱栏使用的 Board 局部坐标。
    left_edge = max(0, g.GetClipRect().mX) - g.mTransX
    available_width = coin_x - left_edge - 16
    return (left_edge + coin_x) // 2, coin_top, available_width, True


def DrawWaveInfo(board: Lawn.Board, g: Sexy.Graphics):
    if not board.HasProgressMeter():
        return
    constants = Sexy.Constants
    font = Sexy.Resources.FONT_DWARVENTODCRAFT12
    wave_text = f'Wave: {board.mCurrentWave}/{board.mNumWaves}'
    countdown = str(board.mZombieCountDown) if board.mZombieCountDown > 0 else '--'
    huge_countdown = str(board.mHugeWaveCountDown) if board.mHugeWaveCountDown > 0 else '--'
    countdown_text = f'CD: {countdown}'
    huge_text = f'Huge: {huge_countdown}'
    if board.mApp.mPlayerInfo.mClassicSeedChooser:
        meter = Sexy.AtlasResources.IMAGE_FLAGMETER
        lines = (wave_text, f'{countdown_text} | {huge_text}')
        line_gap = 16
        justify = Sexy.TodLib.DrawStringJustification.Center
        text_width = max(font.StringWidth(line) for line in lines)
        x, y, available_width, use_left = _desktop_wave_info_position(board, g, meter.GetCelWidth(), text_width)
        if use_left:
            lines = (wave_text, countdown_text, huge_text)
            line_gap = 14
            text_width = max(font.StringWidth(line) for line in lines)
    else:
        # 关卡名右侧的空白区。波数至少按两位测宽，避免短关卡切换大波倒计时时字号跳变。
        lines = (wave_text, countdown_text, huge_text)
        line_gap = 20
        justify = Sexy.TodLib.DrawStringJustification.Right
        offset = constants.Board_Offset_AspectRatio_Correction
        x = board.mWidth - offset - 10
        y = board.mHeight - MOBILE_WAVE_INFO_HEIGHT
        level_right = constants.UILevelPosition.X - offset
        available_width = x - level_right - 8
        max_wave = f'Wave: {board.mNumWaves:02d}/{board.mNumWaves:02d}'
        text_width = max(font.StringWidth(line) for line in (max_wave, countdown_text, huge_text))

    if available_width <= 0:
        return
    scale = min(1.0, available_width / text_width)

    g.SetColorizeImages(True)
    color = Sexy.SexyColor(255, 255, 255)
    for line in lines:
        Sexy.TodLib.TodCommon.TodDrawString(g, line, x, y, font, color, justify, scale)
        y += line_gap
    g.SetColorizeImages(False)

def DrawSquirrel(board: Lawn.Board, g: Sexy.Graphics):
    if board.mApp.mGameMode == Lawn.GameMode.ChallengeSquirrel:
        g.SetColorizeImages(True)
        for i in range(board.mGridItems.Count):
            gridItem = board.mGridItems[i]
            if not gridItem.mDead and gridItem.mGridItemType == Lawn.GridItemType.Squirrel:
                if gridItem.mGridItemState == Lawn.GridItemState.SquirrelZombie:
                    color = Sexy.SexyColor(255, 51, 255, 255).Color
                else:
                    color = Sexy.SexyColor(204, 0, 0, 255).Color  # 深红
                g.SetColor(color)
                mX, mY = GridToPixel(board, (gridItem.mGridX, gridItem.mGridY))
                margin = 10
                g.DrawRect(Sexy.TRect(mX + margin, mY + margin, 80 - 2 * margin, 100 - 2 * margin))
        g.SetColorizeImages(False)

# TAS 按钮和计时 — 右下角
def DrawTasUI(board: Lawn.Board, g: Sexy.Graphics):
    buttons = tas_manager.buttons
    if buttons is None:
        button_height = Sexy.AtlasResources.IMAGE_BUTTON_LEFT.mHeight
        buttons = []
        for i, label in enumerate(tas_manager.ACTION_LABELS):
            button = Lawn.GameButton(9000 + i, board)
            button.mDrawStoneButton = True
            button.SetLabel(label)
            button.Resize(0, 0, 70, button_height)
            buttons.append(button)
        tas_manager.buttons = buttons

    bottom = board.mHeight
    if board.mApp.mPlayerInfo.mClassicSeedChooser:
        meter_height = Sexy.AtlasResources.IMAGE_FLAGMETER.GetCelHeight()
        bottom = min(bottom, Sexy.Constants.BOARD_HEIGHT - meter_height)
    elif cheat_option.showWaveInfo and board.HasProgressMeter():
        bottom -= MOBILE_WAVE_INFO_HEIGHT
    time_y = bottom - 30
    gap = 2
    button_height = buttons[0].mHeight
    total_height = button_height * len(buttons) + gap * (len(buttons) - 1)
    button_x = board.mWidth - 200
    button_top = time_y - total_height
    for i, button in enumerate(buttons):
        button.Resize(button_x, button_top + i * (button_height + gap), 70, button_height)
        button.Update()
        button.Draw(g)

    font = Sexy.Resources.FONT_DWARVENTODCRAFT12
    color = Sexy.SexyColor(255, 255, 255)
    text = f't: {board.mMainCounter / 100:.2f}'
    time_x = board.mWidth - 120
    Sexy.TodLib.TodCommon.TodDrawString(g, text, time_x, time_y, font, color, Sexy.TodLib.DrawStringJustification.Right)
