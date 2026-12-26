"""Monthly portfolio downloaders and sheet parser, one small file per fund house (amcs/).

Copied from https://github.com/captn3m0/india-mutual-funds-info (src/portfolio at commit f947924836d6, 25 Dec
2026), copyright Abhay Rana, MIT License (LICENSE in this folder, THIRD_PARTY_NOTICES.md), except:
- amcs/axis.py, sbi.py, hdfc.py and canararobeco.py list the newest month first, so we can stop at the month we want;
- amcs/bandhan.py reads the per-scheme files of every month since 2021, not only to December 2024;
- amcs/carnelian.py goes by the name the page gives a file, and amcs/lakshya.py by a file's first bytes: both missed files that were there;
- amcs/ilfs.py left out (infrastructure debt funds);
- amcs/choice.py is ours, in the same form (the project does not cover Choice).
Each file asks the fund house's own public disclosure page, or the endpoint that page uses, which files it has. The copy is
ours to run and fix: nothing here depends on the project carrying on. To take a later fix: read the upstream diff, copy the
changed files, change the commit in the headers. engine/portfolios.py runs them.
"""
