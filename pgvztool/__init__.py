"""
植物娘大战僵尸简易修改器 PGvZTool
by yuchenxi2000
依赖pgvz包
"""
from pgvz.version import MOD_VERSION, SUPPORTED_GAME_VERSIONS
from .cheat import cheat_option, weather
from .cheat_actions import cheat_actions
from .placer import placer
from .speed import speed_control
from .zombie_waves import zombie_waves
from .sync import sync_reg
from .settings import SwitchSettings
from .dispatcher import gui_dispatcher

sync_reg.register('cheat', cheat_option)
sync_reg.register('placer', placer)
sync_reg.register('weather', weather)
sync_reg.register('speed', speed_control, read_only=True)
sync_reg.register('waves', zombie_waves, read_only=True)
sync_reg.settings = SwitchSettings(cheat_option, placer)

# 正式入口在后台导入，先注册状态，再开放游戏主线程的钩子入口。
from . import hook

__version__ = MOD_VERSION
__supported_game_versions__ = SUPPORTED_GAME_VERSIONS

__all__ = [
    "cheat_option", "cheat_actions", "placer", "weather", "sync_reg", "gui_dispatcher",
    "MOD_VERSION", "SUPPORTED_GAME_VERSIONS",
    "__version__", "__supported_game_versions__",
]
