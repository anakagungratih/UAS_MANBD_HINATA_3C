"""Model ORM untuk 3 tabel MySQL."""

from datetime import datetime

from sqlalchemy import ForeignKey, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Tag(Base):
    __tablename__ = "tag"

    id_tag: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(150), unique=True)
    jenis: Mapped[str] = mapped_column(String(15))
    id_induk: Mapped[int | None] = mapped_column(ForeignKey("tag.id_tag", ondelete="CASCADE"))
    deskripsi: Mapped[str | None] = mapped_column(String(255))
    terverifikasi: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id_user: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(100))
    username: Mapped[str] = mapped_column(String(30), unique=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    id_prodi: Mapped[int | None] = mapped_column(ForeignKey("tag.id_tag", ondelete="SET NULL"))
    angkatan: Mapped[int | None] = mapped_column(SmallInteger)
    bio: Mapped[str | None] = mapped_column(String(255))
    foto_profil: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="mahasiswa")
    status: Mapped[str] = mapped_column(String(10), default="aktif")
    last_login: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Komunitas(Base):
    __tablename__ = "komunitas"

    id_komunitas: Mapped[int] = mapped_column(primary_key=True)
    nama_komunitas: Mapped[str] = mapped_column(String(100), unique=True)
    deskripsi: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="aktif")
    id_pembuat: Mapped[int] = mapped_column(ForeignKey("users.id_user", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())
