"""CRUD collection MongoDB: pertanyaan dan jawaban (komentar & vote tertanam di dalamnya)."""

import re

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument
from sqlalchemy.orm import Session

from app.auth import pastikan_pemilik, user_login
from app.database import get_mongo, get_sql, utc_now
from app.models import Komunitas, Tag, User
from app.schemas import IsiIn, KomentarIn, PertanyaanCreate, PertanyaanUpdate, VoteIn

router = APIRouter()


# ---------- fungsi bantu ----------
def oid(nilai: str) -> ObjectId:
    if not ObjectId.is_valid(nilai):
        raise HTTPException(400, "Format id MongoDB tidak valid")
    return ObjectId(nilai)


def ambil_dokumen(koleksi, id_: str) -> dict:
    dok = koleksi.find_one({"_id": oid(id_)})
    if dok is None:
        raise HTTPException(404, f"{koleksi.name.capitalize()} tidak ditemukan")
    return dok


def keluar(dok: dict) -> dict:
    """Ubah dokumen MongoDB menjadi JSON: _id menjadi id, ObjectId menjadi string."""
    hasil = {}
    for kunci, nilai in dok.items():
        if isinstance(nilai, ObjectId):
            nilai = str(nilai)
        elif isinstance(nilai, list):
            nilai = [keluar(x) if isinstance(x, dict) else x for x in nilai]
        hasil["id" if kunci == "_id" else kunci] = nilai
    if "votes" in hasil:
        hasil["skor"] = sum(v["nilai"] for v in hasil.pop("votes"))
    return hasil


def penulis(user: User) -> dict:
    return {"id_user": user.id_user, "nama": user.nama, "username": user.username}


def salinan_tag(db: Session, ids: list[int]) -> list[dict]:
    ids = list(dict.fromkeys(ids))
    tags = {t.id_tag: t for t in db.query(Tag).filter(Tag.id_tag.in_(ids))}
    hilang = [i for i in ids if i not in tags]
    if hilang:
        raise HTTPException(404, f"Tag tidak ditemukan: {hilang}")
    return [{"id_tag": i, "nama": tags[i].nama, "slug": tags[i].slug} for i in ids]


def cek_komunitas(db: Session, id_komunitas: int | None) -> None:
    if id_komunitas is None:
        return
    komunitas = db.get(Komunitas, id_komunitas)
    if komunitas is None:
        raise HTTPException(404, "Komunitas tidak ditemukan")
    if komunitas.status != "aktif":
        raise HTTPException(409, "Komunitas sedang nonaktif")


def tambah_komentar(koleksi, id_: str, isi: str, user: User) -> dict:
    ambil_dokumen(koleksi, id_)
    komentar = {"_id": ObjectId(), "penulis": penulis(user), "isi": isi, "created_at": utc_now()}
    koleksi.update_one({"_id": oid(id_)}, {"$push": {"komentar": komentar}})
    return keluar(komentar)


def buang_komentar(koleksi, id_: str, id_komentar: str, user: User) -> dict:
    dok = ambil_dokumen(koleksi, id_)
    target = oid(id_komentar)
    komentar = next((k for k in dok["komentar"] if k["_id"] == target), None)
    if komentar is None:
        raise HTTPException(404, "Komentar tidak ditemukan")
    pastikan_pemilik(user, komentar["penulis"]["id_user"])
    koleksi.update_one({"_id": dok["_id"]}, {"$pull": {"komentar": {"_id": target}}})
    return {"pesan": "Komentar dihapus"}


# ---------- pertanyaan ----------
@router.get("/pertanyaan", tags=["Pertanyaan"])
def daftar_pertanyaan(
    cari: str | None = None,
    id_tag: int | None = None,
    id_komunitas: int | None = None,
    status: str | None = None,
    halaman: int = Query(1, ge=1),
    batas: int = Query(10, ge=1, le=50),
    mongo=Depends(get_mongo),
):
    saring: dict = {}
    if cari:
        saring["judul"] = {"$regex": re.escape(cari), "$options": "i"}
    if id_tag is not None:
        saring["tags.id_tag"] = id_tag
    if id_komunitas is not None:
        saring["id_komunitas"] = id_komunitas
    if status:
        saring["status"] = status
    data = mongo.pertanyaan.find(saring).sort("created_at", -1).skip((halaman - 1) * batas).limit(batas)
    return {"total": mongo.pertanyaan.count_documents(saring), "halaman": halaman, "data": [keluar(d) for d in data]}


@router.get("/pertanyaan/{id_pertanyaan}", tags=["Pertanyaan"])
def detail_pertanyaan(id_pertanyaan: str, mongo=Depends(get_mongo)):
    """Detail pertanyaan beserta jawabannya; jumlah_dilihat bertambah 1."""
    dok = mongo.pertanyaan.find_one_and_update(
        {"_id": oid(id_pertanyaan)}, {"$inc": {"jumlah_dilihat": 1}}, return_document=ReturnDocument.AFTER
    )
    if dok is None:
        raise HTTPException(404, "Pertanyaan tidak ditemukan")
    jawaban = mongo.jawaban.find({"id_pertanyaan": dok["_id"]}).sort([("is_terbaik", -1), ("created_at", 1)])
    return {**keluar(dok), "jawaban": [keluar(j) for j in jawaban]}


@router.post("/pertanyaan", status_code=201, tags=["Pertanyaan"])
def buat_pertanyaan(
    data: PertanyaanCreate, db: Session = Depends(get_sql), mongo=Depends(get_mongo), saya: User = Depends(user_login)
):
    cek_komunitas(db, data.id_komunitas)
    sekarang = utc_now()
    dok = {
        "penulis": penulis(saya),
        "id_komunitas": data.id_komunitas,
        "judul": data.judul,
        "isi": data.isi,
        "tags": salinan_tag(db, data.id_tags),
        "status": "terbuka",
        "jumlah_dilihat": 0,
        "komentar": [],
        "created_at": sekarang,
        "updated_at": sekarang,
    }
    mongo.pertanyaan.insert_one(dok)
    return keluar(dok)


@router.put("/pertanyaan/{id_pertanyaan}", tags=["Pertanyaan"])
def ubah_pertanyaan(
    id_pertanyaan: str, data: PertanyaanUpdate, db: Session = Depends(get_sql),
    mongo=Depends(get_mongo), saya: User = Depends(user_login),
):
    dok = ambil_dokumen(mongo.pertanyaan, id_pertanyaan)
    pastikan_pemilik(saya, dok["penulis"]["id_user"])
    isi = data.model_dump(exclude_unset=True)
    cek_komunitas(db, isi.get("id_komunitas"))
    if "id_tags" in isi:
        isi["tags"] = salinan_tag(db, isi.pop("id_tags"))
    isi["updated_at"] = utc_now()
    return keluar(mongo.pertanyaan.find_one_and_update(
        {"_id": dok["_id"]}, {"$set": isi}, return_document=ReturnDocument.AFTER
    ))


@router.delete("/pertanyaan/{id_pertanyaan}", tags=["Pertanyaan"])
def hapus_pertanyaan(id_pertanyaan: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    """Hapus pertanyaan beserta semua jawaban dan laporan yang terkait."""
    dok = ambil_dokumen(mongo.pertanyaan, id_pertanyaan)
    pastikan_pemilik(saya, dok["penulis"]["id_user"])
    id_jawaban = [j["_id"] for j in mongo.jawaban.find({"id_pertanyaan": dok["_id"]}, {"_id": 1})]
    mongo.laporan.delete_many({"target_id": {"$in": [dok["_id"], *id_jawaban]}})
    mongo.jawaban.delete_many({"id_pertanyaan": dok["_id"]})
    mongo.pertanyaan.delete_one({"_id": dok["_id"]})
    return {"pesan": "Pertanyaan dihapus", "jawaban_terhapus": len(id_jawaban)}


@router.post("/pertanyaan/{id_pertanyaan}/komentar", status_code=201, tags=["Komentar"])
def komentari_pertanyaan(
    id_pertanyaan: str, data: KomentarIn, mongo=Depends(get_mongo), saya: User = Depends(user_login)
):
    return tambah_komentar(mongo.pertanyaan, id_pertanyaan, data.isi, saya)


@router.delete("/pertanyaan/{id_pertanyaan}/komentar/{id_komentar}", tags=["Komentar"])
def hapus_komentar_pertanyaan(
    id_pertanyaan: str, id_komentar: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)
):
    return buang_komentar(mongo.pertanyaan, id_pertanyaan, id_komentar, saya)


# ---------- jawaban ----------
@router.get("/pertanyaan/{id_pertanyaan}/jawaban", tags=["Jawaban"])
def daftar_jawaban(id_pertanyaan: str, mongo=Depends(get_mongo)):
    dok = ambil_dokumen(mongo.pertanyaan, id_pertanyaan)
    urutan = [("is_terbaik", -1), ("created_at", 1)]
    return [keluar(j) for j in mongo.jawaban.find({"id_pertanyaan": dok["_id"]}).sort(urutan)]


@router.get("/jawaban/{id_jawaban}", tags=["Jawaban"])
def detail_jawaban(id_jawaban: str, mongo=Depends(get_mongo)):
    return keluar(ambil_dokumen(mongo.jawaban, id_jawaban))


@router.post("/pertanyaan/{id_pertanyaan}/jawaban", status_code=201, tags=["Jawaban"])
def buat_jawaban(id_pertanyaan: str, data: IsiIn, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    pertanyaan = ambil_dokumen(mongo.pertanyaan, id_pertanyaan)
    if pertanyaan["status"] == "ditutup":
        raise HTTPException(409, "Pertanyaan sudah ditutup")
    sekarang = utc_now()
    dok = {
        "id_pertanyaan": pertanyaan["_id"],
        "penulis": penulis(saya),
        "isi": data.isi,
        "is_terbaik": False,
        "votes": [],
        "komentar": [],
        "created_at": sekarang,
        "updated_at": sekarang,
    }
    mongo.jawaban.insert_one(dok)
    return keluar(dok)


@router.put("/jawaban/{id_jawaban}", tags=["Jawaban"])
def ubah_jawaban(id_jawaban: str, data: IsiIn, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    dok = ambil_dokumen(mongo.jawaban, id_jawaban)
    pastikan_pemilik(saya, dok["penulis"]["id_user"])
    return keluar(mongo.jawaban.find_one_and_update(
        {"_id": dok["_id"]},
        {"$set": {"isi": data.isi, "updated_at": utc_now()}},
        return_document=ReturnDocument.AFTER,
    ))


@router.delete("/jawaban/{id_jawaban}", tags=["Jawaban"])
def hapus_jawaban(id_jawaban: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    dok = ambil_dokumen(mongo.jawaban, id_jawaban)
    pastikan_pemilik(saya, dok["penulis"]["id_user"])
    mongo.laporan.delete_many({"target_id": dok["_id"]})
    mongo.jawaban.delete_one({"_id": dok["_id"]})
    if dok["is_terbaik"]:
        mongo.pertanyaan.update_one(
            {"_id": dok["id_pertanyaan"], "status": "terjawab"}, {"$set": {"status": "terbuka"}}
        )
    return {"pesan": "Jawaban dihapus"}


@router.patch("/jawaban/{id_jawaban}/terbaik", tags=["Jawaban"])
def pilih_terbaik(id_jawaban: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    """Penanya memilih satu jawaban terbaik; status pertanyaan menjadi terjawab."""
    dok = ambil_dokumen(mongo.jawaban, id_jawaban)
    pertanyaan = ambil_dokumen(mongo.pertanyaan, str(dok["id_pertanyaan"]))
    pastikan_pemilik(saya, pertanyaan["penulis"]["id_user"])
    mongo.jawaban.update_many({"id_pertanyaan": pertanyaan["_id"]}, {"$set": {"is_terbaik": False}})
    mongo.pertanyaan.update_one({"_id": pertanyaan["_id"]}, {"$set": {"status": "terjawab"}})
    return keluar(mongo.jawaban.find_one_and_update(
        {"_id": dok["_id"]}, {"$set": {"is_terbaik": True}}, return_document=ReturnDocument.AFTER
    ))


@router.put("/jawaban/{id_jawaban}/vote", tags=["Vote"])
def beri_vote(id_jawaban: str, data: VoteIn, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    """Vote naik (1) atau turun (-1). Vote ulang mengganti vote sebelumnya."""
    dok = ambil_dokumen(mongo.jawaban, id_jawaban)
    if dok["penulis"]["id_user"] == saya.id_user:
        raise HTTPException(403, "Tidak boleh memberi vote pada jawaban sendiri")
    lain = {"$filter": {"input": "$votes", "cond": {"$ne": ["$$this.id_user", saya.id_user]}}}
    baru = [{"id_user": saya.id_user, "nilai": data.nilai}]
    return keluar(mongo.jawaban.find_one_and_update(
        {"_id": dok["_id"]},
        [{"$set": {"votes": {"$concatArrays": [lain, baru]}}}],
        return_document=ReturnDocument.AFTER,
    ))


@router.delete("/jawaban/{id_jawaban}/vote", tags=["Vote"])
def batalkan_vote(id_jawaban: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    hasil = mongo.jawaban.update_one(
        {"_id": oid(id_jawaban), "votes.id_user": saya.id_user}, {"$pull": {"votes": {"id_user": saya.id_user}}}
    )
    if hasil.matched_count == 0:
        raise HTTPException(404, "Vote tidak ditemukan")
    return {"pesan": "Vote dibatalkan"}


@router.post("/jawaban/{id_jawaban}/komentar", status_code=201, tags=["Komentar"])
def komentari_jawaban(id_jawaban: str, data: KomentarIn, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    return tambah_komentar(mongo.jawaban, id_jawaban, data.isi, saya)


@router.delete("/jawaban/{id_jawaban}/komentar/{id_komentar}", tags=["Komentar"])
def hapus_komentar_jawaban(
    id_jawaban: str, id_komentar: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)
):
    return buang_komentar(mongo.jawaban, id_jawaban, id_komentar, saya)
