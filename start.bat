@echo off
setlocal
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py
if "%PY%"=="" set PY=python
if not exist .env copy .env.example .env >nul
set PORT=8000
for /f "tokens=2 delims==" %%p in ('findstr /b "PORT=" .env') do for /f "tokens=1" %%q in ("%%p") do set PORT=%%q
if exist omniagent.pid (
  set /p OLDPID=<omniagent.pid
  tasklist /fi "PID eq %OLDPID%" 2>nul | find "%OLDPID%" >nul && (echo OmniAgent is already running: http://localhost:%PORT% & start http://localhost:%PORT% & exit /b 0)
)
powershell -NoProfile -Command "$a=if('%PY%' -eq 'py'){'-3 server.py'}else{'server.py'}; $p=Start-Process '%PY%' -ArgumentList $a -WorkingDirectory '%CD%' -WindowStyle Hidden -RedirectStandardOutput 'omniagent.log' -RedirectStandardError 'omniagent.err.log' -PassThru; $p.Id | Out-File -Encoding ascii omniagent.pid"
timeout /t 3 >nul
echo OmniAgent started: http://localhost:%PORT%   (if the page does not load, open omniagent.err.log)
start http://localhost:%PORT%
