"""游戏内修改器的固定分页与字段。长列表与网页共用同一份本地数据。"""
import json
from pathlib import Path


PAGES = (
    ('common', '常用修改', 'Essentials'),
    ('traits', '特性与玩法', 'Abilities'),
    ('display', '显示与彩蛋', 'Display & Extras'),
    ('stage', '关卡与速度', 'Stage & Speed'),
    ('place', '场地放置', 'Placement'),
    ('tools', '清理与工具', 'Cleanup & Tools'),
    ('spawn', '出怪设置', 'Zombie Spawns'),
    ('lineup', '布阵', 'Lineups'),
)

COMMON = (
    ('资源', 'Resources', (
        ('autoCollect', '自动收集', 'Auto Collect'),
        ('freePlant', '植物免费', 'Free Plants'),
        ('infSun', '无限阳光', 'Infinite Sun'),
        ('noSunLimit', '去掉阳光上限', 'No Sun Cap'),
        ('conveyorNoCooling', '连续传送带', 'Fast Conveyor'),
        ('autoRestock', '花园自动补货', 'Auto Restock'),
    )),
    ('种植', 'Planting', (
        ('noCooldown', '无冷却种植', 'No Cooldown'),
        ('plantAnyWhere', '随意种植', 'Plant Anywhere'),
        ('unlockBannedSeeds', '解锁被禁卡片', 'Unban Seeds'),
        ('mushroomAwake', '蘑菇免唤醒', 'Awake Shrooms'),
        ('skillNoCooling', '技能无冷却', 'Instant Skills'),
        ('cobNoCooling', '玉米炮无冷却', 'Instant Cobs'),
    )),
    ('战斗', 'Combat', (
        ('plantNoDie', '植物无敌', 'Invincible Plants'),
        ('zombieNoDie', '僵尸无敌', 'Invincible Zombies'),
        ('wontLose', '房主无敌', 'Never Lose'),
        ('zombieStop', '僵尸停滞', 'Freeze Zombies'),
        ('stopSpawning', '暂停出怪', 'Pause Spawns'),
        ('freezePortal', '传送门不移动', 'Fixed Portals'),
    )),
    ('工具', 'Tools', (
        ('enableGlove', '启用手套', 'Enable Glove'),
        ('gloveNoCooling', '手套无冷却', 'Instant Glove'),
        ('shovelNoReset', '连续铲子', 'Keep Shovel'),
        ('showShovel', '显示铲子', 'Show Shovel'),
        ('enableTrashcan', '启用垃圾桶', 'Trashcan'),
        ('runBackground', '后台运行', 'Run Unfocused'),
    )),
)

TRAITS = (
    ('植物强化', 'Attacks', (
        ('featureThreePeater', '三线边路加强', 'Edge Threepeater'),
        ('butterPult', '黄油投手', 'Butter-pult'),
        ('cobPult', '玉米炮投手', 'Cob-pult'),
        ('doubleGatlingpea', '机枪八颗豆', '8-shot Gatling'),
        ('fullAreaGloomshroom', '全屏忧郁菇', 'Global Gloom'),
        ('fullAreaUmbrella', '全屏莴苣伞', 'Global Umbrella'),
    )),
    ('特殊能力', 'Abilities', (
        ('chomperNoCooling', '大嘴花无冷却', 'Instant Chomper'),
        ('potatoNoCooling', '土豆雷无冷却', 'Instant Mine'),
        ('planternAlwaysTransform', '路灯花必变身', 'Morph Plantern'),
        ('marigoldAlwaysThreeDiamonds', '金盏花三钻', '3 Diamonds'),
        ('hypnoCattailAlwaysHypnotize', '魅惑香蒲必魅惑', 'Always Hypno'),
        ('allZombiesHypnotizable', '全僵尸可魅惑', 'Hypno All Types'),
    )),
    ('僵尸特性', 'Zombies', (
        ('disableTalisman', '天尸不得施法', 'No Talismans'),
        ('disableNinja', '女忍者显形', 'Reveal Ninja'),
        ('jackInTheBoxNoExplode', '玩偶匣不爆炸', 'No Jack Blast'),
        ('jalapenoHeadNoExplode', '辣椒僵尸不爆炸', 'No Pepper Blast'),
        ('blowAwayPropeller', '螺旋桨可吹走', 'Blow Propellers'),
        ('blowAwayThrownImp', '空中小鬼可吹走', 'Blow Flying Imps'),
    )),
    ('玩法与辅助', 'Modes & Tools', (
        ('skipLevelIntro', '跳过入场动画', 'Skip Intro'),
        ('unlockRake', '解锁萝丝', 'Unlock Rose'),
        ('diamondZenTools', '全屏花园工具', 'Garden Tools'),
        ('scaryPotterNoDelay', '砸罐子无间隔', 'Instant Vase'),
        ('zombiquariumNoBrainLimit', '水族馆无限脑子', 'No Brain Limit'),
        ('tasEnabled', '启用 TAS', 'Enable TAS'),
    )),
)

DISPLAY = (
    ('场景', 'Visibility', (
        ('noFog', '移除迷雾', 'No Fog'),
        ('transScaryPot', '罐子透视', 'See Inside Vases'),
        ('visibleGhoul', '隐形僵尸显形', 'Reveal Zombies'),
        ('noCover', '去除遮挡草丛', 'No Bushes'),
        ('drawSquirrel', '显示松鼠', 'Show Squirrels'),
    )),
    ('计时与信息', 'Timers', (
        ('showSeedPacketNumbers', '显示卡槽数字', 'Card Numbers'),
        ('showCraterCooldown', '显示弹坑冷却', 'Crater Timer'),
        ('showWaveInfo', '显示波数信息', 'Wave Info'),
        ('drawPlantCooldown', '显示植物冷却', 'Plant Timers'),
        ('drawSunProductionCooldown', '显示产阳光冷却', 'Sun Timers'),
    )),
    ('血量', 'Health', (
        ('drawPlantHp', '显示植物血量', 'Plant HP'),
        ('drawZombieHp', '显示僵尸血量', 'Zombie HP'),
        ('verticalZombieHp', '僵尸血条纵向', 'Vertical HP'),
        ('selectZombieHp', '只显示精英怪', 'Elites Only'),
    )),
    ('彩蛋', 'Extras', (
        ('daisyMode', '雏菊', 'Daisies'),
        ('danceMode', '跳舞', 'Dancing'),
        ('pinataMode', '糖果', 'Candy'),
        ('mustacheMode', '胡子', 'Mustaches'),
        ('superMowerMode', '割草机外观', 'Super Mowers'),
        ('futureMode', '墨镜', 'Sunglasses'),
    )),
)
MOBILE_OPTION = ('disableTachieCensor', '去除立绘遮挡', 'Reveal Portraits')

RESOURCES = (
    ('setSun', '阳光', 'Sun', 0, 9990),
    ('setMoney', '金币', 'Money', 0, 999999),
    ('setChocolate', '巧克力', 'Chocolate', 0, 999),
    ('setTreeHeight', '智慧树高度', 'Tree Height', 0, 2147483647),
    ('setAdventureLevel', '冒险关卡', 'Adventure Level', 1, 50),
    ('setFinishedAdventure', '冒险通关周目', 'Completions', 0, 2147483647),
    ('setSurvivalStage', '生存轮数', 'Survival Stage', 0, 2147483647),
)

WEATHER = (
    ((False, False, False), '默认天气', 'Default'),
    ((True, False, False), '晴天', 'Sunny'),
    ((True, True, False), '下雨', 'Rain'),
    ((True, False, True), '打雷', 'Thunder'),
    ((True, True, True), '下雨打雷', 'Storm'),
)
SCENES = (
    ('day', '白天', 'Day'), ('night', '黑夜', 'Night'), ('pool', '泳池', 'Pool'),
    ('fog', '雾夜', 'Fog'), ('roof', '屋顶', 'Roof'), ('moon', '月夜', 'Moon'),
)
TRACKS = (
    ('TitleCrazyDaveMainTheme', '主菜单', 'Main Menu'),
    ('ChooseYourSeeds', '选卡', 'Choose Your Seeds'),
    ('DayGrasswalk', '白天草地', 'Grasswalk'),
    ('NightMoongrains', '黑夜草地', 'Moongrains'),
    ('PoolWaterygraves', '泳池', 'Watery Graves'),
    ('FogRigormormist', '雾夜', 'Rigor Mormist'),
    ('RoofGrazetheroof', '屋顶', 'Graze the Roof'),
    ('PuzzleCerebrawl', '砸罐子／我是僵尸', 'Cerebrawl'),
    ('MinigameLoonboon', '坚果保龄球', 'Loonboon'),
    ('Conveyer', '排山倒海', 'Ultimate Battle'),
    ('FinalBossBrainiacManiac', '僵王博士的复仇', 'Brainiac Maniac'),
    ('FinalBoss2', '僵尸博士的复仇2', 'Zomboss Revenge 2'),
    ('ZenGarden', '禅境花园', 'Zen Garden'),
    ('ZenGardenSH', '动态立绘', 'Animated Portraits'),
)
PLACER_LISTS = {
    'seedType': 'seedTypes', 'zombieType': 'zombieTypes', 'coinType': 'coinTypes',
    'gridItemType': 'gridItemTypes', 'easyPlaceMode': 'easyPlaceModeList',
    'scaryPotType': 'scaryPotType', 'scaryPotAppearance': 'scaryPotAppearance',
}
PLACER_FLAGS = ('imitater', 'mindCtrl', 'potReverse', 'easyPlaceEnabled')
_LISTS = dict(PLACER_LISTS, row='selectRows', col='selectCols', index='packetIdx', mode='gameModes',
              zombies='setZombieTypes')
_catalog = None


def catalog():
    global _catalog
    if _catalog is None:
        # macOS 版 IronPython 缺少 resolve() 依赖的 os.readlink，直接按 mods 目录布局定位。
        path = Path(__file__).parents[1] / 'gui' / 'js' / 'data.js'
        with open(str(path), encoding='utf-8') as stream:
            source = stream.read()
        data = json.loads(source.split('window.PGvZData = ', 1)[1].strip().rstrip(';'))
        result = {key: [(item['value'], item['label'], item['en']) for item in data[name]]
                  for key, name in _LISTS.items()}
        for scene, items in data['lineupCodeMap'].items():
            result[scene] = [(item['value'], item['label'], item['label']) for item in items]
        result.update(resource=RESOURCES, tune=TRACKS, weather=WEATHER, scene=SCENES)
        _catalog = result
    return _catalog


class PageMemory:
    """只保存稳定的页面标识，不持久化开关或草稿。"""
    def __init__(self, storage):
        self.path = Path(storage) / 'pgvztool-page.txt'
        self.index = 0
        try:
            with open(str(self.path), encoding='utf-8') as stream:
                key = stream.read().strip()
            self.index = [page[0] for page in PAGES].index(key)
        except (OSError, ValueError):
            pass

    def move(self, step):
        self.index = (self.index + step) % len(PAGES)
        try:
            with open(str(self.path), 'w', encoding='utf-8') as stream:
                stream.write(PAGES[self.index][0])
        except OSError:
            pass


def wave_columns(table):
    totals = [sum(row[i] for row in table['rows']) for i in range(len(table['types']))]
    order = sorted(range(len(totals)), key=lambda i: -totals[i])
    return order, totals


# 普通表单按行等分，行内每项为（操作或字段标识，中文，英文）。
# ? 打开选择器，# 开关，@ 编辑框，空标识为说明文字。
STAGE = (
    (('?mode', '关卡', 'Level'), ('enterLevel', '进入关卡', 'Enter Level'),
     ('setGameMode', '混乱关卡', 'Change Mode'), ('enterMoonEndless', '月夜无尽', 'Moon Endless')),
    (('winLevel', '直接过关', 'Win Level'), ('nextStage', '跳到下一轮', 'Next Stage'),
     ('loseLevel', '直接失败', 'Lose Level'), ('toggleFullscreen', '切换全屏', 'Fullscreen')),
    (('completeAccount', '通关存档', 'Complete Save'), ('perfectAccount', '毕业存档', 'Perfect Save'),
     ('?tune', '曲目', 'Track'), ('playBackgroundMusic', '播放游戏曲目', 'Play Track')),
)
PLACE = (
    (('?row', '行', 'Row'), ('?col', '列', 'Col'), ('?index', '卡槽', 'Slot'), ('setSeedPacket', '换卡片', 'Replace Card')),
    (('?seedType', '植物', 'Plant'), ('#imitater', '模仿者', 'Imitater'), ('placePlant', '种植植物', 'Place Plant')),
    (('?zombieType', '僵尸', 'Zombie'), ('#mindCtrl', '僵尸被魅惑', 'Hypnotized'), ('placeZombie', '召唤僵尸', 'Spawn Zombie')),
    (('?gridItemType', '物品', 'Item'), ('?scaryPotType', '罐内', 'Inside'),
     ('?scaryPotAppearance', '外观', 'Vase'), ('placeGridItem', '放置物品', 'Place Item')),
    (('?coinType', '掉落物', 'Drop'), ('@x', 'X', 'X'), ('@y', 'Y', 'Y'), ('dropCoin', '生成掉落物', 'Drop Item')),
    (('?easyPlaceMode', '轻松放置', 'Easy Place'), ('#easyPlaceEnabled', '启用轻松放置', 'Easy Place On'),
     ('#potReverse', '花园盆栽反向', 'Flip Potted Plant')),
    (('placeIce', '放置冰道', 'Place Ice'), ('smartLadder', '智能搭梯', 'Smart Ladders'),
     ('givePottedPlant', '获得所选盆栽', 'Get Potted Plant'), ('giveAllPottedPlants', '获得全部盆栽', 'Get All Pots')),
)
TOOLS = (
    (('', '全场清理', 'Clear Board'), ('removePlants', '移除全部植物', 'Clear Plants'),
     ('removeZombies', '杀死全部僵尸', 'Kill All Zombies'), ('removeEnemies', '只杀敌方僵尸', 'Kill Enemies')),
    (('', '指定范围', 'Target Cells'), ('?row', '行', 'Row'), ('?col', '列', 'Col'), ('removeIce', '移除冰道', 'Remove Ice')),
    (('?gridItemType', '物品', 'Item'), ('removeSelected', '移除所选范围的物品', 'Clear in Range'),
     ('removeGridItems', '移除全场该类物品', 'Clear Item Type')),
    (('?coinType', '掉落物', 'Drop'), ('removeCoins', '移除该类掉落物', 'Clear Drops'),
     ('removeTalisman', '移除天尸诅咒', 'Lift Curse'), ('openScaryPots', '砸开罐子', 'Open Vases')),
    (('', '割草机', 'Lawn Mowers'),),
    (('placeMower', '放置割草机', 'Place Mowers'), ('startMower', '启动割草机', 'Start Mowers'),
     ('infiniteMowers', '无限割草机', 'Infinite Mowers'), ('removeMowers', '移除割草机', 'Clear Mowers')),
)
GLOBAL_PRESETS = ('0.1', '0.2', '0.25', '0.5', '1', '2', '5', '10')
BOARD_PRESETS = ('0.25', '0.5', '1', '2', '3')


def placement_action(key, values):
    """将当前选择映射到与网页完全相同的参数和坐标约定。"""
    cell = ('row', 'col')
    fields = {
        'placePlant': cell + ('seedType', 'imitater'),
        'placeZombie': cell + ('zombieType', 'mindCtrl'),
        'placeIce': cell, 'removeIce': cell,
        'setSeedPacket': ('index', 'seedType', 'imitater'),
        'placeGridItem': cell + ('gridItemType', 'scaryPotType', 'scaryPotAppearance', 'zombieType', 'seedType'),
        'dropCoin': ('x', 'y', 'coinType', 'seedType', 'potReverse'),
        'givePottedPlant': ('seedType', 'potReverse'),
        'removeCoins': ('coinType',), 'removeSelected': cell + ('gridItemType',),
        'removeGridItems': ('gridItemType',),
    }
    names = {'potReverse': 'reverse', 'scaryPotType': 'potType', 'scaryPotAppearance': 'appearance'}
    args = {names.get(k, k): values[k] for k in fields.get(key, ())}
    if key == 'removeGridItems':
        args.update(row=-1, col=-1)
    if key == 'removeSelected':
        key = 'removeGridItems'
    if key in ('removeZombies', 'removeEnemies'):
        return 'removeZombies', {'enemyOnly': key == 'removeEnemies'}
    return key, args
