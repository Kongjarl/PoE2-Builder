"""Run Path of Building (PoE2) headless and return its calculated numbers.

calc(xml_path, spec=None, itemset=None, skillset=None, config=None) -> dict
Loadout indexes are 1-based ids as in the XML (activeSpec, activeItemSet, ...).
Needs setup_pob.sh first (PoB in ~/pob2, LuaJIT, lua-utf8).
"""
import json, os, re, subprocess, tempfile

POB_SRC = os.path.expanduser("~/pob2/src")
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;;",
           LUA_CPATH="/usr/local/lib/lua/5.1/?.so;;")


def _set_active(xml, spec, itemset, skillset, config):
    def sub(tag, attr, val, s):
        if val is None:
            return s
        return re.sub(r'(<%s\b[^>]*\b%s=")[^"]*(")' % (tag, attr), r"\g<1>%d\2" % val, s, count=1)
    xml = sub("Tree", "activeSpec", spec, xml)
    xml = sub("Items", "activeItemSet", itemset, xml)
    xml = sub("Skills", "activeSkillSet", skillset, xml)
    xml = sub("Config", "activeConfigSet", config, xml)
    return xml


def calc(xml_path, spec=None, itemset=None, skillset=None, config=None, timeout=300):
    with open(xml_path, encoding="utf-8") as f:
        xml = _set_active(f.read(), spec, itemset, skillset, config)
    with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as t:
        t.write(xml)
    try:
        r = subprocess.run(["luajit", os.path.join(HERE, "pob_driver.lua"), t.name], cwd=POB_SRC,
                           env=ENV, capture_output=True, text=True, timeout=timeout)
    finally:
        os.unlink(t.name)
    m = re.search(r"@@JSON@@(\{.*\})", r.stdout)
    if not m:
        raise RuntimeError("PoB failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return json.loads(m.group(1))


if __name__ == "__main__":
    import sys
    print(json.dumps(calc(sys.argv[1], *[int(a) if a != "-" else None for a in sys.argv[2:]]), indent=1))
