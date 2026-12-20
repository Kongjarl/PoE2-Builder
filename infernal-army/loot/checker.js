// Infernal Army item checker: parse PoE2 item text (Ctrl+C or Ctrl+Alt+C) and score it with the
// per-stage stat values that src/make_data.py calculated in Path of Building. Works in the browser
// (uses global STAGES from data.js) and in node (module.exports) for tests.
(function (root) {
  "use strict";

  const BUILD_UNIQUES = {
    "Bones of Ullr": "Core unique. 25% reservation efficiency for undead minions: worth about 4 Arsonists at endgame.",
    "Prism Guardian": "Core unique shield: +50 Spirit and +20% all elemental resistances.",
    "Voices": "Premium unique: extra jewel sockets for more minion jewels.",
    "Prism of Belief": "Premium unique if it rolled Skeletal Arsonist levels.",
  };

  const CLASS_SLOT = {
    "Sceptres": "Weapon 1", "Crest Shields": "Weapon 2", "Foci": "Weapon 2", "Targes": "Weapon 2",
    "Tower Shields": "Weapon 2", "Bucklers": "Weapon 2", "Helmets": "Helmet", "Body Armours": "Body Armour",
    "Gloves": "Gloves", "Boots": "Boots", "Amulets": "Amulet", "Belts": "Belt", "Rings": "Ring", "Jewels": "Jewel",
  };
  const TYPE_SLOT = { Sceptre: "Weapon 1", Shield: "Weapon 2", Focus: "Weapon 2", Helmet: "Helmet",
    "Body Armour": "Body Armour", Gloves: "Gloves", Boots: "Boots", Amulet: "Amulet", Belt: "Belt", Ring: "Ring", Jewel: "Jewel" };

  const SEP = /^-{4,}$/;

  function clean(line) {
    return line
      .replace(/\s*\((implicit|rune|enchant|crafted|desecrated|fractured|augmented|unmet)\)\s*$/i, "")
      .replace(/(\d+(?:\.\d+)?)\((?:-?\d+(?:\.\d+)?)-(?:-?\d+(?:\.\d+)?)\)/g, "$1") // Ctrl+Alt+C ranges: +2(1-2)
      .replace(/(\d+(?:\.\d+)?)\(-?\d+(?:\.\d+)?\)/g, "$1")
      .trim();
  }

  // Parse clipboard text into {cls, rarity, name, base, ilvl, props, mods[], corrupted, slot}
  function parseItem(text) {
    const lines = String(text || "").replace(/\r/g, "").split("\n").map((l) => l.trim());
    const it = { cls: "", rarity: "", name: "", base: "", ilvl: 0, props: {}, mods: [], corrupted: false, unidentified: false };
    let i = 0;
    const head = [];
    for (; i < lines.length && !SEP.test(lines[i]); i++) if (lines[i]) head.push(lines[i]);
    for (const h of head) {
      let m;
      if ((m = h.match(/^Item Class:\s*(.+)$/i))) it.cls = m[1];
      else if ((m = h.match(/^Rarity:\s*(.+)$/i))) it.rarity = m[1].toUpperCase();
      else if (!it.name) it.name = h;
      else if (!it.base) it.base = h;
    }
    if (!it.base) it.base = it.name; // normal / magic items have one name line
    for (; i < lines.length; i++) {
      const raw = lines[i];
      if (!raw || SEP.test(raw) || raw.startsWith("{")) continue; // {} = Ctrl+Alt+C affix headers
      let m;
      if ((m = raw.match(/^Item Level:\s*(\d+)/i))) { it.ilvl = +m[1]; continue; }
      if (/^Corrupted$/i.test(raw)) { it.corrupted = true; continue; }
      if (/^Unidentified$/i.test(raw)) { it.unidentified = true; continue; }
      if ((m = raw.match(/^(Energy Shield|Armour|Evasion Rating|Spirit|Block chance|Quality):\s*\+?(\d+)/i))) {
        it.props[m[1].toLowerCase()] = +m[2]; continue;
      }
      if (/^(Requires|Requirements|Level:|Str:|Dex:|Int:|Sockets:|Stack Size|Note:|Rarity|Item Class)/i.test(raw)) continue;
      if (/:\s/.test(raw) && !/^Grants Skill/i.test(raw) && !/^Bonded/i.test(raw)) continue; // other "Key: value" lines
      it.mods.push(clean(raw));
    }
    it.slot = CLASS_SLOT[it.cls] || null;
    return it;
  }

  function emptyStats() {
    return { lvl: 0, arslvl: 0, inc: 0, as: 0, fire: 0, phys: 0, cold: 0, light: 0, crit: 0, critdmg: 0,
      spirit: 0, resv: 0, life: 0, incLife: 0, es: 0, incES: 0,
      res: { Fire: 0, Cold: 0, Lightning: 0, Chaos: 0 }, Str: 0, Dex: 0, Int: 0, ms: 0, minionLife: 0, other: [] };
  }

  const ELE = ["Fire", "Cold", "Lightning"];

  // Turn mod lines (+ armour/spirit values) into stat totals the weights understand.
  function statsOf(mods, opts) {
    const s = emptyStats();
    const armourPiece = opts && opts.armourES != null;
    if (armourPiece) s.es += opts.armourES;
    let sceptreSpirit = opts && opts.spirit != null ? opts.spirit : null;
    let localSpiritInc = 0, localSpiritFlat = 0;
    for (const line of mods) {
      let m, used = true;
      if (/^Bonded:/i.test(line)) continue; // conditional rune lines; ignored for both items
      if ((m = line.match(/^\+(\d+) to Level of all Minion Skills$/i))) s.lvl += +m[1];
      else if ((m = line.match(/^\+(\d+) to Level of all Skeletal Arsonist Skills$/i))) s.arslvl += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence deal|Minions deal) (\d+)% increased Damage$/i))) s.inc += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) (\d+)% increased (?:Attack Speed|Attack and Cast Speed)$/i))) s.as += +m[1];
      else if ((m = line.match(/^Allies in your Presence deal (\d+) to (\d+) added Attack (Fire|Physical|Cold|Lightning) Damage$/i))) {
        const k = { Fire: "fire", Physical: "phys", Cold: "cold", Lightning: "light" }[m[3].replace(/^./, (c) => c.toUpperCase())];
        s[k] += (+m[1] + +m[2]) / 2;
      }
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) (\d+)% increased Critical Hit Chance$/i))) s.crit += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) \+?(\d+)% (?:increased )?Critical Damage Bonus$/i))) s.critdmg += +m[1];
      else if ((m = line.match(/^\+(\d+) to Spirit$/i))) { if (sceptreSpirit == null) s.spirit += +m[1]; else localSpiritFlat += +m[1]; }
      else if ((m = line.match(/^(\d+)% increased Spirit$/i))) localSpiritInc += +m[1];
      else if ((m = line.match(/^(\d+)% increased Reservation Efficiency of Skills which create Undead Minions$/i))) s.resv += +m[1];
      else if ((m = line.match(/^(\d+)% reduced Reservation Efficiency of Skills which create Undead Minions$/i))) s.resv -= +m[1];
      else if ((m = line.match(/^\+(\d+) to maximum Life$/i))) s.life += +m[1];
      else if ((m = line.match(/^(\d+)% increased maximum Life$/i))) s.incLife += +m[1];
      else if ((m = line.match(/^\+(\d+) to maximum Energy Shield$/i))) { if (!armourPiece) s.es += +m[1]; }
      else if ((m = line.match(/^(\d+)% increased maximum Energy Shield$/i))) { if (!armourPiece) s.incES += +m[1]; }
      else if ((m = line.match(/^\+(\d+)% to (Fire|Cold|Lightning|Chaos) Resistance$/i))) s.res[cap(m[2])] += +m[1];
      else if ((m = line.match(/^\+(\d+)% to all Elemental Resistances$/i))) ELE.forEach((e) => (s.res[e] += +m[1]));
      else if ((m = line.match(/^\+(\d+)% to (Fire|Cold|Lightning) and (Fire|Cold|Lightning) Resistances$/i))) { s.res[cap(m[2])] += +m[1]; s.res[cap(m[3])] += +m[1]; }
      else if ((m = line.match(/^\+(\d+) to (Strength|Dexterity|Intelligence)$/i))) s[m[2].slice(0, 3).replace(/^./, (c) => c.toUpperCase())] += +m[1];
      else if ((m = line.match(/^\+(\d+) to (Strength|Dexterity|Intelligence) and (Strength|Dexterity|Intelligence)$/i))) { s[m[2].slice(0, 3)] += +m[1]; s[m[3].slice(0, 3)] += +m[1]; }
      else if ((m = line.match(/^\+(\d+) to all Attributes$/i))) { s.Str += +m[1]; s.Dex += +m[1]; s.Int += +m[1]; }
      else if ((m = line.match(/^(\d+)% increased Movement Speed$/i))) s.ms += +m[1];
      else if ((m = line.match(/^Minions have (\d+)% increased maximum Life$/i))) s.minionLife += +m[1];
      else if (armourPiece && /^(\d+% increased (Armour|Evasion|Energy Shield)|\+\d+ to (Armour|Evasion Rating))/i.test(line)) used = true; // already in the item's defence value
      else used = false;
      if (!used) s.other.push(line);
    }
    if (sceptreSpirit != null) s.spirit += sceptreSpirit;
    else if (opts && opts.isSceptre) s.spirit += Math.round((100 + localSpiritFlat) * (1 + localSpiritInc / 100));
    return s;
  }
  function cap(w) { return w.charAt(0).toUpperCase() + w.slice(1).toLowerCase(); }

  function statsOfParsed(it) {
    const isSceptre = it.slot === "Weapon 1";
    const armour = ["Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots"].includes(it.slot);
    return statsOf(it.mods, {
      armourES: armour ? (it.props["energy shield"] || 0) : null,
      spirit: isSceptre && it.props.spirit ? it.props.spirit : null,
      isSceptre,
    });
  }
  function statsOfGuide(g) {
    const isSceptre = g.type === "Sceptre";
    const armour = ["Shield", "Helmet", "Body Armour", "Gloves", "Boots"].includes(g.type);
    return statsOf(g.mods, { armourES: armour ? g.es : null, spirit: isSceptre ? g.spirit : null, isSceptre });
  }

  // Spirit gained from a change in undead reservation efficiency. Solved from two PoB runs per stage:
  // +10% efficiency (resv10) and, where the guide wears Bones of Ullr, removing its 25% (ullr).
  function resvModel(st) {
    if (st.ullr && st.resv10 > 0) {
      // B(1/x - 1/(x+.1)) = resv10 ; B(1/(x-.25) - 1/x) = ullr
      let lo = 0.3, hi = 5;
      const f = (x) => (0.25 / (x * (x - 0.25))) / (0.1 / (x * (x + 0.1))) - st.ullr / st.resv10;
      for (let k = 0; k < 80; k++) { const mid = (lo + hi) / 2; (f(mid) > 0 ? (lo = mid) : (hi = mid)); }
      const x = (lo + hi) / 2; return { x, B: st.resv10 * x * (x + 0.1) / 0.1 };
    }
    const x = 1; return { x, B: st.resv10 * x * (x + 0.1) / 0.1 };
  }

  // Compare a new item's stats with the stats of what it replaces, at stage st.
  function compare(nw, old, st) {
    const d = {};
    for (const k of ["lvl", "arslvl", "inc", "as", "fire", "phys", "cold", "light", "crit", "critdmg", "spirit", "resv", "life", "incLife", "es", "incES", "Str", "Dex", "Int", "ms", "minionLife"]) d[k] = (nw[k] || 0) - (old[k] || 0);
    d.res = {}; for (const e of ["Fire", "Cold", "Lightning", "Chaos"]) d.res[e] = nw.res[e] - old.res[e];

    const rm = resvModel(st);
    const eNew = rm.x + d.resv / 100;
    const spiritFromResv = eNew > 0.05 ? rm.B / rm.x - rm.B / eNew : -999;
    const spiritDelta = d.spirit * st.spiritPer + spiritFromResv;
    const left = st.spiritLeft + spiritDelta;
    const cost = st.arsCost * rm.x / Math.max(eNew, 0.05);
    let ars = 0;
    if (left < 0) ars = -Math.ceil(-left / cost - 1e-9);
    else ars = Math.floor((left + 1e-9) / cost);
    const spiritLeftAfter = left - ars * cost;

    let lin = 0;
    for (const k of Object.keys(st.w)) lin += st.w[k] * d[k];
    const mult = Math.pow(st.lvlMult, d.lvl) * Math.pow(st.arsLvlMult, d.arslvl) * Math.max(0, 1 + lin) * Math.max(0, (st.dps + ars * st.arsDps) / st.dps);
    const dpsAfter = st.dps * mult;

    const life = st.lifePer * d.life + st.incLifePer * d.incLife + st.lifePerStr * d.Str;
    const es = st.esPer * d.es + st.incESPer * d.incES;

    const warn = [];
    const resOut = {};
    for (const e of ["Fire", "Cold", "Lightning", "Chaos"]) {
      const total = st.res[e] + d.res[e];
      resOut[e] = { delta: d.res[e], total, below: total < 75 && d.res[e] < 0 && st.res[e] >= 75 };
      if (resOut[e].below) warn.push(`${e} resistance drops to ${total}% (cap 75%). Make it up on another item.`);
    }
    for (const a of ["Str", "Int", "Dex"]) {
      const have = st.attr[a] + d[a], need = st.attr["Req" + a];
      if (d[a] < 0 && have < need) warn.push(`${a === "Str" ? "Strength" : a === "Int" ? "Intelligence" : "Dexterity"} drops to ${have}, gear and gems need ${need}.`);
    }
    if (ars < 0) warn.push(`Spirit drops by ${Math.round(-spiritDelta)}: you lose ${-ars} Arsonist${ars === -1 ? "" : "s"}.`);

    const dpsPct = (mult - 1) * 100;
    const ehpPct = ((life + es) / (st.life + st.es)) * 100;
    let verdict, tone;
    const hasHole = warn.some((w) => /resistance|drops to/.test(w));
    if (dpsPct >= 10 && !hasHole) { verdict = "Big upgrade"; tone = "great"; }
    else if ((dpsPct >= 2 && ehpPct > -5 && !hasHole) || (dpsPct > -1 && ehpPct >= 5 && !hasHole)) { verdict = "Upgrade"; tone = "good"; }
    else if (dpsPct >= 2 && hasHole) { verdict = "More damage, but fix the warnings first"; tone = "mixed"; }
    else if (dpsPct > -2 && ehpPct > -5) { verdict = "About the same"; tone = "same"; }
    else { verdict = "Worse than what you have"; tone = "bad"; }
    return { d, dpsPct, dpsAfter, ars, spiritDelta, spiritLeftAfter, life, es, ehpPct, res: resOut, warn, verdict, tone };
  }

  function guideItems(st, slot) {
    return st.items.filter((g) => (TYPE_SLOT[g.type] || g.slot) === slot || (slot === "Ring" && /^Ring/.test(g.slot)) || (slot === "Jewel" && g.type === "Jewel"));
  }

  const api = { parseItem, statsOf, statsOfParsed, statsOfGuide, compare, guideItems, resvModel, BUILD_UNIQUES, CLASS_SLOT, TYPE_SLOT };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.IAChecker = api;
})(this);
