# Spesifikasi Enkripsi Terpadu AES-128-GCM (Vault Database, Manifest S3, dan File Backup)

> **Catatan Pembaca:** Dokumen ini menjelaskan cara kerja pengamanan data di sistem NetBackup secara runtut dan sederhana agar mudah dipahami oleh pembaca teknis maupun non-teknis dalam sekali baca.
> 
> Untuk penjelasan komponen per tahap, diagram alir terperinci, panduan tanya-jawab sidang, serta prosedur 6 pengujian sistem, silakan baca juga [Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3](komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md).  
> Untuk rincian rumus matematika dan contoh hitungan byte, silakan baca [Rumus dan Perhitungan Enkripsi Konfigurasi ke S3](rumus-perhitungan-enkripsi-s3.md).

---

## Ringkasan Singkat Sistem Keamanan Data

File konfigurasi router, switch, dan firewall menyimpan informasi sensitif seperti kata sandi akses perangkat, komunitas SNMP, alamat IP internal, dan kunci VPN. Karena itu, sistem NetBackup tidak pernah menyimpan file konfigurasi maupun kata sandi penyimpanan dalam keadaan terbuka (*plaintext*).

Sistem menggunakan standar enkripsi **AES-128-GCM** di **tiga titik penyimpanan utama**:

1. **Titik 1 — Penyimpanan Rahasia Database (`vault_crypto.py`, penanda `NBV1`):**
   Melindungi *Secret Key S3* dan *Master Password* sebelum disimpan ke dalam tabel database PostgreSQL.
2. **Titik 2 — Pembungkus Kunci Repositori S3 (`manifest_crypto.py`, penanda `NBM1`):**
   Melindungi kunci enkripsi data (*Data Encryption Key / DEK*) milik setiap bucket S3 di dalam berkas `repo_manifest.enc`.
3. **Titik 3 — File Backup Konfigurasi di Ceph S3 (`payload_crypto.py`):**
   Memampatkan (*kompresi*) teks konfigurasi router agar ukurannya jauh lebih kecil, lalu menguncinya dengan **AES-128-GCM** sebelum dikirim ke penyimpanan objek Ceph S3.

Dengan metode **AES-128-GCM**, setiap berkas tidak hanya dikunci agar tidak bisa dibaca pihak luar, tetapi juga otomatis disertai **segel keutuhan data bernama Tag GMAC (16 byte)**. Jika berkas di S3 rusak atau sengaja diubah satu huruf/bit saja oleh pihak lain, sistem langsung mendeteksinya dan menolak membuka berkas tersebut (*Fail-Closed*).

---

## Pemetaan Modul Kode Sumber

| Titik Keamanan | Lokasi File Kode | Penanda Format | Tempat Penyimpanan | Cara Pembuatan Kunci |
| :--- | :--- | :--- | :--- | :--- |
| **Titik 1: Database Vault** | `backend/app/crypto/vault_crypto.py` | `b"NBV1"` (4 byte) | Database PostgreSQL (teks Base64URL) | **PBKDF2-HMAC-SHA256** (100.000 putaran dari `APP_SECRET` + Salt 16 byte) |
| **Titik 2: S3 Manifest** | `backend/app/crypto/manifest_crypto.py` | `b"NBM1"` (4 byte) | Ceph S3 (`repo_manifest.enc`) | **PBKDF2-HMAC-SHA256** (100.000 putaran dari *Master Password* + Salt 16 byte) untuk membungkus DEK 128-bit |
| **Titik 3: File Backup S3** | `backend/app/crypto/payload_crypto.py` | Tanpa header magic (`Salt 16B` di awal file) | Ceph S3 (`network-config/...`) | **PBKDF2-HMAC-SHA256** (100.000 putaran dari `K_master` + Salt 16 byte, keluaran 16 byte) menghasilkan kunci unik 128-bit per berkas |
| **Fungsi Pembantu KDF** | `backend/app/crypto/kdf.py` | — | Pustaka internal Python | `derive_key_aes128_gcm` & `constant_time_equal` |

---

## Mengapa Sistem Menggunakan Kombinasi Komponen Ini?

Penjelasan singkat setiap komponen agar mudah dipahami fungsinya tanpa istilah yang berbelit:

1. **Kompresi `zlib Deflate` (Level 6) Sebelum Enkripsi:**
   Teks konfigurasi router memiliki banyak kata yang berulang (seperti `interface`, `vlan`, `switchport`, `ip address`). Data terenkripsi memiliki susunan byte acak sempurna sehingga mustahil bisa dikompresi lagi. Oleh karena itu, sistem **mengompresi teks lebih dahulu** menggunakan `zlib` (mampu mengecilkan ukuran 70%–85%), baru menguncinya.
2. **Salt (16 Byte Angka Acak):**
   Dibuat baru oleh sistem operasi secara acak setiap kali menyimpan file. Salt diproses bersama Kunci Induk (`K_master`) memakai PBKDF2-HMAC-SHA256 sebanyak 100.000 putaran. Tujuannya agar kunci enkripsi setiap file selalu berbeda, bahkan ketika file konfigurasi router yang dibackup isinya sama persis.
3. **IV / Initialization Vector (12 Byte Angka Acak):**
   Angka acak 12 byte sebagai titik awal pengacak putaran di mesin AES-128-GCM sesuai standar NIST SP 800-38D. Tujuannya memastikan hasil enkripsi (*ciphertext*) selalu tampak berbeda setiap kali proses enkripsi dijalankan.
4. **Enkripsi AES-128-GCM (10 Putaran, Tanpa Padding):**
   Mengunci data dengan kunci 128-bit (16 byte). Mode GCM mengubah AES menjadi cipher aliran (*stream*) sehingga tidak membutuhkan pengganjal blok (*padding PKCS#7*), membuat proses jauh lebih cepat, ringan di CPU, dan kebal dari serangan celah padding (*Padding Oracle Attack*).
5. **Tag GMAC (16 Byte Segel Keutuhan):**
   Dihasilkan otomatis oleh AES-128-GCM melalui perhitungan matematika di belakang setiap ciphertext. Tag ini memastikan berkas belum rusak akibat gangguan penyimpanan maupun diubah oleh peretas.
6. **Hash SHA-256 Plaintext (`object_sha256` & `content_sha256`):**
   Sidik jari unik sepanjang 64 karakter heksadesimal yang dihitung dari teks konfigurasi asli sebelum dikompresi:
   - `content_sha256` dipakai untuk **deduplikasi**: jika konfigurasi router hari ini sama persis dengan kemarin, sistem menandai `SUCCESS_NO_CHANGE` dan tidak mengunggah file kembar ke S3.
   - `object_sha256` disimpan di database PostgreSQL sebagai pembanding akhir saat file dipulihkan (*restore*), membuktikan isi file yang keluar 100% sama dengan saat ditarik dari router.

---

## Tabel Spesifikasi Teknis Standar

| Parameter | File Backup S3 (Titik 3) | Database Vault & S3 Manifest (Titik 1 & 2) | Standar Acuan |
| :--- | :--- | :--- | :--- |
| **Algoritma Enkripsi** | **AES-128-GCM** (kunci 128-bit / 16 byte) | **AES-128-GCM** (kunci 128-bit / 16 byte) | NIST FIPS 197 & SP 800-38D |
| **Putaran Cipher AES** | **10 putaran transformasi** | **10 putaran transformasi** | Standar baku AES-128 |
| **Pengganjal Blok (Padding)** | **Tidak ada** (mode Counter stream) | **Tidak ada** (mode Counter stream) | Kebal serangan Padding Oracle |
| **Pembangkitan Kunci (KDF)** | `PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)` (100.000 putaran per file) | `PBKDF2-HMAC-SHA256` (100.000 putaran untuk melambatkan tebakan password manusia) | RFC 8018 / NIST SP 800-132 |
| **Panjang Salt** | **16 byte** acak (`os.urandom(16)`) | **16 byte** acak (`os.urandom(16)`) | Disimpan terbuka di awal envelope |
| **Panjang IV (Nonce)** | **12 byte** acak (`os.urandom(12)`) | **12 byte** acak (`os.urandom(12)`) | Ukuran optimal standar 96-bit GCM |
| **Tag Autentikasi** | **16 byte** (128-bit GMAC Tag) | **16 byte** (128-bit GMAC Tag) | Mendeteksi perubahan sekecil 1 bit |
| **Additional Data (AAD)** | `None` (Kosong pada payload) | **32 byte header:** `Magic (4B) \|\| Salt (16B) \|\| IV (12B)` | Mengikat header `NBV1`/`NBM1` |
| **Total Tambahan Ukuran** | **44 byte tetap** (16B Salt + 12B IV + 16B Tag) | **48 byte tetap** (4B Magic + 16B Salt + 12B IV + 16B Tag) | — |
| **Kebijakan Jika Gagal** | **Fail-Closed** (`IntegrityVerificationError`) | **Fail-Closed** (`IntegrityVerificationError`) | Menolak data rusak tanpa kompromi |

---

## Tata Letak Susunan Byte (Binary Envelope Layout)

### 1. Titik 1: Database Credential Vault (`NBV1`)
```text
+-------------------+--------------------+--------------------+--------------------------------+--------------------+
| Magic `b"NBV1"`   | Salt (16 Byte)     | IV / Nonce (12 B)  | Ciphertext (Variabel)          | Tag GMAC (16 Byte) |
| (4 Byte)          | Angka Acak OS      | Angka Acak OS      | Kredensial UTF-8 Tersandi      | Segel Integritas   |
+-------------------+--------------------+--------------------+--------------------------------+--------------------+
|<------------------ 32-Byte Header (Diikat sebagai AAD) ------->|
```
*Seluruh rangkaian byte di atas diubah menjadi teks `Base64URL` sebelum disimpan ke database PostgreSQL.*

### 2. Titik 2: S3 Repository Manifest (`NBM1` — `repo_manifest.enc`)
```text
+-------------------+--------------------+--------------------+--------------------------------+--------------------+
| Magic `b"NBM1"`   | Salt (16 Byte)     | IV / Nonce (12 B)  | Ciphertext (JSON Manifest)     | Tag GMAC (16 Byte) |
| (4 Byte)          | Angka Acak OS      | Angka Acak OS      | Memuat DEK 128-bit (32 hex)    | Segel Integritas   |
+-------------------+--------------------+--------------------+--------------------------------+--------------------+
|<------------------ 32-Byte Header (Diikat sebagai AAD) ------->|
```
*Payload JSON di dalamnya memuat `"magic": "NETWORK_BACKUP_REPO_V1"`, `"cipher": "AES-128-GCM"`, dan `"dek"` acak 16-byte (32 karakter heksadesimal).*

### 3. Titik 3: File Backup Konfigurasi di Ceph S3 (Format Biner Bersih)
```text
+--------------------+--------------------+----------------------------------------+--------------------+
|   Salt (16 Byte)   |   IV (12 Byte)     |   Ciphertext Terkompresi (M Byte)      | Tag GMAC (16 Byte) |
|     Byte 0..15     |    Byte 16..27     |    Hasil zlib.compress + AES-128-GCM   |   16 Byte Akhir    |
+--------------------+--------------------+----------------------------------------+--------------------+
|<----- Header Pembuka (28 Byte) ------->|<------------ Panjang Total Berkas: M + 44 Byte ------------->|
```
*Tidak ada penanda magic tambahan di payload. Panjang minimum berkas yang sah adalah **44 byte** (16 + 12 + 0 + 16).*

---

## Alur Kerja Lengkap Backup dan Pemulihan (Restore)

### Alur 1: Proses Backup & Upload ke Ceph S3

```mermaid
sequenceDiagram
    participant R as Router / Switch
    participant W as Worker Backup
    participant DB as PostgreSQL
    participant M as Manifest S3 (NBM1)
    participant C as Modul Crypto (AES-128-GCM)
    participant S as Bucket Ceph S3

    W->>R: 1. Ambil teks konfigurasi asli (Plaintext)
    W->>W: 2. Hitung SHA-256 untuk deduplikasi & audit
    W->>DB: 3. Ambil Master Password terenkripsi (Vault NBV1)
    W->>M: 4. Buka repo_manifest.enc -> ambil DEK 128-bit
    W->>C: 5. Kirim raw_bytes + DEK (sebagai K_master)
    C->>C: 6. Mampatkan data dengan zlib.compress(level=6)
    C->>C: 7. Buat Salt acak 16B & hitung K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100.000, 16B)
    C->>C: 8. Buat IV acak 12B -> kunci data & buat Tag GMAC 16B (AES-128-GCM)
    C-->>W: 9. Gabungkan: [Salt 16B] + [IV 12B] + [Ciphertext] + [Tag 16B]
    W->>S: 10. Unggah file biner ke Ceph S3 via HTTPS
    W->>S: 11. Unduh ulang & verifikasi SHA-256 (Audit Pasca-Upload)
    W->>DB: 12. Simpan catatan snapshot sukses
```

### Alur 2: Proses Restore & Verifikasi Dua Lapis (*Fail-Closed*)

```mermaid
sequenceDiagram
    participant A as Administrator
    participant API as Backend Server
    participant S as Bucket Ceph S3
    participant C as Modul Crypto (AES-128-GCM)
    participant DB as PostgreSQL

    A->>API: 1. Pilih snapshot dan klik Download
    API->>DB: 2. Baca lokasi file S3 & catatan SHA-256 asli
    API->>S: 3. Unduh file terenkripsi dari Ceph S3
    API->>C: 4. Pilah Salt (0..15), IV (16..27), Ciphertext, Tag (16B akhir)
    C->>C: 5. Hitung ulang K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100.000, 16B)
    C->>C: 6. GERBANG 1: Cocokkan Tag GMAC via AES-128-GCM
    alt Tag GMAC Tidak Cocok / File Diubah / Kunci Salah
        C-->>API: STOP! Tolak proses seketika (IntegrityVerificationError)
        API-->>A: Tampilkan pesan error keamanan (Fail-Closed)
    else Tag GMAC Valid 100%
        C->>C: 7. Buka enkripsi & mekarkan data via zlib.decompress
        C-->>API: Kembalikan teks konfigurasi
        API->>API: 8. GERBANG 2: Hitung ulang SHA-256 & cocokkan dengan DB
        alt SHA-256 Cocok dengan Catatan Database
            API-->>A: Kirim file konfigurasi asli ke browser Administrator
        else SHA-256 Tidak Cocok
            API-->>A: STOP! Tolak hasil restore (Integrity Mismatch)
        end
    end
```

---

## Kebijakan Pembersihan Kode Lama dan Kompatibilitas

1. **Standardisasi Murni ke AES-128-GCM:**
   - Seluruh kode aktif pada Titik 1 (`vault_crypto.py`), Titik 2 (`manifest_crypto.py`), Titik 3 (`payload_crypto.py`), dan fungsi derivasi kunci (`kdf.py`) telah dibersihkan dari alias atau implementasi pembuatan enkripsi `aes256` yang tidak dipakai, sehingga kode lebih ringkas, bebas duplikasi, dan mudah diaudit.
2. **Dukungan Pembacaan Transisi pada Vault & Manifest:**
   - Seluruh kredensial database lama sudah dimigrasi ke AES-128-GCM menggunakan skrip `backend/app/cli/migrate_vault_128.py`.
   - Untuk repositori S3 lama yang file `repo_manifest.enc`-nya dibuat pada versi sebelumnya (format manifest CBC+HMAC atau GCM 256-bit transisi), `manifest_crypto.py` mempertahankan jalur baca *read-only* agar kunci DEK repositori lama tetap bisa dibaca tanpa merusak akses backup historis.
   - Sedangkan pada **pembuatan repositori baru** dan **seluruh enkripsi file payload backup (`payload_crypto.py`)**, sistem secara ketat hanya menggunakan format **AES-128-GCM** bersih tanpa kode fallback CBC/Fernet/NBG2.

---

## Daftar Pengujian Otomatis di Repositori

Seluruh mekanisme kriptografi di atas diuji otomatis menggunakan `pytest` (`112/112` lulus):
- [`tests/unit/test_crypto_standalone.py`](../../tests/unit/test_crypto_standalone.py):
  - `test_kdf_standalone` — Menguji pembuatan kunci 16 byte (128-bit) lewat PBKDF2-HMAC-SHA256 & perbandingan string waktu konstan.
  - `test_point1_vault_crypto_roundtrip` — Menguji enkripsi/dekripsi Vault `NBV1`, penolakan kunci salah, serta penolakan manipulasi 1 bit pada header AAD, ciphertext, atau tag.
  - `test_point2_manifest_envelope_crypto_roundtrip` — Menguji manifest `NBM1` dengan `"cipher": "AES-128-GCM"`, ekstraksi DEK 32 hex, serta penolakan manipulasi & password salah.
  - `test_point3_payload_crypto_roundtrip` — Menguji kompresi zlib + enkripsi AES-128-GCM (overhead tepat 44 byte), serta penolakan mutlak (*Fail-Closed*) bila kunci salah atau jika 1 bit pada **Salt**, **IV**, **Ciphertext**, maupun **Tag GMAC** diubah.
  - `test_integrated_3points_flow` — Menguji alur utuh dari Vault (`APP_SECRET`) $\rightarrow$ Manifest (`Master Password` $\rightarrow$ `DEK`) $\rightarrow$ Enkripsi & Dekripsi File Konfigurasi.
- [`tests/unit/test_storage_repository.py`](../../tests/unit/test_storage_repository.py):
  - `test_secret_encryption_and_decryption_roundtrip`
  - `test_repo_manifest_encryption_and_password_verification`
  - `test_payload_encryption_and_decryption_aes128`
  - `test_password_rotation_re_wraps_dek_and_payload_remains_decryptable`
