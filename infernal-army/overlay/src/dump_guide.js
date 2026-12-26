// Prints the guide data the overlay needs as JSON (build_overlay.py calls it).
const fs = require("fs"), path = require("path");
const ia = path.join(__dirname, "..", "..");
const read = (...p) => fs.readFileSync(path.join(ia, ...p), "utf8");
const d = new Function([read("stages.js"), read("art.js"), read("loot", "extra.js")].join(";\n") + ";\nreturn { S, ROAD, IT, ART, PLAN };")();
process.stdout.write(JSON.stringify(d));
