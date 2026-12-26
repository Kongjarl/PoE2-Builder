// node src/test_pricelist.js : the full tab list against a small fixed price file
const assert = require("assert"), path = require("path"), L = require(path.join(__dirname, "..", "pricelist.js"));
global.window = global; const fs = require("fs");
const P = { div: { ex: 300, chaos: 25 }, items: { "Exalted Orb": 1 / 300, "Divine Orb": 1, "Uncut Skill Gem (Level 19)": 0.5, "Overseer Tablet": 0.01 },
  uniques: { Agnar: [["Vampiric Longsword", 3, 3006, 0], ["Runemastered Vampiric Longsword", 2.4, 3, 0]], Voices: [["Sapphire", 437, 41, 1]], Other: [["Sapphire", 2, 41, 0]] } };
const it = (rarity, name, base, x) => Object.assign({ rarity, name, base: base || name, mods: [] }, x);
const three = "Item Class: Stackable Currency\r\nRarity: Currency\r\nExalted Orb\r\n--------\r\nStack Size: 1,234/5000\r\n\r\nItem Class: Rings\r\nRarity: Rare\r\nDoom Loop\r\nRuby Ring\r\n--------\r\nItem Level: 80\r\nItem Class: Rings\r\nRarity: Rare\r\nGale Loop\r\nRuby Ring\r\n";
assert.equal(L.split(three).length, 3);
assert.deepEqual(L.split("hello"), []);
assert.equal(L.stack(L.split(three)[0]), 1234); assert.equal(L.stack("Stack Size: 1.234/5000"), 1234); assert.equal(L.stack("x"), 1);
const ex = L.look(it("CURRENCY", "Exalted Orb"), "Stack Size: 600/5000", P); assert.equal(ex.each * ex.qty, 2);
assert.equal(L.look(it("CURRENCY", "Uncut Skill Gem (Level 19)"), "", P).each, 0.5);
assert.equal(L.look(it("CURRENCY", "Uncut Skill Gem"), "Level: 19", P).each, 0.5);
assert.equal(L.look(it("UNIQUE", "Agnar", "Vampiric Longsword"), "", P).each, 3);
assert.match(L.look(it("UNIQUE", "Agnar", "Runemastered Vampiric Longsword"), "", P).note, /only 3 listed/);
assert.match(L.look(it("UNIQUE", "Agnar", "Vampiric Longsword", { corrupted: true }), "", P).note, /uncorrupted/);
const un = L.look(it("UNIQUE", "Sapphire", "Sapphire", { unidentified: true }), "", P); assert.deepEqual([un.kind, un.lo, un.hi], ["range", 2, 437]);
assert.equal(L.look(it("UNIQUE", "Nope", "Sapphire"), "", P).kind, "search");
assert.equal(L.look(it("RARE", "Doom Loop", "Ruby Ring"), "", P).kind, "search");
assert.equal(L.look(it("MAGIC", "Overseer Tablet"), "", P).kind, "search");
assert.equal(L.look(it("NORMAL", "Overseer Tablet"), "", P).each, 0.01);
assert.equal(L.look(it("CURRENCY", "Exalted Orb"), "", null).kind, "search");
assert.equal(L.money(3.2, P), "3.2 div"); assert.equal(L.money(0.5, P), "150 ex"); assert.equal(L.money(0.0001, P), "under 0.1 ex");
console.log("ok");
