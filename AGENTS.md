# PGvZ-TAS

Tool-Assisted Superplay framework and cheat mod for "PlantGirls vs. Zombies" (PGvZ).

## Required workflow

### Versioning and changelog

The mod has its own version number and supports only the latest game versions declared in `pgvz/version.py`; do not add backward-compatibility paths for older game versions.

- Record every unreleased change in the top `[unreleased]` section of `CHANGELOG.md`. Create that section before the newest released version section only when recording the first change for the next version; do not keep an empty placeholder after a release.
- Keep the reference links at the end of `CHANGELOG.md` synchronized with its sections. Every released version section must link to `/releases/tag/<tag>` using the exact tag published on GitHub, including any `v` prefix present on that tag.
- Include an `[unreleased]` link only while that section exists. Use `/compare/<latest-release-tag>...main` so the comparison follows the latest commit pushed to `main`. Use the exact GitHub release tag as the base, for example `/compare/1.18.2...main`.
- Do not update the mod version for ordinary unreleased changes. When publishing a new version, rename the current `[unreleased]` section to `[<version>] - <date>`, update `MOD_VERSION` in `pgvz/version.py` to the same version, and replace the `[unreleased]` comparison link with the new version's release link. Leave neither an `[unreleased]` section nor its link in the release commit. Recreate both when recording a subsequent change for the next version.

### TODO maintenance

- Track pending work in Chinese in [TODO.md](TODO.md). Keep it in Git and out of release packages. Only implement a TODO item when the user explicitly requests it.
- When updating the supported game versions in `pgvz/version.py`, review every item under “等待官方更新” against the new game version. Keep unresolved items and note any remaining checks.
- Remove completed tasks and record the changes in `CHANGELOG.md`. When the game itself resolves an issue, remove the item after verification and update affected mechanics documentation. Do not credit the mod for an upstream fix.

### Stable GitHub releases

Follow the [v2.0.1 release](https://github.com/yuchenxi2000/PGvZ-TAS/releases/tag/v2.0.1) as a reference. For a request limited to committing and packaging, stop after step 2. When asked to publish an existing build, verify its commit and ZIP and continue from step 3.

1. Review changes since the last release and apply the versioning rules above. Use the local release date (`YYYY-MM-DD`) and the tag `v<version>`. Run `python -m unittest discover -s tests`, `node --test tests/test_gui.js`, and `git diff --check`. Verify the changelog headings and links, then commit on `main` as `发布 <version>`.
2. From the clean release commit, run `python tools/build-release.py` for the [offline package](docs/mod/internals/release-packaging.md). Test the ZIP integrity, check the packaged version and README, and verify the web UI loads bundled Vue and Element Plus assets. Record the commit SHA and ZIP SHA-256.
3. Check `origin`, remote `main`, existing tags and GitHub releases (including drafts). Create a lightweight tag with `git tag v<version> <release-commit>` and push both refs with `git push --atomic origin main v<version>`. Verify both point to the release commit. On retry, reuse matching tags and drafts. Never force-push or overwrite a conflicting release.
4. Create a draft GitHub Release for that tag using the format below. Upload the verified `dist/PGvZTool_v<version>_for_PGvZ_v<game-version>.zip`. Check the uploaded filename, size and SHA-256 against the local ZIP before publishing. If GitHub provides no digest, download the asset and compare its hash.
5. Publish as the latest stable release with prerelease disabled. Verify the public release, opening sentence and download link. Return both the release page and direct ZIP link to the user.

#### Release notes

- Review recent releases. Use the title `PGvZTool v<version> for PGvZ v<game-version>` with the same versions as the ZIP.
- Start with one short Chinese sentence summarizing the main user-visible change. The v2.0.1 opening was “本次更新主要规范了游戏内面板和网页端的中英文名称。” Add prominent usage or upgrade notes immediately afterward when players need to take action.
- Adapt the release's changelog section into concise Chinese bullets under relevant second-level headings such as `## 新增`, `## 修改`, `## 修复` and `## 文档`. Omit empty sections and internal workflow details. Convert repository-relative links to absolute links pinned to the release tag, e.g. `https://github.com/yuchenxi2000/PGvZ-TAS/blob/v<version>/docs/technical-report.md`.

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
