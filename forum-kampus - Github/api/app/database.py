"""Koneksi MySQL (SQLAlchemy) dan MongoDB (PyMongo). Semua waktu disimpan dalam UTC."""

import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root@127.0.0.1:3306/db_forum_sql?charset=utf8mb4")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "db_forum_nosql")

engine = create_engine(
    DATABASE_URL, pool_pre_ping=True, connect_args={"init_command": "SET time_zone = '+00:00'"}
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
mongo = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)[MONGO_DB_NAME]


class Base(DeclarativeBase):
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_sql():
    """Satu sesi MySQL untuk setiap request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_mongo():
    return mongo
