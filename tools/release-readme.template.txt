PGvZTool v{{MOD_VERSION}} for PGvZ v{{GAME_VERSION}}
使用方法 README

本压缩包已经内置 Vue {{VUE_VERSION}} 和 Element Plus {{ELEMENT_PLUS_VERSION}}。
网页控制台不需要联网也可以打开和使用。
安装前请确认游戏版本是 v{{GAME_VERSION}}。

===== PC 安装 =====

安装或升级前请完全退出游戏。升级时先备份自己修改过的文件。

方法一：自动安装
1. 解压本压缩包。
2. 双击运行 cp-cheat-mods.bat。
3. 启动游戏。
4. 在选项中勾选「开启作弊」后点悬浮 +，或在浏览器中打开 http://localhost:58080。

方法二：手动安装
1. 打开 mods 目录：
   C:\Users\{用户名}\AppData\Roaming\ZBC\PlantGirlsVsZombies\mods
   将 {用户名} 替换为 C:\Users 下当前 Windows 账户的文件夹名。AppData 默认隐藏，可将完整路径粘贴到文件资源管理器地址栏打开。
2. 升级时先移除旧版的 pgvz/、pgvztool/、gui/ 和 cheat-gui.py。若仍有旧版 cheat.py，也请移出 mods 或改成以 .disabled 结尾。
3. 把解压目录中的这些文件和文件夹复制进去：
   cheat-gui.py
   pgvz\
   pgvztool\
   gui\
4. 启动游戏。
5. 在选项中勾选「开启作弊」后点悬浮 +，或在浏览器中打开 http://localhost:58080。

===== 安卓安装 =====

1. 完全退出游戏并解压本压缩包。
2. 用文件管理器打开 mods 目录：
   /storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods
3. 升级时先备份自己修改过的文件，并移除旧版的 pgvz/、pgvztool/、gui/、cheat-gui.py 和 cheat.py。
4. 把解压目录中的这些文件和文件夹复制到 mods 目录：
   cheat-gui.py
   pgvz\
   pgvztool\
   gui\
5. 启动游戏，在选项中勾选「开启作弊」后点悬浮 +，或在浏览器中打开 http://localhost:58080。

===== 使用提示 =====

在游戏选项中勾选「开启作弊」，点悬浮 + 即可打开游戏内修改器。左上角显示修改器版本，点右上角「打开网页端」可在浏览器中使用地形和调试功能。底部两键循环切换八页，重启后仍保留上次页码。

点「最小化」旁的 English 或「中文」可切换面板语言，游戏和网页语言不受影响。开关、面板语言和上次使用的页面统一保存在 mods 上一级目录下的 docs/userdata/pgvztool-settings.json，同一目录的玩家共用。电脑和手机都会在启动时自动恢复设置。旧版浏览器里的开关和旧页码文件不会导入。退出游戏后删除此 JSON 文件即可重置设置。

1. 启动游戏后打开网页，等页眉显示「可操作」再使用普通功能。
2. 点击「基础」「场地」「关卡与显示」「出怪与布阵」「地形」或「调试」切换功能页。页眉的语言选项可在中文和英文之间切换。
3. 在「地形」页点击「读取当前地形」，再选择画笔，点击格子或拖动矩形编辑草稿。点击「实施修改」时，背景、6×9 格子与六行类型会写入当时的关卡。
4. 同一设备可在多个标签页或浏览器打开网页。后打开的页面会读取游戏当前状态，已连接的页面共享设置更新。
5. 安装或使用遇到问题时，可参看下方的常见问题排查和启动错误日志说明。

===== 场地放置 =====

1. 在“场地”页选择植物、僵尸、场地物品、掉落物等类型。
2. 选择行列和其他属性。
3. 在「场地放置」或「场地移除」卡片点击对应按钮。

===== 轻松放置 =====

1. 在「场地」页的「对象选择」卡片打开「启用轻松放置」。
2. 设置「轻松放置模式」和要放置的对象。
3. 进入关卡后点击轻松放置按钮。图标随放置模式和所选对象变化。
   电脑版布局中，按钮在横向卡槽左侧。手机版布局中，按钮通常在阳光栏与进度条之间，铲子和手套同时显示时在进度条与菜单之间。
4. 在 PC 上左键放置，右键退出轻松放置。
5. 在安卓上点按场地放置，再点轻松放置按钮退出。
6. 在传送门关卡使用传送门模式时，先点击要移动的传送门，再点击可放置的空格子。
7. 使用放大模式时，点击草坪格子放大，再次点击或按 Esc／返回恢复。

===== 波数信息 =====

在「关卡与显示」页打开「显示波数信息」。电脑版布局的波数和倒计时显示在钱栏与关卡名之间，空间不足时在钱栏左侧分三行显示。手机版布局中显示在进度条下方。

===== TAS 工具 =====

在「基础」页的「常用修改」中打开「启用 TAS」。进入支持的关卡后，游戏右下角会出现以下按钮。

Save：保存当前游戏状态
Undo：回到上一个保存点。从实时游玩状态第一次回退时，会先保存当前状态。
Redo：前进到下一个保存点
Adv：逐帧，运行一帧后暂停

按钮下方用 t 显示游戏时间，保留两位小数。每 100 帧对应 1.00 秒。

===== 自定义快捷键 =====

可以重新绑定选择种子包、铲子、手套、轻松放置、TAS 按钮、暂停、加速和玉米炮等快捷键。
在 mods 目录的上一级新建 keybinds.txt，每行填写一个「功能名 = 按键」，例如：

seed_1 = Q
pause = Enter

修改后重启游戏应用该按键映射。
已适配中文等常见非英文输入法下的字母和数字快捷键，桌面版还会自动关闭输入法选词框。
完整配置说明：https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/keybinds.md

===== 自定义代码 =====

在「调试」页的「输入 Python 代码」卡片输入代码，点击「发送代码」后，游戏会在 IronPython 环境中执行。结果显示在页面下方的「执行结果」。
网页自动显示当前游戏的 Python 调试端口。获取失败时会显示原因并禁用「发送代码」。

脚本编写文档：https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/scripting.md
项目源码：https://github.com/yuchenxi2000/PGvZ-TAS

===== 常见问题排查 =====

1. 点击悬浮 + 没有打开游戏内修改器
   如果没有看到悬浮 +，请在游戏选项中勾选「开启作弊」。
   先确认安装或替换文件后已经完全重启游戏。
   检查游戏版本是否是修改器支持的版本，如果不是请更新游戏至受支持的版本，或者下载支持该游戏版本的修改器。
   检查 mods 目录下是否缺少文件，对比该目录下的 cheat-gui.py、pgvz/、pgvztool/ 和 gui/ 是否和发布包中的对应文件一致。

2. 打不开修改器网页
   确认游戏正在运行，安装或替换文件后已经完全重启游戏。
   点击游戏内面板右上角「打开网页端」。如需手动输入，使用面板底部显示的地址。
   PC 上如果在 mods 同级的 user_config.json 中看到了 "ironpython_enabled": false，请改为 true 后重启。未设置时，游戏默认启用 IronPython。
   确认 mods 文件夹顶层存在且只存在一个作为入口使用的 cheat-gui.py；备份文件不要保留 .py 扩展名。
   Android 应使用同一台手机内的浏览器访问；PC 用户也应使用本机浏览器访问。
   Android 上可尝试重新解压并复制，必要时更换文件管理器。
   仍然打不开时，请查看 mods/pgvztool-error.log 中本次启动的 HTTP 服务异常。

3. 网页一直初始化、重连或显示「连接错误」
   显示「初始化中，请切回游戏」时，可切回游戏等待首次状态同步。Windows 上关闭「后台运行」也能完成初始化，普通游戏操作会等到常规更新恢复后执行。
   显示「正在重连，3秒后重试...」时，确认游戏仍在运行。网页会自动尝试恢复连接。
   显示「连接错误」时，查看「执行结果」中的具体错误。在当前修改器地址后加 /api/status 也可检查后台加载结果，ready 为 false 表示还在加载，error 非空时可查看错误。
   显示「当前游戏版本不受支持」时，核对页眉的游戏版本和发布包标注的适用版本。
   若状态地址返回 404，请确认 cheat-gui.py、pgvz/、pgvztool/ 和 gui/ 来自同一发布包并重启游戏。

4. 网页空白或内容缺失
   检查 gui 文件夹是否完整。完全退出游戏，删除 mods 中的旧 gui 目录，再从同一发布包完整复制。启动游戏后刷新所有旧的修改器标签页。
   如果 /api/status 正常返回但网页仍然空白，请检查浏览器控制台中的脚本和资源加载错误。

5. 按钮没有效果
   先确认页眉显示「可操作」。看到「已发送，切回游戏后生效」时，请切回游戏处理指令。看到「执行成功」时，游戏已返回结果。
   「速度控制」显示「等待游戏执行」时，也请切回游戏。
   如果网页提示部分指令的执行结果未确认，先回游戏检查是否生效，再决定是否重发。
   安装或替换入口和 Python 包后必须完全重启游戏，只刷新网页不会重新加载 Python 文件。
   确认 pgvz 和 pgvztool 来自同一发布包。完全退出游戏，删除这两个旧目录后重新复制；如果网页执行结果显示包导入异常，也应先重新复制它们。
   仍然无效时，请保留网页“执行结果”中的完整异常信息。
   如果只有某项功能无法使用，请核对游戏版本是否与发布包匹配。问题仍存在时，可附上两项版本和完整错误，到 GitHub 提交 issue（https://github.com/yuchenxi2000/PGvZ-TAS/issues）。

6. 安卓上启动黑屏或闪退
   如果同时安装了很多模组，可以暂时移出其他顶层 .py 文件，保留本修改器的 cheat-gui.py、pgvz/、pgvztool/ 和 gui/ 后重试。

7. 文件复制后仍然异常
   请重新解压并复制。某些安卓文件管理器在解压或覆盖复制时可能漏文件。

8. 自定义快捷键无效
   修改 keybinds.txt 后请重启游戏。
   本修改器已适配常见非英文输入法；如果当前输入法仍然拦截快捷键，请切换到英文输入法后再试。

9. 修改器显示的状态与游戏内不一致
   游戏内修改器和网页共用开关状态。「无冷却种植」只消除卡片冷却。免除阳光消耗请单独勾选「植物免费」。
   「全局速度」影响整个游戏。「关卡速度」只影响当前关卡的游戏逻辑。
   如果其他选项显示不一致，请检查是否还有其他模组或调试工具在修改同一设置。

===== 启动错误日志 =====

启动出错时，修改器会把时间、出错阶段和异常详情追加到 mods/pgvztool-error.log。正常启动不会创建、清空或更新日志。
排查时请按时间找到本次启动的记录。如果 HTTP 端口全部被占用，请检查其他游戏实例、本地服务和重复的入口脚本。
如果没有本次启动的记录，请确认游戏已启用 IronPython、cheat-gui.py 位于 mods 顶层且目录可写。入口没有运行时无法生成日志。

===== 源码和许可证 =====

源码：https://github.com/yuchenxi2000/PGvZ-TAS
许可证：MIT License

===== 致谢 =====

布阵码数据来自 PvZToolkit，感谢 lmintlcx。
本项目布阵码格式和 PvZToolkit 兼容，不保证和其他项目兼容。


============================================================
English Guide
============================================================

PGvZTool v{{MOD_VERSION}} for PGvZ v{{GAME_VERSION}}
User Guide

This release bundles Vue {{VUE_VERSION}} and Element Plus {{ELEMENT_PLUS_VERSION}} locally.
The web console works without an internet connection.
Before installing, make sure your game version is v{{GAME_VERSION}}.

===== PC Installation =====

Fully exit the game before installing or upgrading. Back up any files you modified before upgrading.

Option 1: automatic install
1. Extract this archive.
2. Double-click cp-cheat-mods.bat.
3. Start the game.
4. Enable cheats in Options and click the floating +, or open http://localhost:58080 in your browser.

Option 2: manual install
1. Open the mods folder:
   C:\Users\{username}\AppData\Roaming\ZBC\PlantGirlsVsZombies\mods
   Replace {username} with your Windows account folder name under C:\Users. AppData is hidden by default. Paste the full path into File Explorer’s address bar to open it.
2. When upgrading, remove the old pgvz/, pgvztool/, gui/, and cheat-gui.py. If you still have a legacy cheat.py, move it out of mods or give it a .disabled extension.
3. Copy these files and folders from the extracted package into mods.
   cheat-gui.py
   pgvz\
   pgvztool\
   gui\
4. Start the game.
5. Enable cheats in Options and click the floating +, or open http://localhost:58080 in your browser.

===== Android Installation =====

1. Fully exit the game and extract this archive.
2. Open the mods folder in your file manager:
   /storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods
3. When upgrading, back up any files you changed and remove the old pgvz/, pgvztool/, gui/, cheat-gui.py, and cheat.py.
4. Copy these files and folders from the extracted package into mods.
   cheat-gui.py
   pgvz\
   pgvztool\
   gui\
5. Start the game, enable cheats in Options and tap the floating +, or open http://localhost:58080 in your browser.

===== Usage Notes =====

Enable cheats in the game options and click the floating + to open the in-game panel. The mod version appears at the top left. Click Open Web UI at the top right to access Terrain and Debug in your browser. Prev and Next cycle through eight pages. The panel remembers your page across restarts.

Click English or 中文 next to Minimize to switch the panel language independently of the game and web console. Switches, panel language and the last page are restored at startup on desktop and mobile. All profiles in the same save folder share docs/userdata/pgvztool-settings.json under the parent folder of mods. Old browser settings and the old page file are ignored. To reset these settings, exit the game and delete the JSON file.

1. Start the game, open the web console, and wait for the header to show “Ready” before using regular controls.
2. Use the Basics, Board, Stage & Display, Spawns & Lineup, Terrain, or Debug tab to switch features. The language selector in the header switches between Chinese and English.
3. In Terrain, click “Read Current Terrain,” choose a brush, then click cells or drag a rectangle to edit the draft. “Apply Changes” writes the background, 6×9 cell grid, and six row types to the level active when the command runs.
4. You can open the web console in multiple tabs or browsers on the same device. Each new page loads the current game state, and connected pages share setting updates.
5. For help with installation or usage, see Troubleshooting and Startup Error Log below.

===== Board Placement =====

1. In the Board tab, choose a plant, zombie, grid item, drop, or other object type.
2. Choose the row, column, and any other properties.
3. Click the corresponding button in the “Place” or “Remove” card.

===== Easy Place =====

1. In the Board tab’s “Object Selection” card, turn on “Enable Easy Place.”
2. Set “Easy Place Mode” and choose what to place.
3. Enter a level and click the Easy Place button. Its icon changes with the placement mode and selected object.
   In the desktop layout, the button sits to the left of the horizontal seed bank. In the mobile layout, it usually sits between the sun counter and the progress meter. When both the shovel and glove are visible, it sits between the meter and the menu.
4. On PC, left-click to place and right-click to exit Easy Place.
5. On Android, tap the board to place and tap the Easy Place button again to exit.
6. In a portal level, use Portal mode to select a portal, then choose an empty cell where it can be placed.
7. In Zoom Mode, click or tap a lawn cell to zoom in. Click or tap again, press Esc, or use Back to restore the view.

===== Wave Info =====

In Stage & Display, turn on “Show Wave Info.” In the desktop layout, the wave count and timers sit between the coin counter and the level name. When space is tight, they appear on three lines to the left of the coin counter. In the mobile layout, they appear below the progress meter.

===== TAS Tool =====

In the Basics tab, turn on “Enable TAS” in “Common Cheats.” In supported levels, four buttons appear in the lower-right corner.

Save — save the current game state
Undo — return to the previous save point. The first undo from live play saves the current state before going back.
Redo — move forward to the next save point
Adv — advance one frame, then pause

Below the buttons, t shows in-game time to two decimal places. Every 100 frames is 1.00 second.

===== Custom Keybinds =====

You can rebind shortcuts for seed packet selection, shovel, glove, Easy Place, TAS actions, pause, speed-up, cob cannons, and more.
Create keybinds.txt in the parent directory of mods and add entries in the “action = key” format, one per line.

seed_1 = Q
pause = Enter

Restart the game to apply your keybinds.
Letter and number shortcuts support common non-English input methods. On desktop, IME candidate windows are also dismissed automatically.
Full configuration guide: https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/keybinds.md

===== Custom Code =====

In the Debug tab’s “Python Code” card, enter code and click “Send Code” to run it in the game’s IronPython environment. The response appears under “Result” at the bottom of the page.
The Debug tab shows the current game's Python debug port. If detection fails, the page shows the reason and disables “Send Code”.

Scripting guide (Chinese): https://github.com/yuchenxi2000/PGvZ-TAS/blob/main/docs/mod/user-guide/scripting.md
Project source: https://github.com/yuchenxi2000/PGvZ-TAS

===== Troubleshooting =====

1. The floating + does not open the in-game panel
   If the floating + is missing, enable cheats in Options.
   Make sure you fully restarted the game after installing or replacing files.
   Check that the mod supports your game version. If needed, update the game to a supported version or download a mod release that supports your version.
   Check for missing files in mods by comparing cheat-gui.py, pgvz/, pgvztool/, and gui/ with their counterparts in the release package.

2. Cannot open the modifier page
   Make sure the game is running and was fully restarted after installation or file replacement.
   Select Open Web UI at the top right of the in-game panel. For manual access, use the address shown at the bottom of the panel.
   On PC, if user_config.json next to mods contains "ironpython_enabled": false, change it to true and restart the game. The game enables IronPython by default when the setting is absent.
   Make sure there is exactly one active cheat-gui.py entry in the top level of the mods folder. A backup must not retain the .py extension.
   On Android, use a browser on the same phone. On PC, use a browser on the same computer.
   On Android, extract and copy the package again, using another file manager if necessary.
   If the page still won't open, check mods/pgvztool-error.log for HTTP errors from this launch.

3. The page keeps initializing or reconnecting, or reports “Connection error”
   If the header shows “Initializing. Please switch back to the game.”, you can switch back to let the first sync finish. On Windows, initial sync also works with “Run In Background” off. Regular actions wait until normal game updates resume.
   If it shows “Reconnecting, retrying in 3s...”, check that the game is still running. The page retries automatically.
   If it shows “Connection error”, check “Result” for the full error. You can also append /api/status to the active modifier address. A ready value of false means loading is still in progress. The error field shows any loading error.
   If the page shows “Unsupported Game Version”, compare the game version in the header with the version supported by the release package.
   If the status URL returns 404, check that cheat-gui.py, pgvz/, pgvztool/, and gui/ all came from the same release, then restart the game.

4. The page is blank or missing content
   Check that the gui folder is complete. Fully exit the game, delete the old gui directory from mods, and copy it again from the same release package. After restarting the game, refresh all previously opened mod tabs.
   If /api/status works but the page stays blank, check the browser console for script or resource loading errors.

5. Buttons do nothing
   Check that the header shows “Ready”. If “Result” says “Sent. Takes effect when you switch back to the game”, return to the game so it can process the command. “Command completed” confirms that the game returned a result.
   If “Speed Control” shows “Waiting for the game”, return to the game to let the command run.
   If the page says command results are unconfirmed, check the game before sending those commands again.
   Fully restart the game after installing or replacing the entry and Python packages. Refreshing the page does not reload Python files in the game.
   Make sure pgvz and pgvztool came from the same release package. Fully exit the game, delete both old directories, and copy them again. If the page reports a package-import error, recopy these directories first.
   If buttons still do nothing, keep the full error shown under “Result”.
   If one feature does not work, check that the game version matches the release package. If the problem persists, report both versions and the full error at https://github.com/yuchenxi2000/PGvZ-TAS/issues.

6. Android black screen or crash on startup
   If you have many mods installed, temporarily move the other top-level .py files out of mods. Keep this mod’s cheat-gui.py, pgvz/, pgvztool/, and gui/, then try again.

7. Still broken after copying files
   Extract the archive and copy the files again. Some Android file managers may skip files during extraction or when overwriting them.

8. Custom keybinds do not work
   Restart the game after editing keybinds.txt.
   Common non-English input methods are supported. If the current input method still intercepts shortcuts, switch to an English input method and try again.

9. The web console’s state does not match the game
   The in-game panel and web console share switch states. “No Plant Cooldown” only removes card cooldowns. Enable “Free Plants” separately to waive sun costs.
   “Global Speed” affects the entire game. “Level Speed” affects the current level’s game logic.
   If other settings differ, check whether another mod or debugging tool is changing the same setting.

===== Startup Error Log =====

If startup fails, the mod appends the time, startup stage and error details to mods/pgvztool-error.log. A successful launch leaves the log untouched.
Check the timestamps for errors from the current launch. If all HTTP ports are busy, check for other game instances, local services and duplicate entry scripts.
If you see no new entries, check that IronPython is enabled, cheat-gui.py is directly inside mods and the folder is writable. The mod cannot log errors if its entry script never runs.

===== Source and License =====

Source: https://github.com/yuchenxi2000/PGvZ-TAS
License: MIT License

===== Credits =====

Lineup data comes from PvZToolkit. Thanks to lmintlcx.
This project's lineup-code format is compatible with PvZToolkit, but compatibility with other tools is not guaranteed.
