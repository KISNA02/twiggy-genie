import base64
import lzma
import runpy
from collections import deque
from pathlib import Path

import pytest

from backend.app import config, main
from backend.app.services.guardrails import Problem
from scripts import catalogue, seed


def test_preview_keys_rotate_without_weakening_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "preview")
    monkeypatch.setenv("JWT_SECRET", "")
    settings = Path(config.__file__)
    first = runpy.run_path(str(settings))
    second = runpy.run_path(str(settings))
    assert first["PROD"] and first["PREVIEW"]
    assert len(first["SECRET"]) >= 32 and first["SECRET"] != second["SECRET"]
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        runpy.run_path(str(settings))


def test_private_catalogue_bootstrap(base, tmp_path, monkeypatch, capsys):
    encoded = catalogue.pack(config.DATA)
    assert catalogue.unpack(encoded) == catalogue.read_files(config.DATA)
    monkeypatch.setenv("TWIGGY_CATALOGUE_XZ", encoded)
    monkeypatch.setattr(seed, "DATA", tmp_path)
    seed.seed()
    seed.seed()
    assert not list(tmp_path.iterdir())
    assert encoded not in capsys.readouterr().out
    with pytest.raises(ValueError, match="Choose either"):
        seed.seed(Path("other.zip"))


@pytest.mark.parametrize(
    "value",
    [
        "bad input",
        base64.b64encode(b"plain text").decode(),
        base64.b64encode(lzma.compress(b"{}")).decode(),
        base64.b64encode(lzma.compress(b"{}") + b"extra").decode(),
    ],
)
def test_reject_bad_config_without_echoing_input(value):
    with pytest.raises(ValueError, match="Invalid private catalogue") as error:
        catalogue.unpack(value)
    assert value not in str(error.value)


def test_demo_limit_recovers(monkeypatch):
    monkeypatch.setattr(config, "PROD", True)
    monkeypatch.setattr(main, "demo_requests", deque())
    monkeypatch.setattr(main, "monotonic", lambda: 20)
    for _ in range(120):
        main.limit_demo_requests()
    with pytest.raises(Problem) as error:
        main.limit_demo_requests()
    assert error.value.status == 429
    monkeypatch.setattr(main, "monotonic", lambda: 80)
    main.limit_demo_requests()
    assert len(main.demo_requests) == 1


def test_password_slots_are_released():
    from contextlib import contextmanager

    slot = contextmanager(main.password_slot)
    with slot(), slot():
        with pytest.raises(Problem) as error, slot():
            pytest.fail("Third simultaneous hash was accepted")
        assert error.value.status == 429
    with slot(), slot():
        pass
