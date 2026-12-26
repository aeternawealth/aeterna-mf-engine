# When a fund house is missing: the office computer

GitHub collects the portfolios itself. A few fund houses refuse its servers but answer an ordinary computer in India. From the
12th the "Fund portfolios" run on GitHub turns red and names them. Then, on the office computer:

1. Open the engine folder (on the office computer: `C:\Claude Data\MF Data\Aeterna`), then the `tools` folder in it.
2. Double-click `pc_download.bat` and wait: it collects whatever is missing and uploads it (up to ten minutes).
3. The last line should start with "Done". If it says "UPLOAD FAILED", do what that line says and double-click again.
4. If a fund house still fails, download its monthly portfolio from its website by hand and put the file in
   `data\holdings_inbox\2026-11\WhiteOak Capital\` (the month, then the fund house's name; make the folders if needed).
5. Double-click `pc_download.bat` again. GitHub uses it at its next run, three times a day.

## First time on a new computer

Install Python 3.12 from python.org (tick "Add python.exe to PATH") and Git from git-scm.com, open Command Prompt and run:

```
cd %USERPROFILE%
git clone https://github.com/aeternawealth/aeterna-mf-engine.git
cd aeterna-mf-engine
python -m venv .venv
tools\pc_download.bat
```

The computer already set up has a monthly task, "Aeterna portfolio download"; it runs the same file and can stay.
