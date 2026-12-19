"""Build the side quest / quest item page data: quests.json -> data.js + art/ (real PoE2 icons).

Usage: python3 -I quests/build_quests.py   (from the repo root; needs tools/game_art.py's icon cache)
Icons that are names in the FURYER/poe2-icons index are copied to art/; "g:<kind>" icons are drawn by the page.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import game_art as g  # noqa: E402

g.setup()
X = g.icon_index()
data = json.load(open(os.path.join(HERE, "quests.json"), encoding="utf-8"))
art = {}
for e in data["entries"]:
    ic = e.get("icon", "")
    if not ic or ic.startswith("g:") or ic in art:
        continue
    rel = X["items"].get(ic) or X["gems"].get(ic) or X["uniques"].get(ic)
    if not rel:
        print("no icon:", ic)
        e["icon"] = "g:relic"
        continue
    w, h, out = g.fetch_icon(rel, "art/" + g.slug(ic) + ".png", HERE)
    art[ic] = out
# small reward icons: item names mentioned in the reward text
RWORDS = ["Uncut Skill Gem", "Uncut Support Gem", "Uncut Spirit Gem", "Artificer's Orb", "Orb of Alchemy", "Regal Orb",
          "Exalted Orb", "Rogue's Marker", "Amber Amulet", "Ruby Ring", "Pearlescent Amulet", "Crimson Copper",
          "Crimson Leather", "Ruby Charm", "Sapphire Charm", "Topaz Charm", "Lesser Desert", "Glacial", "Storm",
          "Iron", "Medium Life Flask", "Mana Flask", "Liquid Verisium", "Verisium"]
RNAME = {"Lesser Desert": "lesser desert rune", "Glacial": "lesser glacial rune", "Storm": "lesser storm rune",
         "Iron": "lesser iron rune", "Mana Flask": "medium mana flask", "Verisium": "liquid verisium"}
for e in data["entries"]:
    txt, ri = e.get("reward", ""), []
    for w in RWORDS:
        if w in txt and not (w == "Verisium" and "Liquid Verisium" in txt):
            n = RNAME.get(w, w.lower())
            if n == e.get("icon"):
                continue
            rel = X["items"].get(n)
            if rel:
                if n not in art:
                    art[n] = g.fetch_icon(rel, "art/" + g.slug(n) + ".png", HERE)[2]
                if n not in ri:
                    ri.append(n)
    if ri:
        e["ricons"] = ri
with open(os.path.join(HERE, "data.js"), "w", encoding="utf-8") as f:
    f.write("const QDATA=" + json.dumps(data, ensure_ascii=False) + ";\nconst QART=" + json.dumps(art) + ";\n")
print(len(data["entries"]), "entries,", len(art), "icons")
