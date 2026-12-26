
import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from backend.app.core.database import Base, engine, SessionLocal
from backend.app.models.entities import Restaurant, Dish


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "dataset" / "twiggy_genie_v1"


def load_json(filename):
    with open(DATA_DIR / filename, encoding="utf-8-sig") as file:
        return json.load(file)


def seed():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    Base.metadata.create_all(bind=engine)

    with SessionLocal.begin() as db:
        db.execute(
            insert(Restaurant)
            .values(restaurants)
            .on_conflict_do_nothing(index_elements=["id"])
        )

        for start in range(0, len(dishes), 250):
            batch = dishes[start:start + 250]

            db.execute(
                insert(Dish)
                .values(batch)
                .on_conflict_do_nothing(index_elements=["id"])
            )

    with SessionLocal() as db:
        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )
        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

    print("Dataset seeded successfully")
    print(f"Restaurants: {restaurant_count}")
    print(f"Dishes: {dish_count}")


if __name__ == "__main__":
    seed()
