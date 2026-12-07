@echo off
setlocal
cd /d "%~dp0"
echo === OmniAgent setup ===
set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" where python >nul 2>nul && set PY=python
if "%PY%"=="" (echo [ERROR] Python 3.9+ is not installed. Download it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^), then run setup.bat again. & pause & exit /b 1)
%PY% -c "import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)" || (echo [ERROR] Python 3.9 or newer is required. & %PY% --version & pause & exit /b 1)
echo Python found:
%PY% --version
echo Installing the one dependency (cryptography) ...
%PY% -m pip install -r requirements.txt || (echo [ERROR] pip install failed. Check your internet connection. & pause & exit /b 1)
if not exist .env (copy .env.example .env >nul & echo Created .env - open it in Notepad to add API keys.) else (echo .env already exists - keeping it.)
echo.
where ollama >nul 2>nul && (echo Ollama found: & ollama list) || echo Ollama not found in PATH - optional. Install from https://ollama.com for local AI.
echo.
echo Setup complete. Next: double-click start.bat
pause
