"""轻松放置按钮在主线程读取放置器状态并绘制原生图标。"""
import Lawn
import Sexy
from System import Enum
from pgvz import SeedTypeNone


# 缓存植物预览的可见范围，使用 mInvScale 换算后的逻辑像素，四周留少量余量。
_PLANT_ICON_BOUNDS = {
    Lawn.SeedType.HypnoCattail: (42, 16, 94, 121),
    Lawn.SeedType.SunflowerPea: (36, 22, 112, 104),
    Lawn.SeedType.PeaWallnut: (52, 22, 100, 109),
    Lawn.SeedType.SunflowerWallnut: (36, 24, 116, 107),
    Lawn.SeedType.IceWallnut: (29, 21, 65, 75),
}
_GRID_ITEM_IMAGES = {
    Lawn.GridItemType.Gravestone: 'IMAGE_TOMBSTONES',
    Lawn.GridItemType.Crater: 'IMAGE_CRATER',
    Lawn.GridItemType.Ladder: 'IMAGE_REANIM_ZOMBIE_LADDER_5',
    Lawn.GridItemType.Talisman: 'IMAGE_REANIM_ZOMBIE_TALISMAN_OVERDUE_SOULS',
    Lawn.GridItemType.TalismanMove: 'IMAGE_REANIM_ZOMBIE_TALISMAN_FIVE_GHOSTS_LUCK_MONEY',
    Lawn.GridItemType.PortalCircle: 'IMAGE_REANIM_PORTAL_CIRCLE_OUTER',
    Lawn.GridItemType.PortalSquare: 'IMAGE_REANIM_PORTAL_SQUARE_GLOW',
}
_COIN_IMAGES = {
    Lawn.CoinType.Silver: 'IMAGE_REANIM_COIN_SILVER_DOLLAR',
    Lawn.CoinType.Gold: 'IMAGE_REANIM_COIN_GOLD_DOLLAR',
    Lawn.CoinType.Diamond: 'IMAGE_REANIM_DIAMOND',
    Lawn.CoinType.FinalSeedPacket: 'IMAGE_STORE_PACKETUPGRADE',
    Lawn.CoinType.Trophy: 'IMAGE_TROPHY_HI_RES',
    Lawn.CoinType.Shovel: 'IMAGE_SHOVEL_HI_RES',
    Lawn.CoinType.Almanac: 'IMAGE_ALMANAC',
    Lawn.CoinType.Carkeys: 'IMAGE_CARKEYS',
    Lawn.CoinType.WateringCan: 'IMAGE_REANIM_ZENGARDEN_WATERINGCAN1',
    Lawn.CoinType.Taco: 'IMAGE_TACO',
    Lawn.CoinType.PresentPlant: 'IMAGE_PRESENT',
    Lawn.CoinType.AwardMoneyBag: 'IMAGE_MONEYBAG_HI_RES',
    Lawn.CoinType.AwardPresent: 'IMAGE_PRESENT',
    Lawn.CoinType.AwardBagDiamond: 'IMAGE_MONEYBAG_HI_RES',
    Lawn.CoinType.Chocolate: 'IMAGE_CHOCOLATE',
    Lawn.CoinType.AwardChocolate: 'IMAGE_CHOCOLATE',
    Lawn.CoinType.PresentMinigames: 'IMAGE_PRESENT',
    Lawn.CoinType.PresentPuzzleMode: 'IMAGE_PRESENT',
    Lawn.CoinType.Bacon: 'IMAGE_BACON',
    Lawn.CoinType.Award10PottedPlants: 'IMAGE_PRESENT',
}
_COIN_RESOURCE_IMAGES = {
    Lawn.CoinType.Note: 'IMAGE_ZOMBIE_NOTE_SMALL',
    Lawn.CoinType.AwardSliverSunflower: 'IMAGE_SUNFLOWER_TROPHY_1',
    Lawn.CoinType.AwardGoldSunflower: 'IMAGE_SUNFLOWER_TROPHY_2',
}
_SUN_SIZES = {
    Lawn.CoinType.Tinysun: 24,
    Lawn.CoinType.Smallsun: 36,
    Lawn.CoinType.Sun: 48,
    Lawn.CoinType.Largesun: 58,
}


def _draw_image(g, rect, image, cel=0, size=58, source=None, x_offset=0):
    if image is None:
        return
    src = image.GetCelRect(cel) if source is None else source
    scale = min(min(size, rect.mWidth) / src.mWidth, min(size, rect.mHeight) / src.mHeight)
    width = max(1, round(src.mWidth * scale))
    height = max(1, round(src.mHeight * scale))
    x = rect.mX + (rect.mWidth - width) // 2 + x_offset
    y = rect.mY + (rect.mHeight - height) // 2
    g.DrawImage(image, Sexy.TRect(x, y, width, height), src)


def _draw_packet(board, g, rect, seed_type, imitate=False):
    if seed_type == SeedTypeNone:
        return
    width = Sexy.Constants.SMALL_SEEDPACKET_WIDTH
    height = Sexy.Constants.SMALL_SEEDPACKET_HEIGHT
    x = rect.mX + (rect.mWidth - width) // 2
    y = rect.mY + (rect.mHeight - height) // 2
    # 混种和魅惑香蒲没有独立的小卡图块，用空卡面配上游戏缓存的植物预览。
    bounds = _PLANT_ICON_BOUNDS.get(seed_type)
    if bounds is not None:
        atlas = Sexy.Resources.IMAGE_SEEDPACKETS
        # 机枪射手和模仿者的立绘由游戏另外绘制，图集中留有紫底和灰底。
        cel = 48 if imitate else int(Lawn.SeedType.Gatlingpea)
        g.DrawImageCel(atlas, x, y - atlas.GetCelHeight() // 2, cel)
        image = board.mApp.mReanimatorCache.mPlantImages[int(seed_type)]
        scale = float(Sexy.Constants.S)
        source = Sexy.TRect(*(round(coord * scale) for coord in bounds))
        inner = Sexy.TRect(x + 6, y + 4, width - 12, height - 8)
        _draw_image(g, inner, image, size=width, source=source)
        return

    imitater_type = seed_type if imitate else SeedTypeNone
    packet_type = Lawn.SeedType.Imitater if imitate else seed_type
    graphics = Sexy.Graphics.GetNew(g)
    try:
        graphics.SetScale(1.0)
        grayness = 200 if g.GetColorizeImages() else 255
        Lawn.SeedPacket.DrawSmallSeedPacket(
            graphics, float(x), float(y), packet_type, imitater_type, 0.0, grayness,
            False, False, True, False, False,
        )
    finally:
        graphics.PrepareForReuse()
        if g.IsHardWareClipping():
            g.HardwareClip()


def _draw_grid_item(board, g, rect, placer):
    item = placer.gridItemType
    if item == Lawn.GridItemType.Rake:
        if board.mApp.mPlayerInfo.mClassicSeedChooser:
            image = Sexy.Resources.IMAGE_CLASSIC_SEEDPACKET_ZORROSE
        else:
            image = Sexy.AtlasResources.IMAGE_SEEDPACKET_ZORROSE
        x = rect.mX + (rect.mWidth - image.mWidth) // 2
        y = rect.mY + (rect.mHeight - image.mHeight) // 2
        g.DrawImage(image, x, y)
        return
    if item == Lawn.GridItemType.ScaryPot:
        image = Sexy.Resources.IMAGE_SCARY_POT
        appearance = int(placer.scaryPotAppearance) - int(Lawn.GridItemState.ScaryPotQuestion)
        if not 0 <= appearance < image.mNumCols:
            appearance = 0
        _draw_image(g, rect, image, image.mNumCols + appearance)
        return
    name = _GRID_ITEM_IMAGES.get(item)
    if name is not None:
        image = getattr(Sexy.AtlasResources, name)
        cel = image.mNumCols * 2 if item == Lawn.GridItemType.Gravestone else 0
        _draw_image(g, rect, image, cel)


def _draw_coin(board, g, rect, placer):
    coin = placer.coinType
    sun_size = _SUN_SIZES.get(coin)
    if sun_size is not None:
        images = Sexy.AtlasResources
        _draw_image(g, rect, images.IMAGE_REANIM_SUN3, size=sun_size)
        _draw_image(g, rect, images.IMAGE_REANIM_SUN2, size=round(sun_size * 0.68))
        _draw_image(g, rect, images.IMAGE_REANIM_SUN1, size=round(sun_size * 0.31))
        return
    if coin == Lawn.CoinType.UsableSeedPacket:
        _draw_packet(board, g, rect, placer.seedType)
        return
    if (coin == Lawn.CoinType.FinalSeedPacket and board.mApp.IsFirstTimeAdventureMode()
            and board.mLevel <= 50):
        seed_type = board.mApp.GetAwardSeedForLevel(board.mLevel)
        if seed_type != SeedTypeNone:
            _draw_packet(board, g, rect, seed_type)
            return
    name = _COIN_RESOURCE_IMAGES.get(coin)
    if name is not None:
        _draw_image(g, rect, getattr(Sexy.Resources, name))
        return
    name = _COIN_IMAGES.get(coin)
    if name is not None:
        _draw_image(g, rect, getattr(Sexy.AtlasResources, name))


def _draw_ice(g, rect):
    images = Sexy.AtlasResources
    ice, cap = images.IMAGE_ICE, images.IMAGE_ICE_CAP
    x = rect.mX + (rect.mWidth - 58) // 2
    y = rect.mY + (rect.mHeight - 34) // 2
    # Board.DrawIce 从前缘右侧 8 像素拼接冰面。图标按约一半缩放。
    g.DrawImage(ice, Sexy.TRect(x + 4, y, 54, 34),
                Sexy.TRect(ice.mWidth - 108, 0, 108, ice.mHeight))
    g.DrawImage(cap, x, y, cap.mWidth // 2, 34)


def DrawEasyPlaceIcon(board: Lawn.Board, g: Sexy.Graphics, rect: Sexy.TRect, placer):
    mode = placer.easyPlaceMode
    images = Sexy.AtlasResources
    old_color = g.GetColor()
    old_colorize = g.GetColorizeImages()
    g.SetColorizeImages(placer.active)
    if placer.active:
        g.SetColor(Sexy.SexyColor(200, 200, 200).Color)
    try:
        if mode == 'plant':
            _draw_packet(board, g, rect, placer.seedType, placer.imitater)
        elif mode == 'zombie':
            flag = Lawn.SeedType.MindControlledCardFlag if placer.mindCtrl else Lawn.SeedType.ZombieCardFlag
            seed_type = Enum.ToObject(Lawn.SeedType, int(flag) | int(placer.zombieType))
            _draw_packet(board, g, rect, seed_type)
        elif mode == 'griditem':
            _draw_grid_item(board, g, rect, placer)
        elif mode == 'coin':
            _draw_coin(board, g, rect, placer)
        elif mode == 'mower':
            image = board.mApp.mReanimatorCache.mLawnMowers[int(Lawn.LawnMowerType.Lawn)]
            # 普通割草机集中在 90×100 缓存画布的上方，裁掉四周透明余量。
            scale = float(Sexy.Constants.S)
            source = Sexy.TRect(round(6 * scale), 0, round(72 * scale), round(59 * scale))
            _draw_image(g, rect, image, source=source)
        elif mode == 'portal':
            # 椭圆主体偏在原图左侧，用右移补偿外侧光晕。
            _draw_image(g, rect, images.IMAGE_REANIM_PORTAL_CIRCLE_OUTER, x_offset=6)
        elif mode == 'ice':
            _draw_ice(g, rect)
        elif mode == 'zoom':
            _draw_image(g, rect, images.IMAGE_MAGNIFIER)
    finally:
        g.SetColor(old_color)
        g.SetColorizeImages(old_colorize)
