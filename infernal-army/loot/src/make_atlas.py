"""Atlas tree page data: python3 infernal-army/loot/src/make_atlas.py CACHE_DIR
Writes loot/atlas.js (nodes, links, point order) and loot/art/atlas/ (sprites). Needs Pillow.
Sources: RePoE Atlas.json (game files: node text, positions, links), poe2db.tw (what unlocks a node, choice options, art).
The point order below is hand-made for Mads's Vaal Guard Infernal Army; the script checks that every step is reachable.
"""
import html, io, json, math, os, re, sys, urllib.parse, urllib.request
from PIL import Image

LOOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1]
os.makedirs(CACHE, exist_ok=True)

GATES = ["", "Eastern or Western Gateway", "Western Enigma Chamber", "Eastern Enigma Chamber", "Either Enigma Chamber",
         "Burning Monolith (Arbiter of Ash)", "Patriarch Halls", "Matriarch Halls", "Fortress pinnacle boss",
         "Northern Abyssal Wounds closed", "Southern Abyssal Wounds closed"]
GATE_RE = [(r"Eastern or Western Gateway", 1), (r"Western or Eastern Enigma", 4), (r"Western Enigma", 2), (r"Eastern Enigma", 3),
           (r"Burning Monolith", 5), (r"Patriarch Halls", 6), (r"Matriarch Halls", 7), (r"Fortress Pinnacle Boss", 8),
           (r"Northern Abyssal", 9), (r"Southern Abyssal", 10)]

# (phase title, when, [node, ...]); a node is "Name" or ("Name", "pick for a choice node", "why")
CORE = [
 ("Start", "Open from the first point", [
  ("Edict's Aftermath", "", "Essence monsters stay frozen until you free them, so you can skip any that look too hard."),
  ("Multi-Dimensional Lattice", "", "On the way. Makes Essence monsters harder, so leave the bad ones frozen."),
  ("Eons of Escalation", "", "The best early node: 75% more Rare Monsters, and more Waystones."),
  ("Grass Adept", "", "Pack size, and the way to Adaptive Biology."),
  "Scattered Relics", ("Seasonal Blessing", "", "Stronger, longer Shrine buffs."),
  ("Eons of Contamination", "", "110% more Magic Monsters and more Waystones."),
  ("Serle's Legacy", "", "Can turn a nearby boss into a Powerful Map Boss, which drops better Waystones. You start Summoning Circles yourself, so skip them if they hurt."),
  "Energised Runes", ("Eons of Domination", "", "The third Waystone node."),
  ("Forest Adept", "", "30% more Rare Monsters in Forest maps."), ("Desert Adept", "", "More Rare Monsters in Desert maps.")]),
 ("After your first Gateway", "Eastern or Western Gateway done", [
  ("Adaptive Biology", "", "More loot, Tablets and Waystones, but Rare Monsters get more modifiers. If you die a lot, take the next open node and come back."),
  ("Nemesis Rising", "Additional Rare Monster", "More Rare Monsters means more chances at Omens, and each one is no tougher."),
  ("Mutating Monsters", "", "Same bonus as Adaptive Biology. Same warning."),
  ("The Journey Ahead", "10% increased Pack Size", "Avoid the Effectiveness option for now."),
  ("Evolving Throngs", "30% increased Magic Pack Size", "More monsters without extra modifiers."),
  "Curious Spirits", "Crystalline Overgrowth"]),
 ("After the Enigma Chambers", "Each Chamber opens its own node", [
  ("Overlord's Influence", "1 additional Shrines", "Fits the Shrine nodes you already have."),
  ("Overlord's Domain", "1 additional Essences", "Fits the Essence nodes."),
  ("The Chosen Path", "Essences", "Essences can later be influenced by Abysses (Shadow of Undeath).")]),
 ("After the Burning Monolith", "Arbiter of Ash beaten", [
  "Healing the Land", ("Environment of the Exceptional", "", "One more modifier on every Tablet. Big for Abyss Tablets."),
  ("Mountain Mastery", "60% increased Quantity of Tablets found", "Run Mountain maps when you need Tablets."),
  "Civil Turmoil", ("Spires of the Precursors", "", "Towers add Atlas-point maps nearby."),
  "Cataclysm's Wake", ("Forest Mastery", "18% increased Rare Monsters", "Adds to Forest Adept. Forest becomes your best Abyss map type."),
  "Civil Contentment", ("Precursor Influence", "", "Point maps can add another point map."),
  ("History of the Precursors", "An additional Tablet may be used", "A fourth Tablet in City maps, but all their modifiers are 25% weaker."),
  ("Swamp Mastery", "8% increased Pack Size", ""), ("Grass Mastery", "Basic Currencies are upgraded to Greater", ""),
  ("Water Mastery", "20% increased Currency", ""), ("Desert Mastery", "Alchemy Orbs drop as base Regal Orbs", "")]),
 ("After the Halls and the last boss", "Matriarch Halls, Patriarch Halls, then the Fortress pinnacle boss", [
  "Adversary's Hoard", ("Matriarch's Power", "", "Stronger Tablet modifiers for each Tablet you use."),
  "Intensifying Energies", ("Patriarch's Power", "", "Stronger Waystone modifiers for each Tablet, and more Rarity."),
  ("Divine Power", "", "One more Tablet modifier, and an 8% chance not to spend a use.")]),
 ("Fill the rest", "Any time you have spare points", [
  "Treasured Caches", "Bardiyan Craftsmanship", "Symbiotic Strongboxes", "Mountain Adept", "Water Adept",
  ("Craftsman's Creed", "Intelligence", "Your armour type."),
  ("Divined Blessing", "Enlightening Shrines", "More experience."),
  ("Fabled Showdown", "reapplied when entering the Boss arena", "Not the option that buffs the boss."), "Gathered Masses",
  "Famous Locals", "Lord of the Runes",
  ("History of the Vaal", "Forest", "Vaal Cities then get your Forest bonuses."),
  ("History of the Ezomytes", "Grass", "Gives them your Grass bonuses."),
  ("History of the Faridun", "Mountain", "Gives them your Mountain bonuses."),
  ("Essence Dowsing", "Perfect Essence of the Mind", "Any will do. Pick the one that sells best that day."),
  ("Crystalline Patterns", "Perfect Essence of Command", "Any will do. Pick the one that sells best that day."),
  ("Corrupted Lattices", "will always change their Essences", ""),
  ("Heart of Corruption", "100% increased chance of Essences", ""),
  ("Gift of the Cleansed", "100% increased chance of Shrines", ""),
  "Irregular Stones", ("Blood on the Stones", "guarded by 2 Packs", "Packs, not a more powerful boss."),
  ("Fellow Outcasts", "", "Rogue Exiles are dangerous for you, so they come late."), "Dressed in Fineries",
  ("Well-equipped Opponents", "Intelligence", ""), "Uncommon Alliances", ("Legendary Duels", "Jewellery", ""), "Swamp Adept",
  "Delwyn's Tracking", "Light of the Draíocht", ("Unseen Rivers", "Vivid Spirits", "Any will do."), "Viridi's Sacrifice",
  ("On the Wind", "no longer dematerialise", ""), "Spirit-Touched Spoils",
  ("Sacred Sap", "to be Sacred Spirits", "")]),
]
D = "Depths Chance"
ABYSS = [
 ("First 8 points", "Works on the Fissure maps that give you the points", [
  D, ("From Below", "", "One more Pit in every Abyss, for two points."),
  D, ("Strange Aversions", "", "The only way to the Omen node. Good with Ulaman later: his chests can hold currency."),
  D, ("Rotting Bones", "", "More Ancient bones."), D,
  ("Vile Treasures", "Omens", "Omens are what sells.")]),
 ("Main farm", "Points 9 to 21", [
  D, ("Dark Depths", "", "Up to four more Pits."),
  D, "Ghastly Relics", D,
  ("Lord of the Pit", "additional Abyss", "Start with the extra Abyss, the safe option. Change to the Effectiveness one when closing the last Pits feels easy: better loot, but monsters get up to 100% stronger."),
  D, ("Sprawling Rupture", "", "25% more Abyss monsters."),
  D, ("Balance of Power", "Ulaman", "Currency chests with Strange Aversions. Amanamu can drop Omen of Light, but his Void Rares pay best when pulled out of their cloud first, and your minions kill them wherever they stand."),
  "Abyssal Ire", D, ("Close to the Surface", "", "Your Waystone modifiers also count in Abyssal Depths.")]),
 ("Finish the tree", "Points 22 to 35. Take Unholy Influence first if the Northern Wounds are closed", [
  D, ("Unholy Influence", "", "Doubles the chance for the modifiers that make Omens drop. One of the best nodes, but the monsters get nastier."),
  D, "Dark Bloodlines",
  D, "Shadow of Undeath", D, "Blessing of the Source",
  D, ("Armaments of Evil", "Add a Desecrated Modifier", ""), D, "Stir the Swarm", D, "Endless War"]),
]


# choice nodes where poe2db lists several lines per option: show only the picked line, or a hand-made list
OPTIONS = {"The Journey Ahead": ["10% increased Pack Size", "25% increased Effectiveness of Monsters in your Maps", "15% increased Rarity of Items found"],
           "Divined Blessing": ["Seeking Shrines", "Enlightening Shrines", "Gloom Shrines"],
           "History of the Precursors": ["An additional Tablet may be used, 25% reduced effect of Explicit Modifiers on Tablets", "Citadel Boss reaches their Pinnacle of Power after 5 Powerful Map Bosses", "Citadels gather Fragments of Precursor Power"],
           "Heart of Corruption": ["100% increased chance of Rogue Exiles, and they are Corrupted", "100% increased chance of Essences, with an additional Essence", "100% increased chance of Strongboxes, Rare and Corrupted with maximum Modifiers"],
           "Gift of the Cleansed": ["100% increased chance of Shrines, with stronger Buffs", "100% increased chance of Summoning Circles", "100% increased chance of Azmeri Spirits"],
           "Sacred Sap": ["25% increased chance for Azmeri Spirits in your Maps to be Sacred Spirits", "Monsters Possessed by a Sacred Spirit are also Possessed by another random Spirit", "50% increased Azmeri Spirit empowerment when defeating Spirit-Influenced Monsters"]}


def fetch(url, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        b = urllib.request.urlopen(r, timeout=60).read()
        with open(p, "wb") as f:
            f.write(b)
    return open(p, "rb").read()


def clean(s):
    return re.sub(r"\[(?:[^\]|]*\|)?([^\]]*)\]", r"\1", s)


def poe2db(name, h):
    """-> (gate index, needs-unique text, lines) of the node with this hash."""
    slug = re.sub(r"[^\w-]", "", name.replace(" ", "_"))
    t = fetch("https://poe2db.tw/us/" + urllib.parse.quote(slug), slug + ".html").decode("utf-8")
    t = re.sub(r"<(li|br|div|/div|/li|tr|td|th)[^>]*>", "\n", t)
    L = [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "", t)).split("\n") if x.strip()]
    ends = [i for i in range(len(L)) if L[i].startswith("PassiveSkillsHash") and h in (L[i][17:], L[i + 1])]
    if not ends:
        return None
    e = ends[0]
    i = max(q for q in range(e) if L[q] == name)
    j = next(q for q in range(i, e + 1) if L[q].startswith("ID"))
    L = L[i + 1:j]
    req = " ".join(x for x in L if x.startswith("Requires"))
    gate = next((g for r, g in GATE_RE if re.search(r, req)), 0)
    lines = [x for x in L if not re.match(r"Requires|Applies to|SubTree|map .*\[-?\d+\]$|Does not impact", x)]
    return gate, req, lines


def main():
    d = json.loads(fetch("https://repoe-fork.github.io/poe2/passive_skill_trees/Atlas.json", "Atlas.json"))
    P = d["passives"]
    sub = lambda p: (p.get("atlas_subtree") or {}).get("id", "core")
    pos, links = {}, []
    for g in d["groups"]:
        for n in g["passives"]:
            r, a = d["orbit_radii"][n["radius"]], 2 * math.pi * n["position_clockwise"] / d["skills_per_orbit"][n["radius"]]
            pos[n["hash"]] = (g["x"] + r * math.sin(a), g["y"] - r * math.cos(a))
            links += [(n["hash"], c, s) for c, s in zip(n["connections"], n["splines"])]
    out, icons = {}, []
    for key, plan in (("core", CORE), ("Abyss", ABYSS)):
        nodes = {}
        for h, p in P.items():
            if sub(p) != key:
                continue
            kind = "root" if p["is_atlas_root"] else "free" if p["is_free"] else "choice" if p["is_keystone"] else "notable" if p["is_notable"] else "small"
            x, y = pos[int(h)]
            n = {"n": p["name"], "k": kind, "x": round(x), "y": round(y), "s": [l for s in p["stat_text"] for l in clean(s).split("\n")]}
            if p["icon"]:
                if p["icon"] not in icons:
                    icons.append(p["icon"])
                n["i"] = icons.index(p["icon"])
            if kind in ("choice", "notable", "free"):
                r = poe2db(p["name"], h)
                if r is None:
                    print("not on poe2db by hash:", p["name"])
                else:
                    if r[0]:
                        n["g"] = r[0]
                    if kind == "free":
                        n["req"] = r[1]
                    if kind == "choice":
                        n["o"] = OPTIONS.get(p["name"]) or [x for x in r[2] if x not in n["s"]]
            nodes[int(h)] = n
        adj = {h: set() for h in nodes}
        E = []
        for a, b, s in links:
            if a in nodes and b in nodes:
                adj[a].add(b); adj[b].add(a); E.append([a, b, s])
        # turn the plan into node ids and check every step is connected, and gates only go up inside the tree's phases
        root = next(h for h, n in nodes.items() if n["k"] == "root")
        have, order, phases, warn = {root}, [], [], []
        names = [(x if isinstance(x, tuple) else (x, "", "")) for _, _, L in plan for x in L]
        flat = iter(range(len(names)))
        for title, when, L in plan:
            ids = []
            for _ in L:
                i = next(flat); name, pick, why = names[i]
                cand = [h for h, n in nodes.items() if n["n"] == name and h not in have and adj[h] & have]
                if name == D:  # the small passive that leads to the next named node
                    k = i + 1
                    while names[k][0] == D:
                        k += 1
                    hops = k - i
                    goal = next(h for h, n in nodes.items() if n["n"] == names[k][0])
                    def far(h, seen):
                        q, dist = [h], {h: 0}
                        for u in q:
                            for v in adj[u]:
                                if v not in dist and v not in have:
                                    dist[v] = dist[u] + 1; q.append(v)
                        return dist.get(goal, 99)
                    cand.sort(key=lambda h: far(h, have))
                assert cand, f"{key}: {name} (step {len(order) + 1}) is not connected"
                h = cand[0]; n = nodes[h]
                assert bool(pick) == (n["k"] == "choice"), f"{name}: pick missing or not a choice node"
                if pick:
                    hit = [j for j, o in enumerate(n["o"]) if pick.lower() in o.lower()]
                    assert hit, f"{name}: no option like {pick!r} in {n['o']}"
                    exact = [j for j in hit if n["o"][j].lower() == pick.lower()]
                    n["p"] = (exact or hit)[0]
                if name == D:
                    why = "On the way to " + names[k][0] + "."
                if why:
                    n["w"] = why
                have.add(h); order.append(h); ids.append(h)
            phases.append([title, when, ids])
        spend = [h for h, n in nodes.items() if n["k"] not in ("root", "free")]
        assert sorted(order) == sorted(spend), [nodes[h]["n"] for h in set(spend) - set(order)]
        print(key, len(order), "points, every step connected. Gates:", {GATES[g] or "open": sum(nodes[h].get("g", 0) == g for h in order) for g in range(len(GATES)) if any(nodes[h].get("g", 0) == g for h in order)})
        out[key.lower()] = {"nodes": nodes, "links": E, "phases": phases, "root": root}
    # art: one sheet of 64px icons, one of frames
    art = os.path.join(LOOT, "art", "atlas"); os.makedirs(art, exist_ok=True)
    img = lambda a: Image.open(io.BytesIO(fetch("https://cdn.poe2db.tw/image/" + a.replace(".dds", "") + ".webp", os.path.basename(a).replace(".dds", "") + ".webp"))).convert("RGBA")
    cols = 8
    sheet = Image.new("RGBA", (cols * 64, math.ceil(len(icons) / cols) * 64))
    for i, a in enumerate(icons):
        sheet.paste(img(a).resize((64, 64), Image.LANCZOS), (i % cols * 64, i // cols * 64))
    sheet.save(os.path.join(art, "icons.webp"), quality=88)
    A = d["art"]
    fr = Image.new("RGBA", (3 * 128, 3 * 128))
    for r, t in enumerate(("passive_frame", "notable_frame", "keystone_frame")):
        for c, s in enumerate(("unallocated", "allocatable", "allocated")):
            fr.paste(img(A[t][s]).resize((128, 128), Image.LANCZOS), (c * 128, r * 128))
    fr.save(os.path.join(art, "frames.webp"), quality=88)
    ab = next(p for p in P.values() if sub(p) == "Abyss")["atlas_subtree"]
    img(ab["background"]).save(os.path.join(art, "abyss.webp"), quality=80)
    print("icons", len(icons), "abyss bg", img(ab["background"]).size)
    meta = {"gates": GATES, "cols": cols, "icons": len(icons), **out}
    with open(os.path.join(LOOT, "atlas.js"), "w", encoding="utf-8") as f:
        f.write("// Made by src/make_atlas.py from the game's 1.0.1 atlas tree (RePoE) and poe2db. Do not edit by hand.\nconst ATLAS=" + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ";\n")


main()
