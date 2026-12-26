"""Build the in-game overlay for Windows: one file to double-click, with the program and the guide inside.

Run: python3 infernal-army/overlay/src/build_overlay.py   (after any change to stages.js, extra.js, quests.json, Overlay.cs)
Writes ../guide.json (the overlay loads the newest one from the website at start) and ../Infernal-Army-Overlay.cmd.
Test: .github/workflows/overlay.yml runs src/test_overlay.ps1 on Windows.
"""
import base64, datetime, io, json, os, re, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IA = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "..")

# When each step of the guide's levelling roadmap starts: (act, level). Act 7 is maps. None: only by hand.
# Same order as ROAD in stages.js; the build stops when the two no longer match.
WHEN = [("Level 1 to 6", 1, 1), ("Level 6", 1, 6), ("Act 1 boss", 1, 10), ("Act 2", 2, 1), ("Act 3", 3, 1),
        ("Act 3", 3, 38), ("Level 41", 3, 41), ("Act 4", 4, 1), ("Act 5", 5, 1), ("Early maps", 7, 1),
        ("Level 96", 7, 96), ("Later", None, None)]

# Same rules as the quest page (quests/index.html), so both tick the same quests from the same log.
TOWN = re.compile(r"encampment|caravan|hideout|hideaway|kingsmarch|refuge|ngakanu|\(varric\)|plunder's point", re.I)
VAGUE = re.compile(r"several|islands|encounters|altars|dreams|trial of the sekhemas or", re.I)


# Item mods left out of the gear tab to keep it short
FILLER = re.compile(r"^\+\d+ to (Armour|maximum Mana)$|^\d+% increased Armour and Energy Shield$")


def zkey(z):
    return re.sub(r"[^a-z0-9' ]", "", re.sub(r"^the ", "", z.lower().replace("\u2019", "'"))).strip()


def parts(leg):
    return [p for p in (re.sub(r"\(.*?\)", "", x).strip() for x in re.split(r",| or |/| and ", leg)) if p]


def quest(e):
    legs = [x.strip() for x in re.sub(r"^Act \d+ · ", "", e["zone"]).split("→")]
    target = []
    for leg in reversed(legs):
        target = [p for p in parts(leg) if not TOWN.search(p) and not VAGUE.search(p)]
        if target:
            break
    return {"act": e["act"], "name": e["name"], "where": re.sub(r"^Act \d+ · ", "", e["zone"]), "use": e["use"],
            "get": e["get"], "reward": e["reward"], "perm": bool(e.get("perm")),
            "target": [zkey(t) for t in target], "zones": sorted({zkey(p) for leg in legs for p in parts(leg)}),
            "last": [zkey(p) for p in parts(legs[-1])]}


# Two passives everyone can find, far apart: pointing at them tells the overlay where the game drew its tree
ANCHORS = ["Raw Destruction", "Lord of Horrors"]


def tree_paths(stages):
    """Adds each stage's path (node numbers) to the stages and returns the part of the tree around them.
    The big passives new in a stage get a number in the order you reach them."""
    t = json.load(open(os.path.join(IA, "tree.json"), encoding="utf-8"))
    n, near = t["n"], {}
    for a, b in zip(t["l"][::2], t["l"][1::2]):
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    # sockets inside a jewel stand alone in the data and are not on the tree itself
    paths = [{i for i in t["s"][str(k + 1)] if near.get(i, set()) & set(t["s"][str(k + 1)])} for k in range(len(stages))]
    used = set().union(*paths)
    x0, x1 = min(n[i][0] for i in used) - 700, max(n[i][0] for i in used) + 700
    y0, y1 = min(n[i][1] for i in used) - 700, max(n[i][1] for i in used) + 700
    keep = [i for i in range(len(n)) if x0 <= n[i][0] <= x1 and y0 <= n[i][1] <= y1 and near.get(i)]
    at = {i: k for k, i in enumerate(keep)}
    before = set()
    for st, path in zip(stages, paths):
        new, seen, order = path - before, set(before & path), []
        front = sorted(seen) or [min(path, key=lambda i: -n[i][1])]  # the first step starts at the lowest node, by the class start
        seen.update(front)
        order += [i for i in front if i in new]
        while front:
            front = sorted({j for i in front for j in near[i] if j in path and j not in seen}, key=lambda i: -n[i][1])
            seen.update(front)
            order += [i for i in front if i in new]
        big = [i for i in order if n[i][2]]
        # names and texts from the tree: it has the Witch's own versions of the passives by the start (extra.js has the shared ones)
        st["add"] = [{"n": t["name"][i], "s": t["sd"][i], "num": k + 1} for k, i in enumerate(big)] + [a for a in st["add"] if a["asc"]]
        st["path"], st["fresh"], st["big"] = sorted(at[i] for i in path), sorted(at[i] for i in new), [at[i] for i in big]
        st["gone"] = sorted(at[i] for i in before - path)
        before = path
    links = [(at[a], at[b]) for a in keep for b in near[a] if a < b and b in at]
    names = {t["name"][i]: at[i] for i in keep if n[i][2] == 1}
    # x, y, kind (0 small, 1 notable, 2 keystone, 3 jewel), and the circle it sits on: centre x, y, radius
    return {"nodes": [[*n[i][:5], n[i][6]] for i in keep], "links": [x for l in links for x in l],
            "anchors": [names[a] for a in ANCHORS], "anchorNames": ANCHORS}


def icon(rel, size):
    im = Image.open(os.path.join(IA, rel)).convert("RGBA")
    im.thumbnail((size, size), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def guide():
    d = json.loads(subprocess.run(["node", os.path.join(HERE, "dump_guide.js")], capture_output=True, text=True, check=True).stdout)
    assert len(d["ROAD"]) == len(WHEN), "the roadmap changed: update WHEN"
    steps = []
    for (when, title, text, stage), (label, act, lvl) in zip(d["ROAD"], WHEN):
        assert when.startswith(label), f"the roadmap changed: {when!r} is not {label!r}"
        steps.append({"when": when, "title": title, "text": text, "stage": int(stage) - 1, "act": act or 0, "lvl": lvl or 0})
    art, used, stages = d["ART"], set(), []
    for i, (s, p) in enumerate(zip(d["S"], d["PLAN"])):
        gems = []
        for name, note, links in s["k"]:
            links = [x.lstrip("*") for x in links]
            used.update([name] + links)
            gems.append({"name": name, "note": note, "links": links})
        gear = []
        for slot, it in d["IT"][str(i)]:
            # "Dia ..." are the build author's own names for example rares: the base says more
            own = it["name"].startswith("Dia ")
            name = (it["base"] or slot) if own else it["name"]
            mods = [m for m in it["mods"] if m and not FILLER.search(m)]
            if own and not mods and not it["base"]:
                continue  # placeholder: any item will do
            row = {"slot": slot, "name": name, "unique": it["rar"] == "UNIQUE", "mods": mods}
            if gear and gear[-1]["name"] == name and gear[-1]["mods"] == mods:
                gear[-1]["slot"] = f"2 {slot}s"  # two of the same jewel
            else:
                gear.append(row)
        stages.append({"name": s["h"], "army": s["m"], "note": s["x"], "gems": gems, "gear": gear, "points": p["points"],
                       "add": [{"n": a["n"], "s": a["s"], "num": 0, "asc": a["k"] == "A"} for a in p["add"]], "addSmall": p["addSmall"],
                       "rem": [a["n"] for a in p["rem"]], "remSmall": p["remSmall"]})
    tree = tree_paths(stages)
    icons = {n: icon(art["gem"][n], 40) for n in sorted(used) if n in art["gem"]}
    q = json.load(open(os.path.join(IA, "..", "quests", "quests.json"), encoding="utf-8"))["entries"]
    quests = [quest(e) for e in q]
    zact = {}
    for e in quests:
        if e["act"] < 7:
            for z in e["zones"]:
                zact.setdefault(z, e["act"])
    return {"steps": steps, "stages": stages, "quests": quests, "zoneActs": zact, "tree": tree, "icons": icons}


def main():
    path, g = os.path.join(OUT, "guide.json"), guide()
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    made = old.pop("made", None)
    if old != g or not made:  # keep the date when nothing changed, so rebuilds give the same file
        made = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    text = json.dumps({"made": made, **g}, ensure_ascii=False, separators=(",", ":"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    cs = open(os.path.join(HERE, "Overlay.cs"), encoding="utf-8").read()
    ps = open(os.path.join(HERE, "Overlay.ps1"), encoding="utf-8").read()
    for part in (cs, text):  # both sit in '@ ... '@ blocks
        assert not re.search(r"(?m)^'@", part)
    ps = ps.replace("{{CODE}}", cs).replace("{{GUIDE}}", text)
    # no byte order mark: cmd.exe reads the first lines
    with open(os.path.join(OUT, "Infernal-Army-Overlay.cmd"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(ps)
    print(f"{len(g['steps'])} steps, {len(g['quests'])} quests, {len(g['icons'])} icons, guide.json {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
