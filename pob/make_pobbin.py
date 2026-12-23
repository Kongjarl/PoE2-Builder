"""Make pobb.in links for a guide's PoB codes (same upload address as Path of Building's Share button).
Usage: python3 -I pob/make_pobbin.py infernal-army/out   -> writes infernal-army/out/pobbin.js
Re-run after the stage codes change. A pobb.in link always keeps the build it was made with, so a changed
code gets a new link; links whose build is unchanged are kept. Every link is read back and compared.
Path of Building (tools/setup_pob.sh, in ~/pob2 at the guide's version) adds the level and calculated stats,
otherwise the pobb.in page shows 1 life and -60% resistances.
Anyone with a link can open it, so the owner's name in the build notes is left out of the uploaded copy."""
import base64, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request, zlib

UA = "poe2-build-guide/1.0"
NAMES = ("Mads", "Kongjarl")  # never in a shared build
HERE = os.path.dirname(os.path.abspath(__file__))
POB_SRC = os.path.expanduser("~/pob2/src")
ENV = dict(os.environ, LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;;",
           LUA_CPATH="/usr/local/lib/lua/5.1/?.so;;")


def unpack(code):
    return zlib.decompress(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))).decode()


def build_element(xml):
    """The <Build> element with level and calculated stats, as Path of Building saves it."""
    with tempfile.NamedTemporaryFile("w", suffix=".xml", encoding="utf-8") as t:
        t.write(xml)
        t.flush()
        r = subprocess.run(["luajit", os.path.join(HERE, "share_stats.lua"), t.name], cwd=POB_SRC, env=ENV,
                           capture_output=True, text=True, timeout=300)
    m = re.search(r"@@BUILD@@(.*)@@END@@", r.stdout, re.S)
    if not m or 'stat="Life"' not in m.group(1):
        raise SystemExit("Path of Building failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    return m.group(1)


def public_xml(code):
    xml = re.sub(r" \(for \w+\)", "", unpack(code))
    xml = re.sub(r"\((?:%s) checked\)" % "|".join(NAMES), "(checked)", xml)
    left = [n for n in NAMES if n.lower() in xml.lower()]
    if left:
        raise SystemExit("the build still names %s: take it out of the notes before sharing" % ", ".join(left))
    # pobb.in refuses builds with items after an item set, so move the item sets last (PoB ignores the order)
    sets = re.findall(r"\s*<ItemSet\b[^>]*[^/]>.*?</ItemSet>", xml, re.S)
    for s in sets:
        xml = xml.replace(s, "", 1)
    xml = xml.replace("</Items>", "".join(sets) + "\n</Items>", 1)
    build = build_element(xml)
    return re.sub(r"<Build .*?</Build>|<Build [^>]*/>", lambda _: build, xml, count=1, flags=re.S)


def pack(xml):
    return base64.urlsafe_b64encode(zlib.compress(xml.encode(), 9)).decode()


def request(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    for wait in (30, 60, 120, 0):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode().strip()
        except urllib.error.HTTPError as e:
            if e.code != 429 or not wait:  # 429 = pobb.in allows only a few uploads a minute
                raise SystemExit("pobb.in answered %d: %s" % (e.code, e.read().decode()[:300]))
        time.sleep(wait)


def stored(link):
    """The build a pobb.in link holds, read from the address Path of Building imports from."""
    return unpack(request(link.replace("pobb.in/", "pobb.in/pob/")))


def link_for(code, old):
    xml = public_xml(code)
    if old and stored(old) == xml:
        return old
    key = request("https://pobb.in/pob/", pack(xml).encode())
    if not re.fullmatch(r"[\w-]+", key):
        raise SystemExit("unexpected answer from pobb.in: " + key[:200])
    link = "https://pobb.in/" + key
    if stored(link) != xml:
        raise SystemExit(link + " does not hold the build that was uploaded")
    return link


def main(out):
    js = open(out + "/data.js", encoding="utf-8").read()
    codes = json.loads(re.search(r"const CODES=(\[.*?\]);", js, re.S).group(1))
    allcode = json.loads(re.search(r"const ALLCODE=(\".*?\");", js, re.S).group(1))
    path = out + "/pobbin.js"
    old = {}
    if os.path.exists(path):
        old = json.loads(re.search(r"const PBIN=(\{.*?\});", open(path, encoding="utf-8").read(), re.S).group(1))
    links = dict(old)
    for key, code in [("all", allcode)] + [(str(i), c) for i, c in enumerate(codes)]:
        links[key] = link_for(code, old.get(key))
        with open(path, "w", encoding="utf-8") as f:  # saved after each upload, so a stopped run can go on
            f.write("// pobb.in links for the PoB codes (index = stage, \"all\" = every stage). Made by pob/make_pobbin.py.\nconst PBIN="
                    + json.dumps(links) + ";\n")
    print(json.dumps(links, indent=1))


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
