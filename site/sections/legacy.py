"""The site's pages as they were before the overhaul. Each new section module replaces some of them (see __init__.py);
when nothing here is left standing, delete the call. Runs first."""
ORDER = 0
LEGACY = True


def build(B, urls):
    import company
    import legal
    import pms_records
    import records
    import tax_pages
    B.CATS = records.build(B, B.FUNDS, B.HOLD, urls, B.DATA_AS_OF, B.HISTORY, B.S / "data")
    pms_records.build(B, urls)
    company.build(B, urls, B.DATA_AS_OF, legal.texts(B.ORG))
    tax_pages.tax_pages(B, urls)
