"""Ours, not part of the copied project: Choice's monthly-portfolio page lists every scheme with its reports by date."""
from ..base import Disclosure

AMC = "Choice Mutual Fund"
SLUG = "choice"
API = "https://choicemf.com/api/monthly-portfolio-report/portfolio-website-list"
FILES = "https://doc.choicemf.com/"


def list_disclosures(session):
    r = session.post(API, json={}, headers={"Referer": "https://choicemf.com/disclosures/monthly-portfolio"}, timeout=60)
    r.raise_for_status()
    for scheme in (r.json().get("body") or {}).get("data") or []:
        for rep in scheme.get("reports") or []:
            if rep.get("report_date") and rep.get("file_path"):
                yield Disclosure(amc=SLUG, period=str(rep["report_date"])[:7], url=FILES + rep["file_path"].lstrip("/"),
                                 scheme=scheme.get("scheme_name") or "")
