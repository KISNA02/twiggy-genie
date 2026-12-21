"""Idempotent, additive migration. The application also runs this at startup."""

from backend.app.database import engine
from backend.app.models import Taste, MealPlan


def upgrade():
    for table in (Taste.__table__, MealPlan.__table__):
        table.create(engine, checkfirst=True)


if __name__ == "__main__":
    upgrade()
