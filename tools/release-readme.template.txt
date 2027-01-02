PGvZTool v{{MOD_VERSION}} for PGvZ v{{GAME_VERSION}}
使用指南  ·  English guide below

===== 安装 =====

退出游戏并解压压缩包。升级前请备份自己修改过的文件。

Windows 自动安装
双击 cp-cheat-mods.bat，完成后启动游戏。

Windows 和安卓手动安装
1. 打开对应的 mods 目录。Windows 路径可直接粘贴到文件资源管理器地址栏。
   Windows   %APPDATA%\ZBC\PlantGirlsVsZombies\mods
   安卓      /storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods
2. 升级时先把旧版 pgvz/、pgvztool/、gui/、cheat-gui.py 和旧入口 cheat.py 移出 mods。
3. 将本包中的 pgvz/、pgvztool/、gui/ 和 cheat-gui.py 直接复制到 mods，启动游戏。

===== 游戏内修改器 =====

在「选项」中勾选「开启作弊」，点悬浮 + 打开面板。点「上一页」「下一页」翻页，点 English 或「中文」切换面板语言。

1 常用修改        2 特性与玩法      3 场地放置        4 清理与工具
5 显示与彩蛋      6 关卡与速度      7 出怪设置        8 布阵

战斗中打开面板会自动暂停，点「最小化」恢复之前的暂停状态。休闲花园和智慧树照常运行。

常用操作
- 第 1 页「无冷却种植」只刷新卡片。要免扣阳光，请另开「植物免费」。
- 第 6 页可分别调整全局和关卡速度。只想放慢当前关卡时，将全局设为 1×，关卡设为 0.25×。
- 点带 ▼ 的按钮可搜索和浏览列表。桌面端支持 Ctrl+A、Ctrl+C、Ctrl+V，macOS 也支持 ⌘A、⌘C、⌘V。安卓点输入框调出软键盘，跨应用复制粘贴布阵码请用网页端。

===== 网页端 =====

点面板右上角「打开网页端」，或在本机浏览器访问 http://localhost:58080。网页支持离线使用，等页眉显示「可操作」后即可开始。
要在浏览器中操作时保持战斗运行，请收起游戏内面板。桌面端还需开启「后台运行」。

游戏内和网页共用开关。网页语言可在页眉单独切换。
编辑地形时，点「读取当前地形」，选画笔后点选或拖动格子，点「实施修改」应用到当前关卡。换关后请重新读取。

===== 场地放置 =====

游戏内第 3 页放置，第 4 页清理。网页端按以下步骤操作。
1. 在「场地」页选择植物、僵尸、场地物品、掉落物等类型。
2. 选择行列和其他属性。
3. 在「场地放置」或「场地移除」卡片点击对应按钮。

===== 轻松放置 =====

1. 在游戏内第 3 页或网页「场地」页的「对象选择」卡片打开「启用轻松放置」。
2. 设置「轻松放置模式」和要放置的对象。
3. 进入关卡后点击轻松放置按钮。图标随放置模式和所选对象变化。
   电脑版布局中，按钮在横向卡槽左侧。手机版布局中，按钮通常在阳光栏与进度条之间，铲子和手套同时显示时在进度条与菜单之间。
4. 在 PC 上左键放置，右键退出轻松放置。
5. 在安卓上点按场地放置，再点轻松放置按钮退出。
6. 在传送门关卡使用传送门模式时，先点击要移动的传送门，再点击可放置的空格子。
7. 使用放大模式时，点击草坪格子放大，再次点击或按 Esc／返回恢复。

===== 波数信息 =====

在游戏内第 5 页或网页「关卡与显示」页打开「显示波数信息」。电脑版布局的波数和倒计时显示在钱栏与关卡名之间，空间不足时在钱栏左侧分三行显示。手机版布局在右下角分三行显示，TAS 按钮和计时会自动上移。

===== TAS 工具 =====

在游戏内第 2 页或网页「基础」页的「常用修改」中打开「启用 TAS」。进入支持的关卡后，游戏右下角会出现以下按钮。

Save  保存当前游戏状态
Undo  回到上一个保存点。实时游玩时首次回退会先保存当前状态。
Redo  前进到下一个保存点
Adv   运行一帧后暂停

按钮下方用 t 显示游戏时间，保留两位小数。每 100 帧对应 1.00 秒。

===== 保存与重置设置 =====

启动游戏时自动恢复开关、面板语言和上次使用的页面。速度、天气、下拉选择和输入草稿不保存。
同一存档目录的玩家共用设置。要重置，请先退出游戏，再从 mods 的上一级目录删除 docs/userdata/pgvztool-settings.json。玩家进度不受影响。

===== 自定义快捷键 =====

在 mods 的上一级目录新建 keybinds.txt，每行填写一个「功能名 = 按键」。以下示例用 Q 选第一张卡，用回车暂停。

seed_1 = Q
pause = Enter

修改后重启游戏。
快捷键配置说明
https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/keybinds.md

===== 自定义代码 =====

在网页「调试」页输入 Python 代码，点「发送代码」，在「执行结果」查看输出。
脚本编写指南
https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/scripting.md

===== 常见问题排查 =====

1. 无法打开游戏内面板
   检查「开启作弊」是否已勾选。确认游戏版本与本说明顶部的版本匹配。
   即使只用游戏内面板，也要复制整个 gui/ 文件夹。替换文件后请完全重启游戏。

2. 网页打不开
   保持游戏运行，用同一设备的浏览器打开面板底部显示的地址。
   确认 cheat-gui.py 直接放在 mods 下，备份脚本请移出此目录。
   Windows 上若 mods 同级的 user_config.json 中有 "ironpython_enabled": false，请改为 true 后重启。

3. 网页一直初始化、重连或报告错误
   切回游戏等待加载完成。若网页空白，重新复制完整的 gui/ 文件夹并重启游戏。
   如有「连接错误」，请查看页面下方的「执行结果」。遇到导入错误，请从同一发布包重新安装。

4. 网页按钮没有效果
   确认页眉显示「可操作」。若提示等待游戏执行，请切回游戏。
   如果结果未确认，先检查游戏中的实际变化再决定是否重发。
   若开关状态不一致，刷新网页并检查其他模组是否在修改同一设置。

5. 安卓启动黑屏或闪退
   先暂时移出其他模组再试。若文件缺失，可更换文件管理器重新解压并复制。

6. 快捷键无效
   修改 keybinds.txt 后请重启游戏。若输入法拦截快捷键，请切换英文输入法后再试。

===== 启动错误日志 =====

在 mods/pgvztool-error.log 中按时间查找本次启动的错误。正常启动不会更新日志。
如果提示端口占用，检查是否同时运行了多个游戏实例。没有日志时，请确认 mods 目录可写且已启用 IronPython。
反馈问题时请附游戏版本、修改器版本和完整错误信息。
https://github.com/yuchenxi2000/PGvZ-TAS/issues

===== 源码和许可证 =====

https://github.com/yuchenxi2000/PGvZ-TAS
MIT License
随包提供 Vue {{VUE_VERSION}} 和 Element Plus {{ELEMENT_PLUS_VERSION}}。

===== 致谢 =====

布阵码数据来自 PvZToolkit，感谢 lmintlcx。
本项目布阵码格式和 PvZToolkit 兼容，不保证和其他项目兼容。


============================================================
English Guide
============================================================

PGvZTool v{{MOD_VERSION}} for PGvZ v{{GAME_VERSION}}
User Guide

===== Installation =====

Close the game and extract the archive. Back up any files you customized before upgrading.

Automatic installation on Windows
Double-click cp-cheat-mods.bat, then start the game.

Manual installation on Windows and Android
1. Open the mods folder. On Windows, paste the path into File Explorer.
   Windows   %APPDATA%\ZBC\PlantGirlsVsZombies\mods
   Android   /storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods
2. When upgrading, move the old pgvz/, pgvztool/, gui/, cheat-gui.py and any legacy cheat.py out of mods.
3. Copy pgvz/, pgvztool/, gui/ and cheat-gui.py from this archive directly into mods. Start the game.

===== In-game panel =====

Enable cheats in Options and select the floating +. Use Prev and Next to turn pages. Select English or 中文 to change the panel language.

1 Essentials        2 Abilities         3 Placement         4 Cleanup & Tools
5 Display & Extras  6 Stage & Speed     7 Zombie Spawns     8 Lineups

Opening the panel pauses combat. Minimize restores the previous pause state. Zen Garden and the Tree of Wisdom continue running.

Common tasks
- On page 1, No Cooldown refreshes cards. Enable Free Plants separately to remove sun costs.
- On page 6, set Global to 1× and Board to 0.25× to slow only the current level.
- Use the ▼ controls to browse and search lists. Text fields support Ctrl+A, Ctrl+C and Ctrl+V, plus ⌘A, ⌘C and ⌘V on macOS. On Android, tap a field to open the keyboard and use the web UI to copy and paste lineup codes.

===== Web UI =====

Select Open Web UI at the top right or visit http://localhost:58080 on the same device. The web UI works offline. Wait for “Ready” in the header.
To keep combat running while using the browser, minimize the panel. On desktop, also enable Run Unfocused on page 1.

The web UI shares switches with the game. Choose the web UI language in the header.
To edit terrain, select Read Current Terrain, choose a brush and click or drag across cells. Apply Changes updates the active level. Read the terrain again after switching levels.

===== Board Placement =====

Use page 3 for placement and page 4 for cleanup in the game. In the web UI, follow these steps.
1. In the Board tab, choose a plant, zombie, grid item, drop, or other object type.
2. Choose the row, column, and any other properties.
3. Click the corresponding button in the “Place” or “Remove” card.

===== Easy Place =====

1. On page 3 or in the web UI’s Board tab under “Object Selection,” turn on “Enable Easy Place.”
2. Set “Easy Place Mode” and choose what to place.
3. Enter a level and click the Easy Place button. Its icon changes with the placement mode and selected object.
   In the desktop layout, the button sits to the left of the horizontal seed bank. In the mobile layout, it usually sits between the sun counter and the progress meter. When both the shovel and glove are visible, it sits between the meter and the menu.
4. On PC, left-click to place and right-click to exit Easy Place.
5. On Android, tap the board to place and tap the Easy Place button again to exit.
6. In a portal level, use Portal mode to select a portal, then choose an empty cell where it can be placed.
7. In Zoom Mode, click or tap a lawn cell to zoom in. Click or tap again, press Esc, or use Back to restore the view.

===== Wave Info =====

On page 5 or in the web UI’s Stage & Display tab, turn on “Show Wave Info.” In the desktop layout, the wave count and timers sit between the coin counter and the level name. When space is tight, they appear on three lines to the left of the coin counter. In the mobile layout, they appear on three lines in the lower-right corner. The TAS buttons and timer move up to make room.

===== TAS Tool =====

Turn on “Enable TAS” on page 2 or under Basics → Common Cheats in the web UI. In supported levels, four buttons appear in the lower-right corner.

Save — save the current game state
Undo — return to the previous save point. The first undo from live play saves the current state before going back.
Redo — move forward to the next save point
Adv — advance one frame, then pause

Below the buttons, t shows in-game time to two decimal places. Every 100 frames is 1.00 second.

===== Saving and resetting settings =====

The game restores your switches, panel language and last page at startup. Speed, weather, dropdown selections and drafts reset between launches.
All profiles in the same save folder share these settings. To reset them, exit the game and delete docs/userdata/pgvztool-settings.json from the parent folder of mods. Player progress is unaffected.

===== Custom Keybinds =====

Create keybinds.txt in the parent folder of mods. Enter one binding per line. This example assigns Q to the first seed slot and Enter to pause.

seed_1 = Q
pause = Enter

Restart the game to apply your changes.
Keybind guide (Chinese)
https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/keybinds.md

===== Custom Code =====

Enter Python code in the web UI’s Debug tab. Select Send Code and check the output under Result.
Scripting guide (Chinese)
https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/scripting.md

===== Troubleshooting =====

1. The in-game panel will not open
   Enable cheats in Options. Check that your game version matches the one at the top of this guide.
   The in-game panel needs the entire gui/ folder. Fully restart the game after replacing files.

2. The web UI will not open
   Keep the game running and open the address shown at the bottom of the panel on the same device.
   Place cheat-gui.py directly in mods and move any backup scripts out of that folder.
   On Windows, if user_config.json next to mods contains "ironpython_enabled": false, change it to true and restart.

3. The page keeps loading, reconnecting or reporting errors
   Switch back to the game and wait for loading to finish. If the page is blank, replace the entire gui/ folder and restart.
   For connection errors, check Result at the bottom of the page. If a module failed to load, reinstall from a single release archive.

4. Web controls have no effect
   Wait for “Ready” in the header. If a command is waiting for the game, switch back to it.
   If a result is unconfirmed, check the game before resending the command.
   If switches disagree, refresh the page and check for other mods changing the same settings.

5. Black screen or crash on Android
   Temporarily remove other mods and try again. If files are missing, use another file manager to extract and copy them.

6. Custom keybinds do not work
   Restart the game after editing keybinds.txt. If your input method intercepts keys, try an English keyboard layout.

===== Startup Error Log =====

Check mods/pgvztool-error.log for errors from the current launch. Successful launches leave the log untouched.
If the ports are busy, check for other game instances. If no log appears, check that mods is writable and IronPython is enabled.
Include the game version, mod version and full error message when reporting an issue.
https://github.com/yuchenxi2000/PGvZ-TAS/issues

===== Source and License =====

https://github.com/yuchenxi2000/PGvZ-TAS
MIT License
Bundled libraries include Vue {{VUE_VERSION}} and Element Plus {{ELEMENT_PLUS_VERSION}}.

===== Credits =====

Lineup data comes from PvZToolkit. Thanks to lmintlcx.
This project's lineup-code format is compatible with PvZToolkit, but compatibility with other tools is not guaranteed.
