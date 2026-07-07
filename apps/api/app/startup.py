from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.db import SessionLocal, engine
from app.models import DEFAULT_USER_ID, Base, User


def ensure_default_user(db: Session) -> None:
    if db.get(User, DEFAULT_USER_ID) is None:
        db.add(User(id=DEFAULT_USER_ID))
        db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_default_user(db)
    finally:
        db.close()
    yield


def get_default_user_id() -> str:
    return str(DEFAULT_USER_ID)
