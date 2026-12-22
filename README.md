# Forum Kampus: API Forum Diskusi Mahasiswa

Proyek UAS Manajemen Basis Data, Kelompok Hinata, Kelas 3C.

Forum Kampus adalah RESTful API untuk forum diskusi kampus. Mahasiswa bisa bertanya, menjawab, berkomentar, memberi vote, dan melaporkan konten yang tidak sesuai. Proyek ini memakai dua database sekaligus: **MySQL** untuk data master dan **MongoDB** untuk konten forum.

## Anggota Kelompok

| Nama | NIM | Peran |
|---|---|---|
| Anak Agung Ratih Hardi Maheswari | 2515091021 | Ketua, materi, model data, database SQL dan NoSQL, API login |
| Kadek Wisnu Variandika | 2515091037 | API tag, penjelasan alur kode |
| I Wayan Adhi Dhananjaya | 2515091121 | API users dan komunitas |
| Putu Nova Restiawan | 2515091137 | API laporan, editor video |
| I Gusti Putu Marlo Ardika Yudha | 2515091139 | API pertanyaan |
| I Dewa Gde Surya Palguna | 2515091148 | API jawaban dan vote |

## Teknologi

| Bagian | Yang dipakai |
|---|---|
| API | Python, FastAPI |
| Database SQL | MySQL 8 (Laragon), dilihat dengan DBeaver |
| Database NoSQL | MongoDB, dilihat dengan MongoDB Compass |
| Pengujian | Bruno |

## Arsitektur

```mermaid
flowchart LR
    Bruno["Bruno"] -->|"request"| API["API FastAPI (port 8000)"]
    API --> MySQL["MySQL: db_forum_sql (tag, users, komunitas)"]
    API --> Mongo["MongoDB: db_forum_nosql (pertanyaan, jawaban, laporan)"]
```

- **MySQL** menyimpan data yang strukturnya tetap dan saling berelasi.
- **MongoDB** menyimpan konten yang bersarang. Komentar tersimpan di dalam pertanyaan dan jawaban, sedangkan vote tersimpan di dalam jawaban.

## Relasi Data

```mermaid
erDiagram
    tag ||--o{ tag : "id_induk"
    tag |o--o{ users : "id_prodi"
    users ||--o{ komunitas : "id_pembuat"
    users ||..o{ pertanyaan : "penulis.id_user"
    komunitas |o..o{ pertanyaan : "id_komunitas"
    tag }o..o{ pertanyaan : "tags.id_tag"
    pertanyaan ||..o{ jawaban : "id_pertanyaan"
    pertanyaan |o..o{ laporan : "target_id"
    jawaban |o..o{ laporan : "target_id"
```

Garis utuh adalah foreign key di MySQL. Garis putus-putus adalah hubungan lewat ID yang diperiksa oleh API, karena MongoDB tidak bisa memakai foreign key ke MySQL. Contohnya, tag di MySQL tidak bisa dihapus selama masih dipakai pertanyaan di MongoDB.

## Alur Aplikasi

1. Admin mengelola tag dan pengguna.
2. Mahasiswa membuat komunitas, lalu mengajukan pertanyaan.
3. Mahasiswa lain menjawab dan berkomentar.
4. Jawaban diberi vote, lalu penanya memilih jawaban terbaik.
5. Konten yang tidak sesuai dilaporkan, lalu ditinjau admin.

## Daftar Endpoint (41)

| Kelompok | Database | Endpoint |
|---|---|---|
| Sistem dan login | MySQL | `GET /health`, `POST /auth/register`, `POST /auth/login`, `GET /me` |
| Tag | MySQL | `GET /tag`, `GET /tag/{id}`, `POST /tag`, `PUT /tag/{id}`, `DELETE /tag/{id}` |
| Users | MySQL | `GET /users`, `GET /users/{id}`, `POST /users`, `PUT /users/{id}`, `DELETE /users/{id}` |
| Komunitas | MySQL | `GET /komunitas`, `GET /komunitas/{id}`, `POST /komunitas`, `PUT /komunitas/{id}`, `DELETE /komunitas/{id}` |
| Pertanyaan | MongoDB | `GET /pertanyaan`, `GET /pertanyaan/{id}`, `POST /pertanyaan`, `PUT /pertanyaan/{id}`, `DELETE /pertanyaan/{id}` |
| Jawaban | MongoDB | `GET /pertanyaan/{id}/jawaban`, `GET /jawaban/{id}`, `POST /pertanyaan/{id}/jawaban`, `PUT /jawaban/{id}`, `DELETE /jawaban/{id}`, `PATCH /jawaban/{id}/terbaik` |
| Vote | MongoDB | `PUT /jawaban/{id}/vote`, `DELETE /jawaban/{id}/vote` |
| Komentar | MongoDB | `POST /pertanyaan/{id}/komentar`, `DELETE /pertanyaan/{id}/komentar/{id_komentar}`, `POST /jawaban/{id}/komentar`, `DELETE /jawaban/{id}/komentar/{id_komentar}` |
| Laporan | MongoDB | `GET /laporan`, `GET /laporan/{id}`, `POST /laporan`, `PUT /laporan/{id}`, `DELETE /laporan/{id}` |

## Cara Menjalankan

Yang perlu terpasang: Python 3.12 atau lebih baru, Laragon (MySQL 8), DBeaver, MongoDB Community Server, mongosh, dan Bruno. Semua file di bawah ini ada di folder `forum-kampus - Github`.

1. **MySQL:** nyalakan Laragon, buka `database/init_sql.sql` di DBeaver, lalu jalankan dengan `Alt + X`.
2. **MongoDB:** pastikan MongoDB aktif, lalu klik dua kali `1_pasang_mongodb.bat`.
3. **API:** klik dua kali `2_jalankan_api.bat`, lalu tunggu `Application startup complete`. Dokumentasi API ada di `http://127.0.0.1:8000/docs`.
4. **Bruno:** pilih Open Collection, buka folder `bruno_collection`, lalu pilih environment `local`.

Kedua skrip database menghapus dan membuat ulang `db_forum_sql` dan `db_forum_nosql`. Jika root MySQL memakai password, buat file `api/.env` berisi:

```env
DATABASE_URL=mysql+pymysql://root:PASSWORD@127.0.0.1:3306/db_forum_sql?charset=utf8mb4
```

## Pengujian

Jalankan Runner di Bruno. Ada **52 request** untuk menguji 41 endpoint. Request berakhiran `_fail` sengaja ditolak untuk menguji validasi:

| Kode | Arti | Contoh |
|---|---|---|
| `401` | Belum login atau password salah | Login dengan password salah |
| `403` | Tidak punya hak | Mahasiswa menambah tag |
| `409` | Bentrok dengan data lain | Menghapus tag yang masih dipakai |

Akun uji, semuanya memakai password `password123`:

| Email | Peran |
|---|---|
| `admin@kampus.ac.id` | Admin |
| `made@student.kampus.ac.id` | Mahasiswa |
| `komang@student.kampus.ac.id` | Mahasiswa |
| `putu@student.kampus.ac.id` | Mahasiswa |
