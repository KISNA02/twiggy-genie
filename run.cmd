@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto failed
)
call .venv\Scripts\activate.bat || goto failed
python -m pip install -r backend\requirements.txt || goto failed
python -m scripts.configure || goto failed
if not exist "data\dishes.json" (
  if "%~1"=="" (
    echo Pass the organizer ZIP as the first argument, or place the JSON files in data.
    goto failed
  )
  python -m scripts.seed "%~1" || goto failed
)
pushd frontend
call npm ci || goto failed
call npm run build || goto failed
popd
echo Open http://127.0.0.1:8000 when the server is ready.
python -m scripts.start
exit /b %errorlevel%
:failed
echo Setup failed. Read the error above and the README troubleshooting section.
exit /b 1
