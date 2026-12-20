"""Build the Infernal Army loot filters: our build rules on top of NeverSink's PoE2 filter (MIT).

Run: python3 -I build_filter.py [path to a NeverSink-Filter-for-PoE2 checkout]
Without a path it clones https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2 into /tmp.
Writes ../filters/Infernal-Army-Campaign.filter (NeverSink 1-REGULAR below our rules) and
../filters/Infernal-Army-Maps.filter (NeverSink 2-SEMI-STRICT below our rules).

Every base type and keyword we use is checked against NeverSink's own filter, so the game
cannot reject the file for an unknown name.
"""
import os, re, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "filters")

# ---------------------------------------------------------------- item data (PoE2 1.0, PoB 0.26 data)
SCEPTRE_WARRIORS = ["Rattling Sceptre"]  # the only droppable sceptre that grants Skeletal Warriors
ES_BASES = {  # best energy shield bases (int and str/int), required level 65+
    "Helmets": ["Skycrown Tiara", "Sorcerous Tiara", "Kamasan Tiara", "Ancestral Tiara",
                "Druidic Crown", "Saintly Crown", "Divine Crown", "Cryptic Crown"],
    "Body Armours": ["Vile Robe", "Arcane Raiment", "Flowing Raiment", "Enlightened Robe", "Sacramental Robe",
                     "Feathered Raiment", "Zenith Vestments", "Seastorm Mantle"],
    "Gloves": ["Grim Gloves", "Opulent Gloves", "Vaal Gloves", "Sirenscale Gloves",
               "Bound Cuffs", "Ancient Cuffs", "Gleaming Cuffs", "Adherent Cuffs"],
    "Boots": ["Bound Sandals", "Luxurious Slippers", "Sandsworn Sandals", "Sekhema Sandals",
              "Faithful Leggings", "Apostle Leggings", "Warlock Leggings", "Cryptic Leggings"],
    "Crest Shields": ["Intricate Crest Shield", "Sekheman Crest Shield", "Vaal Crest Shield", "Blacksteel Crest Shield"],
}
UNIQUE_BASES = ["Lattice Sandals"]   # Bones of Ullr. Prism Guardian: any unique Crest Shield (rule below)
UNIQUE_JEWELS = ["Diamond",          # Prism of Belief (and other Diamond uniques)
                 "Sapphire"]         # Voices
CHARMS = ["Thawing Charm", "Staunching Charm", "Grounding Charm"]

# Affix names (identified items: magic items always are). From PoB ModItem.lua / ModJewel.lua.
MOD_SCEPTRE_TOP = ["Despot's", "Overseer's", "Slavedriver's",               # +2/+3/+4 minion levels
                   "of the Despot", "of the Overseer", "of the Slavedriver",  # suffix version
                   "Duke's", "Prince's", "King's",                          # 51-65% increased Spirit
                   "Inspirational", "Empowering",                           # 90-119% ally damage
                   "Blasting", "Cremating"]                                 # top added fire for allies
MOD_SCEPTRE_GOOD = ["Taskmaster's", "of the Taskmaster", "Count's", "Marquess'", "Motivating", "Persuasive",
                    "Scorching", "Incinerating", "of Renown", "of Mastery"]
MOD_HELM_AMMY = ["of the Despot", "of the Overseer"]                         # +2 / +3 minion levels
MOD_SPIRIT = ["Marchioness'", "Countess'", "Duchess'", "Princess'", "Queen's"]  # +43..61 Spirit
MOD_JEWEL = ["Authoritative", "of Orchestration", "of Gripping"]             # minion dmg / speed / crit dmg

# ---------------------------------------------------------------- styles
STY = {
    "core": ["SetFontSize 45", "SetTextColor 0 0 0 255", "SetBorderColor 255 255 255 255",
             "SetBackgroundColor 255 112 40 255", "PlayAlertSound 6 300", "PlayEffect Orange",
             "MinimapIcon 0 Orange Star"],
    "top": ["SetFontSize 44", "SetTextColor 255 230 200 255", "SetBorderColor 255 112 40 255",
            "SetBackgroundColor 110 30 8 255", "PlayAlertSound 1 300", "PlayEffect Orange",
            "MinimapIcon 0 Orange Diamond"],
    "good": ["SetFontSize 40", "SetTextColor 255 200 150 255", "SetBorderColor 255 112 40 255",
             "SetBackgroundColor 55 18 6 230", "PlayEffect Orange Temp", "MinimapIcon 2 Orange Circle"],
    "base": ["SetFontSize 36", "SetBorderColor 255 112 40 200"],
}


def q(names):
    return " ".join('"%s"' % n for n in names)


def block(comment, conds, style, show=True):
    lines = ["%s # Infernal Army: %s" % ("Show" if show else "Hide", comment)]
    lines += ["\t" + c for c in conds]
    lines += ["\t" + s for s in STY[style]]
    return "\n".join(lines) + "\n"


def build_rules():
    all_es = [b for v in ES_BASES.values() for b in v]
    r = []
    r.append("#" + "=" * 110 + "\n# INFERNAL ARMY BUILD RULES (Witch Infernalist minions). Made for Mads, see the guide.\n"
             "# Orange = for this build. Bright orange star = build unique, orange diamond = top item, orange circle = worth a look.\n"
             "# Everything not matched here falls through to NeverSink's filter below.\n" + "#" + "=" * 110 + "\n")
    # 1. build uniques
    r.append(block("Bones of Ullr base", ["Rarity Unique", "Class == \"Boots\"", "BaseType == " + q(UNIQUE_BASES)], "core"))
    r.append(block("unique crest shield (Prism Guardian)", ["Rarity Unique", "Class == \"Crest Shields\""], "core"))
    r.append(block("Prism of Belief (Diamond) / Voices (Sapphire)", ["Rarity Unique", "Class == \"Jewels\"", "BaseType == " + q(UNIQUE_JEWELS)], "core"))
    # 2. identified magic/rare items with build mods
    r.append(block("sceptre with top minion mods", ["Identified True", "Rarity Magic Rare", "Class == \"Sceptres\"",
                                                    "HasExplicitMod >=1 " + q(MOD_SCEPTRE_TOP)], "top"))
    r.append(block("helmet/amulet with +2/+3 minion levels", ["Identified True", "Rarity Magic Rare", "Class == \"Helmets\" \"Amulets\"",
                                                             "HasExplicitMod >=1 " + q(MOD_HELM_AMMY)], "top"))
    r.append(block("body/amulet with high Spirit", ["Identified True", "Rarity Magic Rare", "Class == \"Body Armours\" \"Amulets\"",
                                                   "HasExplicitMod >=1 " + q(MOD_SPIRIT)], "top"))
    r.append(block("minion jewel", ["Identified True", "Rarity Magic Rare", "Class == \"Jewels\"", "BaseType == \"Sapphire\"",
                                   "HasExplicitMod >=2 " + q(MOD_JEWEL)], "top"))
    r.append(block("sceptre with good minion mods", ["Identified True", "Rarity Magic Rare", "Class == \"Sceptres\"",
                                                     "HasExplicitMod >=1 " + q(MOD_SCEPTRE_GOOD)], "good"))
    r.append(block("magic minion jewel", ["Identified True", "Rarity Magic", "Class == \"Jewels\"", "BaseType == \"Sapphire\"",
                                         "HasExplicitMod >=1 " + q(MOD_JEWEL)], "good"))
    # 3. unidentified rares worth checking
    r.append(block("endgame: rare Rattling Sceptre that can roll +4 minion levels", ["Rarity Rare", "Class == \"Sceptres\"",
                   "BaseType == " + q(SCEPTRE_WARRIORS), "ItemLevel >= 78"], "top"))
    r.append(block("endgame: rare amulet that can roll +3 minion levels", ["Rarity Rare", "Class == \"Amulets\"", "ItemLevel >= 75", "AreaLevel >= 65"], "top"))
    r.append(block("rare sceptre", ["Rarity Rare", "Class == \"Sceptres\""], "good"))
    r.append(block("rare amulet / ring / belt (campaign)", ["Rarity Rare", "Class == \"Amulets\" \"Rings\" \"Belts\"", "AreaLevel <= 64"], "good"))
    r.append(block("rare Sapphire jewel", ["Rarity Rare", "Class == \"Jewels\"", "BaseType == \"Sapphire\""], "good"))
    for cls, bases in ES_BASES.items():
        r.append(block("endgame: rare %s, best energy shield base" % cls.lower(),
                       ["Rarity Rare", "Class == \"%s\"" % cls, "BaseType == " + q(bases), "ItemLevel >= 75"], "good"))
    r.append(block("campaign: rare energy shield / armour+ES gear", ["Rarity Rare", "Class == \"Helmets\" \"Body Armours\" \"Gloves\" \"Boots\" \"Crest Shields\"",
                   "AreaLevel <= 64", "BaseEnergyShield > 0"], "good"))
    # 4. crafting bases: white/magic Rattling Sceptre and amulets at high item level
    r.append(block("crafting base: Rattling Sceptre ilvl 78+", ["Rarity Normal Magic", "Class == \"Sceptres\"",
                   "BaseType == " + q(SCEPTRE_WARRIORS), "ItemLevel >= 78", "Corrupted False"], "base"))
    r.append(block("campaign: any Rattling Sceptre (free Skeletal Warriors)", ["Rarity Normal Magic", "Class == \"Sceptres\"",
                   "BaseType == " + q(SCEPTRE_WARRIORS), "AreaLevel <= 64"], "base"))
    # 5. charms the build uses
    r.append(block("charms the build uses", ["Class == \"Charms\"", "BaseType == " + q(CHARMS), "Rarity Normal Magic", "AreaLevel <= 70"], "base"))
    return "\n".join(r) + "\n"


def validate(rules, ns_text):
    known_kw = set(re.findall(r"^\s*#?\s*([A-Z][A-Za-z]+)\b", ns_text, re.M))
    for line in rules.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        kw = s.split()[0]
        assert kw in known_kw, "unknown keyword %r" % kw
        if kw in ("BaseType", "Class"):
            for name in re.findall(r'"([^"]+)"', s):
                assert '"%s"' % name in ns_text, "name not in NeverSink's filter: %r" % name
        if kw == "MinimapIcon":
            assert s.split()[2] in {"Red", "Green", "Blue", "Brown", "White", "Yellow", "Cyan", "Grey", "Orange", "Pink", "Purple"}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/neversink-poe2"
    if not os.path.isdir(src):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2", src], check=True)
    ver = subprocess.run(["git", "-C", src, "log", "-1", "--format=%cd %h", "--date=short"], capture_output=True, text=True).stdout.strip()
    rules = build_rules()
    os.makedirs(OUT, exist_ok=True)
    for out, ns in (("Infernal-Army-Campaign.filter", "NeverSink's filter 2 - 1-REGULAR.filter"),
                    ("Infernal-Army-Maps.filter", "NeverSink's filter 2 - 2-SEMI-STRICT.filter")):
        ns_text = open(os.path.join(src, ns), encoding="utf-8-sig").read()
        validate(rules, ns_text)
        nver = re.search(r"# VERSION:\s*(\S+)", ns_text).group(1)
        head = ("#" + "=" * 110 + "\n"
                "# Infernal Army loot filter for Path of Exile 2 (%s)\n"
                "# Build rules: PoE2 Builder project (https://kongjarl.github.io/PoE2-Builder/infernal-army/loot/)\n"
                "# Base filter: %s, NeverSink's Filter 2 v%s (%s), MIT License, Copyright (c) 2026 NeverSink.\n"
                "# Install: put this file in %%userprofile%%/Documents/My Games/Path of Exile 2/, then in game:\n"
                "#          Escape > Options > UI > scroll down to Item Filter and pick it from the list.\n"
                "# Built %s\n" % (out[:-7], ns.split(" - ")[1][:-7], nver, ver, datetime.date.today().isoformat())
                + "#" + "=" * 110 + "\n\n")
        with open(os.path.join(OUT, out), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(head + rules + "\n" + ns_text)
        print(out, sum(1 for l in rules.splitlines() if l.startswith("Show")), "build rules + NeverSink", nver)


if __name__ == "__main__":
    main()
