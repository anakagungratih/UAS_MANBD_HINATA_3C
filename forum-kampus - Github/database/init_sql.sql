-- Forum Tanya Jawab Kampus: bagian MySQL (3 tabel)
-- Jalankan seluruh skrip di DBeaver: Alt + X
-- PERHATIAN: skrip ini menghapus lalu membuat ulang database db_forum_sql.

SET NAMES utf8mb4;
SET time_zone = '+00:00';

DROP DATABASE IF EXISTS db_forum_sql;
CREATE DATABASE db_forum_sql CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE db_forum_sql;

-- 1. tag: fakultas, prodi, mata kuliah, dan topik (berjenjang lewat id_induk)
CREATE TABLE tag (
    id_tag        INT          NOT NULL AUTO_INCREMENT,
    nama          VARCHAR(100) NOT NULL,
    slug          VARCHAR(150) NOT NULL,
    jenis         VARCHAR(15)  NOT NULL,
    id_induk      INT          NULL,
    deskripsi     VARCHAR(255) NULL,
    terverifikasi BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_tag),
    UNIQUE KEY uq_tag_slug (slug),
    CONSTRAINT fk_tag_induk FOREIGN KEY (id_induk) REFERENCES tag (id_tag) ON DELETE CASCADE,
    CONSTRAINT chk_tag_jenis CHECK (jenis IN ('fakultas', 'prodi', 'mata_kuliah', 'topik'))
) ENGINE=InnoDB;

-- 2. users: akun admin dan mahasiswa (id_prodi menunjuk tag berjenis prodi)
CREATE TABLE users (
    id_user       INT          NOT NULL AUTO_INCREMENT,
    nama          VARCHAR(100) NOT NULL,
    username      VARCHAR(30)  NOT NULL,
    email         VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    id_prodi      INT          NULL,
    angkatan      SMALLINT     NULL,
    bio           VARCHAR(255) NULL,
    foto_profil   VARCHAR(255) NULL,
    role          VARCHAR(10)  NOT NULL DEFAULT 'mahasiswa',
    status        VARCHAR(10)  NOT NULL DEFAULT 'aktif',
    last_login    DATETIME     NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id_user),
    UNIQUE KEY uq_users_username (username),
    UNIQUE KEY uq_users_email (email),
    CONSTRAINT fk_users_prodi FOREIGN KEY (id_prodi) REFERENCES tag (id_tag) ON DELETE SET NULL,
    CONSTRAINT chk_users_role CHECK (role IN ('admin', 'mahasiswa')),
    CONSTRAINT chk_users_status CHECK (status IN ('aktif', 'nonaktif', 'diblokir'))
) ENGINE=InnoDB;

-- 3. komunitas: wadah pertanyaan per minat/kelompok
CREATE TABLE komunitas (
    id_komunitas   INT          NOT NULL AUTO_INCREMENT,
    nama_komunitas VARCHAR(100) NOT NULL,
    deskripsi      TEXT         NULL,
    status         VARCHAR(10)  NOT NULL DEFAULT 'aktif',
    id_pembuat     INT          NOT NULL,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id_komunitas),
    UNIQUE KEY uq_komunitas_nama (nama_komunitas),
    CONSTRAINT fk_komunitas_pembuat FOREIGN KEY (id_pembuat) REFERENCES users (id_user) ON DELETE CASCADE,
    CONSTRAINT chk_komunitas_status CHECK (status IN ('aktif', 'nonaktif'))
) ENGINE=InnoDB;

-- Data awal (password semua akun: password123)
INSERT INTO tag (nama, slug, jenis, id_induk, deskripsi, terverifikasi) VALUES
    ('Fakultas Teknik', 'fakultas-teknik', 'fakultas', NULL, NULL, TRUE),
    ('Teknik Informatika', 'teknik-informatika', 'prodi', 1, NULL, TRUE),
    ('Sistem Informasi', 'sistem-informasi', 'prodi', 1, NULL, TRUE),
    ('Basis Data', 'basis-data', 'mata_kuliah', 2, 'SQL, NoSQL, dan perancangan data', TRUE),
    ('Python', 'python', 'topik', NULL, 'Bahasa pemrograman Python', TRUE);

INSERT INTO users (nama, username, email, password_hash, id_prodi, angkatan, bio, role) VALUES
    ('Administrator', 'admin', 'admin@kampus.ac.id', 'scrypt$a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1$f04d91cd770d017c7c3fe2159db3e0f73c3ca5287667fe67353f5417e068706babe1f3c5b16ab2e0f4e41f16555362f79fd2f305ebc184737163c45f0d0bc781', NULL, NULL, 'Pengelola forum', 'admin'),
    ('Made Wirawan', 'made', 'made@student.kampus.ac.id', 'scrypt$b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2$c6a275079ab974f51d6a7937ca173b127857324933b5114f4dadcdb9f8d641130d81d6bfacd4b65017f4405764b35155f3ab226dcc82cfbd4fba67b1b61972e8', 2, 2023, 'Suka backend', 'mahasiswa'),
    ('Komang Adi', 'komang', 'komang@student.kampus.ac.id', 'scrypt$c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3$715d8f1d5b96e8ad10e435826bfcbd022b8bdab6d9f70ef54cf5a386c2a4457320e9993681c5fe4777f27a8bdc6e558ed927325681210c39cf417bc9d042082a', 3, 2023, NULL, 'mahasiswa'),
    ('Putu Sari', 'putu', 'putu@student.kampus.ac.id', 'scrypt$d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4$cd31f4245e20fa4535f4bb49864dad789aed7615648149a88a45c9ba524eb7410354e2d13e3ea89be406360c95a61dda6c5d31bc34bdf51a011478c404a1d34e', 2, 2024, NULL, 'mahasiswa');

INSERT INTO komunitas (nama_komunitas, deskripsi, id_pembuat) VALUES
    ('Belajar Database', 'Diskusi MySQL dan MongoDB', 2),
    ('Python Kampus', 'Tanya jawab seputar Python', 3);

SELECT 'tag' AS tabel, COUNT(*) AS jumlah FROM tag
UNION ALL SELECT 'users', COUNT(*) FROM users
UNION ALL SELECT 'komunitas', COUNT(*) FROM komunitas;
