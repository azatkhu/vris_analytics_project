import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customers import Customers
from app.models.etl_run import EtlRun


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "app" / "data" / "uploads"

def read_csv(path: Path) -> list[dict]:

    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

def parse_age(value: int) -> int | None:

    if value is not None:
        str_age = str(value).strip()
    else:
        str_age = "" 

    if str_age.isdigit() and 1 <= int(str_age) <= 150:
        return int(str_age)

    return None

def load_customers(
    db: Session,
    rows: list[dict],
) -> tuple[int, int]:

    existing_ids_set = set(db.scalars(select(Customers.customer_id)))
    added = 0
    rejected = 0

    for row in rows:
        cstmr_id = (row.get("customer_id") or "").strip()

        if not cstmr_id or cstmr_id in existing_ids_set:
            rejected += 1
            continue

        db.add(Customers(
            customer_id = cstmr_id,
            customer_age = parse_age(row.get("customer_age")),
            customer_city = (row.get("customer_city") or "").strip() or None,
        ))
        
        existing_ids_set.add(cstmr_id)
        added += 1

    db.commit()

    return added, rejected

def run_etl(
    db: Session,
    path: Path,
    user_id: int,
) -> EtlRun:

    run = EtlRun(source_filename=path.name, started_by_id = user_id, mode = "etl")
    db.add(run)
    db.commit()

    try: 
        rows = read_csv(path)
        a, rejected = load_customers(db, rows)
        run.status = "finished"
        run.rows_extracted = len(rows)
        run.rows_rejected = rejected
        run.finished_at = datetime.now()
        db.commit()

    except Exception as e:
        db.rollback()
        run.status = "failed"
        run.error = str(e)
        run.finished_at = datetime.now()
        db.commit()

    return run
             