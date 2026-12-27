"""Make My-Character.build: Mads's own character for the game's Build Planner, with the next upgrades in order.

Run: python3 infernal-army/planner/src/build_mine.py PREPARED_XML [--check DIR]
PREPARED_XML comes from infernal-army/loot/src/prepare_mine.py (kept in the project files, not in the repo).
DIR: see build_planner.py. The passives and gems come from the XML and the guide's tree. The upgrade notes below are
written by hand from Path of Building runs (0.28.1, 27 Dec 2026, level 75): redo them when a new code shows new gear.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_planner as bp

OUT = os.path.join(bp.HERE, "..", "My-Character.build")
LEVEL = 75
SPECTRE = "Spectre: Vaal Guard"

# New passives: (level of the first one, or None for all at LEVEL, ids in order, note). One point per level after LEVEL.
REFUND = ["minion_offence48", "minion_offence46", "stun_threshold_from_energy_shield12", "stun_threshold_from_energy_shield8"]
REFUND_LAST = "minion_defence9"  # Gravedigger, pays for the last point of the guide's tree
PLAN = [
    (None, ["intelligence39", "intelligence40"], "<gold>{Step 3: 2 points you should have free}\nChoose <b>{Intelligence}. Pays for Idol of Thruldana in the sceptre"),
    (None, ["ignite11", "ignite9", "ignite7_", "ignite10"], "<gold>{Step 5: Firestarter, +7% damage}\nPay with 4 refunds: <red>{Hallowed} and the small node before it, and the 2 <red>{Minion Attack and Cast Speed} at the end of their branch"),
    (76, ["sentinels10"], "+4% damage for 1 point"),
    (77, ["intelligence33_", "minion_offence1", "minion_offence13", "minion_offence4"], "To Deadly Swarm: +7% damage with the 2 before it"),
    (81, ["minion_offence30_", "minion_offence33_"], "Grip of Evil: +3% damage"),
    (83, ["sentinels3", "sentinels11"], "Holy Protector: +2% damage and tankier minions"),
    (85, ["attributes62", "minion_reservation11", "minion_reservation12", "minion_reservation13_", "minion_reservation15_"], "Minion damage and life: +4% damage for all 5"),
    (90, ["jewel_slot2009"], bp.JEWEL),
    (91, ["attributes63", "stun_threshold_from_energy_shield17", "stun_threshold_from_energy_shield15", "stun_threshold_from_energy_shield22"], "Eldritch Will: more life and energy shield"),
    (95, ["energy_shield_recovery32_", "energy_shield_recovery33", "energy_shield_recovery18"], "Dependable Ward: energy shield recharges sooner, +8% chaos resistance"),
]
LAST_LEVEL = 96  # refunding Gravedigger gives one point, so the last two are both taken here
INT_NODES = {"intelligence39", "intelligence40", "intelligence33_", "attributes63"}

TAKEN_ASC = 2  # pairs of bp.ASCENDANCY the character has
ASC_NOTE = {2: "<gold>{Step 1: 3rd trial (points 5 and 6)}\nNo extra Guards yet, but it opens the way to Beidat's Will",
            3: "<gold>{Step 1: 4th trial (points 7 and 8)}\n+30% damage: Spirit for 17 Vaal Guards instead of 13.\n<red>{Reserves 33% of your life}, about 12% less effective life"}

# Changes to the character's own gems: name -> (note, supports or None for the ones in the XML)
GEMS = {
    SPECTRE: ("<gold>{Step 2: level 17 and 20% quality, +46% damage}\nBind the <b>{Vaal Guard} that throws grenades.\n"
              "<gold>{Step 4: Perfect Jeweller's Orb, then Heavy Projectiles II}, +15% damage\n"
              "Level 18 at character level 78 (137 Intelligence), 19 at 84 (147), 20 at 90. About +10% each.\n"
              "<red>{Corrupt spares only}: +1 level is 1 in 8, -1 level just as likely",
              ["Feeding Frenzy II", "Chaos Attunement", "Fire Attunement", "Muster", "Heavy Projectiles II"]),
    "Raging Spirits": ("From Flame Wall. Swap Last Gasp for <b>{Feeding Frenzy II}",
                       ["Prolonged Duration II", "Fire Attunement", "Feeding Frenzy II", "Muster"]),
    "Elemental Weakness": ("Socket it in <b>{Demon Magus} instead of Comet, with Heightened Curse if there is room. "
                           "Then the curse needs no button. +17% damage while it is on", ["Heightened Curse"]),
    "Flame Wall": ("Your only button", None),
    "Skeletal Cleric": ("Healer", None),
    "Skeletal Warrior": ("Free, from the sceptre", None),
    "Summon Infernal Hound": ("Free tank", None),
}
IN_MAGUS = ["Frost Bomb", "Living Bomb", "Firestorm"]

# Gear: slot -> (unique name or None, note). Gains are cumulative, in step order.
KEEP = "<green>{Keep}. "
GEAR = {
    "Weapon 1": (None, "<gold>{Step 3: Idol of Thruldana}, +12% damage\nReplaces the Intelligence rune. Take the 2 Intelligence passives first\n"
                       "<gold>{Step 9: new Rattling Sceptre}, +19% damage\n+4 to Level of all Minion Skills\n55%+ increased Spirit\nAllies deal 100%+ increased Damage\nPut an Idol of Thruldana in it too\n"
                       "<red>{Corrupted, worth buying}: 15-25% Spirit or 20-30% ally damage, +4 to 5%"),
    "Ring 2": (None, "<gold>{Step 6: replace Ghoul Twirl}, +27% damage\nMinions have 21-29% increased Cooldown Recovery Rate\nMinion damage\n60+ Life\nCold and Lightning Resistance\n"
                     "<grey>{Don't corrupt}"),
    "Ring 1": (None, KEEP + "Rune Circle\n<grey>{Don't corrupt}"),
    "Belt": (None, "<gold>{Step 7: replace Damnation Tether}, +20% damage\n+2 to Level of all Minion Skills (+1 is about +10%)\n150 Life: less costs you a Vaal Guard\n30%+ Cold and Lightning Resistance\n"
                   "<grey>{Don't corrupt}"),
    "Amulet": (None, "<gold>{Step 8: replace Foe Braid}, +9% damage\nSolar Amulet\n+3 to Level of all Minion Skills\n48+ Spirit\nLife\n20%+ Lightning Resistance\n"
                     "<red>{Corrupted, worth buying}: +1 to Level of all Skills, +11%"),
    "Helmet": (None, "<gold>{Step 10: Idol of Ralakesh}, +5% damage\nReplaces the life rune. About 8 div, so take it late\n"
                     "<red>{Corrupted, worth buying}: +1 Minion Skill level (+11%), or 20-30 Spirit (+4%)"),
    "Body Armour": (None, "<gold>{Step 12: replace Damnation Suit}, +5% damage and 19% tankier\n57+ Spirit\n450+ Energy Shield\nCold Resistance\n<grey>{Don't corrupt}"),
    "Boots": ("Bones of Ullr", KEEP + "Buy a 28%+ pair if cheap\n<red>{Corrupt spare 28-30% pairs}, not the ones you wear. Goal: above 30% (max 36%). 34% fits one more Vaal Guard"),
    "Weapon 2": ("Prism Guardian", KEEP + "Prism Guardian\n<grey>{Don't corrupt}"),
    "Gloves": (None, KEEP + "Loath Fist\n<grey>{Don't corrupt}"),
}
JEWEL_NOTE = "<gold>{Step 11: replace Pandemonium Scar}, +3% damage\nSapphire\nMinion damage\nMinion critical damage\nMinion attack and cast speed"
JEWEL_SOCKET = "28544"


def passives(xml, ids_by_hash):
    t, ids, attr = bp.load(bp.IA, "tree.json"), bp.load(bp.OVERLAY, "passive_ids.json"), bp.load(bp.HERE, "attributes.json")
    near = {}
    for a, b in zip(t["l"][::2], t["l"][1::2]):
        near.setdefault(ids[a], set()).add(ids[b])
        near.setdefault(ids[b], set()).add(ids[a])
    name = dict(zip(ids, t["name"]))
    guide = {ids[i] for i in t["s"]["6"]}
    hashes = re.search(r'<Spec [^>]*nodes="([\d,]+)"', xml)[1].split(",")
    # passive_hashes.json has the main tree only: quest rewards, the class start and the ascendancy are not points on it
    own = [ids_by_hash[h] for h in hashes if h in ids_by_hash and ids_by_hash[h] != "witch595"]
    assert set(REFUND + [REFUND_LAST]) <= set(own)
    keep = [i for i in own if i not in REFUND]
    out = [{"id": i, "level_interval": [1, 100]} for i in keep]
    for r in out:
        if r["id"] == REFUND_LAST:
            r["level_interval"] = [1, LAST_LEVEL - 1]
            r["additional_text"] = "<red>{Refund this at level %d}" % LAST_LEVEL
        if r["id"] == ids_by_hash[JEWEL_SOCKET]:
            r["additional_text"] = JEWEL_NOTE
    have = set(keep)
    for first, new, note in PLAN:
        for n, i in enumerate(new):
            assert i not in have and near[i] & have, i
            have.add(i)
            lvl = min(first + n, LAST_LEVEL) if first else LEVEL
            text = note
            if name[i] == "Attribute" and "Choose" not in note:
                text = "Choose <b>{%s}\n" % ("Intelligence" if i in INT_NODES else attr[i]) + note
            out.append({"id": i, "level_interval": [lvl, 100], "additional_text": text})
    assert have - {REFUND_LAST} == guide, (have ^ guide)
    for n, (small, big, _, _) in enumerate(bp.ASCENDANCY):
        for i in (small, big):
            row = {"id": i, "level_interval": [1 if n < TAKEN_ASC else LEVEL, 100]}
            if n in ASC_NOTE:
                row["additional_text"] = ASC_NOTE[n]
            out.append(row)
    return out


def skills(xml):
    gem, own = bp.load(bp.HERE, "gem_ids.json"), {}
    for g in re.findall(r"<Skill [^>]*>(.*?)</Skill>", xml, re.S):
        names = re.findall(r'<Gem [^>]*nameSpec="([^"]+)"', g)
        if names and names[0] in GEMS:
            own[names[0]] = names[1:]
    assert set(own) == set(GEMS), set(GEMS) ^ set(own)
    rows = [(n, note, own[n] if sup is None else sup) for n, (note, sup) in GEMS.items()]
    rows += [(n, "In <b>{Demon Magus}", []) for n in IN_MAGUS]
    out = []
    for n, note, sup in rows:
        row = {"id": gem[n], "level_interval": [1, 100], "additional_text": note}
        if sup:
            row["support_skills"] = [gem[s] for s in sup]
        out.append(row)
    return out


def gear():
    out = []
    for slot, (unique, note) in GEAR.items():
        row = {"inventory_id": bp.SLOTS[slot][0], "slot_x": bp.SLOTS[slot][1], "slot_y": 0, "level_interval": [1, 100]}
        if unique:
            row["unique_name"] = unique
        row["additional_text"] = note
        out.append(row)
    return out


def main():
    xml = open(sys.argv[1], encoding="utf-8").read()
    ids_by_hash = bp.load(bp.HERE, "passive_hashes.json")
    b = {"name": "Infernal Army - my character", "author": "Infernal Army guide",
         "link": "https://kongjarl.github.io/PoE2-Builder/infernal-army/out/",
         "description": "Level 75 character of 27 December. Next upgrades in order (step 1 to 12) and what to aim for in corruption.",
         "ascendancy": "Witch1", "passives": passives(xml, ids_by_hash), "skills": skills(xml), "inventory_slots": gear()}
    for r in b["passives"] + b["skills"] + b["inventory_slots"]:
        s = r.get("additional_text", "")
        assert 1 <= r["level_interval"][0] <= r["level_interval"][1] <= 100, r
        assert s.count("{") == s.count("}") == len(re.findall(r"<\w+>\{", s)), r
    seen = [p["id"] for p in b["passives"]]
    assert len(seen) == len(set(seen))
    for lvl in range(LEVEL, 101):  # never more points than the level gives (level - 1, and 24 from quests)
        n = sum(1 for p in b["passives"] if p["level_interval"][0] <= lvl <= p["level_interval"][1] and not p["id"].startswith("Ascendancy"))
        assert n <= lvl - 1 + 24, (lvl, n)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(b, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(len(b["passives"]), "passives,", len(b["skills"]), "gems,", len(b["inventory_slots"]), "gear notes")
    if "--check" in sys.argv:
        bp.check(b, sys.argv[sys.argv.index("--check") + 1])


if __name__ == "__main__":
    main()
