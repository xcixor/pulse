from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import County

KENYA_COUNTIES = [
    ("BAR", "Baringo"),
    ("BOM", "Bomet"),
    ("BUN", "Bungoma"),
    ("BUS", "Busia"),
    ("ELG", "Elgeyo-Marakwet"),
    ("EMB", "Embu"),
    ("GAR", "Garissa"),
    ("HOM", "Homa Bay"),
    ("ISI", "Isiolo"),
    ("KAJ", "Kajiado"),
    ("KAK", "Kakamega"),
    ("KER", "Kericho"),
    ("KIL", "Kilifi"),
    ("KIR", "Kirinyaga"),
    ("KIS", "Kisii"),
    ("KSM", "Kisumu"),
    ("KIT", "Kitui"),
    ("KWA", "Kwale"),
    ("LAI", "Laikipia"),
    ("LAM", "Lamu"),
    ("MAC", "Machakos"),
    ("MAK", "Makueni"),
    ("MAN", "Mandera"),
    ("MER", "Meru"),
    ("MIG", "Migori"),
    ("MOM", "Marsabit"),
    ("MOM2", "Narok"),  # placeholder code adjustments can be refined
    ("MOM3", "Nairobi"),
]


def seed_counties(db: Session) -> tuple[int, int]:
    inserted = 0
    skipped = 0
    existing_codes = {row[0] for row in db.execute(select(County.code))}
    for code, name in KENYA_COUNTIES:
        if code in existing_codes:
            skipped += 1
            continue
        db.add(County(code=code, name=name))
        inserted += 1
    db.commit()
    return inserted, skipped
