@echo off
cd /d "%~dp0"
set ECOUNT_USE_TEST_SERVER=true
set ALERT_SCHEDULE_HOURS=10,14
"%~dp0.venv\Scripts\python.exe" "%~dp0check_inventory.py"
