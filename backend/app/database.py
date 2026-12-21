"""SQLite transaction boundary. Acquire the writer lock BEFORE reading a cart."""

from contextlib import contextmanager
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session
from .config import DATABASE

engine = create_engine(
    DATABASE, connect_args={"check_same_thread": False, "timeout": 15}
)


@event.listens_for(engine, "connect")
def pragmas(db, _):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")


@contextmanager
def transaction(write=False):
    with Session(engine, expire_on_commit=False) as db:
        with db.begin():
            db.execute(text("BEGIN IMMEDIATE" if write else "BEGIN"))
            yield db
