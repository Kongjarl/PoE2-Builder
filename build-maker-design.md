# Build maker: design (draft for Mads's OK, 2026-12-15)

## Why
Mads wants more than the one Infernal Army guide. Mads says what a build should achieve and how they like to play, and gets a full build made for them, in the same guide format they already use. Only Mads uses it, through this project.

## Goals
- Any request of the form "goal + play style (+ limits)" ends in a finished guide page with real PoB numbers.
- Before any full build, Mads sees **2-3 candidates side by side** and picks one (Mads's choice).
- Every build lives in one **library page**, with Infernal Army as the first entry.
- The method is saved as a **skill**, so it is the same every time, in any thread.

## Non-goals
- No form or page that generates builds without Claude (Mads only, and in-page builds would be estimates).
- No real game art (GGG's). Keep original pixel-art sprites.

## Anti-goals (a failure even if it works)
- Numbers that are guesses rather than calculated in PoB.
- Candidates that differ only cosmetically, or options that were never tested ("full revision" = exhaustive).
- Guides that look worse or differ in structure from the Infernal Army page.

## Approaches considered
1. Recipe + template + library, full guide straight away. Faster, but Mads doesn't get to steer first.
2. **Same, plus a candidate comparison step first. Picked by Mads.**
3. A page that makes builds itself using Claude inside the page. Dropped: it can't run PoB, so its numbers would be guesses.

## How it works for Mads
1. Mads writes a request in the project, e.g. "tanky bosser, max two buttons, cheap start, no minions".
2. If something that changes the result is missing (budget, league start or not, classes to avoid), I ask once, otherwise I state my assumptions.
3. **Candidates page** (one artifact per request): 2-3 builds side by side, each with class/ascendancy, main skill, buttons pressed, mapping DPS and boss DPS at a set level and gear tier, life/ES/res, a cost tier, how it plays, and why it fits the request. All numbers come from PoB. The page has a short chart comparing them.
4. Mads picks one (or asks for a mix). I make the **full guide**: stages from Act 1 to endgame, passive tree, gem links, gear with real game art, roadmap, gear stat weights, damage by stage, 1.0 changes, alternatives, PoB codes, and Play overview, exactly like Infernal Army. Stage tab names say where you are in the game (act or level, e.g. "Act 1 boss", "Acts 2-3", "Early maps"), never a generic word like "Campaign" repeated.
5. The build is added to the **library page**: a card per build (name, class, play style tags, DPS/defence at endgame, link to its guide and PoB code).

## Parts to build
- **Guide template**: today's Infernal Army page, split into shared page code and one data file per build. All Infernal-specific text moves into the data file. Infernal Army is rebuilt through the template, and its page must look and work the same as the saved copy.
- **Candidates page template**: same look as the guide.
- **Library page**.
- **Skill "poe2-build-maker"**: intake questions, candidate selection, patch note reading, PoB headless runs (existing setup) with exhaustive option tests, filling the templates, sprite generation, publishing, and where files go (`builds/<name>/`).
- The frontend-design plugin (once installed) guides the template and page work.

## Left to the builder (my calls)
- File layout under `/mnt/project-files/builds/`.
- Standard comparison point for candidates: level 90 with mid-tier gear, plus the endgame stage numbers.
- Cost tiers in words (league start / mid / premium) rather than currency prices, which change daily.
- Using pob-mcp's optimizer approach as a reference only, not installing it.

## Done when
- Infernal Army renders from the template the same as before.
- One test request runs end to end: candidates page, then a full guide, then an updated library.
