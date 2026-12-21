import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import pytest

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + (Path(tmp.name) / "test.db").as_posix(),
    ENABLE_EVAL="true",
    AI_PROVIDER="demo",
    APP_ENV="test",
    STATUS_SECONDS="0,5,15,35,60",
)
from scripts.seed import seed


@pytest.fixture(scope="session")
def base():
    seed()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = str(s.getsockname()[1])
    url = "http://127.0.0.1:" + port
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app.main:app",
            "--port",
            port,
            "--no-access-log",
        ],
        env=os.environ | {"PORT": port},
    )
    try:
        for _ in range(120):
            try:
                if httpx.get(url + "/api/health", trust_env=False).is_success:
                    break
            except httpx.ConnectError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Test server failed to start")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture
def account(base):
    clients = []

    def make(**kw):
        c = httpx.Client(base_url=base, timeout=20, trust_env=False)
        clients.append(c)
        token = c.post("/api/eval/token", json=kw).raise_for_status().json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        return c

    yield make
    for c in clients:
        c.close()


@pytest.fixture
def api(account):
    return account()
