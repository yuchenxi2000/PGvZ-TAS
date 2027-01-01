# 示例脚本

本目录包含 PGvZ-TAS 的示例脚本。

框架入门、公开 API、运行与调试方法见[脚本编写指南](../docs/mod/user-guide/scripting.md)。

## 使用方法

1. 把整个 `scripts/` 目录复制到游戏的 `mods/` 下。在游戏内修改器中点击「打开网页端」，等页眉显示「可操作」。
2. 在「调试」页发送以下代码，将泳池十二炮示例的控制对象导入调试作用域：

   ```python
   from scripts import script_pe12
   ```

   首次导入会执行 `scripts/__init__.py`，注册整包示例。若要在调试作用域访问全部控制对象，
   可用 `from scripts import *`。请在进入目标关卡前完成导入。若在已运行的关卡中导入，
   新注册的普通生成器要等下一次进入关卡才会启动。
3. 暂停示例、恢复或卸载时，可继续在同一调试作用域发送相应语句：

   ```python
   from pgvz import script_manager

   script_pe12.Off()                       # 暂停
   script_pe12.On()                        # 恢复
   script_manager.Unregister(script_pe12)  # 卸载
   ```

依赖 `pgvz` 的示例应等游戏初始化完成后导入。顶层 `mods/*.py` 在更早的启动阶段执行，
直接把示例移到该层可能触发 [Board 静态初始化问题](../docs/mod/internals/game-startup-and-mod-loading.md#board-静态初始化与墓碑关卡越界)。

## 脚本功能简介

1. beghouled.py: 自动游玩「僵尸迷阵」和「僵尸迷阵 旋风」

2. me10.py: 月夜无尽经典十炮自动脚本。如果没有摆阵型，本脚本会自动摆阵型，然后跳到4002flags。进入「屋顶(无限)」后，脚本会自动设置场景为月夜，摆阵型，然后开始自动打无尽。如果你想从头开始手动布阵，请使用修改器的“进入月夜无尽”功能，摆完阵型再使用该脚本

3. pe12.py: 「泳池(无限)」经典十二炮自动脚本。如果没有摆阵型，本脚本会自动摆阵型，然后跳到4002flags

4. slotmachine.py: 自动通关「拉霸」。理论上只需要转出四个三阳光便可通关

5. whackazombie.py: 在「打僵尸」中自动用锤子攻击僵尸
