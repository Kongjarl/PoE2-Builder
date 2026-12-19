"""Assemble a publishable page folder from a template + one build's data.

assemble(kind, data_dir, out_dir) -> out_dir
  kind "guide":      data_dir has stages.js, build.js, tree.json
  kind "candidates": data_dir has cands.js (REQ, CANDS)
  kind "library":    data_dir has lib.js (LIB)
The output folder holds index.html + data.js (+ tree.json for guides, + art/ when game_art.py ran), ready for publish_files.
An optional art.js in data_dir (from game_art.py) is appended to data.js.
"""
import html, os, re, shutil, subprocess, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "_template")
PARTS = {"guide": ["stages.js", "build.js"], "candidates": ["cands.js"], "library": ["lib.js"]}


def _meta(js_text, var):
    """Read simple string fields of a top-level object literal via node."""
    code = js_text + f";process.stdout.write(JSON.stringify({var}))"
    r = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def assemble(kind, data_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    parts = PARTS[kind] + (["art.js"] if os.path.exists(os.path.join(data_dir, "art.js")) else [])
    js = "\n".join(open(os.path.join(data_dir, p), encoding="utf-8").read() for p in parts)
    with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as f:
        f.write(js)
    page = open(os.path.join(TPL, kind, "index.html"), encoding="utf-8").read()
    var = {"guide": "BUILD", "candidates": "REQ", "library": "LIBMETA"}[kind]
    m = _meta(js, var)
    for key in ("NAME", "TITLE", "SEARCH"):
        page = page.replace("{{%s}}" % key, html.escape(str(m.get(key.lower(), "")), quote=True))
    assert "{{" not in page, re.findall(r"\{\{\w+\}\}", page)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    if os.path.isdir(os.path.join(data_dir, "art")):  # real game art from game_art.py
        shutil.rmtree(os.path.join(out_dir, "art"), ignore_errors=True)
        shutil.copytree(os.path.join(data_dir, "art"), os.path.join(out_dir, "art"))
    if kind == "guide":
        shutil.copyfile(os.path.join(data_dir, "tree.json"), os.path.join(out_dir, "tree.json"))
    return out_dir


if __name__ == "__main__":
    import sys
    print(assemble(*sys.argv[1:4]))
