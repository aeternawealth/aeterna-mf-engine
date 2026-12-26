@echo off
REM The office command (PC_SETUP.md): double-click, or let Task Scheduler start it.
cd /d "%~dp0\.."
if exist .venv\Scripts\python.exe (set PY=.venv\Scripts\python.exe) else (set PY=python)
git pull --rebase --autostash origin main
%PY% -m pip install -q -r requirements.txt
%PY% tools\pc_download.py %* > pc_download.log 2>&1
type pc_download.log
