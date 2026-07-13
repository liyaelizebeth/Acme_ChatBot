from sqlalchemy import select

from app.database import SessionLocal
from app.models import Customer


def main() -> None:
    with SessionLocal() as database:
        customers = database.scalars(
            select(Customer)
        ).all()

        for customer in customers:
            print(
                customer.id,
                customer.name,
                customer.industry,
                customer.tier,
            )


if __name__ == "__main__":
    main()