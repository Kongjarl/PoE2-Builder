"""Real Path of Exile 2 art for the build pages (passive tree, items, gems, ascendancies).

Sources, the same ones fan tools use:
  - Path of Building PoE2 v0.26.0 TreeData/1_0: tree.lua + skills/frame/background sprite sheets
    (GGG's passive tree art, as PoB ships it). Pinned to the PoB version our numbers come from.
  - github.com/FURYER/poe2-icons: a mirror of GGG's item and gem icons from web.poecdn.com,
    with a name -> icon index (poe2-icons.min.json). web.poecdn.com itself is blocked here.

Usage (python3 -I game_art.py <cmd> ...):
  guide <data_dir>                    tree art + item/gem icons for a guide (needs tree.json, stages.js, build.js)
  cards <data_dir> <file.js> <VAR>    ascendancy art + main skill gem icons for candidates (cands.js CANDS)
                                      or library (lib.js LIB) entries that have asc / skill
Writes <data_dir>/art/ and <data_dir>/art.js (const ART=...). assemble.py copies both.
"""
import json, math, os, re, subprocess, sys, collections, shutil
from PIL import Image

CACHE = os.path.expanduser("~/gameart")
POB_TAG = "v0.26.0"
TD = os.path.join(CACHE, "pob2", "src", "TreeData", "1_0")
ICONS = os.path.join(CACHE, "icons")


def sh(*a, cwd=None):
    subprocess.run(a, cwd=cwd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def setup():
    os.makedirs(CACHE, exist_ok=True)
    pob = os.path.join(CACHE, "pob2")
    if not os.path.exists(os.path.join(TD, "tree.lua")):
        if not os.path.isdir(pob):
            sh("git", "clone", "--depth", "1", "--branch", POB_TAG, "--filter=blob:none", "--sparse",
               "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2", pob)
        sh("git", "sparse-checkout", "set", "src/TreeData/1_0", cwd=pob)
    if not os.path.isdir(ICONS):
        sh("git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout",
           "https://github.com/FURYER/poe2-icons", ICONS)
    if not os.path.exists(os.path.join(ICONS, "poe2-icons.min.json")):
        sh("git", "checkout", "HEAD", "--", "poe2-icons.min.json", cwd=ICONS)


# ---------- Lua table -> Python ----------
_TOK = re.compile(r'\s*(?:--[^\n]*\n\s*)*(\{|\}|=|,|\[|\]|"(?:\\.|[^"\\])*"|-?\d+\.?\d*(?:[eE][-+]?\d+)?|[A-Za-z_][A-Za-z_0-9]*)')


def lua_table(path):
    s = open(path, encoding="utf-8").read()
    s = s[s.index("return") + 6:]
    toks, p = [], 0
    while True:
        m = _TOK.match(s, p)
        if not m:
            break
        toks.append(m.group(1)); p = m.end()
    pos = [0]

    def val():
        t = toks[pos[0]]
        if t == "{":
            return table()
        pos[0] += 1
        if t[0] == '"':
            return json.loads(t)
        if t in ("true", "false", "nil"):
            return {"true": True, "false": False, "nil": None}[t]
        return float(t) if ("." in t or "e" in t.lower()) else int(t)

    def table():
        pos[0] += 1
        d, arr = {}, []
        while toks[pos[0]] != "}":
            t = toks[pos[0]]
            if t == "[":
                pos[0] += 1; k = val(); pos[0] += 2; d[k] = val()
            elif re.match(r"[A-Za-z_]", t) and toks[pos[0] + 1] == "=":
                pos[0] += 2; d[t] = val()
            else:
                arr.append(val())
            if toks[pos[0]] == ",":
                pos[0] += 1
        pos[0] += 1
        if arr and not d:
            return arr
        if d and sorted(d) == list(range(1, len(d) + 1)):
            return [d[k] for k in sorted(d)]
        for j, v in enumerate(arr):
            d[j + 1] = v
        return {str(k): v for k, v in d.items()}

    return val()


_POB = None


def pob_tree():
    global _POB
    if _POB is None:
        _POB = lua_table(os.path.join(TD, "tree.lua"))
    return _POB


def node_xy(P, v):
    C = P["constants"]
    g = P["groups"][v["group"] - 1]
    r = C["orbitRadii"][v["orbit"]]
    a = C["orbitAnglesByOrbit"][v["orbit"]][v["orbitIndex"]]
    return g["x"] + r * math.sin(a), g["y"] - r * math.cos(a)


def save_webp(im, path, size=None, q=82):
    if size:
        im = im.resize((size, size), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


def sprite(sheet, rect):
    im = Image.open(os.path.join(TD, sheet)).convert("RGBA")
    return im.crop((rect["x"], rect["y"], rect["x"] + rect["w"], rect["y"] + rect["h"]))


# ---------- passive tree ----------
def tree_art(data_dir, cls):
    P = pob_tree()
    tp = os.path.join(data_dir, "tree.json")
    O = json.load(open(tp))
    nodes = {int(k): v for k, v in P["nodes"].items() if "group" in v}
    # Our tree.json shares PoB's coordinates, shifted so the tree's top-left is 0,0. Find the shift.
    byname = collections.defaultdict(list)
    for k, v in nodes.items():
        byname[v.get("name")].append(k)
    shift = collections.Counter()
    for n, nm in zip(O["n"], O["name"]):
        if len(byname.get(nm, [])) == 1:
            g = P["groups"][nodes[byname[nm][0]]["group"] - 1]
            shift[(round(n[3] - g["x"]), round(n[4] - g["y"]))] += 1
    OX, OY = shift.most_common(1)[0][0]
    grid = collections.defaultdict(list)
    for k, v in nodes.items():
        x, y = node_xy(P, v)
        grid[(int((x + OX) // 50), int((y + OY) // 50))].append((x + OX, y + OY, k))
    # icon for a name, for nodes whose text differs from PoB's node at the same spot
    name_icon = collections.defaultdict(collections.Counter)
    for v in nodes.values():
        if v.get("icon"):
            name_icon[v.get("name")][v["icon"]] += 1
    sc = P["spriteCoords"]["skills.webp"]
    rects, rix, ic, unmatched = [], {}, [], 0
    for i, n in enumerate(O["n"]):
        best = None
        gx, gy = int(n[0] // 50), int(n[1] // 50)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for x, y, k in grid.get((gx + a, gy + b), []):
                    d = math.hypot(x - n[0], y - n[1]) + (0 if nodes[k].get("name") == O["name"][i] else 2.5)
                    if best is None or d < best[0]:
                        best = (d, k)
        icon = None
        if best and best[0] < 4:
            v = nodes[best[1]]
            icon = v.get("icon")
            if v.get("name") != O["name"][i] and name_icon.get(O["name"][i]):
                icon = name_icon[O["name"][i]].most_common(1)[0][0]
        elif name_icon.get(O["name"][i]):
            icon = name_icon[O["name"][i]].most_common(1)[0][0]
        if icon not in sc:
            unmatched += 1; ic.append(-1); continue
        if icon not in rix:
            r = sc[icon]; rix[icon] = len(rects); rects.append([r["x"], r["y"], r["w"], r["h"]])
        ic.append(rix[icon])
    art = os.path.join(data_dir, "art")
    os.makedirs(art, exist_ok=True)
    shutil.copyfile(os.path.join(TD, "skills.webp"), os.path.join(art, "skills.webp"))
    shutil.copyfile(os.path.join(TD, "frame.webp"), os.path.join(art, "frame.webp"))
    fr = P["spriteCoords"]["frame.webp"]
    frames = {k: [fr[k]["x"], fr[k]["y"], fr[k]["w"], fr[k]["h"]] for k in (
        "PSSkillFrame", "PSSkillFrameActive", "NotableFrameUnallocated", "NotableFrameAllocated",
        "KeystoneFrameUnallocated", "KeystoneFrameAllocated", "JewelFrameUnallocated", "JewelFrameAllocated")}
    meta = {"skills": "art/skills.webp", "frame": "art/frame.webp", "frames": frames, "icons": rects}
    # tree centre art: BGTree (4000 world units) and the class's own art (3000), both at PoB 0,0
    bg = sprite("group-background.webp", P["spriteCoords"]["group-background.webp"]["BGTree"])
    save_webp(bg, os.path.join(art, "tree-centre.webp"), 1400)
    meta["centre"] = [OX, OY, 4000, "art/tree-centre.webp"]
    c = next((c for c in P["classes"] if c["name"].lower() == (cls or "").lower()), None)
    if c:
        sheet = "background-%s.webp" % c["name"].lower()
        im = sprite(sheet, P["spriteCoords"][sheet][c["background"]["image"]])
        save_webp(im, os.path.join(art, "class.webp"), 1100)
        meta["cls"] = [OX + c["background"]["x"], OY + c["background"]["y"], c["background"]["width"] * 2, "art/class.webp"]
    O["ic"], O["art"] = ic, meta
    json.dump(O, open(tp, "w"), separators=(",", ":"))
    return {"nodes": len(ic), "noIcon": unmatched, "icons": len(rects), "shift": [OX, OY]}


def asc_art(asc, out_path, size=360):
    P = pob_tree()
    for c in P["classes"]:
        for a in c.get("ascendancies", []):
            if a["name"].lower() == asc.lower() or a["id"].lower() == asc.lower():
                sheet = "background-%s.webp" % c["name"].lower()
                save_webp(sprite(sheet, P["spriteCoords"][sheet][a["background"]["image"]]), out_path, size)
                return True
    return False


# ---------- items and gems ----------
_IDX = None


def icon_index():
    global _IDX
    if _IDX is None:
        _IDX = json.load(open(os.path.join(ICONS, "poe2-icons.min.json")))
    return _IDX


# icons for the "any base" campaign items, by slot (one plausible base per slot)
SLOT_BASE = {"Weapon 1": "rattling sceptre", "Weapon 2": "emblem crest shield", "Helmet": "beaded circlet",
             "Body Armour": "mail vestments", "Gloves": "sombre gloves", "Boots": "lattice sandals",
             "Amulet": "crimson amulet", "Belt": "heavy belt", "Ring": "ruby ring", "Flask": "lesser life flask",
             "Life Flask": "lesser life flask", "Mana Flask": "lesser mana flask", "Charm": "thawing charm", "Jewel": "ruby"}
GEM_ALIAS = {"spectre: vaal guard": "bind spectre", "demon magus": "vassal of k'tash"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fetch_icon(rel, out_rel, data_dir):
    """Copy one mirrored icon (path relative to the icons repo's icons/ folder) into data_dir/art."""
    src = os.path.join(ICONS, "icons", rel)
    if not os.path.exists(src):
        sh("git", "checkout", "HEAD", "--", "icons/" + rel, cwd=ICONS)
    dst = os.path.join(data_dir, out_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    w, h = Image.open(dst).size
    return [w, h, out_rel]


def item_icon(name, base, rar, slot):
    X = icon_index()
    if rar == "UNIQUE" and name.lower() in X["uniques"]:
        return X["uniques"][name.lower()]
    for q in (base, name):
        if q and q.lower() in X["items"]:
            return X["items"][q.lower()]
    for q in (base, name):  # "Ultimate Life Flask" etc. with a prefix
        for k, v in X["items"].items():
            if q and q.lower().endswith(" " + k) and len(k) > 5:
                return v
    s = re.sub(r" \d+$", "", slot)
    b = SLOT_BASE.get(slot) or SLOT_BASE.get(s) or SLOT_BASE.get(s.split()[0])
    return X["items"].get(b) if b else None


def gem_icon(name):
    X = icon_index()["gems"]
    n = name.lower().replace("*", "")
    n = GEM_ALIAS.get(n, n)
    return X.get(n) or X.get(re.sub(r" (i|ii|iii)$", "", n))


def js_dump(js_files, names):
    code = "\n".join(open(f, encoding="utf-8").read() for f in js_files)
    code += ";process.stdout.write(JSON.stringify({%s}))" % ",".join("%s:typeof %s=='undefined'?null:%s" % (n, n, n) for n in names)
    r = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def write_art_js(data_dir, art):
    with open(os.path.join(data_dir, "art.js"), "w", encoding="utf-8") as f:
        f.write("// Real PoE2 art (GGG), see tools/game_art.py\nconst ART=" + json.dumps(art, separators=(",", ":")) + ";\n")


def guide(data_dir):
    setup()
    d = js_dump([os.path.join(data_dir, "stages.js"), os.path.join(data_dir, "build.js")], ["IT", "GT", "BUILD"])
    art = {"it": {}, "gem": {}, "missing": []}
    for stage in (d["IT"] or {}).values():
        for sl, it in stage:
            k = it["name"] + "|" + (it.get("base") or "")
            if k in art["it"]:
                continue
            rel = item_icon(it["name"], it.get("base") or "", it["rar"], sl)
            if rel:
                art["it"][k] = fetch_icon(rel, "art/items/%s.png" % slug(os.path.basename(rel)[:-4]), data_dir)
            else:
                art["missing"].append(k)
    for g in (d["GT"] or {}):
        rel = gem_icon(g)
        if rel:
            art["gem"][g] = fetch_icon(rel, "art/gems/%s.png" % slug(os.path.basename(rel)[:-4]), data_dir)[2]
        else:
            art["missing"].append("gem:" + g)
    t = tree_art(data_dir, d["BUILD"].get("cls"))
    if d["BUILD"].get("asc") and asc_art(d["BUILD"]["asc"], os.path.join(data_dir, "art", "asc.webp")):
        art["asc"] = "art/asc.webp"
    write_art_js(data_dir, art)
    return {"tree": t, "items": len(art["it"]), "gems": len(art["gem"]), "missing": art["missing"]}


def cards(data_dir, js_name, var):
    setup()
    d = js_dump([os.path.join(data_dir, js_name)], [var])
    art = {"asc": {}, "gem": {}, "missing": []}
    for e in d[var] or []:
        a, s = e.get("asc"), e.get("skill")
        if a and a not in art["asc"]:
            p = "art/asc/%s.webp" % slug(a)
            if asc_art(a, os.path.join(data_dir, p)):
                art["asc"][a] = p
            else:
                art["missing"].append("asc:" + a)
        if s and s not in art["gem"]:
            rel = gem_icon(s)
            if rel:
                art["gem"][s] = fetch_icon(rel, "art/gems/%s.png" % slug(os.path.basename(rel)[:-4]), data_dir)[2]
            else:
                art["missing"].append("gem:" + s)
    write_art_js(data_dir, art)
    return art


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "guide":
        print(json.dumps(guide(sys.argv[2]), indent=1))
    elif cmd == "cards":
        print(json.dumps(cards(*sys.argv[2:5]), indent=1))
    else:
        raise SystemExit(__doc__)
