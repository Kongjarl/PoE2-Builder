"""Save poe.ninja's PoE2 economy prices as one small file for the "Full tab" price list.

    python3 fetch_prices.py OUT [LEAGUE]     (OUT ends in .js or .json; default league: the current challenge league)

poe.ninja sends no CORS header and asks apps to go through their own backend (https://poe.ninja/docs/api), so the page
never calls it: .github/workflows/prices.yml runs this once an hour and the page reads the saved file. One request at a
time, with a pause. A type that fails keeps its prices out of the file; too few types and the run fails.

Format: {league, at, div: {ex, chaos}, items: {name: price}, uniques: {name: [[base, price, listings, corrupted], ...]}}
All prices in divines.
"""
import datetime, json, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://poe.ninja/poe2/api/economy/"
UA = "poe2-builder-price-snapshot/1.0 (personal build guide, hourly)"
EXCHANGE = ["Currency", "Fragments", "Abyss", "UncutGems", "LineageSupportGems", "Essences", "SoulCores", "Idols", "Runes",
            "Ritual", "Expedition", "Delirium", "Breach", "Verisium"]
STASH = ["UniqueWeapons", "UniqueArmours", "UniqueAccessories", "UniqueFlasks", "UniqueCharms", "UniqueJewels",
         "UniqueTablets", "UniqueSanctumRelics", "PrecursorTablets"]
PAUSE = 1.5


def get(path, **params):
    url = API + path + ("?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote) if params else "")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        return json.load(r)


def rnd(x):
    return float(f"{x:.4g}")


def to_div(core):
    """Factor from the response's own currency to divines (some leagues are quoted in exalted or chaos)."""
    return 1.0 if core["primary"] == "divine" else core["rates"]["divine"]


def add_exchange(out, d):
    k, names = to_div(d["core"]), {i["id"]: i["name"] for i in d["items"] + d["core"]["items"]}
    for l in d["lines"]:
        if l.get("primaryValue") and l["id"] in names:
            out["items"][names[l["id"]]] = rnd(l["primaryValue"] * k)


def add_stash(out, d, unique):
    k = to_div(d["core"])
    for l in d["lines"]:
        if not l.get("primaryValue"):
            continue
        v = rnd(l["primaryValue"] * k)
        if unique:
            out["uniques"].setdefault(l["name"], []).append(
                [l.get("baseType") or "", v, l.get("listingCount") or 0, 1 if l.get("corrupted") else 0])
        else:
            out["items"][l["name"]] = v


def snapshot(league=None):
    league = league or get("leagues")[0]["id"]
    out = {"league": league, "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "div": {}, "items": {}, "uniques": {}}
    ok = 0
    for kind, types in (("exchange", EXCHANGE), ("stash", STASH)):
        for t in types:
            time.sleep(PAUSE)
            try:
                if kind == "exchange":
                    d = get("exchange/current/overview", league=league, type=t)
                    add_exchange(out, d)
                else:
                    d = get("stash/current/item/overview", league=league, type=t)
                    add_stash(out, d, t.startswith("Unique"))
                ok += 1
                print(f"{t}: {len(d['lines'])}", file=sys.stderr)
            except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
                print(f"{t}: FAILED {e!r}", file=sys.stderr)
    it = out["items"]
    if ok < 15 or not it.get("Exalted Orb") or not it.get("Chaos Orb"):
        raise SystemExit(f"only {ok} price types loaded; keeping the old file")
    it["Divine Orb"] = 1.0
    out["div"] = {"ex": rnd(1 / it["Exalted Orb"]), "chaos": rnd(1 / it["Chaos Orb"])}
    return out


if __name__ == "__main__":
    data = json.dumps(snapshot(*sys.argv[2:3]), ensure_ascii=False, separators=(",", ":"))
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write("// Made by src/fetch_prices.py from poe.ninja. Prices in divines.\nconst PRICES=" + data + ";\n"
                if sys.argv[1].endswith(".js") else data)
