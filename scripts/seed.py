"""Import the organizer JSON without remapping IDs or rendering catalogue text."""

import os
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from sqlalchemy import select
from backend.app.models import Base, Restaurant, Dish
from backend.app.config import DATA
from backend.app.database import engine, transaction
from scripts.catalogue import read_files, unpack


def check(ok, message):
    if not ok:
        raise ValueError(message)


def seed(archive=None):
    encoded = os.getenv("TWIGGY_CATALOGUE_XZ")
    check(
        not (encoded and archive),
        "Choose either the organizer ZIP or the private catalogue.",
    )
    if archive:
        DATA.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive) as z:
            for name in ("restaurants.json", "dishes.json", "intents.json"):
                member = z.getinfo("twiggy_genie_v1/" + name)
                check(member.file_size < 5000000, "Unexpected dataset size")
                (DATA / name).write_bytes(z.read(member))
    data = unpack(encoded) if encoded else read_files(DATA)
    restaurants, dishes = data["restaurants"], data["dishes"]
    ids = {f"R{i:03d}" for i in range(1, 121)}
    check(
        len(restaurants) == 120 and {r["id"] for r in restaurants} == ids,
        "Restaurant IDs",
    )
    check(
        {d["id"] for d in dishes} == {f"D{i:04d}" for i in range(1, 3001)}, "Dish IDs"
    )
    check(
        Counter(d["restaurant_id"] for d in dishes) == {k: 25 for k in ids},
        "Dish relationships",
    )
    Base.metadata.create_all(engine)
    with transaction(True) as db:
        for model, rows in [(Restaurant, restaurants), (Dish, dishes)]:
            existing = {obj.id: obj for obj in db.scalars(select(model))}
            for row in rows:
                check(
                    set(row) == set(model.__table__.columns.keys()),
                    "Unexpected dataset fields",
                )
                obj = existing.get(row["id"])
                if obj is None:
                    db.add(model(**row))
                else:
                    for k, v in row.items():
                        setattr(obj, k, v)
            db.flush()
            check(
                set(db.scalars(select(model.id))) == {r["id"] for r in rows},
                "Unexpected database IDs",
            )
        check(
            Counter(db.scalars(select(Dish.restaurant_id))) == {k: 25 for k in ids},
            "Invalid menu",
        )
    print("Verified 120 restaurants and 3000 dishes, 25 per restaurant.")


if __name__ == "__main__":
    seed(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
