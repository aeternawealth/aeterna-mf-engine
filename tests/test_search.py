"""The search box and the name boxes find a fund however it is typed: site/search_static.js run in node on the built index."""
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "dist" / "data" / "search.json"
pytestmark = pytest.mark.skipif(not DATA.exists(), reason="site not built")

# what a person types: the fund that must stand first (its name begins so)
FIRST = {
    "axis bluechip": "Axis Large Cap", "axis blue chip fund direct growth": "Axis Large Cap", "Axis Blue-Chip": "Axis Large Cap",
    "hdfc flexicap": "HDFC Flexi Cap", "hdfc flexi-cap direct growth": "HDFC Flexi Cap", "HDFC Equity Fund": "HDFC Flexi Cap",
    "hdfc top 100": "HDFC Large Cap", "hdfc top100": "HDFC Large Cap", "hdfc midcap opportunities": "HDFC Mid Cap", "hdfc mid-cap opportunities fund": "HDFC Mid Cap",
    "hdfc small cap fund - regular plan - growth": "HDFC Small Cap", "hdfc balanced advantage plan": "HDFC Balanced Advantage", "hdfc low duration": "HDFC Ultra Short to Short Term",
    "kotak emerging equity": "Kotak Mid Cap", "kotak standard multicap": "Kotak Flexi Cap", "kotak flexicap plan growth": "Kotak Flexi Cap",
    "mirae emerging bluechip": "Mirae Asset Large & Midcap", "mirae asset emerging blue chip": "Mirae Asset Large & Midcap",
    "sbi bluechip": "SBI Large Cap", "sbi blue chip regular growth": "SBI Large Cap", "sbi magnum midcap": "SBI Midcap", "sbi smallcap": "SBI Small Cap", "sbi low duration": "SBI Ultra Short to Short Term",
    "icici pru bluechip": "ICICI Prudential Large Cap", "icici prudential blue chip fund": "ICICI Prudential Large Cap", "icici value discovery": "ICICI Prudential Value",
    "canara emerging equities": "Canara Robeco Large and Mid Cap", "idfc sterling value": "Bandhan Value", "bandhan sterling": "Bandhan Value",
    "reliance small cap": "Nippon India Small Cap", "reliance growth fund": "Nippon India Growth", "nippon smallcap": "Nippon India Small Cap",
    "axis long term equity": "Axis ELSS", "ppfas": "Parag Parikh Flexi Cap", "parag parikh flexicap": "Parag Parikh Flexi Cap", "parag parekh flexi cap": "Parag Parikh Flexi Cap",
    "dsp midcap": "DSP Midcap", "absl frontline equity": "Aditya Birla Sun Life Large Cap", "aditya birla frontline equity": "Aditya Birla Sun Life Large Cap",
    "franklin prima": "Franklin India Mid Cap", "franklin bluechip": "Franklin India Large Cap", "uti mastershare": "UTI Large Cap",
    "l&t midcap": "HSBC Midcap", "L & T emerging businesses": "HSBC Small Cap", "dhfl pramerica midcap": "PGIM India Midcap", "quant smallcap": "Quant Small Cap",
    "motilal midcap": "Motilal Oswal Midcap", "tata digital": "Tata Digital India", "invesco contra": "Invesco India Contra",
}
# an old kind of fund: every fund found is of this kind today
KINDS = {"low duration": "ultra short to short term", "banking and psu": "banking and PSU"}
# no such fund: that house's own are shown instead
HOUSE = {"hdfc xyz": "HDFC", "sbi abcdef": "SBI", "uti moonshot fund": "UTI"}


@pytest.fixture(scope="module")
def found():
    asked = [*FIRST, *KINDS, *HOUSE, "zzzz"]
    js = ("global.window={};global.document={};global.location={search:''};const fs=require('fs');(0,eval)(fs.readFileSync('site/search_static.js','utf8'));"
          "const d=JSON.parse(fs.readFileSync('site/dist/data/search.json','utf8'));aeFind=window.aeFind;aeFind.ready(d);"
          "process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(q=>{const r=aeFind.find(d,q);return{from:r.from,f:r.f.map(x=>[x[0],x[1],x[2]])}})))")
    r = subprocess.run(["node", "-e", js], input=json.dumps(asked), capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return dict(zip(asked, json.loads(r.stdout)))


@pytest.mark.parametrize("typed", FIRST)
def test_the_fund_meant_stands_first(found, typed):
    r = found[typed]
    assert not r["from"] and r["f"] and r["f"][0][0].lower().startswith(FIRST[typed].lower()), [f[0] for f in r["f"][:4]]


@pytest.mark.parametrize("typed", KINDS)
def test_an_old_kind_finds_the_kind_it_became(found, typed):
    assert len(found[typed]["f"]) > 10 and {f[1].lower() for f in found[typed]["f"]} == {KINDS[typed].lower()}


@pytest.mark.parametrize("typed", HOUSE)
def test_an_unknown_fund_shows_its_house(found, typed):
    r = found[typed]
    assert r["from"].startswith(HOUSE[typed]) and r["f"] and {f[2] for f in r["f"]} == {r["from"]}


def test_nonsense_finds_nothing(found):
    assert not found["zzzz"]["f"] and len(FIRST) >= 40
