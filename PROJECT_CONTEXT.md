# Pokémanki Go - Hatched Edition (v1.3)

## Purpose

A modified Anki addon that gamifies flashcard review by awarding Pokémon XP, eggs, and trades based on study activity. The "Hatched Edition" fork adds 3× faster egg hatching, a background egg incubator, a ♥ Favorite Team system, and 6 extra starter Pokémon injected at Level 1. Designed for the Shigeyuki variant of Pokémanki Go.

## Architecture

- **Entry point**: `__init__.py` is loaded by Anki on startup. It registers web exports, calls `all_gui_hooks_append()` to wire all hooks, runs one-time Pokémon injection, and initialises config defaults.
- **Hook system**: `hooks_append.py` organises hook registration into 4 groups — startup, main, custom_py, and pokemon. Hooks are attached to `aqt.gui_hooks` (deck browser, overview, reviewer, stats, sync, JS messages, webview injection).
- **Config layer**: Synced config lives in Anki's collection (`mw.col.get_config("pokemanki")`, dict persisted per profile). Local config (addon-level settings) uses `mw.addonManager.getConfig()`. The `helpers/config.py` module handles all access.
- **Data model**: Each Pokémon is a dict with keys: `name`, `level`, `rarity`, `nickname`, `deck`, `xp`, `is_favorite` (v1.3+), and evolution/mega/everstone flags. They live in `pokemon_list` inside the synced config.
- **GUI**: Qt6-based dialogs for trading, egg exchange, customization, and display. Forms in `gui/forms/` (generated .py files, Qt5 and Qt6 variants). Webviews render Pokémon sprites and stats.
- **Frontend JS**: `web.js` injects a filter/search UI into the stats page via `pycmd` bridge.
- **Package**: `zzz_makeAnkiAddonFile.py` zips the addon into an `.ankiaddon` file for distribution.

## Important Directories

- `hooks/` — Per-domain hook handlers (deck_browser, overview, stats, study_completion, menu, message_handler, initialization, webview_injection)
- `helpers/` — Config access (`config.py`) and Pokémon CRUD helpers (`pokemon_helpers.py`, 792 lines)
- `features/` — Domain features: trades, egg exchange, customization, nickname
- `gui/` — Qt dialogs (pokemanki_display, pokemanki_options, pokemanki_trade, pokemanki_egg_exchange, pokemanki_customization) and generated form code
- `gui/forms/qt5/`, `gui/forms/qt6/` — Auto-generated Qt form classes
- `custom_py/` — Override modules (path manager, timers, popups, change log, JS message router, overview dashboard, etc.)
- `libaddon/` — Generic addon framework (config managers, GUI widgets, logging, packaging, vendored dependencies)
- `pokemon_images/`, `pokemon_images_static/` — ~750 PNG/WebP Pokémon sprites each
- `progress_bars/` — XP progress bar images
- `pokemanki_css/` — Stylesheets for webview injection
- `pokemon_evolutions/` — Evolution mapping data
- `media/` — Additional media assets
- `user_files/` — Runtime cookie/browser data (ignored by git and `.ankiaddon` builds)

## Important Files

- `__init__.py` — Main entry point: startup sequence, Pokémon injection, hook registration
- `hooks_append.py` — Central hook wiring (4 groups, ~20 hooks)
- `hooks/study_completion.py` — Session-end logic: XP award, egg incubation, egg/trade-refresh rewards
- `hooks/initialization.py` — Profile open handler: config init, menu build, delayed setup
- `hooks/menu.py` — "Pokémanki" submenu under Tools (nickname, reset, trade, egg exchange, prestige, everstone, mega stone, alolan passport)
- `hooks/deck_browser.py` — Deck browser: gear icon replacement, Pokémon display per deck
- `helpers/config.py` — Config CRUD: `get_synced_conf()`, `save_synced_conf()`, `setup_default_synced_conf()`
- `helpers/pokemon_helpers.py` — Core Pokémon data functions: create, fetch, XP add, sprite rendering, reviewer hooks
- `pokemon.py` — Main game logic: list management, evolution, stats, reset, nickname dialog (606 lines)
- `stats.py` — SQL-based card stats queries for XP attribution
- `utils.py` — File I/O, path resolution, media copy
- `web.js` — Stats page webview filter/search UI
- `legacy.py` — Imports old _pokemanki.json / _tagmon.json data into collection config
- `manifest.json` — Addon metadata: name "Pokemanki Go - Hatched Edition", conflicts with IDs 1041307953, 633922407
- `config.json` — User-facing config schema (generations, card alignment, display options)
- `_version.py` — Version string: `1.3-HatchedEdition`
- `zzz_makeAnkiAddonFile.py` — Build script: creates `Pokemanki_<timestamp>.ankiaddon`

## Build Commands

```bash
# Create distributable .ankiaddon file
cd "/Users/ozyohay/Library/Application Support/Anki2/addons21/576239330"
python zzz_makeAnkiAddonFile.py
# Output: Pokemanki_YYYYMMDDHHMM.ankiaddon (~61 MB)
```

## Test Commands

No test framework is set up. The addon has no `tests/` directory. Testing is done manually in Anki by loading the addon and verifying behaviour.

## Common Workflows

- **Install on another Mac**: Copy the `.ankiaddon` file → Anki → Tools → Add-ons → Install from file…
- **Modify hook behaviour**: Edit the relevant file under `hooks/` (e.g. `study_completion.py` for session-end XP/egg logic), then restart Anki.
- **Add a new config option**: Add the key to `setup_default_synced_conf()` in `helpers/config.py`, reference it with `get_synced_conf().get("key", default)`, and add an entry in `config.json` / `config.md`.
- **Add a new menu action**: Create the handler function, add it in `hooks/menu.py` with a `QAction` + `qconnect`, and wire it into `build_menu()`.
- **Build a distributable release**: Run `python zzz_makeAnkiAddonFile.py` from the addon root.
- **Debug**: Print statements go to Anki's terminal stdout. Open Anki from a terminal to see them.

## Coding Conventions

- **Language**: Python 3 (Anki's bundled interpreter)
- **Style**: snake_case for functions/variables, PascalCase for classes, ALL_CAPS for constants, double-underscore for module-private names
- **Imports**: Grouped as: stdlib → anki/aqt → local; no blank-line separation between groups in some files
- **Error handling**: Minimal try/except; functions often return early with `return` on falsy guard checks
- **Type hints**: Present in some files (`helpers/config.py`, `stats.py`), absent in others (`pokemon.py` uses none)
- **Global state**: Heavy use of module-level globals (e.g. `_pokemon_evolution_mapping`, `_is_rendering`, `tradeclass`, `opened`); `reset_*_globals()` functions clear them
- **License header**: AGPLv3 boilerplate at the top of every source file
- **Config access**: Synced via `mw.col.get_config("pokemanki")`/`set_config()`; local via `mw.addonManager.getConfig()`/`writeConfig()`
- **Hook pattern**: Import the handler, append it to the appropriate `gui_hooks.*` signal

## Known Problems

1. **meta.json is in .gitignore** — It's runtime-generated (stores disabled state, config overrides). If missing, Anki may reset config on first load. Never commit it.
2. **web.js hardcodes addon package ID** — Line 28 and other spots use `/_addons/1677779223/` instead of the now-current folder. If the addon is installed under a different package ID, these CSS/JS paths will 404.
3. **BeautifulSoup dependency** — `hooks/deck_browser.py` imports `bs4`. This is not a standard Anki dependency; it must be bundled or available in the Anki environment.
4. **Hook registration at import time** — `__init__.py` runs `set_gui_hook_change_log()` at module level (line 28-29), before `mw` is guaranteed ready. This can fail on profile-did-open re-runs.
5. **`__init__.py` uses uuid5 for injected Pokémon deck IDs** — The sentinel UUID approach creates non-existent deck references. Gallery displays may show "from unknown deck" for injected Pokémon.
6. **`.gitignore` excludes images** — `*.webp`, `*.png`, `*.jpg` are ignored. The git repo won't contain sprite assets; they must be restored from the `.ankiaddon` archive or re-downloaded.
7. **conflicting addon IDs** — `manifest.json` declares conflicts with IDs `1041307953` and `633922407` (other Pokémanki forks). Only one can be active at a time.

## Things Future Agents Should Know

- This is a fork of the Shigeyuki variant of Pokémanki Go. The original Exkywor/zjosua codebase is modified.
- **The addon folder name (576239330) differs from the package ID in manifest.json (1677779225).** The package ID is what Anki uses for updates and conflict detection; the folder name is just the install location.
- The addon is ~60 MB total, with sprite images making up the bulk. The git repo is small (~200 KB) because images are gitignored.
- **No pip dependencies** — everything uses stdlib + Anki's built-in Qt/PyQt, plus BeautifulSoup which must be bundled.
- The main entry point `__init__.py` does NOT have a standard `if __name__ == "__main__"` guard; it's designed to be loaded as an Anki addon only.
- When editing hook handlers, a full Anki restart is typically required — there's no hot-reload mechanism.
- XP scale: base `LEVEL_INCREMENT_AMOUNT` = 0.01 per card; session-end bonus is `LEVEL_INCREMENT_AMOUNT_COMPLETION` = 5 (3× faster, was 0.05); incubator uses the same 5 multiplier.
- The `user_files/` directory contains Chromium Embedded Framework (CEF) cookie data for the webview — ephemeral, not for dev use.
