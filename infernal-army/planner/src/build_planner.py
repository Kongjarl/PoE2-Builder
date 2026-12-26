"""Make Infernal-Army.build, the guide as a file for the game's own Build Planner.

Run: python3 infernal-army/planner/src/build_planner.py              (after any change to stages.js or tree.json)
     python3 infernal-army/planner/src/build_planner.py --check DIR  (also checks every id against RePoE's data)
DIR holds base_items.min.json, uniques.min.json and Default.min.json (the passive tree) from
https://repoe-fork.github.io/poe2/ . The format: https://www.pathofexile.com/developer/docs/game
The game goes by character level, so each stage of the guide gets a range of levels.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
IA = os.path.join(HERE, "..", "..")
OVERLAY = os.path.join(IA, "overlay", "src")
OUT = os.path.join(HERE, "..", "Infernal-Army.build")

# Stages 1 to 6. The premium stage has the same level as stage 6, so the game could not tell them apart.
# Passives: the level where the points of the stage before are used up (level - 1 + quest points).
PASSIVES_FROM = [1, 6, 21, 41, 57, 92]
GEAR_FROM = [1, 10, 22, 42, 65, 92]

# In the order to take them; the level each pair is shown from
ASCENDANCY = [("AscendancyWitch1Small10", "AscendancyWitch1Notable10", "Loyal Hellhound", 20),
              ("AscendancyWitch1Small7", "AscendancyWitch1Notable7", "Vassal of K'Tash", 20),
              ("AscendancyWitch1Small4", "AscendancyWitch1Notable4", "Altered Flesh", 57),
              ("AscendancyWitch1Small3", "AscendancyWitch1Notable3", "Beidat's Will", 57)]

# Gems the guide takes later than the rest of their stage
NOT_BEFORE = {"Firestorm": 41, "Skeletal Cleric": 52}

SLOTS = {"Weapon 1": ("Weapon1", 0), "Weapon 2": ("Offhand1", 0), "Helmet": ("Helm1", 0), "Body Armour": ("BodyArmour1", 0),
         "Gloves": ("Gloves1", 0), "Boots": ("Boots1", 0), "Amulet": ("Amulet1", 0), "Belt": ("Belt1", 0),
         "Ring 1": ("Ring1", 0), "Ring 2": ("Ring2", 0), "Flask 1": ("Flask1", 0), "Flask 2": ("Flask1", 1),
         "Charm 1": ("Charm1", 0), "Charm 2": ("Charm1", 1), "Charm 3": ("Charm1", 2)}
JEWEL = "<gold>{Jewel}\nMinion damage\nMinion attack and cast speed\nEnergy shield %"


def load(*p):
    return json.load(open(os.path.join(*p), encoding="utf-8"))


def spans(start):
    return [[a, b - 1] for a, b in zip(start, start[1:] + [101])]


def path_order(new, have, near):
    """The new passives in an order that can be taken: each touches one before it, one branch at a time."""
    out, seen, left = [], set(have), set(new)
    while left:
        edge = [i for i in left if near[i] & seen] or ([min(left)] if not seen else [])
        assert edge, f"not connected to the rest: {left}"
        stack = [min(edge)]
        while stack:
            i = stack.pop()
            if i in left:
                left.remove(i)
                seen.add(i)
                out.append(i)
                stack += sorted(near[i] & left)
    return out


def passives():
    t, ids, attr = load(IA, "tree.json"), load(OVERLAY, "passive_ids.json"), load(HERE, "attributes.json")
    near = {i: set() for i in range(len(t["n"]))}
    for a, b in zip(t["l"][::2], t["l"][1::2]):
        near[a].add(b)
        near[b].add(a)
    stages = [set(t["s"][str(k + 1)]) for k in range(len(PASSIVES_FROM))]
    out, have = [], set()
    for k, stage in enumerate(stages):
        # the first passive is one of the two next to the Witch's start, which is not a passive itself
        for i in path_order(stage - have, have, near):
            end = next((n for n in range(k + 1, len(stages)) if i not in stages[n]), None)
            assert end is None or not any(i in s for s in stages[end:]), "dropped and taken again"
            row = {"id": ids[i], "level_interval": [PASSIVES_FROM[k], PASSIVES_FROM[end] - 1 if end else 100]}
            text = []
            if t["name"][i] == "Attribute":
                text.append("Choose <b>{%s}" % attr[ids[i]])
            if t["n"][i][2] == 3:
                text.append(JEWEL)
            if end:
                text.append("<red>{Refund this at about level %d}" % PASSIVES_FROM[end])
            if text:
                row["additional_text"] = "\n".join(text)
            out.append(row)
        have |= stage
    for n, (small, big, _, lvl) in enumerate(ASCENDANCY, 1):
        out += [{"id": x, "level_interval": [lvl, 100], "additional_text": "Ascendancy points %d and %d" % (2 * n - 1, 2 * n)}
                for x in (small, big)]
    return out


def skills(stages):
    gem, rows = load(HERE, "gem_ids.json"), []
    for span, s in zip(spans(GEAR_FROM), stages):
        for name, note, links in s["k"]:
            links = [x.lstrip("*") for x in links]
            if name == "Demon Magus":
                # The planner does not know gems that hold other skills, so what goes inside is listed by itself
                for x in links:
                    if x != "Heightened Curse":
                        sup = ["Heightened Curse"] if x == "Elemental Weakness" and "Heightened Curse" in links else []
                        rows.append([x, "Socket this in <b>{Demon Magus}", sup, list(span)])
                continue
            note = {"socket in game": ""}.get(note, note)
            if links[0] == "Spectre: Vaal Guard":
                note = "Bind the <b>{Vaal Guard} that throws grenades, " + note.split(",")[0]
            rows.append([links[0], note[:1].upper() + note[1:], links[1:], list(span)])
    out, last = [], {}
    for name, note, sup, span in rows:
        span[0] = max(span[0], NOT_BEFORE.get(name, 0))
        note = note.replace("\u00d7", "x")
        old = last.get(name)
        if old and old["key"] == (note, sup) and old["level_interval"][1] + 1 == span[0]:
            old["level_interval"][1] = span[1]  # the same in the next stage
            continue
        last[name] = {"key": (note, sup), "id": gem[name], "level_interval": span, "additional_text": note,
                      "support_skills": [gem[x] for x in sup]}
        out.append(last[name])
    return [{k: v for k, v in r.items() if k != "key" and v} for r in out]


def gear(stages, items):
    out, last = [], {}
    for k, span in enumerate(spans(GEAR_FROM)):
        for slot, it in items[str(k)]:
            if slot == "Jewel":
                continue  # shown on the jewel sockets of the tree
            own = it["name"].startswith("Dia ")  # the build author's own names for example rares
            name = it["base"] if own else it["name"]
            mods = [m for m in it["mods"] if m]
            if not name:
                continue  # any item will do
            text = "<%s>{%s}" % ("unique" if it["rar"] == "UNIQUE" else "gold", name) + "".join("\n" + m for m in mods)
            old = last.get(slot)
            if old and old["additional_text"] == text:
                old["level_interval"][1] = span[1]
                continue
            row = {"inventory_id": SLOTS[slot][0], "slot_x": SLOTS[slot][1], "slot_y": 0, "level_interval": list(span)}
            if it["rar"] == "UNIQUE":
                row["unique_name"] = name
            row["additional_text"] = text
            last[slot] = row
            out.append(row)
    return out


def check(b, folder):
    base = load(folder, "base_items.min.json")
    tree = {v["id"]: v for v in load(folder, "Default.min.json")["passives"].values()}
    uniques = {v["name"] for v in load(folder, "uniques.min.json").values()}
    for p in b["passives"]:
        assert p["id"] in tree, p
        if "Choose" in p.get("additional_text", ""):
            assert tree[p["id"]]["name"].startswith("Attribute") or tree[p["id"]].get("is_multiple_choice"), tree[p["id"]]
    for small, big, name, _ in ASCENDANCY:
        assert tree[big]["name"] == name and small in tree
    gem = load(HERE, "gem_ids.json")
    for name, i in gem.items():
        assert base[i]["name"] == name or (name == "Spectre: Vaal Guard" and base[i]["name"] == "Bind Spectre"), (name, i)
        assert base[i]["release_state"] == "released", i
    for g in b["inventory_slots"]:
        assert g.get("unique_name", "Voices") in uniques, g
    print("every id is in the game data")


def main():
    d = json.loads(subprocess.run(["node", os.path.join(OVERLAY, "dump_guide.js")], capture_output=True, text=True, check=True).stdout)
    stages = d["S"][:len(GEAR_FROM)]
    b = {"name": "Infernal Army", "author": "Infernal Army guide",
         "link": "https://kongjarl.github.io/PoE2-Builder/infernal-army/out/",
         "description": "Infernalist minion army, from level 1 to endgame. Shows the part of the guide for your level.",
         "ascendancy": "Witch1", "passives": passives(), "skills": skills(stages), "inventory_slots": gear(stages, d["IT"])}
    for r in b["passives"] + b["skills"] + b["inventory_slots"]:
        assert 1 <= r["level_interval"][0] <= r["level_interval"][1] <= 100, r
        assert r.get("additional_text", "").count("{") == r.get("additional_text", "").count("}"), r
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(b, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(len(b["passives"]), "passives,", len(b["skills"]), "gems,", len(b["inventory_slots"]), "gear notes")
    if "--check" in sys.argv:
        check(b, sys.argv[sys.argv.index("--check") + 1])


if __name__ == "__main__":
    main()
