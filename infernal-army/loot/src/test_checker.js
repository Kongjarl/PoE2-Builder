// Item checker tests: run `node infernal-army/loot/src/test_checker.js` after changes to checker.js, data.js or mine.js.
const fs = require("fs"), path = require("path"), assert = require("assert");
const dir = path.join(__dirname, "..");
const load = (f, v) => new Function(fs.readFileSync(path.join(dir, f), "utf8") + `;return {${v}}`)();
Object.assign(globalThis, load("data.js", "STAGES"), load("mine.js", "MINE"), load("extra.js", "BASES,RUNES"));
const C = require("../checker.js");
const SEP = "\n--------\n";
const ringMods = "+80 to maximum Life\nMinions deal 22% increased Damage\nMinions have 25% increased Cooldown Recovery Rate\n+30% to Cold Resistance";
const ring = (head) => `${head}Rarity: Rare\nTest Twirl\nRuby Ring${SEP}Item Level: 80${SEP}+25% to Fire Resistance (implicit)${SEP}${ringMods}`;
const game = C.parseItem(ring("Item Class: Rings\n"));
const none = C.statsOf([], {});

// cooldown recovery: PoB 0.27 gives +20.9% for 25% alone and +26.4% with 22% minion damage on Mads's character
const near = (a, b, tol, m) => assert(Math.abs(a - b) <= tol, `${m}: ${a} vs ${b}`);
const dps = (mods, st) => C.compare(C.statsOf(mods, {}), none, st).dpsPct;
const CDR = "Minions have 25% increased Cooldown Recovery Rate", DMG = "Minions deal 22% increased Damage";
near(dps([CDR], MINE), 20.9, 0.1, "25% cooldown recovery");
near(dps([CDR, DMG], MINE), 26.4, 0.2, "cooldown recovery + damage");
near(dps([CDR.replace("25", "10")], MINE), 8.3, 0.5, "10% cooldown recovery");
near(dps([CDR.replace("Minions", "Allies in your Presence")], MINE), 20.9, 0.1, "ally cooldown recovery");
near(dps([CDR, DMG], STAGES[6]), 24.8, 0.5, "stage 07");
assert.strictEqual(dps([CDR], STAGES[0]), 0, "Arsonists do not use a cooldown");
assert.deepStrictEqual(C.statsOf([CDR + " for Command Skills"], {}).other.length, 1, "command skills only: not counted");
assert(C.tradeWeights(MINE, "Ring 1").some(([id, w]) => id === "explicit.stat_1691403182" && w > 5), "in the trade search");

// item class: no line, the trade site's own class names, magic items, bases the build does not use
const same = (text, m) => { const it = C.parseItem(text); assert.strictEqual(it.cls, "Rings", m); assert.strictEqual(it.slot, "Ring", m); assert.deepStrictEqual(C.statsOfParsed(it), C.statsOfParsed(game), m); };
same(ring(""), "no Item Class line");
same(ring("Item Class: Ring\n"), "trade site class name");
same(ring("Item Class: \n"), "empty Item Class line");
same(`Rarity: RARE\nTest Twirl\nRuby Ring\nUnique ID: abc\nItem Level: 80\nLevelReq: 60\nImplicits: 1\n+25% to Fire Resistance\n${ringMods}`, "Path of Building text");
assert.strictEqual(C.parseItem("Rarity: Magic\nFiery Ruby Ring of Ice" + SEP + "+20% to Cold Resistance").slot, "Ring", "magic item");
assert.strictEqual(C.parseItem("Rarity: Normal\nSuperior Rattling Sceptre" + SEP + "Quality: +10%").slot, "Weapon 1", "superior item");
assert.strictEqual(C.parseItem("Item Class: Quarterstaves\nRarity: Rare\nX\nLong Quarterstaff" + SEP + "+5 to Strength").slot, null, "other weapon");
assert.strictEqual(C.parseItem("Rarity: Rare\nX\nLong Quarterstaff" + SEP + "+5 to Strength").slot, null, "other weapon, no class");
assert.strictEqual(C.parseItem("Rarity: Currency\nExalted Orb" + SEP + "Stack Size: 1/20").slot, null, "currency");

// the layout "PoE2 Trade Item Exporter" 1.3.3 copies from the trade site, including its (vaal) and (desecrated) marks
const crown = C.parseItem("Item Class: Helmet\nRarity: Rare\nTest Crown\nRuneforged Archon Crown\n--------\nQuality: +20%\nEnergy Shield: 173\n--------\nRequires: Level 65, 100 Int\n--------\nSockets: S\n--------\nItem Level: 81\n--------\n+1 to Level of all Minion Skills (enchant)\n--------\n+40 to maximum Life (rune)\n--------\n+2 to Level of all Minion Skills\n+50 to Spirit (vaal)\n+20% to Chaos Resistance (desecrated)\n--------\nCorrupted");
const cs = C.statsOfParsed(crown);
assert.strictEqual(crown.slot, "Helmet"); assert(crown.corrupted);
assert.deepStrictEqual([cs.lvl, cs.spirit, cs.life, cs.es, cs.res.Chaos, cs.other.length], [3, 50, 40, 173, 20, 0], "trade site copy");
const amu = C.parseItem("Rarity: RARE\nA\nSolar Amulet\nImplicits: 1\n+12 to Spirit\n+3 to Level of all Minion Skills\nCorrupted");
assert(amu.corrupted && amu.slot === "Amulet" && C.statsOfParsed(amu).spirit === 12, "corrupted PoB item");
console.log("item checker: all tests passed");
