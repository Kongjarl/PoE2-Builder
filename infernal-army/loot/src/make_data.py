"""Calculate the item checker's stat values for every Infernal Army stage with PoB (PoE2) headless.

Run: python3 -I make_data.py   (needs tools/setup_pob.sh, PoB checked out at v0.26.0 like the guide)
Writes ../data.js with, per stage: DPS per stat (from PoB deltas), defence multipliers, Spirit
left and Arsonist cost, and the guide's item for every slot (for "compare with guide").
"""
import json, os, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
POB = os.path.expanduser("~/pob2/src")
ENV = dict(os.environ, LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;;",
           LUA_CPATH="/usr/local/lib/lua/5.1/?.so;;")
PD = os.path.join(HERE, "..", "..", "pob")


def run(xml, driver="pob_stats.lua"):
    fd, p = tempfile.mkstemp(suffix=".xml"); os.write(fd, xml.encode()); os.close(fd)
    try:
        r = subprocess.run(["luajit", os.path.join(HERE, driver), p], cwd=POB, env=ENV,
                           capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(p)
    m = re.search(r"@@JSON@@(.*)", r.stdout)
    if not m:
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-1500:])
    return json.loads(m.group(1))


def with_mods(xml, mods):
    inp = '<Input name="customMods" string="%s" />' % "&#10;".join(mods)
    return re.sub(r'(<ConfigSet [^>]*>)', r'\1' + inp, xml, count=1)


def ars_plus(xml):
    return re.sub(r'(<Skill [^>]*groupCount=")(\d+)("[^>]*label="\d+ Arsonist)',
                  lambda m: m.group(1) + str(int(m.group(2)) + 1) + m.group(3), xml, count=1)


# test mod -> (key, units the mod adds)
TESTS = {
    "lvl": ("+1 to Level of all Minion Skills", 1),
    "arslvl": ("+1 to Level of all Skeletal Arsonist Skills", 1),
    "inc": ("Allies in your Presence deal 20% increased Damage", 20),
    "as": ("Allies in your Presence have 10% increased Attack Speed", 10),
    "fire": ("Allies in your Presence deal 10 to 20 added Attack Fire Damage", 15),
    "phys": ("Allies in your Presence deal 10 to 20 added Attack Physical Damage", 15),
    "cold": ("Allies in your Presence deal 10 to 20 added Attack Cold Damage", 15),
    "light": ("Allies in your Presence deal 10 to 20 added Attack Lightning Damage", 15),
    "crit": ("Allies in your Presence have 20% increased Critical Hit Chance", 20),
    "critdmg": ("Allies in your Presence have 20% increased Critical Damage Bonus", 20),
    "life": ("+10 to maximum Life", 10),
    "es": ("+10 to maximum Energy Shield", 10),
    "incES": ("10% increased maximum Energy Shield", 10),
    "incLife": ("10% increased maximum Life", 10),
    "str": ("+10 to Strength", 10),
    "int": ("+10 to Intelligence", 10),
    "spirit": ("+10 to Spirit", 10),
    "resv": ("10% increased Reservation Efficiency of Skills which create Undead Minions", 10),
}


def stage(i):
    xml = open(os.path.join(PD, "stage%02d.xml" % i), encoding="utf-8").read()
    jobs = {"base": xml, "ars": ars_plus(xml)}
    jobs.update({k: with_mods(xml, [m]) for k, (m, _) in TESTS.items()})
    ullr = "25% increased Reservation Efficiency of Skills which create Undead Minions"
    if ullr in xml:
        jobs["noullr"] = xml.replace(ullr, "")
    with ThreadPoolExecutor(8) as ex:
        r = dict(zip(jobs, ex.map(run, jobs.values())))
    items = run(xml, "pob_items.lua")
    b = r["base"]; dps = b["FullDPS"]
    d = lambda k, s: r[k][s] - b[s]
    out = {
        "dps": round(dps), "life": round(b["Life"]), "es": round(b["EnergyShield"]),
        "spiritLeft": round(b["SpiritUnreserved"]), "arsCost": round(-d("ars", "SpiritUnreserved")),
        "arsDps": round(d("ars", "FullDPS")),
        "lvlMult": r["lvl"]["FullDPS"] / dps, "arsLvlMult": r["arslvl"]["FullDPS"] / dps,
        "res": {e: round(b[e + "ResistTotal"]) for e in ("Fire", "Cold", "Lightning", "Chaos")},
        "attr": {"Str": round(b["Str"]), "Int": round(b["Int"]), "Dex": round(b["Dex"]),
                 "ReqStr": round(b.get("ReqStr", 0)), "ReqInt": round(b.get("ReqInt", 0)), "ReqDex": round(b.get("ReqDex", 0))},
        # DPS fraction per 1 unit of each stat
        "w": {k: d(k, "FullDPS") / dps / TESTS[k][1] for k in ("inc", "as", "fire", "phys", "cold", "light", "crit", "critdmg")},
        "lifePer": d("life", "Life") / 10, "esPer": d("es", "EnergyShield") / 10,
        "incESPer": d("incES", "EnergyShield") / 10, "incLifePer": d("incLife", "Life") / 10,
        "lifePerStr": d("str", "Life") / 10, "spiritPer": d("spirit", "Spirit") / 10,
        "resv10": d("resv", "SpiritUnreserved"),
        "ullr": (-d("noullr", "SpiritUnreserved")) if "noullr" in r else None,
        "items": items,
    }
    print(i, out["dps"], {k: round(v * dps) for k, v in out["w"].items()}, "lvl x%.3f" % out["lvlMult"], flush=True)
    return out


if __name__ == "__main__":
    src = open(os.path.join(HERE, "..", "..", "stages.js"), encoding="utf-8").read()
    names = re.findall(r'^\{h:"([^"]+)"', src, re.M)
    data = []
    for i in range(1, 8):
        s = stage(i); s["name"] = "%02d %s" % (i, names[i - 1]); data.append(s)
    with open(os.path.join(HERE, "..", "data.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by src/make_data.py from PoB (PoE2) v0.26.0 runs of ../../pob/stageNN.xml. Do not edit.\n")
        f.write("const STAGES=" + json.dumps(data, separators=(",", ":")) + ";\n")
