# PoE2 build maker

Path of Exile 2 build guides made for Mads, with numbers from Path of Building (PoE2) run headless.

Website: https://kongjarl.github.io/PoE2-Builder/

Open the pages on claude.ai:
- Infernal Army guide: https://claude.ai/artifact/1XkQY5WKMeHxWA3udFfNTP (source: `infernal-army/out/`)
- Build library: https://claude.ai/artifact/VQ6gi2zuMWxPT2i8keucyP (source: `library/out/`)
- Side quests and quest items: https://claude.ai/artifact/PWfDRxkWN76KkhUSoHYp14 (source: `quests/`)
- Item checker, my gear and loot filter: inside the Infernal Army guide (menu items Now, Gear, Check and Maps, files in `infernal-army/out/tools/`, copied from `infernal-army/loot/` by assemble.py because build.js has `tools:"tools/"`). The old separate artifact LWWBqr2JwwjxZpPA8CosmL is retired.
- Budget endgame candidates: https://claude.ai/artifact/UXwFF1TiiZJQVCTUPSYGe3 (source: `requests/2026-12-15-budget-endgame/out/`)

Path of Building codes are in each build's `pob/` folder (`.pob.txt` to paste into PoB's Import, `.xml` for the raw build).
Each `out/` folder also works locally: run `python3 -m http.server` inside it and open http://localhost:8000.

Game art (passive tree, items, gems, ascendancy portraits) is from Path of Exile 2 by Grinding Gear Games.

## Folders
- _template/: guide, candidates and library page templates
- tools/: setup_pob.sh, pob_run.py (PoB headless numbers), assemble.py (template + data -> publishable folder), tests (pytest from /tmp)
- infernal-army/: Infernal Army data for the template (stages.js, build.js, tree.json, pob/). Artifact 044b1018-2717-4e54-a383-56c0a1d95e3e
- infernal-army-v1.0/: untouched snapshot from before the build maker
- infernal-army/loot/: source of the guide's item checker (shown in a frame in the guide, synced to its stage selector; rebuild the guide with `python3 tools/assemble.py guide infernal-army infernal-army/out` after changes) (paste Ctrl+C item text, PoB-based verdict per stage) and loot filters (build rules on top of NeverSink's PoE2 filter). Rebuild: `python3 -I infernal-army/loot/src/make_data.py` (PoB v0.27.0 in ~/pob27, like the guide) and `python3 -I infernal-army/loot/src/build_filter.py`. Also: import all gear from a PoB code, weighted trade-search links per slot, levelling checklist, crafting tiers and map-mod advice (`extra.js`, rebuild with `python3 -I infernal-army/loot/src/make_extra.py`). Any library build: `src/make_generic.py` (PoB values per slot -> `builds.js`, check with `src/validate_generic.py`), trade stat ids `src/make_stats.py` -> `stats.js`, full-tab price list `pricelist.js` + saved poe.ninja prices `prices.js` (`python3 infernal-army/loot/src/fetch_prices.py infernal-army/loot/prices.js`; the site loads hourly ones that `.github/workflows/prices.yml` keeps on the `prices` branch; test `node infernal-army/loot/src/test_pricelist.js`, item checker test `node infernal-army/loot/src/test_checker.js`), endgame steps hand-written in `endgame.js`, Abyss atlas tree `atlas.js` + `art/atlas/` (point order and picks are in `src/make_atlas.py`, rebuild with `python3 infernal-army/loot/src/make_atlas.py CACHE_DIR`; it checks every step is connected), phone/PC sync codes (PTS1.). Live at https://kongjarl.github.io/PoE2-Builder/infernal-army/loot/
- infernal-army/planner/: the guide as a `.build` file for the game's own Build Planner. Rebuild after changes to stages.js or tree.json: `python3 infernal-army/planner/src/build_planner.py`. `My-Character.build` is Mads's own character with the next upgrades in order; rebuild it with `src/build_mine.py` and a prepared PoB file after a new code (the upgrade notes in that script are written by hand)
- infernal-army/overlay/: in-game overlay for Windows (guide steps that follow the game's log, price popup on Ctrl+C). Source in `src/` (Overlay.cs, Overlay.ps1). Rebuild after changes to stages.js, extra.js or quests.json: `python3 infernal-army/overlay/src/build_overlay.py`; the overlay loads the newest `guide.json` from the site by itself, a changed program needs a new download. `.github/workflows/overlay.yml` tests it on Windows and keeps screenshots
- quests/: searchable side quest and quest item guide (quests.json -> `python3 -I quests/build_quests.py` -> data.js + art/). Live at https://kongjarl.github.io/PoE2-Builder/quests/. Artifact b64d2b96-1a9b-4bde-87ce-82a1778c15f7. Keep the claude.ai artifacts and the site in sync: artifacts link each other by claude.ai URL, the site by Pages URL
- library/: lib.js. Artifact e5f97e11-9cf4-47c5-8028-5a95b5068d42
- requests/<date>-<slug>/: candidate comparisons
- build-maker-design.md, build-maker-plan.md
- tools/game_art.py: real PoE2 art (PoB 0.26 tree sheets, item/gem icons from github.com/FURYER/poe2-icons, ascendancy portraits). Run `python3 -I game_art.py guide <data_dir>` or `cards <data_dir> cands.js CANDS` before assemble.py; it writes <data_dir>/art/ + art.js.
- Guide layout: five menu items (Now, Gear, Check, Maps, Guide). Every page is one line in `PAGES` in `_template/guide/index.html`; the menu, the pills, the Guide list and the search all read that table. The upgrade plan and corruption advice for the current character are in `infernal-army/loot/plan.js` (redo with `planner/src/build_mine.py` after a new Path of Building code). Tests: `node infernal-army/loot/src/test_plan.js`, `node tools/test_pages.js`.
