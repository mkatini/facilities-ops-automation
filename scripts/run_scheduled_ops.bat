@echo off
REM Automated Facilities Triage & Contract Watchdog Runner
REM Schedule this file in Windows Task Scheduler (e.g., every 15 minutes)

cd /d "%~dp0\.."
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"

python main.py --mode all --send-live