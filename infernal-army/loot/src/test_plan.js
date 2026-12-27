// The plan on the page (plan.js) and the one in the game's Build Planner file must be the same.
// Run: node infernal-army/loot/src/test_plan.js
const fs = require("fs"), path = require("path"), assert = require("assert");
const L = path.join(__dirname, ".."), read = (f) => fs.readFileSync(path.join(L, f), "utf8");
const P = new Function(read("plan.js") + ";return MYPLAN")();
const M = new Function(read("mine.js") + ";return MINE")();
assert.strictEqual(P.dps, Math.round(M.dps), "plan.js was made for another character than mine.js: redo the plan");
const build = JSON.stringify(JSON.parse(read("../planner/My-Character.build"))) + read("../planner/src/build_mine.py");
P.steps.forEach((s, i) => assert(build.includes(`+${s.gain}%`), `step ${i + 1} (${s.t}): +${s.gain}% is not in the planner file`));
for (const s of P.steps) if (s.slot) assert(M.items.some((x) => x.slot === s.slot), "no item in slot " + s.slot);
for (const s of Object.keys(P.corrupt)) assert(M.items.some((x) => x.slot === s), "no item in slot " + s);
console.log(`ok: ${P.steps.length} steps, ${Object.keys(P.corrupt).length} corruption notes`);
