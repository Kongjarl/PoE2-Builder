"""Make pobb.in links for a guide's PoB codes (same upload call as Path of Building's Share button).
Usage: python3 -I pob/make_pobbin.py infernal-army/out   -> writes infernal-army/out/pobbin.js
Re-run after the stage codes change (pobb.in links never change, so new codes get new links)."""
import json, re, sys, urllib.request

out = sys.argv[1].rstrip("/")
js = open(out + "/data.js", encoding="utf-8").read()
codes = json.loads(re.search(r"const CODES=(\[.*?\]);", js, re.S).group(1))
allcode = json.loads(re.search(r"const ALLCODE=(\".*?\");", js, re.S).group(1))


def upload(code):
    req = urllib.request.Request("https://pobb.in/pob/", data=code.encode(), method="POST",
                                 headers={"User-Agent": "Path of Building/0.27.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        key = r.read().decode().strip()
    if not re.fullmatch(r"[\w-]+", key):
        raise SystemExit("unexpected answer from pobb.in: " + key[:200])
    return "https://pobb.in/" + key


links = {"all": upload(allcode)}
for i, c in enumerate(codes):
    links[i] = upload(c)
open(out + "/pobbin.js", "w", encoding="utf-8").write(
    "// pobb.in links for the PoB codes (index = stage, \"all\" = every stage). Made by pob/make_pobbin.py.\nconst PBIN="
    + json.dumps(links) + ";\n")
print(json.dumps(links, indent=1))
