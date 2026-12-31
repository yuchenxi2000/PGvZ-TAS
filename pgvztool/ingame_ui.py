"""游戏内分页修改器。所有控件事件和动作均在游戏主线程处理。"""
import sys

import Lawn
import Sexy
import System

from pgvz.version import MOD_VERSION
from . import ingame_pages as pages
from .cheat import cheat_option, weather
from .dispatcher import gui_dispatcher
from .placer import placer
from .speed import speed_control
from .sync import sync_reg
from .zombie_waves import zombie_waves

if sys.platform == 'darwin':
    import clr
    clr.AddReference('MonoGame.Framework')
    from Microsoft.Xna.Framework.Input import Keyboard, Keys


_PREV, _NEXT, _LANGUAGE, _OPEN_WEB = 900, 901, 902, 903
_LIST_SIZE = 15
_BUTTON_COLORS = {
    'action': (48, 49, 74), 'primary': (38, 88, 76), 'selected': (92, 77, 40),
    'select': (39, 55, 85), 'back': (111, 63, 33), 'list_page': (29, 83, 128), 'reset': (120, 45, 60),
}
_HOVER_COLORS = {'back': (149, 83, 38), 'list_page': (42, 105, 157), 'reset': (160, 57, 73)}
_SYMBOLS = {
    'close': ('back', '⏎'), 'reset': ('reset', '×'),
    'earlier': ('list_page', '◀'), 'later': ('list_page', '▶'),
}


def open_web_console():
    """点击面板右上角的链接时读取 HTTP 服务的实际端口。"""
    port = getattr(sys.modules.get('_pgvz_gui_http'), 'bound_port', None)
    if port is None:
        return None
    url = 'http://localhost:{}'.format(port)
    Lawn.LawnApp.OpenUrl(url)
    return url


def _clipboard(text=None):
    """只在用户主动复制或粘贴时访问 PC 客户端随附的 SDL2。"""
    import ctypes
    name = 'libSDL2.dylib' if sys.platform == 'darwin' else 'SDL2.dll'
    lib = ctypes.CDLL(str(System.IO.Path.Combine(System.AppContext.BaseDirectory, name)))
    if text is not None:
        lib.SDL_SetClipboardText.argtypes = [ctypes.c_char_p]
        if lib.SDL_SetClipboardText(text.encode('utf-8')) != 0:
            raise RuntimeError('SDL_SetClipboardText failed')
        return
    lib.SDL_GetClipboardText.restype = ctypes.c_void_p
    lib.SDL_free.argtypes = [ctypes.c_void_p]
    lib.SDL_free.restype = None
    ptr = lib.SDL_GetClipboardText()
    if not ptr:
        raise RuntimeError('SDL_GetClipboardText failed')
    try:
        return ctypes.string_at(ptr).decode('utf-8')
    finally:
        lib.SDL_free(ptr)


def _fit(font, text, width):
    if font.StringWidth(text) <= width:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if font.StringWidth(text[:mid] + '…') <= width:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + '…'


def _color(r, g, b):
    return Sexy.SexyColor(r, g, b).Color


def _symbol_font(size):
    # StashFont.Duplicate() 返回原对象。单独建一层，复用思源黑体字库和描边。
    source = Sexy.Resources.FONT_HOUSEOFTERROR16
    font = Sexy.StashFont()
    font.AddLayer(source.mSystem.GetFont(size * 4.0 / 3))
    font.mEffects = source.mEffects
    return font


def _glyph_bounds(font, symbol):
    # StashFont.DrawStringLayer 会将描边文字的绘制原点向左上移动描边宽度。
    scale = font.scale
    zero = type(scale).Zero
    effect = font.mEffects
    glyph = font.GetFontLayer(0).GetGlyphs(symbol, zero, zero, scale, 0.0, 0.0, effect.Item1, effect.Item2)[0]
    box = glyph.Bounds
    return box.X - effect.Item2, box.Y - effect.Item2, box.Width, box.Height


def _draw_button(g, button, style):
    x, y, w, h = button.mX, button.mY, button.mWidth, button.mHeight
    over = button.mIsOver
    background = _HOVER_COLORS.get(style, (72, 77, 108)) if over else _BUTTON_COLORS[style]
    g.SetColor(_color(*background))
    g.FillRect(x, y, w, h)
    if style == 'back' or (over and style == 'list_page'):
        border = (255, 211, 115)
    elif style == 'reset':
        border = (255, 148, 156)
    elif style == 'list_page':
        border = (113, 202, 255)
    else:
        border = (221, 181, 96) if style == 'selected' or over else (95, 106, 142)
    g.SetColor(_color(*border))
    g.DrawRect(x, y, w - 1, h - 1)


def _checkbox_image(source):
    width = 38
    icon = Sexy.Image(source, source.mS, source.mT, width, round(width * source.mHeight / source.mWidth))
    icon.mInvScale = source.mInvScale * source.mWidth / width
    return icon


class PageArrow(Sexy.Widget):
    """在原生石质按钮上叠加箭头，点击仍由按钮处理。"""
    def __init__(self):
        super().__init__()
        self.mMouseVisible = False

    def Draw(self, g):
        icon = Sexy.AtlasResources.IMAGE_ACCELERATION_01
        shift = 1 if self.mParent.IsButtonDown() else 0
        mirror = self.mParent.mId == _PREV
        # 石质底图按原高绘制，沿用 Board.DrawTopRightUI 的顶部对齐和按下偏移。
        gap = self.mWidth - icon.mWidth
        x = gap // 2 if mirror else (gap + 1) // 2
        g.DrawImageMirror(icon, x + shift, shift, mirror)


class TextInput(Sexy.IMECompatibleWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.mWantsFocus = True
        self.key = ''
        self.hint = ''
        self.text = ''
        self.cursor = 0
        self.selected = False
        self.delete_release_frame = None
        self.font = Sexy.Resources.FONT_DWARVENTODCRAFT12

    def get_mIMEHotArea(self):
        pos = self.GetAbsPos()
        return Sexy.TRect(int(pos.X), int(pos.Y), self.mWidth, self.mHeight)

    def GotFocus(self):
        super().GotFocus()
        # 安卓的 HandleGlobalIME 会在后台延迟移动届时的热控件，不能用于复用的输入框。
        if self.owner.android_ime is None:
            self.mWidgetManager.mIMEHotWidget = self
        self.selected = bool(self.text)

    def TouchEnded(self, touch):
        super().TouchEnded(touch)
        ime = self.owner.android_ime
        if (ime is None or self.mWidgetManager.mFocusWidget != self
                or not (0 <= touch.location.X < self.mWidth and 0 <= touch.location.Y < self.mHeight)):
            return
        # 用系统返回键收起键盘后，AndroidIMEHandler.Enabled 可能仍为真。
        self._stop_android_ime()
        ime.StartTextComposition()

    def _stop_android_ime(self):
        # 原方法直接解引用 CurrentFocus.WindowToken，切到后台时焦点可能已经丢失。
        ime = self.owner.android_ime
        if ime.Enabled and Sexy.GlobalStaticVars.gPvZActivity.CurrentFocus is not None:
            ime.StopTextComposition()

    def position_above_keyboard(self):
        # VirtualKeyboardHeight 在安卓版实际返回窗口可见区域的高度（物理像素）。
        visible = self.owner.android_ime.VirtualKeyboardHeight
        if visible > 0:
            scales = Sexy.GlobalStaticVars.gSexyAppBase.mScreenScales
            bottom = int(scales.InvMapTouchY(visible))
            top = int(self.GetAbsPos().Y) - self.mY
            y = max(0, min(self.mOldY, bottom - top - self.mHeight))
            if y != self.mY:
                self.Move(self.mX, y)

    def LostFocus(self):
        super().LostFocus()
        self.selected = False
        if self.owner.android_ime is not None:
            if self.mY != self.mOldY:
                self.Move(self.mX, self.mOldY)
            self._stop_android_ime()
        if self.mWidgetManager.mIMEHotWidget == self:
            self.mWidgetManager.mIMEHotWidget = None

    def set_text(self, value):
        self.text = value
        self.cursor = len(value)
        self.selected = False
        self.changed()

    def changed(self):
        self.owner.edited(self.key, self.text)

    def insert(self, text):
        if self.key == 'code':
            text = ''.join(text.split())
            allowed = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+/='
            limit = 4096
        elif self.key == 'search':
            allowed, limit = None, 48
        elif self.key in ('global', 'board'):
            allowed, limit = '0123456789./', 40
        else:
            allowed, limit = '0123456789', 10
        if not text or any(ord(c) < 32 or (allowed and c not in allowed) for c in text):
            return False
        if len(text) + (0 if self.selected else len(self.text)) > limit:
            return False
        if self.selected:
            self.set_text(text)
        else:
            self.text = self.text[:self.cursor] + text + self.text[self.cursor:]
            self.cursor += len(text)
            self.changed()
        return True

    def _shortcut_down(self):
        down = self.mWidgetManager.mKeyDown
        if down[17] or sys.platform != 'darwin':
            return down[17]
        # 同帧按下时，游戏会先派发 A/C/V，再派发左右 Command。
        state = Keyboard.GetState()
        return state.IsKeyDown(Keys.LeftWindows) or state.IsKeyDown(Keys.RightWindows)

    def KeyChar(self, char):
        if not self._shortcut_down():
            self.insert(str(char))

    def KeyDown(self, key):
        keys = Sexy.KeyCode
        if key in (keys.Return, keys.Escape, keys.Tab):
            self.mWidgetManager.SetFocus(self.mParent)
            if key == keys.Escape and self.key == 'search':
                self.owner.close_popup()
        elif int(key) in (65, 67, 86) and self._shortcut_down():
            if int(key) == 65:
                self.selected = bool(self.text)
            else:
                self.owner.clipboard(self, int(key) == 67)
        elif key in (keys.Back, keys.Delete):
            if self.selected:
                self.set_text('')
            else:
                start = self.cursor - int(key == keys.Back)
                if 0 <= start < len(self.text):
                    self.text = self.text[:start] + self.text[start + 1:]
                    self.cursor = start
                    self.changed()
        elif key in (keys.Left, keys.Right, keys.Home, keys.End):
            if key in (keys.Left, keys.Home):
                self.cursor = 0 if self.selected or key == keys.Home else max(0, self.cursor - 1)
            else:
                self.cursor = len(self.text) if self.selected or key == keys.End else min(len(self.text), self.cursor + 1)
            self.selected = False

    def KeyUp(self, key):
        if key == Sexy.KeyCode.Delete:
            self.delete_release_frame = self.mWidgetManager.mUpdateCnt

    def Draw(self, g):
        g.SetColor(_color(247, 207, 108) if self.mHasFocus else _color(116, 123, 162))
        g.FillRect(0, 0, self.mWidth, self.mHeight)
        g.SetColor(_color(48, 72, 106) if self.selected else _color(14, 15, 26))
        g.FillRect(2, 2, self.mWidth - 4, self.mHeight - 4)
        g.SetFont(self.font)
        g.SetColor(_color(246, 246, 255) if self.text else _color(155, 160, 190))
        # 长布阵码只绘制光标附近的部分，保留完整的输入和复制内容。
        start, end = max(0, self.cursor - 100), self.cursor
        while start < end:
            mid = (start + end) // 2
            if self.font.StringWidth(self.text[mid:self.cursor]) > self.mWidth - 23:
                start = mid + 1
            else:
                end = mid
        visible = self.text[start:start + 120] if self.text else self.hint
        g.DrawString(_fit(self.font, visible, self.mWidth - 18), 9, (self.mHeight - 26) // 2)
        if self.mHasFocus and not self.selected and self.mUpdateCnt % 50 < 30:
            g.FillRect(9 + self.font.StringWidth(self.text[start:self.cursor]), 6, 2, self.mHeight - 12)


class InGameMenu(Sexy.Widget, Sexy.ButtonListener):
    def __init__(self, menu, scroll):
        super().__init__()
        self.data = pages.catalog()
        self.scroll = scroll
        ime = menu.mWidgetManager.mIMEHandler
        self.android_ime = ime if ime is not None and str(ime.GetType().Name) == 'AndroidIMEHandler' else None
        panel = sync_reg.settings.panel
        self.page_index = pages.PAGE_KEYS.index(panel.get('page', pages.PAGE_KEYS[0]))
        language = panel.get('language')
        if language is None:
            language = 'zh' if Sexy.Constants.Language == Sexy.Constants.LanguageIndex.zh_cn else 'en'
        self.lang = 1 if language == 'zh' else 2
        self.mWantsFocus = True
        self.mZOrder = -1
        self.previous_focus = None
        self.paused_board = None
        self.status = ''
        self.popup = None
        self.pending = None
        self.speed = {}
        self.waves = None
        self.spawn = []
        self.values = dict(row=-1, col=-1, index=0, resource='setSun', scene='pool', lineup='',
                           mode=self.data['mode'][0][0], tune=self.data['tune'][0][0])
        self.drafts = dict(x='400', y='300', code='', amount='', search='', **{'global': '', 'board': ''})
        self.font = Sexy.Resources.FONT_DWARVENTODCRAFT15
        self.compact = Sexy.Resources.FONT_DWARVENTODCRAFT12
        self.icons = [_checkbox_image(Sexy.AtlasResources.IMAGE_OPTIONS_CHECKBOX0),
                      _checkbox_image(Sexy.AtlasResources.IMAGE_OPTIONS_CHECKBOX1)]
        self.symbol_fonts = {}
        self.back = menu.GetType().GetField('mBackToGameButton').GetValue(menu)
        self.hidden = [scroll] + [menu.GetType().GetField(name).GetValue(menu)
                                  for name in ('mPlusButton', 'mMinusButton')]
        self.web_link = Sexy.HyperlinkWidget(_OPEN_WEB, self)
        self.web_link.SetFont(self.compact)
        self.web_link.mColor = _color(255, 255, 136)
        self.web_link.mOverColor = _color(255, 255, 255)
        # 夜间版将时间戳放到第二行，避免挤占中间的页名。
        version = ('v' + MOD_VERSION).replace('-nightly.', '-nightly\n')
        self.version_labels = []
        for line in version.splitlines():
            label = Lawn.Label(line, self.compact, _color(245, 206, 118))
            label.mMouseVisible = False
            self.version_labels.append(label)
        self.prev = Lawn.GameButton.MakeButton(_PREV, self, '')
        self.next = Lawn.GameButton.MakeButton(_NEXT, self, '')
        self.page_arrows = (PageArrow(), PageArrow())
        self.prev.AddWidget(self.page_arrows[0])
        self.next.AddWidget(self.page_arrows[1])
        self.language_button = Lawn.GameButton.MakeButton(_LANGUAGE, self, '')
        self.AddWidget(self.prev)
        self.AddWidget(self.next)
        self.AddWidget(self.language_button)
        # 复用固定数量的原生按钮，翻页和筛选都不在鼠标回调中增删控件。
        self.buttons = []
        for i in range(36):
            button = Lawn.NewLawnButton(None, i, self)
            button.SetColor(1, _color(255, 224, 113))
            button.mTextOffsetY = -5
            self.AddWidget(button)
            self.buttons.append(button)
        self.inputs = [TextInput(self), TextInput(self)]
        for entry in self.inputs:
            self.AddWidget(entry)
        self.cells = []
        self.labels = []

    def tr(self, zh, en):
        return zh if self.lang == 1 else en

    @property
    def page(self):
        return pages.PAGE_KEYS[self.page_index]

    def _layout_navigation(self):
        # 链接下沿对齐正文上沿，nightly 双行版本号与链接共用同一段高度。
        link = self.web_link
        link.mLabel = self.tr('打开网页端', 'Open Web UI')
        width = link.mFont.StringWidth(link.mLabel)
        height = link.mFont.GetHeight() + 10
        link.Resize(self.mX + self.mWidth - width, self.mY - height, width, height)
        line = min(22, height // len(self.version_labels))
        center = self.mY - height // 2
        side = self.mWidth // 4
        top = center - line * len(self.version_labels) // 2
        for index, label in enumerate(self.version_labels):
            label.mScale = min(1.0, line / self.compact.GetHeight(),
                               side / max(1, self.compact.StringWidth(label.mText)))
            label.Resize(self.mX, top + line * index, side, line)
        self.language_button.SetLabel(self.tr('English', '中文'))
        self.back.SetLabel(self.tr('最小化', 'Minimize'))

    def _layout(self, menu, width, height):
        menu.Resize(12, 10, width - 24, height - 20)
        self.Resize(32, 86, menu.mWidth - 64, menu.mHeight - 86)
        self._layout_navigation()
        w = min(130, self.mWidth // 7)
        self.prev.Resize(0, self.mHeight - 65, w, 60)
        self.next.Resize(w + 10, self.mHeight - 65, w, 60)
        for arrow in self.page_arrows:
            arrow.Resize(0, 0, w, 60)
        back_x = self.mX + self.mWidth - w - 24
        self._back_bounds = (back_x, menu.mHeight - 65, w + 24, 60)
        self.language_button.Resize(back_x - self.mX - w - 10, self.mHeight - 65, w, 60)
        self.build()

    def _release_pause(self):
        # 只撤销本面板施加的手动暂停。换关后旧 Board 可能已经被释放。
        if self.paused_board is None:
            return
        board = self.paused_board.Target
        self.paused_board = None
        if board is not None and System.Object.ReferenceEquals(board, Sexy.GlobalStaticVars.gLawnApp.mBoard):
            board.mManualPaused = False

    def _sync_pause(self):
        app = Sexy.GlobalStaticVars.gLawnApp
        board = app.mBoard
        mode = Lawn.GameMode
        if (board is None or app.mGameScene != Lawn.GameScenes.Playing
                or app.mGameMode in (mode.ChallengeZenGarden, mode.TreeOfWisdom, mode.Intro, mode.Upsell)
                or board.mLevelComplete or board.mBoardFadeOutCounter >= 0 or board.mNextSurvivalStageCounter > 0):
            self._release_pause()
            return
        if self.paused_board is not None and not System.Object.ReferenceEquals(self.paused_board.Target, board):
            self.paused_board = None
        if not board.mManualPaused and not board.mPaused:
            self.paused_board = System.WeakReference(board)
            board.mManualPaused = True

    def RemovedFromManager(self, manager):
        # 在选项里关闭作弊会直接移除整个悬浮窗，不经过最小化。
        self._release_pause()
        super().RemovedFromManager(manager)

    def detach(self, menu):
        self._release_pause()
        if self.mParent is None:
            return
        self.popup = self.pending = self.waves = None
        self.status = ''
        wm = menu.mWidgetManager
        if wm.mFocusWidget in [self] + self.inputs:
            wm.SetFocus(self.previous_focus.Target if self.previous_focus is not None else None)
        self.previous_focus = None
        for widget in self.version_labels + [self.web_link]:
            if widget.mParent is not None:
                menu.RemoveWidget(widget)
        menu.RemoveWidget(self)

    def refresh(self, menu):
        if self.scroll.mParent is None:
            self.detach(menu)
            return
        self._sync_pause()
        wm = menu.mWidgetManager
        opening = self.mParent is None
        if opening:
            for widget in self.hidden:
                widget.SetVisible(False)
            menu.AddWidget(self)
            for widget in self.version_labels + [self.web_link]:
                menu.AddWidget(widget)
            if wm.mFocusWidget is not None:
                self.previous_focus = System.WeakReference(wm.mFocusWidget)
            wm.SetFocus(self)
        if opening or (menu.mX, menu.mY, menu.mWidth, menu.mHeight) != (12, 10, wm.mWidth - 24, wm.mHeight - 20):
            self._layout(menu, wm.mWidth, wm.mHeight)
        elif self.popup == 'waves':
            self._refresh_waves()
        elif not self.popup and self.page in ('stage', 'place', 'tools', 'display'):
            if self._snapshot() != self.snapshot:
                self.build()
        # 按住骷髅时，原生 Move 即使没有位移也会重排最小化按钮。
        back = self.back
        if (back.mX, back.mY, back.mWidth, back.mHeight) != self._back_bounds:
            back.Resize(*self._back_bounds)
        if self.android_ime is not None and self.android_ime.Enabled and wm.mFocusWidget in self.inputs:
            wm.mFocusWidget.position_above_keyboard()
        for button, key, style in self.cells:
            if style == 'check':
                on = self._checked(key)
                if button.mButtonImage != self.icons[int(on)]:
                    button.mButtonImage = self.icons[int(on)]
                    button.MarkDirty()

    def _snapshot(self):
        if self.page == 'stage':
            return speed_control.current()
        if self.page in ('place', 'tools'):
            return placer.to_dict(pages.PLACER_LISTS)
        if self.page == 'display':
            return weather.enabled, weather.rain, weather.storm

    def _checked(self, key):
        if key.startswith('+'):
            return key[1:] in self.spawn
        field = key[1:]
        return getattr(placer if field in pages.PLACER_FLAGS else cheat_option, field)

    def _options(self, name):
        return self.data[self.values['scene'] if name == 'lineup' else name]

    def _selected(self, name):
        if name in pages.PLACER_LISTS:
            return str(getattr(placer, name))
        if name == 'weather':
            return weather.enabled, weather.rain, weather.storm
        return self.values[name]

    def _caption(self, name):
        selected = self._selected(name)
        for opt in self._options(name):
            if opt[0] == selected:
                return opt[self.lang]
        return self.tr('请选择', 'Choose')

    def _label(self, text, x, y, w, h, color=(245, 206, 118)):
        font = self.font if self.font.StringWidth(text) <= w - 8 else self.compact
        self.labels.append((font, _fit(font, text, w - 8), x, y, w, h, color))

    def _measure_symbol(self, symbol, size):
        if size not in self.symbol_fonts:
            self.symbol_fonts[size] = _symbol_font(size)
        font = self.symbol_fonts[size]
        return font, _glyph_bounds(font, symbol)

    def _cell(self, key, label, x, y, w, h, style='action'):
        if not key:
            self._label(label, x, y, w, h)
            return
        if key.startswith('@'):
            field = key[1:]
            entry = self.inputs[self.used]
            self.used += 1
            if entry.key != field or self.drafts[field] != entry.text:
                entry.key = field
                entry.text = self.drafts[field]
                entry.cursor = len(entry.text)
                entry.selected = False
            entry.hint = label
            if field in ('x', 'y'):
                self._label(label, x, y, 38, h)
                x, w = x + 38, w - 38
                entry.hint = '0–800' if field == 'x' else '0–600'
            entry.Resize(x + 4, y + 3, w - 8, h - 6)
            if self.android_ime is not None:
                entry.mOldY = entry.mY
            entry.SetVisible(True)
            return
        symbol = None
        if key.startswith('?'):
            name = key[1:]
            label = (label + '  ' if label else '') + self._caption(name)
            style, symbol = 'select', '▼'
        elif key in _SYMBOLS:
            style, symbol = _SYMBOLS[key]
        check = key.startswith(('#', '+'))
        if check:
            style = 'check'
        button = self.buttons[len(self.cells)]
        self.cells.append((button, key, style))
        button.Resize(x + 3, y + 3, w - 6, h - 6)
        width = w - (49 if check else 16)
        if style == 'select':
            # 与两档正文字号一致，切换小字时重新测量三角占用的宽度。
            for text_font, size in ((self.font, 23), (self.compact, 18)):
                font, (left, top, sw, sh) = self._measure_symbol(symbol, size)
                extra = sw + 8
                if text_font.StringWidth(label) + extra <= width:
                    break
            button.mFont = text_font
            width -= extra
        else:
            button.mFont = self.font if self.font.StringWidth(label) <= width else self.compact
        button.mLabel = _fit(button.mFont, label, width)
        button.mLabelJustify = -1 if check else 0
        button.mTextOffsetX = 42 if check else 0
        if symbol:
            # 下拉框的名称与三角整体居中，独立按钮只按符号的实际边界居中。
            if style == 'select':
                text_width = button.mFont.StringWidth(button.mLabel)
                start = (button.mWidth - text_width - extra) // 2
                button.mTextOffsetX = start - (button.mWidth - text_width) // 2
                sx = button.mX + start + text_width + 8 - left
            else:
                size = min(28 if key == 'reset' else 36, button.mHeight - 6)
                font, (left, top, sw, sh) = self._measure_symbol(symbol, size)
                sx = button.mX + (button.mWidth - sw) // 2 - left
            sy = button.mY + (button.mHeight - sh) // 2 - top
            self.symbols.append((button, font, symbol, sx, sy))
        button.mButtonOffsetY = max(0, (h - 6 - self.icons[0].mHeight) // 2) if check else 0
        button.mButtonImage = self.icons[int(self._checked(key))] if check else None
        button.SetColor(0, _color(243, 244, 255))
        button.SetVisible(True)

    def _row(self, row, *specs):
        y = row * self.body // self.rows
        height = (row + 1) * self.body // self.rows - y
        for col, spec in enumerate(specs):
            x = col * self.mWidth // len(specs)
            w = (col + 1) * self.mWidth // len(specs) - x
            self._cell(spec[0], spec[self.lang], x, y, w, height, spec[3] if len(spec) > 3 else 'action')

    def build(self):
        self.cells = []
        self.labels = []
        self.symbols = []
        self.used = 0
        self.body = self.mHeight - 87
        self.rows = 7
        self.snapshot = self._snapshot()
        title = pages.PAGES[self.page_index][self.lang]
        self.mParent.mDialogHeader = '{}   {}/{}'.format(title, self.page_index + 1, len(pages.PAGES))
        if self.popup == 'waves':
            self._wave_view()
        elif self.popup:
            self._picker()
        elif self.page in ('common', 'traits', 'display'):
            self._toggles()
        elif self.page == 'stage':
            self._stage()
        elif self.page in ('place', 'tools'):
            layout = pages.PLACE if self.page == 'place' else pages.TOOLS
            self.rows = len(layout)
            for r, specs in enumerate(layout):
                self._row(r, *specs)
        elif self.page == 'spawn':
            self._spawn()
        else:
            self._lineup()
        for button in self.buttons[len(self.cells):]:
            button.SetVisible(False)
        for entry in self.inputs[self.used:]:
            entry.SetVisible(False)
        self.MarkDirty()

    def _resource(self):
        for key, zh, en, low, high in pages.RESOURCES:
            if self.values['resource'] == key:
                return key, low, 2147483647 if key == 'setSun' and cheat_option.noSunLimit else high

    def _toggles(self):
        groups = {'common': pages.COMMON, 'traits': pages.TRAITS, 'display': pages.DISPLAY}[self.page]
        if self.page == 'common':
            self.rows = 8
            self._row(0, ('?resource', '', ''), ('@amount', '输入数值', 'Value'),
                      ('apply', '应用', 'Apply', 'primary'), ('', '', ''))
        elif self.page == 'display':
            self.rows = 8
            self._row(0, ('?weather', '天气', 'Weather'), ('playKonamiSound', '彩蛋音效  ↑↑↓↓←→←→ BA', 'Konami Sound'),
                      ('toggleFullscreen', '切换全屏', 'Fullscreen'))
        start = self.rows - 7
        self._row(start, *[('', zh, en) for zh, en, items in groups])
        for r in range(6):
            specs = []
            for _, _, items in groups:
                if r < len(items):
                    key, zh, en = items[r]
                    if key == 'runBackground' and self.android_ime is not None:
                        key, zh, en = pages.MOBILE_OPTION
                    specs.append(('#' + key, zh, en))
                else:
                    specs.append(('', '', ''))
            self._row(start + r + 1, *specs)

    def _stage(self):
        for r, specs in enumerate(pages.STAGE):
            self._row(r, *specs)
        self.speed = self.snapshot
        combined = 1.0
        for i, (scope, zh, en, presets) in enumerate((
                ('global', '全局速度', 'Global', pages.GLOBAL_PRESETS),
                ('board', '关卡速度', 'Board', pages.BOARD_PRESETS))):
            state = self.speed[scope]
            current = None
            if state and state['denominator']:
                current = state['numerator'] / state['denominator']
                combined *= current
            else:
                combined = 0
            value = '  {:.7g}×'.format(current) if current is not None else '  —'
            self._row(3 + i * 2, ('', zh + value, en + value), ('@' + scope, '整数或 1/N' if not i else '小数或分数',
                       'N or 1/N' if not i else 'Decimal or ratio'),
                      (scope, '应用速度', 'Apply Speed', 'primary'))
            self._row(4 + i * 2, *[(scope + '=' + p, p + '×', p + '×',
                                   'selected' if current == float(p) else 'action') for p in presets])
        self.summary = self.tr('合计 ', 'Combined ') + ('{:.7g}×'.format(combined) if combined else '—')

    def _spawn(self):
        entries = [('+' + k, zh, en) for k, zh, en in self.data['zombies']]
        entries.extend([('natural', '自然出怪', 'Natural', 'primary'), ('forced', '强制出怪', 'Forced', 'primary'),
                        ('waves', '查看出怪列表', 'Wave List', 'primary')])
        for row in range(7):
            self._row(row, *entries[row * 5:row * 5 + 5])

    def _lineup(self):
        self.rows = 6
        self._row(0, *[('scene=' + k, zh, en, 'selected' if self.values['scene'] == k else 'action')
                       for k, zh, en in pages.SCENES])
        self._row(1, ('?lineup', '预设阵型', 'Preset'), ('getLineup', '读取当前布阵码', 'Read Board'))
        actions = []
        if self.android_ime is None:
            self._row(2, ('', '布阵码  ·  选择预设、粘贴或手动输入', 'Lineup code  ·  Choose, paste or type'))
            actions.extend([('copy', '复制', 'Copy'), ('paste', '粘贴', 'Paste')])
        else:
            self._row(2, ('', '布阵码  ·  选择预设或手动输入', 'Lineup code  ·  Choose or type'))
        self._row(3, ('@code', '输入布阵码', 'Enter lineup code'))
        actions.extend([('clear', '清空', 'Clear'), ('applyLineup', '应用布阵码', 'Apply Lineup', 'primary')])
        self._row(4, *actions)
        length = len(self.drafts['code'])
        self._row(5, ('', '当前 {} 个字符'.format(length), '{} characters'.format(length)))

    def _picker(self):
        name = self.popup
        query = self.drafts['search'].lower().strip()
        first = 1 if name == 'lineup' else 0
        self.matches = [item for item in self._options(name)
                        if not query or any(query in str(t).lower() for t in item[first:3])]
        self.count = max(1, (len(self.matches) + _LIST_SIZE - 1) // _LIST_SIZE)
        self.offset %= self.count
        height = self.body // self.rows
        back_x = self.mWidth * 2 // 3
        self._cell('@search', self.tr('输入名称筛选', 'Filter by name'), 0, 0, back_x - height, height)
        self._cell('reset', '', back_x - height, 0, height, height)
        self._cell('close', '', back_x, 0, self.mWidth - back_x, height)
        current = self._selected(name)
        start = self.offset * _LIST_SIZE
        for i, item in enumerate(self.matches[start:start + _LIST_SIZE]):
            row, col = divmod(i, 3)
            y = (row + 1) * self.body // 7
            self._cell('pick=' + str(start + i), item[self.lang], col * self.mWidth // 3, y,
                       self.mWidth // 3, (row + 2) * self.body // 7 - y, 'selected' if item[0] == current else 'action')
        if not self.matches:
            self._row(3, ('', '没有匹配项', 'No matches'))

        count = '{} / {}   ·   {}'.format(self.offset + 1, self.count, len(self.matches))
        total = ('', count + ' 项', count + ' items')
        if self.count > 1:
            self._row(6, ('earlier', '', ''), total, ('later', '', ''))
        else:
            self._row(6, total)

    def _refresh_waves(self, force=False):
        status = zombie_waves.to_dict()['status']
        if status is None:
            if self.waves is not None:
                self.waves = None
                self.build()
            return
        if not self.waves or self.waves['status']['id'] != status['id'] or force:
            self.waves = self._invoke('getZombieWaves', levelId=status['id'])['state']['waves']
            self.wave_row = max(0, status['current'] - 1) // 6
            self.wave_col = 0
            self.build()
        elif status != self.waves['status']:
            self.waves['status'] = status
            self.build()

    def _wave_view(self):
        if not self.waves:
            self._row(3, ('', '当前关卡没有可用的出怪表', 'No waves available for this level'))
            self._row(6, ('close', '', ''))
            return
        table = self.waves['table']
        rows = table['rows']
        current = self.waves['status']['current']
        order, totals = pages.wave_columns(table)
        n = max(1, (len(order) + 3) // 4)
        m = max(1, (len(rows) + 5) // 6)
        self.wave_col %= n
        self.wave_row %= m
        cols = order[4 * self.wave_col:4 * self.wave_col + 4]
        names = {item[0]: item[self.lang] for item in self.data['zombieType']}
        self.rows = 10
        wave = '{}/{}'.format(current, len(rows))
        self._row(0, ('', '当前波 ' + wave, 'Wave ' + wave), ('jump', '定位当前波', 'Current'),
                  ('refillZombieWaves', '重新填充', 'Refill'), ('close', '', ''))
        def row_at(index, texts, color):
            for j, text in enumerate(texts):
                self._label(text, j * self.mWidth // 6, index * self.body // 10,
                            self.mWidth // 6, self.body // 10, color)
        gold = (247, 207, 108)
        row_at(1, [self.tr('波次', 'Wave')] + [names.get(table['types'][c], table['types'][c]) for c in cols]
               + [''] * (4 - len(cols)) + [self.tr('合计', 'Total')], gold)
        for i in range(6):
            k = 6 * self.wave_row + i
            if k >= len(rows):
                break
            row = rows[k]
            label = ('⚑ ' if table['flagWaves'][k] else '') + str(k + 1)
            color = (122, 246, 193) if k + 1 == current else (158, 164, 187) if k < current else (240, 241, 253)
            row_at(2 + i, [label] + [str(row[c] or '') for c in cols] + [''] * (4 - len(cols)) + [str(sum(row))], color)
        row_at(8, [self.tr('合计', 'Total')] + [str(totals[c]) for c in cols] +
               [''] * (4 - len(cols)) + [str(sum(totals))], gold)
        pos = '{}/{}    {}/{}'.format(self.wave_row + 1, m, self.wave_col + 1, n)
        self._row(9, ('row-', '上组波次', 'Prev Waves'), ('row+', '下组波次', 'Next Waves'), ('', pos, pos),
                  ('col-', '上组种类', 'Prev Types'), ('col+', '下组种类', 'Next Types'))

    def Draw(self, g):
        for button, _, style in self.cells:
            if style != 'check':
                _draw_button(g, button, style)
        for button, font, symbol, x, y in self.symbols:
            g.SetFont(font)
            g.SetColor(_color(255, 224, 113) if button.mIsOver else _color(243, 244, 255))
            g.DrawString(symbol, x, y)
        for font, text, x, y, w, h, color in self.labels:
            g.SetColor(_color(*color))
            g.SetFont(font)
            g.DrawString(text, x + (w - font.StringWidth(text)) // 2, y + (h - font.GetHeight()) // 2)
        g.SetFont(self.compact)
        g.SetColor(_color(244, 222, 163))
        if self.page == 'common' and not self.popup:
            _, low, high = self._resource()
            g.DrawString('{} – {}'.format(low, high), 3 * self.mWidth // 4 + 12, self.body // 16 - 13)
        hint = self.status
        if self.page == 'stage' and not self.popup:
            hint = (hint + '    ' if hint else '') + self.summary
        if not hint and self.page == 'common' and not self.popup:
            hint = self.tr('左上角可选资源与进度', 'Choose resources or progress above')
        left = self.next.mX + self.next.mWidth + 12
        g.DrawString(_fit(self.compact, hint, self.language_button.mX - left - 12), left, self.mHeight - 49)

    def edited(self, key, text):
        self.drafts[key] = text
        self.pending = None
        self.status = ''
        if key == 'search':
            self.offset = 0
            self.build()
        elif key == 'code':
            self.values['lineup'] = ''
            self.build()

    def clipboard(self, entry, copy):
        if self.android_ime is not None:
            self.status = self.tr('剪贴板不可用', 'Clipboard unavailable')
            return
        try:
            if copy:
                if entry.text:
                    _clipboard(entry.text)
                    self.status = self.tr('已复制', 'Copied')
                else:
                    self.status = self.tr('没有可复制的文本', 'Nothing to copy')
            elif not entry.insert(_clipboard()):
                self.status = self.tr('剪贴板内容为空、格式不符或过长', 'Empty, invalid or too long')
        except Exception:
            self.status = self.tr('剪贴板不可用', 'Clipboard unavailable')

    def close_popup(self):
        self.popup = None
        self.waves = None
        self.status = ''
        self.build()

    def _choose(self, value):
        name = self.popup
        if name in pages.PLACER_LISTS:
            current = getattr(placer, name)
            if not isinstance(current, str):
                value = System.Enum.Parse(current.GetType(), value)
            sync_reg.set_local_state('placer', name, value)
        elif name == 'weather':
            for k, flag in zip(('enabled', 'rain', 'storm'), value):
                sync_reg.set_local_state('weather', k, flag)
        else:
            self.values[name] = value
            if name == 'resource':
                self.drafts['amount'] = ''
            if name == 'lineup':
                self.drafts['code'] = value
        self.close_popup()

    def _invoke(self, name, **args):
        result = gui_dispatcher.invoke_action(name, args)
        if isinstance(result, dict) and result.get('action') == 'sync':
            sync_reg.publish_state(result)
        return result

    def _action(self, key):
        app = Sexy.GlobalStaticVars.gLawnApp
        args = {}
        if key == 'apply':
            key, low, high = self._resource()
            text = self.drafts['amount']
            if not text or not low <= int(text) <= high:
                self.status = self.tr('请输入 ', 'Enter ') + '{} – {}'.format(low, high)
                return
            args['value'] = int(text)
        elif key.split('=')[0] in ('global', 'board'):
            scope, _, preset = key.partition('=')
            key = 'setGlobalSpeed' if scope == 'global' else 'setBoardSpeed'
            args['value'] = preset or self.drafts[scope]
            if scope == 'board' and self.speed['board']:
                args['boardId'] = self.speed['board']['id']
        elif key in ('enterLevel', 'setGameMode'):
            args['mode'] = self.values['mode']
        elif key == 'playBackgroundMusic':
            args['tune'] = self.values['tune']
        elif key in ('natural', 'forced'):
            args = dict(types=list(self.spawn), natural=key == 'natural')
            key = 'setZombies'
        elif key == 'applyLineup':
            if not self.drafts['code']:
                self.status = self.tr('请先输入布阵码', 'Enter a lineup code')
                return
            args['code'] = self.drafts['code']
        elif self.page in ('place', 'tools'):
            values = dict(self.values)
            values.update(placer.to_dict(tuple(pages.PLACER_LISTS) + pages.PLACER_FLAGS))
            if key == 'dropCoin':
                for axis, limit in (('x', 800), ('y', 600)):
                    if not self.drafts[axis] or int(self.drafts[axis]) > limit:
                        self.status = '{}  0 – {}'.format(axis.upper(), limit)
                        return
                    values[axis] = int(self.drafts[axis])
            key, args = pages.placement_action(key, values)
        if app.mBoard is None and key not in (
                'toggleFullscreen', 'setGlobalSpeed', 'playBackgroundMusic', 'playKonamiSound',
                'setMoney', 'setChocolate', 'setTreeHeight', 'setAdventureLevel', 'setFinishedAdventure',
                'completeAccount', 'perfectAccount', 'enterLevel', 'enterMoonEndless', 'setGameMode',
                'givePottedPlant', 'giveAllPottedPlants'):
            self.status = self.tr('请先进入关卡', 'Enter a level first')
            return
        if key in ('completeAccount', 'perfectAccount', 'applyLineup', 'loseLevel'):
            if self.pending != key:
                self.pending = key
                self.status = self.tr('再次点击确认操作', 'Click again to confirm')
                return
        self.pending = None
        result = self._invoke(key, **args)
        if key == 'getLineup':
            self.drafts['code'] = result
            self.values['lineup'] = ''
        self.status = self.tr('已执行', 'Done')
        if 'value' in args:
            self.status = self.tr('已设置为 ', 'Set to ') + str(args['value'])

    def _click(self, key):
        self.status = ''
        if key != self.pending:
            self.pending = None
        if key.startswith('?'):
            self.popup = key[1:]
            self.drafts['search'] = ''
            selected = self._selected(self.popup)
            self.offset = next((i // _LIST_SIZE for i, opt in enumerate(self._options(self.popup))
                                if opt[0] == selected), 0)
        elif key.startswith('pick='):
            self._choose(self.matches[int(key[5:])][0])
            return
        elif key == 'close':
            self.close_popup()
            return
        elif key == 'reset':
            self.offset = 0
            self.drafts['search'] = ''
        elif key in ('earlier', 'later'):
            self.offset += 1 if key == 'later' else -1
        elif key.startswith('#'):
            group = 'placer' if key[1:] in pages.PLACER_FLAGS else 'cheat'
            sync_reg.set_local_state(group, key[1:], not self._checked(key))
        elif key.startswith('+'):
            if key[1:] in self.spawn:
                self.spawn.remove(key[1:])
            else:
                self.spawn.append(key[1:])
        elif key == 'waves':
            self.popup = 'waves'
            self._refresh_waves(True)
        elif key == 'refillZombieWaves':
            self.waves = self._invoke(key, levelId=self.waves['status']['id'])['state']['waves']
            self.status = self.tr('已重新填充', 'Waves refilled')
        elif key == 'jump':
            self.wave_row = max(0, self.waves['status']['current'] - 1) // 6
        elif key in ('row-', 'row+'):
            self.wave_row += 1 if key == 'row+' else -1
        elif key in ('col-', 'col+'):
            self.wave_col += 1 if key == 'col+' else -1
        elif key.startswith('scene='):
            self.values['scene'] = key[6:]
            self.values['lineup'] = ''
        elif key == 'clear':
            self.edited('code', '')
        elif key in ('copy', 'paste'):
            self.inputs[0].selected = True
            self.clipboard(self.inputs[0], key == 'copy')
            self.inputs[0].selected = False
        else:
            self._action(key)
        self.build()

    def KeyDown(self, key):
        if key == Sexy.KeyCode.Escape:
            self.mParent.BackButtonPress()
        elif key in (Sexy.KeyCode.Left, Sexy.KeyCode.Right) and not self.popup:
            self.ButtonDepress(_PREV if key == Sexy.KeyCode.Left else _NEXT)

    def handle_back(self):
        if self.mParent is None:
            return False
        wm = self.mWidgetManager
        if wm.mFocusWidget in self.inputs:
            entry = wm.mFocusWidget
            if entry.delete_release_frame != wm.mUpdateCnt:
                wm.SetFocus(self)
            entry.delete_release_frame = None
            return True
        if self.popup:
            self.close_popup()
            return True
        return False

    def ButtonDepress(self, key):
        self.mWidgetManager.SetFocus(self)
        try:
            if key == _OPEN_WEB:
                self.pending = None
                self.status = open_web_console() or self.tr('网页服务未启动', 'Web server unavailable')
                self.MarkDirty()
            elif key == _LANGUAGE:
                self.lang = 2 if self.lang == 1 else 1
                self.pending = None
                self.status = ''
                self._layout_navigation()
                self.build()
                sync_reg.settings.set_panel(page=self.page, language=self.tr('zh', 'en'))
            elif key in (_PREV, _NEXT):
                self.pending = None
                self.page_index = (self.page_index + (-1 if key == _PREV else 1)) % len(pages.PAGES)
                self.close_popup()
                sync_reg.settings.set_panel(page=self.page)
            elif 0 <= key < len(self.cells):
                self._click(self.cells[key][1])
        except Exception as error:
            self.pending = None
            self.status = {
                'InvalidSpeed': self.tr('无效速度，范围 0.01–100', 'Invalid speed (0.01–100)'),
                'SpeedBoardChanged': self.tr('关卡已切换', 'Board changed'),
                'WavesUnavailable': self.tr('出怪表不可用', 'Waves unavailable'),
                'MusicUnavailable': self.tr('游戏曲目不可用', 'Track unavailable'),
            }.get(type(error).__name__, self.tr('未能执行，请检查输入与场景', 'Check input and scene'))
            Sexy.Debug.Log(Sexy.DebugType.Error, '[pgvztool] in-game action: {}'.format(error))

    def ButtonPress(self, key, clicks=1):
        Sexy.GlobalStaticVars.gLawnApp.PlaySample(Sexy.Resources.SOUND_GRAVEBUTTON)

    def ButtonMouseMove(self, key, x, y):
        pass

    def ButtonMouseEnter(self, key):
        pass

    ButtonMouseLeave = ButtonDownTick = ButtonMouseEnter
