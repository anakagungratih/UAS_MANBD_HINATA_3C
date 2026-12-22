"""Validasi data masuk (request body) dan bentuk data keluar dari MySQL."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


def teks(minimal: int, maksimal: int, pattern: str | None = None):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=minimal, max_length=maksimal, pattern=pattern)
    ]


Nama = teks(3, 100)
Username = teks(3, 30, r"^[A-Za-z0-9_.]+$")
Email = teks(5, 100, r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
Password = Annotated[str, Field(min_length=6, max_length=128)]
Slug = teks(2, 150, r"^[a-z0-9]+(-[a-z0-9]+)*$")
Angkatan = Annotated[int, Field(ge=2000, le=2100)]
IdAngka = Annotated[int, Field(ge=1)]
JenisTag = Literal["fakultas", "prodi", "mata_kuliah", "topik"]
Isi = teks(1, 20000)
Judul = teks(5, 200)
DaftarTag = Annotated[list[IdAngka], Field(max_length=5)]


class UbahData(BaseModel):
    """Dasar untuk PUT: kirim hanya field yang ingin diubah."""

    _wajib_terisi: tuple[str, ...] = ()

    @model_validator(mode="after")
    def cek_isi(self):
        if not self.model_fields_set:
            raise ValueError("Isi minimal satu field yang ingin diubah")
        kosong = [f for f in self._wajib_terisi if f in self.model_fields_set and getattr(self, f) is None]
        if kosong:
            raise ValueError(f"Field tidak boleh null: {', '.join(kosong)}")
        return self


# ---------- Auth & users ----------
class LoginIn(BaseModel):
    email: str
    password: str


class RegisterIn(BaseModel):
    nama: Nama
    username: Username
    email: Email
    password: Password
    id_prodi: IdAngka | None = None
    angkatan: Angkatan | None = None
    bio: teks(0, 255) | None = None


class UserCreate(RegisterIn):
    role: Literal["admin", "mahasiswa"] = "mahasiswa"


class UserUpdate(UbahData):
    _wajib_terisi = ("nama", "username", "email", "password", "role", "status")
    nama: Nama | None = None
    username: Username | None = None
    email: Email | None = None
    password: Password | None = None
    id_prodi: IdAngka | None = None
    angkatan: Angkatan | None = None
    bio: teks(0, 255) | None = None
    foto_profil: teks(0, 255) | None = None
    role: Literal["admin", "mahasiswa"] | None = None
    status: Literal["aktif", "nonaktif", "diblokir"] | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_user: int
    nama: str
    username: str
    email: str
    id_prodi: int | None
    angkatan: int | None
    bio: str | None
    foto_profil: str | None
    role: str
    status: str
    last_login: datetime | None
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Tag ----------
class TagCreate(BaseModel):
    nama: teks(2, 100)
    slug: Slug
    jenis: JenisTag
    id_induk: IdAngka | None = None
    deskripsi: teks(0, 255) | None = None
    terverifikasi: bool = False


class TagUpdate(UbahData):
    _wajib_terisi = ("nama", "slug", "jenis", "terverifikasi")
    nama: teks(2, 100) | None = None
    slug: Slug | None = None
    jenis: JenisTag | None = None
    id_induk: IdAngka | None = None
    deskripsi: teks(0, 255) | None = None
    terverifikasi: bool | None = None


class TagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_tag: int
    nama: str
    slug: str
    jenis: str
    id_induk: int | None
    deskripsi: str | None
    terverifikasi: bool
    created_at: datetime


# ---------- Komunitas ----------
class KomunitasCreate(BaseModel):
    nama_komunitas: Nama
    deskripsi: teks(0, 5000) | None = None


class KomunitasUpdate(UbahData):
    _wajib_terisi = ("nama_komunitas", "status")
    nama_komunitas: Nama | None = None
    deskripsi: teks(0, 5000) | None = None
    status: Literal["aktif", "nonaktif"] | None = None


class KomunitasOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_komunitas: int
    nama_komunitas: str
    deskripsi: str | None
    status: str
    id_pembuat: int
    created_at: datetime
    updated_at: datetime


# ---------- MongoDB: pertanyaan, jawaban, laporan ----------
class PertanyaanCreate(BaseModel):
    judul: Judul
    isi: Isi
    id_komunitas: IdAngka | None = None
    id_tags: DaftarTag = []


class PertanyaanUpdate(UbahData):
    _wajib_terisi = ("judul", "isi", "id_tags", "status")
    judul: Judul | None = None
    isi: Isi | None = None
    id_komunitas: IdAngka | None = None
    id_tags: DaftarTag | None = None
    status: Literal["terbuka", "terjawab", "ditutup"] | None = None


class IsiIn(BaseModel):
    isi: Isi


class KomentarIn(BaseModel):
    isi: teks(1, 600)


class VoteIn(BaseModel):
    nilai: Literal[1, -1]


class LaporanCreate(BaseModel):
    target_tipe: Literal["pertanyaan", "jawaban"]
    target_id: str
    alasan: Literal["spam", "kasar", "plagiat", "tidak_relevan", "lainnya"]
    keterangan: teks(0, 255) | None = None


class LaporanUpdate(BaseModel):
    status: Literal["menunggu", "diterima", "ditolak"]
