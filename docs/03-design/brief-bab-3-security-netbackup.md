# Brief Penyusunan BAB III — Topik Security (Implementasi AES-128-GCM untuk Pengamanan File Backup Konfigurasi Perangkat Jaringan pada S3-Compatible Storage melalui Aplikasi NetBackup)

> **Acuan Pedoman:** *Panduan Topik Tugas Akhir Program Studi Teknik Informatika Fakultas Teknologi Informasi Universitas Budi Luhur (Berlaku Mulai Periode Semester Genap 2024/2025)* — **Topik `2.17 Security` (Hal. 29–30)**, **Struktur BAB III (Hal. 39–40)**, dan **Aturan Penulisan & Sidang (Hal. 36–43)**.  
> **Judul Tugas Akhir (Sesuai BAB I pada `TA-Master.md`):** *Implementasi AES-128-GCM untuk Pengamanan File Backup Konfigurasi Perangkat Jaringan pada S3-Compatible Storage Melalui Aplikasi NetBackup di PT Lucky Mom Indonesia*.  
> **Sumber Keselarasan (Revisi 25 Desember 2026):** (1) **BAB I dan BAB II** pada [`TA-Master.md`](TA-Master.md) (rumusan masalah, batasan, tujuan, landasan teori, dan Tabel 2.1); (2) [`PANDUAN-TOPIK-TI.md`](PANDUAN-TOPIK-TI.md) (A5 isi BAB III dan A6 indikator Security); (3) [`Summary-Jurnal.md`](Summary-Jurnal.md) (9 artikel jurnal + 1 skripsi); (4) **kode project `network-backup`** (`backend/app/crypto`, `services`, `api`, `models`, `core/security_middleware.py`, `nginx/nginx.conf`, `frontend/`); (5) keterangan topologi jaringan PT Lucky Mom Indonesia dari peneliti (24 Desember 2026). Bila brief berbeda dengan BAB I–II, **BAB I–II menjadi acuan** dan perbedaan yang belum terselesaikan ditandai `[KONFIRMASI]`. **Urutan prioritas sumber bagi penyusun BAB III sampai BAB V** ada pada Bagian 4 butir 15, dan pemetaan label brief terhadap nomor pada `TA-Master.md` pada Bagian 4 butir 16.  
> **Pemisahan BAB III dan BAB IV (Panduan Hal. 39–41):** brief ini hanya memuat **rancangan** (BAB III). Hasil aktual, tabel hasil, lingkungan percobaan (spesifikasi *hardware* dan *software*), rincian implementasi, dan tampilan layar dipindahkan ke **Bagian 5** sebagai bahan BAB IV. Flowchart rinci enkripsi dan dekripsi (Flowchart 2 dan 3) ada di **Bagian 5.7**. Kerangka penutup (BAB V) ada di **Bagian 6**, sedangkan keputusan atas ketidaksesuaian BAB I–III terhadap tuntutan BAB IV–V, beserta butir yang masih menunggu, ada di **Bagian 7**.

---

## 1. Posisi & Ruang Lingkup Inti Penelitian

Seluruh isi **BAB III** berpijak pada dua batasan narasi berikut agar tetap lurus terhadap kedua **Rumusan Masalah** pada BAB I:

1. **Aplikasi NetBackup Sudah Berjalan Sebelumnya (Bukan Membangun dari Awal):**  
   PT Lucky Mom Indonesia telah mengoperasikan aplikasi **NetBackup** pada infrastruktur eksisting untuk mengambil salinan konfigurasi enam jenis perangkat jaringan (firewall, DMZ switch, router, core switch, distribution switch, dan access point; BAB I Subbab 1.1) via SSH dan mengunggahnya ke **Ceph Object Gateway (RGW)** yang menyediakan antarmuka *S3-compatible storage*. Pada versi awal, berkas backup disimpan ke bucket Ceph **tanpa kompresi dan tanpa enkripsi**, sehingga isi pengaturan perangkat jaringan dapat terbaca secara langsung dan belum memiliki pemeriksaan autentikasi integritas berkas.
2. **Fokus Kontribusi Tugas Akhir (*Pengamanan Objek Backup di Ceph S3*):**  
   Penelitian ini memperkuat aplikasi NetBackup eksisting secara spesifik pada **alur pengamanan berkas backup sebelum diunggah dan saat dipulihkan dari Ceph RGW**, melalui:
   * **Enkripsi & Autentikasi Objek Backup ([`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py) & [`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243)):** Pengamanan payload objek S3 memakai **AES-128-GCM** sebagai algoritma inti (menghasilkan `Ciphertext` dan `Tag GCM`; `AAD = None`) melalui pustaka `AESGCM`, dengan paket `Salt 16B || IV 12B || Ciphertext || Tag GCM 16B`. Komponen pendukung: kompresi **`zlib` level 6** sebelum enkripsi, penurunan kunci (SHA-256 dan PBKDF2-HMAC-SHA256), pembanding byte asli **`object_sha256`**, serta **`content_sha256`** untuk mendeteksi perubahan isi (bukan fungsi pengamanan). Pada alur aplikasi operasional, `master_password` repositori (tersimpan terenkripsi pada `storage_repositories.master_key_encrypted`) didekripsi di server `ceph03` memakai `APP_SECRET` (`.env`), lalu langsung diturunkan di luar bucket S3 menjadi kunci induk `K_master` (SHA-256 dari `master_password`, 16 byte) dan kunci file `K_file` per berkas (PBKDF2-HMAC-SHA256, 100.000 iterasi, `Salt` 16 byte; BAB I Batasan #3) (`repo_manifest.enc` di Ceph S3 hanya menandai inisialisasi bucket dan memverifikasi `master_password` saat *Unlock*, disertai *fallback* pembacaan untuk arsip historis pra-pembaruan). Sedangkan pada eksekusi uji terisolasi (`benchmark_crypto_test.py` tanpa `S3Service`), bahan kunci dibaca dari variabel `BACKUP_MASTER_KEY` pada `.env`.
   * *(Catatan ruang lingkup: pembahasan mendalam algoritma pembungkus brankas kredensial `NBV1` dan penanda manifest `NBM1` maupun penambahan menu antarmuka baru di luar alur pengamanan berkas S3 tidak menjadi fokus utama BAB III, namun keterkaitan asal kunci `master_password` tetap dicantumkan secara tepat.)*
3. **Pilihan Enkripsi Sisi Klien (BAB I Subbab 1.1 & Batasan #5; BAB II Subbab 2.3.2):**  
   Ceph RGW menyediakan *server-side encryption* (SSE), yaitu RGW menerima file yang belum terenkripsi lalu mengenkripsinya sebelum disimpan. Penelitian ini memilih **enkripsi sisi klien**: NetBackup mengenkripsi file sebelum dikirim, kunci tidak dikirim ke penyimpanan, sehingga kredensial S3 saja tidak cukup untuk membaca isi file backup. SSE pada Ceph tidak dibahas.

**Tabel Keselarasan BAB I–II terhadap BAB III (Acuan Pemeriksaan Konsistensi):**

| Unsur pada BAB I–II (`TA-Master.md`) | Isi menurut BAB I–II | Penerapan pada BAB III |
| :--- | :--- | :--- |
| **Objek (1.1, 1.3 #1)** | File backup konfigurasi enam jenis perangkat: firewall, DMZ switch, router, core switch, distribution switch, access point | Subbab 3.1 (Tabel 3.1, 6 baris) dan topologi Subbab 3.3.A |
| **Rumusan Masalah #1 (1.2)** | Merancang dan menerapkan enkripsi dan dekripsi dengan AES-128-GCM pada NetBackup, dari sebelum unggah ke Ceph RGW sampai dipulihkan | Subbab 3.3 serta `UJI-01`, `UJI-02` |
| **Rumusan Masalah #2 (1.2)** | Hasil pengujian keamanan dan kinerja, melalui uji terkontrol dan pengamatan akses internet 14 hari | Subbab 3.4: `UJI-01` s.d. `UJI-04` dan `UJI-06`, `Tabel 3.4b`, `UJI-05` (`Tabel 3.4c`, `3.4d`) |
| **Batasan #2** | Keutuhan file terenkripsi diperiksa dengan tag autentikasi | Gerbang 1 (Tag GCM) |
| **Batasan #3** | Kunci induk dari kata sandi repository dengan SHA-256; kunci file dari kunci induk + *salt* acak dengan PBKDF2-HMAC-SHA-256, 100.000 iterasi | `_resolve_master_key` dan `derive_file_key` (Subbab 3.3.B.2) |
| **Batasan #4** | SHA-256 membandingkan file asli dengan file hasil pemulihan | Gerbang 2 (`object_sha256`) |
| **Batasan #5, #6** | Enkripsi sisi klien; kompresi sebelum enkripsi | Posisi penelitian (butir 3 di atas); `zlib` level 6 → AES-128-GCM |
| **Batasan #7, #8, #9** | Perlindungan bergantung pada kekuatan kata sandi; kata sandi dibuat satu kali; KMS/HSM dan penggantian kunci tidak dibahas | Keterbatasan pada Subbab 3.2 butir 3 |
| **Batasan #10** | Pemulihan berakhir saat file lolos pemeriksaan diterima tim TI | Alur Unduh (Subbab 3.3.B.1) |
| **Batasan #11, #13** | Versi awal sebagai pembanding; waktu dan ukuran dibahas sebagai dampak keseluruhan alur; evaluasi 5 aspek | Subbab 3.2 butir 1 dan `Tabel 3.4b` |
| **Batasan #12** | Uji terkontrol memakai bucket khusus pengujian; file operasional tidak diubah | Bucket `gcm-test` (Subbab 3.1, 3.4.B) |
| **Batasan #14** | Pengamatan domain publik minimal 14 hari berdasarkan log; bukan jaminan aman | `UJI-05`, `Tabel 3.4c`, `Tabel 3.4d` |
| **Tujuan #2 butir a–d (1.4)** | Keterbacaan; kesesuaian hasil pemulihan; respons terhadap perubahan file dan kunci salah; waktu, ukuran, aktivitas akses, dan indikasi serangan | Pemetaan pada Subbab 3.4.A butir 1 |
| **BAB II 2.3.2, 2.4.2, 2.4.3, 2.5, 2.6** | Enkripsi sisi klien; GCM dan tag (Dworkin, 2007; McGrew & Viega, 2004); PBKDF2 dan *salt* (Turan dkk., 2010); SHA-256 tanpa kunci berbeda dari tag; kompresi `zlib` sebelum enkripsi (Deutsch, 1996) | Tabel rancangan urutan enkripsi dan dekripsi (Subbab 3.3.B.2), Flowchart 2 dan 3 (BAB IV, Bagian 5.7), `derive_file_key`, Gerbang 1 vs Gerbang 2, urutan `zlib` → AES-GCM |
| **BAB II 2.7, Tabel 2.1** | 10 rujukan penelitian terdahulu | Subbab 3.2 butir 2 (tabel 10 baris) |

*(Istilah BAB I–II dipakai pada narasi: **file backup konfigurasi**, **kunci induk** (`K_master`), **kunci file** (`K_file`), dan **tag autentikasi** (`Tag GCM`); simbol dan nama fungsi kode ditulis dalam tanda kutip balik.)*

---

## 2. Peta Kepatuhan Indikator Kelulusan Topik `2.17 Security` (Hal. 29–30)

| Indikator Kelulusan Topik Security (Panduan Hal. 30) | Implementasi Konkret dalam BAB III |
| :--- | :--- |
| **Utama:** Mahasiswa **dapat membuat dan menjelaskan aplikasi berbasis security** yang diusulkan | Menjelaskan penerapan pengamanan berkas backup S3 dengan **AES-128-GCM** pada aplikasi **NetBackup** eksisting (FastAPI + Celery + PostgreSQL + Ceph RGW). |
| **a.** Menggunakan metode atau algoritma pengamanan | **Algoritma pengamanan inti: AES-128-GCM** (kunci 128-bit). Satu algoritma ini menghasilkan dua keluaran sekaligus: *Ciphertext* untuk kerahasiaan isi file dan *Tag GCM* untuk mendeteksi perubahan data atau kunci yang salah. *Tag GCM* adalah bagian dari AES-GCM, **bukan komponen tambahan**. Komponen lain berstatus **pendukung**: penurunan kunci (SHA-256 dan PBKDF2-HMAC-SHA256), kompresi `zlib`, dan pembanding `object_sha256`. Pembagian peran dirinci pada tabel di bawah. |
| **b.** Memberikan penjelasan **urutan langkah kerja** metode pengamanan | Menguraikan masalah, topologi, alur ringkas Backup (`ambil konfigurasi -> hitung hash -> kompresi -> enkripsi -> simpan`), alur ringkas Unduh (`ambil objek -> autentikasi & dekripsi -> dekompresi -> cocokkan hash -> serahkan ke admin bila lolos`), yang digambarkan pada Flowchart 1a dan 1b, lalu detail parameter AES-128-GCM pada Subbab 3.3. |
| **c.** **Menunjukkan algoritma yang digunakan** *(dan harus sesuai program — hal. 43 poin 9)* | **Di BAB III:** merancang urutan langkah enkripsi dan dekripsi beserta masukan dan keluarannya (tabel rancangan pada Subbab 3.3.B.2) dan memisahkan bagian yang dikodekan langsung pada `payload_crypto.py` (validasi kunci, `zlib`, `Salt`/`IV`, `K_file`, pemotongan paket) dari bagian yang dikerjakan pustaka `AESGCM`. **Di BAB IV / Demo:** Flowchart 2 dan 3 (mekanisme AES-GCM menurut **NIST SP 800-38D, Dworkin, 2007**), *pseudocode*, serta kode sumber `payload_crypto.py` dan `s3_service.py` yang konsisten dengan BAB III (Bagian 5.7). |
| **d.1 & d.2.** Membuat **skema / topologi jaringan** + **deskripsi jelas** yang menunjukkan letak pengamanan dan sisi yang diamankan | Menampilkan **satu topologi gabungan** PT Lucky Mom Indonesia: `Internet -> Firewall`, lalu terbagi dua. **Segmen server (DMZ):** `Firewall -> DMZ Switch -> Reverse Proxy (ceph01, ceph02, ceph03) -> NetBackup di ceph03`; data backup disimpan di Ceph RGW dan direplikasi pada tiga node (`ceph01`, `ceph02`, `ceph03`). **Segmen pengguna internal:** `Firewall -> Router -> Core Switch -> Distribution Switch -> Access Point`. Disertai penanda **letak pengamanan di `ceph03`** dan **sisi yang diamankan pada objek S3 di cluster Ceph**. |
| **d.3.** **Testing langsung jaringan internet minimal 14 hari** (bukan hanya jaringan lokal / diserang sendiri) | Merancang skenario pengamatan pada server `ceph03` yang terhubung internet publik minimal **14 hari berturut-turut** (336 jam) untuk mencatat **indikasi percobaan serangan/pemindaian dari IP publik eksternal beserta respons sistemnya** (`system_audit_logs` & Nginx logs, terpisah dari aktivitas internal peneliti), di samping uji fungsional Ceph dan unduhan aplikasi. Sesuai Batasan #14 BAB I dan catatan Panduan (A6), hasil pengamatan hanya menggambarkan aktivitas pada periode tersebut dan bukan jaminan aplikasi aman dari seluruh serangan. |

**Peran komponen pengamanan pada NetBackup** *(acuan penulisan Subbab 3.3; Tag GCM bukan tambahan, melainkan keluaran AES-GCM)*

| Komponen | Peran | Keterangan |
| :--- | :--- | :--- |
| **AES-128-GCM** | **Inti** | Mengenkripsi `P_comp` menjadi `Ciphertext` dan membentuk `Tag GCM` |
| **Tag GCM (16 byte)** | **Inti** *(keluaran AES-GCM)* | Bukan komponen terpisah; diperiksa saat dekripsi (Gerbang 1) |
| **PBKDF2-HMAC-SHA256** | Pendukung *(pengelolaan kunci)* | Membentuk `K_file` dari `K_master` dan `Salt`; tidak memproses isi file |
| **SHA-256 atas `master_password`** | Pendukung *(pengelolaan kunci)* | Membentuk `K_master` 16 byte |
| **`zlib` level 6** | Pendukung *(efisiensi)* | Memadatkan data sebelum enkripsi; tidak memberi perlindungan |
| **`object_sha256`** | Pendukung *(pemeriksaan)* | Pembanding byte asli tanpa kunci (Gerbang 2) |
| **`content_sha256`** | Pendukung *(bukan pengamanan)* | Mendeteksi perubahan isi (*deduplication*) dan membentuk `s3_key` |

**Alasan PBKDF2-HMAC-SHA256 digolongkan pendukung:** AES-128-GCM adalah satu-satunya komponen yang mengubah isi file menjadi `Ciphertext` dan membentuk `Tag GCM`. PBKDF2 tidak memproses isi file; fungsinya hanya menyiapkan kunci `K_file` yang dipakai AES-GCM. Kekuatan PBKDF2 tetap penting karena menentukan ketahanan `K_file` terhadap penebakan `master_password` (BAB I Batasan #3 dan #7; BAB II Subbab 2.4.3), sehingga ia ditulis sebagai **pendukung pengelolaan kunci**, bukan sebagai algoritma pengamanan inti.

---

## 3. Panduan Penulisan Per Subbab BAB III (Struktur Wajib Hal. 39–40)

Sesuai Pedoman Tugas Akhir halaman 39–40, **BAB III METODOLOGI PENELITIAN** disusun dalam **7 subbab wajib** berikut:

---

### Subbab 3.1 Data Penelitian
* **Ketentuan Panduan:** Berisi penggunaan dataset atau sumber data yang digunakan.
* **Hal yang Ditulis:**
  1. **Sumber Data Eksisting:** Salinan berkas konfigurasi perangkat jaringan PT Lucky Mom Indonesia (`firewall`, `DMZ switch`, `router`, `core switch`, `distribution switch`, dan `access point`; BAB I Subbab 1.1) yang dikumpulkan oleh aplikasi NetBackup eksisting di `ceph03` via SSH.
  2. **Pembagian & Format Data Pengujian:**
     * *Data Uji Terkendali (Bucket Khusus Pengujian `gcm-test` & Eksekusi Lokal):* Salinan konfigurasi perangkat uji yang diproses pada **tumpukan aplikasi dan bucket terpisah** (`network-backup-testing`, repositori `gcm-test`) agar berkas operasional tidak berubah selama percobaan *(Batasan Masalah #12 BAB I)*. Format berkas konfigurasi mengikuti nilai nyata pada kolom **`config_objects.extension`** sesuai driver perangkat (`.rsc` untuk MikroTik RouterOS, `.text` untuk Ruijie AP, `.txt` untuk Ruijie Switch dan Sangfor NSF, serta ekstensi driver kustom seperti `.cfg`). Skrip [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py) dipakai pada `UJI-04` (uji kunci salah secara terisolasi) dengan sampel nyata `gcm-test` bila tersedia, atau sampel sintetis `RGOS` representatif bila diuji tanpa koneksi DB/S3.
     * *Data Pengamatan Internet 14 Hari:* Rekaman lalu lintas HTTP/HTTPS nyata yang masuk dari internet publik ke `ceph03` selama **14 hari kalender berturut-turut** (336 jam, rentang tanggal `... s.d. ...`, dimulai **sesudah implementasi final terpasang di `ceph03`**), bersumber dari:
       1. **Log akses Nginx** dalam format **teks per baris** (diekspor harian dari container `nginx` ke berkas arsip host);
       2. **Tabel PostgreSQL `system_audit_logs`** dalam format **baris tabel relasional** dengan kolom `details` bertipe **`JSONB`**, yang dapat diekspor ke format **`.xlsx` dan `.pdf`** melalui menu **`Audit & Security Logs`**.
  3. **Keabsahan Data Riset:** Penelitian pada lingkungan PT Lucky Mom Indonesia disertai **Surat Keterangan Riset resmi perusahaan** *(syarat wajib hal. 36 poin 9 dan hal. 38 poin q)*.
  4. **Detail Perangkat dan File Konfigurasi (Tabel 3.1):** Merek dan model mengikuti Tabel 3.1 pada draf BAB III (`TA-Master.md`); pemetaan peran → driver dan ekstensi mengikuti kode aplikasi. Jumlah sampel, hostname, ukuran file, dan `object_sha256` per sampel merupakan hasil pencatatan, sehingga disajikan pada BAB IV (Bagian 5.2) dan bukan pada BAB III.

**Tabel 3.1 — Detail perangkat dan file konfigurasi**

| No | Jenis Perangkat | Merek | Model | Driver | Ekstensi |
| :---: | :--- | :--- | :--- | :--- | :---: |
| 1 | **Firewall** | Sangfor | NSF-1100A-I | `sangfor_nsf` | `.txt` |
| 2 | **DMZ Switch** | Ruijie | S2910-24GT4XS-E | `ruijie_switch` | `.txt` |
| 3 | **Router** | MikroTik | CCR1016-12G | `mikrotik_routeros` | `.rsc` |
| 4 | **Core Switch** | Ruijie | S5350-24GT4XS-E | `ruijie_switch` | `.txt` |
| 5 | **Distribution Switch** | Ruijie | S2910-24GT4XS-E | `ruijie_switch` | `.txt` |
| 6 | **Access Point (`AP`)** | Ruijie | AP840-I dan AP850-AR(V3) | `ruijie_ap` | `.text` |

*(Catatan: pemetaan peran → driver mengikuti driver terdaftar pada `backend/app/drivers/` (`sangfor_nsf`, `ruijie_switch`, `mikrotik_routeros`, `ruijie_ap`); ekstensi mengikuti `config_objects.extension`. `[KONFIRMASI: apakah keenam jenis perangkat seluruhnya dimasukkan sebagai sampel uji]`.)*

---

### Subbab 3.2 Metode Pembanding
* **Ketentuan Panduan:** Hubungan topik usulan TA dengan penelitian sebelumnya; jelaskan perbedaan kelebihan/kekurangan, dataset/objek, dan tahapannya.
* **Hal yang Ditulis:**
  1. **Pembanding Utama — Alur NetBackup Versi Awal vs NetBackup Sesudah Penguatan AES-128-GCM:**
     * Membandingkan kondisi awal NetBackup di PT Lucky Mom Indonesia melawan rancangan sesudah penguatan tanpa mengklaim hasil sebelum diuji:

| Aspek Perbandingan | NetBackup Versi Awal (Pembanding Eksisting) | NetBackup Versi Baru (Usulan AES-128-GCM) | Aspek yang Dievaluasi pada Penelitian |
| :--- | :--- | :--- | :--- |
| **Kompresi Sebelum Simpan** | Tidak ada (teks diunggah polos) | Kompresi `zlib` level 6 sebelum enkripsi | Penghematan ukuran penyimpanan bergantung pada karakteristik tiap sampel |
| **Algoritma Enkripsi** | Tidak ada enkripsi objek | **AES-128-GCM** (`K_file` 128-bit dari `K_master` + `Salt 16B` melalui PBKDF2-HMAC-SHA256 100.000 iterasi, `IV 12B`) | Mengacak isi konfigurasi sebelum disimpan ke Ceph S3 |
| **Keterbacaan di Ceph RGW** | Terbaca langsung sebagai *plaintext* | Tidak terbaca tanpa bahan kunci yang sah pada server | Kerahasiaan isi konfigurasi saat disimpan (*confidentiality*) |
| **Validasi Keaslian Data (Gerbang 1)** | Tidak ada tag autentikasi | Pemeriksaan **Tag GCM (16 byte)** melalui `AESGCM.decrypt` | Digunakan untuk mendeteksi modifikasi objek terenkripsi atau kunci salah |
| **Validasi Keutuhan Teks (Gerbang 2)** | Tidak ada pembandingan saat restore | Pencocokan **`object_sha256`** terhadap byte asli di DB | Memverifikasi kesamaan byte hasil pemulihan dengan data sebelum enkripsi |
| **Tambahan Header/Tag S3** | `0 byte` | Tetap **`44 byte`** (`16B Salt + 12B IV + 16B Tag`) | Tambahan ukuran tetap tanpa *padding* blok |

  2. **Pembanding Penelitian Terdahulu (Selaras dengan BAB I, BAB II Tabel 2.1, dan `Summary-Jurnal.md`):**

*(Disajikan sebagai kartu per rujukan agar terbaca pada layar sempit dan dapat dicocokkan satu per satu dengan Tabel 2.1 BAB II. Pada naskah Word final, setiap kartu menjadi satu baris tabel 6 kolom.)*

**1. Ruswandi & Windarto (2022)**

- **Objek data:** Kolom tertentu basis data helpdesk
- **Metode / teknologi utama:** AES-128 dan Vigenere berurutan
- **Lokasi simpan / lingkungan:** PHP/MySQL
- **Fokus pengujian:** Fungsi aplikasi dan keterbacaan data pada akses tabel
- **Celah / pembeda penelitian ini:** Bukan file backup utuh dan tidak memakai mode GCM

**2. Kaaffah dkk. (2025)**

- **Objek data:** DOCX, PDF, XLSX
- **Metode / teknologi utama:** AES-128; SHA-256 untuk kunci contoh dan untuk kredensial berbasis *salt*
- **Lokasi simpan / lingkungan:** Sistem dokumen web lokal
- **Fokus pengujian:** Enkripsi, pemulihan, ukuran, dan waktu
- **Celah / pembeda penelitian ini:** Bukan konfigurasi jaringan pada S3; mode GCM belum dipastikan; verifikasi integritas file masih pengembangan lanjutan

**3. Hernandi & Chandra (2024)**

- **Objek data:** File rekam medis JPG/PDF
- **Metode / teknologi utama:** AES-256 dilanjutkan AES-GCM 256 bit
- **Lokasi simpan / lingkungan:** Sistem rekam medis web
- **Fokus pengujian:** *Black-box*, perubahan keluaran, dan pemulihan
- **Celah / pembeda penelitian ini:** Dua lapis enkripsi pada dokumen rekam medis; uji perubahan file tidak dilaporkan; bukan konfigurasi jaringan di S3

**4. Firdaus dkk. (2025)**

- **Objek data:** DOCX, JPG, MP4
- **Metode / teknologi utama:** AES dan RSA (hibrida)
- **Lokasi simpan / lingkungan:** AWS S3 / lokal
- **Fokus pengujian:** Waktu, *black-box*, perubahan *ciphertext* dan kunci
- **Celah / pembeda penelitian ini:** RSA melindungi kunci, objek file umum, dan mode AES tidak dipastikan; penelitian ini memakai AES-128-GCM dengan kunci dari kata sandi repository

**5. Patria & Andriati (2025)**

- **Objek data:** Dokumen PDF
- **Metode / teknologi utama:** AES-GCM dibandingkan ChaCha20-Poly1305
- **Lokasi simpan / lingkungan:** Server *standalone*
- **Fokus pengujian:** Waktu, stabilitas, *throughput*, dan *overhead*
- **Celah / pembeda penelitian ini:** Komparasi dua algoritma, bukan backup ke S3; *overhead* tetap 28 byte (nonce 12 + tag 16), sedangkan paket NetBackup menambah `Salt` 16 byte sehingga 44 byte

**6. Surya dkk. (2025)**

- **Objek data:** Dokumen dan file umum
- **Metode / teknologi utama:** AES-256-CBC dan SHA-256
- **Lokasi simpan / lingkungan:** Prototipe cloud (Google Drive)
- **Fokus pengujian:** Pemulihan, *hash*, dan performa
- **Celah / pembeda penelitian ini:** Enkripsi dan *hash* terpisah, bukan GCM; SHA-256 memeriksa keutuhan tanpa kunci, sedangkan penelitian ini memakai tag GCM berkunci ditambah SHA-256

**7. Dalimunthe & Ikhwan (2026)**

- **Objek data:** Arsip elektronik kantor
- **Metode / teknologi utama:** SHA-256
- **Lokasi simpan / lingkungan:** PHP/MySQL (sistem arsip)
- **Fokus pengujian:** Verifikasi *hash* dan waktu pencarian
- **Celah / pembeda penelitian ini:** Pemeriksaan integritas tanpa enkripsi file

**8. Prasetyo dkk. (2024)**

- **Objek data:** Konfigurasi router/switch Cisco
- **Metode / teknologi utama:** Python, SSH, VPN, NDLC
- **Lokasi simpan / lingkungan:** Aplikasi web, hasil berupa file teks
- **Fokus pengujian:** Otomasi, fungsi web, dan keberhasilan backup
- **Celah / pembeda penelitian ini:** Berfokus pada pengambilan dan penyimpanan konfigurasi; enkripsi file backup tidak dibahas

**9. Zulfikar & Akbar (2025)**

- **Objek data:** Backup konfigurasi router MikroTik
- **Metode / teknologi utama:** Ansible, SSH, Bash, *cronjob*, NetDevOps
- **Lokasi simpan / lingkungan:** Server otomasi
- **Fokus pengujian:** Backup terjadwal dan fungsi konfigurasi
- **Celah / pembeda penelitian ini:** Berfokus pada otomasi; enkripsi file backup tidak dibahas

**10. Liandaru dkk. (2025)** *(tahun dan jenis rujukan mengikuti dokumen yang dikutip; Bagian 4 butir 9)*

- **Objek data:** Konfigurasi Cisco dan MikroTik
- **Metode / teknologi utama:** Python dan server FTP
- **Lokasi simpan / lingkungan:** Laboratorium *remote*
- **Fokus pengujian:** Backup, pemulihan, dan versi
- **Celah / pembeda penelitian ini:** Berfokus pada manajemen file konfigurasi; enkripsi file backup tidak dibahas

  * **Keselarasan dengan BAB I–II:** Tabel ini memuat 10 rujukan yang sama dengan **Tabel 2.1 BAB II**. Celah penelitian menurut BAB I Subbab 1.1: penelitian enkripsi melindungi basis data, dokumen, dan file (termasuk file ke cloud), sedangkan penelitian backup konfigurasi berfokus pada pengambilan dan penyimpanan tanpa membahas enkripsinya. Penelitian ini mengamankan file backup konfigurasi dalam **satu alur backup dan pemulihan NetBackup** (kompresi → AES-128-GCM → unggah Ceph RGW → dekripsi → pemeriksaan tag dan SHA-256) serta mengamati akses internet selama 14 hari.
  * **Catatan konsistensi rujukan:** `Summary-Jurnal.md` mencatat rujukan 10 sebagai *skripsi* tahun 2024 (daftar = 9 jurnal + 1 skripsi), sedangkan BAB II Tabel 2.1 menulis "Liandaru dkk. (2025)" dan "sepuluh jurnal". Daftar Pustaka `TA-Master.md` mencatat rujukan itu sebagai artikel jurnal (Liandaru, Indriyanta, dan Purwadi, 2025, *Jurnal Sains, Nalar, dan Aplikasi Teknologi Informasi*, 4(1), 9–17, DOI `10.20885/snati.v4.i1.2`). DOI itu terselesaikan ke halaman jurnal `journal.uii.ac.id` (diperiksa 25 Desember 2026; isi halaman tidak dapat dibaca karena perlindungan situs), sedangkan `Summary-Jurnal.md` mencatat skripsi 2024 (Universitas Kristen Duta Wacana). Peneliti menyatakan bahwa skripsi boleh menjadi salah satu rujukan (25 Desember 2026). Panduan A5 (BAB II) menyebut "minimal 10 referensi ilmiah berupa jurnal", sedangkan Panduan A7 (Hal. 43 butir 8) hanya mensyaratkan sekurang-kurangnya satu jurnal. Bila rujukan Liandaru dkk. dikutip sebagai skripsi, Tabel 2.1 memuat 9 jurnal dan bunyi A5 tidak terpenuhi secara harfiah. Cara yang paling aman adalah mengutip artikel jurnal 2025 (DOI `10.20885/snati.v4.i1.2`, sudah ada pada Daftar Pustaka `TA-Master.md`) dan menyamakan `Summary-Jurnal.md` dengan artikel itu; bila skripsi tetap dipakai, penafsiran A5 dikonfirmasi kepada pembimbing. Selain itu, tahun dan jenis rujukan pada BAB II, Daftar Pustaka, dan `Summary-Jurnal.md` perlu disamakan dengan dokumen yang benar-benar dikutip (Bagian 4 butir 9).

  3. **Keterbatasan Rancangan Usulan (Batasan Implementasi):**
     * **Lokasi bahan kunci dan simpul Ceph (BAB I Batasan #7):** Variabel `APP_SECRET` (`.env`) dan `master_key_encrypted` (PostgreSQL) berada di server `ceph03` yang sama dengan salah satu simpul penyimpanan Ceph. Skema ini melindungi kerahasiaan serta keutuhan objek backup saat tersimpan (*at-rest*) di bucket Ceph S3 dari akses pembacaan langsung bucket, **bukan** melindungi data apabila penyerang sudah menguasai akses root server `ceph03`.
     * **Kata sandi repository dibuat satu kali dan kekuatan perlindungan bergantung padanya (BAB I Batasan #7 dan #8):** Di `S3 Storage Management`, `master_password` dibuat saat inisialisasi awal (tunduk pada `validate_password_policy`) tanpa fitur *Change Password* maupun *Forgot Password* pada antarmuka. Apabila `master_password` hilang dan salinan terenkripsinya (`master_key_encrypted` beserta `APP_SECRET`) tidak tersedia, objek terenkripsi di S3 tidak dapat didekripsi (*fail-closed*). Kekuatan `K_file` mengikuti kekuatan `master_password`.
       *(Keputusan peneliti, 25 Desember 2026: kata sandi dan kunci repositori tidak diganti, karena kunci objek diturunkan dari kata sandi repositori sehingga repositori lama tidak dapat dipakai lagi bila kata sandi diganti. Penggantian tidak diuji dan tidak menjadi saran. Endpoint rotasi kata sandi repositori sudah dinonaktifkan pada kode; lihat Bagian 7, butir D7.)*
     * **Di luar ruang lingkup (BAB I Batasan #9):** Pengelolaan kunci dengan KMS/HSM dan penggantian kunci tidak dibahas.
     * **Biaya pemrosesan & ukuran tetap:** Setiap berkas menerima tambahan metadata kriptografi tetap sebesar **44 byte** dan membutuhkan waktu proses tambahan untuk kompresi `zlib`, penurunan kunci PBKDF2 (100.000 iterasi pada setiap enkripsi dan dekripsi), serta AES-128-GCM; rasio penghematan ruang bergantung pada pola teks masing-masing sampel perangkat. Perbandingan waktu dan ukuran dibahas sebagai dampak keseluruhan alur karena rancangan juga mencakup kompresi (BAB I Batasan #11). *(Kondisi pembanding versi awal tanpa enkripsi juga dibuktikan berdampingan pada `UJI-01`.)*

---

### Subbab 3.3 Metode Penelitian
* **Ketentuan Panduan:** Memuat **Masalah Pengamanan, Batas Perlindungan, & Topologi Jaringan Beserta Titik Pengamanan (`2.17 d.1 & d.2`)**, **Alur Ringkas Backup & Unduh serta Detail Parameter AES-128-GCM (`2.17 b & c`)**, dan **Matriks Tahapan Penelitian 5 Kolom *(Tahap, Proses, Luaran, Indikator Ketercapaian, Hasil yang Diharapkan — mengacu hal. 40 poin 3)*** .
* **Alur Penyajian BAB III (Berurutan agar Mudah Dipahami):**
  1. **Masalah yang Diselesaikan & Batas Perlindungan:** File konfigurasi perangkat jaringan berisi informasi operasional penting dan pada versi awal diunggah dalam bentuk *plaintext* ke Ceph S3 tanpa autentikasi keutuhan; perlu ditegaskan batas ancaman yang ditangani sebelum membaca topologi.
  2. **Topologi Gabungan (Jalur Aplikasi dan Jalur Jaringan) & Titik Pengamanan (`Bagian A`)**
  3. **Alur Ringkas Backup (`Bagian B.1`)**
  4. **Alur Ringkas Unduh / Pemulihan (`Bagian B.1`)**
  5. **Parameter AES-128-GCM, Asal Kunci, Rancangan Urutan Enkripsi dan Dekripsi, & Batas Teori vs Implementasi (`Bagian B.2`), diikuti Rancangan Pengujian & Sumber Bukti Log 2 Lapis (`Subbab 3.4`)**.

#### A. Masalah Pengamanan, Batas Perlindungan, Skema Topologi Jaringan Nyata, & Titik Pengamanan

Pada lingkungan PT Lucky Mom Indonesia, aplikasi NetBackup berjalan di salah satu server cluster penyimpanan Ceph (`ceph03`) pada segmen server (DMZ) untuk menarik salinan konfigurasi perangkat jaringan via SSH. Karena pada versi awal salinan tersebut dikirim ke Ceph Object Gateway (RGW) tanpa kompresi dan tanpa enkripsi, pihak yang memperoleh akses ke objek mentah di bucket Ceph dapat membaca isi konfigurasi secara langsung. Oleh karena itu, pengamanan ditempatkan di server `ceph03` sebelum objek disimpan ke Ceph RGW dan ketika objek diambil kembali dari Ceph RGW.

* **Batas Perlindungan Pengamanan:**
  * **Ancaman yang ditangani:** Mencegah terbaca langsungnya isi teks konfigurasi perangkat (*plaintext*) pada bucket Ceph S3 maupun kembalinya file rusak/termodifikasi saat pemulihan melalui verifikasi Tag GCM dan `object_sha256`.
  * **Batasan terhadap akses host & transport:** Bahan kunci operasional (`APP_SECRET` pada `.env` dan `master_key_encrypted` pada PostgreSQL) serta salah satu simpul penyimpanan Ceph sama-sama berada di server **`ceph03`**. Oleh sebab itu, skema ini **tidak melindungi apabila penyerang telah menguasai akses root `ceph03`**, sedangkan kerahasiaan kredensial S3 dan header HTTP selama komunikasi antara aplikasi NetBackup dan Ceph RGW tetap bergantung pada koneksi TLS (`storage_repositories.secure`) dan bukan kontribusi algoritma ini.

**Topologi gabungan: jalur aplikasi dan jalur jaringan**

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 35, "rankSpacing": 45}}}%%
flowchart TD
    NET(["Internet"])
    FW["Firewall ★"]
    NET -->|"HTTPS 443"| FW

    subgraph DMZ ["Segmen Server (DMZ) · 10.11.50.0/24"]
        DSW["DMZ Switch ★"]
        RP["Reverse Proxy<br/>ceph01 · ceph02 · ceph03"]
        APP["NetBackup + PostgreSQL<br/>server ceph03<br/>AES-128-GCM"]
        subgraph CL ["Penyimpanan Ceph"]
            RGW[("Ceph RGW (S3)")]
            NODES["ceph01 · ceph02 · ceph03"]
            RGW -->|"data direplikasi ke 3 node"| NODES
        end
        DSW --> RP --> APP
        APP ==> RGW
    end

    subgraph USR ["Segmen Pengguna Internal"]
        RTR["Router ★"] --> CORE["Core Switch ★"] --> ASW["Distribution Switch ★"] --> AP["Access Point ★"]
    end

    FW --> DSW
    FW --> RTR
    APP -.->|"SSH 22"| DSW

    classDef secure fill:#dbeafe,stroke:#1d4ed8,stroke-width:3px,color:#111
    classDef store fill:#e5e7eb,stroke:#374151,color:#111
    classDef net fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef target fill:#f3f4f6,stroke:#111,stroke-width:2px,color:#111
    class APP secure
    class RGW,NODES store
    class NET,RP net
    class FW,DSW,RTR,CORE,ASW,AP target
```

*Legenda: ★ = perangkat yang dicadangkan NetBackup melalui SSH; kotak biru = titik pengamanan di `ceph03`; garis tebal = unggah dan unduh objek terenkripsi ke Ceph RGW; garis putus-putus = jalur SSH dari NetBackup ke perangkat. Keterangan setiap jalur ada pada deskripsi di bawah, bukan pada gambar.*

* **Deskripsi Wajib Tepat di Bawah Topologi (`Indikator 2.17 d.2`):**
  1. **Jalur Akses Aplikasi (Internet → NetBackup):** Permintaan dari internet menuju domain `https://netbackup.makuku.co.id` melewati `Firewall`, `DMZ Switch`, lalu `Reverse Proxy` (HAProxy / VIP) yang berjalan pada `ceph01`, `ceph02`, dan `ceph03` di segmen `10.11.50.0/24`. Reverse proxy mengakhiri TLS (HTTPS port 443) dan meneruskan permintaan ke Nginx lalu FastAPI pada server NetBackup `ceph03`. *(Keputusan peneliti, 25 Desember 2026: `ceph01`, `ceph02`, dan `ceph03` sama-sama menjalankan HAProxy. Konfigurasi HAProxy pada `ceph03` meneruskan domain ini ke `10.11.50.53:8081`.)*
  2. **Dua Segmen Jaringan dari `Firewall`:** Setelah `Firewall`, jalur terbagi dua. **Segmen server (DMZ)** mengarah ke `DMZ Switch` dan server (`ceph01` s.d. `ceph03`) yang menyimpan aset kritikal. **Segmen pengguna internal** mengarah ke `Router`, `Core Switch`, `Distribution Switch`, dan `Access Point` yang mendistribusikan koneksi kepada pengguna (selaras dengan Subbab 3.3.2 pada draf `TA-Master.md`).
  3. **Penyimpanan dan Replikasi:** Objek backup disimpan di cluster Ceph melalui Ceph RGW (*S3-compatible*) dan datanya direplikasi pada tiga node (`ceph01`, `ceph02`, `ceph03`). Karena enkripsi dilakukan sebelum unggah, objek yang direplikasi sudah berbentuk *ciphertext*.
  4. **Alur Pengambilan Konfigurasi (`ceph03` → Perangkat Jaringan):** `ceph03` menarik salinan konfigurasi dari enam jenis perangkat bertanda ★ (`Firewall`, `DMZ Switch`, `Router`, `Core Switch`, `Distribution Switch`, dan `Access Point`) memakai protokol **SSH (port 22)**. *(Keputusan peneliti, 25 Desember 2026: `Access Switch` pada topologi adalah `Distribution Switch` (hostname `MKK-HQ_DS-01` s.d. `MKK-HQ_DS-10`), sehingga istilah yang dipakai adalah `Distribution Switch`; aturan firewall mengizinkan SSH dari `ceph03` ke perangkat pada segmen pengguna internal.)*
  5. **Letak Pengamanan (`Indikator d.1`):** Titik pengamanan ditempatkan di dalam **`Server ceph03`** pada lapisan **`S3Service`** ([`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243)) dan modul **`payload_crypto.py`**. Sebelum objek dikirim ke Ceph RGW, sistem mendekripsi `master_key_encrypted` dari PostgreSQL memakai `APP_SECRET` (`.env`) guna memperoleh `master_password` di luar bucket S3, menurunkannya menjadi `K_master` dan `K_file`, menjalankan kompresi `zlib` level 6, lalu memanggil **AES-128-GCM**. Ketika objek diunduh kembali dari Ceph RGW, `payload_crypto.py` memverifikasi integritas dan dekripsi melalui `AESGCM.decrypt` lalu endpoint unduhan mencocokkan nilai hash pembanding **`object_sha256`** yang disimpan di **PostgreSQL (`ceph03`)**.
  6. **Sisi yang Diamankan (`Perbedaan Sebelum vs Sesudah`):** **Sisi yang diamankan** adalah objek berkas backup yang tersimpan (*at-rest*) di cluster Ceph (`ceph01`, `ceph02`, `ceph03`). Karena enkripsi dilakukan di `ceph03` sebelum objek diunggah, isi objek yang dikirim ke Ceph RGW juga sudah berbentuk *ciphertext*. Kerahasiaan kredensial S3 dan header permintaan selama pengiriman tetap bergantung pada koneksi TLS antara `S3Service` dan Ceph RGW (`storage_repositories.secure`), dan hal tersebut tidak termasuk kontribusi penelitian ini. Pada kondisi sebelum pengamanan, objek di cluster Ceph tersimpan polos (*plaintext*); sesudah pengamanan, tersimpan sebagai paket biner terenkripsi berformat `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)`.
  7. **Akses Publik & Keterpaparan RGW (`Indikator d.3`):** Jalur publik hanya HTTPS port 443 melalui reverse proxy. Ceph RGW (TLS internal port 7443) dan PostgreSQL hanya terbuka di jaringan internal. Rincian pemetaan port Nginx dan container tidak ditulis di BAB III karena termasuk lingkungan percobaan (Bagian 5.3). `[KONFIRMASI: pastikan aturan firewall publik bahwa domain https://netbackup.makuku.co.id hanya membuka HTTPS port 443 melalui proxy 10.11.50.0/24, sedangkan endpoint Ceph RGW port 7443 dan PostgreSQL hanya terbuka internal/tidak diekspos ke internet publik]`

#### B. Alur Sistem NetBackup & Detail Parameter AES-128-GCM

Agar pembaca memahami alur kerja sistem secara utuh terlebih dahulu sebelum masuk ke rincian parameter kriptografi, subbagian ini menyajikan **Alur Umum Sistem (Backup & Unduh)** terlebih dahulu (`B.1`), diikuti **Parameter AES-128-GCM, Asal Kunci, Rancangan Urutan Enkripsi dan Dekripsi, serta Batas Teori vs Implementasi Kode** (`B.2`). Flowchart rinci enkripsi dan dekripsi (Flowchart 2 dan 3) merupakan rincian implementasi sehingga ditempatkan pada BAB IV (Bagian 5.7); BAB III memuat rancangan urutannya dalam bentuk tabel.

##### 1. Alur Umum Sistem NetBackup & Urutan Pencatatan Log (Langkah 3 & 4 Alur BAB III)

* **Urutan Ringkas Alur Backup (5 Tahap):** **`Ambil konfigurasi via SSH`** → **`Hitung hash (object_sha256 & content_sha256 ke PostgreSQL)`** → **`Kompresi zlib level 6`** → **`Enkripsi AES-128-GCM`** *(kompresi dan enkripsi dijalankan berurutan di dalam `encrypt_payload_aes128`)* → **`Simpan ke bucket Ceph RGW`** *(dilanjutkan verifikasi baca-dekripsi pasca-unggah `VERIFYING` dan pencatatan `Snapshot`)*.
* **Urutan Ringkas Alur Unduh / Pemulihan (5 Tahap):** **`Ambil objek dari Ceph RGW`** → **`Autentikasi Tag GCM & dekripsi via AESGCM.decrypt`** → **`Dekompresi zlib`** → **`Cocokkan hash object_sha256 terhadap PostgreSQL`** → **`Berikan hasil kepada administrator jika lolos`** *(sesuai Batasan Masalah #10 BAB I)*.

###### Flowchart 1a — Alur Backup (`ceph03` → Ceph RGW)

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 40, "rankSpacing": 40}}}%%
flowchart TD
    B0(["Mulai"])
    B1["1. Ambil konfigurasi"]
    B2["2. Hitung SHA-256"]
    B3["3. Kompresi zlib + enkripsi AES-128-GCM"]
    B4["4. Unggah ke Ceph RGW"]
    B5["5. Verifikasi dan simpan Snapshot"]
    B6(["Selesai"])
    B0 --> B1 --> B2 --> B3 --> B4 --> B5 --> B6

    classDef step fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef crypto fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#111
    classDef term fill:#dcfce7,stroke:#15803d,color:#111
    class B1,B2,B4,B5 step
    class B3 crypto
    class B0,B6 term
```

###### Flowchart 1b — Alur Unduh / Pemulihan (Ceph RGW → Administrator)

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 40, "rankSpacing": 40}}}%%
flowchart TD
    R0(["Mulai: Download"])
    R1["1. Ambil data snapshot"]
    R2["2. Unduh objek dari Ceph RGW"]
    R3["3. Autentikasi Tag dan dekripsi"]
    G1{"Gerbang 1<br/>Tag GCM lolos?"}
    X1["Tolak"]
    R4["4. Dekompresi zlib"]
    R5["5. Hitung SHA-256 hasil"]
    G2{"Gerbang 2<br/>object_sha256 cocok?"}
    X2["Tolak"]
    R6(["6. Serahkan ke administrator"])

    R0 --> R1 --> R2 --> R3 --> G1
    G1 -->|"tidak"| X1
    G1 -->|"ya"| R4 --> R5 --> G2
    G2 -->|"tidak"| X2
    G2 -->|"ya"| R6

    classDef step fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef crypto fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#111
    classDef gate fill:#fef9c3,stroke:#a16207,color:#111
    classDef bad fill:#fee2e2,stroke:#b91c1c,color:#111
    classDef term fill:#dcfce7,stroke:#15803d,color:#111
    class R1,R2,R4,R5 step
    class R3 crypto
    class G1,G2 gate
    class X1,X2 bad
    class R0,R6 term
```

*Legenda: biru = langkah kriptografi; kuning = gerbang keputusan; merah = penolakan; hijau = awal, akhir, atau keluaran sukses; abu-abu = langkah biasa. Rincian setiap langkah dijelaskan pada paragraf di bawah, bukan pada gambar.*

* **Penjelasan Flowchart 1a — Alur Backup:**
  1. **Ambil konfigurasi:** Aplikasi NetBackup di `ceph03` terhubung ke enam jenis perangkat jaringan (`Firewall`, `DMZ Switch`, `Router`, `Core Switch`, `Distribution Switch`, `Access Point`) melalui **SSH port 22**, menarik teks konfigurasi berjalan, menormalkannya melalui driver perangkat, dan memeriksa kelengkapan keluaran agar tidak terpotong. Hasilnya (`raw_bytes`, dari `collected.text.encode(encoding)`) hanya berada di **RAM `ceph03`** dan tidak ditulis ke disk sebagai *plaintext*.
  2. **Hitung SHA-256:** Dihitung di `ceph03` (`hashlib.sha256(...).hexdigest()`, 64 karakter heksadesimal / 256-bit) sebelum kompresi dan enkripsi, lalu disimpan di PostgreSQL (`ceph03`):
     * **`object_sha256`** dibentuk dari byte konfigurasi mentah hasil SSH (`hashlib.sha256(raw_bytes).hexdigest()`) dan berfungsi sebagai **pembanding keutuhan biner (Gerbang 2)** setelah dekripsi dan dekompresi pada tahap `VERIFYING` serta saat administrator mengunduh snapshot (*restore*).
     * **`content_sha256`** dibentuk dari teks yang dinormalisasi driver (`hashlib.sha256(driver.normalize_config(collected).encode("utf-8")).hexdigest()`) dan berfungsi **mendeteksi perubahan isi konfigurasi (*deduplication*)** antar-backup serta membentuk path objek fisik di Ceph S3 (`s3_key`).
  3. **Kompresi `zlib` + enkripsi AES-128-GCM:** Dijalankan berurutan di dalam `encrypt_payload_aes128` ([`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py)): `zlib` level 6 memadatkan pola teks berulang tanpa mengubah isi (*lossless*), lalu AES-128-GCM menghasilkan paket `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)`. Urutan rancangannya ada pada Subbab 3.3.B.2, dan flowchart rincinya ada pada BAB IV (Flowchart 2, Bagian 5.7). Setelah paket terbentuk, event `SEC_PAYLOAD_ENCRYPT_SUCCESS` dicatat ke logger keamanan Python (`security_logging.py`), disebut **Log 1**.
  4. **Unggah ke Ceph RGW:** `S3Service` mengunggah paket ke bucket repositori aktif di Ceph RGW. Alamat objek (`s3_key`) dibentuk memakai `content_sha256`, dan `ETag` dari respons RGW disimpan di PostgreSQL.
  5. **Verifikasi dan simpan `Snapshot`:** Tahap `VERIFYING` pada [`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py) membaca kembali objek dari Ceph RGW, mendekripsinya, dan mencocokkan hasilnya dengan `object_sha256`. Bila cocok, `Snapshot` dicatat di PostgreSQL dan event `BACKUP_SUCCESS` ditulis ke tabel `system_audit_logs`, disebut **Log 2**.
  * **Dua lapis log:** `Log 1` = logger keamanan Python (`security_logging.py`); `Log 2` = tabel PostgreSQL `system_audit_logs`. Titik pencatatan lengkap dijelaskan pada Subbab 3.4.A.2.

* **Penjelasan Flowchart 1b — Alur Unduh / Pemulihan:**
  * **Mulai:** Administrator menekan `Download` pada modal `Download Archives`, yang memanggil endpoint `GET /snapshots/{id}/download`.
  1. **Ambil data snapshot:** Endpoint membaca `s3_key` dan `object_sha256` dari PostgreSQL (`config_objects`, melalui `snapshots.config_object_id`).
  2. **Unduh objek:** `S3Service.get_config_object` mengunduh paket terenkripsi dari bucket Ceph RGW. Kunci diturunkan dari `master_password` di luar S3 (Subbab 3.3.B.2).
  3. **Autentikasi Tag dan dekripsi:** `decrypt_payload_aes128` memanggil `AESGCM.decrypt` (urutan rancangan pada Subbab 3.3.B.2; flowchart rinci pada BAB IV, Flowchart 3, Bagian 5.7).
  * **Gerbang 1 (Tag GCM):** Bila Tag tidak lolos, proses ditolak (*fail-closed*) dan tidak ada data yang diteruskan ke dekompresi. Dicatat `SEC_PAYLOAD_INTEGRITY_FAILED` (Log 1) dan `CRYPTO_HMAC_INTEGRITY_TAMPER` (Log 2), dengan respons HTTP `500` berkode `INTEGRITY_VERIFICATION_FAILED`.
  4. **Dekompresi `zlib`:** `P_comp` dipulihkan menjadi `raw_bytes`; dicatat `SEC_PAYLOAD_DECRYPT_SUCCESS` (Log 1).
  5. **Hitung SHA-256 hasil:** Endpoint menghitung SHA-256 dari `raw_bytes` hasil dekompresi.
  * **Gerbang 2 (`object_sha256`):** Bila nilai tidak sama dengan `object_sha256`, unduhan ditolak dengan HTTP `500` (`OBJECT_CHECKSUM_MISMATCH`) dan hanya dicatat pada logger aplikasi, tanpa baris `system_audit_logs` khusus.
  6. **Serahkan ke administrator:** Bila cocok, event `RESTORE_DOWNLOAD_SUCCESS` ditulis ke `system_audit_logs` (Log 2) dan berkas diserahkan kepada administrator (Batasan Masalah #10 BAB I).

##### 2. Parameter AES-128-GCM, Asal Kunci Sebenarnya, & Batas Teori vs Pustaka (Langkah 5 Alur BAB III)

* **Asal Bahan Kunci Sebenarnya & Alasan Format Paket S3 ([`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243), [`L324-L370`](file:///opt/network-backup/backend/app/services/s3_service.py#L324-L370), [`manifest_crypto.py`](file:///opt/network-backup/backend/app/crypto/manifest_crypto.py#L44-L160)):**
  1. **Jalur Aplikasi Operasional (`S3Service.put_config_object` dan `S3Service.get_config_object`):**
     * Aplikasi utama **tidak memakai variabel `BACKUP_MASTER_KEY`** dari `.env`; variabel `.env` yang dipakai aplikasi utama adalah **`APP_SECRET`** ([`config.py`](file:///opt/network-backup/backend/app/config.py#L18)).
     * `S3Service` membaca baris repositori aktif dari tabel PostgreSQL `storage_repositories` (`master_key_encrypted`), lalu memanggil `decrypt_secret` dengan **`APP_SECRET`** untuk menghasilkan **`master_password`** repositori di server `ceph03` (**sepenuhnya di luar bucket Ceph S3**).
     * Saat enkripsi backup baru (`put_config_object`), `master_password` tersebut langsung diteruskan ke `payload_crypto.py` dan diturunkan oleh `_resolve_master_key` menjadi **`K_master` (16 byte / 128-bit)** dengan rumus `K_master = SHA-256(master_password)[0..15]` (kunci induk; BAB I Batasan #3; string heksadesimal tepat 32 karakter didekode langsung menjadi 16 byte dan 64 karakter dipotong 16 byte pertama), tanpa mengambil kunci dari `repo_manifest.enc` di S3. Berkas `repo_manifest.enc` pada inisialisasi baru semata-mata berfungsi sebagai penanda bucket telah diinisialisasi dan penguji kecocokan `master_password` pada menu *Unlock*.
  2. **Jalur Kompatibilitas Arsip Historis Saat Unduh:** Objek pra-pembaruan dibaca melalui jalur *fallback* khusus pada `get_config_object`. Jalur ini hanya untuk arsip lama dan tidak termasuk pengujian inti; rinciannya dicatat sebagai bahan implementasi BAB IV (Bagian 5.3).
  3. **Jalur Pengujian Terisolasi (`benchmark_crypto_test.py`):** Skrip [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L67-L103) memanggil `encrypt_payload_aes128` dan `decrypt_payload_aes128` langsung di memori tanpa `S3Service`, dengan bahan kunci dari `BACKUP_MASTER_KEY` pada `.env`. Rincian pengukuran ada pada Subbab 3.4.C.
  4. **Penurunan Kunci Kerja per Berkas (`K_file`) di `payload_crypto.py`:**
     * Bahan kunci yang masuk ke `payload_crypto.py` dinormalkan oleh `_resolve_master_key` menjadi **`K_master` (16 byte / 128-bit)**, lalu pada tiap operasi enkripsi maupun dekripsi diturunkan bersama `Salt` 16 byte menjadi kunci kerja per objek:
       `K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, dkLen = 16)`
       * Parameter: `c = 100.000` iterasi (`PBKDF2_ITERATIONS`), `dkLen = 16` byte (128-bit), fungsi `hashlib.pbkdf2_hmac("sha256", K_master, Salt, 100000, dklen=16)`; `derive_file_key` menolak `K_master` kosong dan `Salt` yang panjangnya bukan 16 byte (`SecurityError`). Dasar teori: BAB II Subbab 2.4.3 (Turan dkk., 2010).
  5. **Mengapa Keempat Bagian `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)` Wajib Disimpan Bersama di S3 (Bukan Hanya `Ciphertext` dan `Tag`):**
     * Pada [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L122-L138), **`Salt` (16B)** dan **`IV` (12B)** dibangkitkan acak baru untuk setiap objek yang dienkripsi dan **tidak disimpan di database PostgreSQL**.
     * Tanpa **`Salt`** (`byte 0..15`), saat dekripsi aplikasi tidak dapat membentuk ulang **`K_file`** yang persis sama meskipun memiliki `K_master`. Tanpa **`IV`** (`byte 16..27`), algoritma AES-GCM tidak dapat merekonstruksi **`Counter 0` sampai `Counter N`** yang sama untuk menghasilkan aliran pengacak pembuka `Ciphertext` maupun pembanding `Tag GCM`. Menyimpan `Salt` dan `IV` bersama `Ciphertext` dan `Tag` di S3 tetap aman karena keduanya parameter publik (*non-secret*), sedangkan bahan kunci rahasia tetap berada di luar S3 (`ceph03`).

* **Batas Implementasi Kode Program vs Ilustrasi Teoretis Pustaka (`payload_crypto.py:205`):**
  * Dalam program [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L93-L248), kode aplikasi kita menulis langsung: validasi `K_master`, kompresi/dekompresi `zlib` (`level=6`), pembangkitan `Salt 16B` & `IV 12B` (`os.urandom`), penurunan `K_file`, validasi panjang minimal `44 byte`, pemotongan *offset* byte, serta **memanggil `AESGCM(k_file).encrypt(...)` dan `AESGCM(k_file).decrypt(...)` dari pustaka Python `cryptography`**.
  * Oleh sebab itu, **Flowchart 2 dan Flowchart 3 (BAB IV, Bagian 5.7) menampilkan diagram mekanisme internal AES-128-GCM (`Counter 0..4..N`, `E_K` 10 putaran, `+ XOR`, `H`, `mult_H`/`GHASH`, dan `0 || len(C)`) sebagai model cara kerja teoretis standar algoritma AES-GCM menurut rujukan Dworkin (2007 — NIST SP 800-38D) dan McGrew & Viega (2004)** yang mendasari pustaka `AESGCM` — **bukan klaim bahwa program mengkodekan blok-blok tersebut secara manual, dan bukan klaim urutan eksekusi internal baris demi baris di dalam pustaka `AESGCM.decrypt`**.
  * Hal yang **dapat dipastikan langsung dari kode program** saat dekripsi (`payload_crypto.py#L196-L212`) adalah: ketika verifikasi autentikasi di `AESGCM.decrypt` gagal, pustaka memunculkan `InvalidTag`, lalu fungsi `decrypt_payload_aes128` menangkapnya menjadi `IntegrityVerificationError` **sehingga tidak ada satu byte pun data hasil dekripsi yang diteruskan ke tahap `zlib.decompress` maupun dikembalikan kepada pemanggil (*fail-closed*)**.

* **Pemisahan Algoritma Inti, Komponen Pendukung, dan Rancangan Aplikasi NetBackup:**
  * **Algoritma inti — standar AES-128-GCM (NIST SP 800-38D / Dworkin, 2007):** menerima kunci simetris 128-bit (`K_file`), `IV` 12 byte, data masukan (`P_comp`), dan `AAD` (`None`), lalu memproses blok memakai **Counter (`Counter 0..N`, `E_K`, `XOR`)** untuk `Ciphertext` serta **GHASH (`mult_H`)** untuk **Tag GCM (16 byte)**. Tag GCM adalah keluaran AES-GCM itu sendiri, bukan tambahan di luar algoritma.
  * **Pendukung — rancangan pembungkus aplikasi NetBackup ([`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py)):** kompresi `zlib` level 6 sebelum enkripsi, pembangkitan `Salt` 16 byte, penurunan kunci per berkas `K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100.000, dkLen=16)`, dan kemasan biner 44 byte (`Salt 16B || IV 12B || Ciphertext || Tag GCM 16B`). Bagian ini membungkus AES-GCM dan bukan syarat standar AES-GCM.
  * **Pendukung — pemeriksaan:** `object_sha256` (pembanding byte asli tanpa kunci, Gerbang 2) dan `content_sha256` (deteksi perubahan isi).

###### Rancangan Urutan Enkripsi dan Dekripsi

Urutan berikut adalah rancangan langkah pada tingkat metode, yaitu masukan dan keluaran setiap langkah. Flowchart rinci, algoritma, dan contoh nilainya ditulis pada BAB IV (Flowchart 2 dan Flowchart 3, Bagian 5.7), karena Panduan (Hal. 40–41) menempatkan penerapan rinci setiap tahap metode, flowchart tahapan metode, dan algoritma pada BAB IV, sedangkan BAB III memuat rancangan.

**Rancangan urutan enkripsi** *(dijalankan oleh satu fungsi, `encrypt_payload_aes128`)*

| No | Langkah | Masukan | Keluaran |
| :---: | :--- | :--- | :--- |
| 1 | Normalisasi bahan kunci | `master_password` | `K_master` (16 B) |
| 2 | Kompresi | `raw_bytes` | `P_comp` (`zlib` level 6) |
| 3 | Bangkitkan nilai acak | tidak ada | `Salt` (16 B) dan `IV` (12 B) |
| 4 | Turunkan kunci file | `K_master`, `Salt` | `K_file` (16 B; PBKDF2-HMAC-SHA256, 100.000 iterasi) |
| 5 | Enkripsi AES-128-GCM (`AAD = None`) | `K_file`, `IV`, `P_comp` | `Ciphertext` dan `Tag GCM` (16 B) |
| 6 | Kemas paket | `Salt`, `IV`, `Ciphertext`, `Tag GCM` | Paket S3 sebesar `P_comp` + 44 B |

**Rancangan urutan dekripsi** *(`decrypt_payload_aes128`, dilanjutkan pemeriksaan pada alur Unduh)*

| No | Langkah | Masukan | Keluaran |
| :---: | :--- | :--- | :--- |
| 1 | Periksa paket | Paket S3 | Panjang paket ≥ 44 B; bila kurang, proses berhenti |
| 2 | Potong paket | Paket S3 | `Salt`, `IV`, `Ciphertext` + `Tag GCM` |
| 3 | Bentuk ulang kunci file | `K_master`, `Salt` | `K_file` |
| 4 | Dekripsi dan periksa tag (**Gerbang 1**) | `K_file`, `IV`, `Ciphertext` + `Tag GCM` | `P_comp`, atau penolakan tanpa data keluaran (*fail-closed*) |
| 5 | Dekompresi | `P_comp` | `raw_bytes` |
| 6 | Periksa SHA-256 (**Gerbang 2**, pada alur Unduh) | `raw_bytes`, `object_sha256` | Berkas diserahkan ke administrator, atau penolakan |

Langkah 5 pada enkripsi dan langkah 4 pada dekripsi dikerjakan oleh pustaka `AESGCM` (`cryptography`); langkah lain dikodekan pada aplikasi. Asal dan alasan penyimpanan `Salt`, `IV`, dan `K_master` dijelaskan pada butir 1 sampai 5 di atas, dan ringkasan komponen ada pada tabel B.3.

##### 3. Ringkasan Asal, Lokasi Penyimpanan, dan Fungsi Setiap Komponen

*(Ringkasan tingkat rancangan. Ekspresi kode per komponen dijelaskan pada penjelasan Flowchart 1a dan pada Flowchart 2 dan 3 (BAB IV, Bagian 5.7); BAB IV menampilkan kodenya beserta contoh nilai.)*

**Komponen kriptografi: ukuran, asal, dan lokasi simpan**

| Komponen | Ukuran | Dibentuk dari | Disimpan di | Fungsi |
| :--- | :---: | :--- | :--- | :--- |
| `raw_bytes` (*plaintext*) | sesuai file | Hasil SSH dari perangkat | RAM `ceph03` (sementara) | Teks konfigurasi yang dicadangkan |
| `object_sha256` | 64 hex | SHA-256 atas `raw_bytes` | PostgreSQL `config_objects` | Pembanding keutuhan (Gerbang 2) |
| `content_sha256` | 64 hex | SHA-256 atas teks ternormalisasi | PostgreSQL `backup_jobs`, `config_objects` | Deteksi perubahan isi dan nama `s3_key` |
| `P_comp` | ≤ `raw_bytes` | `zlib` level 6 atas `raw_bytes` | RAM `ceph03` (sementara) | Data yang dienkripsi |
| `K_master` | 16 B | SHA-256 atas `master_password`, 16 byte pertama | `ceph03` saja, di luar bucket S3 | Bahan kunci induk |
| `Salt` | 16 B | `os.urandom(16)` | Paket S3, byte 0–15 | Membuat `K_file` baru per berkas |
| `K_file` | 16 B | PBKDF2-HMAC-SHA256 (`K_master`, `Salt`, 100.000) | RAM `ceph03` | Kunci AES-128 per berkas |
| `IV` | 12 B | `os.urandom(12)` | Paket S3, byte 16–27 | Dasar pembentukan `Counter 0` |
| `Counter 0..N`, `E_K`, `H`, `GHASH` | blok 16 B | Model NIST SP 800-38D pada pustaka `AESGCM` | RAM (internal pustaka) | Aliran kunci dan rantai autentikasi |
| `Ciphertext` | = `P_comp` | `P_i XOR E_K(Counter i)` | Paket S3, byte 28 s.d. -17 | Data terenkripsi |
| `Tag GCM` | 16 B | `GHASH XOR E_K(Counter 0)` | Paket S3, 16 byte terakhir | Mendeteksi perubahan data atau kunci salah |
| Paket S3 | `P_comp` + 44 B | `Salt ‖ IV ‖ Ciphertext ‖ Tag GCM` | Bucket Ceph RGW (replikasi 3 node) | Berkas biner lengkap untuk dekripsi ulang |

#### C. Matriks Tahapan Metode Penelitian (5 Kolom: Tahap, Proses, Luaran, Indikator Ketercapaian, & Hasil Diharapkan — Mengacu Hal. 40 Poin 3)

*(Disajikan sebagai kartu per tahap agar terbaca pada layar sempit. Pada naskah Word final, setiap kartu menjadi satu baris tabel 5 kolom: **Tahap Penelitian | Proses | Luaran | Indikator Ketercapaian | Hasil yang Diharapkan**.)*

**Tahap 1. Analisis Alur Backup/Restore Eksisting**

- **Proses:** Memetakan mekanisme pengambilan konfigurasi SSH serta pengiriman berkas polos ke Ceph RGW pada NetBackup eksisting.
- **Luaran:** Identifikasi celah penyimpanan *plaintext* pada Ceph RGW dan pemetaan titik integrasi `S3Service` + `payload_crypto.py`.
- **Indikator ketercapaian (rancangan & implementasi):** Terpetakannya batas perlindungan di `ceph03`, alur kunci (`storage_repositories.master_key_encrypted` + `APP_SECRET` → `K_master` di luar S3), dan verifikasi pasca-unduh.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Rancangan penguatan berjalan selaras dengan penarikan SSH & jadwal eksisting.

**Tahap 2. Perancangan Pengamanan AES-128-GCM**

- **Proses:** Merancang topologi gabungan (segmen server DMZ dan segmen pengguna internal), alur backup/unduh, parameter AES-128-GCM (`Salt 16B`, `IV 12B`, `Tag 16B`), dan verifikasi `object_sha256`.
- **Luaran:** Diagram topologi, Flowchart 1a dan 1b, tabel rancangan urutan enkripsi dan dekripsi, batas kode vs teori NIST SP 800-38D, serta pemisahan rancangan pembungkus aplikasi vs standar AES-GCM.
- **Indikator ketercapaian (rancangan & implementasi):** Spesifikasi pada BAB III selaras dengan arsitektur NetBackup dan kedua rumusan masalah.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Desain pengamanan berkas S3 siap diimplementasikan ke modul kode.

**Tahap 3. Implementasi Pengamanan pada NetBackup**

- **Proses:** Menerapkan dan mengintegrasikan modul enkripsi payload (`payload_crypto.py`, `manifest_crypto.py`) ke `S3Service` dan layanan repositori, verifikasi `VERIFYING` pada layanan eksekusi backup, penolakan unduhan pada endpoint snapshot, serta pengujian unit kode.
- **Luaran:** Kode modul kriptografi dan integrasi layanan berjalan pada container `api`/`worker` serta lulus unit test modul terkait (daftar berkas uji dicatat pada BAB IV, Bagian 5.3).
- **Indikator ketercapaian (rancangan & implementasi):** Fungsi `encrypt_payload_aes128` dan `decrypt_payload_aes128` terpasang aktif pada alur unggah/unduh `S3Service`, membentuk kunci di luar S3 dari `master_password` + `Salt`, serta seluruh unit test terkait lolos tanpa regresi terhadap arsip lama.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Aplikasi NetBackup terpasang dengan pengamanan AES-128-GCM siap diuji pada bucket `gcm-test` dan dipantau 14 hari.

**Tahap 4. Pengujian Terkontrol Keamanan (`UJI-01` s.d. `UJI-04` dan `UJI-06`)**

- **Proses:** Menjalankan pengujian pada tumpukan `network-backup-testing` (repositori `gcm-test`) via UI NetBackup, inspeksi raw object `boto3`, manipulasi byte ke-35 (`^= 0xFF`), uji kunci salah di [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py), serta pengubahan nilai `object_sha256` pada snapshot uji untuk menguji Gerbang 2 (`UJI-06`).
- **Luaran:** Bukti objek biner Ceph S3 + pasangan pembanding plaintext versi awal, hasil `sha256sum`, log `RESTORE_DOWNLOAD_SUCCESS` dan `CRYPTO_HMAC_INTEGRITY_TAMPER`, penolakan kunci salah, serta penolakan `OBJECT_CHECKSUM_MISMATCH` pada `UJI-06`.
- **Indikator ketercapaian (rancangan & implementasi):** Seluruh kriteria keberhasilan `UJI-01` s.d. `UJI-04` dan `UJI-06` terpenuhi tanpa mengubah berkas produksi di bucket `network-backup`.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Terbukti objek tersimpan terenkripsi dan pemulihan menolak data rusak, kunci salah, atau hasil pemulihan dengan SHA-256 yang tidak cocok secara *fail-closed*.

**Tahap 5. Pengukuran Kinerja Pendukung (`Tabel 3.4b`)**

- **Proses:** Mengukur ukuran sebelum dan sesudah kompresi dan enkripsi, serta waktu operasional Backup dan Unduh (dari pemicu aktif, manual atau otomatis, sampai proses selesai) pada versi awal dan versi penguatan, masing-masing 20 siklus per sampel.
- **Luaran:** Catatan ukuran (`raw_bytes`, `zlib`, `+44B`) dan `%` perubahan per sampel, rata-rata waktu operasional Backup dan Unduh per versi (20 siklus) beserta perubahan waktunya (%).
- **Indikator ketercapaian (rancangan & implementasi):** Pengukuran berjalan pada sampel representatif dengan kondisi yang sebanding pada kedua versi, dan hasilnya dibaca sebagai dampak keseluruhan alur (kompresi, enkripsi, PBKDF2, dan pemeriksaan SHA-256), bukan waktu AES saja.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Data waktu operasional dan ukuran file tersedia untuk menjawab Rumusan Masalah #2.

**Tahap 6. Pengamatan Jaringan Internet Publik 14 Hari (`UJI-05`)**

- **Proses:** Setelah implementasi final terpasang di `ceph03`, mengamati trafik internet nyata selama 14 hari (336 jam) via Nginx (ekspor harian ke host) dan `system_audit_logs`, serta memeriksa keutuhan objek hari ke-0 vs ke-14.
- **Luaran:** Rekapitulasi `Tabel 3.4c` (terpisah: *Uji mandiri*, *Aktivitas eksternal*, *Serangan teridentifikasi* berbasis bukti `endpoint`/`details`) dan `Tabel 3.4d` (verifikasi `object_sha256` & `ETag`).
- **Indikator ketercapaian (rancangan & implementasi):** Seluruh kriteria keberhasilan `UJI-05` (kelengkapan log 14 tanggal, uji deteksi terkontrol, respons tercatat, nol restore eksternal, dan keutuhan objek hari ke-14) terpenuhi.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Bukti observasi internet nyata untuk memenuhi indikator `2.17 d.3` pada BAB IV.

**Tahap 7. Evaluasi Hasil & Kesimpulan**

- **Proses:** Menganalisis seluruh bukti keamanan (`UJI-01` s.d. `UJI-06`), data kinerja pendukung (`Tabel 3.4b`), dan keterbatasan sistem.
- **Luaran:** Pembahasan lengkap, kesimpulan yang menjawab kedua rumusan masalah BAB I, serta tabel langkah penanganan (gejala, penyebab, dan tindakan tim TI) untuk kegagalan pemeriksaan tag dan ketidaksesuaian SHA-256 (BAB I Manfaat #2).
- **Indikator ketercapaian (rancangan & implementasi):** Seluruh indikator kelulusan Topik Security (hal. 30) dan keterkaitan rumusan masalah dievaluasi objektif di BAB IV.
- **Hasil yang diharapkan (untuk diuji pada BAB IV):** Laporan tervalidasi siap didemokan dan dipertanggungjawabkan pada sidang TA.

---

### Subbab 3.4 Rancangan Pengujian
* **Ketentuan Panduan:** Selaras 1-on-1 dengan BAB IV dan memenuhi syarat pengujian internet publik minimal 14 hari (`2.17 d.3`). Pengujian dibuat ringkas dan langsung tertuju pada pembuktian keamanan enkripsi–dekripsi objek Ceph S3 serta catatan kinerja pendukung tanpa memperumit skenario.
* **Prinsip Pelaksanaan Tanpa Halaman UI Baru:** Karena kunci repositori dikelola otomatis oleh sistem dan aplikasi tidak menambah halaman antarmuka khusus pengujian, seluruh pengetesan terkontrol (`UJI-01` s.d. `UJI-04` dan `UJI-06`) dijalankan menggunakan **UI NetBackup eksisting** (dengan bucket uji terpisah `gcm-test`), **inspeksi objek mentah di Ceph S3**, serta **eksekusi skrip dan CLI Python di terminal**.

#### A. Keterkaitan Pengujian dengan Rumusan Masalah (BAB I `TA-Master.md`) & Sumber Bukti Pengujian

##### 1. Pemetaan Rumusan Masalah BAB I ke Skenario Uji
Berdasarkan **Subbab 1.2 BAB I** (`TA-Master.md`), penelitian ini menjawab dua rumusan masalah:
* **Rumusan Masalah #1:** *"Bagaimana merancang dan menerapkan proses enkripsi dan dekripsi file backup konfigurasi perangkat jaringan dengan AES-128-GCM pada NetBackup, dari sebelum file diunggah ke Ceph RGW sampai file dipulihkan, di PT Lucky Mom Indonesia?"*
  * **Dipetakan ke:** rancangan pada **Subbab 3.3** (alur backup dan pemulihan, asal kunci, urutan enkripsi dan dekripsi), **`UJI-01`** (enkripsi sebelum unggah ke Ceph RGW dan pembanding versi awal), **`UJI-02`** (dekripsi dan verifikasi `object_sha256` saat pemulihan), **`UJI-03` & `UJI-04`** (pemulihan dihentikan saat tag autentikasi gagal atau kunci salah), serta **`UJI-06`** (pemulihan dihentikan saat SHA-256 hasil pemulihan tidak cocok dengan `object_sha256`).
* **Rumusan Masalah #2:** *"Bagaimana hasil pengujian keamanan dan kinerja NetBackup setelah penerapan AES-128-GCM, baik melalui uji terkontrol maupun pengamatan akses melalui internet selama 14 hari?"*
  * **Dipetakan ke:** **uji terkontrol** `UJI-01` s.d. `UJI-04` dan `UJI-06`, **`Tabel 3.4b`** (waktu operasional dan ukuran file), serta **pengamatan 14 hari** `UJI-05` dengan **`Tabel 3.4c`** (aktivitas akses dan indikasi serangan) dan **`Tabel 3.4d`** (keutuhan objek hari ke-0 vs hari ke-14).
* **Keterkaitan dengan butir Tujuan Penelitian #2 (BAB I Subbab 1.4):**

| Butir Tujuan #2 | Pengujian pada BAB III |
| :--- | :--- |
| (a) keterbacaan file terenkripsi yang tersimpan | `UJI-01` |
| (b) kesesuaian file hasil pemulihan dengan file asli | `UJI-02` (`sha256sum` sama dengan `object_sha256`), `UJI-06` (ketidakcocokan SHA-256 ditolak) |
| (c) respons sistem terhadap perubahan file terenkripsi dan penggunaan kunci yang salah | `UJI-03`, `UJI-04` |
| (d) waktu proses, ukuran file, serta aktivitas akses dan indikasi serangan selama 14 hari | `Tabel 3.4b`, `UJI-05` (`Tabel 3.4c`, `Tabel 3.4d`) |

##### 2. Sumber Bukti Pengujian (Pencatatan Log 2 Lapis Sesuai Kode Aktual)
Setiap skenario uji mengambil bukti terstruktur dari dua lapisan pencatatan log yang benar-benar ada di aplikasi:
* **Lapis 1 — Logger Keamanan Terstruktur Python ([`security_logging.py`](file:///opt/network-backup/backend/app/core/security_logging.py)):**
  * Pada **enkripsi** (`encrypt_payload_aes128`, [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L131-L140)): event `SEC_PAYLOAD_ENCRYPT_SUCCESS` dicatat ke logger `"security"` di akhir fungsi enkripsi sebelum paket diunggah ke Ceph S3.
  * Pada **dekripsi** (`decrypt_payload_aes128`, [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L202-L232)): jika `AESGCM.decrypt` memunculkan `InvalidTag`, dicatat `SEC_PAYLOAD_INTEGRITY_FAILED` lalu dilempar `IntegrityVerificationError`. Bila `AESGCM.decrypt` dan `zlib.decompress` berhasil, `SEC_PAYLOAD_DECRYPT_SUCCESS` dicatat sebelum fungsi pemanggil mencocokkan `object_sha256`.
* **Lapis 2 — Tabel PostgreSQL `system_audit_logs` (`AuditLogService.record_event_standalone`):**
  * Pada **alur Backup** ([`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py#L879)): event `BACKUP_SUCCESS` (atau `BACKUP_FAILED_*`) ditulis ke `system_audit_logs` di akhir job setelah unggah Ceph S3, tahap `VERIFYING`, dan pembuatan `Snapshot` selesai.
  * Pada **alur Unduh / *Restore*** ([`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L234-L295)): apabila dekripsi gagal pada `s3_service.get_config_object`, dicatat `CRYPTO_HMAC_INTEGRITY_TAMPER` atau `PAYLOAD_DECRYPTION_FAILED` ke `system_audit_logs`. Bila dekripsi lolos lalu pengecekan `object_sha256` gagal (`OBJECT_CHECKSUM_MISMATCH`), endpoint mencatat error ke logger aplikasi (`logger.error`) dan menolak HTTP `500` *(tanpa baris `system_audit_logs` khusus)*. Event **`RESTORE_DOWNLOAD_SUCCESS`** baru ditulis ke `system_audit_logs` setelah `object_sha256` cocok sebelum berkas dikirim ke Administrator.
  * Pada **Inspeksi HTTP/API Publik (`UJI-05`)**: [`security_middleware.py`](file:///opt/network-backup/backend/app/core/security_middleware.py#L90-L212) mencatat event seperti `SCANNER_PROBING`, `SQLI_ATTEMPT` (blokir HTTP `400`), `XSS_ATTEMPT` (blokir HTTP `400`), `PATH_TRAVERSAL_ATTEMPT` (blokir HTTP `403`), `ACCESS_DENIED_403`, `SUSPICIOUS_PATH_PROBE` (HTTP `404`), dan `PATH_NOT_FOUND_404` ke `system_audit_logs` lengkap dengan kolom `endpoint`, `source_ip`, `user_agent`, dan `details` (`JSONB`).

#### B. Prosedur Bucket Uji, Langkah `UJI-03` dan `UJI-06`, Kriteria Keberhasilan, & Tabel 6 Skenario Utama

##### 1. Lingkungan Pengujian Terpisah (`network-backup-testing`) untuk `UJI-01` s.d. `UJI-04` dan `UJI-06`
Pengujian yang memanipulasi data (`UJI-03` mengubah byte `ciphertext`, `UJI-06` mengubah `object_sha256`) dijalankan pada tumpukan Compose **`network-backup-testing`** (port 8084), yang memiliki PostgreSQL, Redis, jaringan, dan repositori S3 sendiri (`gcm-test`). Dengan demikian data produksi pada tumpukan `network-backup` tidak dipakai dan layanan produksi tidak perlu dihentikan *(Batasan Masalah #12 BAB I)*. Urutan pelaksanaan:
1. **Menyiapkan tumpukan pengujian:** menjalankan kontainer `postgres` tumpukan itu dan menyamakan `backend/app` dengan kode final (prasyarat pada Bagian 5.3).
2. **Memastikan repositori `gcm-test` aktif** pada menu **`S3 Storage Management`** tumpukan pengujian (dibuat bila belum ada; sampel konfigurasi dibuat ulang setelah kode disamakan).
3. **Menjalankan rangkaian pengujian (`UJI-01` s.d. `UJI-04` dan `UJI-06`)** beserta pengambilan bukti screenshot yang memperlihatkan port `8084`. `UJI-05` (pengamatan 14 hari) berjalan terpisah pada tumpukan `network-backup` (port 8081) dengan repositori produksi.

*(Catatan operasional: karena repositori aktif pada tumpukan pengujian tidak dialihkan, kondisi HTTP `409` berkode `REPOSITORY_MISMATCH` tidak muncul pada pengujian ini.)*

##### 2. Langkah Manipulasi `UJI-03` dan `UJI-06` & Catatan Penamaan Event Audit
* **Langkah teknis `UJI-03`:** Objek uji hasil `UJI-01` diunduh langsung dari bucket `gcm-test` menggunakan skrip **Python `boto3` melalui container `api`** (`docker compose exec -T api python -c ...`, memakai CA `ceph-s3.crt` yang sama dengan `S3Service`). Byte pada indeks ke-35 (yang terletak di bagian *ciphertext*, yakni mulai byte ke-28 dan seterusnya) dibalik seluruh 8 bit-nya memakai operasi **`^= 0xFF`**. Objek yang telah dimodifikasi tersebut lalu diunggah kembali ke bucket `gcm-test` menimpa **`s3_key` yang sama**, kemudian tombol **`Download`** ditekan pada modal `Download Archives` di UI NetBackup. Nilai **`SHA-256` objek S3 sebelum dan sesudah dimanipulasi** dicatat sebagai bukti bahwa biner objek di S3 memang telah berubah. *(Selain uji UI tersebut, skenario lokal di [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L132-L147) juga membalik byte indeks ke-35 via `tampered_bytes[35] ^= 0xFF`.)*
* **Langkah teknis `UJI-06`:** Pada snapshot hasil `UJI-01` di `gcm-test`, nilai `config_objects.object_sha256` dicatat, lalu diubah di PostgreSQL menjadi nilai SHA-256 lain yang valid (misalnya satu karakter heksadesimal diganti) melalui `psql` pada container PostgreSQL. Objek di Ceph RGW tidak diubah, sehingga pemeriksaan tag (Gerbang 1) tetap lolos dan hanya Gerbang 2 yang diuji. Tombol **`Download`** ditekan pada modal `Download Archives`. Setelah uji, nilai `object_sha256` dikembalikan ke nilai semula dan unduhan diulang untuk memastikan pemulihan kembali berhasil. Pengubahan hanya dilakukan pada baris `config_objects` milik repositori `gcm-test` (BAB I Batasan #12).
* **Catatan konsistensi penamaan kode audit (`Hal. 43 Poin 9`):** Pada kode aktual [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L238), `event_type` bernama **`CRYPTO_HMAC_INTEGRITY_TAMPER`** digunakan untuk mencatat kegagalan autentikasi **Tag GCM AES-128-GCM** ketika `s3_service.get_config_object` mendeteksi kerusakan/manipulasi payload. Penamaan tersebut berasal dari konvensi *legacy* skema log audit dan dipertahankan pada kode agar rekaman log historis tetap konsisten.

##### 3. Kriteria Keberhasilan Per Pengujian (`UJI-01` s.d. `UJI-06`)
* **`UJI-01`:** 64 byte awal objek mentah di bucket Ceph S3 tidak memuat teks konfigurasi yang terbaca sebagai *plaintext*, dan ukuran objek S3 sama persis dengan `len(P_comp) + 44` byte (`16B Salt + 12B IV + 16B Tag GCM`).
  * *Cara memperoleh `len(P_comp)` & bukti kondisi versi awal:* Nilai `len(P_comp)` diperoleh dengan menjalankan `zlib.compress(raw_bytes, level=6)` pada berkas hasil unduhan `UJI-02` di dalam container `api` (yang memakai versi pustaka `zlib` yang sama dengan aplikasi), lalu hasilnya ditambah `44 byte` dan dibandingkan dengan `ContentLength` objek dari `boto3` `head_object` (karena `config_objects.size_bytes` di DB menyimpan ukuran `raw_bytes`, bukan `len(P_comp)`). Sebagai bukti kondisi versi awal, satu objek *plaintext* dari tumpukan `network-backup-old` (bucket `network-backup-old`; `s3_key` dibaca dari tabel `config_objects` pada basis data `network_backup_old`, contohnya `network-config/1/objects/{content_sha256}_{cap waktu}_{kode acak}.text`) dibaca dengan cara yang sama dan ditampilkan berdampingan dengan objek terenkripsi hasil `UJI-01`.
* **`UJI-02`:** keluaran `sha256sum` berkas konfigurasi hasil unduhan sama persis dengan `object_sha256` di PostgreSQL, dan tercatat baris **`RESTORE_DOWNLOAD_SUCCESS`** pada `system_audit_logs`.
* **`UJI-03`:** endpoint mengembalikan respons **HTTP `500`** berkode **`INTEGRITY_VERIFICATION_FAILED`**, tercatat baris **`CRYPTO_HMAC_INTEGRITY_TAMPER`** (`CRITICAL`) pada `system_audit_logs`, dan tidak ada berkas konfigurasi yang diterima Administrator.
* **`UJI-04`:** fungsi `decrypt_payload_aes128` memunculkan **`IntegrityVerificationError`** (*fail-closed*) tanpa mengeluarkan satu byte pun teks konfigurasi (serta pada uji opsional *Unlock* bucket `gcm-test` memakai `Master Password` salah di `S3 Storage Management`, muncul penolakan HTTP `400 INVALID_REPO_PASSWORD`).
* **`UJI-05`:**
  1. Log akses Nginx (hasil ekspor harian) dan `system_audit_logs` tersedia lengkap untuk **14 tanggal berturut-turut**, tanpa tanggal yang hilang.
  2. Uji deteksi terkontrol dari IP peneliti (satu permintaan `GET` ke rute `/api/` dengan pola SQL injection pada *query string*, misalnya `?q=1 UNION SELECT NULL`, dan satu permintaan ke path sensitif yang tidak ada, misalnya `/.env`) tercatat sebagai **`SQLI_ATTEMPT`** dengan HTTP **`400`** dan sebagai **`SUSPICIOUS_PATH_PROBE`** (HTTP `404`).
  3. Setiap kejadian pada tingkat **"Serangan teridentifikasi"** memiliki respons sistem yang tercatat.
  4. **Tidak ada** event **`RESTORE_DOWNLOAD_SUCCESS`** yang berasal dari **IP eksternal**.
  5. Seluruh objek pada **`Tabel 3.4d`** lolos pencocokan `object_sha256` dan `ETag` pada hari ke-14.
* **`UJI-06`:** endpoint mengembalikan respons **HTTP `500`** berkode **`OBJECT_CHECKSUM_MISMATCH`**, tidak ada berkas konfigurasi yang diterima Administrator walaupun Tag GCM lolos, dan **tidak** tercatat baris `RESTORE_DOWNLOAD_SUCCESS` untuk percobaan tersebut pada `system_audit_logs`. Kegagalan ini hanya dicatat pada logger aplikasi (`logger.error`, Subbab 3.4.A.2). Setelah `object_sha256` dikembalikan, unduhan berikutnya berhasil dan `sha256sum` berkas sama dengan `object_sha256`.

##### 4. Tabel 3.4a Rancangan 6 Pengujian Inti Penelitian

**Ringkasan 6 pengujian**

| ID Uji | Pengujian | Menjawab |
| :---: | :--- | :--- |
| **UJI-01** | Backup melalui aplikasi ke Ceph S3 | RM #1; Tujuan #2 (a) |
| **UJI-02** | Unduh melalui aplikasi dengan kunci benar | RM #1; Tujuan #2 (b) |
| **UJI-03** | Manipulasi *ciphertext* pada objek uji | RM #1; Tujuan #2 (c) |
| **UJI-04** | Dekripsi dengan kunci salah | RM #1; Tujuan #2 (c) |
| **UJI-05** | Pengamatan internet publik minimal 14 hari | RM #2; Tujuan #2 (d) |
| **UJI-06** | Pemeriksaan SHA-256 (Gerbang 2) dengan nilai pembanding diubah | RM #1; Tujuan #2 (b) |

**Rincian per pengujian** *(disajikan sebagai kartu agar terbaca pada layar sempit; hasil aktual dan status diisi pada BAB IV, Bagian 5.2)*

**UJI-01 — Backup melalui aplikasi ke Ceph S3**

- **Cara eksekusi & objek yang diuji:** Eksekusi **`Backup Now`** pada UI NetBackup pada tumpukan `network-backup-testing`, lalu baca objek mentah langsung di Ceph RGW (`S3Service` + `master_password` di luar S3 + `payload_crypto.py`)
- **Tujuan & kriteria rancangan yang diperiksa:** 64 byte awal objek bukan *plaintext* konfigurasi yang terbaca, dan ukuran objek S3 sama dengan `len(P_comp) + 44 byte`
- **Bukti yang akan dikumpulkan:** Screenshot modal **`Download Archives`** (`object_sha256` & waktu WIB) **dan** screenshot pembacaan raw object + ukuran biner dari Ceph S3 (`boto3`)

**UJI-02 — Unduh melalui aplikasi dengan kunci benar**

- **Cara eksekusi & objek yang diuji:** Klik tombol **`Download`** pada modal **`Download Archives`** di UI NetBackup untuk snapshot hasil `UJI-01` (memakai kunci sah otomatis dari `master_key_encrypted` DB + `APP_SECRET` `.env`)
- **Tujuan & kriteria rancangan yang diperiksa:** Keluaran `sha256sum` berkas unduhan sama dengan `object_sha256` di PostgreSQL dan tercatat baris **`RESTORE_DOWNLOAD_SUCCESS`**
- **Bukti yang akan dikumpulkan:** Screenshot isi berkas hasil unduh yang terbaca utuh, hasil `sha256sum` yang cocok `object_sha256`, **dan** baris **`RESTORE_DOWNLOAD_SUCCESS`** di **`Audit & Security Logs`**

**UJI-03 — Manipulasi *ciphertext* pada objek uji**

- **Cara eksekusi & objek yang diuji:** Unduh objek `gcm-test` via Python `boto3`, balik 8 bit byte indeks ke-35 (`^= 0xFF`), unggah ulang ke `s3_key` yang sama, lalu tekan **`Download`** di UI (ditambah [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L132-L147))
- **Tujuan & kriteria rancangan yang diperiksa:** Respons **HTTP `500 INTEGRITY_VERIFICATION_FAILED`**, tercatat **`CRYPTO_HMAC_INTEGRITY_TAMPER`** di log, dan tidak ada berkas yang diterima
- **Bukti yang akan dikumpulkan:** Catatan `SHA-256` objek S3 sebelum vs sesudah `^= 0xFF`, screenshot error HTTP 500 di UI, baris **`CRYPTO_HMAC_INTEGRITY_TAMPER`** (`CRITICAL`) di **`Audit & Security Logs`**, **serta** screenshot terminal

**UJI-04 — Dekripsi dengan kunci salah**

- **Cara eksekusi & objek yang diuji:** Menguji dekripsi melalui terminal memakai [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L151-L162) maupun `decrypt_payload_aes128` atas objek dari `gcm-test` memakai kunci palsu (`"0"*32` atau `"f"*32`), ditambah opsional uji *Unlock* bucket `gcm-test` memakai `Master Password` salah di **`S3 Storage Management`**
- **Tujuan & kriteria rancangan yang diperiksa:** Muncul **`IntegrityVerificationError`** secara *fail-closed* tanpa mengeluarkan byte konfigurasi (serta penolakan `INVALID_REPO_PASSWORD` saat *Unlock* salah)
- **Bukti yang akan dikumpulkan:** Screenshot terminal utuh (perintah yang diketik, kunci palsu uji, dan pesan `IntegrityVerificationError`), plus opsional screenshot gagal *Unlock* pada UI

**UJI-05 — Pengamatan internet publik minimal 14 hari**

- **Cara eksekusi & objek yang diuji:** Server `ceph03` beroperasi pada domain publik (`Internet -> Firewall -> DMZ Switch -> Reverse Proxy -> Nginx ceph03 -> FastAPI`) selama **14 hari berturut-turut** (336 jam, tanggal `... s.d. ...`)
- **Tujuan & kriteria rancangan yang diperiksa:** Memenuhi indikator `2.17 d.3` dengan mencatat aktivitas internal vs eksternal beserta **indikasi serangan teridentifikasi dan respons sistem** (`Nginx logs` dan `system_audit_logs`), serta memeriksa keutuhan `object_sha256` objek S3 dari hari ke-0 ke hari ke-14
- **Bukti yang akan dikumpulkan:** Rekap `Tabel 3.4c` dan `Tabel 3.4d` disertai lampiran screenshot **`Audit & Security Logs`** / cuplikan log Nginx yang diberi nomor lampiran log

**UJI-06 — Pemeriksaan SHA-256 (Gerbang 2) dengan nilai pembanding diubah**

- **Cara eksekusi & objek yang diuji:** Ubah `config_objects.object_sha256` snapshot hasil `UJI-01` di PostgreSQL (hanya pada repositori `gcm-test`), lalu tekan **`Download`** di UI; kembalikan nilai semula setelah uji
- **Tujuan & kriteria rancangan yang diperiksa:** Respons **HTTP `500 OBJECT_CHECKSUM_MISMATCH`** dan tidak ada berkas yang diterima, walaupun Tag GCM lolos
- **Bukti yang akan dikumpulkan:** Screenshot nilai `object_sha256` sebelum dan sesudah diubah, screenshot error HTTP 500 di UI, cuplikan log aplikasi `Checksum mismatch for snapshot ...` (`docker compose logs api`), tidak adanya baris `RESTORE_DOWNLOAD_SUCCESS` untuk percobaan itu di **`Audit & Security Logs`**, serta unduhan yang berhasil setelah nilai dikembalikan

*(Kolom tabel final pada naskah Word BAB III: ID Uji | Pengujian | Cara Eksekusi & Objek yang Diuji | Tujuan & Kriteria Rancangan | Bukti yang Akan Dikumpulkan. Kolom Hasil Aktual dan Status berada pada tabel hasil BAB IV.)*

* **Penyajian bukti pada BAB IV:** Aturan penyajian bukti (pasangan tabel, tangkapan layar, dan paragraf penjelasan; jejak identitas yang konsisten; perintah pada tangkapan layar terminal) dicatat pada Bagian 5.4 sebagai pedoman penulisan BAB IV.

#### C. Pengukuran Kinerja Pendukung Sederhana (Untuk Menjawab Rumusan Masalah #2)
Pengukuran kinerja memakai **satu ukuran waktu**, yaitu **waktu operasional**: selang waktu dari saat pemicu aktif sampai proses selesai. Pada **Backup**, pemicunya adalah pemicu manual (`Backup Now`) atau otomatis (jadwal `Celery Beat`); waktu dihitung dari pembuatan catatan job (`backup_jobs.created_at`) sampai job mencapai status akhir (`backup_jobs.finished_at`). Kolom `duration_ms` tidak dipakai karena dihitung sejak job mulai diproses (`started_at`), tanpa waktu antrean. Pada **Unduh**, waktu dihitung dari permintaan `Download` sampai berkas selesai diterima klien. Pengukuran diulang **20 siklus** untuk setiap sampel, setiap versi (versi awal dan versi penguatan), dan setiap operasi (Backup dan Unduh); nilai yang dilaporkan adalah rata-rata (`t_rata-rata = (t_1 + t_2 + ... + t_n) / n`, n = 20). Karena waktu dihitung sepanjang operasi, hasilnya mencakup kompresi, PBKDF2 100.000 iterasi, AES-128-GCM, pemeriksaan SHA-256, dan transfer ke atau dari Ceph RGW, sehingga dibaca sebagai dampak keseluruhan alur dan bukan biaya enkripsi saja (BAB I Batasan #11). Tidak ditetapkan ambang batas angka target (`< 10 ms` dan `>= 60%` tidak dipakai karena belum memiliki dasar penetapan). Perubahan ukuran dipisahkan antara akibat kompresi (`raw_bytes` → `P_comp`) dan tambahan paket enkripsi tetap 44 byte. Skrip [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py) tidak lagi dipakai untuk mengukur waktu modul; skrip tetap dipakai pada `UJI-03` dan `UJI-04`, dan konstanta `iterations = 100` pada skrip tidak menjadi bagian rancangan ini.

* **Tabel 3.4b Rencana Pencatatan Waktu Operasional dan Ukuran File (20 Siklus per Sampel)**

| Parameter | Cara memperoleh | Bentuk rekap |
| :--- | :--- | :--- |
| Ukuran file | Ukur `raw_bytes`, `P_comp` (`zlib` level 6), dan objek S3 (`len(P_comp) + 44` byte) | Byte per sampel dan perubahan ukuran (%) |
| Waktu operasional | Ukur durasi Backup dan Unduh dari pemicu aktif sampai proses selesai (definisi di atas) pada versi awal dan versi penguatan, 20 siklus per sampel, dengan file, server, repositori tujuan, dan beban yang sebanding | Rata-rata per versi dan per operasi (ms), serta perubahan waktu (%) |

Perubahan ukuran dihitung sebagai (ukuran objek S3 − ukuran file asli) ÷ ukuran file asli × 100%; nilai negatif menunjukkan penghematan ruang. Waktu operasional dilaporkan bersama kondisi pengukuran (BAB I Batasan #11; Tabel 3.7 pada draf BAB III `TA-Master.md`). Setiap siklus Backup harus membentuk objek baru: `content_sha256` yang sama dengan backup sebelumnya menghasilkan `SUCCESS_NO_CHANGE` tanpa unggah (Subbab 3.3.B.1), sehingga konfigurasi sampel perlu berbeda pada setiap siklus. Peneliti menetapkan (25 Desember 2026): versi awal dijalankan pada tumpukan `network-backup-old` (port 8083, kode commit `a569b16`, repositori `Network-Backup-Old`, bucket `network-backup-old`); waktu Unduh diukur pada sisi klien dengan `curl` (opsi `-w` `time_total`) pada sesi administrator yang sudah masuk, dengan alat yang sama untuk kedua versi; penggunaan CPU dan sumber daya lain tidak dicatat, karena BAB I dan BAB II tidak memuatnya. Konfigurasi yang tidak berubah menghasilkan `SUCCESS_NO_CHANGE` dan memakai kembali objek yang sama (peneliti membenarkan). Pemeriksaan 25 Desember 2026 pada basis data `network_backup_old` menunjukkan perilaku berbeda pada versi awal: dua objek dengan `content_sha256` yang sama tersimpan sebagai dua objek terpisah (kunci memuat cap waktu dan kode acak), sehingga versi awal mengunggah pada setiap Backup. Bila konfigurasi sampel tidak diubah, Backup versi terbaru tidak mengunggah dan waktunya tidak sebanding dengan versi awal. Kode tumpukan `network-backup-old` berbeda dari kode final pada 22 berkas `backend/app` (antara lain `backup_execution_service.py`, `s3_service.py`, dan `job_state.py`), sehingga selisih waktu dibaca sebagai dampak keseluruhan versi sesuai BAB I Batasan #11, bukan sebagai biaya kompresi dan enkripsi saja. `[KONFIRMASI: (1) tumpukan versi terbaru pada pembandingan: `network-backup` (8081, memuat 62 snapshot produksi) atau `network-backup-testing` (8084; usulan, karena tidak menyentuh data produksi dan setara dengan tumpukan versi awal, tetapi kodenya harus disamakan dengan kode final lebih dulu, Bagian 5.3); (2) cara membuat konfigurasi berbeda pada setiap siklus Backup tanpa mengubah perangkat operasional; usulan: host Linux yang dapat dijangkau lewat SSH, didaftarkan dengan driver kustom (Driver Parametrik CLI), dengan perintah backup yang menampilkan salinan sampel konfigurasi ditambah satu baris unik per siklus; kelayakannya perlu dicoba pada tumpukan pengujian.]` Tabel hasil terisi (ukuran dan waktu operasional per sampel) disajikan pada BAB IV, Bagian 5.2.

*(Catatan: Pengujian opsional seperti `throughput` maupun kompatibilitas pembacaan objek pra-enkripsi lama `_is_positively_identified_legacy` tidak dijadikan pengujian inti terpisah agar rancangan tetap fokus pada kedua rumusan masalah.)*

#### D. Rincian Rancangan Pengamatan Internet Publik 14 Hari (`UJI-05` / `Indikator 2.17 d.3`)
1. **Komponen yang Diamati, Periode, & Pra-Syarat Dimulai:**
   * **Domain, port, dan endpoint yang terpapar:** Domain publik `https://netbackup.makuku.co.id` yang melayani antarmuka web (`/`, `/index.html`), endpoint autentikasi (`POST /api/v1/auth/login`), dan endpoint API (`/api/v1/...`) melalui reverse proxy (`10.11.50.0/24`) menuju Nginx dan FastAPI (pemetaan port: Bagian 5.3). `[KONFIRMASI: konfirmasi bahwa endpoint Ceph RGW port 7443 bersifat internal-only dan hanya layanan HTTPS port 443 domain aplikasi yang terpapar publik]`.
   * **Periode & syarat mulai:** Server `ceph03` diamati selama **14 hari kalender berturut-turut** (336 jam, rentang tanggal `... s.d. ...`), yang **dimulai hanya setelah seluruh implementasi final kode dan pengamanan terpasang di server `ceph03`**.
2. **Sumber Log, Penyimpanan Log Nginx, & Sinkronisasi Waktu:**
   * **Sumber log:** Log akses/error **Nginx** (teks per baris) dan tabel PostgreSQL **`system_audit_logs`** (`details` JSONB) yang mencatat IP klien melalui `X-Forwarded-For` / `X-Real-IP` ([`nginx.conf`](file:///opt/network-backup/nginx/nginx.conf)).
   * **Penyimpanan persisten log Nginx & sinkronisasi waktu:** Karena [`nginx.conf`](file:///opt/network-backup/nginx/nginx.conf) belum memiliki direktif `access_log` ke file host (log Nginx ditulis ke *stdout* container sehingga dapat hilang jika container dibuat ulang), peneliti mengekspor log container Nginx secara berkala setiap hari (`docker compose logs nginx` ke berkas arsip harian host selama 14 hari) dan menyinkronkan jam sistem `ceph03` terhadap NTP zona waktu `Asia/Jakarta` (WIB) agar stempel waktu Nginx cocok dengan `system_audit_logs`.
   * **Batas teknis log:** Permintaan ke `/` dan `/index.html` memakai `mirror /_security_inspect` (pencatatan non-blokir), sedangkan rute `/api/` dan fallback `@backend_inspect` diproses sinkron oleh `security_audit_middleware`; lalu lintas yang sudah ditolak di Firewall luar tidak tercatat di log aplikasi tanpa log Firewall. Middleware hanya memeriksa **path dan *query string*** (`path?query`); isi (*body*) permintaan `POST` tidak diperiksa, sehingga payload yang dikirim melalui *body* tidak tercatat sebagai `SQLI_ATTEMPT`, `XSS_ATTEMPT`, atau `PATH_TRAVERSAL_ATTEMPT`. `ACCESS_DENIED_403` hanya dicatat untuk respons `403` pada path `/api/v1/`, sedangkan `SUSPICIOUS_PATH_PROBE` dan `PATH_NOT_FOUND_404` hanya untuk respons `404` di luar `/favicon.ico`, `/robots.txt`, dan ikon *apple-touch*.
3. **Kriteria Penggolongan Kejadian `Tabel 3.4c` (Berbasis Bukti, Bukan Sekadar Label):**
   Penggolongan kejadian ke dalam tiga tingkat pada `Tabel 3.4c` dilakukan secara objektif sebagai berikut:
   * **Uji mandiri:** seluruh permintaan dari daftar IP peneliti dan jaringan internal `[KONFIRMASI: daftar IP publik peneliti dan rentang segmen jaringan internal perusahaan]`, termasuk uji deteksi terkontrol (1 permintaan `GET` dengan pola SQL injection pada *query string* ke `/api/` dan 1 permintaan ke path sensitif yang tidak ada).
   * **Aktivitas eksternal:** seluruh permintaan dari IP di luar daftar IP peneliti dan jaringan internal tersebut.
   * **Serangan teridentifikasi:** bagian dari aktivitas eksternal yang memenuhi minimal satu kriteria bukti berikut:
     * **(a)** path atau *query string* permintaan memuat pola SQL injection, XSS, atau path traversal (isi *body* `POST` tidak diperiksa middleware), dan polanya dikonfirmasi ulang dengan memeriksa kolom `endpoint` serta `details` (`pattern_matched`, `query_sample`);
     * **(b)** permintaan menuju path yang tidak ada di aplikasi dan umum dipakai untuk mencari celah (misalnya `/.env`, `/wp-admin`, atau `/phpmyadmin`) yang terkonfirmasi pada kolom `endpoint`;
     * **(c)** **5 kali atau lebih `LOGIN_FAILED`** dari IP sumber yang sama dalam rentang **10 menit**;
     * **(d)** satu kejadian **`ACCESS_DENIED_403`** atau lebih dari IP eksternal pada path `/api/v1/...` (respons `403` akibat pelanggaran RBAC atau CSRF), terkonfirmasi pada kolom `endpoint` dan `details.status_code = 403`.
   * *Aturan penyaringan label:* Label `event_type` dari `security_audit_middleware` hanya digunakan sebagai penyaring awal. Event `SCANNER_PROBING` dicatat tanpa diblokir oleh middleware, sehingga **dimasukkan ke "Serangan teridentifikasi" hanya bila permintaan tersebut memenuhi kriteria bukti (a) atau (b)** (bila hanya User-Agent scanner tanpa pola (a)/(b), dicatat pada "Aktivitas eksternal"). Demikian pula **`LOGIN_FAILED` tunggal** tetap digolongkan sebagai **"Aktivitas eksternal"**, bukan serangan teridentifikasi. Kategori dan angka pada tabel diisi murni dari bukti log setelah 14 hari berakhir.

* **Tabel 3.4c Format Rekapitulasi Pengamatan Log Internet Publik 14 Hari**

| Kelompok | Kriteria bukti | Respons sistem yang diharapkan |
| :--- | :--- | :--- |
| **Uji mandiri** | Permintaan dari IP peneliti dan jaringan internal, termasuk uji deteksi terkontrol (`SQLI_ATTEMPT` dan `SUSPICIOUS_PATH_PROBE`) | Uji SQL injection diblokir HTTP `400`; path sensitif dicatat dengan HTTP `404`; dipisahkan dari trafik eksternal |
| **Aktivitas eksternal** | Permintaan dari IP di luar daftar peneliti yang tidak memenuhi kriteria serangan (termasuk `PATH_NOT_FOUND_404` biasa, `LOGIN_FAILED` tunggal, dan `SCANNER_PROBING` tanpa pola a atau b) | Dilayani, atau ditolak `401`/`404` |
| **Serangan teridentifikasi (a)** | Path atau *query string* memuat pola SQL injection, XSS, atau path traversal; dikonfirmasi pada `endpoint` dan `details` | SQL injection dan XSS diblokir HTTP `400`; path traversal diblokir HTTP `403` |
| **Serangan teridentifikasi (b)** | Permintaan ke path celah umum yang tidak ada (`/.env`, `/wp-admin`, `/phpmyadmin`); `SUSPICIOUS_PATH_PROBE` atau `SCANNER_PROBING` berpola (b) | HTTP `404` dari FastAPI melalui `@backend_inspect` dan dicatat middleware |
| **Serangan teridentifikasi (c)** | 5 kali atau lebih `LOGIN_FAILED` dari satu IP dalam 10 menit | Ditolak HTTP `401` dan dicatat pada audit log |
| **Serangan teridentifikasi (d)** | Satu kejadian atau lebih `ACCESS_DENIED_403` dari IP eksternal pada `/api/v1/...` | Ditolak HTTP `403` dan dicatat pada audit log |

*Setiap baris direkap menurut jumlah kejadian, jumlah IP unik, respons sistem aktual, dan nomor lampiran log, dengan sumber log Nginx dan `system_audit_logs`. Tabel hasil terisi disajikan pada BAB IV, Bagian 5.2.*

* **Tabel 3.4d Format Verifikasi Integritas Objek Bucket Ceph S3 Selama Periode Pengamatan 14 Hari**

| Bukti | Hari ke-0 | Hari ke-14 | Kriteria |
| :--- | :--- | :--- | :--- |
| Identitas objek | `s3_key` snapshot produksi yang dipilih | `s3_key` snapshot yang diunduh | Merujuk ke objek yang sama |
| SHA-256 file | `object_sha256` dari PostgreSQL | `sha256sum` hasil unduhan | Sama, dan unduhan berhasil |
| `ETag` objek | `config_objects.etag` | `ETag` dari `boto3 head_object` | Sama (bukti pendukung) |

* **Prosedur Verifikasi `Tabel 3.4d`:** Objek yang diverifikasi adalah **snapshot produksi yang dibuat pada hari ke-0 di repositori aktif `network-backup`** (yang tetap aktif selama pengamatan 14 hari). Pada hari ke-0 dicatat **`s3_key`**, **`object_sha256`**, dan **`etag`** dari tabel PostgreSQL `config_objects`. Pada hari ke-14, objek diunduh melalui tombol **`Download`** di UI NetBackup. Objek dinyatakan **Cocok** apabila respons unduhan berhasil, hasil `sha256sum` berkas sama persis dengan `object_sha256`, dan nilai **`ETag`** dari `boto3` `head_object` sama dengan `config_objects.etag`.

---

### Subbab 3.5 Rancangan Basis Data
* **Ketentuan Panduan (Hal. 40 Poin 5):** Disajikan dalam bentuk **Class Diagram**, **Logical Record Structure (LRS)**, dan **Spesifikasi Basis Data**.
* **Pendekatan Penulisan (Opsi A — Tetap Patuh Struktur Pedoman & Jujur terhadap Sistem Eksisting):**
  * Judul subbab tetap dipertahankan **`Subbab 3.5 Rancangan Basis Data`** agar selaras dengan daftar isi pedoman resmi, lalu pada paragraf pembuka ditegaskan secara eksplisit mengenai **Basis Data yang Terlibat dalam NetBackup Eksisting**: aplikasi NetBackup telah memiliki skema basis data PostgreSQL operasional di server `ceph03`, sehingga pemodelan *Class Diagram*, *LRS*, dan *Spesifikasi Basis Data* pada subbab ini difokuskan pada **6 tabel inti yang terlibat langsung** dalam alur enkripsi, penyimpanan S3, dekripsi/verifikasi pemulihan, dan pencatatan uji publik 14 hari (plus tabel `users` hanya sebagai referensi *foreign key* otorisasi).

#### A. Diagram Relasi Entitas / Acuan Persiapan LRS & UML Class Diagram (6 Tabel Inti + Referensi `users`)
*(Catatan penyusunan gambar BAB III: Diagram Mermaid `erDiagram` di bawah ini adalah acuan relasi PK/FK antar-tabel dan hanya memuat kolom kunci serta kolom yang terkait pengamanan; seluruh atribut ada pada Spesifikasi Basis Data (bagian B). Pada naskah Word/Skripsi final, **Class Diagram (notasi UML dengan atribut + method/perilaku)** dan **Logical Record Structure (LRS)** **harus digambar terpisah** agar memenuhi Hal. 40 Poin 5.)*

```mermaid
erDiagram
    devices {
        bigint id PK
        varchar zabbix_host_id UK
        varchar hostname
        inet ip_address
        varchar vendor
        varchar model
    }
    storage_repositories {
        uuid id PK
        varchar name
        varchar bucket
        boolean is_active
        boolean is_initialized
        varchar master_key_encrypted
    }
    users {
        bigint id PK
        varchar username UK
        varchar role
    }
    backup_jobs {
        uuid id PK
        bigint device_id FK
        uuid repository_id FK
        bigint requested_by FK
        varchar state
        char_64 content_sha256
    }
    config_objects {
        bigint id PK
        bigint device_id FK
        uuid repository_id FK
        char_64 content_sha256
        char_64 object_sha256
        text s3_key
        varchar etag
    }
    snapshots {
        bigint id PK
        bigint device_id FK
        uuid backup_job_id FK
        bigint config_object_id FK
        uuid repository_id FK
        timestamptz captured_at
    }
    system_audit_logs {
        bigint id PK
        bigint user_id FK
        timestamptz created_at
        varchar event_type
        varchar source_ip
        varchar endpoint
        jsonb details
    }

    devices ||--o{ backup_jobs : "memiliki"
    devices ||--o{ config_objects : "memiliki"
    devices ||--o{ snapshots : "memiliki"
    storage_repositories ||--o{ backup_jobs : "dipakai_oleh"
    storage_repositories ||--o{ config_objects : "menyimpan_di_bucket"
    storage_repositories ||--o{ snapshots : "mengelompokkan"
    backup_jobs ||--o| snapshots : "menghasilkan"
    config_objects ||--o{ snapshots : "dirujuk_oleh"
    users ||--o{ backup_jobs : "memicu"
    users ||--o{ system_audit_logs : "tercatat_pada"
```

*(Acuan Class Diagram, diturunkan dari kelas model SQLAlchemy pada `backend/app/models/` dan atribut yang sama dengan diagram di atas. Kelas model tidak memuat operasi yang didefinisikan aplikasi; operasi enkripsi dan dekripsi berada pada modul `payload_crypto.py`, bukan pada kelas model, sehingga diagram hanya memuat atribut dan hubungan. Gambar akhir untuk naskah digambar ulang oleh peneliti.)*

```mermaid
classDiagram
    class Device {
        +id : bigint PK
        +zabbix_host_id : varchar UK
        +hostname : varchar
        +ip_address : inet
        +vendor : varchar
        +model : varchar
    }
    class StorageRepository {
        +id : uuid PK
        +name : varchar
        +bucket : varchar
        +is_active : boolean
        +is_initialized : boolean
        +master_key_encrypted : varchar
    }
    class User {
        +id : bigint PK
        +username : varchar UK
        +role : varchar
    }
    class BackupJob {
        +id : uuid PK
        +device_id : bigint FK
        +repository_id : uuid FK
        +requested_by : bigint FK
        +state : varchar
        +content_sha256 : char64
    }
    class ConfigObject {
        +id : bigint PK
        +device_id : bigint FK
        +repository_id : uuid FK
        +content_sha256 : char64
        +object_sha256 : char64
        +s3_key : text
        +etag : varchar
    }
    class Snapshot {
        +id : bigint PK
        +device_id : bigint FK
        +backup_job_id : uuid FK
        +config_object_id : bigint FK
        +repository_id : uuid FK
        +captured_at : timestamptz
    }
    class SystemAuditLog {
        +id : bigint PK
        +user_id : bigint FK
        +created_at : timestamptz
        +event_type : varchar
        +source_ip : varchar
        +endpoint : varchar
        +details : jsonb
    }
    Device "1" --> "0..*" BackupJob : memiliki
    Device "1" --> "0..*" ConfigObject : memiliki
    Device "1" --> "0..*" Snapshot : memiliki
    StorageRepository "1" --> "0..*" BackupJob : dipakai oleh
    StorageRepository "1" --> "0..*" ConfigObject : menyimpan
    StorageRepository "1" --> "0..*" Snapshot : mengelompokkan
    BackupJob "1" --> "0..1" Snapshot : menghasilkan
    ConfigObject "1" --> "0..*" Snapshot : dirujuk oleh
    User "1" --> "0..*" BackupJob : memicu
    User "1" --> "0..*" SystemAuditLog : tercatat pada
```

#### B. Spesifikasi Basis Data Lengkap 6 Tabel Inti (Sesuai Model PostgreSQL Aktual)

##### 1. `config_objects` ([`config_object.py`](file:///opt/network-backup/backend/app/models/config_object.py)) — Metadata & Pembanding Integritas Objek S3

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Enkripsi & Dekripsi |
| :--- | :--- | :--- | :--- |
| `id` | `BIGINT` | `PK`, Auto-increment | Identitas unik catatan objek S3 |
| `device_id` | `BIGINT` | `FK -> devices.id`, `NOT NULL` | Pemilik perangkat dari objek konfigurasi |
| `repository_id` | `UUID` | `FK -> storage_repositories.id`, `NULL` | Repositori Ceph S3 tempat objek disimpan |
| `content_sha256` | `CHAR(64)` | `NOT NULL`, Unique Index `uq_config_object_content (repository_id, device_id, content_sha256)` | Hash SHA-256 konfigurasi ternormalisasi untuk cek perubahan (*deduplication*) & verifikasi semantik |
| `object_sha256` | `CHAR(64)` | `NOT NULL` | **Hash SHA-256 teks asli (`raw_bytes`)** sebelum kompresi/enkripsi; dicocokkan ulang saat `VERIFYING` & saat `download_snapshot` (**Gerbang 2**) |
| `s3_bucket` | `VARCHAR(255)` | `NOT NULL`, bagian dari `uq_config_object_s3_key (repository_id, s3_bucket, s3_key)` | Nama bucket Ceph RGW tempat paket terenkripsi disimpan |
| `s3_key` | `TEXT` | `NOT NULL`, Unique Index `uq_config_object_s3_key (repository_id, s3_bucket, s3_key)` | Alamat jalur objek di Ceph S3 (`network-config/{device.id}/objects/...`) |
| `extension` | `VARCHAR(16)` | `NOT NULL` | Ekstensi keluaran berkas konfigurasi sesuai driver (mis. `rsc`, `txt`, `text`; `cfg` pada driver uji/kustom) |
| `size_bytes` | `BIGINT` | `NOT NULL` | Ukuran byte mentah asli (`len(raw_bytes)`) yang dicatat saat penyimpanan objek |
| `etag` | `VARCHAR(255)` | `NULL` | Nilai `ETag` respons Ceph RGW saat unggah S3 berhasil |
| `storage_status` | `VARCHAR(16)` | `NOT NULL` (`available`, `deleted`, `error`, `pending_delete`) | Status ketersediaan fisik objek di bucket Ceph S3 |
| `uploaded_at` | `TIMESTAMPTZ` | `NULL` | Waktu objek terenkripsi selesai diunggah ke Ceph RGW |
| `verified_at` | `TIMESTAMPTZ` | `NULL` | Waktu verifikasi baca-dekripsi (`VERIFYING`) dinyatakan cocok |
| `deleted_at`, `created_at` | `TIMESTAMPTZ` | `deleted_at NULL`, `created_at NOT NULL` | Jejak waktu penghapusan retensi dan pembuatan catatan |


##### 2. `snapshots` ([`snapshot.py`](file:///opt/network-backup/backend/app/models/snapshot.py)) — Indeks Arsip Pemulihan / *Restore*

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Alur Pemulihan |
| :--- | :--- | :--- | :--- |
| `id` | `BIGINT` | `PK`, Auto-increment | ID snapshot yang dipilih Admin saat `Download Archives` |
| `device_id` | `BIGINT` | `FK -> devices.id`, `NOT NULL` | Relasi ke perangkat jaringan |
| `backup_job_id` | `UUID` | `FK -> backup_jobs.id`, `UNIQUE`, `NOT NULL` | Relasi 1:1 ke eksekusi job backup pembuatnya |
| `config_object_id` | `BIGINT` | `FK -> config_objects.id`, `NOT NULL` | Penunjuk ke `s3_key` dan `object_sha256` di `config_objects` saat dekripsi/unduh |
| `repository_id` | `UUID` | `FK -> storage_repositories.id`, `NULL` | Validasi kecocokan repositori aktif saat pemulihan (`REPOSITORY_MISMATCH`) |
| `captured_at` | `TIMESTAMPTZ` | `NOT NULL` | Waktu pengambilan konfigurasi perangkat |
| `change_status` | `VARCHAR(16)` | `NOT NULL` (`baseline`, `changed`, `no_change`) | Penanda kondisi perubahan isi konfigurasi |
| `retention_policy_at_capture` | `VARCHAR(32)` | `NOT NULL` (`standard_31`, `smart_7_4_12_3`) | Kebijakan retensi yang berlaku saat snapshot dibuat |
| `display_filename` | `VARCHAR(255)` | `NOT NULL` | Nama berkas konfigurasi yang diterima Admin saat mengunduh hasil dekripsi |
| `is_retained`, `expired_at`, `created_at` | `BOOLEAN` / `TIMESTAMPTZ` | `is_retained NOT NULL`, `expired_at NULL` | Status ketersediaan snapshot sebelum kedaluwarsa retensi |


##### 3. `backup_jobs` ([`backup_job.py`](file:///opt/network-backup/backend/app/models/backup_job.py)) — Pencatatan Tahap & Kinerja Eksekusi Backup

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Enkripsi & Pengujian |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identitas unik eksekusi tugas backup |
| `device_id` | `BIGINT` | `FK -> devices.id`, `NOT NULL` | Target perangkat backup |
| `repository_id` | `UUID` | `FK -> storage_repositories.id`, `NULL` | Repositori S3 aktif saat job dijalankan |
| `requested_by` | `BIGINT` | `FK -> users.id`, `NULL` | Pengguna pemicu backup manual (`NULL` jika terjadwal) |
| `trigger_type`, `driver_key` | `VARCHAR(16)` / `VARCHAR(64)` | `trigger_type NOT NULL` (`manual`, `scheduled`) | Jenis pemicu dan kunci driver perangkat SSH |
| `state` | `VARCHAR(40)` | `NOT NULL` | Status siklus eksekusi (`HASHING`, `UPLOADING`, `VERIFYING`, `SUCCESS_CHANGED`, `SUCCESS_NO_CHANGE`, `FAILED`, dll.) |
| `content_sha256` | `CHAR(64)` | `NULL` | Hash SHA-256 teks ternormalisasi yang dihasilkan pada tahap `HASHING` |
| `change_status` | `VARCHAR(16)` | `NULL` | Status `baseline`, `changed`, atau `no_change` |
| `raw_size_bytes`, `normalized_size_bytes` | `BIGINT` | `NULL` | Ukuran teks mentah asli dan ternormalisasi sebelum kompresi/enkripsi |
| `failure_stage`, `failure_code`, `failure_message` | `VARCHAR` / `TEXT` | `NULL` | Mencatat tahap/kode kegagalan bila gagal di tahap `ENCRYPTING`, `VERIFYING`, atau `UPLOADING` |
| `scheduled_for`, `started_at`, `finished_at`, `duration_ms`, `created_at` | `TIMESTAMPTZ` / `BIGINT` | `created_at NOT NULL` | Waktu mulai, selesai, serta total durasi proses eksekusi (ms) |
| *(Kolom operasional lain)* | `VARCHAR` / `SMALLINT` / `TIMESTAMPTZ` | `NULL` / `NOT NULL` | `celery_task_id`, `attempt_count`, `max_attempts`, `zabbix_status_at_start`, `zabbix_checked_at` |


##### 4. `storage_repositories` ([`storage_repository.py`](file:///opt/network-backup/backend/app/models/storage_repository.py)) — Endpoint S3 & Referensi Kunci Aktif

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Enkripsi & Dekripsi S3 |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identitas unik konfigurasi repositori S3 |
| `name`, `endpoint`, `bucket` | `VARCHAR(128)` / `VARCHAR(255)` | `NOT NULL` | Nama profil serta alamat endpoint & bucket Ceph RGW aktif |
| `access_key`, `secret_key_encrypted` | `VARCHAR(128)` / `VARCHAR(512)` | `NOT NULL` | Kredensial autentikasi koneksi `S3Service` ke Ceph RGW |
| `secure`, `is_active`, `is_initialized` | `BOOLEAN` | `NOT NULL` (Unique partial index `is_active = true`) | Status TLS, repositori aktif tunggal, dan inisialisasi |
| `master_key_encrypted`, `repo_manifest` | `VARCHAR(512)` / `JSONB` | `NULL` | `master_key_encrypted` menyimpan password repositori terenkripsi (`APP_SECRET` `.env`) untuk menurunkan `K_master` di luar bucket S3 saat `put_config_object` dan `get_config_object`; sedangkan `repo_manifest` mencatat status verifikasi `repo_manifest.enc` (penanda inisialisasi bucket dan *Unlock*) |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | Jejak waktu pembuatan & pembaruan konfigurasi repositori |


##### 5. `devices` ([`device.py`](file:///opt/network-backup/backend/app/models/device.py)) — Master Perangkat Jaringan

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Alur Backup |
| :--- | :--- | :--- | :--- |
| `id` | `BIGINT` | `PK`, Auto-increment | ID perangkat dan penentu prefiks jalur `s3_key` (`network-config/{id}/objects/...`) |
| `zabbix_host_id`, `hostname`, `ip_address` | `VARCHAR` / `INET` | `zabbix_host_id UNIQUE`, `NOT NULL` | Identitas perangkat dan alamat IP sasaran penarikan konfigurasi SSH |
| `vendor`, `model`, `host_group` | `VARCHAR` | `host_group NOT NULL` | Identitas vendor/model; `host_group` diisi `Network Device` oleh sinkronisasi Zabbix (`zabbix_service.py`) sehingga tidak membedakan keenam jenis perangkat BAB I (pembedaan mengikuti `vendor`/`model` dan driver backup) |
| `availability_status`, `source_present` | `VARCHAR(16)` / `BOOLEAN` | `NOT NULL` | Ketersediaan perangkat dan sinkronisasi dari Zabbix (`created_at`, `updated_at`, `availability_checked_at`, `zabbix_last_sync_at`) |


##### 6. `system_audit_logs` ([`audit_log.py`](file:///opt/network-backup/backend/app/models/audit_log.py)) — Audit Keamanan & Instrumen Uji Publik 14 Hari

| Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Keamanan & Pengujian 14 Hari |
| :--- | :--- | :--- | :--- |
| `id` | `BIGINT` | `PK`, Auto-increment | ID log audit berurutan |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | Stempel waktu kejadian untuk rekap pengamatan 14 hari (336 jam) |
| `category`, `severity`, `event_type` | `VARCHAR(32)` / `VARCHAR(16)` / `VARCHAR(64)` | `NOT NULL` | Klasifikasi insiden (`CRYPTO_HMAC_INTEGRITY_TAMPER`, `PAYLOAD_DECRYPTION_FAILED`, `RESTORE_DOWNLOAD_SUCCESS`, `BACKUP_SUCCESS`, `SCANNER_PROBING`, `SQLI_ATTEMPT`, `XSS_ATTEMPT`, `PATH_TRAVERSAL_ATTEMPT`, `ACCESS_DENIED_403`, `SUSPICIOUS_PATH_PROBE`, `LOGIN_FAILED`, dll.) |
| `source_ip`, `user_agent`, `endpoint` | `VARCHAR(64)` / `VARCHAR(255)` | `NULL` | Alamat IP asal, agen, dan endpoint akses nyata dari internet |
| `user_id`, `username` | `BIGINT` (`FK -> users.id`) / `VARCHAR(128)` | `NULL` | Identitas pengguna terkait (bila terautentikasi) |
| `message`, `details` | `TEXT` (`NOT NULL`) / `JSONB` (`NULL`) | - | Rincian pesan insiden dan parameter teknis kejadian |

  * **Catatan Keselarasan Kode vs Laporan (`Hal. 43 Poin 9`):** Pada kode aktual ([`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py#L532-L758) & [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L272-L273)), `object_sha256` diverifikasi terhadap hasil dekripsi penuh (`raw_bytes`), sedangkan `content_sha256` dipakai untuk deteksi perubahan (*deduplication*) & verifikasi semantik, dan kolom `config_objects.size_bytes` menyimpan panjang `raw_bytes` sementara ukuran objek terenkripsi S3 diukur langsung dari Ceph RGW / `benchmark_crypto_test.py`.
  * **Tabel di Luar Fokus Inti:** Tabel `users` hanya disinggung singkat sebagai relasi *foreign key* (`requested_by` / `user_id`) dan pembatas hak akses `admin` vs `viewer`, sedangkan 5 tabel operasional eksisting lainnya (`device_backup_settings`, `snapshot_retention_marks`, `custom_drivers`, `integration_status`, `repository_device_setting_archives`) tidak perlu dimodelkan rinci agar pembahasan fokus pada pengamanan objek S3.

---

### Subbab 3.6 Rancangan Menu
* **Ketentuan Panduan:** Peta navigasi menu aplikasi yang memuat alur pengoperasian fitur utama yang diuji.
* **Prinsip Penyusunan:** **Penelitian ini tidak mengubah alur menu utama NetBackup.** Seluruh mekanisme kompresi `zlib`, enkripsi **AES-128-GCM**, serta verifikasi **Tag GCM** dan **SHA-256** berjalan di backend (`ceph03`), sementara menu UI eksisting (`frontend/index.html`) berfungsi sebagai antarmuka operasional dan pemantau pengujian.

#### A. Struktur Menu & Pembagian Ruang Lingkup Penelitian
1. **`Login` (`#login-modal`):** Autentikasi pengguna dan penetapan peran `admin` atau `viewer`.
2. **`Device List` (Dashboard Utama):**
   * **`Backup`** *(`admin` — [`api/backups.py`](file:///opt/network-backup/backend/app/api/backups.py#L88-L91))* — memicu alur enkripsi (`SSH -> SHA-256 -> zlib -> AES-128-GCM -> Ceph RGW -> VERIFYING`).
   * **`Backup History & Logs`** *(`#backup-history-dialog`, `admin` dan `viewer`)* — menampilkan status job, ukuran, durasi, serta nilai `content_sha256` hasil eksekusi backup ([`api/backups.py`](file:///opt/network-backup/backend/app/api/backups.py#L41)).
   * **`Download Archives`** *(`admin` — [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L62-L181) & [`archives.js`](file:///opt/network-backup/frontend/js/archives.js#L165-L209))* — menampilkan nilai **`object_sha256`** objek backup serta tombol `Download` yang memicu alur dekripsi dan verifikasi dua gerbang (`viewer` melihat status terkunci *Locked*).
   * **`Export`** *(`#export-btn`, `admin` dan `viewer`)* — mengunduh rekap riwayat backup dalam format `.xlsx` atau `.pdf`.
3. **Menu Header (`#admin-menu`):**
   * **`S3 Storage Management`** *(`#s3-management-btn`, khusus `admin`)* — mengatur repositori aktif (pada tumpukan pengujian, repositori uji `gcm-test`) dan melakukan *Unlock* dengan `Master Password` (mendukung uji `UJI-04` opsional).
   * **`Audit & Security Logs`** *(`#logs-monitoring-btn`, dapat diakses login `admin`/`viewer` pada [`api/audit_logs.py`](file:///opt/network-backup/backend/app/api/audit_logs.py#L62-L133); dipakai Admin untuk audit pengujian)* — menampilkan tabel `system_audit_logs` sebagai bukti `UJI-02`, `UJI-03`, dan `UJI-05` beserta ekspor `.xlsx`/`.pdf`.
   * **Di luar ruang lingkup inti pengamanan objek S3:**
     * **`Encryption & Compression Visualizer`** *(`/crypto-animation.html`)* — dinyatakan **di luar ruang lingkup operasional inti** (hanya berupa halaman simulator visual edukatif / media bantu opsional penjelasan rumus saat sidang, bukan bagian alur backup–restore utama).
     * **`Backup Worker Management`** *(`admin`)* dan **`Manage account` (`#preferences-btn`, termasuk manajemen pengguna oleh `admin`)** — berada di luar ruang lingkup pengamanan objek S3.

#### B. Diagram Hierarki Menu NetBackup (Sesuai Ruang Lingkup Penelitian)

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 30, "rankSpacing": 30}}}%%
flowchart TD
    Root(["Aplikasi NetBackup"]) --> Auth["Login"]
    Auth --> Dash

    subgraph Dash ["Device List"]
        subgraph FIT ["Fitur pada halaman"]
            M1["Backup"]
            M2["Backup History & Logs"]
            M3["Download Archives"]
            M4["Export"]
            M1 ~~~ M2 ~~~ M3 ~~~ M4
        end
        subgraph HDR ["Menu Header"]
            H1["S3 Storage Management"]
            H2["Audit & Security Logs"]
            H3["Encryption & Compression Visualizer"]
            H4["Backup Worker Management<br/>Manage account"]
            H1 ~~~ H2 ~~~ H3 ~~~ H4
        end
    end

    classDef inti fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef luar fill:#f3f4f6,stroke:#9ca3af,stroke-dasharray:4 3,color:#111
    classDef base fill:#dcfce7,stroke:#15803d,color:#111
    class M1,M2,M3,M4,H1,H2 inti
    class H3,H4 luar
    class Root,Auth base
```

*Keterangan peran dan fungsi setiap menu ada pada Bagian A di atas. Legenda: biru = menu dalam ruang lingkup pengamanan objek S3; abu-abu putus-putus = di luar ruang lingkup inti; hijau = pintu masuk aplikasi.*

---

### Subbab 3.7 Rancangan Layar
* **Ketentuan Panduan:** Sketsa/wireframe rancangan layar yang selaras dengan menu dalam ruang lingkup Subbab 3.6 untuk diwujudkan dan didokumentasikan di BAB IV.
* **Daftar Layar yang Dibuat Wireframe + Keterangan Komponennya (Selaras Subbab 3.6):**
  1. **Layar `Login`** (gerbang autentikasi peran `admin` vs `viewer`).
  2. **Layar Utama Dashboard `Device List`** (tabel perangkat, tombol `Backup`, akses ke `Backup History & Logs`, `Download Archives`, `Export`, serta dropdown menu header).
  3. **Layar / Modal `Backup History & Logs`** (ringkasan status job, ukuran, durasi, serta kolom `content_sha256`).
  4. **Layar / Modal `Download Archives`** (daftar snapshot, tampilan `object_sha256`, serta tombol `Download` pemicu dekripsi & verifikasi dua gerbang).
  5. **Layar / Modal `Export`** (pemilihan format `.xlsx` atau `.pdf` beserta filter rentang tanggal).
  6. **Layar / Modal `S3 Storage Management`** (repositori aktif dan form *Unlock* `Master Password`; pada tumpukan pengujian repositorinya `gcm-test`).
  7. **Layar / Modal `Audit & Security Logs`** (filter periode/kategori/event untuk menampilkan bukti `RESTORE_DOWNLOAD_SUCCESS`, `CRYPTO_HMAC_INTEGRITY_TAMPER`, dan log eksternal `UJI-05`).
  *(Catatan: `Encryption & Compression Visualizer`, `Backup Worker Management`, dan `Manage account` tidak dibuatkan wireframe inti karena berada di luar ruang lingkup pengamanan objek S3.)*
* **Kewajiban Panduan (Hal. 36 Poin 4 & 5):** Setiap halaman yang menampilkan wireframe rancangan layar **wajib disertai teks keterangan dan penjelasan fungsi komponen** agar halaman dihitung dalam ketentuan jumlah halaman minimum.

---

## 4. Checklist Validasi & Hal yang Masih Perlu Dilengkapi Sebelum BAB III Final

1. **Tetap Lurus pada 2 Rumusan Masalah:** Tidak membahas fitur antarmuka tambahan maupun membedah rumus internal brankas `NBV1`/`NBM1`, namun menjelaskan secara akurat bahwa kunci data (`K_master` → `K_file`) diturunkan di luar S3 dari `master_password` repositori (`storage_repositories.master_key_encrypted` + `APP_SECRET` `.env`) dan `Salt` acak, sementara `repo_manifest.enc` hanya menandai inisialisasi/*Unlock* (disertai fallback baca arsip historis pra-pembaruan).
2. **Proporsi & Tebal Halaman (Hal. 36):** Total halaman **BAB III + BAB IV > BAB I + BAB II + BAB V**, dengan total BAB I–V **minimal 40 halaman** (tidak termasuk lampiran).
3. **Setiap Gambar/Diagram Wajib Ada Penjelasan Teks (Hal. 36 Poin 4 & 5):** Halaman yang hanya memuat gambar, topologi, LRS, flowchart, atau wireframe saja tidak dihitung.
4. **Kesesuaian Algoritma, Urutan Log, & Batas Pustaka (`Hal. 43 Poin 9`):** Parameter (`AES-128-GCM`, `Salt 16B`, `IV 12B`, `Tag 16B`, `K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100.000, dkLen=16)`, `zlib level 6`, `AAD = None`), pemisahan 2 lapis log (`security_logging.py` vs `system_audit_logs`), dan batas pemanggilan pustaka `AESGCM` (`cryptography`) vs model teoretis NIST SP 800-38D harus konsisten dengan [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py), [`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py), [`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py), dan [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py).
5. **Daftar Bagian yang Masih Perlu Dilengkapi Peneliti untuk BAB III Final:**
   * **Daftar konkret sampel uji & status infrastruktur untuk BAB III final:** mencatat jumlah sampel dan hostname per jenis perangkat pada Tabel 3.1 (hasilnya disajikan di BAB IV), memilih jendela 14 hari berturut-turut (`UJI-05`; tanggal diisi paling akhir, Bagian 7 butir D8) serta kesiapan tumpukan pengujian `network-backup-testing`, mengonfirmasi firewall proxy TLS `10.11.50.0/24` & keterpaparan non-publik RGW `:7443`, mengisi daftar IP publik peneliti dan segmen jaringan internal, menentukan `s3_key` objek pembanding pra-enkripsi (`UJI-01`), serta menyiapkan ekspor harian log Nginx (`docker compose logs nginx`) dan sinkronisasi NTP `Asia/Jakarta`;
   * **Diagram resmi siap cetak Word/Skripsi:** menggambar rapi **UML Class Diagram dan LRS secara terpisah** (`Subbab 3.5`), **Diagram Hierarki Menu** (`Subbab 3.6`), dan **7 Wireframe Layar + Keterangan Komponen** (`Subbab 3.7`);
   * **Pelaksanaan uji & pengumpulan bukti (`UJI-01` s.d. `UJI-06`, `Tabel 3.4b`, `Tabel 3.4c`, `Tabel 3.4d`):** screenshot berpasangan UI + raw Ceph S3 (`boto3`, `len(P_comp)+44`, hexdump 64B) + terminal `benchmark_crypto_test.py`, catatan `SHA-256` objek S3 sebelum/sesudah `^= 0xFF` pada `UJI-03`, catatan `object_sha256` sebelum/sesudah diubah pada `UJI-06`, uji deteksi terkontrol `SQLI_ATTEMPT` + `SUSPICIOUS_PATH_PROBE`, serta verifikasi hari ke-0 vs hari ke-14 pada `Tabel 3.4d` beserta nomor lampiran log;
   * **Kelengkapan Syarat Sidang:** Nilai *Similarity* Turnitin **maksimal 30%** (upload H-2 sebelum sidang — hal. 36 poin 6) dan melampirkan **Surat Keterangan Riset resmi dari PT Lucky Mom Indonesia** (hal. 36 poin 9 & hal. 38 poin q).
6. **Keselarasan dengan BAB I–II (`TA-Master.md`):** istilah, nomor Batasan (#3–#14), Rumusan Masalah, Tujuan #2 (a–d), dan tabel penelitian terdahulu (Tabel 2.1) pada Subbab 3.2 telah mengikuti BAB I–II (lihat Tabel Keselarasan pada Bagian 1). Periksa ulang bila BAB I–II direvisi.
7. **Kategori topik: Security, bukan Kriptografi.** Peneliti menetapkan topik sebagai `2.17 Security` (25 Desember 2026). Karena itu indikator khusus Kriptografi (implementasi algoritma dari awal atau *scratch*, modifikasi algoritma, dan ilustrasi perhitungan pada lampiran; Panduan Hal. 14) tidak berlaku. Indikator Security yang dipenuhi: menggunakan metode atau algoritma pengamanan, menjelaskan urutan langkah kerja (Subbab 3.3.B.2), menunjukkan algoritma yang digunakan (BAB IV, Bagian 5.7), serta memperlihatkan letak pengamanan, topologi, dan pengujian internet 14 hari. Enkripsi AES-GCM pada aplikasi memakai pustaka `cryptography` (`AESGCM`); batas antara kode aplikasi dan pustaka dijelaskan pada BAB III dan BAB IV.
8. **Kompatibilitas objek lama:** `derive_file_key` pada kode saat ini memakai PBKDF2; paket S3 tidak memuat penanda versi KDF, sehingga objek yang dienkripsi dengan versi sebelumnya (`SHA-256(K_master || Salt)`) tidak dapat didekripsi oleh kode ini. Seluruh sampel `UJI-01` s.d. `UJI-06` dan objek hari ke-0 pada `Tabel 3.4d` harus dibuat **setelah** implementasi final terpasang. Pada tumpukan `network-backup-testing`, kode disamakan dengan kode final lebih dulu (Bagian 5.3).
9. **Konsistensi rujukan dan kuota jurnal:** peneliti menyatakan bahwa skripsi boleh menjadi salah satu rujukan (25 Desember 2026). Panduan A5 menyebut "minimal 10 referensi ilmiah berupa jurnal" pada BAB II, sedangkan Panduan A7 (Hal. 43 butir 8) hanya mensyaratkan sekurang-kurangnya satu jurnal. Risiko yang tersisa: bila rujukan Liandaru dkk. dikutip sebagai skripsi, jurnal pada Tabel 2.1 berjumlah 9. Cara yang paling aman adalah mengutip artikel jurnal 2025 (DOI `10.20885/snati.v4.i1.2`, sudah ada pada Daftar Pustaka), menyamakan `Summary-Jurnal.md` dengan artikel itu, dan membiarkan kalimat "sepuluh jurnal" pada BAB II. Bila skripsi tetap dipakai, kalimat itu menjadi "sepuluh penelitian" dan penafsiran A5 dikonfirmasi kepada pembimbing. Dalam kedua kasus, tahun dan jenis rujukan pada BAB II, Daftar Pustaka, dan `Summary-Jurnal.md` harus sama dengan dokumen yang dikutip.
10. **Pemisahan BAB III dan BAB IV:** Hasil aktual, tabel hasil terisi, lingkungan percobaan, rincian implementasi, dan tampilan layar tidak ditulis di BAB III; seluruhnya tercatat pada Bagian 5. Periksa bahwa BAB IV memuat ketujuh unsur menurut Panduan Hal. 40–41 (kerangka usulan pada Bagian 5.6).
11. **Topologi (dijawab peneliti pada 25 Desember 2026):** (a) `ceph01`, `ceph02`, dan `ceph03` sama-sama menjalankan HAProxy; konfigurasi HAProxy pada `ceph03` meneruskan `netbackup.makuku.co.id` ke `10.11.50.53:8081`; (b) `Access Switch` pada topologi adalah `Distribution Switch`. Basis data aplikasi memuat 25 perangkat aktif: 10 switch `MKK-HQ_DS-01` s.d. `MKK-HQ_DS-10`, 1 DMZ switch, 1 core switch, 1 router, 1 firewall, dan 11 *access point*. Istilah yang dipakai adalah `Distribution Switch`, sesuai BAB I dan Tabel 3.1; (c) aturan firewall mengizinkan SSH dari `ceph03` ke perangkat pada segmen pengguna internal. **Masih terbuka:** HAProxy pada `ceph03` membuka *stats socket* `0.0.0.0:1999` dengan `level admin` pada semua antarmuka. Peneliti perlu memastikan port itu tidak dapat dijangkau dari internet, karena Subbab 3.4.D menyatakan bahwa hanya HTTPS port 443 yang terpapar.
12. **Status sinkronisasi `TA-Master.md`:** `TA-Master.md` adalah hasil ekspor Google Docs dan tidak diubah secara langsung. Seluruh perubahan yang diperlukan (D1, D2, D3, Tabel 3.6, Subbab 3.4.4 dan Tabel 3.7, Daftar Pustaka, serta penyesuaian BAB I dan BAB II) ditulis sebagai instruksi beserta teks siap tempel pada Bagian 7.3, dan diterapkan peneliti pada Google Docs. Perbedaan yang tersisa antara draf dan program melanggar Panduan Hal. 43 butir 9 (kesesuaian algoritma program dan laporan) bila tidak disamakan.
13. **Pengukuran waktu operasional:** satu ukuran waktu, yaitu dari pemicu aktif (manual atau otomatis) sampai proses selesai, untuk Backup dan Unduh, dengan 20 siklus per sampel (Subbab 3.4.C). Keputusan peneliti (25 Desember 2026): versi awal dijalankan pada tumpukan `network-backup-old` (port 8083); waktu Unduh diukur pada sisi klien dengan `curl` (opsi `-w` `time_total`) pada sesi administrator yang sudah masuk; penggunaan CPU dan sumber daya lain tidak dicatat karena BAB I dan BAB II tidak memuatnya; konfigurasi yang tidak berubah menghasilkan `SUCCESS_NO_CHANGE` dan memakai kembali objek yang sama (`content_sha256` dan `s3_key` yang sama pada `backup_execution_service.py`). Pada versi awal, dua objek dengan `content_sha256` yang sama tersimpan sebagai dua objek terpisah (basis data `network_backup_old`, 25 Desember 2026), sehingga konfigurasi sampel harus berbeda pada setiap siklus agar kedua versi melakukan unggah yang sama. Masih terbuka `[KONFIRMASI]`: (1) tumpukan yang menjalankan versi terbaru pada pembandingan waktu, yaitu `network-backup` (8081) atau `network-backup-testing` (8084; usulan, setelah kodenya disamakan dengan kode final); (2) cara membuat konfigurasi berbeda pada setiap siklus Backup (usulan pada Subbab 3.4.C).
14. **Kesesuaian dengan BAB IV dan BAB V:** kerangka BAB IV ada pada Bagian 5.6, flowchart enkripsi dan dekripsi pada Bagian 5.7, kerangka BAB V pada Bagian 6, dan keputusan atas dua belas butir ketidaksesuaian BAB I–III beserta butir yang masih menunggu pada Bagian 7.
15. **Urutan prioritas sumber bagi penyusun BAB III sampai BAB V:** bila isi sumber berbeda, urutan yang dipakai adalah (1) keputusan peneliti pada Bagian 7 brief ini beserta teks pengganti pada Bagian 7.3; (2) kode program yang berjalan dan basis datanya (Panduan Hal. 43 butir 9 menuntut algoritma pada program sama dengan langkah pada laporan); (3) Panduan Topik TI; (4) `TA-Master.md` untuk BAB III. Untuk BAB I dan BAB II, `TA-Master.md` tetap menjadi acuan. Selama peneliti belum menerapkan Bagian 7.3 pada Google Docs, draf BAB III pada `TA-Master.md` masih memuat isi yang usang dan tidak boleh disalin tanpa pemeriksaan: `K_file = SHA-256(K_master ∥ Salt)`, 100 siklus (bukan 20), "lima skenario" tanpa `UJI-06`, baris penggunaan CPU dan waktu modul pada Tabel 3.7, label "Access Switch", Tabel 3.3 dengan lima penelitian di luar Tabel 2.1, kalimat Subbab 1.6 butir 4, serta Gambar 3.4 dan 3.5 dengan rumus lama. Draf juga menyebut delapan tahap alur, sedangkan Flowchart 1a dan 1b pada brief ini diringkas menjadi lima tahap (Bagian 7.2, menunggu tinjauan peneliti).
16. **Pemetaan label brief dan nomor pada `TA-Master.md`:** brief memakai label kerja (`Tabel 3.1b`, `Tabel 3.4a` sampai `Tabel 3.4d`, `Flowchart 1a`, `1b`, `2`, `3`) yang berbeda dari nomor pada draf. Naskah final dinomori ulang berurutan dan seluruh rujukan silangnya diperiksa.

| Label pada brief | Nomor pada draf `TA-Master.md` | Keterangan |
| :--- | :--- | :--- |
| Tabel 3.1 | Tabel 3.1 | Detail perangkat dan file konfigurasi |
| Tabel 3.1b | tidak ada pada draf | Tabel hasil ukuran dan hash per perangkat; isinya hasil, sehingga berada pada BAB IV (Bagian 5.2) |
| Format paket S3 | Tabel 3.5 | Susunan paket biner pada Ceph RGW |
| Tabel 3.4a | Tabel 3.6 | Skenario dan kriteria pengujian (`UJI-01` sampai `UJI-06`) |
| Tabel 3.4b | Tabel 3.7 | Rencana pencatatan kinerja (ukuran dan waktu operasional) |
| Tabel 3.4c | Tabel 3.8 | Format rekap pengamatan internet 14 hari |
| Tabel 3.4d | Tabel 3.9 | Format pemeriksaan objek hari ke-0 dan ke-14 |
| Spesifikasi basis data | Tabel 3.10 dan Tabel 3.11 | Subbab 3.5.2 pada draf |
| Menu | Tabel 3.12 | Subbab 3.6 |
| Flowchart 1a dan 1b | Gambar 3.3 | Satu gambar pada draf; di brief dipecah menjadi dua |
| Flowchart 2 dan 3 | Gambar 3.4 dan Gambar 3.5 | Dipindahkan ke BAB IV (Bagian 5.7; D6 dan D12) |
| LRS | Gambar 3.6 | Class Diagram belum ada pada draf (Bagian 7.3 baris 20) |
| Hierarki menu dan tujuh wireframe | Gambar 3.7 sampai Gambar 3.14 | Subbab 3.6 dan 3.7 |

Penomoran tabel pada draf memiliki celah: setelah Tabel 3.3 berikutnya Tabel 3.5, tanpa Tabel 3.4 (Bagian 7.3 baris 19).

---

## 5. Bahan yang Dipindahkan ke BAB IV (Panduan Hal. 40–41)

Panduan menyatakan bahwa **penelitian yang belum dilaksanakan ditulis sebagai rancangan di BAB III, sedangkan hasil aktual disajikan di BAB IV** (A5). BAB IV memuat tujuh unsur: (1) lingkungan percobaan dalam *Deployment Diagram*, (2) implementasi metode secara detail dengan ilustrasi masukan atau contoh, (3) flowchart tahapan dan tampilan layar, (4) algoritma, (5) pengujian beserta temuan, (6) analisis hasil, dan (7) tampilan layar aplikasi. Bagian ini mencatat bahan yang semula berada pada brief BAB III dan dipindahkan ke BAB IV agar tidak hilang.

### 5.1 Daftar Pemindahan

| Bahan | Semula pada brief | Alasan | Unsur BAB IV |
| :--- | :--- | :--- | :---: |
| Kolom *Hasil Aktual* dan *Status* | Tabel 3.4a (`UJI-01` s.d. `UJI-06`) | Hasil pengujian | (5) |
| Tabel ukuran dan hash per perangkat | Tabel 3.1b | Hasil pengukuran; tumpang tindih dengan Tabel 3.4b | (5) |
| Tabel isian ukuran dan waktu operasional | Tabel 3.4b | Tabel hasil | (5), (6) |
| Tabel isian rekap log 14 hari | Tabel 3.4c | Tabel hasil | (5), (6) |
| Tabel isian verifikasi objek hari ke-0 dan ke-14 | Tabel 3.4d | Tabel hasil | (5), (6) |
| Aturan penyajian bukti | Subbab 3.4.B.4 | Pedoman penulisan BAB IV | (5) |
| Pemetaan port Nginx dan container | Subbab 3.3.A butir 4 | Spesifikasi lingkungan percobaan | (1) |
| Jalur arsip historis dan skrip uji terisolasi | Subbab 3.3.B.2 butir 2 dan 3 | Rincian implementasi | (2) |
| Daftar berkas unit test | Matriks Tahap 3 | Rincian implementasi | (2) |
| Flowchart enkripsi dan dekripsi (Flowchart 2 dan 3, semula 2a–2b dan 3a–3b) | Subbab 3.3.B.2 | Flowchart tahapan metode dan algoritma adalah rincian implementasi (Panduan Hal. 40–41) | (3), (4) |

**Tetap di BAB III (bagian yang diperiksa ulang dan dinilai sebagai rancangan):**

* **Flowchart 1a dan 1b serta tabel rancangan urutan enkripsi dan dekripsi (Subbab 3.3.B.2):** alur sistem dan urutan langkah tingkat rancangan, yang diwajibkan oleh indikator Security butir b. Flowchart rinci enkripsi dan dekripsi (Flowchart 2 dan 3) dipindahkan ke Bagian 5.7 (keputusan D6, Bagian 7).
* **Tabel 3.4a–3.4d (format rencana):** termasuk Rancangan Pengujian (Panduan Hal. 40 butir 4); tabel terisinya berada di Bagian 5.2.
* **Wireframe Subbab 3.7:** merupakan rancangan layar; tangkapan layar aplikasi berada di BAB IV (unsur 7).

### 5.2 Kerangka Tabel Hasil untuk BAB IV

**Hasil pengujian terkontrol dan pengamatan (`UJI-01` s.d. `UJI-06`)**

| ID Uji | Hasil Aktual | Status | Nomor Bukti |
| :---: | :--- | :---: | :---: |
| UJI-01 | `...` | `...` | `...` |
| UJI-02 | `...` | `...` | `...` |
| UJI-03 | `...` | `...` | `...` |
| UJI-04 | `...` | `...` | `...` |
| UJI-05 | `...` | `...` | `...` |
| UJI-06 | `...` | `...` | `...` |

**Profil sampel uji (melengkapi Tabel 3.1)**

| No | Jenis Perangkat | Jumlah Sampel | Hostname Sampel |
| :---: | :--- | :---: | :--- |
| 1 | **Firewall** | `...` | `...` |
| 2 | **DMZ Switch** | `...` | `...` |
| 3 | **Router** | `...` | `...` |
| 4 | **Core Switch** | `...` | `...` |
| 5 | **Distribution Switch** | `...` | `...` |
| 6 | **Access Point (`AP`)** | `...` | `...` |

**Ukuran file (hasil Tabel 3.4b, bagian 1)**

| Sampel Perangkat Uji | Ukuran Asli (`raw_bytes`) | Ukuran `zlib` (Byte) | Ukuran Terenkripsi (+44B) | Perubahan Ukuran (%) |
| :--- | :---: | :---: | :---: | :---: |
| Sampel Uji 1 (`...`) | `...` | `...` | `...` | `... %` |
| Sampel Uji 2 (`...`) | `...` | `...` | `...` | `... %` |

**Waktu operasional versi awal dan versi penguatan (rata-rata 20 siklus; hasil Tabel 3.4b, bagian 2)**

| Sampel Perangkat Uji | Backup versi awal (ms) | Backup versi penguatan (ms) | Unduh versi awal (ms) | Unduh versi penguatan (ms) | Perubahan Backup / Unduh (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Sampel Uji 1 (`...`) | `...` | `...` | `...` | `...` | `... % / ... %` |
| Sampel Uji 2 (`...`) | `...` | `...` | `...` | `...` | `... % / ... %` |

**Langkah penanganan kegagalan (hasil `UJI-03`, `UJI-04`, dan `UJI-06`; BAB I Manfaat #2)**

*(Kolom gejala dan kode diisi dari kode program dan hasil uji; kolom penyebab dan tindakan diisi setelah pengujian dan diperiksa terhadap hasilnya.)*

| Gejala | Kode galat dan kejadian audit | Penyebab yang mungkin | Tindakan tim TI |
| :--- | :--- | :--- | :--- |
| Unduhan ditolak karena pemeriksaan tag gagal (`UJI-03`, `UJI-04`) | HTTP `500` `INTEGRITY_VERIFICATION_FAILED`; `CRYPTO_HMAC_INTEGRITY_TAMPER` (`CRITICAL`) | `...` | `...` |
| Unduhan ditolak karena SHA-256 hasil pemulihan tidak cocok (`UJI-06`) | HTTP `500` `OBJECT_CHECKSUM_MISMATCH`; hanya log aplikasi | `...` | `...` |
| Kata sandi repositori salah saat *Unlock* (`UJI-04`, opsional) | HTTP `400` `INVALID_REPO_PASSWORD` | `...` | `...` |

**Rekap pengamatan log internet publik 14 hari (hasil Tabel 3.4c)**

| Kelompok | Jumlah Kejadian | Jumlah IP Unik | Respons Sistem Aktual | Nomor Lampiran Log |
| :--- | :---: | :---: | :--- | :---: |
| Uji mandiri | `...` | `...` | `...` | `...` |
| Aktivitas eksternal | `...` | `...` | `...` | `...` |
| Serangan teridentifikasi (a) | `...` | `...` | `...` | `...` |
| Serangan teridentifikasi (b) | `...` | `...` | `...` | `...` |
| Serangan teridentifikasi (c) | `...` | `...` | `...` | `...` |
| Serangan teridentifikasi (d) | `...` | `...` | `...` | `...` |
| **Total (14 hari / 336 jam)** | `...` | `...` | `...` | `...` |

**Verifikasi integritas objek hari ke-14 (hasil Tabel 3.4d)**

| Objek *(s3_key / Snapshot)* | `object_sha256` hari ke-0 | Hasil hari ke-14 | Cocok/Tidak |
| :--- | :--- | :--- | :---: |
| Objek Produksi Sampel 1 (`...`) | `...` | `...` | `...` |
| Objek Produksi Sampel 2 (`...`) | `...` | `...` | `...` |

### 5.3 Lingkungan Percobaan dan Rincian Implementasi (Bahan *Deployment Diagram* dan Implementasi Metode)

**a. Spesifikasi lingkungan percobaan (unsur 1)**

*(Nilai dibaca langsung dari server `ceph03` dan direktori `/opt/network-backup` pada 24 dan 25 Desember 2026. Spesifikasi yang dicatat hanya milik `ceph03`, sesuai keputusan peneliti. Nilai versi dibaca ulang pada hari pengujian karena dapat berubah bila kontainer dibuat ulang.)*

**Server `ceph03`: perangkat keras dan sistem operasi**

| Komponen | Nilai | Sumber |
| :--- | :--- | :--- |
| CPU | Intel Core i7-10700, 2,90 GHz, 16 CPU logis | `lscpu` |
| RAM | 46 GiB | `free` |
| Disk | `/` 867 GB | `df` |
| Sistem operasi | Ubuntu 24.04.4 LTS, kernel 6.8.0-155-generic | `/etc/os-release`, `uname` |
| Zona waktu dan jam | Asia/Jakarta (WIB, +07:00); sinkronisasi NTP aktif | `timedatectl` |
| Docker | Docker 29.3.0; Docker Compose v5.1.0 | `docker --version`, `docker compose version` |

**Ceph (klaster tiga node)**

| Komponen | Nilai | Sumber |
| :--- | :--- | :--- |
| Versi Ceph | 19.2.3 (squid); seluruh 11 *daemon* pada versi yang sama | `ceph versions` |
| Node | `ceph01` (10.11.50.51), `ceph02` (10.11.50.52), `ceph03` (10.11.50.53); masing-masing berlabel `mon`, `mgr`, `mds`, `osd`, `rgw` | `ceph orch host ls` |
| Layanan pada `ceph03` | `mon`, `mgr`, `mds`, `osd.2`, `rgw` (disertai `haproxy` dan `keepalived` untuk RGW), `nfs`, serta layanan pemantauan (`prometheus`, `alertmanager`, `node-exporter`, `ceph-exporter`) | `docker ps` |
| Pool data bucket | `default.rgw.buckets.data`: *replicated*, `size` 3, `min_size` 2, 64 PG | `ceph osd pool ls detail` |

**Kondisi klaster pada 25 Desember 2026 (sekitar pukul 10.20 WIB):** `ceph -s` melaporkan `HEALTH_OK`. Ketiga `mon` berada dalam kuorum (`ceph02`, `ceph01`, `ceph03`), tiga dari tiga `osd` aktif (`up`) dan terpakai (`in`), tiga `rgw` aktif, serta 510 dari 513 PG berstatus `active+clean` (tiga lainnya `active+clean+scrubbing+deep`). Pembacaan sebelumnya pada hari yang sama menunjukkan `HEALTH_WARN` (`mon` `ceph03` di luar kuorum dan dua dari tiga `osd` aktif); kondisi itu sudah pulih. Kondisi klaster dibaca ulang pada hari pengujian dan selama pengamatan 14 hari, karena BAB IV perlu menyatakan kondisi klaster saat data dikumpulkan.

**Aplikasi NetBackup (`/opt/network-backup`)**

| Komponen | Nilai | Sumber |
| :--- | :--- | :--- |
| Versi aplikasi (API) | 0.2.0 | `backend/app/main.py` |
| Basis kode | Commit `812bffe` (22 Desember 2026) beserta perubahan yang belum di-commit; commit atau tag final dicatat saat pengujian | `git log`, `git status` |
| Migrasi basis data | Revisi terakhir `016_repo_setting_archives` | `migrations/versions` |
| Antarmuka web | Dasbor statis HTML, CSS, dan JavaScript tanpa proses *build* Node; disajikan Nginx | `frontend/README.md` |
| Kontainer aplikasi (`api`, `worker`, `beat`) | Citra dasar `python:3.12-slim`; Python 3.12.15 | `backend/Dockerfile`; kontainer `api` |
| Pustaka utama | FastAPI 0.143.0, Celery 5.6.3, SQLAlchemy 2.1.4, boto3 1.43.111, `cryptography` 50.0.2 | Impor modul dan `pip list` pada kontainer `api` (dibaca ulang 25 Desember 2026) |
| Basis data, antrean, dan proxy | PostgreSQL 16 (`postgres:16-alpine`), Redis 7 (`redis:7-alpine`), Nginx 1.27 (`nginx:1.27-alpine`) | `docker-compose.yml` |
| Jaringan dan kontainer | Jaringan `backup_net` (*bridge*); kontainer `api`, `worker`, `beat`, `nginx`, `postgres`, `redis` | `docker-compose.yml`, `docker compose ps` |
| Port dan jalur aplikasi | *Reverse proxy* HAProxy (port 443, TLS; konfigurasi dibaca pada `ceph03`) → Nginx `10.11.50.53:8081` (dipetakan dari `listen 80` pada kontainer; `.env.example` memakai `8080`) → FastAPI `:8000`; port 80 pada HAProxy diteruskan ke layanan *certbot*, tidak ke aplikasi; Ceph RGW TLS `7443` (internal) | `/etc/haproxy/haproxy.cfg`, `docker-compose.yml` |
| Lingkungan pengujian | Versi program saat uji dan klien yang dipakai | `[ISI saat pengujian]` |

`cryptography` kini dicantumkan langsung pada `backend/requirements.txt` dengan batas `>=50.0,<51` (Bagian 7, butir D9). Perubahan berlaku pada pembangunan citra berikutnya; citra yang berjalan sudah memuat versi 50.0.2.

**Kondisi kontainer dan tumpukan Compose pada 25 Desember 2026:** `docker exec` berfungsi dan kontainer `api`, `postgres`, dan `redis` pada tumpukan `network-backup` berstatus `healthy` (sebelumnya `docker exec` gagal karena `dial unix:///run/containerd/containerd.sock: timeout`; kondisi itu sudah pulih). Tiga tumpukan Compose berjalan pada host yang sama dan masing-masing memiliki PostgreSQL, Redis, dan jaringan sendiri. Peran ketiganya ditetapkan peneliti sebagai berikut.

| Tumpukan | Port | Basis data dan repositori S3 | Kode `backend/app` | Peran pada penelitian | Kondisi |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `network-backup` | 8081 | `network_backup`; repositori `network-backup` (62 snapshot) | Kode final: commit `812bffe` beserta perubahan yang belum di-commit | Versi terbaru dalam produksi; pengamatan 14 hari (`UJI-05`) | Berjalan; `api`, `postgres`, `redis` `healthy` |
| `network-backup-old` | 8083 | `network_backup_old`; repositori `Network-Backup-Old`, bucket `network-backup-old` (2 snapshot) | Commit `a569b16` ("old network-backup"); mengunggah konfigurasi tanpa kompresi dan tanpa enkripsi | Versi awal pembanding waktu dan ukuran | Berjalan |
| `network-backup-testing` | 8084 | `network_backup_testing`; repositori uji (`gcm-test`) | Commit `4014af3` beserta perubahan lokal; berbeda dari kode final pada 18 berkas | Pengujian yang memanipulasi data (`UJI-01` s.d. `UJI-04`, `UJI-06`), agar data produksi tidak dipakai | `api`, `worker`, `beat`, `redis` berjalan; kontainer `postgres` berstatus `Exited (128)` |

**Prasyarat sebelum pengujian pada tumpukan `network-backup-testing`:** (1) kontainer `postgres` dijalankan kembali; (2) `backend/app` pada tumpukan itu disamakan dengan kode final, karena `payload_crypto.py` di sana masih menurunkan `K_file` dengan `SHA-256(K_master ‖ Salt)[0..15]`; (3) objek yang dibuat dengan kode lama tidak dapat didekripsi oleh kode final (Bagian 4 butir 8), sehingga seluruh sampel uji dibuat ulang setelah kode disamakan.

**Draf *Deployment Diagram* (kerangka untuk digambar ulang dengan notasi *node* UML pada naskah final)**

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 40, "rankSpacing": 40}}}%%
flowchart TB
    KL["Peramban<br/>admin dan viewer"]
    RP["Reverse Proxy (HAProxy)<br/>ceph01 · ceph02 · ceph03"]
    NG["ceph03 · nginx 1.27"]
    APP["ceph03 · api, worker, beat<br/>FastAPI · Celery · Python 3.12"]
    DB["ceph03 · postgres 16, redis 7"]
    RGW["Ceph RGW (S3) · Ceph 19.2.3<br/>ceph01 · ceph02 · ceph03"]
    DEV["Perangkat jaringan<br/>6 jenis"]
    KL -->|"HTTPS"| RP
    RP --> NG
    NG --> APP
    APP --> DB
    APP -->|"S3 TLS"| RGW
    APP -->|"SSH 22"| DEV
    classDef step fill:#f1f3f5,stroke:#868e96,color:#212529
    classDef lib fill:#d0ebff,stroke:#1c7ed6,color:#0b3d66
    classDef term fill:#d3f9d8,stroke:#2b8a3e,color:#14532d
    class KL,RP,DEV step
    class NG,APP,DB lib
    class RGW term
```

Diagram ini hanya menunjukkan komponen perangkat lunak dan jalur komunikasinya. Topologi jaringan dan letak pengamanan pada Subbab 3.3.A tidak diulang pada BAB IV. HAProxy dijalankan pada `ceph01`, `ceph02`, dan `ceph03` (keterangan peneliti); konfigurasi pada `ceph03` meneruskan permintaan ke Nginx `10.11.50.53:8081` (`/etc/haproxy/haproxy.cfg`).

**b. Rincian implementasi yang dipindahkan (unsur 2 dan 4):**

* **Jalur arsip historis saat unduh:** `get_config_object` pertama kali mencoba dekripsi memakai kunci turunan `master_password` di luar S3. Hanya bila percobaan itu gagal dan objek berasal dari arsip pra-pembaruan, sistem memeriksa `repo_manifest.enc` lama untuk membaca *fallback* `dek`, lalu bila tetap bukan objek terenkripsi memeriksa apakah objek merupakan *plaintext* lama (`_is_positively_identified_legacy`). Jalur ini tidak termasuk pengujian inti.
* **Jalur pengujian terisolasi:** `benchmark_crypto_test.py` memanggil `encrypt_payload_aes128` dan `decrypt_payload_aes128` langsung di memori tanpa `S3Service`, dengan bahan kunci dari `BACKUP_MASTER_KEY` pada `.env`. Skrip dipakai pada `UJI-03` dan `UJI-04`.
* **Berkas unit test:** `test_crypto_standalone.py`, `test_storage_repository.py`, `test_review_hardening_items.py`, dan `test_security.py`.
* **Ilustrasi dengan contoh:** satu sampel konfigurasi uji (`gcm-test`, bukan data atau kunci produksi) ditampilkan per tahap: `raw_bytes` → `P_comp` → `Salt`, `IV`, dan `K_file` (heksadesimal) → `Ciphertext` → `Tag GCM` → paket S3, disertai kode sumber `payload_crypto.py` yang sesuai dengan Flowchart 2 dan 3 (Bagian 5.7).

### 5.4 Pedoman Penyajian Bukti Pengujian pada BAB IV

* **Standar Penyajian Bukti Pengujian Terkontrol di BAB IV (Agar Terverifikasi & Tidak Terkesan Rekaan):**
  1. **Satu pasangan utuh per skenario:** Setiap hasil pada `UJI-01` s.d. `UJI-04`, `UJI-06`, dan `Tabel 3.4b` disajikan sebagai pasangan **tabel ringkas + screenshot bukti nyata + paragraf penjelasan fungsi** (`Hal. 36 Poin 4 & 5`).
  2. **Jejak identitas yang konsisten antar-bukti:** Setiap screenshot pada 1 skenario harus memperlihatkan keterkaitan nyata yang sama, yaitu **hostname sampel uji (`gcm-test`), nilai 64 hex `object_sha256` atau `s3_key` / `display_filename`, serta timestamp WIB** yang berurutan antara `Backup History & Logs`, isi objek di Ceph S3, `Audit & Security Logs` (`LOG-xxxxxx`), dan `sha256sum` berkas hasil unduhan.
  3. **Menampilkan perintah pada screenshot terminal:** Untuk screenshot pengujian CLI dan [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L166-L201), tangkapan layar wajib menyertakan **baris perintah yang diketik**, nama sampel, dan seluruh tabel hasil agar jelas berasal dari eksekusi nyata. *(Catatan konsistensi saat menyalin ke BAB IV: teks keluaran baris 187 skrip tersebut bertuliskan `"Ubah 1 Byte acak di indeks 35"` sedangkan kode baris 134 menjalankan `tampered_bytes[35] ^= 0xFF`. Nilai `avg_enc_time` dan `avg_dec_time` pada skrip tidak dipakai karena waktu yang dilaporkan hanya waktu operasional.)*

### 5.5 Tampilan Layar Aplikasi (Unsur 7)

Tujuh wireframe pada Subbab 3.7 diwujudkan sebagai tangkapan layar aplikasi pada BAB IV, masing-masing disertai penjelasan fungsi komponen (Panduan Hal. 36 butir 4 dan 5). Layar `Encryption & Compression Visualizer`, `Backup Worker Management`, dan `Manage account` berada di luar ruang lingkup pengamanan objek S3.

### 5.6 Kerangka BAB IV yang Diusulkan dan Pemetaannya ke BAB III

BAB IV mengikuti ketujuh unsur Panduan Hal. 40–41 dan menjawab kedua rumusan masalah BAB I. Penomoran subbab pada tabel berikut merupakan usulan.

| Subbab (usulan) | Isi | Rancangan sumber di BAB III | Menjawab | Unsur |
| :--- | :--- | :--- | :--- | :---: |
| 4.1 Lingkungan Percobaan | *Deployment Diagram* serta spesifikasi *hardware* dan *software* (Bagian 5.3) | Topologi Subbab 3.3.A; Tabel 3.1 | Rumusan #1 | 1 |
| 4.2 Implementasi Metode | Penerapan setiap tahap pada Matriks 3.3.C, disertai contoh masukan dan keluaran satu sampel `gcm-test` | Matriks 3.3.C; Flowchart 1a dan 1b; tabel rancangan urutan Subbab 3.3.B.2 | Rumusan #1 | 2 |
| 4.3 Flowchart | Flowchart 2 (enkripsi) dan Flowchart 3 (dekripsi) pada Bagian 5.7, alur layar (menu Subbab 3.6), dan alur pelaksanaan pengujian; Flowchart 1a dan 1b dirujuk dari BAB III | Tabel rancangan urutan Subbab 3.3.B.2; Subbab 3.4.B; Subbab 3.6 | Rumusan #1 | 3 |
| 4.4 Algoritma | *Pseudocode* dan cuplikan kode `encrypt_payload_aes128`, `decrypt_payload_aes128`, dan `derive_file_key`; langkah dua gerbang pada alur Unduh; algoritma form `Unlock` dan `Download` | Subbab 3.3.B.2 dan 3.3.B.3 | Rumusan #1 | 4 |
| 4.5 Pengujian Terkontrol | Hasil `UJI-01` s.d. `UJI-04` dan `UJI-06` | Tabel 3.4a | Rumusan #2 (a–c) | 5 |
| 4.6 Pengukuran Kinerja | Ukuran file dan waktu operasional (20 siklus per sampel) | Tabel 3.4b | Rumusan #2 (d) | 5 |
| 4.7 Pengamatan 14 Hari | Rekap log, indikasi serangan, dan verifikasi objek hari ke-0 serta hari ke-14 | Tabel 3.4c dan 3.4d | Rumusan #2 (d) | 5 |
| 4.8 Analisis Hasil dan Langkah Penanganan | Jawaban Rumusan #1 dan #2 per butir Tujuan #2 (a–d); pembandingan dengan versi awal dan dengan penelitian pada Tabel 2.1; tabel langkah penanganan kegagalan (BAB I Manfaat #2, templat pada Bagian 5.2) | Subbab 3.2; Matriks 3.3.C Tahap 7 | Rumusan #1 dan #2 | 6 |
| 4.9 Tampilan Layar | Tangkapan layar sesuai wireframe Subbab 3.7 | Subbab 3.7 | Rumusan #1 | 7 |

Ketentuan yang berlaku untuk seluruh BAB IV:

* Pengujian diselaraskan dengan rencana pengujian pada BAB III (Panduan Hal. 40 butir 5); hasil yang berbeda dari rencana dilaporkan apa adanya beserta penjelasannya.
* Setiap temuan disertai analisis, bukan hanya angka (Panduan Hal. 41 butir 6).
* Setiap diagram dan tangkapan layar disertai paragraf penjelasan agar halamannya dihitung (Panduan Hal. 36 butir 4 dan 5).
* Implementasi harus sesuai dengan langkah metode pada BAB III dan dengan kode program (Panduan Hal. 43 butir 9).
* Simbol flowchart yang dipakai dicantumkan pada Daftar Simbol di bagian awal laporan (Panduan Hal. 38 butir i).

### 5.7 Flowchart 2 dan Flowchart 3: Enkripsi dan Dekripsi (Bahan Subbab 4.3 dan 4.4)

Panduan (Hal. 40–41) menempatkan flowchart tahapan metode (unsur 3) dan algoritma (unsur 4) pada BAB IV, sedangkan BAB III memuat rancangan langkah (tabel pada Subbab 3.3.B.2). Karena itu detail enkripsi dan dekripsi ditulis pada BAB IV, dalam bentuk satu diagram untuk setiap proses: Flowchart 2 untuk enkripsi dan Flowchart 3 untuk dekripsi. Kedua diagram hanya memuat proses AES-128-GCM beserta masukan dan keluarannya. Pemeriksaan bahan kunci, kompresi, pencatatan log, Gerbang 2, dan kejadian audit tidak digambar di sini; hal-hal itu ada pada Flowchart 1a dan 1b, pada tabel rancangan, dan pada algoritma di Subbab 4.4.

*Batas implementasi:* gambar menampilkan model cara kerja standar AES-GCM menurut NIST SP 800-38D (Dworkin, 2007) dan McGrew & Viega (2004). Kode aplikasi memanggil `AESGCM(K_file).encrypt(IV, P_comp, None)` dan `AESGCM(K_file).decrypt(IV, Ciphertext + Tag, None)` dari pustaka `cryptography`; blok `Counter`, `E_K`, `XOR`, dan GHASH dikerjakan pustaka dan tidak dikodekan oleh aplikasi. Gambar bukan klaim tentang urutan eksekusi baris demi baris di dalam pustaka.

**Flowchart 2 — Enkripsi AES-128-GCM**

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 40, "rankSpacing": 40}}}%%
flowchart TD
    Start(["Mulai: enkripsi"])
    InP["Masukan 1: P_comp<br/>(hasil zlib level 6)"]
    InK["Masukan 2: K_file (16 B)<br/>(PBKDF2 dari K_master dan Salt)"]
    InIV["Masukan 3: IV acak (12 B)<br/>(os.urandom)"]
    Start --> InP
    Start --> InK
    Start --> InIV

    InP --> LibCall
    InK --> LibCall
    InIV --> LibCall
    LibCall["1. AESGCM(K_file).encrypt(IV, P_comp, None)<br/>(AAD = None)"]

    LibCall --> C0["Counter 0 = IV || 0x00000001"]
    C0 --> EK0(["E_K: AES-128<br/>(10 putaran, K_file)"])

    C0 --> Incr1(["incr (+1)"]) --> C1["Counter 1"]
    C1 --> Incr2(["incr (+1)"]) --> C2["Counter 2"]
    C2 --> Incr3(["incr (+1)"]) --> C3["Counter 3"]
    C3 --> Incr4(["incr (+1)"]) --> C4["Counter 4"]
    C4 -. "jika data > 64 B:<br/>lanjut hingga Counter N" .-> NoteEnc["... blok P_5 .. P_N"]

    C1 --> EK1(["E_K"])
    C2 --> EK2(["E_K"])
    C3 --> EK3(["E_K"])
    C4 --> EK4(["E_K"])

    LibCall --> P1["Blok data P_1"] --> X1(("XOR"))
    EK1 --> X1 --> CT1["Ciphertext C_1"]
    LibCall --> P2["Blok data P_2"] --> X2(("XOR"))
    EK2 --> X2 --> CT2["Ciphertext C_2"]
    LibCall --> P3["Blok data P_3"] --> X3(("XOR"))
    EK3 --> X3 --> CT3["Ciphertext C_3"]
    LibCall --> P4["Blok data P_4"] --> X4(("XOR"))
    EK4 --> X4 --> CT4["Ciphertext C_4"]

    CT1 --> M1(["mult_H (GHASH)"])
    M1 --> XG2(("XOR"))
    CT2 --> XG2 --> M2(["mult_H"])
    M2 --> XG3(("XOR"))
    CT3 --> XG3 --> M3(["mult_H"])
    M3 --> XG4(("XOR"))
    CT4 --> XG4 --> M4(["mult_H"])

    M4 --> XGL(("XOR"))
    LEN["Blok panjang:<br/>0 || len(C)"] --> XGL --> ML(["mult_H"])

    EK0 --> XGT(("XOR"))
    ML --> XGT --> TAG["Tag GCM<br/>(16 B)"]

    CT4 --> Pack
    TAG --> Pack["2. Kemas paket S3 (+44 B):<br/>Salt (16 B) || IV (12 B) || Ciphertext C_1..C_N || Tag GCM (16 B)"]
    Pack --> Finish(["Selesai: paket diserahkan ke S3Service"])

    classDef step fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef lib fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#111
    classDef term fill:#dcfce7,stroke:#15803d,color:#111
    classDef out fill:#dcfce7,stroke:#15803d,stroke-width:2px,color:#111
    class InP,InK,InIV,Pack step
    class LibCall lib
    class Start,Finish term
    class TAG,CT1,CT2,CT3,CT4 out
```

*Legenda: abu-abu = masukan dan langkah aplikasi; biru = pemanggilan pustaka `AESGCM`; hijau = awal, akhir, dan keluaran. Empat blok data digambar sebagai contoh dan pola yang sama berlanjut hingga blok ke-N.*

* **Penjelasan Flowchart 2 (enkripsi):**
  1. **Masukan:** `P_comp` adalah hasil `zlib.compress(raw_bytes, level=6)`. `K_file` (16 byte) dibentuk dari `K_master` dan `Salt` dengan PBKDF2-HMAC-SHA256, 100.000 iterasi (Subbab 3.3.B.2 butir 4). `IV` (12 byte, 96 bit) dibangkitkan dengan `os.urandom(12)`, panjang yang direkomendasikan NIST SP 800-38D. `AAD = None`, sehingga tidak ada data autentikasi tambahan.
  2. **Pembentukan `Counter`:** karena `IV` tepat 12 byte, `Counter 0 = IV ‖ 0x00000001`. Blok berikutnya dinaikkan pada 32 bit paling kanan (`inc32`): `Counter 1 = IV ‖ 0x00000002`, `Counter 2`, dan seterusnya hingga `Counter N`. `Counter 0` hanya dipakai pada pembentukan tag; `Counter 1..N` mengacak blok data.
  3. **`E_K` dan XOR menghasilkan `Ciphertext`:** setiap `Counter i` dienkripsi oleh AES-128 (`E_K`, 10 putaran, kunci `K_file`), lalu di-XOR dengan blok data: `C_i = P_i XOR E_K(Counter i)`. Blok terakhir yang lebih pendek dari 16 byte memakai aliran kunci sepanjang sisa data, sehingga tidak ada *padding* dan panjang `Ciphertext` sama dengan panjang `P_comp`.
  4. **GHASH dan `Tag GCM`:** subkunci `H = E_K(0^128)`. Karena `AAD = None`, rantai GHASH dimulai dari `Y_0 = 0^128` dan berjalan `Y_i = (Y_(i-1) XOR C_i) · H` pada medan Galois GF(2^128). Blok terakhir adalah blok panjang `len(AAD) ‖ len(C)`, ditulis `0 ‖ len(C)` pada gambar. Hasil GHASH di-XOR dengan `E_K(Counter 0)` menjadi `Tag GCM` sepanjang 16 byte.
  5. **Kemas paket:** `Salt` (16 byte, nilai yang sama dengan masukan pembentuk `K_file`), `IV`, `Ciphertext C_1..C_N`, dan `Tag GCM` digabung menjadi `Salt (16 B) ‖ IV (12 B) ‖ Ciphertext ‖ Tag GCM (16 B)`. Tambahan ukuran tetap 44 byte di luar `P_comp`. Penempatan byte: `Salt` 0–15, `IV` 16–27, `Ciphertext` mulai byte 28, `Tag GCM` pada 16 byte terakhir. Paket diserahkan ke `S3Service` untuk diunggah ke Ceph RGW.

**Flowchart 3 — Dekripsi dan pemeriksaan tag AES-128-GCM**

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 380, "padding": 12, "nodeSpacing": 40, "rankSpacing": 40}}}%%
flowchart TD
    DStart(["Mulai: dekripsi"])
    DData["Masukan: paket objek dari Ceph RGW<br/>dan K_master (16 B)"]
    DChkLen{"Panjang paket >= 44 B?<br/>(16 B Salt + 12 B IV + 16 B Tag)"}
    DErrLen["Hentikan (fail-closed):<br/>DecryptionError"]
    DSplit["1. Potong paket:<br/>Salt [0..15] | IV [16..27] | Ciphertext + Tag [28..akhir]"]
    DKfile["2. Bentuk ulang K_file:<br/>PBKDF2-HMAC-SHA256(K_master, Salt, 100.000, 16 B)"]
    LibDec["3. AESGCM(K_file).decrypt(IV, Ciphertext + Tag, None)<br/>(model logis NIST SP 800-38D Algoritma 5)"]

    DStart --> DData --> DChkLen
    DChkLen -- "tidak" --> DErrLen
    DChkLen -- "ya" --> DSplit --> DKfile --> LibDec

    LibDec --> DC0["Counter 0 = IV || 0x00000001"]
    DC0 --> DEK0(["E_K (10 putaran, K_file)"])

    LibDec --> DC1_txt["Ciphertext C_1"] --> DM1(["mult_H (GHASH)"])
    LibDec --> DC2_txt["Ciphertext C_2"] --> DXG2(("XOR"))
    LibDec --> DC3_txt["Ciphertext C_3"] --> DXG3(("XOR"))
    LibDec --> DC4_txt["Ciphertext C_4"] --> DXG4(("XOR"))

    DM1 --> DXG2 --> DM2(["mult_H"])
    DM2 --> DXG3 --> DM3(["mult_H"])
    DM3 --> DXG4 --> DM4(["mult_H"])

    DM4 --> DXGL(("XOR"))
    DLEN["Blok panjang:<br/>0 || len(C)"] --> DXGL --> DML(["mult_H"])

    DEK0 --> DXGT(("XOR"))
    DML --> DXGT --> DTagP["Tag pembanding T'"]

    LibDec --> DInc1(["incr (+1) dari Counter 0"]) --> DC1["Counter 1"]
    DC1 --> DInc2(["incr (+1)"]) --> DC2["Counter 2"]
    DC2 --> DInc3(["incr (+1)"]) --> DC3["Counter 3"]
    DC3 --> DInc4(["incr (+1)"]) --> DC4["Counter 4"]
    DC4 -. "jika > 64 B:<br/>lanjut hingga Counter N" .-> DNoteMore["... blok C_5 .. C_N"]

    DC1 --> DEK1(["E_K"]) --> DX1(("XOR"))
    DC1_txt --> DX1 --> DP1["Kandidat blok P_1"]
    DC2 --> DEK2(["E_K"]) --> DX2(("XOR"))
    DC2_txt --> DX2 --> DP2["Kandidat blok P_2"]
    DC3 --> DEK3(["E_K"]) --> DX3(("XOR"))
    DC3_txt --> DX3 --> DP3["Kandidat blok P_3"]
    DC4 --> DEK4(["E_K"]) --> DX4(("XOR"))
    DC4_txt --> DX4 --> DP4["Kandidat blok P_4"]

    DTagP --> DGate{"Gerbang 1:<br/>T' = T (Tag tersimpan)?"}
    DSplit -. "Tag T [16 B terakhir]" .-> DGate
    DP1 --> DGate
    DP2 --> DGate
    DP3 --> DGate
    DP4 --> DGate

    DGate -- "tidak (InvalidTag)" --> DReject["4. Tolak (fail-closed):<br/>tidak ada data diteruskan<br/>IntegrityVerificationError"]
    DGate -- "ya" --> DOut["4. Kembalikan P_comp"]
    DOut --> DFinish(["Selesai: lanjut ke dekompresi zlib dan Gerbang 2<br/>(Flowchart 1b)"])

    classDef step fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef lib fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#111
    classDef gate fill:#fef9c3,stroke:#a16207,color:#111
    classDef bad fill:#fee2e2,stroke:#b91c1c,color:#111
    classDef term fill:#dcfce7,stroke:#15803d,color:#111
    class DData,DSplit,DKfile step
    class LibDec lib
    class DChkLen,DGate gate
    class DErrLen,DReject bad
    class DStart,DFinish,DOut term
```

*Legenda: abu-abu = langkah aplikasi; biru = pemanggilan pustaka `AESGCM`; kuning = gerbang keputusan; merah = penolakan; hijau = awal, akhir, atau keluaran. Gerbang 1 adalah pemeriksaan Tag GCM; Gerbang 2 (`object_sha256`) berlangsung setelah dekompresi pada Flowchart 1b.*

* **Penjelasan Flowchart 3 (dekripsi):**
  1. **Masukan dan pemeriksaan panjang:** fungsi menerima paket dari Ceph RGW dan `K_master`. Paket harus sekurang-kurangnya 44 byte (`16 B Salt + 12 B IV + 16 B Tag`); bila lebih pendek, fungsi berhenti dengan `DecryptionError`.
  2. **Potong paket:** `Salt = data[0..15]`, `IV = data[16..27]`, `Ciphertext ‖ Tag = data[28..akhir]`.
  3. **Bentuk ulang `K_file`:** `K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)`, rumus yang sama dengan enkripsi.
  4. **`AESGCM.decrypt` (model logis NIST SP 800-38D Algoritma 5):** `Counter 0` dibentuk ulang dari `IV`, dan `Counter 1..N` dinaikkan dengan `inc32`. Tag pembanding dihitung dari GHASH atas `C_1..C_N` dan blok panjang `0 ‖ len(C)`, lalu `T' = GHASH XOR E_K(Counter 0)`. Kandidat blok data dibuka dengan `P_i = C_i XOR E_K(Counter i)`. Program tidak bergantung pada urutan baris internal pustaka mengenai kapan `Counter` dihitung terhadap pemeriksaan `T' = T`.
  5. **Gerbang 1 (`T' = T`):** `T` adalah Tag tersimpan pada 16 byte terakhir paket. Bila berbeda, baik karena isi paket diubah maupun kunci salah, pustaka memunculkan `InvalidTag`, fungsi melempar `IntegrityVerificationError`, dan tidak ada data yang diteruskan ke dekompresi maupun ke pemanggil (*fail-closed*). Bila sama, pustaka mengembalikan `P_comp`. Dekompresi `zlib` dan pencocokan `object_sha256` (Gerbang 2) dilanjutkan pada alur Unduh (Flowchart 1b).

*Pencatatan log (`SEC_PAYLOAD_ENCRYPT_SUCCESS`, `SEC_PAYLOAD_INTEGRITY_FAILED`, `SEC_PAYLOAD_DECRYPT_SUCCESS`) tidak digambar; titiknya dijelaskan pada Subbab 3.4.A.2 dan kodenya ditampilkan pada Subbab 4.4. Pada naskah final, simbol flowchart yang dipakai dicantumkan pada Daftar Simbol (Panduan Hal. 38 butir i).*

---

## 6. Kerangka BAB V (Penutup) dan Pemetaan ke BAB I (Panduan Hal. 41)

Panduan menetapkan bahwa kesimpulan harus menjawab permasalahan pada BAB Pendahuluan dan bahwa saran bertujuan meningkatkan topik penelitian pada masa mendatang. Rumusan masalah BAB I berjumlah dua, dan Tujuan #2 memiliki empat butir (a–d), sehingga kesimpulan disusun mengikuti struktur tersebut.

### 6.1 Kesimpulan Menurut Rumusan Masalah

| Rumusan dan tujuan (BAB I) | Pernyataan yang harus dapat ditulis | Bukti pada BAB IV | Syarat bukti |
| :--- | :--- | :--- | :--- |
| Rumusan #1, Tujuan #1 | AES-128-GCM diterapkan pada NetBackup dari sebelum unggah ke Ceph RGW sampai pemulihan, dengan urutan kompresi, enkripsi, unggah, dekripsi, pemeriksaan tag, dekompresi, dan pemeriksaan SHA-256 | Subbab 4.2 dan 4.4; `UJI-01`, `UJI-02` | Kode sesuai langkah BAB III |
| Rumusan #2, Tujuan #2a | Isi objek yang tersimpan di Ceph RGW tidak terbaca | `UJI-01` | Cuplikan byte objek mentah |
| Rumusan #2, Tujuan #2b | File hasil pemulihan sama dengan file asli, dan hasil pemulihan yang SHA-256-nya tidak cocok ditolak | `UJI-02`, `UJI-06`; Tabel 3.4d | SHA-256 hasil unduhan sama dengan `object_sha256` (`UJI-02`); kode galat `OBJECT_CHECKSUM_MISMATCH` (`UJI-06`) |
| Rumusan #2, Tujuan #2c | Perubahan *ciphertext* dan kunci yang salah ditolak oleh pemeriksaan tag | `UJI-03`, `UJI-04` | Kode galat dan kejadian audit |
| Rumusan #2, Tujuan #2d | Perubahan ukuran dan waktu operasional, serta aktivitas akses dan indikasi serangan selama 14 hari | Tabel 3.4b, 3.4c | Angka dari hasil pengukuran (20 siklus per sampel) dan kondisi pengukurannya |

Kaidah penulisan kesimpulan:

1. Setiap kesimpulan menjawab satu rumusan masalah dan hanya memuat hal yang dibuktikan pada BAB IV; angka dan klaim baru tidak diperkenalkan pada BAB V.
2. Hasil pengamatan 14 hari dilaporkan sesuai bukti dan tidak ditulis sebagai bukti bahwa aplikasi aman (BAB I Batasan #14; Panduan A6). Bila tidak ada indikasi serangan yang teridentifikasi, hal itu dituliskan apa adanya.
3. Perlindungan dinyatakan bergantung pada kekuatan kata sandi repository dan tidak berlaku bila server NetBackup atau kunci dikuasai pihak lain (BAB I Batasan #7).
4. Kemampuan pemeriksaan SHA-256 menolak file yang tidak sesuai dibuktikan oleh `UJI-06` (Bagian 7, butir D4); bila `UJI-06` tidak dijalankan atau hasilnya berbeda dari rancangan, kesimpulan terbatas pada pemeriksaan yang lolos pada file sah.
5. Perbandingan dengan versi awal ditulis sebagai dampak keseluruhan alur (kompresi, enkripsi, dan pemeriksaan), bukan biaya enkripsi saja (BAB I Batasan #11).

### 6.2 Saran

Saran bersumber dari batasan penelitian dan temuan BAB IV. Daftar berikut berisi kandidat yang sudah dapat ditelusuri ke BAB I–III; sebuah kandidat dipakai sebagai saran hanya bila selaras dengan temuan BAB IV. Penggantian kata sandi atau kunci repositori, pengelolaan kunci dengan KMS atau HSM, korelasi log firewall, dan penanda versi KDF pada paket tidak dijadikan saran (keputusan peneliti, 25 Desember 2026).

| Sumber | Kandidat saran |
| :--- | :--- |
| BAB I Batasan #5 (*server-side encryption* pada Ceph tidak dibahas) | Mengaktifkan *server-side encryption* pada Ceph RGW sebagai lapisan tambahan di samping enkripsi sisi klien pada NetBackup, lalu menilai pengaruhnya terhadap kinerja dan pengelolaan kunci |
| BAB II Subbab 2.4.2 (AAD bersifat opsional; kode memakai `AAD = None`) | Mengikat metadata objek, misalnya `s3_key` dan perangkat, pada tag melalui AAD |
| BAB II Subbab 2.6 (Kelsey, 2002) | Mengkaji petunjuk yang muncul dari ukuran hasil kompresi dan menilai penambahan *padding* |
| Pencatatan Gerbang 2 (Bagian 7, butir D4) | Mencatat `OBJECT_CHECKSUM_MISMATCH` ke `system_audit_logs` dan menyelaraskan nama kejadian `CRYPTO_HMAC_INTEGRITY_TAMPER` dengan pemeriksaan tag GCM |
| Waktu PBKDF2 pada setiap enkripsi dan dekripsi | Mengkaji pengaruh 100.000 iterasi per file terhadap waktu operasional, bila hasil BAB IV menunjukkan pengaruh yang berarti |

---

## 7. Keputusan atas Ketidaksesuaian BAB I–III terhadap Tuntutan BAB IV–V

Pemeriksaan ini membandingkan BAB I, BAB II, draf BAB III (`TA-Master.md`), brief ini, dan kode dengan unsur BAB IV dan BAB V pada Panduan Hal. 40–41. Keputusan peneliti pada 25 Desember 2026 dicatat di bawah ini beserta tindakan dan statusnya.

| Butir | Keputusan peneliti | Tindakan | Status |
| :---: | :--- | :--- | :--- |
| D1 | Subbab 1.6 diubah | Teks pengganti ditulis pada Bagian 7.3 (baris 1) untuk diterapkan pada Google Docs | Teks siap; menunggu peneliti |
| D2 | Tabel 3.3 memakai sepuluh penelitian pada Tabel 2.1 (penelitian tidak ditambahkan ke BAB II) | Instruksi dan teks siap tempel pada Bagian 7.3 (baris 2 sampai 4 dan baris 7 untuk Daftar Pustaka) | Teks siap; menunggu peneliti |
| D3 | `K_file` mengikuti PBKDF2; perbaikan SVG dikerjakan peneliti secara terpisah | Teks Subbab 3.3.4 dan 3.3.5 pada Bagian 7.3 (baris 5 dan 6); lima dokumen di `docs/03-design` sudah diperbaiki; brief SVG singkat diberikan di luar dokumen ini | Dokumen selesai; Google Docs dan SVG menunggu peneliti |
| D4 | `UJI-06` ditambahkan | `UJI-06` pada Subbab 3.4, Matriks 3.3.C, Bagian 5.2 dan 6.1; teks Tabel 3.6 pada Bagian 7.3 (baris 8 sampai 10) | Selesai pada brief; Google Docs menunggu peneliti |
| D5 | Memakai usulan tabel langkah penanganan | Luaran pada Matriks Tahap 7, templat pada Bagian 5.2, Subbab 4.8 pada Bagian 5.6 | Selesai pada brief |
| D6 | Flowchart yang seharusnya berada di BAB IV dipindahkan | Flowchart 2 dan 3 dipindah ke Bagian 5.7; Flowchart 1a dan 1b tetap di BAB III | Selesai pada brief; Gambar 3.4 dan 3.5 pada Google Docs menunggu peneliti |
| D7 | Kata sandi dan kunci repositori tidak diganti; rotasi kata sandi repositori dinonaktifkan, rotasi kata sandi akun aplikasi tetap | Rute `rotate-password` dan aliasnya dihapus dari `api/storage.py` dan `api/router.py`; `API-CONTRACT-v1.0.md` dan `DOKUMENTASI-LENGKAP-SISTEM-NETBACKUP.md` diperbarui | Selesai pada kode; berlaku pada layanan setelah kontainer `api` dimulai ulang |
| D8 | Tanggal pengamatan diisi paling akhir | Jendela 14 hari dipilih dari log yang sudah dipantau | Peneliti menyatakan syarat pemilihan aman; tanggal diisi paling akhir |
| D9 | `cryptography` ditambahkan dan dicantumkan | `backend/requirements.txt` dan Bagian 5.3 | Selesai |
| D10 | Topik adalah Security, bukan Kriptografi | Bagian 4 butir 7 diperbarui | Kategori selesai; lima butir terbuka (lihat catatan D10) |
| D11 | Tidak diperlukan keputusan | Dihitung ulang pada naskah Word final | Terbuka sampai naskah final |
| D12 | Brief penjelasan diminta untuk ditinjau | Bagian 7.2 | Menunggu tinjauan peneliti |

**Catatan per butir**

* **D1.** Redaksi baru: "BAB IV HASIL DAN PEMBAHASAN menyajikan lingkungan percobaan, implementasi metode beserta flowchart dan algoritma, hasil pengujian file dan kinerja, hasil pengamatan akses melalui internet selama 14 hari, analisis hasil untuk menjawab rumusan masalah, serta tampilan layar aplikasi."
* **D2.** Sepuluh penelitian pada Tabel 3.3 sama dengan Tabel 2.1: Ruswandi dan Windarto, Kaaffah dkk., Hernandi dan Chandra, Firdaus dkk., Patria dan Andriati, Surya dkk., Dalimunthe dan Ikhwan, Prasetyo dkk., Zulfikar dan Akbar, serta Liandaru dkk. Lima penelitian yang semula hanya ada pada Tabel 3.3 (Mufida dkk., Legi dkk., Farizi, Ramadhani dkk., dan Rafi dkk.) dikeluarkan. Pemeriksaan pada ekspor 25 Desember 2026 menunjukkan kelimanya dikutip hanya pada Tabel 3.3 dan dua paragraf penutupnya (baris 310 sampai 321), tidak pada BAB I dan BAB II. Entri Daftar Pustaka-nya dihapus setelah baris 3 dan 4 pada Bagian 7.3 diterapkan (baris 7).
* **D3.** Lima dokumen yang diperbaiki: `cara-kerja-aes-128-gcm-netbackup.md`, `enkripsi-backup-s3.md`, `rumus-perhitungan-enkripsi-s3.md`, `komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md`, dan `ringkasan-cara-kerja-aes-128-gcm.md` (yang terakhir tidak memuat rumus `K_file`, sehingga tidak berubah). Nomor baris kode pada beberapa dokumen itu sudah lama tidak sesuai dengan kode; hanya baris yang memuat `K_file` yang diperbarui.
* **D4.** `UJI-06` tidak mengubah objek di Ceph RGW; yang diubah hanya nilai pembanding pada baris `config_objects` milik `gcm-test`, lalu dikembalikan. Penomoran `UJI-06` dipertahankan sesuai keputusan; `UJI-05` tetap pengamatan 14 hari pada repositori produksi.
* **D5.** Kolom penyebab dan tindakan pada templat baru diisi setelah `UJI-03`, `UJI-04`, dan `UJI-06` dijalankan, agar tindakan yang ditulis sesuai hasil.
* **D6.** Alasan penempatan: Panduan Hal. 40–41 menempatkan flowchart tahapan metode dan algoritma pada BAB IV. Flowchart 1a dan 1b tetap pada BAB III karena merupakan rancangan alur sistem yang menunjukkan letak pengamanan dan gerbang pemeriksaan; bila penguji menghendaki seluruh flowchart pada BAB IV, kedua gambar itu dapat dipindahkan tanpa mengubah isinya.
* **D7.** Batasan #8 BAB I tetap berlaku. Endpoint `POST /api/v1/storage/repositories/{repo_id}/rotate-password` beserta alias `POST /api/v1/repositories/{repo_id}/rotate-password` dinonaktifkan dengan menghapus pendaftaran rutenya (`api/storage.py`, `api/router.py`) dan skema permintaannya. Dokumen OpenAPI pada kode tidak lagi memuatnya dan 121 unit test lulus. Penggantian kata sandi akun aplikasi (`POST /api/v1/auth/change-password`) tidak diubah. Fungsi `StorageRepositoryService.rotate_repository_password` masih ada karena dipakai unit test, tetapi tidak dapat dipanggil dari API. Kontainer `api` pada tumpukan `network-backup` baru memakai kode ini setelah dimulai ulang (kode dipasang sebagai volume dan `uvicorn` berjalan tanpa `--reload`). Pemeriksaan 25 Desember 2026 menunjukkan kontainer yang berjalan masih melayani 47 rute, termasuk kedua rute `rotate-password`, sedangkan kode memuat 45 rute. `API-CONTRACT-v1.0.md` sudah sesuai dengan kode (ditambah `POST /api/v1/auth/heartbeat`). API tidak menjadi fokus penelitian ini.
* **D8.** Log telah dipantau selama tiga bulan, sehingga yang tersisa adalah memilih jendela 14 hari berturut-turut. Syarat pemilihan: (1) jendela berada pada periode ketika kode final (AES-128-GCM dengan PBKDF2) sudah berjalan, karena objek hari ke-0 dan hari ke-14 pada Tabel 3.4d harus dapat didekripsi oleh kode final (Bagian 4 butir 8); (2) log Nginx dan `system_audit_logs` tersedia untuk keempat belas tanggal (Subbab 3.4.D). Peneliti menyatakan kedua syarat itu aman (25 Desember 2026). Subbab 4.7 dan BAB V ditulis setelah jendela dipilih dan direkap.
* **D9.** `cryptography>=50.0,<51` ditambahkan pada `backend/requirements.txt`. Citra kontainer yang sedang berjalan sudah memakai 50.0.2 sehingga tidak perlu dibangun ulang agar versinya sesuai; perubahan berlaku pada pembangunan citra berikutnya.
* **D10.** Kategori topik ditetapkan Security, sehingga indikator Kriptografi tidak berlaku (Bagian 4 butir 7). Peran tumpukan sudah ditetapkan: produksi dan pengamatan 14 hari pada `network-backup` (8081), versi awal pada `network-backup-old` (8083), dan pengujian manipulasi data pada `network-backup-testing` (8084). Butir yang masih terbuka dan memengaruhi isi BAB IV: (a) penutupan port `1999` HAProxy dari internet (Bagian 4 butir 11); (b) tumpukan yang menjalankan versi terbaru pada pembandingan waktu dan cara membuat konfigurasi berbeda pada setiap siklus Backup (Bagian 4 butir 13); (c) menjalankan kembali kontainer `postgres` dan menyamakan kode tumpukan `network-backup-testing` dengan kode final (Bagian 5.3); (d) jenis dokumen yang dikutip untuk rujukan Liandaru dkk. dan kuota 10 jurnal menurut Panduan A5 (Bagian 4 butir 9); (e) Panduan A6 sendiri meminta kategori resmi (Security atau Kriptografi), kewajiban implementasi algoritma dari awal, dan bentuk bukti kode dikonfirmasi kepada pembimbing atau Prodi, sehingga keputusan Security perlu disampaikan kepada pembimbing.
* **D11.** Jumlah kata (termasuk tabel, tanpa gambar) pada `TA-Master.md`: BAB I ± 1.590, BAB II ± 2.566, dan draf BAB III ± 8.630 (hitungan awal; dihitung ulang pada naskah final). Panduan mensyaratkan BAB III + BAB IV lebih panjang daripada BAB I + BAB II + BAB V, dengan total BAB I–V minimal 40 halaman. Halaman yang hanya berisi gambar atau diagram tidak dihitung, sehingga perhitungan yang sah dilakukan pada format Word final.

### 7.1 Gambar 3.4 dan 3.5 (`enkripsi_flowchart_revisi.svg`)

Perbaikan berkas SVG dikerjakan peneliti secara terpisah. Brief singkatnya diberikan di luar dokumen ini.

### 7.2 Brief Pembagian Isi Subbab 3.3.3–3.3.6 antara BAB III dan BAB IV (D12, untuk ditinjau)

**Tujuan.** Menjaga BAB III sebagai rancangan dan BAB IV sebagai implementasi, sehingga isi yang sama tidak ditulis dua kali dan setiap kalimat berada pada bab yang menjawab pertanyaannya. Uji yang dipakai pada setiap kalimat: bila kalimat menerangkan **apa yang dirancang dan mengapa** (langkah, masukan, keluaran, parameter, alasan pemilihan), kalimat itu berada pada BAB III; bila kalimat menerangkan **bagaimana kode mewujudkannya** (nama fungsi, berkas, kejadian log, kode galat, nilai contoh, kode sumber, flowchart dan algoritma rinci), kalimat itu berada pada BAB IV.

**Kondisi draf saat ini** (jumlah kata menurut `TA-Master.md`): Subbab 3.3.3 ± 1.150 kata, 3.3.4 ± 610 kata, 3.3.5 ± 380 kata, dan 3.3.6 ± 340 kata, seluruhnya ± 2.480 kata dari draf BAB III ± 8.630 kata.

| Subbab draf | Isi rinci pada draf | Tetap di BAB III (rancangan) | Pindah ke BAB IV (implementasi) |
| :--- | :--- | :--- | :--- |
| 3.3.3 a. Alur backup (delapan tahap) | Nama layanan `backup_execution_service.py`; subtahap `CONNECTING`, `COLLECTING`, `NORMALIZING`, `VALIDATING`, `HASHING`, `UPLOADING`, `VERIFYING`; percobaan ulang `max_attempts`; kode kegagalan `S3_UPLOAD_FAILED`, `S3_VERIFICATION_FAILED`, `BACKUP_FAILED_*`; notifikasi Feishu | Lima tahap ringkas pada Flowchart 1a (ambil konfigurasi, hitung SHA-256, kompresi dan enkripsi, unggah, verifikasi dan simpan snapshot), masing-masing satu atau dua kalimat tentang tujuan, masukan, dan keluaran; draf menguraikan delapan tahap sehingga perlu diringkas; dua nilai SHA-256 dan fungsinya | Nama layanan, status internal, percobaan ulang, kode kegagalan, dan notifikasi (Subbab 4.2 dan 4.4) |
| 3.3.3 b. Alur restore (delapan tahap) | Endpoint `GET /snapshots/{id}/download`, berkas `api/snapshots.py`, `AESGCM.decrypt`, respons HTTP 500, nama kejadian `SEC_PAYLOAD_INTEGRITY_FAILED`, `CRYPTO_HMAC_INTEGRITY_TAMPER`, `OBJECT_CHECKSUM_MISMATCH`, notifikasi Feishu | Lima tahap ringkas (Flowchart 1b; penjelasannya menguraikan enam langkah), dua gerbang, dan sifat *fail-closed*; draf menguraikan delapan tahap sehingga perlu diringkas | Nama endpoint, berkas, kejadian log, respons HTTP, dan notifikasi (Subbab 4.2, 4.4, dan 4.5) |
| 3.3.4 Asal kunci dan struktur objek S3 | Asal `K_master` (`APP_SECRET`, `master_key_encrypted`, `repo_manifest.enc`), rumus `K_file`, struktur paket (Tabel 3.5), penyimpanan di luar bucket | Hierarki kunci `K_master` → `K_file`, parameter, alasan `Salt` dan `IV` disimpan bersama paket, dan Tabel 3.5 (format paket) | Nama kolom, berkas, dan variabel lingkungan secukupnya sebagai penghubung; jalur *fallback* arsip lama (sudah pada Bagian 5.3 butir b) |
| 3.3.5 Urutan enkripsi dan Gambar 3.4 | Pemeriksaan bahan kunci dengan `EncryptionError`, pemanggilan `AESGCM(K_file).encrypt(IV, P_comp, None)`, penjelasan subproses GCM (`Counter`, `E_K`, GHASH), kejadian `SEC_PAYLOAD_ENCRYPT_SUCCESS` | Enam langkah enkripsi pada tabel rancangan (Subbab 3.3.B.2 brief) | Gambar 3.4 (Flowchart 2), penjelasan GCM rinci, nama fungsi, galat, dan kejadian (Subbab 4.3 dan 4.4) |
| 3.3.6 Urutan dekripsi dan Gambar 3.5 | `DecryptionError`, `InvalidTag`, `IntegrityVerificationError`, kejadian log, model Algoritma 5 | Enam langkah dekripsi pada tabel rancangan | Gambar 3.5 (Flowchart 3), penjelasan, nama galat dan kejadian (Subbab 4.3 dan 4.4) |

**Akibat bagi draf.** Subbab 3.3.3 menjadi lebih pendek karena rincian kode dan notifikasi dipindah; Subbab 3.3.5 dan 3.3.6 menjadi tabel rancangan beserta satu paragraf pengantar. Jumlah halaman BAB III + BAB IV tidak berkurang karena isi yang dipindah tetap berada pada BAB IV.

**Hal yang perlu dipertimbangkan pada tinjauan:**

1. Notifikasi Feishu muncul sebelas kali pada draf BAB III tetapi tidak disebut pada BAB I maupun BAB II dan tidak termasuk rumusan masalah. Usulan: disebut satu kali pada BAB IV sebagai bagian lingkungan, atau dihapus dari alur backup dan restore.
2. Gambar 3.3 (alur backup dan pemulihan) tetap pada BAB III bila Flowchart 1a dan 1b dipertahankan di sana (D6); gambar itu perlu disamakan dengan versi singkat pada Flowchart 1a dan 1b.
3. Pada Subbab 3.3.4, judul butir "Penurunan Kunci Per File dan Penanganan Arsip Lama" memuat bahasan arsip lama, padahal isinya tentang `K_file`; judulnya perlu disesuaikan (bahasan arsip lama termasuk implementasi), dan penomoran butir "a." muncul dua kali.

### 7.3 Instruksi Perubahan `TA-Master.md` (diterapkan peneliti pada Google Docs)

`TA-Master.md` adalah hasil ekspor Google Docs, sehingga berkasnya tidak diubah secara langsung. Perubahan lokal yang sempat dibuat pada 25 Desember 2026 pagi (Subbab 1.6, Tabel 3.3, dan Subbab 3.3.4 serta 3.3.5) dikembalikan ke hasil ekspor semula; teksnya dipindahkan ke bagian ini. Perubahan dilakukan pada Google Docs mengikuti tabel berikut, lalu `TA-Master.md` diekspor ulang. Nomor baris mengacu pada ekspor `TA-Master.md` per 25 Desember 2026 dan hanya membantu menemukan lokasi. Teks siap tempel ditulis tanpa karakter pelolos ekspor (misalnya `object_sha256` tanpa garis miring terbalik).

| No | Lokasi pada draf | Tindakan | Butir |
| :---: | :--- | :--- | :---: |
| 1 | Subbab 1.6, butir 4 (baris 97) | Ganti kalimat dengan teks 7.3.1 | D1 |
| 2 | Subbab 3.2.2, paragraf pengantar Tabel 3.3 (baris 302) | Ganti "Subbab 2.8" menjadi "Subbab 2.7" | D2 |
| 3 | Tabel 3.3 (baris 310, 312, 313, 314, 317) | Hapus baris Mufida dkk., Legi dkk., Farizi, Ramadhani dkk., dan Rafi dkk.; tambahkan lima baris pada teks 7.3.2 di akhir tabel | D2 |
| 4 | Dua paragraf setelah Tabel 3.3 (baris 319 dan 321) | Ganti dengan teks 7.3.3 | D2 |
| 5 | Subbab 3.3.4, penurunan kunci per file: paragraf, persamaan, dan kalimat sesudahnya (baris 473 sampai 477; persamaan Paket S3 pada baris 483) | Ganti dengan teks 7.3.4 | D3 |
| 6 | Subbab 3.3.5, kalimat awal paragraf penjelasan langkah (baris 508) | Ganti kalimat dengan teks 7.3.5 | D3 |
| 7 | Daftar Pustaka (baris 752, 762, 772, 790, 792) | Hapus lima entri: Farizi (2026), Legi dkk. (2025), Mufida dkk. (2026), Rafi dkk. (2026), dan Ramadhani dkk. (2026). Kelimanya hanya dikutip pada Tabel 3.3 dan dua paragraf penutupnya (baris 310 sampai 321), sehingga entri ini dihapus setelah baris 3 dan 4 diterapkan | D2 |
| 8 | Subbab 3.4.2 (baris 544) dan Tabel 3.6 (setelah baris UJI-05, baris 554) | Ganti "lima skenario" menjadi "enam skenario"; tambahkan baris `UJI-06` pada teks 7.3.6 | D4 |
| 9 | Subbab 3.4.1, paragraf pertama (baris 538) | Ganti dengan teks 7.3.9 (pengujian pada tumpukan terpisah, termasuk `UJI-06`) | D4 |
| 10 | Paragraf setelah Tabel 3.6 (baris 556) | Tambahkan kalimat pada teks 7.3.6 di akhir paragraf | D4 |
| 11 | Subbab 3.4.4, dua paragraf awal (baris 566 dan 568) | Ganti dengan teks 7.3.7 | Waktu |
| 12 | Tabel 3.7 (baris 570 sampai 577) dan paragraf sesudahnya (baris 579) | Hapus baris "Waktu modul"; ubah baris "Waktu operasional"; hapus baris "Penggunaan CPU"; ubah paragraf penutup; ubah judul subbab menjadi "Pengukuran Waktu dan Ukuran"; lihat teks 7.3.7 | Waktu |
| 13 | Gambar 3.4 dan 3.5 (Subbab 3.3.5 dan 3.3.6) | Dikerjakan peneliti secara terpisah (brief SVG singkat); bila Flowchart 2 dan 3 dipindahkan ke BAB IV, gambar pada BAB III diganti tabel rancangan (Subbab 3.3.B.2 pada brief ini) | D3, D6 |
| 14 | Subbab 3.3.3 sampai 3.3.6 | Pembagian isi menurut Bagian 7.2 setelah peneliti meninjaunya | D12 |
| 15 | Subbab 3.3.2, paragraf kedua (baris 343), dan Gambar 3.2 | Ganti "access switch" menjadi "distribution switch"; ganti label "Access Switch" pada Gambar 3.2 menjadi "Distribution Switch". BAB I Subbab 1.1 dan Tabel 3.1 sudah memakai "distribution switch" | Keputusan 25 Desember |
| 16 | BAB I Subbab 1.3 butir 13 dan Subbab 1.4 butir 2c (usulan, tidak wajib) | Tambahkan pemeriksaan SHA-256 agar `UJI-06` tercakup; teks 7.3.8 | D4 |
| 17 | BAB II, kalimat pembuka Tabel 2.1 (baris 219); Tabel 2.1 baris 10 dan Daftar Pustaka Liandaru (baris 764) | Tentukan jenis rujukan Liandaru. Bila artikel jurnal 2025 (sesuai Daftar Pustaka), kalimat "sepuluh jurnal" tetap dan yang disesuaikan adalah `Summary-Jurnal.md`. Bila skripsi 2024, ganti "sepuluh jurnal" menjadi "sepuluh penelitian", sesuaikan tahun dan jenis pada Tabel 2.1 dan Daftar Pustaka, dan konfirmasikan kepada pembimbing karena Panduan A5 menyebut minimal 10 jurnal | Keputusan 25 Desember |
| 18 | Salah ketik pada Subbab 3.2.1 | Tabel 3.2: "Filee asli" menjadi "File asli"; paragraf sesudah Tabel 3.2 (baris 298): "authentikasi" menjadi "autentikasi", "manjadi" menjadi "menjadi", "pendukukung" menjadi "pendukung", "NetBackp" menjadi "NetBackup" | Penyuntingan |
| 19 | Penomoran tabel pada Bab III (setelah Tabel 3.3 langsung Tabel 3.5; Tabel 3.4 tidak ada) | Terapkan lebih dulu seluruh instruksi di atas, lalu nomori ulang tabel berurutan (Tabel 3.5 menjadi 3.4, dan seterusnya) beserta seluruh rujukan silang pada teks. Instruksi baris 8 sampai 12 memakai nomor pada ekspor (Tabel 3.6 dan 3.7) | Penyuntingan |
| 20 | Subbab 3.5.1 Logical Record Structure (baris 611), sebelum LRS | Sisipkan Subbab 3.5.1 "Class Diagram" dengan satu gambar dan paragraf penjelas (teks 7.3.10); LRS menjadi Subbab 3.5.2 dan Spesifikasi Basis Data menjadi Subbab 3.5.3. Panduan Hal. 40 butir 5 meminta Class Diagram, LRS, dan spesifikasi basis data. Acuan gambar ada pada Subbab 3.5.A brief ini. Penomoran gambar berikutnya bergeser satu | Panduan Hal. 40 |
| 21 | Daftar Pustaka, dua entri kode sumber (baris 780 dan 782) | Setelah kode final di-commit dan di-push, ganti hash `4014af32563715d3fe78ab7681fb433dddcbd851` pada entri `Network Backup` dengan hash commit final (judul, tahun, dan URL `tree/` ikut diganti). Tambahkan hash `a569b16` (kode versi awal) pada entri `network-backup-old` bila repositori memuat commit itu. Kode pada hash lama tidak memuat PBKDF2 dan tidak sesuai dengan Subbab 3.3.4 | Panduan Hal. 43 butir 9 |

**7.3.1 Subbab 1.6, butir 4**

> BAB IV HASIL DAN PEMBAHASAN menyajikan lingkungan percobaan, implementasi metode beserta flowchart dan algoritma, hasil pengujian file dan kinerja, hasil pengamatan akses melalui internet selama 14 hari, analisis hasil untuk menjawab rumusan masalah, serta tampilan layar aplikasi.

**7.3.2 Lima baris baru Tabel 3.3** (kolom: Penelitian | Objek dan metode | Hubungan dengan penelitian)

| Penelitian | Objek dan metode | Hubungan dengan penelitian |
| :--- | :--- | :--- |
| Surya dkk. (2025) | Dokumen dienkripsi sebelum disimpan di cloud, dan nilai SHA-256 dibandingkan saat dokumen diambil. | Keduanya memadukan enkripsi dengan pembandingan SHA-256 saat file diambil. Pada rancangan NetBackup, keutuhan diperiksa dua kali, yaitu oleh tag GCM yang memakai kunci dan oleh pencocokan SHA-256 dengan nilai file asli. |
| Dalimunthe dan Ikhwan (2026) | Nilai SHA-256 arsip elektronik disimpan saat unggah dan dihitung ulang saat diperiksa. | Pemeriksaan keutuhan dengan SHA-256 serupa dengan pencocokan object_sha256 pada NetBackup. Penelitian tersebut tidak mengenkripsi file, sedangkan rancangan ini menambahkan enkripsi AES-128-GCM. |
| Prasetyo dkk. (2024) | Aplikasi web mengambil konfigurasi perangkat Cisco melalui SSH dan menyimpannya sebagai file teks. | Objek dan cara pengambilan konfigurasi serupa dengan NetBackup. Enkripsi file backup tidak dibahas, sehingga rancangan ini menambahkan pengamanan pada file yang disimpan. |
| Zulfikar dan Akbar (2025) | Ansible menjalankan backup konfigurasi router Mikrotik secara otomatis melalui SSH. | Penelitian tersebut membahas otomasi backup, sedangkan rancangan ini membahas perlindungan file backup di Ceph RGW. Enkripsi file backup tidak dibahas pada penelitian tersebut. |
| Liandaru dkk. (2025) | Aplikasi Python melakukan backup dan pemulihan konfigurasi Cisco dan Mikrotik melalui server FTP. | Penelitian tersebut mencakup backup dan pemulihan konfigurasi tanpa enkripsi file backup. Rancangan NetBackup menambahkan enkripsi sebelum unggah serta pemeriksaan tag dan isi file saat pemulihan. |

**7.3.3 Dua paragraf setelah Tabel 3.3**

> Secara keseluruhan, kesepuluh penelitian terdahulu pada Tabel 3.3 menjadi landasan dalam merancang mekanisme keamanan dan skenario pengujian pada sistem NetBackup. Penggunaan AES-128-GCM untuk melindungi kerahasiaan data mengacu pada Ruswandi dan Windarto (2022), Kaaffah dkk. (2025), serta Hernandi dan Chandra (2024), sedangkan pemanfaatan SHA-256 untuk memeriksa keutuhan file mengacu pada Surya dkk. (2025) serta Dalimunthe dan Ikhwan (2026). Penempatan enkripsi sebelum file disimpan ke penyimpanan cloud mengacu pada Firdaus dkk. (2025). Urutan kompresi sebelum enkripsi mengacu pada landasan teori Subbab 2.6 (Kelsey, 2002).

> Prasetyo dkk. (2024), Zulfikar dan Akbar (2025), serta Liandaru dkk. (2025) menjadi acuan untuk objek dan cara pengambilan file backup konfigurasi, yang pada penelitian-penelitian tersebut belum disertai pengamanan file backup. Adapun metode evaluasi Firdaus dkk. (2025) serta Patria dan Andriati (2025) dijadikan acuan untuk mengukur waktu proses dan perubahan ukuran file. Berangkat dari acuan tersebut, pengujian dalam penelitian ini dirancang untuk membandingkan NetBackup versi awal dan versi terbaru menggunakan sampel yang identik, sekaligus memeriksa bahwa file yang dipulihkan sesuai dengan file aslinya.

**7.3.4 Subbab 3.3.4 (penurunan kunci per file)**

Paragraf pengantar persamaan (ganti paragraf yang diawali "K_master kemudian digabungkan dengan Salt dan diproses menggunakan SHA-256"):

> K_master kemudian diproses bersama *Salt* menggunakan PBKDF2-HMAC-SHA-256 sebanyak 100.000 iterasi dengan panjang keluaran 16 byte. Hasilnya ditetapkan sebagai **K_file**, yaitu kunci unik 128 bit yang hanya berlaku untuk satu file tersebut, sedangkan IV digunakan sebagai nilai awal penghitung (*counter*) pada mode GCM:

Persamaan (tulis ulang pada editor persamaan Google Docs):

`K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)`

Paragraf sesudah persamaan (ganti paragraf yang diawali "Tanda ∥ menyatakan penggabungan"):

> Pengulangan 100.000 iterasi membuat setiap percobaan menebak kata sandi repository memerlukan perhitungan berulang. Dengan cara ini, meskipun dua file konfigurasi memiliki isi yang mirip dan berasal dari repositori yang sama, keduanya tetap dienkripsi dengan K_file dan IV yang berbeda.

Kalimat "Tanda ∥ menyatakan penggabungan (*concatenation*) urutan byte." dipindahkan ke baris tepat setelah persamaan `PaketS3 = Salt(16B) ∥ IV(12B) ∥ Ciphertext ∥ TagGCM(16B)` pada butir 3, karena tanda itu kini hanya dipakai pada persamaan paket.

**7.3.5 Subbab 3.3.5, kalimat pada paragraf penjelasan langkah**

> Setelah bahan kunci valid, fungsi mengompresi raw_bytes menggunakan zlib.compress(raw_bytes, level=6). Hasilnya disebut P_comp. Fungsi membangkitkan salt acak 16 byte dan menghitung K_file menggunakan PBKDF2-HMAC-SHA256 dari K_master dan salt dengan 100.000 iterasi dan keluaran 16 byte. Fungsi kemudian membangkitkan IV acak 12 byte dan menyerahkan P_comp secara utuh ke AESGCM(K_file).encrypt(IV, P_comp, None). Argumen None menunjukkan bahwa aplikasi tidak menyertakan data autentikasi tambahan atau AAD.

**7.3.6 Subbab 3.4: `UJI-06`**

Baris Tabel 3.6 (kolom: Kode dan tujuan | Prosedur | Kriteria dan bukti):

| UJI-06. Pemeriksaan SHA-256 | Pada snapshot UJI-01 di gcm-test, ubah nilai object_sha256 pada basis data menjadi nilai SHA-256 lain yang valid, lalu unduh snapshot melalui Download Archives. Objek di Ceph RGW tidak diubah. Setelah uji, kembalikan nilai semula dan ulangi unduhan. | Unduh ditolak dengan HTTP 500 OBJECT_CHECKSUM_MISMATCH, tidak ada file konfigurasi yang diterima walaupun tag GCM lolos, dan RESTORE_DOWNLOAD_SUCCESS tidak tercatat untuk percobaan tersebut. Setelah nilai dikembalikan, unduhan berhasil dan hash file cocok dengan object_sha256. Catat nilai sebelum dan sesudah perubahan, respons HTTP, dan cuplikan log aplikasi. |

Kalimat tambahan di akhir paragraf setelah Tabel 3.6:

> Pada UJI-06, hanya nilai pembanding pada baris config_objects milik gcm-test yang diubah, sehingga pemeriksaan tag lolos dan yang diuji adalah pencocokan SHA-256 saat pemulihan.

**7.3.7 Subbab 3.4.4 dan Tabel 3.7**

Dua paragraf awal (ganti kedua paragraf yang ada; ubah judul subbab menjadi "Pengukuran Waktu dan Ukuran"):

> Kinerja diukur dengan satu ukuran waktu, yaitu waktu operasional, dari saat pemicu aktif sampai proses selesai. Pada Backup, pemicunya adalah Backup Now atau jadwal otomatis, dan waktu dihitung dari pencatatan pekerjaan sampai pekerjaan mencapai status akhir. Pada Unduh, waktu dihitung dari permintaan Download sampai file selesai diterima klien. Karena waktu dihitung sepanjang operasi, hasilnya mencakup kompresi, pembentukan kunci, enkripsi atau dekripsi, pemeriksaan SHA-256, dan transfer ke atau dari Ceph RGW. Hasil ini menggambarkan dampak keseluruhan alur, bukan biaya enkripsi saja.

> Setiap operasi diulang 20 siklus untuk setiap sampel pada versi awal dan versi terbaru, dengan file, server, repositori tujuan, dan kondisi beban yang sebanding. Versi awal dijalankan pada tumpukan NetBackup terpisah yang mengunggah file tanpa kompresi dan tanpa enkripsi. Nilai yang dilaporkan adalah rata-rata dalam milidetik. Pada Backup, konfigurasi sampel dibuat berbeda pada setiap siklus agar setiap siklus membentuk objek baru dan tidak berakhir sebagai backup tanpa perubahan.

(Kalimat terakhir bergantung pada jawaban Bagian 4 butir 13 tentang cara membuat konfigurasi berbeda pada setiap siklus.)

Tabel 3.7:

| Parameter | Cara memperoleh | Bentuk rekap |
| :--- | :--- | :--- |
| Ukuran file | Ukur byte asli, hasil zlib, dan objek S3 | Byte dan perubahan persentase per sampel |
| Waktu operasional | Ukur Backup dan Unduh dari pemicu aktif sampai proses selesai, 20 siklus per sampel | Rata-rata per versi dan per operasi (ms), serta perubahan waktu (%) |

Paragraf penutup tabel (ganti paragraf yang diawali "Perubahan ukuran dihitung sebagai"):

> Perubahan ukuran dihitung sebagai (ukuran objek S3 − ukuran file asli) ÷ ukuran file asli × 100%. Nilai negatif menunjukkan penghematan ruang. Waktu operasional dilaporkan bersama kondisi pengukuran. Penilaian kinerja menggunakan perubahan yang terukur dan karakteristik sampel, tanpa menetapkan target penghematan sebelum data tersedia.


**7.3.8 BAB I (usulan, tidak wajib)**

* Subbab 1.3 butir 13: "Evaluasi mencakup keterbacaan file terenkripsi, kesesuaian file hasil pemulihan, deteksi perubahan file, kesalahan kunci, dan ketidakcocokan SHA-256 pada hasil pemulihan, waktu proses, serta ukuran file."
* Subbab 1.4 butir 2c: "respons sistem terhadap perubahan file terenkripsi, penggunaan kunci yang salah, dan ketidakcocokan SHA-256 pada hasil pemulihan; dan"

Alasan: `UJI-06` mengubah nilai pembanding SHA-256, bukan file terenkripsi, sehingga rumusan "perubahan file terenkripsi" belum mencakup skenario itu. BAB I tidak memuat CPU, penggantian kata sandi, KMS atau HSM; Batasan #3, #8, dan #9 sudah sesuai dengan keputusan pada Bagian 7.

**7.3.9 Subbab 3.4.1, paragraf pertama**

> UJI-01 sampai UJI-04 dan UJI-06 dilakukan pada tumpukan NetBackup khusus pengujian yang memiliki basis data, antrean, dan repositori S3 gcm-test sendiri. Dengan demikian data operasional tidak diubah dan penjadwal pada layanan operasional tidak perlu dihentikan. Tumpukan pengujian menjalankan kode yang sama dengan versi terbaru, dan snapshot uji diunduh melalui tumpukan yang sama. Pengamatan UJI-05 berjalan pada layanan operasional dengan repositori produksi aktif, sedangkan pembanding versi awal dijalankan pada tumpukan terpisah yang mengunggah file tanpa enkripsi.

**7.3.10 Subbab 3.5.1, Class Diagram (teks pendamping gambar)**

> Class Diagram pada Gambar 3.x menggambarkan tujuh kelas model yang dipetakan ke tabel PostgreSQL, yaitu Device, StorageRepository, User, BackupJob, ConfigObject, Snapshot, dan SystemAuditLog. Setiap kelas memuat atribut kunci dan atribut yang berkaitan dengan pengamanan, antara lain content_sha256 dan object_sha256 untuk pemeriksaan keutuhan serta s3_key dan etag untuk menemukan objek terenkripsi di Ceph RGW. Hubungan antarkelas sama dengan hubungan kunci asing pada LRS di Gambar 3.y. Kelas model tidak memuat operasi yang didefinisikan aplikasi, sehingga diagram hanya menampilkan atribut dan hubungan.
