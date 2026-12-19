import os, shutil
from conftest import render
from assemble import assemble
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _page(tmp, n):
    d = os.path.join(tmp, f"c{n}"); os.makedirs(d)
    js = open(os.path.join(FX, "cands3.js")).read()
    if n == 2: js += "\nCANDS.splice(2);"
    open(os.path.join(d, "cands.js"), "w").write(js)
    return assemble("candidates", d, os.path.join(tmp, f"o{n}"))


def test_three_candidates(serve, tmp_path):
    out = render(serve(_page(str(tmp_path), 3)))
    assert out["errors"] == [], out["errors"]
    t = out["text"]; tl = t.lower()
    assert "candidate a" in tl and "candidate c" in tl and "3 candidates" in t
    for v in ("56k", "90k", "2,000", "3,000", "150k", "80k"):
        assert v in t, v
    assert "Tanky bosser, max two buttons" in t and "League start, no uniques" in t


def test_two_candidates_narrow(serve, tmp_path):
    out = render(serve(_page(str(tmp_path), 2)), w=390, h=844)
    assert out["errors"] == [], out["errors"]
    tl = out["text"].lower(); assert "candidate c" not in tl and "candidate b" in tl
    assert out["scrollW"] <= out["innerW"], out


def test_two_candidates_wide(serve, tmp_path):
    out = render(serve(_page(str(tmp_path), 2)), str(tmp_path / "c2.png"))
    assert out["errors"] == [], out["errors"]
