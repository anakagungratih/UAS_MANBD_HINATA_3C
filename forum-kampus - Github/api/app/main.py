"""API Forum Tanya Jawab Kampus: MySQL (tag, users, komunitas) + MongoDB (pertanyaan, jawaban, laporan)."""

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app import auth
from app.database import get_mongo, get_sql
from app.routers import forum, laporan, master

app = FastAPI(title="API Forum Tanya Jawab Kampus", version="1.0")
app.include_router(auth.router)
app.include_router(master.router)
app.include_router(forum.router)
app.include_router(laporan.router)


@app.exception_handler(IntegrityError)
def data_bentrok(request: Request, exc: IntegrityError):
    return JSONResponse({"detail": "Data bentrok: nilai unik sudah dipakai atau data masih terhubung"}, 409)


@app.exception_handler(DuplicateKeyError)
def data_ganda(request: Request, exc: DuplicateKeyError):
    return JSONResponse({"detail": "Data yang sama sudah ada"}, 409)


@app.exception_handler(OperationalError)
def mysql_mati(request: Request, exc: OperationalError):
    return JSONResponse({"detail": f"MySQL bermasalah: {exc.orig}"}, 503)


@app.exception_handler(PyMongoError)
def mongo_mati(request: Request, exc: PyMongoError):
    return JSONResponse({"detail": f"MongoDB bermasalah: {type(exc).__name__}"}, 503)


@app.get("/health", tags=["Health"])
def health(db=Depends(get_sql), mongo=Depends(get_mongo)):
    db.execute(text("SELECT 1"))
    mongo.command("ping")
    return {"status": "ok", "mysql": db.get_bind().url.database, "mongodb": mongo.name}
