@echo off
cd /d "%~dp0"
if not exist omniagent.pid (echo OmniAgent is not running. & exit /b 0)
set /p PID=<omniagent.pid
taskkill /PID %PID% /T /F >nul 2>nul && echo OmniAgent stopped. || echo Process %PID% was not running.
del omniagent.pid
