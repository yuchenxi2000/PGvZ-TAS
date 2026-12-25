"""在游戏主线程读写修改器开关，独立于原生玩家和关卡存档。"""
import json
from pathlib import Path

import Sexy
from System.IO import Directory, File

from .ingame_pages import PLACER_FLAGS


class SwitchSettings:
    def __init__(self, cheat, placer):
        self._objects = {'cheat': cheat, 'placer': placer}
        self.groups = frozenset(self._objects)
        self._values = {}
        self._path = None
        self._dirty = False
        self.loaded = False

    def load(self):
        if self.loaded:
            return
        self.loaded = True
        try:
            storage = Sexy.GlobalStaticVars.gSexyAppBase.applicationStoragePath
            self._path = Path(storage) / 'docs' / 'userdata' / 'pgvztool-settings.json'
            # 只允许恢复当前版本已有的布尔开关。排除 placer.active 等临时状态。
            for group, obj in self._objects.items():
                fields = PLACER_FLAGS if group == 'placer' else None
                self._values[group] = {k: v for k, v in obj.to_dict(fields).items() if isinstance(v, bool)}
            if not self._path.is_file():
                return
            with open(str(self._path), encoding='utf-8-sig') as stream:
                saved = json.load(stream)
            if not isinstance(saved, dict):
                raise ValueError('expected a settings object')
            for group, values in self._values.items():
                data = saved.get(group)
                if not isinstance(data, dict):
                    continue
                obj = self._objects[group]
                for key in values:
                    value = data.get(key)
                    if not isinstance(value, bool) or value == values[key]:
                        continue
                    try:
                        setattr(obj, key, value)
                        values[key] = getattr(obj, key)
                    except Exception as error:
                        self._log('restore {}.{}'.format(group, key), error)
        except Exception as error:
            self._log('load', error)

    def update(self, state):
        """只合并已生效的字段，避免把临时脚本修改写入设置。"""
        touched = False
        for group, fields in state.items():
            values = self._values.get(group)
            if values is None:
                continue
            for key, value in fields.items():
                if key not in values or not isinstance(value, bool):
                    continue
                touched = True
                if values[key] != value:
                    values[key] = value
                    self._dirty = True
        if not touched or not self._dirty:
            return
        temp = str(self._path) + '.tmp'
        try:
            Directory.CreateDirectory(str(self._path.parent))
            with open(temp, 'w', encoding='utf-8') as stream:
                json.dump(self._values, stream, indent=2, sort_keys=True)
            # 同游戏的 WriteBufferNewToFile，文件关闭后在同一目录替换。
            File.Move(temp, str(self._path), True)
            self._dirty = False
        except Exception as error:
            self._log('save', error)
            try:
                File.Delete(temp)
            except Exception:
                pass

    def _log(self, operation, error):
        Sexy.Debug.Log(Sexy.DebugType.Error, '[pgvztool.settings] {} {}: {}'.format(operation, self._path, error))
