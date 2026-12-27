"""Load restaurants and dishes from /data into the database.

Run from the backend folder:  python -m app.db.seed
Safe to run more than once (rows are upserted by id).
"""
import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db import models  # noqa: F401
from app.db.database import Base, SessionLocal, engine
from app.db.models import Dish, Restaurant

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def upsert(db, model, rows, chunk=500):
    if db.bind.dialect.name != "postgresql":  # local SQLite: simple and fast enough
        for row in rows:
            db.merge(model(**row))
        db.commit()
        return
    for i in range(0, len(rows), chunk):
        part = rows[i : i + chunk]
        stmt = insert(model).values(part)
        update_cols = {c: stmt.excluded[c] for c in part[0] if c != "id"}
        stmt = stmt.on_conflict_do_update(index_elements=["id"], set_=update_cols)
        db.execute(stmt)
    db.commit()


def ensure_menu_loaded() -> bool:
    """Seed the menu if the database has less than the dataset. Returns True if it loaded anything."""
    if not (DATA_DIR / "restaurants.json").exists():
        return False
    restaurants = json.loads((DATA_DIR / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((DATA_DIR / "dishes.json").read_text(encoding="utf-8"))
    with SessionLocal() as db:
        have_r = db.scalar(select(func.count()).select_from(Restaurant)) or 0
        have_d = db.scalar(select(func.count()).select_from(Dish)) or 0
        if have_r >= len(restaurants) and have_d >= len(dishes):
            return False
        upsert(db, Restaurant, restaurants)
        upsert(db, Dish, dishes)
    return True


def main():
    Base.metadata.create_all(bind=engine)

    restaurants = json.loads((DATA_DIR / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((DATA_DIR / "dishes.json").read_text(encoding="utf-8"))

    with SessionLocal() as db:
        upsert(db, Restaurant, restaurants)
        upsert(db, Dish, dishes)
        print("restaurants:", db.scalar(select(func.count()).select_from(Restaurant)))
        print("dishes:", db.scalar(select(func.count()).select_from(Dish)))


if __name__ == "__main__":
    main()
