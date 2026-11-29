# Prompt Video Canva AI: Alur & Perhitungan Enkripsi Konfigurasi Network Device ke Ceph S3

Dokumen ini berisi **prompt siap pakai (*copy-paste*)** untuk **Canva AI** (Canva Magic Design / Canva Video Generator / Magic Write) untuk menghasilkan video penjelasan berbahasa Indonesia dengan **bahasa sederhana yang mudah dipahami orang awam dalam sekali baca**, tempo santai, dan tanpa pengandaian yang membingungkan.

> [!TIP]
> **Cara Pemakaian di Canva AI:**
> 1. Untuk membuat **draf video otomatis lengkap**, salin isi **Bagian A (Master Prompt Siap Tempel)** ke Canva AI.
> 2. Untuk menyusun slide satu per satu secara rinci, gunakan panduan **Bagian B (12 Scene Santai: ~6–7 Menit)**.
> 3. Seluruh angka, rumus, dan alur sudah diselaraskan dengan kode produksi ([`backup_execution_service.py`](../../backend/app/services/backup_execution_service.py), [`s3_service.py`](../../backend/app/services/s3_service.py), [`vault_crypto.py`](../../backend/app/crypto/vault_crypto.py), [`manifest_crypto.py`](../../backend/app/crypto/manifest_crypto.py), [`payload_crypto.py`](../../backend/app/crypto/payload_crypto.py), [`kdf.py`](../../backend/app/crypto/kdf.py)) serta [`enkripsi-backup-s3.md`](enkripsi-backup-s3.md) dan [`rumus-perhitungan-enkripsi-s3.md`](rumus-perhitungan-enkripsi-s3.md).

---

## BAGIAN A — Master Prompt Siap Tempel ke Canva AI (Bahasa Sederhana & Tempo Santai)

Salin blok teks di bawah ini langsung ke Canva AI:

```text
Buatkan video edukasi teknologi animasi modern (rasio 16:9, durasi 6–7 menit, 12 Scene) dalam BAHASA INDONESIA yang sederhana dan mudah dimengerti orang awam dalam sekali tonton (TANPA pengandaian/metafora aneh) berjudul:
"Alur & Cara Menghitung Enkripsi Backup Konfigurasi Jaringan ke Ceph S3 (AES-128-GCM)"

ATURAN TEMPO & KETERBACAAN (WAJIB DIPATUHI):
- Tempo santai (~120 kata per menit). Tiap scene berdurasi 25–40 detik agar penonton bisa membaca teks dan angka dengan nyaman.
- Berikan jeda 1,5 detik setelah menyebut setiap rumus atau angka penting.
- Tampilkan poin & rumus BARIS DEMI BARIS mengikuti narator.
- Gunakan bahasa lugas dan langsung menjelaskan apa yang dilakukan sistem komputer.

Gaya Visual & Desain:
- Tema: Dark Tech / Cybersecurity Explainer (latar biru gelap #0A0F18, kartu #111A28).
- Aksen Warna: Biru (#38BDF8) untuk data & kunci, Hijau (#10B981) untuk kompresi & verifikasi lulus, Kuning (#F59E0B) untuk rumus & tag GMAC, Merah (#F43F5E) untuk penolakan keamanan (Fail-Closed).
- Font judul: Sans-serif bersih; font rumus/kode: Monospace besar dan jelas.

Struktur Materi Video (12 Scene):
1. Intro & Masalah Keamanan (25 detik): Mengapa teks konfigurasi router/switch (IP, VLAN, password, SNMP) wajib dikunci sebelum disimpan di Ceph S3. Kenalkan 3 titik keamanan AES-128-GCM: Vault Database ("NBV1") -> Manifest S3 ("NBM1") -> File Konfigurasi S3.
2. Alur Lengkap Backup ke S3 (30 detik): 6 langkah urut: Tarik teks konfigurasi -> Hitung SHA-256 -> Kompresi zlib -> Buat Salt 16B & Kunci Berkas K_file -> Kunci & segel via AES-128-GCM (IV 12B + Tag 16B) -> Upload ke Ceph S3.
3. Rumus 1 — Sidik Jari SHA-256 (30 detik):
   - object_sha256 = Hex(SHA-256(raw_bytes)) -> memeriksa keutuhan isi asli saat pemulihan.
   - content_sha256 = Hex(SHA-256(normalize_config(text))) -> mencegah unggah file kembar (deduplikasi).
   - Output selalu 256 bit = 32 byte = 64 karakter hex.
4. Rumus 2 — Pembukaan Kunci Vault & Manifest (35 detik):
   - APP_SECRET (.env) membuka Master Password di Vault ("NBV1"), lalu Master Password membuka kunci DEK 128-bit di Manifest ("NBM1").
   - Rumus: K_derived = PBKDF2-HMAC-SHA256(Password, Salt_16B, 100.000 putaran, 16 Byte) -> 200.000 operasi hash SHA-256 untuk melambatkan tebakan paksa.
   - DEK 128-bit disimpan sementara di memori (_cached_dek) agar efisien.
5. Rumus 3 & 4 — Kompresi zlib & Pembuatan Kunci Berkas K_file (35 detik):
   - Kompresi dulu sebelum enkripsi (Compress-then-Encrypt): P_comp = zlib.compress(raw_bytes, level=6), menyusutkan ukuran 70–85% + checksum Adler-32 (4B).
   - Bangkitkan Salt acak S = os.urandom(16) (16 byte dari noise hardware kernel Linux ChaCha20 DRBG).
   - Hitung Kunci Berkas 128-bit (16 byte): K_file = SHA-256(K_master || Salt)[0..15]. Cepat di CPU dan selalu unik tiap file.
6. Rumus 5A — Inisialisasi AES-128-GCM & IV 12 Byte (30 detik):
   - Bangkitkan IV acak 12 byte (96 bit) sesuai standar NIST SP 800-38D: IV = os.urandom(12).
   - Counter awal J0 = IV || 0x00000001 (16 byte); Hash Subkey H = AES-128_K_file(0^128).
7. Rumus 5B — Enkripsi 10 Putaran AES-128 & Counter Mode GCTR (35 detik):
   - Jumlah blok n = ceil(|P_comp| / 16) tanpa pengganjal blok (no PKCS#7 padding).
   - Tiap blok counter dienkripsi 10 putaran AES-128 lalu di-XOR dengan data: C_i = P_i XOR AES-128(K_file, CB_i).
   - Ukuran Ciphertext sama persis dengan data terkompresi: |C| = |P_comp|.
8. Rumus 5C — Segel Keutuhan GHASH GF(2^128) & Tag GMAC 16B (35 detik):
   - Susun input autentikasi dari Ciphertext + panjang bit: m = n + 1 blok.
   - Perkalian berantai Galois: Y_i = (Y_{i-1} XOR X_i) · H mod (x^128 + x^7 + x^2 + x + 1).
   - Tag GMAC (16 Byte): T = Y_m XOR AES-128(K_file, J0). Menjaga Salt, IV, Ciphertext, dan Tag sekaligus.
9. Rumus 6 — Bentuk Akhir File di Ceph S3 (30 detik):
   - Gabungkan urut: [Salt 16B] || [IV 12B] || [Ciphertext M Byte] || [Tag GMAC 16B].
   - Total tambahan ukuran (overhead) tetap hanya 44 Byte (16 + 12 + 16), ukuran minimal file valid = 44 Byte.
10. Studi Kasus Bagian 1 — Hitung Kompresi & Blok GCTR (Sampel Router Asli 2.964 Byte) (40 detik):
    - Data asli 2.964 Byte dikompresi zlib menjadi 439 Byte (menyusut 85,19%).
    - Blok Counter GCTR: n = ceil(439 / 16) = 28 blok (27 blok penuh × 16B + 1 blok sisa 7B, tanpa padding).
11. Studi Kasus Bagian 2 — Hitung Blok GHASH & Total Ukuran di Ceph S3 (40 detik):
    - Blok sisa 7B digenapkan sementara di RAM dengan 9B nol -> m = 28 blok Ciphertext + 1 blok Length = 29 blok GHASH.
    - Total file tersimpan di S3 = 16 (Salt) + 12 (IV) + 439 (Ciphertext) + 16 (Tag) = 483 Byte.
    - Hemat ruang penyimpanan akhir = (1 - 483 / 2.964) × 100% = 83,70%.
12. Alur Pemulihan (Restore) & Pemeriksaan Dua Lapis (Fail-Closed) (40 detik):
    - Gerbang 1: Cek Tag GMAC 16B. Jika Salt, IV, Ciphertext, Tag diubah 1 bit saja atau kunci salah -> langsung tolak (InvalidTag).
    - Gerbang 2: Dekripsi -> dekompresi zlib -> hitung ulang SHA-256 dan cocokkan dengan database (object_sha256) sebelum file dikirim ke admin.

Gunakan suara narator Bahasa Indonesia yang tenang, jelas, dan mudah diikuti.
```

---

## BAGIAN B — Panduan Detail 12 Scene (~6 Menit 45 Detik)

Gunakan rincian di bawah ini jika ingin menyusun slide Canva secara manual satu per satu:

---

### Scene 1 — Pembuka: Mengapa Data Backup Harus Dikunci? (0:00 – 0:25 | 25 detik)
* **Judul Layar:** `Mengamankan Konfigurasi Jaringan Sebelum Disimpan di Ceph S3`
* **Teks Layar:**
  * Isi file konfigurasi: Alamat IP, VLAN, kata sandi perangkat, dan kunci VPN.
  * Sistem **AES-128-GCM** melindungi 3 titik penyimpanan:
    1. `Vault Database (NBV1)` — Mengunci kata sandi S3 di PostgreSQL.
    2. `Manifest S3 (NBM1)` — Mengunci kunci utama repositori (`DEK`) di Ceph S3.
    3. `File Konfigurasi S3` — Memampatkan & mengunci file backup router di Ceph S3.
* **Narasi:**
  > "File konfigurasi router dan switch berisi informasi rahasia seperti alamat IP internal dan kata sandi akses perangkat. *(jeda 1,5 detik)* Agar tidak bisa dibaca oleh pihak luar jika server penyimpanan diakses orang lain, NetBackup mengamankan data di tiga titik menggunakan standar enkripsi AES-128-GCM."

---

### Scene 2 — Peta Alur Backup ke Ceph S3 (0:25 – 0:55 | 30 detik)
* **Judul Layar:** `6 Langkah Pengamanan File Konfigurasi ke Ceph S3`
* **Langkah di Layar:**
  1. `Ambil Teks` &rarr; Tarik konfigurasi asli dari router via SSH (`Plaintext`).
  2. `Hitung SHA-256` &rarr; Cek apakah isi berubah dan simpan sidik jari ke database.
  3. `Kompresi zlib` &rarr; Perkecil ukuran teks 70%–85%.
  4. `Salt & Kunci Berkas` &rarr; Buat Salt 16 byte dan hitung kunci unik `K_file`.
  5. `Enkripsi AES-128-GCM` &rarr; Buat IV 12 byte, kunci data, dan buat Tag GMAC 16 byte.
  6. `Simpan ke Ceph S3` &rarr; Gabungkan semua bagian dan unggah lewat HTTPS.
* **Narasi:**
  > "Berikut enam langkah pengamanan saat backup berjalan. *(jeda 1 detik)* Sistem mengambil teks konfigurasi router, menghitung nilai SHA-256, lalu mengecilkan ukurannya dengan kompresi zlib. *(jeda 1 detik)* Setelah itu, sistem membuat Salt acak dan kunci khusus berkas, lalu mengunci data beserta segel pengaman Tag GMAC menggunakan AES-128-GCM sebelum dikirim ke Ceph S3."

---

### Scene 3 — Tahap 1: Sidik Jari Data `SHA-256` (0:55 – 1:25 | 30 detik)
* **Judul Layar:** `Tahap 1: Menghitung Sidik Jari Asli & Cek Perubahan (SHA-256)`
* **Rumus di Layar:**
  ```text
  object_sha256  = Hex( SHA-256( raw_bytes ) )
  content_sha256 = Hex( SHA-256( UTF8( normalize_config(text) ) ) )

  Panjang Hasil  = 256 bit = 32 Byte = 64 karakter heksadesimal
  ```
* **Narasi:**
  > "Sebelum dikunci, teks konfigurasi dihitung nilai hash SHA-256 sepanjang 64 karakter. *(jeda 1,5 detik)* Object SHA-256 berguna mengecek bahwa file tidak rusak saat dipulihkan nanti. *(jeda 1,5 detik)* Content SHA-256 berguna mengecek apakah konfigurasi berubah dibanding backup kemarin, sehingga file yang sama tidak perlu diunggah berulang kali."

---

### Scene 4 — Tahap 2: Pembukaan Kunci Vault & Manifest via `PBKDF2` (1:25 – 2:00 | 35 detik)
* **Judul Layar:** `Tahap 2: Membuka Kunci Repositori (Vault NBV1 & Manifest NBM1)`
* **Rumus di Layar:**
  ```text
  Alur Kunci:
    1. Vault (NBV1)    : APP_SECRET (.env)   --[PBKDF2 100k]--> Master Password
    2. Manifest (NBM1) : Master Password     --[PBKDF2 100k]--> DEK 128-bit (16 Byte)

  Rumus KDF:
    K_derived = PBKDF2-HMAC-SHA256(Password, Salt_16B, 100.000 putaran, 16 Byte)
    Beban Hash = 2 × 100.000 = 200.000 operasi SHA-256
    Header AAD = Magic(4B) || Salt(16B) || IV(12B) = 32 Byte
  ```
* **Narasi:**
  > "Untuk mendapatkan kunci utama repositori atau DEK 128-bit, sistem menggunakan mekanisme PBKDF2 sebanyak seratus ribu putaran. *(jeda 1,5 detik)* Pengulangan ini sengaja dilakukan agar tebakan kata sandi secara paksa menjadi sangat lambat. Setelah terbuka, DEK disimpan sementara di memori agar proses backup banyak perangkat tetap cepat."

---

### Scene 5 — Tahap 3: Kompresi `zlib`, `Salt 16B`, dan Kunci File `K_file` (2:00 – 2:35 | 35 detik)
* **Judul Layar:** `Tahap 3: Kompresi zlib, Salt Acak 16B & Kunci Berkas K_file`
* **Rumus di Layar:**
  ```text
  1. Kompresi Sebelum Enkripsi (zlib Level 6 + Adler-32):
     P_comp = zlib.compress(raw_bytes, level=6)
     Rasio  = (|P_comp| / |raw_bytes|) × 100%

  2. Salt Acak & Kunci Khusus Berkas (16 Byte = 128 bit):
     Salt   = os.urandom(16)                      [16 Byte acak OS]
     K_file = SHA-256(K_master || Salt)[0..15]    [16 Byte kunci unik file ini]
  ```
* **Narasi:**
  > "Pertama, file konfigurasi dimampatkan dengan zlib level 6 sebelum dienkripsi, menyusutkan ukurannya hingga 85 persen. *(jeda 1,5 detik)* Selanjutnya, sistem mengambil 16 byte angka acak murni bernama Salt, lalu menggabungkannya dengan kunci utama dan dihitung lewat SHA-256 untuk menghasilkan kunci 16 byte khusus bagi file tersebut."

---

### Scene 6 — Tahap 4A: Inisialisasi `IV 12 Byte` & Persiapan Mesin `AES-128-GCM` (2:35 – 3:05 | 30 detik)
* **Judul Layar:** `Tahap 4A: Pembentukan IV 12 Byte, Counter J0 & Subkey H`
* **Rumus di Layar:**
  ```text
  1) IV Acak (96-bit) :  IV = os.urandom(12)              [12 Byte NIST SP 800-38D]
  2) Counter Awal     :  J0 = IV || 0x00000001            [16 Byte]
  3) Subkey Pengali   :  H  = AES-128(K_file, 16B Nol)    [Untuk hitung Tag GMAC]
  ```
* **Narasi:**
  > "Mesin AES-128-GCM lalu mengambil 12 byte angka acak sebagai IV, sehingga hasil enkripsi selalu berbeda walaupun teks aslinya sama. *(jeda 1,5 detik)* Dari IV dibentuk counter awal J0, serta subkey H untuk menghitung segel pengaman Tag GMAC."

---

### Scene 7 — Tahap 4B: Enkripsi 10 Putaran `AES-128-GCM` (`GCTR`) (3:05 – 3:40 | 35 detik)
* **Judul Layar:** `Tahap 4B: Enkripsi Mode Counter (GCTR) — 10 Putaran AES-128`
* **Rumus di Layar:**
  ```text
  Jumlah Blok Counter:
    n = ⌈ |P_comp| / 16 ⌉   (pembulatan ke atas tiap 16 byte)

  Perhitungan per Blok (i = 1, 2, ..., n):
    CB_i = inc32^i(J0)
    C_i  = P_i ⊕ AES-128(K_file, CB_i)   [10 putaran FIPS 197]

  Ukuran Ciphertext |C| = |P_comp|  (Tidak perlu padding tambahan)
  ```
* **Narasi:**
  > "Data terkompresi dibagi menjadi blok-blok 16 byte. *(jeda 1,5 detik)* Setiap nomor counter masuk ke 10 putaran AES-128 untuk menghasilkan deretan byte acak, lalu digabungkan dengan operasi XOR terhadap data asli. Karena bekerja per aliran, panjang ciphertext sama persis dengan data input tanpa perlu padding."

---

### Scene 8 — Tahap 4C: Perhitungan Segel Keutuhan `GHASH` & `Tag GMAC 16B` (3:40 – 4:15 | 35 detik)
* **Judul Layar:** `Tahap 4C: Segel Keutuhan Data GHASH & Tag GMAC (16 Byte)`
* **Rumus di Layar:**
  ```text
  Susunan Input Autentikasi (AAD kosong -> fokus penuh pada Ciphertext):
    X_input = C || 0^u || [0]_64 || [|C|_bit]_64
    Total Blok GHASH: m = n (blok Ciphertext genap) + 1 (blok panjang bit)

  Perkalian Medan Galois GF(2^128):
    Y_0 = 0^128
    Y_i = (Y_{i-1} ⊕ X_i) · H   mod (x^128 + x^7 + x^2 + x + 1)

  Tag Pengaman GMAC (16 Byte):
    T = Y_m ⊕ AES-128(K_file, J0)
  ```
* **Narasi:**
  > "Bersamaan dengan itu, mesin menghitung segel pengaman bernama Tag GMAC sepanjang 16 byte melalui perkalian polinomial Galois. *(jeda 1,5 detik)* Tag ini mengikat keutuhan seluruh ciphertext dan parameter kunci, sehingga perubahan sekecil 1 bit pun pasti akan ketahuan."

---

### Scene 9 — Tahap 5: Susunan File Final di Ceph S3 (Overhead 44 Byte) (4:15 – 4:45 | 30 detik)
* **Judul Layar:** `Susunan Akhir Berkas Backup di Ceph S3 (Overhead Tetap 44 Byte)`
* **Rumus di Layar:**
  ```text
  Bentuk File di S3 = [Salt 16B] || [IV 12B] || [Ciphertext M Byte] || [Tag GMAC 16B]

  Overhead Tetap = 16 (Salt) + 12 (IV) + 16 (Tag GMAC) = 44 Byte
  Total Ukuran   = M + 44 Byte
  Ukuran Minimal = 44 Byte
  ```
* **Narasi:**
  > "Keempat bagian kemudian digabung berurutan: 16 byte Salt di depan, diikuti 12 byte IV, bagian tengah Ciphertext, dan 16 byte Tag GMAC di bagian belakang. *(jeda 1,5 detik)* Total tambahan ukuran komponen keamanannya hanya 44 byte."

---

### Scene 10 — Studi Kasus Bagian 1: Hitung Kompresi & Blok `GCTR` (4:45 – 5:25 | 40 detik)
* **Judul Layar:** `Contoh Hitungan Nyata (1/2): Sampel Konfigurasi Router 2.964 Byte`
* **Hitungan di Layar:**
  ```text
  Diketahui (Data Uji Nyata Server):
    Ukuran Konfigurasi Asli = 2.964 Byte (2,89 KB)
    Setelah Kompresi zlib   =   439 Byte (0,43 KB)  -> Menyusut 85,19%

  Hitung Jumlah Blok Counter AES-128 (GCTR):
    n = ⌈ 439 / 16 ⌉ = 28 blok
      ↳ 439 ÷ 16 = 27 sisa 7
      ↳ Terdiri dari 27 blok penuh (16B) + 1 blok sisa (7B)
  ```
* **Narasi:**
  > "Mari kita hitung dengan angka nyata dari pengujian server. *(jeda 1 detik)* File konfigurasi router asli berukuran 2.964 byte, setelah dimampatkan dengan zlib menyusut menjadi hanya 439 byte. *(jeda 2 detik)* Jika dibagi 16 byte per blok, 439 dibagi 16 menghasilkan 27 blok penuh dengan sisa 7 byte. Jadi mesin membutuhkan 28 blok GCTR."

---

### Scene 11 — Studi Kasus Bagian 2: Hitung Blok `GHASH` & Total di Ceph S3 (5:25 – 6:05 | 40 detik)
* **Judul Layar:** `Contoh Hitungan Nyata (2/2): Blok GHASH & Total Ukuran di Ceph S3`
* **Hitungan di Layar:**
  ```text
  Hitung Blok GHASH (Medan Galois):
    Blok sisa 7B digenapkan sementara di RAM (pad 9B nol)
    m = 28 (Ciphertext) + 1 (Length Block 16B) = 29 blok perkalian

  Hitung Ukuran Akhir File di Ceph S3:
    Total S3 = 16 (Salt) + 12 (IV) + 439 (Ciphertext) + 16 (Tag GMAC)
             = 483 Byte (0,47 KB)

  Penghematan Ruang Akhir = (1 - 483 / 2.964) × 100% = 83,70%
  ```
* **Narasi:**
  > "Di tahap GHASH, 28 blok ciphertext ditambah 1 blok panjang data menghasilkan total 29 blok perkalian. *(jeda 1,5 detik)* Jika seluruh bagian file dijumlahkan, 16 byte Salt, 12 byte IV, 439 byte ciphertext, dan 16 byte Tag GMAC menghasilkan ukuran akhir 483 byte. *(jeda 1,5 detik)* Meski sudah diamankan AES-128-GCM, ruang simpan di S3 tetap hemat 83,70 persen."

---

### Scene 12 — Alur Pemulihan (*Restore*) & Validasi Dua Lapis (*Fail-Closed*) (6:05 – 6:45 | 40 detik)
* **Judul Layar:** `Pemulihan Data & Validasi Dua Lapis (Tag GMAC + SHA-256)`
* **Teks di Layar:**
  ```text
  Pemeriksaan Ketat Saat Restore:
    1. Ukuran file >= 44 Byte
    2. Hitung K_file = SHA-256(K_master || Salt)[0..15]
    3. Gerbang 1: Tag GMAC harus cocok (beda 1 bit / kunci salah -> DITOLAK)
    4. Dekripsi -> Dekompresi zlib -> Gerbang 2: SHA-256 == Catatan Database
  ```
* **Narasi:**
  > "Saat administrator memulihkan file, sistem melakukan pemeriksaan dua lapis. *(jeda 1 detik)* Gerbang pertama mengecek Tag GMAC: bila Salt, IV, Ciphertext, atau Tag diubah walau hanya satu bit, atau kunci yang dimasukkan salah, proses langsung ditolak tanpa membuka data. *(jeda 1,5 detik)* Jika Tag cocok, data dibuka, dimekarkan, dan nilai SHA-256-nya dicocokkan ulang dengan database sebelum file dikirim ke admin."

---

## BAGIAN C — Prompt Opsional untuk Aset Visual Latar Belakang

Jika ingin membuat ilustrasi latar di Canva Media:
* **Background Intro:**
  > `Clean dark navy #0A0F18 network operations center visual, glowing blue and emerald data flow lines connecting router icons into an encrypted object storage cube, minimalist enterprise cybersecurity style, no random text`
* **Ilustrasi Blok File S3:**
  > `Clean flat technical diagram of a binary packet split into 4 horizontal blocks labeled cleanly in isometric dark slate theme #111A28, cyan emerald amber and rose highlights, minimalist modern UI style, no gibberish text`
