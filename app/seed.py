import hashlib

from sqlalchemy import select, func

from app.database import Base, engine, SessionLocal
from app.models.users import Users
from app.models.sessions import Sessions
from app.models.customers import Customers
from app.models.etl_run import EtlRun


USERS = {
    ("admin", hashlib.sha256("12345".encode()).hexdigest(), "admin"),
    ("moderator", hashlib.sha256("qwerty".encode()).hexdigest(), "moderator"),
    ("user", hashlib.sha256("asdfg".encode()).hexdigest(), "user"),
}

def init_db():
    Base.metadata.create_all(bind=engine, tables=[Users.__table__, Sessions.__table__, Customers.__table__, EtlRun.__table__])

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Users)) == 0:
            for username, password, role in USERS:
                db.add(Users(username=username, password=password, role=role))
            
            db.commit()
            