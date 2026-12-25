# PGvZ-TAS

English | [简体中文](README.md)

A scripting framework, cheat mod, and TAS tool for PlantGirls vs. Zombies (PGvZ). by yuchenxi2000

> PlantGirls vs. Zombies (PGvZ) is a community mod of Plants vs. Zombies by [庄不纯](https://space.bilibili.com/20530305)

## Quick Start

Download the release ZIP that matches your game version. [Releases](https://github.com/yuchenxi2000/PGvZ-TAS/releases)

**PC**: Run `cp-cheat-mods.bat` for automatic installation, or manually copy `pgvz/`, `pgvztool/`, `gui/`, `cheat-gui.py` into the mods directory.

**Android**: Copy the above files into the mods directory. (You may need a file manager app such as MT Manager to copy files.)

Launch the game, enable cheats in Options, and select the floating `+` to open the in-game panel. Select **Open Web UI** at the top right or visit the default address `http://localhost:58080` in your browser.

Mods directory location:

| Platform | Path |
|---|---|
| PC | `C:\Users\{username}\AppData\Roaming\ZBC\PlantGirlsVsZombies\mods` |
| Android | `/storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods` |

Replace `{username}` with your Windows account folder name under `C:\Users`. `AppData` is hidden by default. Paste the full path into File Explorer’s address bar to open it.

Wait for “Ready” in the header before using the regular controls. [Installation and troubleshooting (Chinese)](docs/mod/user-guide/install.md)

## Cheat Mod & TAS Tool

- **Common cheats**: Free plants, plant anywhere, plant/zombie invincibility, stop spawning, and dozens more toggles
- **Item placement**: Select plant/zombie/item types and properties in the web UI, then click to place them on the field
- **Easy Place**: In the Board tab, turn on “Enable Easy Place” and choose an “Easy Place Mode.” Click the Easy Place button in-game. Its icon shows the current mode and selected object. In the desktop layout, the button sits to the left of the horizontal seed bank. In the mobile layout, it usually sits between the sun counter and the progress meter, or between the meter and the menu when both the shovel and glove are visible. On PC, left-click to place and right-click to exit. On Android, tap the board to place and tap the Easy Place button again to exit. Use Portal mode to move portals.
- **TAS tool**: In Basics, turn on “Enable TAS” in “Common Cheats.” The bottom-right corner shows Save, Undo (save the current state first if playing live), Redo, Adv (advance one frame and pause), and in-game time (`t`).
- **Custom keybinds**: Rebind seed packet selection, shovel, glove, trashcan, quick place, TAS actions, pause and other keys. Common non-English input methods are supported. See [docs/mod/user-guide/keybinds.md](docs/mod/user-guide/keybinds.md)

The screenshot shows how to use Easy Place and the TAS tools. The taco is a placeholder in the screenshot. In-game, the Easy Place icon changes with the placement mode and selected object.

![How to use Easy Place and the TAS tools](docs/mod/user-guide/assets/PGvZTool_tips1.jpg)

## Scripting

The `pgvz` module provides a complete scripting framework including card selection, timing control, cob cannon management, and script scheduling. Use generators for timed sequences or ordinary functions for per-frame checks. Register either kind with `script_manager`.

See the [scripting guide](docs/mod/user-guide/scripting.md) and the [local and online level format](docs/game-mechanics/levels/creative-levels.md) (Chinese).

## Technical Report

The [PGvZTool technical report (Chinese)](docs/technical-report.md) describes the architecture of v1.19.2 and the design decisions behind script timing, web communication, and cross-platform support.

## License

MIT License

## Credits

Lineup data from PvZToolkit (thanks to lmintlcx).
