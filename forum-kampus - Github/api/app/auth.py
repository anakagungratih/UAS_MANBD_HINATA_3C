"""Hash password (scrypt), token JWT, dan pengecekan hak akses."""

import hashlib
import hmac
import os
import secrets
from datetime import timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_sql, utc_now
from app.models import User
from app.schemas import LoginIn, RegisterIn, TokenOut, UserOut

# Tanpa JWT_SECRET di api/.env, dipakai secret acak: aman, tetapi semua token hangus saat API dimulai ulang.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET di api/.env minimal 32 karakter")

bearer = HTTPBearer(auto_error=False)
router = APIRouter(tags=["Auth"])


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${_scrypt(password, salt).hex()}"


def cek_password(password: str, tersimpan: str) -> bool:
    try:
        _, salt, digest = tersimpan.split("$")
        return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)), bytes.fromhex(digest))
    except ValueError:
        return False


def user_login(
    kredensial: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_sql)
) -> User:
    """Ambil user dari header Authorization: Bearer <token>."""
    if kredensial is None:
        raise HTTPException(401, "Silakan login terlebih dahulu")
    try:
        data = jwt.decode(kredensial.credentials, JWT_SECRET, algorithms=["HS256"])
        user = db.get(User, int(data["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "Token tidak valid atau kedaluwarsa") from None
    if user is None or user.status != "aktif":
        raise HTTPException(401, "Akun tidak ditemukan atau tidak aktif")
    return user


def khusus_admin(user: User = Depends(user_login)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Hanya admin yang boleh mengakses endpoint ini")
    return user


def pastikan_pemilik(user: User, id_pemilik: int) -> None:
    """Data hanya boleh diubah oleh pemiliknya atau admin."""
    if user.role != "admin" and user.id_user != id_pemilik:
        raise HTTPException(403, "Data ini bukan milik Anda")


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_sql)):
    from app.routers.master import simpan_user_baru

    return simpan_user_baru(db, data, role="mahasiswa")


@router.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_sql)):
    user = db.query(User).filter(User.email == data.email.strip().lower()).first()
    if user is None or not cek_password(data.password, user.password_hash):
        raise HTTPException(401, "Email atau password salah")
    if user.status != "aktif":
        raise HTTPException(403, "Akun tidak aktif")
    sekarang = utc_now()
    user.last_login = sekarang.replace(tzinfo=None)
    db.commit()
    token = jwt.encode(
        {"sub": str(user.id_user), "exp": sekarang + timedelta(minutes=JWT_EXPIRE_MINUTES)},
        JWT_SECRET,
        algorithm="HS256",
    )
    return {"access_token": token, "user": user}


@router.get("/me", response_model=UserOut)
def profil_saya(user: User = Depends(user_login)):
    return user
