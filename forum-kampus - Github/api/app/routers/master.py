"""CRUD 3 tabel MySQL: users, tag, komunitas."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import hash_password, khusus_admin, pastikan_pemilik, user_login
from app.database import get_mongo, get_sql
from app.models import Komunitas, Tag, User
from app.schemas import (
    KomunitasCreate, KomunitasOut, KomunitasUpdate, TagCreate, TagOut, TagUpdate, UserCreate, UserOut, UserUpdate,
)

router = APIRouter()


def ambil(db: Session, model, id_: int):
    baris = db.get(model, id_)
    if baris is None:
        raise HTTPException(404, f"{model.__name__} dengan id {id_} tidak ditemukan")
    return baris


def cek_prodi(db: Session, id_prodi: int | None) -> None:
    if id_prodi is not None and ambil(db, Tag, id_prodi).jenis != "prodi":
        raise HTTPException(400, "id_prodi harus menunjuk tag berjenis prodi")


# ---------- users ----------
def simpan_user_baru(db: Session, data, role: str) -> User:
    cek_prodi(db, data.id_prodi)
    email = data.email.lower()
    if db.query(User).filter(or_(User.email == email, User.username == data.username)).first():
        raise HTTPException(409, "Email atau username sudah dipakai")
    isi = data.model_dump(exclude={"password", "email", "role"})
    user = User(**isi, email=email, role=role, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    return user


@router.get("/users", response_model=list[UserOut], tags=["Users"])
def daftar_user(db: Session = Depends(get_sql), _: User = Depends(khusus_admin)):
    return db.query(User).order_by(User.id_user).all()


@router.get("/users/{id_user}", response_model=UserOut, tags=["Users"])
def detail_user(id_user: int, db: Session = Depends(get_sql), saya: User = Depends(user_login)):
    pastikan_pemilik(saya, id_user)
    return ambil(db, User, id_user)


@router.post("/users", response_model=UserOut, status_code=201, tags=["Users"])
def buat_user(data: UserCreate, db: Session = Depends(get_sql), _: User = Depends(khusus_admin)):
    return simpan_user_baru(db, data, role=data.role)


@router.put("/users/{id_user}", response_model=UserOut, tags=["Users"])
def ubah_user(
    id_user: int, data: UserUpdate, db: Session = Depends(get_sql),
    mongo=Depends(get_mongo), saya: User = Depends(user_login),
):
    pastikan_pemilik(saya, id_user)
    user = ambil(db, User, id_user)
    isi = data.model_dump(exclude_unset=True)
    if saya.role != "admin" and {"role", "status"} & isi.keys():
        raise HTTPException(403, "Hanya admin yang boleh mengubah role dan status")
    cek_prodi(db, isi.get("id_prodi"))
    if "password" in isi:
        user.password_hash = hash_password(isi.pop("password"))
    if "email" in isi:
        isi["email"] = isi["email"].lower()
    for kolom, nilai in isi.items():
        setattr(user, kolom, nilai)
    db.commit()
    if {"nama", "username"} & isi.keys():
        # Samakan salinan nama penulis yang tersimpan di MongoDB
        for koleksi in (mongo.pertanyaan, mongo.jawaban):
            koleksi.update_many(
                {"penulis.id_user": id_user},
                {"$set": {"penulis.nama": user.nama, "penulis.username": user.username}},
            )
            koleksi.update_many(
                {"komentar.penulis.id_user": id_user},
                {"$set": {"komentar.$[k].penulis.nama": user.nama, "komentar.$[k].penulis.username": user.username}},
                array_filters=[{"k.penulis.id_user": id_user}],
            )
    return user


@router.delete("/users/{id_user}", tags=["Users"])
def hapus_user(
    id_user: int, db: Session = Depends(get_sql), mongo=Depends(get_mongo), admin: User = Depends(khusus_admin)
):
    user = ambil(db, User, id_user)
    if id_user == admin.id_user:
        raise HTTPException(409, "Admin tidak bisa menghapus akunnya sendiri")
    punya_konten = (
        db.query(Komunitas).filter_by(id_pembuat=id_user).first()
        or any(
            k.find_one({"$or": [
                {"penulis.id_user": id_user}, {"komentar.penulis.id_user": id_user}, {"votes.id_user": id_user}
            ]})
            for k in (mongo.pertanyaan, mongo.jawaban)
        )
        or mongo.laporan.find_one({"$or": [{"id_pelapor": id_user}, {"id_peninjau": id_user}]})
    )
    if punya_konten:
        raise HTTPException(409, "User masih punya komunitas atau data di MongoDB. Ubah status menjadi nonaktif saja")
    db.delete(user)
    db.commit()
    return {"pesan": "User dihapus"}


# ---------- tag ----------
def cek_induk(db: Session, id_tag: int | None, id_induk: int | None) -> None:
    """Pastikan tag induk ada dan tidak membentuk lingkaran."""
    while id_induk is not None:
        if id_induk == id_tag:
            raise HTTPException(400, "Tag tidak boleh menjadi induk bagi dirinya sendiri")
        id_induk = ambil(db, Tag, id_induk).id_induk


@router.get("/tag", response_model=list[TagOut], tags=["Tag"])
def daftar_tag(jenis: str | None = None, db: Session = Depends(get_sql)):
    query = db.query(Tag).order_by(Tag.id_tag)
    return (query.filter_by(jenis=jenis) if jenis else query).all()


@router.get("/tag/{id_tag}", response_model=TagOut, tags=["Tag"])
def detail_tag(id_tag: int, db: Session = Depends(get_sql)):
    return ambil(db, Tag, id_tag)


@router.post("/tag", response_model=TagOut, status_code=201, tags=["Tag"])
def buat_tag(data: TagCreate, db: Session = Depends(get_sql), _: User = Depends(khusus_admin)):
    cek_induk(db, None, data.id_induk)
    tag = Tag(**data.model_dump())
    db.add(tag)
    db.commit()
    return tag


@router.put("/tag/{id_tag}", response_model=TagOut, tags=["Tag"])
def ubah_tag(
    id_tag: int, data: TagUpdate, db: Session = Depends(get_sql),
    mongo=Depends(get_mongo), _: User = Depends(khusus_admin),
):
    tag = ambil(db, Tag, id_tag)
    isi = data.model_dump(exclude_unset=True)
    cek_induk(db, id_tag, isi.get("id_induk"))
    if isi.get("jenis", "prodi") != "prodi" and db.query(User).filter_by(id_prodi=id_tag).first():
        raise HTTPException(409, "Tag masih dipakai sebagai prodi oleh user")
    for kolom, nilai in isi.items():
        setattr(tag, kolom, nilai)
    db.commit()
    if {"nama", "slug"} & isi.keys():
        mongo.pertanyaan.update_many(
            {"tags.id_tag": id_tag}, {"$set": {"tags.$.nama": tag.nama, "tags.$.slug": tag.slug}}
        )
    return tag


@router.delete("/tag/{id_tag}", tags=["Tag"])
def hapus_tag(
    id_tag: int, db: Session = Depends(get_sql), mongo=Depends(get_mongo), _: User = Depends(khusus_admin)
):
    tag = ambil(db, Tag, id_tag)
    if (
        db.query(Tag).filter_by(id_induk=id_tag).first()
        or db.query(User).filter_by(id_prodi=id_tag).first()
        or mongo.pertanyaan.find_one({"tags.id_tag": id_tag})
    ):
        raise HTTPException(409, "Tag masih dipakai oleh tag turunan, user, atau pertanyaan")
    db.delete(tag)
    db.commit()
    return {"pesan": "Tag dihapus"}


# ---------- komunitas ----------
@router.get("/komunitas", response_model=list[KomunitasOut], tags=["Komunitas"])
def daftar_komunitas(db: Session = Depends(get_sql)):
    return db.query(Komunitas).order_by(Komunitas.id_komunitas).all()


@router.get("/komunitas/{id_komunitas}", response_model=KomunitasOut, tags=["Komunitas"])
def detail_komunitas(id_komunitas: int, db: Session = Depends(get_sql)):
    return ambil(db, Komunitas, id_komunitas)


@router.post("/komunitas", response_model=KomunitasOut, status_code=201, tags=["Komunitas"])
def buat_komunitas(data: KomunitasCreate, db: Session = Depends(get_sql), saya: User = Depends(user_login)):
    komunitas = Komunitas(**data.model_dump(), id_pembuat=saya.id_user)
    db.add(komunitas)
    db.commit()
    return komunitas


@router.put("/komunitas/{id_komunitas}", response_model=KomunitasOut, tags=["Komunitas"])
def ubah_komunitas(
    id_komunitas: int, data: KomunitasUpdate, db: Session = Depends(get_sql), saya: User = Depends(user_login)
):
    komunitas = ambil(db, Komunitas, id_komunitas)
    pastikan_pemilik(saya, komunitas.id_pembuat)
    for kolom, nilai in data.model_dump(exclude_unset=True).items():
        setattr(komunitas, kolom, nilai)
    db.commit()
    return komunitas


@router.delete("/komunitas/{id_komunitas}", tags=["Komunitas"])
def hapus_komunitas(
    id_komunitas: int, db: Session = Depends(get_sql), mongo=Depends(get_mongo), saya: User = Depends(user_login)
):
    komunitas = ambil(db, Komunitas, id_komunitas)
    pastikan_pemilik(saya, komunitas.id_pembuat)
    if mongo.pertanyaan.find_one({"id_komunitas": id_komunitas}):
        raise HTTPException(409, "Komunitas masih berisi pertanyaan di MongoDB")
    db.delete(komunitas)
    db.commit()
    return {"pesan": "Komunitas dihapus"}
