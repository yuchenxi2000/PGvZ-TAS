"""In-game menu hooks, page controls and shared mod state."""
import ast
import pathlib
import re
import runpy
import tempfile
import types
import unittest
from unittest.mock import MagicMock, Mock, call, patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
NS = types.SimpleNamespace


class MenuCatalogTests(unittest.TestCase):
    def test_level_list_covers_builtin_game_modes_in_order(self):
        modes = runpy.run_path(str(ROOT / 'pgvztool/ingame_pages.py'))['catalog']()['mode']
        stub = (ROOT / 'typings/Lawn/__init__.pyi').read_text(encoding='utf-8')
        # GameMode also contains aliases for category starts and counts.
        values = dict(re.findall(r'^    (\w+) : GameMode # (\d+)$', stub, re.MULTILINE))
        self.assertEqual(len(modes), int(values['GameModeCount']))
        for index, (name, zh, en) in enumerate(modes):
            self.assertEqual(int(values[name]), index, name)
            self.assertTrue(zh.strip() and en.strip(), name)

    def test_spawn_and_wave_lists_share_short_zombie_names(self):
        data = runpy.run_path(str(ROOT / 'pgvztool/ingame_pages.py'))['catalog']()
        names = {key: (zh, en) for key, zh, en in data['zombieType']}
        for key, zh, en in data['zombies']:
            self.assertEqual((zh, en), names[key])
        for zh, en in names.values():
            self.assertFalse(en.endswith(' Zombie'), en)
        self.assertEqual(names['Normal'][1], 'Zombie')
        self.assertEqual(names['Polevaulter'][1], 'Pole Vaulter')
        self.assertEqual(names['Dancer'][1], 'Dancer')
        self.assertEqual(names['Bobsled'][1], 'Bobsled Team')

    def test_load_without_readlink_on_ironpython(self):
        pages = runpy.run_path(str(ROOT / 'pgvztool/ingame_pages.py'))
        with patch.object(pathlib.Path, 'resolve', side_effect=AttributeError('readlink')):
            catalog = pages['catalog']()
        self.assertTrue(catalog['mode'])
        self.assertTrue(catalog['pool'])


class BuiltinCheatMenuTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((ROOT / 'pgvztool/hook.py').read_text(encoding='utf-8'))
        install = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                       and node.name == '_install_builtin_cheat_menu_hooks')
        menu_type = Mock()
        menu_type.GetField.side_effect = lambda name: NS(GetValue=lambda menu: getattr(menu, name))
        assembly = Mock()
        assembly.GetType.return_value = menu_type
        system = MagicMock()
        self.log = Mock()
        self.create = Mock()
        self.homes = {}
        table = NS(TryGetValue=lambda menu: (menu in self.homes, self.homes.get(menu)),
                   Add=self.homes.__setitem__, Remove=lambda menu: self.homes.pop(menu, None))
        namespace = {
            'Lawn': NS(LawnApp=object, LawnDialog=object),
            'ConditionalWeakTable': {(object, system.Object): lambda: table},
            'Sexy': NS(Debug=NS(Log=self.log), DebugType=NS(Error='error')),
            'clr': NS(GetClrType=lambda _: NS(Assembly=assembly)), 'System': system,
            'MonoMod': MagicMock(), 'ILHook': Mock(), 'InGameMenu': self.create,
        }
        exec(compile(ast.Module(body=[install], type_ignores=[]), 'built-in-cheat-menu', 'exec'), namespace)
        namespace[install.name]()
        self.refresh = system.Action[system.Object].call_args.args[0]
        self.menu = Widget()
        self.menu.mScroll = Widget()
        self.menu.ButtonDepress = Mock(side_effect=self.minimize)
        self.menu_type = menu_type

    def minimize(self, button_id):
        self.assertEqual(button_id, 1000)
        self.menu.RemoveWidget(self.menu.mScroll)
        self.refresh(self.menu)

    def test_only_new_panel_is_refreshed(self):
        self.menu_type.GetField.assert_called_once_with('mScroll')
        self.assertEqual([call.args[0] for call in self.menu_type.GetMethod.call_args_list],
                         ['Update', 'MouseUp', 'ButtonDepress', 'BackButtonPress'])
        self.refresh(self.menu)
        self.create.assert_not_called()
        self.menu.AddWidget(self.menu.mScroll)
        self.refresh(self.menu)
        self.refresh(self.menu)
        self.create.assert_called_once_with(self.menu, self.menu.mScroll)
        self.assertEqual(self.create.return_value.refresh.call_count, 2)
        self.log.assert_not_called()

    def test_failure_minimizes_and_retries_only_on_reopen(self):
        self.create.side_effect = [RuntimeError('cannot create'), Mock(), Mock()]
        for attempt in (1, 2):
            self.menu.AddWidget(self.menu.mScroll)
            self.refresh(self.menu)
            if attempt == 2:
                home = self.homes[self.menu]
                home.refresh.side_effect = RuntimeError('cannot refresh')
                self.refresh(self.menu)
                home.detach.assert_called_once_with(self.menu)
            self.assertNotIn(self.menu, self.homes)
            self.assertIsNone(self.menu.mScroll.mParent)
            self.refresh(self.menu)
            self.assertEqual(self.create.call_count, attempt)
            self.assertEqual(self.log.call_count, attempt)
        self.menu.AddWidget(self.menu.mScroll)
        self.refresh(self.menu)
        self.homes[self.menu].refresh.assert_called_once_with(self.menu)
        self.assertEqual(self.menu.ButtonDepress.call_count, 2)


class Widget:
    def __init__(self, *args):
        self.mParent = None
        self.mVisible = True
        self.mIsOver = False
        self.mIsDown = False
        self.mX = self.mY = self.mWidth = self.mHeight = 0

    def Resize(self, x, y, width, height):
        self.mX, self.mY, self.mWidth, self.mHeight = x, y, width, height

    def Move(self, x, y):
        self.mX, self.mY = x, y

    def AddWidget(self, widget):
        widget.mParent = self

    def RemoveWidget(self, widget):
        widget.mParent = None

    def SetVisible(self, visible):
        self.mVisible = visible

    def SetLabel(self, label):
        self.mLabel = label

    def SetFont(self, font):
        self.mFont = font

    def SetColor(self, *args):
        pass

    MarkDirty = GotFocus = LostFocus = RemovedFromManager = TouchEnded = SetColor


class StoneButton(Widget):
    def __init__(self, key, listener, label):
        super().__init__()
        self.mId = key
        self.mLabel = label
        self.mBtnNoDraw = False

    def IsButtonDown(self):
        return self.mIsDown and self.mIsOver


class Label(Widget):
    def __init__(self, text, font, color):
        super().__init__()
        self.mText = text


class SymbolFont:
    class Vector:
        Zero = (0, 0)

    scale = Vector()

    def AddLayer(self, layer):
        self.layer = layer

    def GetFontLayer(self, index):
        return [self.layer][index]


class SymbolLayer:
    def __init__(self, size):
        self.size = size

    def GetGlyphs(self, ch, start, end, scale, spacing, line_spacing, effect, stroke):
        x = {'◀': 2, '▶': 4}.get(ch, 0)
        return [NS(Bounds=NS(X=x, Y=10, Width=int(self.size * 0.65), Height=int(self.size * 0.75)))]


class InGameMenuTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((ROOT / 'pgvztool/ingame_ui.py').read_text(encoding='utf-8'))
        tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pages = NS(**runpy.run_path(str(ROOT / 'pgvztool/ingame_pages.py')))
        self.options = NS()
        self.dispatcher = Mock()
        self.sync = Mock()
        self.sync.settings.panel = {}
        self.sync.settings.set_panel.side_effect = self.sync.settings.panel.update
        self.app = NS(mBoard=None, mGameScene='Menu', mGameMode='Adventure', applicationStoragePath=self.tmp.name)
        self.keys = NS(Return=13, Escape=27, Tab=9, Back=8, Delete=46, Left=37, Right=39, Home=36, End=35)
        lawn = NS(NewLawnButton=Widget, GameButton=NS(MakeButton=StoneButton), GameScenes=NS(Playing='Playing'),
                  Label=Label, LawnApp=NS(OpenUrl=Mock()),
                  GameMode=NS(ChallengeZenGarden='Garden', TreeOfWisdom='Tree', Intro='Intro', Upsell='Upsell'))
        sexy = Mock(Widget=Widget, HyperlinkWidget=Widget, IMECompatibleWidget=Widget, ButtonListener=type('Listener', (), {}),
                    KeyCode=self.keys, GlobalStaticVars=NS(gLawnApp=self.app, gSexyAppBase=self.app))
        sexy.Constants.Language = sexy.Constants.LanguageIndex.zh_cn
        sexy.AtlasResources.IMAGE_ACCELERATION_01 = NS(mWidth=38, mHeight=38)
        sexy.StashFont = SymbolFont
        sexy.Resources.FONT_HOUSEOFTERROR16.mEffects = NS(Item1='Stroked', Item2=4)
        sexy.Resources.FONT_HOUSEOFTERROR16.mSystem.GetFont.side_effect = SymbolLayer
        sexy.Resources.FONT_DWARVENTODCRAFT15 = NS(
            StringWidth=lambda s: sum(14 if c.isascii() else 21 for c in s), GetHeight=lambda: 30)
        sexy.Resources.FONT_DWARVENTODCRAFT12 = NS(
            StringWidth=lambda s: sum(11 if c.isascii() else 17 for c in s), GetHeight=lambda: 24)
        catalog = self.pages.catalog()
        self.placer = NS(**{name: catalog[name][0][0] for name in self.pages.PLACER_LISTS},
                         **{name: False for name in self.pages.PLACER_FLAGS})
        self.placer.to_dict = lambda fields: {k: getattr(self.placer, k) for k in fields}
        self.speed = {'global': dict(numerator=1, denominator=1), 'board': None}
        self.scope = dict(Lawn=lawn, Sexy=sexy, pages=self.pages, cheat_option=self.options,
                          sys=NS(platform='win32', modules={}), MOD_VERSION='1.2.3',
                          weather=NS(enabled=False, rain=False, storm=False), placer=self.placer,
                          speed_control=NS(current=lambda: self.speed), zombie_waves=Mock(),
                          gui_dispatcher=self.dispatcher, sync_reg=self.sync,
                          System=NS(WeakReference=lambda w: NS(Target=w), Object=NS(ReferenceEquals=lambda a, b: a is b)))
        exec(compile(tree, 'ingame_ui.py', 'exec'), self.scope)
        self.scope['_checkbox_image'] = lambda source: NS(mWidth=38, mHeight=36, source=source)
        self.wm = NS(mFocusWidget=self.app, mWidth=1000, mHeight=600, mUpdateCnt=7,
                     mKeyDown=[False] * 256, mIMEHandler=None, mIMEHotWidget=None)
        self.wm.SetFocus = lambda w: setattr(self.wm, 'mFocusWidget', w)
        self.dialog = Widget()
        self.dialog.mWidgetManager = self.wm
        self.dialog.mDialogHeader = '作弊菜单'
        self.dialog.GetType = lambda: NS(GetField=lambda name: NS(GetValue=lambda obj: Widget()))
        self.scroll = Widget()
        self.dialog.AddWidget(self.scroll)
        self.home = self.scope['InGameMenu'](self.dialog, self.scroll)
        self.entry = self.home.inputs[0]
        self.home.mWidgetManager = self.entry.mWidgetManager = self.wm
        options = (ROOT / 'gui/js/options.js').read_text(encoding='utf-8')
        self.fields = set(re.findall(r"'(\w+)'", options.split('const switchGroups = {')[1].split('};')[0]))
        for field in self.fields:
            setattr(self.options, field, False)
        self.home.refresh(self.dialog)

    def go(self, page):
        self.home.page_index = page
        self.home.close_popup()

    def press(self, key):
        i = next(i for i, (_, k, _) in enumerate(self.home.cells) if k == key)
        self.home.ButtonDepress(i)

    def start_board(self, **changes):
        self.app.mGameScene = 'Playing'
        self.app.mBoard = NS(mManualPaused=False, mPaused=False, mBoardFadeOutCounter=-1,
                             mNextSurvivalStageCounter=0, mLevelComplete=False)
        vars(self.app.mBoard).update(changes)
        return self.app.mBoard

    def test_pause_only_while_expanded_and_preserve_previous_pause(self):
        for manual, dialog in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(manual=manual, dialog=dialog):
                board = self.start_board(mManualPaused=manual, mPaused=dialog)
                self.dialog.AddWidget(self.scroll)
                self.home.refresh(self.dialog)
                self.assertEqual((board.mManualPaused, board.mPaused), (manual or not dialog, dialog))
                self.press('?resource')
                self.home.handle_back()
                self.home.refresh(self.dialog)
                self.assertTrue(board.mManualPaused or board.mPaused)
                self.dialog.RemoveWidget(self.scroll)
                self.home.refresh(self.dialog)
                self.assertEqual((board.mManualPaused, board.mPaused), (manual, dialog))

    def test_pause_skips_noncombat_and_releases_for_transitions(self):
        board = self.start_board()
        for mode in ('Garden', 'Tree', 'Intro', 'Upsell'):
            self.app.mGameMode = mode
            self.home.refresh(self.dialog)
            self.assertFalse(board.mManualPaused)
        self.app.mGameMode = 'Adventure'
        for scene in ('LevelIntro', 'ZombiesWon', 'Menu'):
            self.app.mGameScene = scene
            self.home.refresh(self.dialog)
            self.assertFalse(board.mManualPaused)
        for state in (dict(mLevelComplete=True), dict(mBoardFadeOutCounter=0), dict(mNextSurvivalStageCounter=500)):
            board = self.start_board()
            self.home.refresh(self.dialog)
            self.assertTrue(board.mManualPaused)
            vars(board).update(state)
            self.home.refresh(self.dialog)
            self.assertFalse(board.mManualPaused)

    def test_pause_not_transferred_to_another_board_or_left_on_removal(self):
        self.start_board()
        self.home.refresh(self.dialog)
        current = self.start_board(mManualPaused=True)
        self.home.refresh(self.dialog)
        self.home.RemovedFromManager(self.wm)
        self.assertTrue(current.mManualPaused)
        current.mManualPaused = False
        self.home.refresh(self.dialog)
        self.assertTrue(current.mManualPaused)
        self.home.RemovedFromManager(self.wm)
        self.assertFalse(current.mManualPaused)
        self.home.refresh(self.dialog)
        self.home.detach(self.dialog)
        self.assertIsNone(self.home.mParent)
        self.assertTrue(all(not w.mVisible for w in self.home.hidden))
        self.assertFalse(current.mManualPaused)

    def test_all_web_switches_visible_and_fit_both_heights(self):
        for height in (600, 500):
            self.wm.mHeight = height
            self.home.refresh(self.dialog)
            self.assertEqual((self.dialog.mWidth, self.dialog.mHeight), (976, height - 20))
            self.assertTrue(all(not w.mVisible for w in self.home.hidden))
            switches = []
            zombies = []
            for page in range(8):
                self.go(page)
                for b, key, _ in self.home.cells:
                    if key.startswith('#'):
                        switches.append(key[1:])
                    if key.startswith('+'):
                        zombies.append(key[1:])
                    self.assertLessEqual(b.mX + b.mWidth, self.home.mWidth)
                    self.assertLessEqual(b.mY + b.mHeight, self.home.prev.mY)
                self.assertEqual(self.home.used, sum(entry.mVisible for entry in self.home.inputs))
            self.assertCountEqual(switches, (self.fields - {'disableTachieCensor'}) | set(self.pages.PLACER_FLAGS))
            self.assertCountEqual(zombies, [item[0] for item in self.home.data['zombies']])
        self.android_menu()
        self.go(0)
        self.press('#disableTachieCensor')
        self.sync.set_local_state.assert_called_once_with('cheat', 'disableTachieCensor', True)

    def test_toggle_and_web_refresh_do_not_echo(self):
        self.options.freePlant = True
        self.home.refresh(self.dialog)
        button = next(b for b, key, _ in self.home.cells if key == '#freePlant')
        self.assertIs(button.mButtonImage, self.home.icons[1])
        self.sync.set_local_state.assert_not_called()
        self.press('#freePlant')
        self.sync.set_local_state.assert_called_once_with('cheat', 'freePlant', False)

    def test_page_order_and_saved_page_after_reordering(self):
        order = ('common', 'traits', 'place', 'tools', 'display', 'stage', 'spawn', 'lineup')
        for index, key in enumerate(order):
            self.assertEqual(self.home.page, key)
            self.assertTrue(self.dialog.mDialogHeader.endswith('{}/8'.format(index + 1)))
            self.assertEqual(self.sync.settings.panel.get('page', 'common'), key)
            self.home.ButtonDepress(self.scope['_NEXT'])
        self.assertEqual(self.home.page, 'common')

    def test_wrap_remember_and_restore_focus(self):
        self.home.ButtonDepress(self.scope['_PREV'])
        self.assertEqual(self.home.page, 'lineup')
        self.press('?lineup')
        self.scroll.mParent = None
        self.home.refresh(self.dialog)
        self.assertIsNone(self.home.mParent)
        self.assertIs(self.wm.mFocusWidget, self.app)
        self.assertIsNone(self.home.popup)
        self.dialog.AddWidget(self.scroll)
        self.home.refresh(self.dialog)
        self.assertEqual(self.home.page, 'lineup')
        self.assertEqual(self.sync.settings.panel['page'], 'lineup')
        self.home.ButtonDepress(self.scope['_NEXT'])
        self.assertEqual(self.home.page, 'common')
        self.assertEqual(self.sync.settings.panel['page'], 'common')

    def test_header_version_layout_and_minimize(self):
        label, = self.home.version_labels
        self.assertEqual(label.mText, 'v1.2.3')
        self.assertFalse(label.mMouseVisible)
        self.assertEqual(label.mY, 58)
        self.dialog.RemoveWidget(self.scroll)
        self.home.refresh(self.dialog)
        self.assertIsNone(label.mParent)
        self.assertIsNone(self.home.web_link.mParent)
        self.dialog.AddWidget(self.scroll)
        self.home.refresh(self.dialog)
        self.assertIs(label.mParent, self.dialog)
        self.assertIs(self.home.web_link.mParent, self.dialog)
        self.scope['MOD_VERSION'] = '1.2.3-nightly.20261225T125148Z'
        self.android_menu()
        self.assertEqual([w.mText for w in self.home.version_labels], ['v1.2.3-nightly', '20261225T125148Z'])
        for width, height in ((800, 500), (1000, 600)):
            self.wm.mWidth, self.wm.mHeight = width, height
            self.home.refresh(self.dialog)
            for widget in self.home.version_labels + [self.home.web_link]:
                self.assertLessEqual(widget.mY + widget.mHeight, self.home.mY)
            for label in self.home.version_labels:
                self.assertLessEqual(label.mScale * self.home.compact.GetHeight(), label.mHeight)
                self.assertLessEqual(label.mScale * self.home.compact.StringWidth(label.mText), label.mWidth)
            link = self.home.web_link
            self.assertEqual(link.mX + link.mWidth, self.home.mX + self.home.mWidth)
            self.assertIs(link.mFont, self.home.compact)
            self.assertEqual((link.mY, link.mHeight), (52, 34))

    def test_open_web_uses_current_server_port_and_preserves_panel(self):
        board = self.start_board()
        self.home.refresh(self.dialog)
        self.press('?resource')
        link = self.home.web_link
        self.assertEqual((link.mLabel, link.mWidth), ('打开网页端', 85))
        right = link.mX + link.mWidth
        launch = self.scope['Lawn'].LawnApp.OpenUrl
        self.home.ButtonDepress(self.scope['_OPEN_WEB'])
        launch.assert_not_called()
        self.assertIn('未启动', self.home.status)
        self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.assertEqual((link.mLabel, link.mWidth), ('Open Web UI', 121))
        self.assertEqual(link.mX + link.mWidth, right)
        server = self.scope['sys'].modules['_pgvz_gui_http'] = NS(bound_port=58083)
        for port in (58083, 58080):
            server.bound_port = port
            self.home.ButtonDepress(self.scope['_OPEN_WEB'])
            launch.assert_called_with('http://localhost:{}'.format(port))
        self.assertEqual(launch.call_count, 2)
        self.assertEqual(self.home.popup, 'resource')
        self.assertTrue(board.mManualPaused)
        self.assertIs(self.home.mParent, self.dialog)

    def test_main_page_arrows_use_mirrored_game_icon_even_with_picker_open(self):
        icon = self.scope['Sexy'].AtlasResources.IMAGE_ACCELERATION_01
        self.go(2)
        self.press('?seedType')
        for width, height in ((800, 500), (810, 500), (1000, 600)):
            self.wm.mWidth, self.wm.mHeight = width, height
            self.home.refresh(self.dialog)
            left, right = self.home.page_arrows
            for button, arrow, mirror in ((self.home.prev, left, True), (self.home.next, right, False)):
                self.assertIsInstance(button, StoneButton)
                self.assertFalse(button.mBtnNoDraw)
                self.assertEqual(button.mLabel, '')
                self.assertIs(arrow.mParent, button)
                self.assertFalse(arrow.mMouseVisible)
                self.assertEqual(button.mHeight, 60)
                for pressed in (False, True):
                    button.mIsOver, button.mIsDown = True, pressed
                    g = Mock()
                    arrow.Draw(g)
                    # 原生 45 像素宽的加速按钮从 (4, 0) 起绘，左箭头对称放置。
                    x = (button.mWidth - 45) // 2 + 4
                    if mirror:
                        x = button.mWidth - icon.mWidth - x
                    g.DrawImageMirror.assert_called_once_with(icon, x + int(pressed), int(pressed), mirror)
            self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.home.ButtonDepress(self.scope['_NEXT'])
        self.assertIsNone(self.home.popup)
        self.assertEqual(self.home.page, 'tools')

    def test_picker_arrows_wrap_and_disappear_for_short_results(self):
        self.go(2)
        self.press('?seedType')
        self.press('earlier')
        self.assertEqual(self.home.offset, self.home.count - 1)
        self.press('later')
        self.assertEqual(self.home.offset, 0)
        for query in ('Sunflower', 'no such plant'):
            self.home.edited('search', query)
            keys = [key for _, key, _ in self.home.cells]
            self.assertNotIn('earlier', keys)
            self.assertNotIn('later', keys)
            self.assertIn('close', keys)
        self.press('reset')
        self.press('later')
        self.assertEqual(self.home.offset, 1)
        self.press('close')
        self.assertIsNone(self.home.popup)
        self.assertEqual(self.home.page, 'place')

    def test_picker_symbols_centered_and_clear_button_square(self):
        self.go(2)
        self.press('?seedType')
        source = self.scope['Sexy'].Resources.FONT_HOUSEOFTERROR16
        for width, height in ((1000, 600), (800, 500)):
            self.wm.mWidth, self.wm.mHeight = width, height
            self.home.refresh(self.dialog)
            cells = {key: (b, style) for b, key, style in self.home.cells}
            glyphs = {b: (font, ch, x, y) for b, font, ch, x, y in self.home.symbols}
            g = Mock()
            self.home.Draw(g)
            for key, symbol, style in [('earlier', '◀', 'list_page'), ('later', '▶', 'list_page'),
                                       ('close', '⏎', 'back'), ('reset', '×', 'reset')]:
                button, current_style = cells[key]
                self.assertEqual((current_style, button.mLabel), (style, ''))
                font, ch, x, y = glyphs[button]
                self.assertEqual(ch, symbol)
                self.assertIs(font.mEffects, source.mEffects)
                expected = 28 if key == 'reset' else (36 if height == 600 else button.mHeight - 6)
                self.assertEqual(font.layer.size, expected * 4 / 3)
                left, top, w, h = self.scope['_glyph_bounds'](font, ch)
                self.assertEqual((left, top), ({'◀': -2, '▶': 0}.get(ch, -4), 6))
                self.assertLessEqual(h, button.mHeight - 6)
                self.assertEqual(x + left, button.mX + (button.mWidth - w) // 2)
                self.assertEqual(y + top, button.mY + (button.mHeight - h) // 2)
                g.DrawString.assert_any_call(ch, x, y)
            reset = cells['reset'][0]
            self.assertEqual(reset.mWidth, reset.mHeight)
            self.assertLess(self.entry.mX + self.entry.mWidth, reset.mX)
            self.assertLess(reset.mX + reset.mWidth, cells['close'][0].mX)
            self.assertGreater(self.entry.mWidth, self.home.mWidth // 2)
            self.home.ButtonDepress(self.scope['_LANGUAGE'])
        colors = self.scope['_BUTTON_COLORS']
        self.assertEqual(len({colors[s] for s in ('action', 'selected', 'reset', 'back', 'list_page')}), 5)
        self.entry.insert('Sunflower')
        self.assertEqual([s[2] for s in self.home.symbols], ['×', '⏎'])
        self.press('reset')
        self.assertEqual((self.home.popup, self.entry.text, self.home.offset), ('seedType', '', 0))
        self.assertEqual([s[2] for s in self.home.symbols], ['×', '⏎', '◀', '▶'])

    def test_picker_labels_keep_font_arrow_even_when_truncated(self):
        self.wm.mWidth, self.wm.mHeight = 800, 500
        self.home.refresh(self.dialog)
        self.go(2)
        button, font, ch, _, _ = self.home.symbols[0]
        self.assertIs(button.mFont, self.home.font)
        self.assertEqual((ch, font.layer.size), ('▼', 23 * 4 / 3))
        with patch.object(self.home, '_caption', return_value='X' * 100):
            self.home.build()
        self.assertTrue(self.home.cells[0][0].mLabel.endswith('…'))
        self.assertEqual(len(self.home.symbols), sum(k.startswith('?') for _, k, _ in self.home.cells))
        for button, font, ch, x, y in self.home.symbols:
            self.assertEqual(ch, '▼')
            self.assertIs(button.mFont, self.home.compact)
            self.assertEqual(font.layer.size, 18 * 4 / 3)
            left, top, width, height = self.scope['_glyph_bounds'](font, ch)
            self.assertEqual(y + top, button.mY + (button.mHeight - height) // 2)
            label_width = button.mFont.StringWidth(button.mLabel)
            start = button.mX + (button.mWidth - label_width) // 2 + button.mTextOffsetX
            self.assertEqual(x + left - (start + label_width), 8)
            right = button.mX + button.mWidth - (x + left + width)
            self.assertGreaterEqual(right, 4)
            self.assertLessEqual(abs(start - button.mX - right), 1)
        self.go(1)
        self.assertFalse(self.home.symbols)

    def test_language_switch_updates_footer_and_picker_without_changing_drafts(self):
        self.assertEqual(self.home.language_button.mLabel, 'English')
        self.go(2)
        self.press('?seedType')
        self.entry.insert('Sunflower')
        self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.assertEqual(self.dialog.mDialogHeader, 'Placement   3/8')
        self.assertEqual(self.home.popup, 'seedType')
        self.assertEqual((self.entry.text, self.entry.hint), ('Sunflower', 'Filter by name'))
        buttons = {key: button.mLabel for button, key, _ in self.home.cells}
        self.assertEqual(buttons['pick=0'], 'Sunflower')
        self.assertEqual(buttons['close'], '')
        self.assertEqual((self.home.language_button.mLabel, self.home.back.mLabel), ('中文', 'Minimize'))
        self.assertEqual(self.sync.settings.panel, {'page': 'place', 'language': 'en'})
        self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.assertEqual(self.entry.hint, '输入名称筛选')
        self.assertEqual(self.home.back.mLabel, '最小化')
        self.assertEqual(self.sync.settings.panel['language'], 'zh')
        self.sync.set_local_state.assert_not_called()
        self.dispatcher.invoke_action.assert_not_called()

    def test_language_persists_when_panel_is_recreated_and_keeps_page(self):
        self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.home.ButtonDepress(self.scope['_NEXT'])
        self.android_menu()
        self.assertEqual(self.dialog.mDialogHeader, 'Abilities   2/8')
        self.assertEqual(self.home.language_button.mLabel, '中文')
        for width, height in ((800, 500), (1000, 600)):
            self.wm.mWidth, self.wm.mHeight = width, height
            self.home.refresh(self.dialog)
            self.assertLess(self.home.next.mX + self.home.next.mWidth, self.home.language_button.mX)
            self.assertLess(self.home.mX + self.home.language_button.mX + self.home.language_button.mWidth,
                            self.home.back.mX)
        self.home.ButtonDepress(self.scope['_LANGUAGE'])
        self.assertEqual(self.dialog.mDialogHeader, '特性与玩法   2/8')

    def test_header_drag_at_same_position_restores_minimize_button(self):
        back = self.home.back
        menu = self.dialog
        self.press('?resource')
        for width, height in ((1000, 600), (800, 500)):
            self.wm.mWidth, self.wm.mHeight = width, height
            self.home.refresh(menu)
            expected = (back.mX, back.mY, back.mWidth, back.mHeight)
            # 原生 Move 即使没有位移，也会通过 ZBCheatDialog.Resize 重排最小化按钮。
            back.Resize(95, menu.mHeight - 70, menu.mWidth - 200, 45)
            with patch.object(self.home, 'build') as build, patch.object(back, 'Resize', wraps=back.Resize) as resize:
                self.home.refresh(menu)
                self.assertEqual((back.mX, back.mY, back.mWidth, back.mHeight), expected)
                self.home.refresh(menu)
                resize.assert_called_once_with(*expected)
                build.assert_not_called()
            self.assertEqual(self.home.popup, 'resource')

    def test_digit_editing_and_delete_does_not_minimize(self):
        self.wm.SetFocus(self.entry)
        self.entry.GotFocus()
        for ch in '123x-4':
            self.entry.KeyChar(ch)
        self.entry.KeyDown(self.keys.Left)
        self.entry.KeyDown(self.keys.Delete)
        self.entry.KeyUp(self.keys.Delete)
        self.assertTrue(self.home.handle_back())
        self.assertIs(self.wm.mFocusWidget, self.entry)
        self.entry.KeyDown(self.keys.Back)
        self.assertEqual(self.entry.text, '12')
        self.wm.mKeyDown[17] = True
        self.entry.KeyDown(ord('A'))
        self.wm.mKeyDown[17] = False
        self.entry.KeyChar('7')
        self.assertEqual(self.entry.text, '7')
        self.entry.KeyDown(self.keys.Return)
        self.assertIs(self.wm.mFocusWidget, self.home)
        self.dispatcher.invoke_action.assert_not_called()

    def test_clipboard_uses_bundled_sdl_and_releases_utf8_buffer(self):
        system = self.scope['System']
        system.AppContext = NS(BaseDirectory='game')
        system.IO = NS(Path=NS(Combine=lambda base, name: base + '/' + name))
        for platform, name in [('darwin', 'libSDL2.dylib'), ('win32', 'SDL2.dll')]:
            self.scope['sys'].platform = platform
            with self.subTest(platform=platform), patch('ctypes.CDLL') as load, patch('ctypes.string_at') as read:
                lib = load.return_value
                lib.SDL_SetClipboardText.return_value = 0
                lib.SDL_GetClipboardText.return_value = 123
                read.return_value = '向日葵'.encode()
                self.scope['_clipboard']('向日葵')
                load.assert_called_once_with('game/' + name)
                lib.SDL_SetClipboardText.assert_called_once_with(read.return_value)
                self.assertEqual(self.scope['_clipboard'](), '向日葵')
                lib.SDL_free.assert_called_once_with(123)

    def android_menu(self):
        ime = Mock(Enabled=False, VirtualKeyboardHeight=1200)
        ime.GetType.return_value = NS(Name='AndroidIMEHandler')
        ime.StartTextComposition.side_effect = lambda: setattr(ime, 'Enabled', True)
        ime.StopTextComposition.side_effect = lambda: setattr(ime, 'Enabled', False)
        self.wm.mIMEHandler = ime
        self.scope['Sexy'].GlobalStaticVars.gPvZActivity = NS(CurrentFocus=object())
        self.app.mScreenScales = NS(InvMapTouchY=lambda y: y / 2)
        self.home.detach(self.dialog)
        self.home = self.scope['InGameMenu'](self.dialog, self.scroll)
        self.home.mWidgetManager = self.wm
        self.entry = self.home.inputs[0]
        self.entry.mWidgetManager = self.wm
        self.entry.GetAbsPos = lambda: NS(Y=96 + self.entry.mY)
        self.home.refresh(self.dialog)
        return ime

    def test_android_touch_keyboard_tracks_visible_area_and_restores_layout(self):
        ime = self.android_menu()
        self.go(7)
        entry = self.entry
        original = entry.mY
        self.wm.SetFocus(entry)
        entry.GotFocus()
        self.assertIsNone(self.wm.mIMEHotWidget)
        entry.TouchEnded(NS(location=NS(X=-1, Y=2)))
        ime.StartTextComposition.assert_not_called()
        tap = NS(location=NS(X=1, Y=2))
        entry.TouchEnded(tap)
        ime.StartTextComposition.assert_called_once_with()
        self.home.refresh(self.dialog)
        self.assertEqual(entry.mY, original)
        ime.VirtualKeyboardHeight = 460
        self.home.refresh(self.dialog)
        self.assertEqual(entry.GetAbsPos().Y + entry.mHeight, 230)
        entry.KeyChar('A')
        self.home.refresh(self.dialog)
        self.assertEqual(entry.GetAbsPos().Y + entry.mHeight, 230)
        self.assertEqual(self.home.drafts['code'], 'A')
        ime.VirtualKeyboardHeight = 1200
        self.home.refresh(self.dialog)
        self.assertEqual(entry.mY, original)
        entry.TouchEnded(tap)
        self.assertEqual(ime.StartTextComposition.call_count, 2)
        ime.VirtualKeyboardHeight = 460
        self.home.refresh(self.dialog)
        entry.LostFocus()
        self.assertFalse(ime.Enabled)
        self.assertEqual(entry.mY, original)
        self.dispatcher.invoke_action.assert_not_called()

    def test_android_lineup_has_no_desktop_clipboard(self):
        self.android_menu()
        self.go(7)
        keys = {key for _, key, _ in self.home.cells}
        self.assertTrue({'?lineup', 'getLineup', 'clear', 'applyLineup'} <= keys)
        self.assertFalse({'copy', 'paste'} & keys)
        self.press('?lineup')
        self.press('pick=0')
        self.assertEqual(self.entry.text, self.home.data['pool'][0][0])
        self.scope['_clipboard'] = Mock()
        self.wm.mKeyDown[17] = True
        self.entry.KeyDown(ord('V'))
        self.scope['_clipboard'].assert_not_called()

    def test_lineup_clipboard_buttons_and_invalid_paste(self):
        self.go(7)
        clip = self.scope['_clipboard'] = Mock()
        code = self.home.data['pool'][0][0]
        self.entry.set_text(code)
        self.press('copy')
        clip.assert_called_once_with(code)
        clip.return_value = ' ab+/\r\ncd== '
        self.press('paste')
        self.assertEqual(self.home.drafts['code'], 'ab+/cd==')
        for text in ('', '!', 'A' * 4097):
            clip.return_value = text
            self.press('paste')
            self.assertTrue(self.home.status)
            self.assertEqual(self.entry.text, 'ab+/cd==')
        self.dispatcher.invoke_action.assert_not_called()

    def test_lineup_shortcuts_and_character_suppression(self):
        self.go(7)
        # Command 和字母同帧按下时，WidgetManager 还没收到 Command。
        self.scope['Keys'] = NS(LeftWindows=91, RightWindows=92)
        for platform, modifier in [('darwin', 91), ('darwin', 92), ('darwin', 17), ('win32', 17)]:
            with self.subTest(platform=platform, modifier=modifier):
                self.scope['sys'].platform = platform
                self.scope['Keyboard'] = NS(GetState=lambda: NS(IsKeyDown=lambda key: key == modifier))
                clip = self.scope['_clipboard'] = Mock(return_value='QUJD')
                self.entry.set_text('YWJj')
                self.wm.mKeyDown[17] = modifier == 17
                for letter in 'ACV':
                    self.entry.KeyDown(ord(letter))
                    self.entry.KeyChar(letter.lower())
                self.wm.mKeyDown[17] = False
                self.assertEqual(clip.call_args_list, [call('YWJj'), call()])
                self.assertEqual(self.entry.text, 'QUJD')
        self.scope['sys'].platform = 'win32'
        self.wm.mKeyDown[91] = True
        self.entry.KeyDown(ord('V'))
        self.entry.KeyChar('v')
        self.assertEqual(self.entry.text, 'QUJDv')

    def test_resources_explicit_apply_and_limits(self):
        self.entry.set_text('1')
        self.press('apply')
        self.assertIn('关卡', self.home.status)
        self.app.mBoard = object()
        for i, (action, _, _, low, high) in enumerate(self.pages.RESOURCES):
            self.press('?resource')
            self.press('pick=' + str(i))
            self.assertEqual(self.entry.text, '')
            self.dispatcher.reset_mock()
            for value in ('', str(high + 1)):
                self.entry.set_text(value)
                self.press('apply')
                self.assertIn(str(high), self.home.status)
            self.entry.set_text(str(low))
            self.dispatcher.invoke_action.assert_not_called()
            self.press('apply')
            self.dispatcher.invoke_action.assert_called_once_with(action, {'value': low})
        self.options.noSunLimit = True
        self.press('?resource')
        self.press('pick=0')
        self.entry.set_text('2147483647')
        self.press('apply')
        self.dispatcher.invoke_action.assert_called_with('setSun', {'value': 2147483647})

    def test_search_and_placement(self):
        self.go(2)
        self.press('?seedType')
        self.entry.insert('Sunflower')
        self.assertEqual(self.home.matches[0][0], 'Sunflower')
        self.press('pick=0')
        self.sync.set_local_state.assert_called_with('placer', 'seedType', 'Sunflower')
        self.press('?row')
        self.press('pick=3')
        self.app.mBoard = object()
        self.press('placePlant')
        self.dispatcher.invoke_action.assert_called_with('placePlant', dict(
            row=2, col=-1, seedType='Peashooter', imitater=False))
        self.home.inputs[0].set_text('801')
        self.press('dropCoin')
        self.assertIn('800', self.home.status)
        self.go(3)
        self.press('removeSelected')
        self.dispatcher.invoke_action.assert_called_with('removeGridItems', dict(
            row=2, col=-1, gridItemType=self.placer.gridItemType))
        self.press('removeGridItems')
        self.dispatcher.invoke_action.assert_called_with('removeGridItems', dict(
            row=-1, col=-1, gridItemType=self.placer.gridItemType))

    def test_native_menu_controls_and_quarter_speed_presets(self):
        self.go(0)
        common = {key for _, key, _ in self.home.cells}
        self.assertTrue({'#autoCollect', '#noCooldown', '#wontLose', '#runBackground'} <= common)
        self.go(5)
        stage = {key for _, key, _ in self.home.cells}
        self.assertTrue({'winLevel', 'global=0.25', 'global=0.5', 'global=1'} <= stage)
        self.press('global=0.25')
        self.dispatcher.invoke_action.assert_called_once_with('setGlobalSpeed', {'value': '0.25'})
        self.press('board=0.25')
        self.dispatcher.invoke_action.assert_called_once()
        self.app.mBoard = object()
        self.speed['global'] = dict(numerator=1, denominator=4)
        self.speed['board'] = dict(id=7, numerator=1, denominator=1)
        self.home.build()
        self.assertEqual([key for _, key, style in self.home.cells if style == 'selected'],
                         ['global=0.25', 'board=1'])
        self.press('board=0.25')
        self.dispatcher.invoke_action.assert_called_with('setBoardSpeed', {'value': '0.25', 'boardId': 7})

    def test_speed_and_save_confirmation(self):
        self.app.mBoard = object()
        self.speed['board'] = dict(id=42, numerator=1, denominator=2)
        self.go(5)
        self.home.inputs[1].insert('2/3')
        result = {'action': 'sync', 'state': {}}
        self.dispatcher.invoke_action.return_value = result
        self.press('board')
        self.dispatcher.invoke_action.assert_called_once_with('setBoardSpeed', {'value': '2/3', 'boardId': 42})
        self.sync.publish_state.assert_called_once_with(result)
        self.press('perfectAccount')
        self.dispatcher.invoke_action.assert_called_once()
        self.press('perfectAccount')
        self.dispatcher.invoke_action.assert_called_with('perfectAccount', {})

    def test_lineup_and_spawn_roundtrip(self):
        self.app.mBoard = object()
        self.go(7)
        self.press('?lineup')
        self.entry.insert('LI4')
        self.assertFalse(self.home.matches)
        self.press('reset')
        self.press('later')
        self.press('pick=15')
        code = self.home.data['pool'][15][0]
        self.assertEqual(self.entry.text, code)
        self.press('applyLineup')
        self.press('applyLineup')
        self.dispatcher.invoke_action.assert_called_with('applyLineup', {'code': code})
        self.dispatcher.invoke_action.return_value = 'abc+/='
        self.press('getLineup')
        self.assertEqual(self.entry.text, 'abc+/=')
        self.go(6)
        self.press('+Pail')
        self.press('+TrafficCone')
        self.press('natural')
        self.dispatcher.invoke_action.assert_called_with('setZombies', dict(types=['Pail', 'TrafficCone'], natural=True))
        self.press('forced')
        self.dispatcher.invoke_action.assert_called_with('setZombies', dict(types=['Pail', 'TrafficCone'], natural=False))

    def test_wave_pagination_and_round_change(self):
        self.go(6)
        status = {'id': 37, 'current': 2}
        self.scope['zombie_waves'].to_dict.return_value = {'status': status}
        table = dict(types=['Pail', 'Normal', 'Flag', 'TrafficCone', 'Door'],
                     rows=[[1, 5, 0, 1, 0]] * 11, flagWaves=[False] * 10 + [True])
        self.dispatcher.invoke_action.return_value = {
            'action': 'sync', 'state': {'waves': {'status': status, 'table': table}}}
        self.press('waves')
        self.assertEqual([s[2] for s in self.home.symbols], ['⏎'])
        self.assertEqual(self.pages.wave_columns(table)[0], [1, 0, 3, 2, 4])
        self.press('col+')
        self.press('row+')
        self.assertEqual((self.home.wave_row, self.home.wave_col), (1, 1))
        self.press('refillZombieWaves')
        self.dispatcher.invoke_action.assert_called_with('refillZombieWaves', {'levelId': 37})
        self.scope['zombie_waves'].to_dict.return_value = {'status': None}
        self.home.refresh(self.dialog)
        self.assertIsNone(self.home.waves)
        self.assertEqual([key for b, key, style in self.home.cells], ['close'])
        self.assertEqual([s[2] for s in self.home.symbols], ['⏎'])


if __name__ == '__main__':
    unittest.main()
