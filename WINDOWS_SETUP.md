# Windows CMD setup

Install Python 3.12 with the Python launcher and Node.js 24 with npm. Extract the ZIP into a short writable path. Use Command Prompt in the folder containing `run.cmd`.

```bat
py -3.12 --version
node --version
npm --version
run.cmd
```

The private copy includes the required JSON files. On a clean source-only checkout, pass the organizer file path.

```bat
run.cmd "%USERPROFILE%\Downloads\1797832421911-twiggy_genie_v1.zip"
```

The launcher creates a virtual environment, installs dependencies, creates a local secret if needed, builds the UI, imports the data and starts the server. The first install needs internet access. Open http://127.0.0.1:8000 and choose **Try a demo**. Keep CMD open. Ctrl+C stops it.

For the private archive with built frontend assets, a shorter Python-only path is available.

```bat
run-prebuilt.cmd
```

If the port is busy, set `PORT=8123` in the local .env and browse to port 8123. Pass the matching URL to test commands. Do not replace an existing signing key or database. The application creates missing tables automatically. For a fresh demo identity use Try a demo again. For an account you can reopen, use Sign up with a fictional delivery address.

For verification, open a second CMD in the same folder.

```bat
call .venv\Scripts\activate.bat
python -m pytest -q backend\tests
python -m scripts.smoke_test --order
python -m evals.run_evals
python -m evals.advanced
```

These launch instructions were reviewed on Linux. Windows itself has not been tested.
