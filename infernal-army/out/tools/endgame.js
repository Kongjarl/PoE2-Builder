// PoE2 1.0 endgame steps for the tools page. Hand-written from community guides of the 1.0 launch
// (checked 2026-12-20): outputlag.com 1.0 endgame guide, games.gg endgame guide (updated 2026-12-18),
// allthings.how atlas guide, opiest.com atlas guide, poe2way 1.0.0 patch notes, poe2db.tw.
// Where sources disagree, the step says so (warn).
const ENDGAME = {
  steps: [
    { t: "Finish Act 6", s: "Kill The Beast at the end of Act 6. The quest Legacy of the Precursors starts." },
    { t: "Ziggurat Refuge: talk to Doryani", s: "Take the Book of Specialisation (2 weapon set points, right-click it) and his free Waystone." },
    { t: "First map, then the nearest Precursor Tower", s: "Put the Waystone in the Map Device and clear the map. Then clear the closest Precursor Tower map and activate its Precursor Beacon. The first tower reveals the Precursor Fortress." },
    { t: "Ancient Gateway", s: "Pull the four levers and activate the beacon. This opens the Western and Eastern sides of the Fortress (either order)." },
    { t: "Western Gateway and Western Enigma Chamber", s: "Kill the Precursor Separator, then Count Geonor in the Enigma Chamber. He drops the Ancient Crisis Fragment." },
    { t: "Eastern Gateway and Eastern Enigma Chamber", s: "Kill the Precursor Refiner, then Doryani in the Enigma Chamber. He drops the Weathered Crisis Fragment. One guide says to use a Tier 11+ Waystone here." },
    { t: "Arbiter of Ash", s: "Place both Crisis Fragments in the doors of The Burning Monolith. Every Arbiter kill gives 3 Atlas passive points (fixed in hotfix 1.0.0b).", warn: "poe2db still lists three fragments from the Iron, Copper and Stone Citadels (Count Geonor, Jamanra, Doryani). The 1.0 guides say two from the Fortress. Follow the quest log." },
    { t: "Reach Tier 15 Waystones", s: "Upgrade from Powerful Map Bosses, combine three of a tier at the Forgemaster's Bench, or Vaal Orb a Tier 15 for a random Tier 16." },
    { t: "The Patriarch Halls and The Matriarch Halls (Tier 15+)", s: "Phyx drops the Origin Spark, Phya drops the Origin Cradle. Both maps fail for good if you die, so cap resistances and bring a plain Waystone." },
    { t: "Arbiter of Divinity", s: "Combine the Spark and Cradle into an Origin Core in the Precursor Reactor, then climb the Origin Tower. The quest version is weaker than later kills." },
    { t: "Fill the core Atlas tree (75 points)", s: "Points come from Fortress maps with an Atlas icon, quest objectives (Crystalline Core of Knowledge = 5 points), 3 per Arbiter kill and 1 per Ancient Modifier area. Plain maps give none in 1.0." },
    { t: "Pick one league mechanic and its tree", s: "Touch each mechanic once to start its quest and tree. Abyss, Expedition and Ritual are the easier starts. Breach and Delirium are harder." },
    { t: "Pick an Atlas Master", s: "Hilda (Powerful bosses, so more Waystones) is the usual first pick. Only one Master is active, switching is free." },
    { t: "Conquerors: stronghold and commanders", s: "Build the stronghold with Varric, pick a faction and recruit commanders who run maps for you. 1.0.0c halved the Gold cost of troops in the endgame." },
  ],
  tiers: [["1 to 5", "65 to 69", "Transmute and Augment"], ["6 to 10", "70 to 74", "Alchemy"], ["11 to 14", "75 to 78", "Alchemy, Exalted Orbs from about 14"], ["15", "79", "Alchemy and Exalted Orbs. Needed for the Halls"], ["16", "80", "Only from a Vaal Orb on a Tier 15"]],
  sustain: [
    "The map's final Powerful Map Boss can drop a Waystone one tier higher. Skip the boss and you get no Waystone back.",
    "The last Rare Monster killed can drop one of the same tier. Cartographer's Strongboxes drop them too.",
    "Combine three Waystones of one tier into one of the next at the Forgemaster's Bench (up to Tier 15).",
    "Doryani sells Waystones about one tier below your best cleared map.",
    "Each Waystone mod adds loot but costs a portal. Six mods leaves one life, so run few mods until resistances are capped.",
  ],
  atlas: [
    ["1 to 30 points", "Waystone drop chance, tier progression and Map Boss Waystone nodes."],
    ["31 to 55 points", "Item Rarity, Rare Monster density, and your Atlas Master's row."],
    ["56 to 75 points", "Harder optional nodes, the six fail-on-death maps once your defences are capped, and a full Arbiter of Divinity."],
  ],
  pinnacles: [
    ["Arbiter of Ash", "The Burning Monolith", "Ancient + Weathered Crisis Fragment (Fortress)"],
    ["Arbiter of Divinity", "Origin Tower", "Origin Core (Origin Spark + Origin Cradle)"],
    ["Xesht, We That Are One (Breach)", "Monastery of the Keepers", "Breachstone"],
    ["The King in the Mists (Ritual)", "Crux of Nothingness, level 80", "An Audience with the King (Ritual reward)"],
    ["Simulacrum (Delirium)", "Any map at 100% Deliriousness", "Simulacrum"],
    ["Vessel of Kulemak (Abyss)", "Well of Souls", "Kulemak's Invitation"],
    ["Olroth, Origin of the Fall (Expedition)", "Sources differ: Fallen Star via Makoru, or Ruins of Kingsmarch", "The Triskelion Reforged"],
    ["Atziri (Temple)", "The Temple", "Build out the Vaal Temple"],
    ["Sevira (Conquerors)", "Sanguar Sanctuary, level 80", "Her First, Second and Third Signets"],
  ],
  failmaps: ["The Jade Isles (Manoki)", "Sacred Reservoir (Zahmir)", "Derelict Mansion (Varloch and Avelyne)", "Sealed Vault (Ytzara and Maztli)", "The Patriarch Halls (Phyx)", "The Matriarch Halls (Phya)"],
  build: [
    "Stage 05 (level 90, early mapping) gear is enough for Tier 1 to 10. Move to stage 06 before Tier 11+ and the Arbiters.",
    "Fire, cold and lightning resistance at 75% before Tier 11. Chaos as high as you can before the fail-on-death maps.",
    "Check every Waystone against Map mods above. Enemy fire resistance and less curse effect cost the most damage.",
  ],
  sources: [
    ["outputlag.com 1.0 endgame guide", "https://outputlag.com/guides/path-of-exile-2-1-0-endgame-atlas-guide-waystones/"],
    ["games.gg endgame guide", "https://games.gg/path-of-exile-2/guides/path-of-exile-2-endgame-guide/"],
    ["allthings.how atlas guide", "https://allthings.how/path-of-exile-2-atlas-endgame-guide/"],
    ["opiest.com atlas and waystone guide", "https://opiest.com/guides/poe-2-endgame-atlas-waystone-guide/"],
    ["poe2db: The Burning Monolith", "https://poe2db.tw/us/The_Burning_Monolith"],
  ],
};
