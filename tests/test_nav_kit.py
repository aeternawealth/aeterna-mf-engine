"""The menu and the kit: no link to a page that is not built, every menu page registered, and pieces that keep their promises."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import kit  # noqa: E402
import nav  # noqa: E402

DIST = ROOT / "site" / "dist"


def test_every_menu_page_is_registered():
    for _, _, front, cols, _ in nav.MENU:
        for p in (front, *(p for _, _, ps in cols for p in ps)):
            assert p in nav.PAGES, p


@pytest.mark.skipif(not (DIST / "about" / "index.html").exists(), reason="the site is not built")
def test_the_menu_and_footer_link_only_to_real_pages():
    h = (DIST / "about" / "index.html").read_text(encoding="utf-8")
    assert "data-nav" not in h and "<!--if" not in h and "<!--hdr" not in h
    for u in re.findall(r'href="(/[^"#?]*/)"', h[:h.find("<main")] + h[h.find("<footer"):]):
        assert (DIST / u.strip("/") / "index.html").exists(), u
    assert "Mutual Fund investments are subject to market risks, read all scheme related documents carefully." in h


def test_figures_and_ledgers():
    assert kit.inr(14_000_000) == "₹1,40,00,000" and kit.words(4_760_000) == "₹47.60 lakh" and kit.inr(-500) == "−₹500"
    assert "−₹5,000" in kit.ledger([("Fee", "₹5,000", "less")]) and "−₹0" not in kit.ledger([("Fee", "₹0", "less")])


def test_side_notes_are_numbered_through_the_page():
    h = kit.reading([("a", "One", "<p>First.[[Note one.]] More.</p>"), ("b", "Two", "<p>Plain.</p><p>Second.[[Note two.]]</p>")])
    assert h.count('class="kt-note"') == 2 and 'id="n2"' in h and "[[" not in h and h.count("kt-p") == 2
