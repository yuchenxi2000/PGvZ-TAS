# PGvZ-TAS

English | [简体中文](README.md)

A scripting framework, cheat mod, and TAS tool for PlantGirls vs. Zombies (PGvZ). by yuchenxi2000

> PlantGirls vs. Zombies (PGvZ) is a community mod of Plants vs. Zombies by [庄不纯](https://space.bilibili.com/20530305)

## Quick Start

1. Close the game. [Download the ZIP for your game version](https://github.com/yuchenxi2000/PGvZ-TAS/releases) and extract it.
2. Install the mod for your platform.
   - **Windows** — Double-click `cp-cheat-mods.bat`.
   - **Android** — Copy `cheat-gui.py`, `pgvz/`, `pgvztool/` and `gui/` into `/storage/emulated/0/Android/data/net.pvz.pgvz.zbcteam/files/mods`.
3. Start the game and follow the numbered steps in the screenshot.

① Select the vase at the bottom left of the main menu to open **Options** → ② Check **Enable Cheats** (开启作弊) and select **OK** (确定) → ③ Select the floating green `+` on the left.

![The Options vase, Enable Cheats checkbox and floating plus button on the main menu](docs/mod/user-guide/assets/open-cheat-menu.jpg)

For terrain editing or Python debugging, select **Open Web UI** at the top right or visit `http://localhost:58080` on the same device. Wait for “Ready” in the header.

[Manual installation and troubleshooting (Chinese)](docs/mod/user-guide/install.md)

## In-game panel

Use the arrows at the bottom left to switch panel pages. In a dropdown list, use the blue `◀` and `▶` buttons to turn pages, the red `×` to clear the search, and the brown `⏎` to go back. Select **English** or **中文** to change the panel language. The game restores your switches, panel language and last page at startup.

Opening the panel pauses combat. **Minimize** restores the previous pause state. Zen Garden and the Tree of Wisdom continue running.

| Page | Main controls |
|---|---|
| 1 · Essentials | Resources, progress, planting, combat and tools |
| 2 · Abilities | Plant and zombie abilities, game modes and TAS |
| 3 · Placement | Seed slots, plants, zombies, items, drops and Easy Place |
| 4 · Cleanup & Tools | Clear selected cells or the whole board, manage lawn mowers |
| 5 · Display & Extras | Weather, visibility, timers, health bars and Easter eggs |
| 6 · Stage & Speed | Levels, saves, music, global speed and level speed |
| 7 · Zombie Spawns | Natural or forced spawns, wave list and refill |
| 8 · Lineups | Presets, reading and applying lineup codes |

## Common tasks

- **Plant without cost or cooldown.** Enable both **Free Plants** and **No Cooldown** on page 1.
- **Slow only the current level.** On page 6, set Global to `1×` and Board to `0.25×`.
- **Easy Place.** Enable it on page 3, choose a mode and an object, then minimize the panel and select the Easy Place icon. On desktop, left-click to place and right-click to exit. On Android, tap to place and tap the icon again to exit.
- **TAS.** Enable TAS on page 2. Use Save to create a save point, Undo to go back, Redo to go forward and Adv to advance one frame.
- **Lineup codes.** Use page 8 to edit codes. On Android, use the web UI to copy and paste them.

[Customize keybinds (Chinese)](docs/mod/user-guide/keybinds.md)

The taco in the screenshot marks Easy Place. Its icon changes with the mode and selected object.

![Easy Place icon and TAS controls at the bottom right of the board](docs/mod/user-guide/assets/easy-place-and-tas.jpg)

## Scripting

The `pgvz` module provides a complete scripting framework including card selection, timing control, cob cannon management, and script scheduling. Use generators for timed sequences or ordinary functions for per-frame checks. Register either kind with `script_manager`.

See the [scripting guide](docs/mod/user-guide/scripting.md) and the [local and online level format](docs/game-mechanics/levels/creative-levels.md) (Chinese).

## Technical Report

The [PGvZTool technical report (in Chinese)](docs/technical-report.md) describes the current architecture, including how the framework schedules scripts, how TAS restores game state, and how the in-game panel and web UI share actions and settings.

## License

MIT License

## Credits

Lineup data from PvZToolkit (thanks to lmintlcx).
