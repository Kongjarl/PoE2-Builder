// Estimates for validate_generic.py rows (node validate_generic.js rows.json)
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
global.TSTATS = {};
eval(fs.readFileSync(path.join(dir, "builds.js"), "utf8").replace("const BUILDS", "global.BUILDS"));
const C = require(path.join(dir, "checker.js"));
const rows = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let worst = 0, sum = 0, ew = 0, es = 0;
for (const r of rows) {
  const it = { mods: r.mods, base: r.base };
  const e = C.compareGeneric(it, null, BUILDS[r.build], r.slot);
  const err = Math.abs(e.dpsPct - r.real[0]);
  worst = Math.max(worst, err); sum += err;
  const ee = Math.abs(e.ehpPct - r.real[1]); ew = Math.max(ew, ee); es += ee;
  console.log(`${r.build.padEnd(7)} ${r.slot.padEnd(12)} dmg est ${e.dpsPct.toFixed(1).padStart(6)} real ${r.real[0].toFixed(1).padStart(6)} | ehp est ${e.ehpPct.toFixed(1).padStart(6)} real ${r.real[1].toFixed(1).padStart(6)} | ${r.base}`);
}
console.log(`damage error: mean ${(sum / rows.length).toFixed(2)} pts, worst ${worst.toFixed(2)} pts; effective HP error: mean ${(es / rows.length).toFixed(2)} pts, worst ${ew.toFixed(2)} pts over ${rows.length} swaps`);
