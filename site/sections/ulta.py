"""/ulta/: the free 2027 saving calendar (PDF) from the "Mummy ka Ulta Niyam" reel. People arrive from the link in the
Instagram bio, on a phone, so the button is on the first screen. No form. Out of search and out of the menu on purpose:
it belongs to one reel (build_site.NOINDEX_PATHS). The download is counted in GA4 as calendar_download."""
import shutil

import closings
import kit as K

PDF = "ulta-calendar-2027.pdf"
GONE = {"/ulta-calendar/": "/ulta/"}
closings.NONE.add("/ulta/")


def build(B, urls):
    folder = B.DIST / "ulta"
    folder.mkdir(parents=True, exist_ok=True)
    for n in (PDF, "ulta-cover.webp"):
        shutil.copy(B.S / "sections" / n, folder / n)
    shutil.copy(B.S / "sections" / "og-ulta.png", B.DIST / "og-ulta.png")
    pdf = f"/ulta/{PDF}"
    body = (
        '<div class="wrap ul-o" lang="hi-Latn"><div class="ul-t"><h1>2027 ULTA Calendar</h1><p class="ul-n">Mummy ka Ulta Niyam</p>'
        '<p class="ul-l">Salary wale din ₹310, phir roz ₹10 kam. Saal mein ₹57,380.</p>'
        f'<a class="act ul-b" href="{pdf}">Download PDF</a>'
        '<p class="ul-m">Free. 13 pages, A4, 0.9 MB. Instagram mein na khule toh upar menu se browser mein kholo.</p></div>'
        f'<a class="ul-c" href="{pdf}"><img src="/ulta/ulta-cover.webp" width="720" height="1019" alt="Calendar ka pehla page: har mahine ka total, aur tick karne ke box"></a>'
        '<p class="ul-f">Amounts example ke liye. Ye bachat ka tareeka hai, investment advice nahi.</p></div>')
    K.put(B, urls, "/ulta/", "2027 ULTA Calendar: Mummy ka Ulta Niyam", "Salary wale din ₹310, phir roz ₹10 kam. Saal mein ₹57,380. Free calendar PDF, har din ka amount aur tick box ke saath.", body, pr="0.3", freq="yearly")
    f = B.page_file("/ulta/")
    f.write_text(f.read_text(encoding="utf-8").replace(B.SITE + "/og.png", B.SITE + "/og-ulta.png"), encoding="utf-8")
