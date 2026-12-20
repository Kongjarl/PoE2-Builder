"""Check the generic (any build) estimates against real Path of Building item swaps.
Run: python3 -I validate_generic.py  (after make_generic.py). For each build and slot it makes two
random rare items from the measured mod templates (one on another base), swaps them into PoB and
compares PoB's damage / EHP change with checker.js compareGeneric()."""
import json, os, random, re, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
POB = os.path.expanduser("~/pob2/src")
ENV = dict(os.environ, LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;;", LUA_CPATH="/usr/local/lib/lua/5.1/?.so;;")
src = open(os.path.join(HERE, "..", "builds.js")).read()
BUILDS = json.loads(src[src.index("const BUILDS=") + 13:].rstrip().rstrip(";"))
random.seed(7)
rows = []
for key, B in BUILDS.items():
    jobs = []
    for slot, S in B["slots"].items():
        tpl = [t for t, v in S["tpl"].items() if "#" in t and abs(v[0]) + abs(v[3]) > 0]
        for k in range(2):
            pick = random.sample(tpl, min(4, len(tpl)))
            mods = []
            for t in pick:
                u = S["tpl"][t][6]  # the top tier's mid value PoB measured with
                if t.count("#") == 2:
                    mods.append(t.replace("#", str(max(1, round(u * 0.67))), 1).replace("#", str(max(1, round(u * 1.33)))))
                else:
                    mods.append(t.replace("#", str(round(u)) if u >= 1 else str(u)))
            base = S["base"] if k == 0 or not S["bases"] else random.choice(list(S["bases"]))
            raw = "Rarity: RARE\nTest Item\n%s\n%s" % (base, "\n".join(mods))
            jobs.append((slot, base, mods, raw))
    fd, jp = tempfile.mkstemp(); os.close(fd)
    with open(jp, "w") as f:
        for slot, base, mods, raw in jobs:
            f.write(slot + "\t" + raw.replace("\n", "\\n") + "\n")
    r = subprocess.run(["luajit", os.path.join(HERE, "validate_generic.lua"), os.path.join(REPO, B["pob"] + ".xml"), jp], cwd=POB, env=ENV, capture_output=True, text=True)
    real = re.findall(r"@@R@@([^\t]+)\t(\S+)\t(\S+)", r.stdout)
    for (slot, base, mods, raw), (_, dps, ehp) in zip(jobs, real):
        rows.append(dict(build=key, slot=slot, base=base, mods=mods, real=[float(dps), float(ehp)]))
fd, rp = tempfile.mkstemp(suffix=".json"); os.close(fd)
json.dump(rows, open(rp, "w"))
if os.environ.get("ROWS"): json.dump(rows, open(os.environ["ROWS"], "w"))
est = subprocess.run(["node", os.path.join(HERE, "validate_generic.js"), rp], capture_output=True, text=True)
print(est.stdout, est.stderr[-2000:])
