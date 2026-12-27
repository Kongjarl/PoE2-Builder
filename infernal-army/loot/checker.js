// Infernal Army item checker: parse PoE2 item text (Ctrl+C or Ctrl+Alt+C) and score it with the
// per-stage stat values that src/make_data.py calculated in Path of Building. Works in the browser
// (uses global STAGES from data.js) and in node (module.exports) for tests.
(function (root) {
  "use strict";

  const BUILD_UNIQUES = {
    "Bones of Ullr": "Core unique: 25% reservation efficiency for undead minions, which pays for extra minions.",
    "Prism Guardian": "Core unique shield: +50 Spirit and +20% all elemental resistances.",
    "Voices": "Premium unique: extra jewel sockets for more minion jewels.",
    "Prism of Belief": "Premium unique (stage 07): roll +3 to Level of all Summon Spectre Skills for the Vaal Guards.",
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
      .replace(/\s*\((implicit|rune|enchant|crafted|desecrated|fractured|augmented|vaal|unmet)\)\s*$/i, "")
      .replace(/(\d+(?:\.\d+)?)\((?:-?\d+(?:\.\d+)?)-(?:-?\d+(?:\.\d+)?)\)/g, "$1") // Ctrl+Alt+C ranges: +2(1-2)
      .replace(/(\d+(?:\.\d+)?)\(-?\d+(?:\.\d+)?\)/g, "$1")
      .trim();
  }

  // Class of an item whose text lacks a class the game uses: trade site copies ("Ring", or no line at all).
  // The base item decides; magic items have the base inside their one name line ("Fiery Ruby Ring of Ice").
  function classOf(cls, name, base) {
    if (CLASS_SLOT[cls]) return cls;
    const B = typeof BASES !== "undefined" ? BASES : root.BASES || {};
    const line = (base || name).replace(/^Superior /, "");
    let b = B[line] ? line : "";
    if (!b && !cls && !(base && base !== name)) for (const k of Object.keys(B)) if (k.length > b.length && ` ${line} `.includes(` ${k} `)) b = k;
    return (b && BASE_CLASS[B[b][0]]) || BASE_CLASS[cls] || cls;
  }

  // Parse clipboard text into {cls, rarity, name, base, ilvl, props, mods[], corrupted, slot}
  function parseItem(text) {
    text = String(text || "");
    let corrupted = false;
    if (!/^\s*Item Class:/im.test(text) && /^\s*Implicits:\s*\d/im.test(text)) { // Path of Building's item text
      corrupted = /^\s*Corrupted\s*$/im.test(text);
      text = pobToClipboard(text);
    }
    const lines = text.replace(/\r/g, "").split("\n").map((l) => l.trim());
    const it = { cls: "", rarity: "", name: "", base: "", ilvl: 0, props: {}, mods: [], kinds: [], corrupted, unidentified: false };
    let i = 0;
    const head = [];
    for (; i < lines.length && !SEP.test(lines[i]); i++) if (lines[i]) head.push(lines[i]);
    for (const h of head) {
      let m;
      if ((m = h.match(/^Item Class:\s*(.*)$/i))) it.cls = m[1];
      else if ((m = h.match(/^Rarity:\s*(.+)$/i))) it.rarity = m[1].toUpperCase();
      else if (!it.name) it.name = h;
      else if (!it.base) it.base = h;
    }
    it.cls = classOf(it.cls, it.name, it.base);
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
      const km = raw.match(/\((implicit|rune|enchant|crafted|desecrated|fractured|augmented|vaal)\)\s*$/i);
      it.mods.push(clean(raw));
      it.kinds.push(km ? km[1].toLowerCase() : "explicit");
    }
    it.slot = CLASS_SLOT[it.cls] || null;
    return it;
  }

  function emptyStats() {
    return { lvl: 0, arslvl: 0, spectrelvl: 0, inc: 0, as: 0, fire: 0, phys: 0, cold: 0, light: 0, crit: 0, critdmg: 0, cdr: 0,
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
      else if ((m = line.match(/^\+(\d+) to Level of all (?:Summon )?Spectre Skills$/i))) s.spectrelvl += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence deal|Minions deal) (\d+)% increased Damage$/i))) s.inc += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) (\d+)% increased (?:Attack Speed|Attack and Cast Speed)$/i))) s.as += +m[1];
      else if ((m = line.match(/^Allies in your Presence deal (\d+) to (\d+) added Attack (Fire|Physical|Cold|Lightning) Damage$/i))) {
        const k = { Fire: "fire", Physical: "phys", Cold: "cold", Lightning: "light" }[m[3].replace(/^./, (c) => c.toUpperCase())];
        s[k] += (+m[1] + +m[2]) / 2;
      }
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) (\d+)% increased Critical Hit Chance$/i))) s.crit += +m[1];
      else if ((m = line.match(/^(?:Allies in your Presence have|Minions have) \+?(\d+)% (?:increased )?Critical Damage Bonus$/i))) s.critdmg += +m[1];
      else if ((m = line.match(/^(?:Minions|Allies in your Presence|You and Allies in your Presence) have (\d+)% increased Cooldown Recovery Rate$/i))) s.cdr += +m[1];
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
    if (st.resvX) return { x: st.resvX, B: st.resvB };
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
  function compare(nw, old, st, spare) {
    // spare: unused Spirit on your character (default: what the guide's character has left at this stage)
    const d = {};
    for (const k of ["lvl", "arslvl", "spectrelvl", "inc", "as", "fire", "phys", "cold", "light", "crit", "critdmg", "cdr", "spirit", "resv", "life", "incLife", "es", "incES", "Str", "Dex", "Int", "ms", "minionLife"]) d[k] = (nw[k] || 0) - (old[k] || 0);
    d.res = {}; for (const e of ["Fire", "Cold", "Lightning", "Chaos"]) d.res[e] = nw.res[e] - old.res[e];

    const rm = resvModel(st);
    const eNew = rm.x + d.resv / 100;
    const spiritFromResv = eNew > 0.05 ? rm.B / rm.x - rm.B / eNew : -999;
    const spiritDelta = d.spirit * st.spiritPer + spiritFromResv;
    const spare0 = Number.isFinite(spare) ? spare : st.spiritLeft;
    const left = spare0 + spiritDelta;
    const cost = st.arsCost * rm.x / Math.max(eNew, 0.05);
    let ars = 0;
    if (left < 0) ars = -Math.ceil(-left / cost - 1e-9);
    else ars = Math.floor((left + 1e-9) / cost);
    const spiritLeftAfter = left - ars * cost;

    let lin = 0;
    for (const k of Object.keys(st.w)) lin += st.w[k] * d[k];
    const mult = Math.pow(st.lvlMult, d.lvl) * Math.pow(st.arsLvlMult, st.unitLvl === "spectre" ? d.spectrelvl : d.arslvl) * Math.max(0, 1 + lin) * Math.max(0, 1 + (st.cdr || 0) * d.cdr) * Math.max(0, (st.dps + ars * st.arsDps) / st.dps);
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
    if (ars < 0) warn.push(`Spirit drops by ${Math.round(-spiritDelta)}: you lose ${-ars} ${ars === -1 ? (st.unit || "Arsonist") : (st.units || "Arsonists")}.`);

    // resistances below the 75% cap that this item raises (a real gain, not just a tie-breaker)
    let resFix = 0;
    for (const e of ["Fire", "Cold", "Lightning"]) {
      const before = Math.min(75, st.res[e]), after = Math.min(75, st.res[e] + d.res[e]);
      if (after > before) resFix += after - before;
    }
    const dpsPct = (mult - 1) * 100;
    const ehpPct = ((life + es) / (st.life + st.es)) * 100;
    let verdict, tone;
    const hasHole = warn.some((w) => /resistance|drops to/.test(w));
    if (dpsPct >= 10 && !hasHole) { verdict = "Big upgrade"; tone = "great"; }
    else if ((dpsPct >= 2 && ehpPct > -5 && !hasHole) || (dpsPct > -1 && ehpPct >= 5 && !hasHole)) { verdict = "Upgrade"; tone = "good"; }
    else if (dpsPct >= 2 && hasHole) { verdict = "More damage, but fix the warnings first"; tone = "mixed"; }
    else if (resFix >= 10 && dpsPct > -3 && ehpPct > -5 && !hasHole) { verdict = `Upgrade: +${Math.round(resFix)}% resistance you are missing`; tone = "good"; }
    else if (dpsPct > -2 && ehpPct > -5) { verdict = "About the same"; tone = "same"; }
    else { verdict = "Worse than what you have"; tone = "bad"; }
    return { d, resFix, dpsPct, dpsAfter, ars, spiritDelta, spiritLeftAfter, spare: spare0, unitCost: cost, life, es, ehpPct, res: resOut, warn, verdict, tone };
  }

  function guideItems(st, slot) {
    return st.items.filter((g) => (TYPE_SLOT[g.type] || g.slot) === slot || (slot === "Ring" && /^Ring/.test(g.slot)) || (slot === "Jewel" && g.type === "Jewel"));
  }

  // ---------------------------------------------------------------- energy shield from base data
  // Same formula as PoB: (base ES + local flat) * (1 + local increases) * (1 + quality)
  function localES(base, mods, quality) {
    const B = (typeof BASES !== "undefined" ? BASES : root.BASES || {})[base];
    if (!B || !B[1]) return null;
    let flat = B[1], inc = 0, m;
    for (const l0 of mods) {
      const l = l0.replace(/\s*\((implicit|rune)\)$/, "");
      if (/^Bonded:/i.test(l)) continue;
      if ((m = l.match(/^\+(\d+) to maximum Energy Shield$/i))) flat += +m[1];
      else if ((m = l.match(/^(\d+)% increased (?:Energy Shield|Armour and Energy Shield|Evasion and Energy Shield|Armour, Evasion and Energy Shield)$/i))) inc += +m[1];
    }
    return Math.round(flat * (1 + inc / 100) * (1 + (quality || 0) / 100));
  }
  const BASE_CLASS = { Sceptre: "Sceptres", Shield: "Crest Shields", Focus: "Foci", Helmet: "Helmets", "Body Armour": "Body Armours",
    Gloves: "Gloves", Boots: "Boots", Amulet: "Amulets", Belt: "Belts", Ring: "Rings", Jewel: "Jewels" };

  // ---------------------------------------------------------------- Path of Building codes
  // A PoB code is base64url of zlib-deflated build XML. Returns [{slot, text}] for the active item set.
  async function decodePoB(code) {
    let s = String(code || "").trim();
    const m = s.match(/[A-Za-z0-9_\-+/=]{200,}/);
    if (!m) throw new Error("That is not a Path of Building code.");
    s = m[0].replace(/-/g, "+").replace(/_/g, "/");
    const bin = Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
    const ds = new DecompressionStream("deflate");
    const xml = await new Response(new Blob([bin]).stream().pipeThrough(ds)).text();
    return pobItemsFromXML(xml);
  }
  function pobItemsFromXML(xml) {
    const doc = new DOMParser().parseFromString(xml, "text/xml");
    const itemsEl = doc.querySelector("Items");
    if (!itemsEl) throw new Error("No items in that build.");
    const items = {};
    doc.querySelectorAll("Items > Item").forEach((it) => (items[it.getAttribute("id")] = it.textContent));
    const active = itemsEl.getAttribute("activeItemSet") || "1";
    let set = doc.querySelector(`Items > ItemSet[id="${active}"]`) || doc.querySelector("Items > ItemSet");
    const slots = set ? set.querySelectorAll("Slot") : doc.querySelectorAll("Items > Slot");
    const out = [];
    slots.forEach((sl) => {
      const name = sl.getAttribute("name"), id = sl.getAttribute("itemId");
      if (id && id !== "0" && items[id] && /^(Weapon 1|Weapon 2|Helmet|Body Armour|Gloves|Boots|Amulet|Belt|Ring 1|Ring 2)$/.test(name)) out.push({ slot: name, text: pobToClipboard(items[id]) });
    });
    if (!out.length) throw new Error("No equipped items found in that build.");
    return out;
  }
  // Turn PoB's raw item text into the in-game Ctrl+C layout that parseItem reads.
  function pobToClipboard(raw) {
    const lines = raw.replace(/\r/g, "").split("\n").map((l) => l.trim()).filter(Boolean);
    let rarity = "", i = 0;
    if (/^Rarity:/i.test(lines[0])) { rarity = lines[0].split(":")[1].trim(); i = 1; }
    const name = lines[i++] || "";
    let base = lines[i] && !/:/.test(lines[i]) && !/^\{/.test(lines[i]) ? lines[i++] : name;
    let quality = 0, ilvl = 0, variant = null, implicits = 0, implicitsSeen = 0, esProp = null, spiritProp = null;
    const runes = [];
    const mods = [];
    for (; i < lines.length; i++) {
      let l = lines[i], m;
      if ((m = l.match(/^Quality:\s*\+?(\d+)/i))) { quality = +m[1]; continue; }
      if ((m = l.match(/^Item Level:\s*(\d+)/i))) { ilvl = +m[1]; continue; }
      if ((m = l.match(/^Selected Variant:\s*(\d+)/i))) { variant = +m[1]; continue; }
      if ((m = l.match(/^Implicits:\s*(\d+)/i))) { implicits = +m[1]; continue; }
      if ((m = l.match(/^Energy Shield:\s*(\d+)/i))) { esProp = +m[1]; continue; }
      if ((m = l.match(/^Spirit:\s*(\d+)/i))) { spiritProp = +m[1]; continue; }
      if ((m = l.match(/^Rune:\s*(.+)$/i))) { runes.push(m[1].trim()); continue; }
      if (/^(Unique ID|LevelReq|Sockets|Rune|Prefix|Suffix|Has Alt Variant|Selected Alt Variant|League|Source|Limited to|Radius|Variant|Catalyst|CatalystQuality|Talisman Tier|Armour|Evasion|Ward|ArmourBasePercentile|EvasionBasePercentile|EnergyShieldBasePercentile|WardBasePercentile|Requires|Corrupted|Mirrored|Split|Crafted|Shaper|Elder|Note|Charm Slots|Quality \(|Mod Range)/i.test(l) && /:|^Corrupted$|^Mirrored$/.test(l)) continue;
      const tags = [];
      l = l.replace(/\{([^}]*)\}/g, (_, t) => { tags.push(t); return ""; }).trim();
      const v = tags.find((t) => /^variant:/.test(t));
      if (v && variant != null && !v.slice(8).split(",").map(Number).includes(variant)) continue;
      const r = tags.find((t) => /^range:/.test(t));
      const rr = r ? +r.slice(6) : 0.5;
      l = l.replace(/\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)/g, (_, a, b) => { const x = +a + (+b - +a) * rr; return String(Number.isInteger(+a) && Number.isInteger(+b) ? Math.round(x) : Math.round(x * 10) / 10); });
      if (l) { mods.push(implicitsSeen < implicits ? l + " (implicit)" : l); implicitsSeen++; }
    }
    const B = (typeof BASES !== "undefined" ? BASES : root.BASES || {})[base];
    const cls = B ? BASE_CLASS[B[0]] || "" : "";
    // socketed runes / soul cores: PoB stores only their names, so add their lines like the game shows them
    const RU = typeof RUNES !== "undefined" ? RUNES : root.RUNES || {};
    const t = B ? B[0] : "";
    const keys = { Sceptre: ["sceptre", "weapon"], Shield: ["crest shield", "armour"], Focus: ["focus", "caster"], Helmet: ["helmet", "armour"],
      "Body Armour": ["body armour", "armour"], Gloves: ["gloves", "armour"], Boots: ["boots", "armour"] }[t] || [];
    for (const rn of runes) {
      const r = RU[rn]; if (!r) continue;
      const k = keys.find((x) => r[x]); if (k) mods.unshift(...r[k].map((x) => x + " (rune)"));
    }
    const props = [];
    const es = esProp != null ? esProp : localES(base, mods, quality);
    if (B && B[1] && es) props.push("Energy Shield: " + es);
    if (B && B[0] === "Sceptre") {
      let inc = 0, flat = 0, m;
      for (const l0 of mods) { const l = l0.replace(/\s*\((implicit|rune)\)$/, ""); if ((m = l.match(/^(\d+)% increased Spirit$/i))) inc += +m[1]; else if ((m = l.match(/^\+(\d+) to Spirit$/i))) flat += +m[1]; }
      props.push("Spirit: " + (spiritProp != null ? spiritProp : Math.round((B[4] + flat) * (1 + inc / 100))));
    }
    const rr = rarity ? rarity.charAt(0) + rarity.slice(1).toLowerCase() : "Rare";
    return [`Item Class: ${cls}`, `Rarity: ${rr}`, name, base, "--------", ...props, ...(props.length ? ["--------"] : []),
      ...(ilvl ? [`Item Level: ${ilvl}`, "--------"] : []), ...mods].join("\n");
  }

  // ---------------------------------------------------------------- trade search
  // Weighted-sum search on the official PoE2 trade site. 1 weight point ~ 0.1% of the stage's damage
  // (defence counted at half value: 1% more life+ES = 0.5% damage). Resistances 3 points per 1%.
  const TRADE_CAT = { "Weapon 1": "weapon.sceptre", "Weapon 2": "armour.shield", Helmet: "armour.helmet", "Body Armour": "armour.chest",
    Gloves: "armour.gloves", Boots: "armour.boots", Amulet: "accessory.amulet", Belt: "accessory.belt", Ring: "accessory.ring", "Ring 1": "accessory.ring", "Ring 2": "accessory.ring", Jewel: "jewel" };
  // Trade search weights: 1000 points = +100% damage. Only items at least MARGIN points (+3% damage
  // or the same in life/ES) above the item you wear are listed.
  const RESW = 0.5, MARGIN = 30;
  // "securable" = Instant Buyout only (offline sellers included, fixed price). Same value as PoB uses.
  const TRADE_STATUS = "securable";
  function tradeWeights(st, slot) {
    const P = 1000, eh = 0.5 * P / (st.life + st.es);
    const spiritPt = (st.arsDps / st.dps) * P / st.arsCost * st.spiritPer;
    const w = [
      ["explicit.stat_2162097452", (st.lvlMult - 1) * P], // +# to Level of all Minion Skills
      ["explicit.stat_1798257884", st.w.inc * P], ["explicit.stat_1589917703", st.w.inc * P],
      ["explicit.stat_1998951374", st.w.as * P], ["explicit.stat_3091578504", st.w.as * P],
      ["explicit.stat_849987426", st.w.fire * P], ["explicit.stat_1574590649", st.w.phys * P],
      ["explicit.stat_2347036682", st.w.cold * P], ["explicit.stat_2854751904", st.w.light * P],
      ["explicit.stat_1250712710", st.w.crit * P], ["explicit.stat_491450213", st.w.crit * P],
      ["explicit.stat_3057012405", st.w.critdmg * P], ["explicit.stat_1854213750", st.w.critdmg * P],
      ["explicit.stat_1691403182", (st.cdr || 0) * P], // Minions have #% increased Cooldown Recovery Rate
      ["explicit.stat_3981240776", spiritPt], ["explicit.stat_3984865854", spiritPt], ["explicit.stat_1416406066", spiritPt],
      ["pseudo.pseudo_total_life", st.lifePer * eh],
      // Resistances only as a tie-breaker: 1000 points = +100% damage, so 1% resistance = 0.05% damage.
      // (At 3 points per % they outweighed minion levels and the search filled up with resistance-only items.)
      ["pseudo.pseudo_total_fire_resistance", RESW], ["pseudo.pseudo_total_cold_resistance", RESW],
      ["pseudo.pseudo_total_lightning_resistance", RESW], ["pseudo.pseudo_total_chaos_resistance", RESW],
    ];
    if (!/Helmet|Body|Gloves|Boots|Weapon 2/.test(slot)) w.push(["explicit.stat_3489782002", st.esPer * eh], ["explicit.stat_2482852589", st.incESPer * eh]);
    if (slot === "Boots") w.push(["explicit.stat_2250533757", 10]);
    return w.filter(([, v]) => v > 0.01).map(([id, v]) => [id, Math.round(v * 100) / 100]);
  }
  // Score of an item with the same weights (to set the search minimum above what you have).
  function tradeScore(s, st, slot) {
    const W = Object.fromEntries(tradeWeights(st, slot));
    const g = (id) => W[id] || 0;
    let v = s.lvl * g("explicit.stat_2162097452") + s.inc * g("explicit.stat_1798257884") + s.as * g("explicit.stat_1998951374")
      + s.fire * g("explicit.stat_849987426") + s.phys * g("explicit.stat_1574590649") + s.cold * g("explicit.stat_2347036682") + s.light * g("explicit.stat_2854751904")
      + s.crit * g("explicit.stat_1250712710") + s.critdmg * g("explicit.stat_3057012405") + s.cdr * g("explicit.stat_1691403182")
      + (slot === "Weapon 1" ? Math.max(0, s.spirit - 100) : s.spirit) * g("explicit.stat_3981240776")
      + s.life * g("pseudo.pseudo_total_life") + s.ms * g("explicit.stat_2250533757")
      + (s.res.Fire + s.res.Cold + s.res.Lightning + s.res.Chaos) * RESW;
    if (!/Helmet|Body|Gloves|Boots|Weapon 2/.test(slot)) v += s.es * g("explicit.stat_3489782002") + s.incES * g("explicit.stat_2482852589");
    return v;
  }
  async function tradeUrl(slot, st, cur, opts) {
    const league = (opts && opts.league) || "Standard";
    let min = cur ? Math.round(tradeScore(cur, st, slot) + MARGIN) : 1;
    // "like" = an upgrade item shown on the page: list items at least 90% as good as it (cheapest first).
    if (opts && opts.like) min = Math.max(min, Math.round(0.9 * tradeScore(opts.like, st, slot)));
    const filters = { type_filters: { filters: { category: { option: TRADE_CAT[slot] }, rarity: { option: "nonunique" } } } };
    if (slot === "Weapon 1") filters.type_filters.filters.category = { option: "weapon.sceptre" };
    if (opts && opts.maxPrice) filters.trade_filters = { filters: { price: { max: opts.maxPrice, option: opts.currency || "exalted" } } };
    if (opts && opts.esMin && /Helmet|Body|Gloves|Boots|Weapon 2/.test(slot)) filters.equipment_filters = { filters: { es: { min: Math.round(opts.esMin) } } };
    const query = { status: { option: TRADE_STATUS }, filters,
      stats: [{ type: "weight", value: { min }, filters: tradeWeights(st, slot).map(([id, w]) => ({ id, value: { weight: w }, disabled: false })) }] };
    // Resistances the character needs from this slot: results must keep at least that much (else they are not upgrades).
    const rf = Object.entries((opts && opts.resMin) || {}).filter(([, v]) => v > 0)
      .map(([e, v]) => ({ id: `pseudo.pseudo_total_${e.toLowerCase()}_resistance`, value: { min: Math.ceil(v) }, disabled: false }));
    if (rf.length) query.stats.push({ type: "and", filters: rf });
    if (slot === "Weapon 1") query.type = "Rattling Sceptre";
    // Same packing as Path of Building's trade links: gzip + base64url of the query object.
    const json = JSON.stringify(query);
    const gz = await new Response(new Blob([json]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer();
    let bin = ""; new Uint8Array(gz).forEach((b) => (bin += String.fromCharCode(b)));
    const enc = btoa(bin).replace(/\+/g, "-").replace(/\//g, "_");
    const lg = encodeURIComponent(league); // same encoding as Path of Building (spaces as %20)
    return { url: `https://www.pathofexile.com/trade2/search/poe2/${lg}/${enc}`, min, json };
  }


  // ---------------------------------------------------------------- any build (generic values)
  // BUILDS (builds.js): per slot, PoB-measured value of one unit of each mod line template and of each base.
  // tkey() must match src/make_stats.py and the template keys in builds.js after lower-casing.
  function tkey(line) {
    return String(line).replace(/\(-?\d+(?:\.\d+)?--?\d+(?:\.\d+)?\)/g, "#").replace(/\d+(?:\.\d+)?/g, "#").replace(/[+-]#/g, "#").trim().toLowerCase();
  }
  function lineValue(line) {
    const n = String(line).replace(/\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)/g, (_, a, b) => String((+a + +b) / 2)).match(/\d+(?:\.\d+)?/g);
    if (!n) return 1;
    const v = n.reduce((a, b) => a + +b, 0) / n.length;
    return /\breduced\b|\bless\b/i.test(line) && !/reduced (?:mana )?cost|less damage taken|reduced damage taken/i.test(line) ? -v : v;
  }
  const _tplCache = new WeakMap();
  function tplOf(slotData) {
    let t = _tplCache.get(slotData);
    if (!t) { t = {}; for (const [k, v] of Object.entries(slotData.tpl || {})) t[tkey(k)] = v; _tplCache.set(slotData, t); }
    return t;
  }
  // value vector [dps fraction, life, es, ehp fraction, spirit, mana] of an item's mod lines on a slot
  // (implicit lines are part of the base, which is valued separately)
  // Damage model per item: the bare base's damage (measured), plus added damage lines summed together
  // (on weapons, local increased physical damage also multiplies local added physical damage), times
  // every other damage line as its own multiplier on top of the bare base. Levels, attack speed and
  // increased damage multiply each other in the game, so adding them up undercounts strong items.
  const FLAT = /^adds # to # (physical|fire|cold|lightning|chaos) damage( to attacks)?$/, W_INC = "#% increased physical damage";
  function genericValue(mods, slotData, kinds) {
    const T = tplOf(slotData), v = [0, 0, 0, 0, 0, 0], used = [], other = [], mult = [];
    const weapon = /Bow|Mace|Crossbow|Quarterstaff|Spear|Sword|Axe|Dagger|Claw|Flail|Talisman/.test(slotData.type || "");
    let add = 0, flatPhys = 0, incPct = 0;
    mods.forEach((l, i) => {
      if (kinds && kinds[i] === "implicit") return;
      if (/^Bonded:/i.test(l)) { other.push(l); return; }
      const k = tkey(l), w = T[k];
      if (!w) { other.push(l); return; }
      const x = lineValue(l);
      used.push(l);
      for (let j = 1; j < 6; j++) v[j] += w[j] * x;
      if (FLAT.test(k)) { add += w[0] * x; if (weapon && /physical/.test(k)) flatPhys += w[0] * x; }
      else if (weapon && k === W_INC) { add += w[0] * x; incPct += x; }
      else if (w[0]) mult.push(w[0] * x);
    });
    add += flatPhys * incPct / 100;
    return { v, add, mult, used, other };
  }
  // Change from the build's own item in this slot to item x ({mods, kinds, base}), as
  // [dps fraction, life, es, ehp fraction, spirit, mana].
  function genericDelta(x, S) {
    const g = genericValue(x.mods, S, x.kinds);
    const bv = (x.base && x.base !== S.base && S.bases[x.base]) || [0, 0, 0, 0, 0, 0];
    const d = S.bare.slice(0, 6).map((b, i) => b + bv[i] + g.v[i]);
    const dBare = 1 + S.bare[0] + bv[0];
    if (dBare > 0.05) d[0] = (dBare + g.add) * g.mult.reduce((m, w) => m * Math.max(0, 1 + w / dBare), 1) - 1;
    else d[0] = dBare - 1 + g.add + g.mult.reduce((a, w) => a + w, 0);
    return { d, other: g.other, knownBase: !x.base || x.base === S.base || !!S.bases[x.base] };
  }
  // Compare a new item with what it replaces (cur: {mods, kinds, base}, or null for the build's own item) on build B.
  function compareGeneric(it, cur, B, slot) {
    const S = B.slots[slot];
    const old = cur || { mods: S.mods, base: S.base };
    const n = genericDelta(it, S);
    const o = cur ? genericDelta(cur, S).d : [0, 0, 0, 0, 0, 0];
    const d = n.d.map((x, i) => x - o[i]);
    const a = { other: n.other };
    const sNew = statsOf(it.mods, {}), sOld = statsOf(old.mods, {});
    const warn = [], res = {};
    for (const e of ["Fire", "Cold", "Lightning", "Chaos"]) {
      const delta = sNew.res[e] - sOld.res[e], total = B.res[e] + delta;
      res[e] = { delta, total, below: total < 75 && delta < 0 && B.res[e] >= 75 };
      if (res[e].below) warn.push(`${e} resistance drops to ${Math.round(total)}% (cap 75%). Make it up on another item.`);
    }
    const dd = { Str: sNew.Str - sOld.Str, Dex: sNew.Dex - sOld.Dex, Int: sNew.Int - sOld.Int, ms: sNew.ms - sOld.ms };
    for (const at of ["Str", "Int", "Dex"]) {
      const have = B.attr[at] + dd[at], need = B.attr["Req" + at];
      if (dd[at] < 0 && have < need) warn.push(`${at === "Str" ? "Strength" : at === "Int" ? "Intelligence" : "Dexterity"} drops to ${Math.round(have)}, gear and gems need ${Math.round(need)}.`);
    }
    if (d[4] < -0.5 && B.spiritLeft + d[4] < 0) warn.push(`Spirit drops by ${Math.round(-d[4])}: not enough left for your auras and minions.`);
    if (!n.knownBase) warn.push(`${it.base} is another item type than the build uses here (${S.base}). Only its mods are counted.`);
    if (/UNIQUE/i.test(it.rarity || "") && n.other.length) warn.push("Unique effects that are not plain stats are not counted. Check them in Path of Building.");
    const dpsPct = d[0] * 100, ehpPct = d[3] * 100;
    const hasHole = warn.some((w) => /resistance|drops/.test(w));
    let verdict, tone;
    if (dpsPct >= 10 && !hasHole) { verdict = "Big upgrade"; tone = "great"; }
    else if ((dpsPct >= 2 && ehpPct > -5 && !hasHole) || (dpsPct > -1 && ehpPct >= 5 && !hasHole)) { verdict = "Upgrade"; tone = "good"; }
    else if (dpsPct >= 2 && hasHole) { verdict = "More damage, but fix the warnings first"; tone = "mixed"; }
    else if (dpsPct > -2 && ehpPct > -5) { verdict = "About the same"; tone = "same"; }
    else { verdict = "Worse than what you have"; tone = "bad"; }
    return { d: dd, dpsPct, dpsAfter: B.dps * (1 + d[0]), ars: 0, spiritDelta: d[4], life: d[1], es: d[2], ehpPct, res, warn, verdict, tone, other: a.other };
  }

  // ---------------------------------------------------------------- trade: generic weights, sell search
  const CLASS_CAT = { "One Hand Maces": "weapon.onemace", "Two Hand Maces": "weapon.twomace", Bows: "weapon.bow", Crossbows: "weapon.crossbow",
    Quarterstaves: "weapon.warstaff", Staves: "weapon.staff", Wands: "weapon.wand", Sceptres: "weapon.sceptre", Spears: "weapon.spear",
    Quivers: "armour.quiver", Foci: "armour.focus", Bucklers: "armour.buckler", "Crest Shields": "armour.shield", "Tower Shields": "armour.shield", Shields: "armour.shield",
    Helmets: "armour.helmet", "Body Armours": "armour.chest", Gloves: "armour.gloves", Boots: "armour.boots", Amulets: "accessory.amulet",
    Rings: "accessory.ring", Belts: "accessory.belt", Jewels: "jewel", Flasks: "flask", Charms: "flask.charm", "Life Flasks": "flask.life", "Mana Flasks": "flask.mana",
    Talismans: "weapon.talisman", Claws: "weapon.claw", Daggers: "weapon.dagger", "One Hand Swords": "weapon.onesword", "Two Hand Swords": "weapon.twosword",
    "One Hand Axes": "weapon.oneaxe", "Two Hand Axes": "weapon.twoaxe", Flails: "weapon.flail", Traps: "weapon.trap" };
  const TYPE_CLASS = { "Two Hand Mace": "Two Hand Maces", "One Hand Mace": "One Hand Maces", Bow: "Bows", Staff: "Staves", Wand: "Wands", Sceptre: "Sceptres",
    Quiver: "Quivers", Focus: "Foci", Shield: "Crest Shields", Helmet: "Helmets", "Body Armour": "Body Armours", Gloves: "Gloves", Boots: "Boots",
    Amulet: "Amulets", Ring: "Rings", Belt: "Belts", Crossbow: "Crossbows", Quarterstaff: "Quarterstaves", Spear: "Spears", Buckler: "Bucklers" };
  function statId(line, kind, local) {
    const T = typeof TSTATS !== "undefined" ? TSTATS : root.TSTATS || {};
    const e = T[tkey(line)];
    if (!e) return null;
    const o = typeof e === "string" ? { e } : e;
    const pick = (k) => (o[k] ? o[k] : null);
    let h, typ = "explicit";
    if (kind === "implicit") { h = pick("i") || o.e; typ = "implicit"; }
    else if (kind === "rune") { h = pick("r") || o.e; typ = "rune"; }
    else if (kind === "desecrated") { h = pick("d") || o.e; typ = "desecrated"; }
    else if (local && o.l) h = o.l;
    else h = o.e || o.l;
    return h ? `${typ}.stat_${h}` : null;
  }
  async function packTrade(query, league) {
    const json = JSON.stringify(query);
    const gz = await new Response(new Blob([json]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer();
    let bin = ""; new Uint8Array(gz).forEach((b) => (bin += String.fromCharCode(b)));
    const enc = btoa(bin).replace(/\+/g, "-").replace(/\//g, "_");
    return { url: `https://www.pathofexile.com/trade2/search/poe2/${encodeURIComponent(league || "Standard")}/${enc}`, json };
  }
  // Upgrade search for a generic build: weight 1000 per 100% damage, defence (EHP) at half value, resistances 3 per 1%.
  async function tradeUrlGeneric(slot, B, cur, opts) {
    const S = B.slots[slot];
    const local = /^(Weapon|Helmet|Body|Gloves|Boots)/.test(slot);
    const W = {};
    for (const [k, v] of Object.entries(S.tpl)) {
      const w = (v[0] + 0.5 * v[3]) * 1000;
      if (w < 0.01) continue;
      const id = statId(k, "explicit", local);
      if (id && !/resistance$/i.test(k)) W[id] = Math.max(W[id] || 0, Math.round(w * 100) / 100);
    }
    for (const e of ["fire", "cold", "lightning", "chaos"]) W[`pseudo.pseudo_total_${e}_resistance`] = RESW;
    const mods = cur ? cur.mods : S.mods;
    let score = 0;
    for (const l of mods) { const id = statId(l, "explicit", local); if (id && W[id]) score += W[id] * lineValue(l); }
    const sr = statsOf(mods, {}).res; score += RESW * (sr.Fire + sr.Cold + sr.Lightning + sr.Chaos);
    const min = Math.round(score + MARGIN);
    const cat = CLASS_CAT[TYPE_CLASS[S.type]] || null;
    const filters = { type_filters: { filters: { rarity: { option: "nonunique" } } } };
    if (cat) filters.type_filters.filters.category = { option: cat };
    if (opts && opts.maxPrice) filters.trade_filters = { filters: { price: { max: opts.maxPrice, option: "exalted" } } };
    const query = { query: { status: { option: TRADE_STATUS }, filters,
      stats: [{ type: "weight", value: { min }, filters: Object.entries(W).map(([id, w]) => ({ id, value: { weight: w }, disabled: false })) }] }, sort: { "statgroup.0": "desc" } };
    const r = await packTrade(query.query, opts && opts.league);
    return { url: r.url, min, json: r.json };
  }
  // "What is this worth?": items like this one (same class, at least all but one of its mods at 85% or more).
  async function sellUrl(it, opts) {
    const local = /^(Weapon|Helmet|Body|Gloves|Boots)/.test(it.slot || "") || /Shields|Foci|Bucklers/.test(it.cls);
    const filters = { type_filters: { filters: {} } };
    const cat = CLASS_CAT[it.cls];
    if (cat) filters.type_filters.filters.category = { option: cat };
    const q = { status: { option: TRADE_STATUS }, filters, stats: [] };
    if (/UNIQUE/i.test(it.rarity)) { q.name = it.name; q.type = it.base; }
    else {
      filters.type_filters.filters.rarity = { option: "nonunique" };
      if (it.ilvl && /Rings|Amulets|Belts|Jewels/.test(it.cls) === false) filters.misc_filters = { filters: { ilvl: { min: Math.max(1, it.ilvl - 5) } } };
      const f = [], seen = new Set();
      it.mods.forEach((l, i) => {
        const kind = it.kinds ? it.kinds[i] : "explicit";
        if (kind === "rune" || kind === "enchant") return;
        const id = statId(l, kind, local);
        if (!id || seen.has(id)) return;
        seen.add(id);
        const v = lineValue(l);
        f.push({ id, value: v > 0 ? { min: Math.floor(v * 0.85 * 10) / 10 } : {}, disabled: false });
      });
      if (f.length) q.stats.push(f.length > 2 ? { type: "count", value: { min: f.length - 1 }, filters: f } : { type: "and", filters: f });
    }
    if (opts && opts.maxPrice) filters.trade_filters = { filters: { price: { max: opts.maxPrice, option: "exalted" } } };
    return packTrade(q, opts && opts.league);
  }

  const api = { packTrade, statIdOf: (l) => statId(l, "explicit", false), TRADE_STATUS, TRADE_CAT, tkey, lineValue, genericValue, genericDelta, compareGeneric, tradeUrlGeneric, sellUrl, statId, CLASS_CAT, parseItem, decodePoB, pobItemsFromXML, pobToClipboard, localES, tradeUrl, tradeWeights, tradeScore, statsOf, statsOfParsed, statsOfGuide, compare, guideItems, resvModel, BUILD_UNIQUES, CLASS_SLOT, TYPE_SLOT };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.IAChecker = api;
})(this);
