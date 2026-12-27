"""Calculate the item checker's stat values for every Infernal Army stage with PoB (PoE2) headless.

Run: python3 -I make_data.py   (needs tools/setup_pob.sh, PoB v0.27.0 in ~/pob27 like the guide)
Writes ../data.js with, per stage: DPS per stat (from PoB deltas), defence multipliers, Spirit
left and Arsonist cost, and the guide's item for every slot (for "compare with guide").
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
POB = os.environ.get("POB_DIR") or os.path.expanduser("~/pob27/src")  # PoB 0.27.0, same as the guide
ENV = dict(os.environ, LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;;",
           LUA_CPATH="/usr/local/lib/lua/5.1/?.so;;")
PD = os.path.join(HERE, "..", "..", "pob")


# The shared codes carry "+N to Spirit" to make up for PoB's old Vaal Guard cost. pob_stats.lua sets the real
# cost instead, so that line has to go or Spirit would be counted twice.
VG_COST = 32  # also set in pob_stats.lua
# Only that line is removed: other custom modifiers (Firestarter's 1.0.1 value in 04 to 07) stay.
SPIRIT_FIX = re.compile(r'(?<=<Input name="customMods" string=")\+\d+ to Spirit\n?')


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
    old = re.search(r'<Input name="customMods" string="([^"]*)" />', xml)  # PoB reads only one such line, so merge
    if old:
        return xml.replace(old.group(0), '<Input name="customMods" string="%s" />' % "\n".join([old.group(1)] + mods), 1)
    inp = '<Input name="customMods" string="%s" />' % "\n".join(mods)
    return re.sub(r'(<ConfigSet [^>]*>)', r'\1' + inp, xml, count=1)


def army(xml):
    """The main damage group: the counted (includeInFullDPS) minion group with the most minions."""
    best = None
    for m in re.finditer(r'<Skill [^>]*includeInFullDPS="true"[^>]*groupCount="(\d+)"[^>]*label="(\d+) ([^"|]+?)\s*(?:\||")', xml):
        if not best or int(m.group(1)) > best[0]:
            best = (int(m.group(1)), m.group(3).strip(), m.start())
    n, name, pos = best
    sing = re.sub(r"s$", "", name)
    return {"n": n, "one": sing, "many": sing + "s", "pos": pos}


def ars_plus(xml):
    a = army(xml)
    head, tail = xml[:a["pos"]], xml[a["pos"]:]
    return head + re.sub(r'groupCount="(\d+)"', lambda m: 'groupCount="%d"' % (int(m.group(1)) + 1), tail, count=1)


# test mod -> (key, units the mod adds)
TESTS = {
    "lvl": ("+1 to Level of all Minion Skills", 1),
    "arslvl": ("+1 to Level of all Skeletal Arsonist Skills", 1),
    "spectrelvl": ("+1 to Level of all Summon Spectre Skills", 1),
    "inc": ("Allies in your Presence deal 20% increased Damage", 20),
    "as": ("Allies in your Presence have 10% increased Attack Speed", 10),
    "fire": ("Allies in your Presence deal 10 to 20 added Attack Fire Damage", 15),
    "phys": ("Allies in your Presence deal 10 to 20 added Attack Physical Damage", 15),
    "cold": ("Allies in your Presence deal 10 to 20 added Attack Cold Damage", 15),
    "light": ("Allies in your Presence deal 10 to 20 added Attack Lightning Damage", 15),
    "crit": ("Allies in your Presence have 20% increased Critical Hit Chance", 20),
    "critdmg": ("Allies in your Presence have 20% increased Critical Damage Bonus", 20),
    # 25% because PoB rounds cooldowns to server ticks: a small step would over- or undershoot
    "cdr": ("Minions have 25% increased Cooldown Recovery Rate", 25),
    "life": ("+10 to maximum Life", 10),
    "es": ("+10 to maximum Energy Shield", 10),
    "incES": ("10% increased maximum Energy Shield", 10),
    "incLife": ("10% increased maximum Life", 10),
    "str": ("+10 to Strength", 10),
    "int": ("+10 to Intelligence", 10),
    "spirit": ("+10 to Spirit", 10),
    "resv": ("10% increased Reservation Efficiency of Skills which create Undead Minions", 10),
}


def stage(i, xml=None):
    if xml is None:
        xml = SPIRIT_FIX.sub("", open(os.path.join(PD, "stage%02d.xml" % i), encoding="utf-8").read())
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
        "lvlMult": r["lvl"]["FullDPS"] / dps,
        "unit": army(xml)["one"], "units": army(xml)["many"], "unitCount": army(xml)["n"],
        # level mod of the main minion: Arsonist levels early, Summon Spectre levels once Vaal Guards lead
        "unitLvl": "spectre" if "Vaal Guard" in army(xml)["one"] else "arsonist",
        "arsLvlMult": r["spectrelvl" if "Vaal Guard" in army(xml)["one"] else "arslvl"]["FullDPS"] / dps,
        "res": {e: round(b[e + "ResistTotal"]) for e in ("Fire", "Cold", "Lightning", "Chaos")},
        "attr": {"Str": round(b["Str"]), "Int": round(b["Int"]), "Dex": round(b["Dex"]),
                 "ReqStr": round(b.get("ReqStr", 0)), "ReqInt": round(b.get("ReqInt", 0)), "ReqDex": round(b.get("ReqDex", 0))},
        # DPS fraction per 1 unit of each stat
        "w": {k: d(k, "FullDPS") / dps / TESTS[k][1] for k in ("inc", "as", "fire", "phys", "cold", "light", "crit", "critdmg")},
        # minion cooldown recovery, kept out of "w" because it multiplies the damage mods (more grenades, not bigger ones)
        "cdr": d("cdr", "FullDPS") / dps / TESTS["cdr"][1],
        "lifePer": d("life", "Life") / 10, "esPer": d("es", "EnergyShield") / 10,
        "incESPer": d("incES", "EnergyShield") / 10, "incLifePer": d("incLife", "Life") / 10,
        "lifePerStr": d("str", "Life") / 10, "spiritPer": d("spirit", "Spirit") / 10,
        "resv10": d("resv", "SpiritUnreserved"),
        "ullr": (-d("noullr", "SpiritUnreserved")) if "noullr" in r else None,
        "items": items,
    }
    if out["unitLvl"] == "spectre":
        # Reservation model for the checker: efficiency factor and Spirit reserved before it. Taken from the known base
        # cost, because PoB rounds each Guard's cost and that error times 20 Guards spoils the +10% efficiency test.
        out["resvX"] = VG_COST / out["arsCost"]
        out["resvB"] = (b["Spirit"] - b["SpiritUnreserved"]) * out["resvX"]
    print(i, out["dps"], {k: round(v * dps) for k, v in out["w"].items()}, "lvl x%.3f" % out["lvlMult"], flush=True)
    return out


def mine(path, guide_stage, level, note=""):
    """Your own character (a prepared PoB file, see mine.py) as one more stage -> ../mine.js."""
    s = stage("mine", open(path, encoding="utf-8").read())
    s["name"] = "My character (level %d)" % level
    s["level"] = level
    s["guideStage"] = guide_stage  # index of the guide stage it is compared with
    if note:
        s["note"] = note  # shown under the character's name, e.g. what is estimated
    with open(os.path.join(HERE, "..", "mine.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by src/make_data.py --mine from your own Path of Building code. Do not edit.\n")
        f.write("const MINE=" + json.dumps(s, separators=(",", ":")) + ";\n")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--mine":
    mine(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), " ".join(sys.argv[5:]))
    sys.exit()

if __name__ == "__main__":
    src = open(os.path.join(HERE, "..", "..", "stages.js"), encoding="utf-8").read()
    names = re.findall(r'^\{h:"([^"]+)"', src, re.M)
    data = []
    for i in range(1, 8):
        s = stage(i); s["name"] = "%02d %s" % (i, names[i - 1]); data.append(s)
    with open(os.path.join(HERE, "..", "data.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by src/make_data.py from PoB (PoE2) v0.27.0 runs of ../../pob/stageNN.xml. Do not edit.\n")
        f.write("const STAGES=" + json.dumps(data, separators=(",", ":")) + ";\n")
