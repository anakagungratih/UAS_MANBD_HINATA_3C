"""CRUD collection MongoDB: laporan."""

from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument

from app.auth import khusus_admin, pastikan_pemilik, user_login
from app.database import get_mongo, utc_now
from app.models import User
from app.routers.forum import ambil_dokumen, keluar
from app.schemas import LaporanCreate, LaporanUpdate

router = APIRouter(tags=["Laporan"])


@router.get("/laporan")
def daftar_laporan(status: str | None = None, mongo=Depends(get_mongo), _: User = Depends(khusus_admin)):
    return [keluar(d) for d in mongo.laporan.find({"status": status} if status else {}).sort("created_at", -1)]


@router.get("/laporan/{id_laporan}")
def detail_laporan(id_laporan: str, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    dok = ambil_dokumen(mongo.laporan, id_laporan)
    pastikan_pemilik(saya, dok["id_pelapor"])
    return keluar(dok)


@router.post("/laporan", status_code=201)
def buat_laporan(data: LaporanCreate, mongo=Depends(get_mongo), saya: User = Depends(user_login)):
    target = ambil_dokumen(mongo[data.target_tipe], data.target_id)
    if target["penulis"]["id_user"] == saya.id_user:
        raise HTTPException(400, "Tidak bisa melaporkan konten sendiri")
    dok = {
        "id_pelapor": saya.id_user,
        "target_tipe": data.target_tipe,
        "target_id": target["_id"],
        "alasan": data.alasan,
        "keterangan": data.keterangan,
        "status": "menunggu",
        "id_peninjau": None,
        "ditinjau_at": None,
        "created_at": utc_now(),
    }
    mongo.laporan.insert_one(dok)
    return keluar(dok)


@router.put("/laporan/{id_laporan}")
def tinjau_laporan(
    id_laporan: str, data: LaporanUpdate, mongo=Depends(get_mongo), admin: User = Depends(khusus_admin)
):
    """Admin menerima atau menolak laporan. Konten dihapus terpisah lewat DELETE bila perlu."""
    dok = ambil_dokumen(mongo.laporan, id_laporan)
    ditinjau = data.status != "menunggu"
    return keluar(mongo.laporan.find_one_and_update(
        {"_id": dok["_id"]},
        {"$set": {
            "status": data.status,
            "id_peninjau": admin.id_user if ditinjau else None,
            "ditinjau_at": utc_now() if ditinjau else None,
        }},
        return_document=ReturnDocument.AFTER,
    ))


@router.delete("/laporan/{id_laporan}")
def hapus_laporan(id_laporan: str, mongo=Depends(get_mongo), _: User = Depends(khusus_admin)):
    dok = ambil_dokumen(mongo.laporan, id_laporan)
    mongo.laporan.delete_one({"_id": dok["_id"]})
    return {"pesan": "Laporan dihapus"}
