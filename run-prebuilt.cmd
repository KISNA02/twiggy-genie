@echo off
setlocal
cd /d "%~dp0"
if not exist "frontend\dist\index.html" (
  echo Built UI missing. Use run.cmd instead.
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || exit /b 1
)
call .venv\Scripts\activate.bat || exit /b 1
python -m pip install -r backend\requirements.txt || exit /b 1
python -m scripts.configure || exit /b 1
python -m scripts.start
exit /b %errorlevel%
