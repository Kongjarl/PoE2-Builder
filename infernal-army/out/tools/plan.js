// Mads's upgrade plan: what to do next, in order, and what to corrupt. Shown on Now, My gear and Corruption.
// Written by hand from Path of Building runs (0.28.1, 27 Dec 2026, level 75), the same steps as in
// planner/src/build_mine.py. Redo both after a new PoB code (src/test_plan.js checks that they agree).
// The page only uses the plan while mine.js still holds the character it was made for (dps).
// steps: t = title, s = one line, gain = % damage on top of the steps before it, slot = gear slot, how = details.
const MYPLAN = {
  key: "1227", dps: 198213, date: "27 December",
  steps: [
    { t: "3rd and 4th trial", s: "17 Vaal Guards instead of 13", gain: 30, trial: 1,
      how: ["The 3rd trial (points 5 and 6) gives no extra Guards yet, but it opens the way to Beidat's Will.", "The 4th trial (points 7 and 8) gives the Spirit for 17 Guards. It reserves 33% of your life, about 12% less effective life."] },
    { t: "Spectre gem: level 17 and 20% quality", s: "Yours was level 15 with no quality", gain: 46,
      how: ["Bind the Vaal Guard that throws grenades.", "Level 18 needs character level 78 and 137 Intelligence, 19 needs level 84 and 147, 20 needs level 90. About +10% each.", "Corrupt spare gems only: +1 level is 1 in 8, and -1 level is just as likely."] },
    { t: "Idol of Thruldana in the sceptre", s: "Take 2 Intelligence passives first", gain: 12, slot: "Weapon 1",
      how: ["It replaces the Intelligence rune, so take the 2 Intelligence passives first."] },
    { t: "Heavy Projectiles II in a 5th socket", s: "Perfect Jeweller's Orb on the Spectre gem", gain: 15,
      how: ["Use a Perfect Jeweller's Orb on the Spectre gem, then add Heavy Projectiles II.", "The five supports: Feeding Frenzy II, Chaos Attunement, Fire Attunement, Muster, Heavy Projectiles II."] },
    { t: "Firestarter", s: "Paid with 4 refunded passives", gain: 7,
      how: ["Refund Hallowed and the small node before it, and the 2 Minion Attack and Cast Speed nodes at the end of their branch.", "The passives are marked in your Build Planner file."] },
    { t: "New ring", s: "21-29% minion cooldown recovery", gain: 27, slot: "Ring 2",
      how: ["Replaces Ghoul Twirl.", "Minions have 21-29% increased Cooldown Recovery Rate, minion damage, 60+ Life, Cold and Lightning Resistance."] },
    { t: "New belt", s: "+2 minion levels and 150 Life", gain: 20, slot: "Belt",
      how: ["Replaces Damnation Tether.", "+2 to Level of all Minion Skills (+1 is about +10%). 150 Life: less costs you a Vaal Guard. 30%+ Cold and Lightning Resistance."] },
    { t: "Solar Amulet", s: "+3 minion levels and 48+ Spirit", gain: 9, slot: "Amulet",
      how: ["Replaces Foe Braid.", "+3 to Level of all Minion Skills, 48+ Spirit, Life, 20%+ Lightning Resistance."] },
    { t: "New Rattling Sceptre", s: "+4 minion levels and 55%+ Spirit", gain: 19, slot: "Weapon 1",
      how: ["+4 to Level of all Minion Skills, 55%+ increased Spirit, Allies deal 100%+ increased Damage.", "Put an Idol of Thruldana in it too."] },
    { t: "Idol of Ralakesh in the helmet", s: "About 8 div, so take it late", gain: 5, slot: "Helmet",
      how: ["Replaces the life rune."] },
    { t: "Minion Sapphire", s: "Replaces Pandemonium Scar", gain: 3,
      how: ["Minion damage, minion critical damage, minion attack and cast speed."] },
    { t: "New body armour", s: "57+ Spirit, and 19% tankier", gain: 5, slot: "Body Armour",
      how: ["Replaces Damnation Suit.", "57+ Spirit, 450+ Energy Shield, Cold Resistance."] },
  ],
  // slot: [do it, short answer, details]. do it: "buy" one already corrupted, "spare" pieces only, or "no"
  corrupt: {
    "Weapon 1": ["buy", "Buy one already corrupted", "15-25% Spirit or 20-30% ally damage: +4 to 5% damage."],
    Helmet: ["buy", "Buy one already corrupted", "+1 Minion Skill level (+11% damage), or 20-30 Spirit (+4%)."],
    Amulet: ["buy", "Buy one already corrupted", "+1 to Level of all Skills: +11% damage."],
    Boots: ["spare", "Corrupt spare 28-30% pairs", "Not the ones you wear. Goal: above 30% (max 36%). 34% fits one more Vaal Guard."],
    "Body Armour": ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
    Gloves: ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
    Belt: ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
    "Ring 1": ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
    "Ring 2": ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
    "Weapon 2": ["no", "Don't corrupt", "No corruption there raises your minions' damage."],
  },
  keep: { "Weapon 2": "Keep Prism Guardian.", Gloves: "Keep Loath Fist.", "Ring 1": "Keep Rune Circle.", Boots: "Keep Bones of Ullr. Buy a 28%+ pair if cheap." },
};
// Trials (points 5 to 8 checked 27 Dec 2026: pathofexile2guide.com, minmaxdb.com and conquestcapped.com agree)
const TRIALS = [
  { t: "1st trial: points 1 and 2", s: "Act 2. Trial of the Sekhemas, with Balbala's Barya from Traitor's Passage." },
  { t: "2nd trial: points 3 and 4", s: "Act 3. Trial of Chaos, with the Ultimatum from the Chimeral Wetlands. Sekhemas with 2 floors works too." },
  { t: "3rd trial: points 5 and 6", s: "One of these two:", ways: ["Sekhemas: Djinn Barya of level 60 or higher, 3 floors.", "Chaos: Inscribed Ultimatum of level 65 or higher, 10 rounds."] },
  { t: "4th trial: points 7 and 8", s: "One of these two:", ways: ["Sekhemas: Djinn Barya of level 75 or higher, 4 floors. The last boss is Zarokh, the Temporal.", "Chaos: Inscribed Ultimatum of level 65 or higher, 10 rounds, then the Trialmaster. His door needs three fragments: Cowardly Fate, Deadly Fate and Victorious Fate."] },
];
const TRIAL_TIPS = [
  "The keys drop in maps of the same level or higher. You can also buy them on the trade site.",
  "The key shows its number of floors or rounds. Check it before you start.",
  "Sekhemas: Honour replaces your life and flasks don't refill it, so stay behind your Guards.",
  "Chaos: you pick 1 of 3 Tribulations before each round, and they stack for the rest of the run.",
];
const TRIAL_SRC = [["pathofexile2guide.com", "https://pathofexile2guide.com/ascendancy-points/"], ["minmaxdb.com", "https://www.minmaxdb.com/poe-2/3rd-4th-ascension/"], ["conquestcapped.com", "https://conquestcapped.com/guides/path-of-exile-2/ascendancy-points-guide/"]];
