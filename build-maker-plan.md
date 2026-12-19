# Build Maker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the one-off Infernal Army guide into a build maker: request -> 2-3 candidates page -> full guide -> library, driven by a saved skill.

**Architecture:** Three static page templates (guide, candidates, library) that render from one `data.js` per page. A small Python toolkit runs PoB headless for numbers and assembles a publishable folder per page. The method lives in a skill `poe2-build-maker`.

**Tech Stack:** HTML/CSS/vanilla JS (existing page code), Python 3 + PIL (existing sprite generator), LuaJIT + PathOfBuilding-PoE2 headless (see project memory `pob-headless.md`), Playwright (from /opt/pw-browsers) for render tests, artifacts `publish_files`.

**Spec:** `/mnt/project-files/builds/build-maker-design.md`

## Global Constraints

- Numbers are calculated in PoB, never estimated.
- Candidates: 2-3 per request, compared at level 90 with mid-tier gear plus their endgame stage. Cost shown as tiers: league start / mid / premium.
- Same look as the Infernal Army page (dark charcoal + ember, Inter, pixel-art sprites from `pixel/sprites.py`). No GGG art.
- Infernal Army rendered through the template must look and work the same as `builds/infernal-army-v1.0/site/`.
- Files live under `/mnt/project-files/builds/` (network mount: re-read 10 s after writing). No git here: "save" replaces "commit".

## Review Focus

1. A build with a different number of stages than 7 (e.g. 4): stage bar, roadmap, damage chart and arrow keys must follow the data, not a fixed 7.
2. A non-minion build: labels like "Minions" in stats and Play overview must come from data or hide when empty.
3. Optional sections missing from data (no alternatives, no patch notes, no spectres): section and its TOC link hide, no JS error.
4. Exactly 2 candidates vs 3: the compare grid and chart lay out cleanly for both.
5. Long names (build names, unique items) on narrow screens: no overflow at 390 px width.

---

### Task 1: PoB runner

**Files:**
- Create: `builds/tools/setup_pob.sh` (clone PoB-PoE2 + pinned LuaJIT + luautf8, per memory note)
- Create: `builds/tools/pob_run.py`
- Test: `builds/tools/test_pob_run.py`

**Interfaces:**
- Produces: `calc(xml_path: str, spec: int|None=None, itemset: int|None=None, skillset: int|None=None, config: int|None=None) -> dict` with keys `FullDPS, SkillDPS, Life, EnergyShield, SpiritUnreserved, FireResist, ColdResist, LightningResist, ChaosResist`.

- [ ] Step 1: test `test_infernal_06` asserts `calc("builds/infernal-army-v1.0/pob/Infernal-Army-1.0-OneButton.xml")["FullDPS"]` is within 1% of 149800.
- [ ] Step 2: run it, expect FAIL (module missing).
- [ ] Step 3: run setup, implement `calc` by writing a Lua driver that loads the XML through `HeadlessWrapper.lua` and prints `mainOutput` as JSON.
- [ ] Step 4: run, expect PASS.

### Task 2: Guide template

**Files:**
- Create: `builds/_template/guide/index.html` (from `infernal-army-v1.0/site/index.html`, all build-specific copy moved out)
- Create: `builds/infernal-army/data.js` (old data.js + new `BUILD` object), `builds/infernal-army/tree.json`
- Create: `builds/tools/assemble.py`
- Test: `builds/tools/test_guide.py`

**Interfaces:**
- Produces: `BUILD = {name, tags[], lede, keys[{cap,title,text}], loops[{title,steps[]}], statLabels{}, patch[], alts[]}` in data.js, alongside the existing `S, IT, GT, CODES, ALLCODE, ROAD, W, ASC, PRI, AREA, SPR...`.
- Produces: `assemble(kind: "guide"|"candidates"|"library", data_dir: str, out_dir: str) -> str` (returns out_dir with index.html + data.js + tree.json if guide).

- [ ] Step 1: test `test_infernal_parity`: Playwright renders old snapshot and assembled new page at 1440x900 for every stage and in #overview; `document.body.innerText` equal and screenshot pixel diff < 0.5%.
- [ ] Step 2: tests for Review Focus 1-3 and 5: a 4-stage fixture, a fixture with `minions` empty, a fixture without `alts`/`patch`; each renders with zero console errors, stage count matches, hidden sections absent from TOC, no horizontal scroll at 390 px.
- [ ] Step 3: run, expect FAIL.
- [ ] Step 4: extract template, write `BUILD` for Infernal Army, write assemble.py.
- [ ] Step 5: run, expect PASS.

### Task 3: Candidates page

**Files:**
- Create: `builds/_template/candidates/index.html`
- Test: `builds/tools/test_candidates.py`

**Interfaces:**
- Consumes: `assemble("candidates", ...)`.
- Produces: `REQ = {text, assumptions[]}`, `CANDS = [{id, name, cls, asc, skill, buttons, tags[], lvl90:{mapDps,bossDps,life,es,res[4]}, endgame:{same keys}, cost:"league start"|"mid"|"premium", plays, fits, risks, pobCode}]`.

- [ ] Step 1: tests: renders 2 and 3 candidates (Review Focus 4) with no console errors; each card shows all `lvl90` numbers; chart (per dataviz skill) has one bar group per candidate; "Copy PoB" copies `pobCode`.
- [ ] Step 2: run, expect FAIL.
- [ ] Step 3: build page in the guide's style (frontend-design + dataviz skills).
- [ ] Step 4: run, expect PASS.

### Task 4: Library page

**Files:**
- Create: `builds/_template/library/index.html`, `builds/library/data.js`
- Test: `builds/tools/test_library.py`

**Interfaces:**
- Produces: `LIB = [{slug, name, cls, asc, tags[], endgame:{mapDps,bossDps,life,es}, guideUrl, pobCode, added}]`; Infernal Army first.

- [ ] Step 1: test: renders 1 and 6 entries, card links point to `guideUrl`, no console errors.
- [ ] Step 2: run, FAIL. Step 3: build. Step 4: run, PASS.

### Task 5: Skill

- [ ] Write `poe2-build-maker` SKILL.md (intake, candidate choice, patch notes in full, PoB via `pob_run.calc`, exhaustive option tests incl. alternate sockets, filling the three data files, sprites, `assemble`, publish, library update, memory notes) and propose it to Mads with `propose_skills`.
- [ ] Update project memory `build-maker.md` with tool and template paths.

### Task 6: Publish and end-to-end run

- [ ] Republish Infernal Army from the template to its existing artifact (slug 044b1018-...), after Task 2 parity passes.
- [ ] Publish the library page.
- [ ] Run one real request from Mads through the skill to a candidates page (if Mads has not sent one, use "tanky bosser, max two buttons, cheap start, no minions" and say so).
