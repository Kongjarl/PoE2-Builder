# PoE2 build maker

Path of Exile 2 build guides made for Mads, with numbers from Path of Building (PoE2) run headless.

Website: https://kongjarl.github.io/PoE2-Builder/

Open the pages on claude.ai:
- Infernal Army guide: https://claude.ai/artifact/1XkQY5WKMeHxWA3udFfNTP (source: `infernal-army/out/`)
- Build library: https://claude.ai/artifact/VQ6gi2zuMWxPT2i8keucyP (source: `library/out/`)
- Side quests and quest items: https://claude.ai/artifact/PWfDRxkWN76KkhUSoHYp14 (source: `quests/`)
- Item checker and loot filter: https://claude.ai/artifact/LWWBqr2JwwjxZpPA8CosmL (source: `infernal-army/loot/`, artifact 9dfc30e2-8bd6-4732-b160-9fe5d1b1ef93)
- Budget endgame candidates: https://claude.ai/artifact/UXwFF1TiiZJQVCTUPSYGe3 (source: `requests/2026-12-15-budget-endgame/out/`)

Path of Building codes are in each build's `pob/` folder (`.pob.txt` to paste into PoB's Import, `.xml` for the raw build).
Each `out/` folder also works locally: run `python3 -m http.server` inside it and open http://localhost:8000.

Game art (passive tree, items, gems, ascendancy portraits) is from Path of Exile 2 by Grinding Gear Games.

## Folders
- _template/: guide, candidates and library page templates
- tools/: setup_pob.sh, pob_run.py (PoB headless numbers), assemble.py (template + data -> publishable folder), tests (pytest from /tmp)
- infernal-army/: Infernal Army data for the template (stages.js, build.js, tree.json, pob/). Artifact 044b1018-2717-4e54-a383-56c0a1d95e3e
- infernal-army-v1.0/: untouched snapshot from before the build maker
- infernal-army/loot/: Infernal Army item checker (paste Ctrl+C item text, PoB-based verdict per stage) and loot filters (build rules on top of NeverSink's PoE2 filter). Rebuild: `python3 -I infernal-army/loot/src/make_data.py` (PoB v0.26.0) and `python3 -I infernal-army/loot/src/build_filter.py`. Also: import all gear from a PoB code, weighted trade-search links per slot, levelling checklist, crafting tiers and map-mod advice (`extra.js`, rebuild with `python3 -I infernal-army/loot/src/make_extra.py`). Any library build: `src/make_generic.py` (PoB values per slot -> `builds.js`, check with `src/validate_generic.py`), trade stat ids `src/make_stats.py` -> `stats.js`, endgame steps hand-written in `endgame.js`, phone/PC sync codes (PTS1.). Live at https://kongjarl.github.io/PoE2-Builder/infernal-army/loot/
- quests/: searchable side quest and quest item guide (quests.json -> `python3 -I quests/build_quests.py` -> data.js + art/). Live at https://kongjarl.github.io/PoE2-Builder/quests/. Artifact b64d2b96-1a9b-4bde-87ce-82a1778c15f7. Keep the claude.ai artifacts and the site in sync: artifacts link each other by claude.ai URL, the site by Pages URL
- library/: lib.js. Artifact e5f97e11-9cf4-47c5-8028-5a95b5068d42
- requests/<date>-<slug>/: candidate comparisons
- build-maker-design.md, build-maker-plan.md
- tools/game_art.py: real PoE2 art (PoB 0.26 tree sheets, item/gem icons from github.com/FURYER/poe2-icons, ascendancy portraits). Run `python3 -I game_art.py guide <data_dir>` or `cards <data_dir> cands.js CANDS` before assemble.py; it writes <data_dir>/art/ + art.js.
