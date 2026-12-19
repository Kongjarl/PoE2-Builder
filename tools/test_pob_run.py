import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pob_run import calc

ONE = "/mnt/project-files/builds/infernal-army-v1.0/pob/Infernal-Army-1.0-OneButton.xml"

def test_infernal_06():
    out = calc(ONE, spec=6, itemset=6, skillset=6, config=6)
    assert abs(out["FullDPS"] - 149800) / 149800 < 0.01, out
    assert out["Life"] > 1000
