import os, re, shutil, tempfile
from conftest import render
from assemble import assemble

B = "/mnt/project-files/builds"
OLD = B + "/infernal-army-v1.0/site"


def _norm(t):
    t = re.sub(r"All drawings on this page are original\.|Game art \(passive tree[^.]*\.", "", t)  # footer credit changed with real art
    return re.sub(r"\s+", " ", t).strip()


def _infernal(tmp):
    return assemble("guide", B + "/infernal-army", os.path.join(tmp, "ia"))


def test_infernal_parity(serve, tmp_path):
    new = _infernal(str(tmp_path))
    for hash in ("", "#overview"):
        a = render(serve(OLD), str(tmp_path / f"old{hash}.png"), hash=hash)
        b = render(serve(new), str(tmp_path / f"new{hash}.png"), hash=hash)
        assert b["errors"] == [], b["errors"]
        assert _norm(a["text"]) == _norm(b["text"])


def _fixture(tmp, edit):
    """Copy Infernal Army data, apply edit(js_stages, js_build) -> (stages, build)."""
    d = os.path.join(tmp, "fx"); shutil.copytree(B + "/infernal-army", d)
    st = open(d + "/stages.js").read(); bu = open(d + "/build.js").read()
    st, bu = edit(st, bu)
    open(d + "/stages.js", "w").write(st); open(d + "/build.js", "w").write(bu)
    return assemble("guide", d, os.path.join(tmp, "out"))


def test_four_stages(serve, tmp_path):
    def edit(st, bu):
        st += "\nS.splice(4);for(const k in IT)if(+k>=4)delete IT[k];CODES.splice(4);ROAD.splice(ROAD.findIndex(r=>+r[3]>4));"
        bu += "\nBUILD.stages.splice(4);BUILD.defaultStage=9;"
        return st, bu
    out = render(serve(_fixture(str(tmp_path), edit)), w=1440)
    assert out["errors"] == [], out["errors"]
    assert "All 4 stages in one build" in out["text"]
    assert "05" not in re.findall(r"\b0\d\b", out["text"].split("Playstyle")[0])


def test_optional_sections_missing(serve, tmp_path):
    def edit(st, bu):
        return st + "\nO.length=0;W.length=0;", bu + "\nBUILD.patch=[];BUILD.verdict=null;"
    out = render(serve(_fixture(str(tmp_path), edit)))
    assert out["errors"] == [], out["errors"]
    assert "Alternatives" not in out["text"] and "Gear priorities" not in out["text"]
    assert "1.0 changes that matter" not in out["text"]


def test_non_minion_two_buttons(serve, tmp_path):
    def edit(st, bu):
        return st, bu + "\nBUILD.buttons=2;BUILD.tags=['Path of Exile 2 · 1.0','Warrior','Melee'];"
    out = render(serve(_fixture(str(tmp_path), edit)))
    assert out["errors"] == [], out["errors"]
    assert "Buttons" in out["text"] and "Minions" not in out["text"].split("Path of Exile 2 · 1.0")[-1].split("Playstyle")[0]  # hero tags


def test_narrow_screen(serve, tmp_path):
    def edit(st, bu):
        return st, bu + "\nBUILD.name='Unreasonably Long Build Name For Narrow Screens Testing';"
    out = render(serve(_fixture(str(tmp_path), edit)), w=390, h=844)
    assert out["errors"] == [], out["errors"]
    assert out["scrollW"] <= out["innerW"], out


def test_real_art(serve, tmp_path):
    """game_art.py output: tree.json carries icon refs, items and gems point at real icons, files are shipped."""
    import json
    out = _infernal(str(tmp_path))
    t = json.load(open(os.path.join(out, "tree.json")))
    assert len(t["ic"]) == len(t["n"]) and sum(i < 0 for i in t["ic"]) < 5
    for f in ("skills.webp", "frame.webp", "class.webp", "tree-centre.webp"):
        assert os.path.getsize(os.path.join(out, "art", f)) > 1000
    js = open(os.path.join(out, "data.js")).read()
    srcs = re.findall(r'"(art/(?:items|gems)/[^"]+)"', js)
    assert len(srcs) > 50 and all(os.path.exists(os.path.join(out, s)) for s in srcs)
    r = render(serve(out))
    assert r["errors"] == [], r["errors"]
