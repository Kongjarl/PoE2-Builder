"""Build extra.js for the Infernal Army tools page: levelling plan, crafting tables and base item data.

Run: python3 -I make_extra.py   (needs PoB v0.27.0 in ~/pob27 and luajit)
- PLAN: per guide stage, passives added/removed against the stage before (names from PoB's 1.0 tree),
  the gem setups and the guide's road steps (from ../../stages.js).
- CRAFT: mod tiers (affix name, item level, text) the build wants on each slot, from PoB ModItem.lua / ModJewel.lua.
- BASES: energy shield, armour and Spirit of each base item, so items pasted from a PoB code get their
  energy shield worked out the same way PoB does.
"""
import json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
POB = os.environ.get("POB_DIR") or os.path.expanduser("~/pob27/src")  # PoB 0.27.0, same as the guide
IA = os.path.join(HERE, "..", "..")


def lua(code, cwd):
    p = os.path.join("/tmp", "ia_extra.lua")
    open(p, "w").write(code)
    return subprocess.run(["luajit", p], cwd=cwd, capture_output=True, text=True, check=True).stdout


def tree_nodes():
    out = lua(r'''
local t=dofile("tree.lua")
for id,n in pairs(t.nodes) do if type(n)=="table" and n.name then
  local kind = n.isKeystone and "K" or n.isNotable and "N" or n.isJewelSocket and "J" or "S"
  local stats = table.concat(n.stats or {}, " / "):gsub("[\r\n]+"," ")
  print(string.format("%s\t%s\t%s\t%s\t%s", tostring(n.skill or id), kind, n.name, n.ascendancyName or "", stats))
end end''', os.path.join(POB, "TreeData", "1_0"))
    nodes = {}
    for line in out.splitlines():
        i, k, name, asc, stats = (line.split("\t") + [""] * 5)[:5]
        nodes[i] = {"k": k, "n": name, "a": asc, "s": stats}
    return nodes


def stage_js():
    src = open(os.path.join(IA, "stages.js"), encoding="utf-8").read()
    js = src + "\nconsole.log(JSON.stringify({S:S.map(s=>({h:s.h,k:s.k,x:s.x,m:s.m})),ROAD,ASC}))"
    open("/tmp/ia_stages.js", "w", encoding="utf-8").write(js)
    out = subprocess.run(["node", "/tmp/ia_stages.js"], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def plan():
    nodes = tree_nodes()
    sj = stage_js()
    stages, prev = [], set()
    for i in range(1, 8):
        xml = open(os.path.join(IA, "pob", "stage%02d.xml" % i), encoding="utf-8").read()
        cur = set(re.search(r'<Spec [^>]*nodes="([^"]*)"', xml).group(1).split(","))
        add, rem = sorted(cur - prev), sorted(prev - cur)

        def pick(ids):
            big, small = [], 0
            for x in ids:
                n = nodes.get(x)
                if not n:
                    continue
                if n["k"] in "KNJ" or n["a"]:
                    if n["a"] and n["k"] == "S" and not n["s"].startswith("Grants"):
                        small += 1  # ascendancy small nodes
                        continue
                    big.append({"n": n["n"], "k": "A" if n["a"] else n["k"], "s": n["s"]})
                elif n["n"] not in ("Witch", "Infernalist"):
                    small += 1
            big.sort(key=lambda b: ("AKNJ".index(b["k"]), b["n"]))
            return big, small
        a_big, a_small = pick(add)
        r_big, r_small = pick(rem)
        s = sj["S"][i - 1]
        stages.append({"h": s["h"], "m": s["m"], "x": s["x"], "gems": s["k"], "points": len(cur),
                       "add": a_big, "addSmall": a_small, "rem": r_big, "remSmall": r_small,
                       "road": [[r[0], r[1], r[2]] for r in sj["ROAD"] if r[3] == "%02d" % i]})
        prev = cur
    return stages


def mods():
    out = lua(r'''
local function dump(file, tag)
  local t=dofile(file)
  for id,m in pairs(t) do
    local wk={} for i,k in ipairs(m.weightKey or {}) do if (m.weightVal[i] or 0)>0 then wk[#wk+1]=k end end
    if #wk>0 and m.affix then print(table.concat({tag,m.group,m.type,m.affix,m.level,table.concat(wk,","),table.concat(m,"/")},"\t")) end
  end
end
dump("ModItem.lua","item") dump("ModJewel.lua","jewel")''', os.path.join(POB, "Data"))
    rows = [l.split("\t") for l in out.splitlines()]
    return rows


# What the build wants on each slot: (label, group, tags the base must have)
WANT = {
    "Rattling Sceptre": ("sceptre", [
        ("+ minion skill levels", "GlobalIncreaseMinionSpellSkillGemLevelWeapon", "Prefix"),
        ("Spirit %", "LocalIncreasedSpiritPercent", "Prefix"),
        ("Ally damage %", "AlliesInPresenceAllDamage", "Prefix"),
        ("Ally added fire", "AlliesInPresenceAddedFireDamage", "Prefix"),
        ("Ally attack speed", "AlliesInPresenceIncreasedAttackSpeed", "Suffix"),
        ("Ally crit chance", "AlliesInPresenceCriticalStrikeChance", "Suffix"),
        ("Ally crit damage", "AlliesInPresenceCriticalStrikeMultiplier", "Suffix"),
    ]),
    "Amulet": ("amulet", [
        ("+ minion skill levels", "GlobalIncreaseMinionSpellSkillGemLevel", "Suffix"),
        ("+ Spirit", "BaseSpirit", "Prefix"),
        ("+ maximum life", "IncreasedLife", "Prefix"),
        ("+ maximum energy shield", "EnergyShield", "Prefix"),
    ]),
    "Helmet": ("helmet", [
        ("+ minion skill levels", "GlobalIncreaseMinionSpellSkillGemLevel", "Suffix"),
        ("+ maximum life", "IncreasedLife", "Prefix"),
    ]),
    "Body Armour": ("body_armour", [
        ("+ Spirit", "BaseSpirit", "Prefix"),
        ("+ maximum life", "IncreasedLife", "Prefix"),
    ]),
    "Sapphire jewel": ("intjewel", [
        ("Minion damage", "MinionDamage", "Prefix"),
        ("Minion attack and cast speed", "MinionAttackSpeedAndCastSpeed", "Suffix"),
        ("Minion crit damage", "MinionCriticalStrikeMultiplier", "Suffix"),
        ("Minion resistances", "MinionElementalResistance", "Suffix"),
    ]),
}


def craft():
    rows = mods()
    out = {}
    for slot, (tag, wants) in WANT.items():
        lst = []
        for label, group, typ in wants:
            tiers = sorted({(int(r[4]), r[3], r[6]) for r in rows if r[1] == group and r[2] == typ and tag in r[5].split(",")})
            lst.append({"label": label, "type": typ, "tiers": [{"ilvl": a, "name": b, "text": c} for a, b, c in tiers]})
        out[slot] = lst
    return out


def bases():
    out = lua(r'''
local itemBases={}
for _,f in ipairs({"helmet","body","gloves","boots","shield","focus","sceptre","amulet","ring","belt","jewel"}) do
  local fn=loadfile("Bases/"..f..".lua"); fn()(itemBases)
end
for id,b in pairs(itemBases) do local a=b.armour or {}
  print(table.concat({b.name,b.type,a.EnergyShield or 0,a.Armour or 0,a.Evasion or 0,b.spirit or 0},"\t")) end''', os.path.join(POB, "Data"))
    res = {}
    for line in out.splitlines():
        n, t, es, ar, ev, sp = line.split("\t")
        res[n] = [t, int(float(es)), int(float(ar)), int(float(ev)), int(float(sp))]
    return res


def runes():
    out = lua(r'''
local t=dofile("ModRunes.lua")
for name,slots in pairs(t) do for key,m in pairs(slots) do
  local l={} for _,x in ipairs(m) do l[#l+1]=x end
  print(name.."\t"..key.."\t"..table.concat(l,"|"))
end end''', os.path.join(POB, "Data"))
    res = {}
    for line in out.splitlines():
        n, k, mods = line.split("\t")
        res.setdefault(n, {})[k] = mods.split("|") if mods else []
    return res


if __name__ == "__main__":
    data = {"PLAN": plan(), "CRAFT": craft(), "BASES": bases(), "RUNES": runes()}
    with open(os.path.join(HERE, "..", "extra.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by src/make_extra.py from PoB (PoE2) v0.26.0 data and ../../stages.js. Do not edit.\n")
        for k, v in data.items():
            f.write("const %s=%s;\n" % (k, json.dumps(v, separators=(",", ":"), ensure_ascii=False)))
    for s in data["PLAN"]:
        print(s["h"], "| +", len(s["add"]), "notables,", s["addSmall"], "small | -", len(s["rem"]), s["remSmall"], "| road", len(s["road"]))
    for k, v in data["CRAFT"].items():
        print(k, [(w["label"], len(w["tiers"])) for w in v])
    print(len(data["BASES"]), "bases")
