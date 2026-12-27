"""Check the loot filters by dropping example items through them, the way the game reads a filter
(first matching block wins, a block with Continue only adds style).
Run: python3 -I test_filter.py            the cases below
     python3 -I test_filter.py --compare  also counts how many rare base types each filter shows
"""
import os, re, sys

FILTERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "filters")
STYLE = {"SetFontSize", "SetTextColor", "SetBorderColor", "SetBackgroundColor", "PlayAlertSound", "PlayEffect", "MinimapIcon",
         "DisableDropSound", "EnableDropSound", "CustomAlertSound", "CustomAlertSoundOptional", "PlayAlertSoundPositional"}
OPS = {"=": lambda a, b: a == b, "==": lambda a, b: a == b, ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
       ">": lambda a, b: a > b, "<": lambda a, b: a < b}
RARITY = ["Normal", "Magic", "Rare", "Unique"]
DEFAULTS = {"Identified": False, "Corrupted": False, "Mirrored": False, "Quality": 0, "Sockets": 0, "StackSize": 1, "ItemLevel": 80,
            "AreaLevel": 80, "UnidentifiedItemTier": 1, "Mods": [], "Rarity": "Normal", "Class": "", "BaseType": "", "Width": 2, "Height": 2}


def parse(text):
    blocks, cur = [], None
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = re.match(r"(Show|Hide)\b(.*)", s)
        if m:
            cur = {"show": m.group(1) == "Show", "name": m.group(2).strip(" #"), "conds": [], "cont": False}
            blocks.append(cur)
        elif s == "Continue":
            cur["cont"] = True
        elif s.split()[0] not in STYLE:
            key, rest = (s.split(None, 1) + [""])[:2]
            op = re.match(r"(==|>=|<=|=|>|<)(\d*)\s*", rest)
            cur["conds"].append((key, op.group(1) if op else None, op.group(2) if op else "", [
                a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', rest[op.end():] if op else rest)]))
    return blocks


def matches(cond, it):
    key, op, n, vals = cond
    if key == "HasExplicitMod":
        exact = [m for m in it["Mods"] if any(v in m if len(v) == 1 else v == m for v in vals)]
        return OPS[op or ">="](len(exact), int(n or 1))
    have = it.get(key)
    if key == "Rarity":
        return have in vals if len(vals) > 1 or not op or op in ("=", "==") else OPS[op](RARITY.index(have), RARITY.index(vals[0]))
    if key in ("Class", "BaseType"):
        return have in vals if op == "==" else any(v.lower() in have.lower() for v in vals)
    if vals and vals[0] in ("True", "False"):
        return bool(have) == (vals[0] == "True")
    return have is not None and OPS[op or "="](have, float(vals[0]))


def drop(blocks, **item):
    it = dict(DEFAULTS, **item)
    for b in blocks:
        if all(matches(c, it) for c in b["conds"]) and not b["cont"]:
            return b["show"], b["name"]
    return True, "(no rule)"


def load(name):
    return parse(open(os.path.join(FILTERS, "Infernal-Army-%s.filter" % name), encoding="utf-8").read())


R = lambda cls, base, **k: dict(Class=cls, BaseType=base, Rarity="Rare", **k)
C = lambda base, **k: dict(Class="Stackable Currency", BaseType=base, **k)
OURS = "Infernal Army"
CASES = [  # (what, item, shown?, by one of our rules?)
    ("Rattling Sceptre ilvl 78", R("Sceptres", "Rattling Sceptre", ItemLevel=78), True, True),
    ("Rattling Sceptre ilvl 77", R("Sceptres", "Rattling Sceptre", ItemLevel=77), False, False),
    ("amulet ilvl 75", R("Amulets", "Crimson Amulet", ItemLevel=75), True, True),
    ("Vile Robe ilvl 78", R("Body Armours", "Vile Robe", ItemLevel=78), True, True),
    ("Vile Robe ilvl 77", R("Body Armours", "Vile Robe", ItemLevel=77), False, False),
    ("tiara ilvl 75", R("Helmets", "Kamasan Tiara", ItemLevel=75), True, True),
    ("gloves tier 1", R("Gloves", "Vaal Gloves", ItemLevel=80), False, False),
    ("gloves tier 3", R("Gloves", "Vaal Gloves", UnidentifiedItemTier=3), True, True),
    ("Ruby Ring tier 1", R("Rings", "Ruby Ring", ItemLevel=80), False, False),
    ("Ruby Ring tier 4", R("Rings", "Ruby Ring", UnidentifiedItemTier=4), True, True),
    ("rare energy shield boots", R("Boots", "Luxurious Slippers"), False, False),
    ("rare crest shield", R("Crest Shields", "Sekheman Crest Shield"), False, False),
    ("rare armour body", R("Body Armours", "Conqueror Plate"), False, False),
    ("rare two hand mace", R("Two Hand Maces", "Anvil Maul"), False, False),
    ("top base ilvl 82, worth selling", R("Bows", "Warmonger Bow", ItemLevel=82), True, False),
    ("rare Sapphire", R("Jewels", "Sapphire"), True, True),
    ("rare Ruby jewel, worth selling", R("Jewels", "Ruby"), True, False),
    ("magic Sapphire, one minion mod", dict(Class="Jewels", BaseType="Sapphire", Rarity="Magic", Identified=True, Mods=["Authoritative"]), False, True),
    ("magic Sapphire, two minion mods", dict(Class="Jewels", BaseType="Sapphire", Rarity="Magic", Identified=True, Mods=["Authoritative", "of Gripping"]), True, True),
    ("magic sceptre +4 levels", dict(Class="Sceptres", BaseType="Rattling Sceptre", Rarity="Magic", Identified=True, Mods=["Slavedriver's"]), True, True),
    ("Bones of Ullr", dict(Class="Boots", BaseType="Lattice Sandals", Rarity="Unique"), True, True),
    ("Prism Guardian", dict(Class="Crest Shields", BaseType="Intricate Crest Shield", Rarity="Unique"), True, False),
    ("Voices", dict(Class="Jewels", BaseType="Sapphire", Rarity="Unique"), True, True),
    ("low unique", dict(Class="Wands", BaseType="Bone Wand", Rarity="Unique"), True, False),
    ("Divine Orb", C("Divine Orb"), True, False), ("Exalted Orb", C("Exalted Orb"), True, False), ("Chaos Orb", C("Chaos Orb"), True, False),
    ("Regal Orb", C("Regal Orb"), True, False), ("Orb of Alchemy", C("Orb of Alchemy"), True, False), ("Vaal Orb", C("Vaal Orb"), True, False),
    ("Scroll of Wisdom", C("Scroll of Wisdom"), False, False), ("Orb of Transmutation", C("Orb of Transmutation"), False, False),
    ("Essence", C("Greater Essence of Command"), True, False), ("Omen", dict(Class="Omen", BaseType="Omen of the Sovereign"), True, False),
    ("small gold", dict(Class="Gold", BaseType="Gold", StackSize=120), False, False), ("gold pile", dict(Class="Gold", BaseType="Gold", StackSize=900), True, False),
    ("Waystone T13", dict(Class="Waystones", BaseType="Waystone (Tier 13)", WaystoneTier=13), True, False),
    ("Waystone T4 in a tier 11 map", dict(Class="Waystones", BaseType="Waystone (Tier 4)", WaystoneTier=4, AreaLevel=75), False, True),
    ("Waystone T4 in a low map", dict(Class="Waystones", BaseType="Waystone (Tier 4)", WaystoneTier=4, AreaLevel=68), True, False),
    ("Djinn Barya", dict(Class="Trial Coins", BaseType="Djinn Barya", ItemLevel=78), True, False),
    ("white helmet", dict(Class="Helmets", BaseType="Archon Crown", Rarity="Normal"), False, False),
    ("unknown new item", C("Brand New Orb"), True, False),
]


def main():
    strict = load("Strict")
    bad = 0
    for what, item, shown, ours in CASES:
        s, rule = drop(strict, **item)
        ok = s == shown and (OURS in rule) == ours
        bad += not ok
        print("%s %-34s %s  %s" % ("ok  " if ok else "FAIL", what, "show" if s else "hide", rule[:90]))
    if "--compare" in sys.argv:
        text = open(os.path.join(FILTERS, "Infernal-Army-Maps.filter"), encoding="utf-8").read()
        bases = {}  # class -> bases, from the tier lists plus the class each base has in our own rules
        for b in parse(text):
            for k, op, _, v in b["conds"]:
                if k == "BaseType" and "$type->rr" in b["name"]:
                    bases.update(dict.fromkeys(v))
        for lvl in (70, 78, 80, 82):
            n = {f: sum(drop(load_[f], **R(cls_of(b), b, ItemLevel=lvl, AreaLevel=lvl))[0] for b in bases) for f in load_}
            print("item level %d: of %d rare base types" % (lvl, len(bases)), n)
    print("%d cases, %d failed" % (len(CASES), bad))
    return bad


def cls_of(base):
    for word, cls in (("Ring", "Rings"), ("Amulet", "Amulets"), ("Belt", "Belts"), ("Sceptre", "Sceptres"), ("Tiara", "Helmets"), ("Crown", "Helmets"),
                      ("Robe", "Body Armours"), ("Raiment", "Body Armours"), ("Gloves", "Gloves"), ("Cuffs", "Gloves"), ("Crest Shield", "Crest Shields"),
                      ("Sandals", "Boots"), ("Slippers", "Boots"), ("Leggings", "Boots")):
        if base.endswith(word):
            return cls
    return "Two Hand Maces"  # any class our rules and the hide layers treat as "not for this build"


if __name__ == "__main__":
    load_ = {f: load(f) for f in ("Maps", "Strict")}
    sys.exit(1 if main() else 0)
