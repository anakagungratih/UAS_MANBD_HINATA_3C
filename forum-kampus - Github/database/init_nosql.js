// Forum Tanya Jawab Kampus: bagian MongoDB (3 collection)
// Jalankan: mongosh --file database/init_nosql.js
// PERHATIAN: skrip ini menghapus lalu membuat ulang database db_forum_nosql.

db = db.getSiblingDB("db_forum_nosql");
db.dropDatabase();

const bilangan = { bsonType: ["int", "long"], minimum: 1 };
const bilanganAtauNull = { bsonType: ["int", "long", "null"] };
const penulis = {
    bsonType: "object",
    required: ["id_user", "nama", "username"],
    properties: { id_user: bilangan, nama: { bsonType: "string" }, username: { bsonType: "string" } }
};
const komentar = {
    bsonType: "array",
    items: {
        bsonType: "object",
        required: ["_id", "penulis", "isi", "created_at"],
        properties: {
            _id: { bsonType: "objectId" },
            penulis: penulis,
            isi: { bsonType: "string", minLength: 1, maxLength: 600 },
            created_at: { bsonType: "date" }
        }
    }
};

function buat(nama, required, properties) {
    db.createCollection(nama, {
        validationLevel: "strict",
        validationAction: "error",
        validator: {
            $jsonSchema: {
                bsonType: "object",
                required: required,
                additionalProperties: false,
                properties: Object.assign({ _id: { bsonType: "objectId" } }, properties)
            }
        }
    });
}

// 1. pertanyaan: tag dan komentar ditanam (embedded)
buat("pertanyaan",
    ["penulis", "id_komunitas", "judul", "isi", "tags", "status", "jumlah_dilihat", "komentar", "created_at", "updated_at"],
    {
        penulis: penulis,
        id_komunitas: bilanganAtauNull,
        judul: { bsonType: "string", minLength: 5, maxLength: 200 },
        isi: { bsonType: "string", minLength: 1 },
        tags: {
            bsonType: "array",
            items: {
                bsonType: "object",
                required: ["id_tag", "nama", "slug"],
                properties: { id_tag: bilangan, nama: { bsonType: "string" }, slug: { bsonType: "string" } }
            }
        },
        status: { enum: ["terbuka", "terjawab", "ditutup"] },
        jumlah_dilihat: { bsonType: ["int", "long"], minimum: 0 },
        komentar: komentar,
        created_at: { bsonType: "date" },
        updated_at: { bsonType: "date" }
    });

// 2. jawaban: vote dan komentar ditanam (embedded)
buat("jawaban",
    ["id_pertanyaan", "penulis", "isi", "is_terbaik", "votes", "komentar", "created_at", "updated_at"],
    {
        id_pertanyaan: { bsonType: "objectId" },
        penulis: penulis,
        isi: { bsonType: "string", minLength: 1 },
        is_terbaik: { bsonType: "bool" },
        votes: {
            bsonType: "array",
            items: {
                bsonType: "object",
                required: ["id_user", "nilai"],
                properties: { id_user: bilangan, nilai: { enum: [1, -1] } }
            }
        },
        komentar: komentar,
        created_at: { bsonType: "date" },
        updated_at: { bsonType: "date" }
    });

// 3. laporan: aduan terhadap pertanyaan atau jawaban
buat("laporan",
    ["id_pelapor", "target_tipe", "target_id", "alasan", "keterangan", "status", "id_peninjau", "ditinjau_at", "created_at"],
    {
        id_pelapor: bilangan,
        target_tipe: { enum: ["pertanyaan", "jawaban"] },
        target_id: { bsonType: "objectId" },
        alasan: { enum: ["spam", "kasar", "plagiat", "tidak_relevan", "lainnya"] },
        keterangan: { bsonType: ["string", "null"], maxLength: 255 },
        status: { enum: ["menunggu", "diterima", "ditolak"] },
        id_peninjau: bilanganAtauNull,
        ditinjau_at: { bsonType: ["date", "null"] },
        created_at: { bsonType: "date" }
    });

db.pertanyaan.createIndex({ created_at: -1 }, { name: "idx_pertanyaan_terbaru" });
db.pertanyaan.createIndex({ "tags.id_tag": 1 }, { name: "idx_pertanyaan_tag" });
db.pertanyaan.createIndex({ "penulis.id_user": 1 }, { name: "idx_pertanyaan_penulis" });
db.pertanyaan.createIndex({ id_komunitas: 1 }, { name: "idx_pertanyaan_komunitas" });
db.jawaban.createIndex({ id_pertanyaan: 1, created_at: 1 }, { name: "idx_jawaban_pertanyaan" });
db.jawaban.createIndex({ "penulis.id_user": 1 }, { name: "idx_jawaban_penulis" });
// Satu orang hanya boleh melaporkan target yang sama satu kali
db.laporan.createIndex({ id_pelapor: 1, target_tipe: 1, target_id: 1 }, { unique: true, name: "uq_laporan_pelapor_target" });
db.laporan.createIndex({ status: 1, created_at: -1 }, { name: "idx_laporan_status" });

// Data awal (id_user, id_tag, id_komunitas selaras dengan init_sql.sql)
const now = new Date();
const made = { id_user: NumberInt(2), nama: "Made Wirawan", username: "made" };
const komang = { id_user: NumberInt(3), nama: "Komang Adi", username: "komang" };
const putu = { id_user: NumberInt(4), nama: "Putu Sari", username: "putu" };
const idPertanyaan = new ObjectId();

db.pertanyaan.insertOne({
    _id: idPertanyaan,
    penulis: made,
    id_komunitas: NumberInt(1),
    judul: "Kapan sebaiknya memakai MongoDB dibanding MySQL?",
    isi: "Untuk tugas forum, data mana yang lebih cocok disimpan di MongoDB?",
    tags: [{ id_tag: NumberInt(4), nama: "Basis Data", slug: "basis-data" }],
    status: "terbuka",
    jumlah_dilihat: NumberInt(0),
    komentar: [{ _id: new ObjectId(), penulis: putu, isi: "Aku juga penasaran.", created_at: now }],
    created_at: now,
    updated_at: now
});
const jawaban = db.jawaban.insertOne({
    id_pertanyaan: idPertanyaan,
    penulis: komang,
    isi: "Data yang bentuknya bersarang seperti pertanyaan beserta komentarnya cocok di MongoDB.",
    is_terbaik: false,
    votes: [{ id_user: NumberInt(4), nilai: NumberInt(1) }],
    komentar: [],
    created_at: now,
    updated_at: now
});
db.laporan.insertOne({
    id_pelapor: NumberInt(4),
    target_tipe: "jawaban",
    target_id: jawaban.insertedId,
    alasan: "lainnya",
    keterangan: "Contoh laporan",
    status: "menunggu",
    id_peninjau: null,
    ditinjau_at: null,
    created_at: now
});

printjson({
    database: db.getName(),
    pertanyaan: db.pertanyaan.countDocuments(),
    jawaban: db.jawaban.countDocuments(),
    laporan: db.laporan.countDocuments()
});
