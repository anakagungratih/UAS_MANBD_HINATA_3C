# UAS_MANBD_HINATA_3C

## API Forum Tanya Jawab Kampus (MySQL + MongoDB)

RESTful API FastAPI dengan dua database:

| Database | Isi |
|---|---|
| **MySQL** `db_forum_sql` (3 tabel) | `tag`, `users`, `komunitas` |
| **MongoDB** `db_forum_nosql` (3 collection) | `pertanyaan`, `jawaban`, `laporan` |

Data master yang berelasi tetap disimpan di MySQL. Konten forum disimpan di MongoDB: tag dan komentar tertanam di `pertanyaan`, vote dan komentar tertanam di `jawaban`. Karena MongoDB tidak punya foreign key ke MySQL, API yang memeriksa hubungannya (contoh: tag yang masih dipakai pertanyaan tidak bisa dihapus, `409`).

```mermaid
erDiagram
    tag ||--o{ tag : id_induk
    tag ||--o{ users : id_prodi
    users ||--o{ komunitas : id_pembuat
    users ||..o{ pertanyaan : "penulis (MongoDB)"
    komunitas ||..o{ pertanyaan : "id_komunitas (MongoDB)"
    pertanyaan ||..o{ jawaban : id_pertanyaan
    pertanyaan ||..o{ laporan : target_id
    jawaban ||..o{ laporan : target_id
```

## Menjalankan

1. **MySQL:** nyalakan MySQL di Laragon, buka `database/init_sql.sql` di DBeaver, jalankan dengan `Alt + X`.
2. **MongoDB:** pastikan service MongoDB hidup, lalu klik dua kali `1_pasang_mongodb.bat`.
3. **API:** klik dua kali `2_jalankan_api.bat`. Pertama kali akan memasang library dulu. Biarkan jendelanya terbuka. Dokumentasi: http://127.0.0.1:8000/docs
4. **Bruno:** Open Collection, pilih folder `bruno_collection`, pilih environment `local`, lalu Run.

File `api/.env` opsional. Jika root MySQL memakai password, salin `api/.env.example` menjadi `api/.env` lalu ubah `DATABASE_URL`. Tanpa `.env`, token login hangus setiap API dimulai ulang. Kedua skrip database menghapus dan membuat ulang database masing-masing, jadi bisa dipakai untuk mengulang dari awal.

Request berakhiran `_fail` memang sengaja ditolak untuk menguji validasi.

Akun (password `password123`): `admin@kampus.ac.id`, `made@student.kampus.ac.id`, `komang@student.kampus.ac.id`, `putu@student.kampus.ac.id`

## Endpoint (41)

| Kelompok | Endpoint |
|---|---|
| Sistem dan auth | `GET /health`, `POST /auth/register`, `POST /auth/login`, `GET /me` |
| Tag (MySQL) | `GET /tag`, `GET /tag/{id}`, `POST /tag`, `PUT /tag/{id}`, `DELETE /tag/{id}` |
| Users (MySQL) | `GET /users`, `GET /users/{id}`, `POST /users`, `PUT /users/{id}`, `DELETE /users/{id}` |
| Komunitas (MySQL) | `GET /komunitas`, `GET /komunitas/{id}`, `POST /komunitas`, `PUT /komunitas/{id}`, `DELETE /komunitas/{id}` |
| Pertanyaan (MongoDB) | `GET /pertanyaan`, `GET /pertanyaan/{id}`, `POST /pertanyaan`, `PUT /pertanyaan/{id}`, `DELETE /pertanyaan/{id}` |
| Jawaban (MongoDB) | `GET /pertanyaan/{id}/jawaban`, `GET /jawaban/{id}`, `POST /pertanyaan/{id}/jawaban`, `PUT /jawaban/{id}`, `DELETE /jawaban/{id}`, `PATCH /jawaban/{id}/terbaik` |
| Vote | `PUT /jawaban/{id}/vote`, `DELETE /jawaban/{id}/vote` |
| Komentar | `POST /pertanyaan/{id}/komentar`, `DELETE /pertanyaan/{id}/komentar/{id_komentar}`, `POST /jawaban/{id}/komentar`, `DELETE /jawaban/{id}/komentar/{id_komentar}` |
| Laporan (MongoDB) | `GET /laporan`, `GET /laporan/{id}`, `POST /laporan`, `PUT /laporan/{id}`, `DELETE /laporan/{id}` |
