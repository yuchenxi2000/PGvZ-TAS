# PGvZ-TAS

Tool-Assisted Superplay framework and cheat mod for "PlantGirls vs. Zombies" (PGvZ).

## Required workflow

### Versioning and changelog

The mod has its own version number and supports only the latest game versions declared in `pgvz/version.py`; do not add backward-compatibility paths for older game versions.

- Record every unreleased change in the top `[unreleased]` section of `CHANGELOG.md`. Create that section before the newest released version section only when recording the first change for the next version; do not keep an empty placeholder after a release.
- Keep the reference links at the end of `CHANGELOG.md` synchronized with its sections. Every released version section must link to `/releases/tag/<tag>` using the exact tag published on GitHub, including any `v` prefix present on that tag.
- Include an `[unreleased]` link only while that section exists. Use `/compare/<latest-release-tag>...main` so the comparison follows the latest commit pushed to `main`. Use the exact GitHub release tag as the base, for example `/compare/1.18.2...main`.
- Do not update the mod version for ordinary unreleased changes. When publishing a new version, rename the current `[unreleased]` section to `[<version>] - <date>`, update `MOD_VERSION` in `pgvz/version.py` to the same version, and replace the `[unreleased]` comparison link with the new version's release link. Leave neither an `[unreleased]` section nor its link in the release commit. Recreate both when recording a subsequent change for the next version.

### Documentation and reverse engineering

- Maintain a single Chinese [technical report](docs/technical-report.md) for the current design across releases. Update it in the same change whenever the architecture, design rationale, or key trade-offs change, including in minor and patch releases. Keep the path stable and use Git history for older designs. Do not create per-version copies or pin the report to a release number.
- Keep the abstract focused on the project's purpose and the report's scope. Use concise noun phrases for section headings. In the body, explain each design problem and its constraints, the chosen approach, and why it works, including significant limitations. Link to focused documents for implementation details and usage instructions. Record routine changes that leave the design intact in the changelog without rewriting the report.
- Before decompiling the game, search `docs/` and `typings/`; the relevant behavior may already be documented.
- Use the [documentation index](docs/README.md). Store mod user guides in `docs/mod/user-guide/`, implementation details in `docs/mod/internals/`, and game mechanics in `docs/game-mechanics/{plants,zombies,levels,other}/` according to the main topic. Keep document links synchronized when moving files.
- Record durable discoveries about game internals in a focused Chinese document under `docs/`, one topic per file. Keep this file limited to agent workflow, constraints, and navigation.
- Use the locally configured decompiled game source when implementation depends on current game internals. If its location is unavailable, ask the user.

## Source map and loading

| Path | Purpose |
|---|---|
| `pgvz/` | TAS framework: scripts, time operations, cards, cobs, utilities, and the two framework update hooks in `pgvz/__init__.py` |
| `pgvztool/` | Cheat mod; state and actions in `cheat.py`, placement in `placer.py`, synchronization in `sync.py`, TAS in `tas.py`, and cheat hooks in `hook.py` |
| `gui/` | Static Vue 3 + Element Plus GUI with no build step: layout in `index.html`, styles in `styles.css`, and behavior/protocol/data/i18n in `js/` |
| `cheat-gui.py` | Auto-loaded entry point for the GUI HTTP server on `localhost:58080` and deferred mod loading |
| `scripts/` | Example TAS scripts |
| `typings/` | Editor-only game and .NET type stubs |
| `tests/` | CPython unit tests for framework logic that can run outside the game |

The game scans only top-level `mods/*.py` files. Package directories are not auto-loaded. `cheat-gui.py` starts the HTTP server during game startup. The server implementation in `pgvztool/gui_http.py` serves static files and the GUI API, then imports `pgvztool` and `pgvz` once the game is ready. See [installation and loading](docs/mod/user-guide/install.md) and the [GUI protocol](docs/mod/internals/cheat-gui-protocol.md).

## Implementation constraints

- Runtime code must remain compatible with IronPython. Use `none_of(EnumType)` for C# enum members named `None`, quote modern annotations such as `'list[int]'`, and access game objects on the main game thread. See [IronPython and hooking notes](docs/mod/user-guide/scripting.md#5-ironpython-与-net-注意事项).
- Put cheat-mod `@HookTo` functions in `pgvztool/hook.py`. The framework driver hooks in `pgvz/__init__.py` are the intentional exception. Before changing a hook, inspect the current decompiled caller and the [hooking guide](docs/mod/user-guide/scripting.md#6-挂钩游戏方法); small methods may be inlined.
- Before changing overlays or coordinate conversions, read [the rendering and coordinate-system document](docs/game-mechanics/other/rendering.md).
- Before changing WebSocket messages, client sessions, synchronization, persistence, or cheat toggles, read [the GUI protocol](docs/mod/internals/cheat-gui-protocol.md). Keep all user-facing option labels in both Chinese and English.
- Before changing script scheduling or time operations, read [the scripting guide](docs/mod/user-guide/scripting.md) and [the wave timing implementation](docs/mod/internals/wave-timing.md). For game-side timing, see [the zombie spawning rules](docs/game-mechanics/levels/zombie-spawning.md).
- Before changing global or Board-local speed control, read [the speed-control document](docs/game-mechanics/other/speed-control.md).
- Before changing TAS save/undo/redo behavior, read [the TAS document](docs/mod/internals/tas.md).
