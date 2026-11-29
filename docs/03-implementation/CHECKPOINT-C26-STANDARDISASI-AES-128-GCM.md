# CHECKPOINT C26 — Standardisasi Final AES-128-GCM, Pembersihan Kode Legacy, dan Rancangan 6 Metode Pengetestan Skripsi

**Tanggal Eksekusi:** 2026-11-22  
**Status:** COMPLETE (`112/112` Unit Test Lulus 100%, Backup Manual Production Verified `SUCCESS_NO_CHANGE` / `SUCCESS_CHANGED`)  
**Proyek:** Centralized Network Configuration Backup — PT Lucky Mom Indonesia  
**Zona Waktu Sistem:** `Asia/Jakarta` (WIB, UTC+7)

---

## 1. Ringkasan Singkat Perubahan (Bahasa Lugas & Mudah Dipahami)

Pada tahap finalisasi ini, seluruh arsitektur pengamanan data pada sistem NetBackup disederhanakan dan distandarisasi penuh ke **AES-128-GCM (AEAD)**. Semua sisa kode lama yang masih berkaitan dengan `aes256` pada alur pembuatan enkripsi telah dibersihkan untuk mencegah celah keamanan dan kerumitan teknis (*over-engineering*).

### Perubahan Inti yang Dilakukan:
1. **Standardisasi Kunci Derivasi (`backend/app/crypto/kdf.py`):**
   - Menghapus `derive_key_aes256_gcm` dan fungsi turunan CBC/HMAC lama.
   - Menggunakan satu fungsi baku: `derive_key_aes128_gcm(password, salt)` dengan PBKDF2-HMAC-SHA256 ($100\,000$ putaran, menghasilkan kunci **16 byte / 128-bit**).
2. **Standardisasi Vault Database (`backend/app/crypto/vault_crypto.py`):**
   - Menggunakan **AES-128-GCM (`NBV1`)** dengan Header AAD 32 byte (`NBV1 || Salt 16B || IV 12B`) dan Tag GMAC 16 byte untuk mengunci kredensial S3 dan Master Password di PostgreSQL.
   - Kredensial repositori aktif di PostgreSQL telah dimigrasi penuh ke AES-128-GCM via skrip [`backend/app/cli/migrate_vault_128.py`](../../backend/app/cli/migrate_vault_128.py) (dan skrip migrasi 256-bit lama telah dihapus).
3. **Standardisasi Manifest S3 (`backend/app/crypto/manifest_crypto.py`):**
   - Pembuatan manifest baru (`create_repo_manifest`) kini murni memakai `"cipher": "AES-128-GCM"` dengan pembungkus DEK 128-bit (`secrets.token_hex(16)`, 32 karakter hex) di dalam `repo_manifest.enc` (`NBM1`).
   - Mempertahankan jalur pembacaan (*read-only fallback*) untuk repositori S3 lama (`repo_manifest.enc` format CBC+HMAC atau GCM 256-bit) agar bucket yang sudah berjalan sebelumnya tetap bisa dibuka tanpa kehilangan riwayat backup.
4. **Standardisasi Payload File Backup S3 (`backend/app/crypto/payload_crypto.py`):**
   - Menghapus seluruh alias/kode `aes256`, prefix `NBZ1`, dan header `NBG2`.
   - Menerapkan pipeline bersih sesuai rancangan final:
     1. Kompresi teks konfigurasi menggunakan **`zlib.compress(raw_bytes, level=6)`** (DEFLATE + Checksum Adler-32).
     2. Pembangkitan **Salt 16 byte acak** (`os.urandom(16)`).
     3. Penghitungan kunci unik tiap berkas menggunakan SHA-256: $K_{\text{file}} = \text{SHA-256}(K_{\text{master}} \parallel \text{Salt})[0..15]$ (16 byte / 128-bit).
     4. Pembangkitan **IV 12 byte acak** (`os.urandom(12)`).
     5. Enkripsi & pembuatan segel integritas **Tag GMAC 16 byte** memakai **AES-128-GCM** (`encrypt_payload_aes128` / `decrypt_payload_aes128`).
     6. Susunan final berkas di Ceph S3 (**overhead tetap 44 byte**): `[Salt 16B] || [IV 12B] || [Ciphertext M Byte] || [Tag GMAC 16B]`.
5. **Verifikasi Dua Lapis Saat Pemulihan (*Restore*):**
   - **Gerbang 1 (Level Storage):** Mesin AES-128-GCM memverifikasi Tag GMAC 16 byte. Jika Salt, IV, Ciphertext, Tag, atau kunci berubah/salah walau 1 bit, proses langsung dihentikan (*Fail-Closed* via `IntegrityVerificationError`).
   - **Gerbang 2 (Level Aplikasi & Database):** Setelah didekompresi, teks konfigurasi dihitung nilai **SHA-256**-nya dan dicocokkan terhadap `object_sha256` / `content_sha256` di PostgreSQL.

---

## 2. Pembaruan Dokumentasi & Penambahan Metodologi Pengetestan Skripsi

Seluruh dokumentasi sistem diperbarui dan diselaraskan ke **AES-128-GCM** dengan bahasa yang lugas agar mudah dipahami pembaca awam tanpa pengandaian yang membingungkan:
- **[Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3](../03-design/komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md):** Menambahkan penjelasan rinci setiap komponen beserta **Bagian 8: Sesi Pengetestan Sistem** yang terdiri dari 6 pengujian pada 2 lingkungan berbeda:
  - *Server Deployment / Testing (5 Pengujian):* Waktu Eksekusi, Ukuran Berkas, Beban CPU, Perubahan Ciphertext (*Bit-Flipping*), dan Password Salah.
  - *Server Production Publik (1 Pengujian Lapangan):* Monitoring Log Keamanan aplikasi yang dipublikasikan langsung ke internet selama **14 hari penuh** untuk merekam dan membuktikan ketahanan terhadap serangan nyata.
- **[Skrip Benchmark Otomatis (`benchmark_crypto_test.py`)](../../backend/app/cli/benchmark_crypto_test.py):** Skrip siap pakai untuk mengeksekusi pengujian waktu, efisiensi ukuran (penghematan ruang 83,70% pada sampel uji), beban CPU, *bit-flipping*, dan password salah.
- Memperbarui **[Spesifikasi Enkripsi Backup S3](../03-design/enkripsi-backup-s3.md)**, **[Rumus & Perhitungan](../03-design/rumus-perhitungan-enkripsi-s3.md)**, **[Prompt Video Canva AI](../03-design/canva-ai-video-prompt-enkripsi-s3.md)**, **[Dokumentasi Lengkap Sistem](../DOKUMENTASI-LENGKAP-SISTEM-NETBACKUP.md)**, **[Test Script](../04-testing/test-script.md)**, **[Runbook](../05-operations/runbook.md)**, serta **[Simulator Visual Interaktif](../../frontend/crypto-animation.html)**.

---

## 3. Bukti Verifikasi Teknis

- **Pencarian Sisa Kode Usang:** `grep -rn "aes256\|AES-256\|AES256" backend/ tests/` menghasilkan `0` temuan (bersih sepenuhnya di kode produksi & pengujian).
- **Suite Unit Test (`pytest tests/unit/`):** **112/112 lulus (`100% PASS`)**.
- **Uji Backup Manual Production (Celery Worker + Ceph S3):** Kontainer `api`, `worker`, dan `beat` berhasil memuat ulang modul terbaru; backup manual berjalan normal dengan log keamanan:
  - `SEC_VAULT_DECRYPT_SUCCESS`
  - `SEC_MANIFEST_VERIFY_SUCCESS`
  - `SEC_PAYLOAD_DECRYPT_SUCCESS`
  - Status akhir job: `SUCCESS_NO_CHANGE` / `SUCCESS_CHANGED` tanpa error (`failure_stage: None`).
