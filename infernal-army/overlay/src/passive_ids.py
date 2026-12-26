"""The game's own names (ids) for the passives in tree.json, so the overlay can read "Successfully allocated passive
skill id: minion_offence40" in the game's log. Matched by place: both files hold the game's coordinates, shifted.

    python3 -I passive_ids.py        (after a new tree.json; downloads RePoE's data of the current patch)
Writes passive_ids.json: one id per node of tree.json, "" where there is none.
"""
import json, math, os, statistics, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://repoe-fork.github.io/poe2/passive_skill_trees/Default.min.json"


def main():
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
        d = json.load(r)
    t = json.load(open(os.path.join(HERE, "..", "..", "tree.json"), encoding="utf-8"))
    game = []
    for g in d["groups"]:
        for p in g["passives"]:
            r, a = d["orbit_radii"][p["radius"]], 2 * math.pi * p["position_clockwise"] / d["skills_per_orbit"][p["radius"]]
            s = d["passives"].get(str(p["hash"]))
            if s:
                game.append((g["x"] + r * math.sin(a), g["y"] - r * math.cos(a), s["id"], s["name"]))
    # the shift: passives whose name exists once in both files
    def once(names):
        seen = {}
        for k, n in enumerate(names):
            seen.setdefault(n, []).append(k)
        return {n: v[0] for n, v in seen.items() if len(v) == 1}
    a, b = once([g[3] for g in game]), once(t["name"])
    both = [(game[a[n]], t["n"][b[n]]) for n in a if n in b]
    dx, dy = (statistics.median(m[i] - g[i] for g, m in both) for i in (0, 1))
    off = [math.hypot(g[0] + dx - m[0], g[1] + dy - m[1]) for g, m in both]
    print(f"{len(both)} unique names, shift {dx:.0f} {dy:.0f}, within 12: {sum(o < 12 for o in off)}, median error {statistics.median(off):.1f}")
    cell = {}
    for g in game:
        cell.setdefault((int((g[0] + dx) // 100), int((g[1] + dy) // 100)), []).append(g)
    ids, other = [], []
    for k, m in enumerate(t["n"]):
        cx, cy = int(m[0] // 100), int(m[1] // 100)
        near = [(math.hypot(g[0] + dx - m[0], g[1] + dy - m[1]), g) for i in (-1, 0, 1) for j in (-1, 0, 1) for g in cell.get((cx + i, cy + j), [])]
        hit = min(near, default=(99, None), key=lambda x: x[0])
        ids.append(hit[1][2] if hit[0] < 25 else "")
        if ids[-1] and hit[1][3] != t["name"][k]:
            other.append((t["name"][k], hit[1][3]))
    used = set().union(*t["s"].values())
    print(f"{sum(map(bool, ids))} of {len(ids)} matched, other names: {len(other)} {other[:12]}")
    print("in the build without an id:", [t["name"][i] for i in used if not ids[i]])
    json.dump(ids, open(os.path.join(HERE, "passive_ids.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
