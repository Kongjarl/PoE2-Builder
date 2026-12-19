import os
from conftest import render
from assemble import assemble
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _page(tmp, n):
    d = os.path.join(tmp, f"l{n}"); os.makedirs(d)
    js = open(os.path.join(FX, "lib.js")).read()
    if n == 1: js += "\nLIB.splice(1);"
    open(os.path.join(d, "lib.js"), "w").write(js)
    return assemble("library", d, os.path.join(tmp, f"o{n}"))


def test_six_builds_and_request(serve, tmp_path):
    out = render(serve(_page(str(tmp_path), 6)), str(tmp_path / "lib.png"))
    assert out["errors"] == [], out["errors"]
    assert "6 builds" in out["text"] and "Build 5" in out["text"]
    assert "Waiting for your pick" in out["text"] and "Tanky bosser" in out["text"]
    assert "185k" in out["text"] and "6,104" in out["text"]


def test_one_build_no_requests_narrow(serve, tmp_path):
    out = render(serve(_page(str(tmp_path), 1)), w=390, h=844)
    assert out["errors"] == [], out["errors"]
    assert "1 build" in out["text"] and "Waiting for your pick" not in out["text"]
    assert out["scrollW"] <= out["innerW"], out
