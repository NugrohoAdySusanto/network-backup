# Brief Penyusunan BAB III — Topik Security (Penguatan Pengamanan Objek Backup S3 pada NetBackup Eksisting dengan AES-128-GCM)

> **Acuan Pedoman:** *Panduan Topik Tugas Akhir Program Studi Teknik Informatika Fakultas Teknologi Informasi Universitas Budi Luhur (Berlaku Mulai Periode Semester Genap 2024/2025)* — **Topik `2.17 Security` (Hal. 29–30)**, **Struktur BAB III (Hal. 39–40)**, dan **Aturan Penulisan & Sidang (Hal. 36–43)**.  
> **Judul Tugas Akhir (Sesuai `BAB I.md`):** *Implementasi AES-128-GCM untuk Pengamanan File Backup Konfigurasi Perangkat Jaringan pada S3-Compatible Storage Melalui Aplikasi NetBackup di PT Lucky Mom Indonesia*.

---

## 1. Posisi & Ruang Lingkup Inti Penelitian

Seluruh isi **BAB III** berpijak pada dua batasan narasi berikut agar tetap lurus terhadap kedua **Rumusan Masalah** pada BAB I:

1. **Aplikasi NetBackup Sudah Berjalan Sebelumnya (Bukan Membangun dari Awal):**  
   PT Lucky Mom Indonesia telah mengoperasikan aplikasi **NetBackup** pada infrastruktur eksisting untuk mengambil salinan konfigurasi perangkat jaringan via SSH dan mengunggahnya ke **Ceph Object Gateway (RGW)** yang menyediakan antarmuka *S3-compatible storage*. Pada versi awal, berkas backup disimpan ke bucket Ceph **tanpa kompresi dan tanpa enkripsi**, sehingga isi pengaturan perangkat jaringan dapat terbaca secara langsung dan belum memiliki pemeriksaan autentikasi integritas berkas.
2. **Fokus Kontribusi Tugas Akhir (*Pengamanan Objek Backup di Ceph S3*):**  
   Penelitian ini memperkuat aplikasi NetBackup eksisting secara spesifik pada **alur pengamanan berkas backup sebelum diunggah dan saat dipulihkan dari Ceph RGW**, melalui:
   * **Enkripsi & Autentikasi Objek Backup ([`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py) & [`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243)):** Pengamanan payload objek S3 menggunakan **AES-128-GCM** (`Salt 16B || IV 12B || Ciphertext || Tag GCM 16B`, `AAD = None`) melalui pustaka `AESGCM`, didukung kompresi **`zlib` level 6** sebelum enkripsi, kode pembanding byte asli **`object_sha256`**, serta kode cek perubahan isi **`content_sha256`**. Pada alur aplikasi operasional, `master_password` repositori (tersimpan terenkripsi pada `storage_repositories.master_key_encrypted`) didekripsi di server `ceph03` memakai `APP_SECRET` (`.env`), lalu langsung diturunkan di luar bucket S3 menjadi `K_master` dan `K_file` per berkas (`repo_manifest.enc` di Ceph S3 hanya menandai inisialisasi bucket dan memverifikasi `master_password` saat *Unlock*, disertai *fallback* pembacaan untuk arsip historis pra-pembaruan). Sedangkan pada eksekusi uji terisolasi (`benchmark_crypto_test.py` tanpa `S3Service`), bahan kunci dibaca dari variabel `BACKUP_MASTER_KEY` pada `.env`.
   * *(Catatan ruang lingkup: pembahasan mendalam algoritma pembungkus brankas kredensial `NBV1` dan penanda manifest `NBM1` maupun penambahan menu antarmuka baru di luar alur pengamanan berkas S3 tidak menjadi fokus utama BAB III, namun keterkaitan asal kunci `master_password` tetap dicantumkan secara tepat.)*

---

## 2. Peta Kepatuhan Indikator Kelulusan Topik `2.17 Security` (Hal. 29–30)

| Indikator Kelulusan Topik Security (Panduan Hal. 30) | Implementasi Konkret dalam BAB III |
| :--- | :--- |
| **Utama:** Mahasiswa **dapat membuat dan menjelaskan aplikasi berbasis security** yang diusulkan | Menjelaskan penerapan pengamanan berkas backup S3 dengan **AES-128-GCM** pada aplikasi **NetBackup** eksisting (FastAPI + Celery + PostgreSQL + Ceph RGW). |
| **a.** Menggunakan metode atau algoritma pengamanan | Menetapkan **AES-128-GCM** (panjang kunci 128-bit) sebagai metode pengamanan utama untuk kerahasiaan data tersimpan dan deteksi perubahan (*Tag GCM*), didukung kompresi `zlib` serta checksum `SHA-256`. |
| **b.** Memberikan penjelasan **urutan langkah kerja** metode pengamanan | Menguraikan masalah, topologi, alur ringkas Backup (`ambil konfigurasi -> hitung hash -> kompresi -> enkripsi -> simpan`), alur ringkas Unduh (`ambil objek -> autentikasi & dekripsi -> dekompresi -> cocokkan hash -> serahkan ke admin bila lolos`), lalu detail parameter AES-128-GCM pada Subbab 3.3. |
| **c.** **Menunjukkan algoritma yang digunakan** *(dan harus sesuai program — hal. 43 poin 9)* | **Di BAB III:** memisahkan secara jelas bagian yang dikodekan langsung pada `payload_crypto.py` (validasi kunci, `zlib`, `Salt`/`IV`, `K_file`, pemotongan paket, pemanggilan `AESGCM.encrypt`/`AESGCM.decrypt`) dari ilustrasi cara kerja teoretis internal AES-GCM menurut **NIST SP 800-38D (Dworkin, 2007)**. **Di BAB IV / Demo:** menampilkan kode sumber `payload_crypto.py` & `s3_service.py` yang konsisten dengan BAB III. |
| **d.1 & d.2.** Membuat **skema / topologi jaringan** + **deskripsi jelas** yang menunjukkan letak pengamanan dan sisi yang diamankan | Menampilkan topologi vertikal nyata infrastruktur PT Lucky Mom Indonesia (`ISP -> Firewall -> DMZ -> Servers ceph01..03` dengan NetBackup & PostgreSQL di `ceph03`, serta `Firewall -> Router -> Core -> APs & Switches`) disertai penanda **letak pengamanan di `ceph03`** dan **sisi yang diamankan pada objek S3 di cluster Ceph**. |
| **d.3.** **Testing langsung jaringan internet minimal 14 hari** (bukan hanya jaringan lokal / diserang sendiri) | Merancang skenario pengamatan pada server `ceph03` yang terhubung internet publik minimal **14 hari berturut-turut** ($336\text{ jam}$) untuk mencatat **indikasi percobaan serangan/pemindaian dari IP publik eksternal beserta respons sistemnya** (`system_audit_logs` & Nginx logs, terpisah dari aktivitas internal peneliti), di samping uji fungsional Ceph dan unduhan aplikasi. |

---

## 3. Panduan Penulisan Per Subbab BAB III (Struktur Wajib Hal. 39–40)

Sesuai Pedoman Tugas Akhir halaman 39–40, **BAB III METODOLOGI PENELITIAN** disusun dalam **7 subbab wajib** berikut:

---

### Subbab 3.1 Data Penelitian
* **Ketentuan Panduan:** Berisi penggunaan dataset atau sumber data yang digunakan.
* **Hal yang Ditulis:**
  1. **Sumber Data Eksisting:** Salinan berkas konfigurasi perangkat jaringan PT Lucky Mom Indonesia (`Router`, `Core`, `Switches`, dan `Access Points`) yang dikumpulkan oleh aplikasi NetBackup eksisting di `ceph03` via SSH.
  2. **Pembagian & Format Data Pengujian:**
     * *Data Uji Terkendali (Bucket Khusus Pengujian `gcm-test` & Eksekusi Lokal):* Salinan konfigurasi perangkat uji yang diproses pada **bucket terpisah** (`gcm-test`) agar berkas operasional tidak berubah selama percobaan *(Batasan Masalah #8 `BAB I.md`)*. Format berkas konfigurasi mengikuti nilai nyata pada kolom **`config_objects.extension`** sesuai driver perangkat (`.rsc` untuk MikroTik RouterOS, `.text` untuk Ruijie AP, `.txt` untuk Ruijie Switch dan Sangfor NSF, serta ekstensi driver kustom seperti `.cfg`). Pengukuran waktu dan ukuran modul kriptografi memakai [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py) (mengambil sampel nyata `gcm-test` bila tersedia, atau sampel sintetis `RGOS` representatif bila diuji terisolasi tanpa koneksi DB/S3).
     * *Data Pengamatan Internet 14 Hari:* Rekaman lalu lintas HTTP/HTTPS nyata yang masuk dari internet publik ke `ceph03` selama **14 hari kalender berturut-turut** ($336\text{ jam}$, rentang tanggal `... s.d. ...`, dimulai **sesudah implementasi final terpasang di `ceph03`**), bersumber dari:
       1. **Log akses Nginx** dalam format **teks per baris** (diekspor harian dari container `nginx` ke berkas arsip host);
       2. **Tabel PostgreSQL `system_audit_logs`** dalam format **baris tabel relasional** dengan kolom `details` bertipe **`JSONB`**, yang dapat diekspor ke format **`.xlsx` dan `.pdf`** melalui menu **`Audit & Security Logs`**.
  3. **Keabsahan Data Riset:** Penelitian pada lingkungan PT Lucky Mom Indonesia disertai **Surat Keterangan Riset resmi perusahaan** *(syarat wajib hal. 36 poin 9 dan hal. 38 poin q)*.
  4. **Kerangka Tabel Profil Sampel Data Uji (Diisi Sesuai Pengukuran Nyata pada BAB IV — Tidak Mengarang Angka Sebelum Uji Dijalankan):**

| No | Kategori / Peran Perangkat | Jumlah Sampel | Hostname / Sampel Uji | Format (`config_objects.extension`) | Ukuran Plaintext Asli (`raw_bytes`) | Ukuran Terkompresi `zlib` Level 6 | Ukuran Objek Terenkripsi S3 (`P_comp + 44 B`) | Nilai `object_sha256` (64 Hex) |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | **Router / Gateway** | `...` | `...` | `.rsc` *(sesuai `extension`)* | `... Byte` | `... Byte` | `... Byte` | `...` |
| **2** | **Core Switch** | `...` | `...` | `.txt` *(sesuai `extension`)* | `... Byte` | `... Byte` | `... Byte` | `...` |
| **3** | **Distribution / Access Switch** | `...` | `...` | `.txt` / `.cfg` *(sesuai `extension`)* | `... Byte` | `... Byte` | `... Byte` | `...` |
| **4** | **Access Point (`AP`)** | `...` | `...` | `.text` *(sesuai `extension`)* | `... Byte` | `... Byte` | `... Byte` | `...` |

---

### Subbab 3.2 Metode Pembanding
* **Ketentuan Panduan:** Hubungan topik usulan TA dengan penelitian sebelumnya; jelaskan perbedaan kelebihan/kekurangan, dataset/objek, dan tahapannya.
* **Hal yang Ditulis:**
  1. **Pembanding Utama — Alur NetBackup Versi Awal vs NetBackup Sesudah Penguatan AES-128-GCM:**
     * Membandingkan kondisi awal NetBackup di PT Lucky Mom Indonesia melawan rancangan sesudah penguatan tanpa mengklaim hasil sebelum diuji:

| Aspek Perbandingan | NetBackup Versi Awal (Pembanding Eksisting) | NetBackup Versi Baru (Usulan AES-128-GCM) | Aspek yang Dievaluasi pada Penelitian |
| :--- | :--- | :--- | :--- |
| **Kompresi Sebelum Simpan** | Tidak ada (teks diunggah polos) | Kompresi `zlib` level 6 sebelum enkripsi | Penghematan ukuran penyimpanan bergantung pada karakteristik tiap sampel |
| **Algoritma Enkripsi** | Tidak ada enkripsi objek | **AES-128-GCM** (`K_file` 128-bit dari `K_master` + `Salt 16B`, `IV 12B`) | Mengacak isi konfigurasi sebelum disimpan ke Ceph S3 |
| **Keterbacaan di Ceph RGW** | Terbaca langsung sebagai *plaintext* | Tidak terbaca tanpa bahan kunci yang sah pada server | Kerahasiaan isi konfigurasi saat disimpan (*confidentiality*) |
| **Validasi Keaslian Data (Gerbang 1)** | Tidak ada tag autentikasi | Pemeriksaan **Tag GCM (16 byte)** melalui `AESGCM.decrypt` | Digunakan untuk mendeteksi modifikasi objek terenkripsi atau kunci salah |
| **Validasi Keutuhan Teks (Gerbang 2)** | Tidak ada pembandingan saat restore | Pencocokan **`object_sha256`** terhadap byte asli di DB | Memverifikasi kesamaan byte hasil pemulihan dengan data sebelum enkripsi |
| **Tambahan Header/Tag S3** | `0 byte` | Tetap **`44 byte`** (`16B Salt + 12B IV + 16B Tag`) | Tambahan ukuran tetap tanpa *padding* blok |

  2. **Pembanding Penelitian Terdahulu (Selaras dengan `BAB I.md` & BAB II):**

| Peneliti & Tahun | Objek Data | Algoritma / Mode Pengamanan | Urutan Kompresi–Enkripsi | Media Simpan | Celah / Pembeda Penelitian Ini |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Ruswandi & Windarto (2022)** | Kolom tertentu basis data helpdesk | Vigenere + AES-128 berurutan | Tanpa kompresi; fokus kolom DB | Basis data relasional | Tidak memakai mode autentikasi GCM dan tidak mengamankan file backup konfigurasi perangkat jaringan di Ceph S3 |
| **Hernandi & Chandra (2024)** | Dokumen rekam medis | AES-256 dan AES-GCM dua tahap | Tanpa kompresi; enkripsi dua tahap AES-256 lalu AES-GCM | Penyimpanan berkas aplikasi | Menunjukkan penggunaan tag GCM, namun memakai enkripsi dua lapis AES-256 pada dokumen medis, bukan konfigurasi jaringan S3 |
| **Firdaus dkk. (2025)** | Berkas yang diunggah ke cloud | Skema gabungan AES dan RSA | Tanpa kompresi; enkripsi berkas memakai AES lalu kunci memakai RSA sebelum unggah S3 | Amazon S3 | Memakai skema hibrida AES + RSA untuk unggahan umum, sedangkan penelitian ini menerapkan AES-128-GCM + kompresi + verifikasi restore NetBackup di Ceph RGW |
| **Patria & Andriati (2025)** | Dokumen PDF | Perbandingan AES-GCM vs ChaCha20-Poly1305 | Tanpa kompresi sebelum enkripsi | Dokumen lokal/uji kinerja | Mengukur latensi & tambahan ukuran pada PDF, bukan file konfigurasi jaringan pada sistem backup terintegrasi Ceph RGW |
| **Rafi dkk. (2026)** | Dokumen yang disisipkan ke gambar | Kompresi + AES-GCM + steganografi gambar | Kompresi sebelum enkripsi AES-GCM | Media gambar (*stego image*) | Mengarahkan keluaran terenkripsi ke citra gambar, bukan menyimpannya sebagai objek terkompresi–terenkripsi di Ceph S3 + validasi restore `SHA-256` |

  3. **Keterbatasan Rancangan Usulan (Batasan Implementasi):**
     * **Lokasi bahan kunci dan simpul Ceph:** Variabel `APP_SECRET` (`.env`) dan `master_key_encrypted` (PostgreSQL) berada di server `ceph03` yang sama dengan salah satu simpul penyimpanan Ceph. Skema ini melindungi kerahasiaan serta keutuhan objek backup saat tersimpan (*at-rest*) di bucket Ceph S3 dari akses pembacaan langsung bucket, **bukan** melindungi data apabila penyerang sudah menguasai akses root server `ceph03`.
     * **Tidak ada ganti/reset `master_password` pada UI:** Di `S3 Storage Management`, `master_password` hanya dibuat saat inisialisasi awal tanpa fitur *Change Password* maupun *Forgot Password*; jika `master_password` hilang, objek terenkripsi di S3 tidak dapat dipulihkan (*fail-closed*).
     * **Biaya pemrosesan & ukuran tetap:** Setiap berkas menerima tambahan metadata kriptografi tetap sebesar **44 byte** dan membutuhkan waktu CPU tambahan untuk kompresi `zlib` serta AES-128-GCM; rasio penghematan ruang bergantung pada pola teks masing-masing sampel perangkat. *(Kondisi pembanding versi awal tanpa enkripsi juga dibuktikan berdampingan pada `UJI-01`.)*

---

### Subbab 3.3 Metode Penelitian
* **Ketentuan Panduan:** Memuat **Masalah Pengamanan, Batas Perlindungan, & Topologi Jaringan Beserta Titik Pengamanan (`2.17 d.1 & d.2`)**, **Alur Ringkas Backup & Unduh serta Detail Parameter AES-128-GCM (`2.17 b & c`)**, dan **Matriks Tahapan Penelitian 5 Kolom *(Tahap, Proses, Luaran, Indikator Ketercapaian, Hasil yang Diharapkan — mengacu hal. 40 poin 3)*** .
* **Alur Penyajian BAB III (Berurutan agar Mudah Dipahami):**
  1. **Masalah yang Diselesaikan & Batas Perlindungan:** File konfigurasi perangkat jaringan berisi informasi operasional penting dan pada versi awal diunggah dalam bentuk *plaintext* ke Ceph S3 tanpa autentikasi keutuhan; perlu ditegaskan batas ancaman yang ditangani sebelum membaca topologi.
  2. **Topologi & Titik Pengamanan (`Bagian A`)**
  3. **Alur Ringkas Backup (`Bagian B.1`)**
  4. **Alur Ringkas Unduh / Pemulihan (`Bagian B.1`)**
  5. **Parameter AES-128-GCM, Asal Kunci, & Batas Teori vs Implementasi (`Bagian B.2`), diikuti Rancangan Pengujian & Sumber Bukti Log 2 Lapis (`Subbab 3.4`)**.

#### A. Masalah Pengamanan, Batas Perlindungan, Skema Topologi Jaringan Nyata, & Titik Pengamanan

Pada lingkungan PT Lucky Mom Indonesia, aplikasi NetBackup berjalan di salah satu server cluster penyimpanan Ceph (`ceph03`) untuk menarik salinan konfigurasi perangkat jaringan via SSH. Karena pada versi awal salinan tersebut dikirim ke Ceph Object Gateway (RGW) tanpa kompresi dan tanpa enkripsi, pihak yang memperoleh akses ke objek mentah di bucket Ceph dapat membaca isi konfigurasi secara langsung. Oleh karena itu, pengamanan ditempatkan di server `ceph03` sebelum objek disimpan ke Ceph RGW dan ketika objek diambil kembali dari Ceph RGW.

* **Batas Perlindungan Pengamanan:**
  * **Ancaman yang ditangani:** Mencegah terbaca langsungnya isi teks konfigurasi perangkat (*plaintext*) pada bucket Ceph S3 maupun kembalinya file rusak/termodifikasi saat pemulihan melalui verifikasi Tag GCM dan `object_sha256`.
  * **Batasan terhadap akses host & transport:** Bahan kunci operasional (`APP_SECRET` pada `.env` dan `master_key_encrypted` pada PostgreSQL) serta salah satu simpul penyimpanan Ceph sama-sama berada di server **`ceph03`**. Oleh sebab itu, skema ini **tidak melindungi apabila penyerang telah menguasai akses root `ceph03`**, sedangkan kerahasiaan kredensial S3 dan header HTTP selama komunikasi antara aplikasi NetBackup dan Ceph RGW tetap bergantung pada koneksi TLS (`storage_repositories.secure`) dan bukan kontribusi algoritma ini.

```mermaid
flowchart TD
    ISP["Internet Publik\n(HTTPS Port 443 -> netbackup.makuku.co.id\nPengamatan 14 Hari)"] --> FW["Firewall Perimeter"]

    FW -->|"Port 443 (HTTPS Publik)"| RP["DMZ: Reverse Proxy / HAProxy TLS Terminator\n(Segmen 10.11.50.0/24)"]
    FW -->|"Jalur SSH Port 22\nke Jaringan Internal"| RTR["Router"]

    subgraph Servers ["Zona Server (Cluster Ceph Internal: ceph01, ceph02, ceph03)"]
        RP -->|"HTTP Proxy (X-Forwarded-For)"| NGINX["Server ceph03: Nginx Reverse Proxy\n(listen 80 / host port 8081 -> FastAPI :8000)"]
        NGINX --> APP["Server ceph03: Aplikasi NetBackup + PostgreSQL\n+ Titik Pengamanan: S3Service & payload_crypto AES-128-GCM"]
        APP -->|"Unggah / Unduh Objek via Jaringan Internal\n(TLS Internal Ceph RGW :7443 — Non-Publik)\nSebelum: Plaintext | Sesudah: Salt+IV+Ciphertext+Tag GCM"| S3POOL["Ceph Object Storage Cluster\n(ceph01, ceph02, ceph03 - RGW S3-Compatible)"]
    end

    subgraph InternalNet ["Zona Perangkat Jaringan PT Lucky Mom Indonesia"]
        RTR --> CORE["Core"]
        CORE --> APS["APs (Access Points)"]
        CORE --> SW["Switches"]
    end

    APP -.->|"Tarik Konfigurasi Perangkat\nvia SSH (Port 22)"| FW
```

* **Deskripsi Wajib Tepat di Bawah Topologi (`Indikator 2.17 d.2`):**
  1. **Alur Pengambilan Konfigurasi (`ceph03` $\to$ Perangkat Jaringan):** Server **`ceph03`** menjalankan aplikasi NetBackup untuk menarik salinan konfigurasi dari `Router`, `Core`, `APs`, dan `Switches` (`APs` dan `Switches` terhubung langsung ke `Core`) melalui `Firewall` memakai protokol **SSH (Port 22)**.
  2. **Letak Pengamanan (`Indikator d.1`):** Titik pengamanan ditempatkan di dalam **`Server ceph03`** pada lapisan **`S3Service`** ([`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243)) dan modul **`payload_crypto.py`**. Sebelum objek dikirim ke Ceph RGW, sistem mendekripsi `master_key_encrypted` dari PostgreSQL memakai `APP_SECRET` (`.env`) guna memperoleh `master_password` di luar bucket S3, menurunkannya menjadi `K_master` dan `K_file`, menjalankan kompresi `zlib` level 6, lalu memanggil **AES-128-GCM**. Ketika objek diunduh kembali dari Ceph RGW, `payload_crypto.py` memverifikasi integritas dan dekripsi melalui `AESGCM.decrypt` lalu endpoint unduhan mencocokkan nilai hash pembanding **`object_sha256`** yang disimpan di **PostgreSQL (`ceph03`)**.
  3. **Sisi yang Diamankan (`Perbedaan Sebelum vs Sesudah`):** **Sisi yang diamankan** adalah objek berkas backup yang tersimpan (*at-rest*) di cluster Ceph (`ceph01`, `ceph02`, `ceph03`). Karena enkripsi dilakukan di `ceph03` sebelum objek diunggah, isi objek yang dikirim ke Ceph RGW juga sudah berbentuk *ciphertext*. Kerahasiaan kredensial S3 dan header permintaan selama pengiriman tetap bergantung pada koneksi TLS antara `S3Service` dan Ceph RGW (`storage_repositories.secure`), dan hal tersebut tidak termasuk kontribusi penelitian ini. Pada kondisi sebelum pengamanan, objek di cluster Ceph tersimpan polos (*plaintext*); sesudah pengamanan, tersimpan sebagai paket biner terenkripsi berformat `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)`.
  4. **Akses Publik, Proxy, Port, & Keterpaparan RGW (`Indikator d.3`):** Berdasarkan [`nginx.conf`](file:///opt/network-backup/nginx/nginx.conf#L1-L16) dan konfigurasi container, aplikasi web menerima trafik dari reverse proxy TLS (`HAProxy / VIP cluster` di segmen `10.11.50.0/24`) ke Nginx (`listen 80`, dipetakan ke port `8081` pada host; standar `.env.example` menggunakan port `8080`) yang meneruskan rute `/api/` ke backend FastAPI (`:8000`). `[KONFIRMASI: pastikan aturan firewall publik bahwa domain https://netbackup.makuku.co.id hanya membuka HTTPS port 443 melalui proxy 10.11.50.0/24, sedangkan endpoint Ceph RGW port 7443 dan PostgreSQL hanya terbuka internal/tidak diekspos ke internet publik]`.

#### B. Alur Sistem NetBackup & Detail Parameter AES-128-GCM

Agar pembaca memahami alur kerja sistem secara utuh terlebih dahulu sebelum masuk ke rincian parameter kriptografi, subbagian ini menyajikan **Alur Umum Sistem (Backup & Unduh)** terlebih dahulu (`B.1`), diikuti **Parameter AES-128-GCM, Asal Kunci, serta Batas Teori vs Implementasi Kode** (`B.2`).

##### 1. Alur Umum Sistem NetBackup & Urutan Pencatatan Log (Langkah 3 & 4 Alur BAB III)

* **Urutan Ringkas Alur Backup (5 Tahap):**
  **`Ambil konfigurasi via SSH`** $\to$ **`Hitung hash (object_sha256 & content_sha256 ke PostgreSQL)`** $\to$ **`Kompresi zlib level 6`** $\to$ **`Enkripsi AES-128-GCM`** *(kompresi dan enkripsi dijalankan berurutan di dalam `encrypt_payload_aes128`)* $\to$ **`Simpan ke bucket Ceph RGW`** *(dilanjutkan verifikasi baca-dekripsi pasca-unggah `VERIFYING` dan pencatatan `Snapshot` pada `backup_execution_service.py`)*.
* **Urutan Ringkas Alur Unduh / Pemulihan (5 Tahap):**
  **`Ambil objek dari Ceph RGW`** $\to$ **`Autentikasi Tag GCM & dekripsi via AESGCM.decrypt (decrypt_payload_aes128)`** $\to$ **`Dekompresi zlib`** $\to$ **`Cocokkan hash object_sha256 terhadap PostgreSQL`** $\to$ **`Berikan hasil kepada administrator jika lolos`** *(sesuai Batasan Masalah #6)*.

```mermaid
flowchart TD
    subgraph BackupFlow ["ALUR PROSES BACKUP (Di Server ceph03 -> Ceph RGW)"]
        B0(["Mulai: Pemicu Backup Manual / Terjadwal"]) --> B1["1. Ambil & Validasi Konfigurasi Perangkat via SSH (Port 22)"]
        B1 --> B2["2. Hitung Hash SHA-256 Teks Asli & Normalisasi\n(object_sha256 & content_sha256 -> Simpan ke PostgreSQL)"]
        B2 --> B3["3. Kompresi Data Memakai zlib Level 6\n& Enkripsi AES-128-GCM via encrypt_payload_aes128\n(Lapis Log 1: security_logging SEC_PAYLOAD_ENCRYPT_SUCCESS)"]
        B3 --> B4["4. Unggah Objek Terenkripsi ke Bucket Ceph RGW\n(Format: Salt 16B || IV 12B || Ciphertext || Tag GCM 16B)"]
        B4 --> B5["5. Verifikasi Baca-Dekripsi Pasca-Unggah (VERIFYING)\n-> Simpan Snapshot ke DB -> Lapis Log 2: BACKUP_SUCCESS ke system_audit_logs"]
        B5 --> B6(["Selesai: Objek Backup Terenkripsi Tersimpan di Ceph S3"])
    end

    subgraph RestoreFlow ["ALUR PROSES UNDUH / PEMULIHAN (Ceph RGW -> Administrator)"]
        R0(["Mulai: Administrator Memilih Unduh Snapshot (GET /snapshots/id/download)"]) --> R1["1. Ambil Lokasi s3_key & Pembanding object_sha256 dari PostgreSQL"]
        R1 --> R2["2. Unduh Objek Biner Terenkripsi dari Bucket Ceph RGW"]
        R2 --> R3["3. Autentikasi Tag GCM & Dekripsi AES-128-GCM via AESGCM.decrypt\n(decrypt_payload_aes128)"]
        R3 --> G1{"Apakah Autentikasi\nTag GCM Lolos?"}
        G1 -- "GAGAL (InvalidTag / Corrupt)" --> Stop1["TOLAK (Fail-Closed): Data Tidak Diteruskan ke Dekompresi\nLapis Log 1: SEC_PAYLOAD_INTEGRITY_FAILED -> Lempar IntegrityVerificationError\nLapis Log 2 (Endpoint): CRYPTO_HMAC_INTEGRITY_TAMPER ke system_audit_logs"]
        G1 -- "LOLOS" --> R4["4. Dekompresi zlib.decompress Kembali ke Byte Semula\n(Lapis Log 1: SEC_PAYLOAD_DECRYPT_SUCCESS di payload_crypto)"]
        R4 --> R5["5. Cocokkan SHA-256 Hasil Dekompresi\ndengan object_sha256 di PostgreSQL"]
        R5 --> G2{"Apakah object_sha256\nCocok?"}
        G2 -- "TIDAK COCOK" --> Stop2["TOLAK (OBJECT_CHECKSUM_MISMATCH - HTTP 500)\nCatat Error ke Logger Aplikasi"]
        G2 -- "COCOK" --> R6["6. Lapis Log 2: RESTORE_DOWNLOAD_SUCCESS ke system_audit_logs\n-> Serahkan File Hasil Pemeriksaan ke Administrator"]
    end
```

* **Penjelasan Komponen Alur Umum Sistem:**
  1. **Pengambilan Konfigurasi (`raw_bytes` via SSH Port 22):** Aplikasi NetBackup di `ceph03` terhubung ke perangkat jaringan (`Router`, `Core`, `APs`, `Switches`) lewat SSH, mengambil teks pengaturan polos ke RAM `ceph03`, dan memvalidasi kelengkapan keluarannya.
  2. **Penghitungan Hash `SHA-256` (`object_sha256` dan `content_sha256`):** Dihitung di server `ceph03` (`hashlib.sha256(...).hexdigest()`, 64 karakter hex / 256-bit) sebelum kompresi dan enkripsi, lalu disimpan di database **PostgreSQL (`ceph03`)**:
     * **`object_sha256`** dibentuk dari byte konfigurasi mentah hasil SSH (`hashlib.sha256(raw_bytes).hexdigest()`), berfungsi sebagai **pembanding keutuhan biner (Gerbang 2)** setelah dekripsi dan dekompresi pada tahap `VERIFYING` dan saat Administrator mengunduh snapshot (*restore*).
     * **`content_sha256`** dibentuk dari teks yang telah dinormalisasi oleh driver (`hashlib.sha256(driver.normalize_config(collected).encode("utf-8")).hexdigest()`), berfungsi untuk **mendeteksi perubahan isi konfigurasi (*deduplication*)** antar-backup serta membentuk path objek fisik di Ceph S3 (`s3_key`).
  3. **Kompresi `zlib` Level 6 (`P_comp`):** Memadatkan pola teks berulang sebelum enkripsi di RAM `ceph03` agar ukuran payload yang dienkripsi lebih ringkas tanpa mengubah isi teks (*lossless*).
  4. **Enkripsi & Autentikasi (`payload_crypto.py` dengan Kunci dari `S3Service`):** Data terkompresi dienkripsi menggunakan **AES-128-GCM** menghasilkan paket biner `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)` yang diunggah ke bucket **Ceph RGW**, dilanjutkan verifikasi pasca-unggah (`VERIFYING`) pada `backup_execution_service.py` sebelum `Snapshot` dicatat.
  5. **Pencatatan Log Bukti (2 Lapis):** Rincian titik pencatatan log Python terstruktur (`security_logging.py`) dan tabel PostgreSQL `system_audit_logs` dijelaskan langsung pada bagian **Sumber Bukti Pengujian** di `Subbab 3.4`.

##### 2. Parameter AES-128-GCM, Asal Kunci Sebenarnya, & Batas Teori vs Pustaka (Langkah 5 Alur BAB III)

* **Asal Bahan Kunci Sebenarnya & Alasan Format Paket S3 ([`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py#L174-L243), [`L324-L370`](file:///opt/network-backup/backend/app/services/s3_service.py#L324-L370), [`manifest_crypto.py`](file:///opt/network-backup/backend/app/crypto/manifest_crypto.py#L44-L160)):**
  1. **Jalur Aplikasi Operasional (`S3Service.put_config_object` dan `S3Service.get_config_object`):**
     * Aplikasi utama **tidak memakai variabel `BACKUP_MASTER_KEY`** dari `.env`; variabel `.env` yang dipakai aplikasi utama adalah **`APP_SECRET`** ([`config.py`](file:///opt/network-backup/backend/app/config.py#L18)).
     * `S3Service` membaca baris repositori aktif dari tabel PostgreSQL `storage_repositories` (`master_key_encrypted`), lalu memanggil `decrypt_secret` dengan **`APP_SECRET`** untuk menghasilkan **`master_password`** repositori di server `ceph03` (**sepenuhnya di luar bucket Ceph S3**).
     * Saat enkripsi backup baru (`put_config_object`), `master_password` tersebut langsung diteruskan ke `payload_crypto.py` dan diturunkan oleh `_resolve_master_key` menjadi **`K_master` (16 byte / 128-bit)** dengan rumus $\text{SHA-256}(\text{master\_password})_{[0..15]}$, tanpa mengambil kunci dari `repo_manifest.enc` di S3. Berkas `repo_manifest.enc` pada inisialisasi baru semata-mata berfungsi sebagai penanda bucket telah diinisialisasi dan penguji kecocokan `master_password` pada menu *Unlock*.
  2. **Jalur Kompatibilitas Arsip Historis Saat Unduh (`get_config_object`):**
     * Saat mengunduh objek dari Ceph S3, aplikasi pertama kali langsung mencoba dekripsi memakai kunci turunan dari **`master_password`** di luar S3.
     * Hanya apabila percobaan utama tersebut gagal dan objek tersebut berasal dari arsip historis pra-pembaruan, sistem memeriksa `repo_manifest.enc` lama untuk membaca fallback `dek`, lalu jika tetap bukan objek terenkripsi akan memeriksa apakah objek itu merupakan *plaintext* lama (`_is_positively_identified_legacy`).
  3. **Jalur Pengujian Terisolasi (`benchmark_crypto_test.py`):**
     * Skrip [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L67-L103) menguji fungsi `encrypt_payload` dan `decrypt_payload` secara langsung di memori tanpa melalui `S3Service`, sehingga bahan kunci dibaca langsung dari **`BACKUP_MASTER_KEY`** pada `.env` (berlaku pula bila `encrypt_payload_aes128` dipanggil langsung tanpa argumen kunci).
  4. **Penurunan Kunci Kerja per Berkas (`K_file`) di `payload_crypto.py`:**
     * Bahan kunci yang masuk ke `payload_crypto.py` dinormalkan oleh `_resolve_master_key` menjadi **`K_master` (16 byte / 128-bit)**, lalu pada tiap operasi enkripsi maupun dekripsi diturunkan bersama `Salt` 16 byte menjadi kunci kerja per objek:
       $$\text{K\_file} = \text{SHA-256}(\text{K\_master} \parallel \text{Salt})_{[0..15]}$$
  5. **Mengapa Keempat Bagian `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)` Wajib Disimpan Bersama di S3 (Bukan Hanya `Ciphertext` dan `Tag`):**
     * Pada [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L122-L138), **`Salt` (16B)** dan **`IV` (12B)** dibangkitkan acak baru untuk setiap objek yang dienkripsi dan **tidak disimpan di database PostgreSQL**.
     * Tanpa **`Salt`** (`byte 0..15`), saat dekripsi aplikasi tidak dapat membentuk ulang **`K_file`** yang persis sama meskipun memiliki `K_master`. Tanpa **`IV`** (`byte 16..27`), algoritma AES-GCM tidak dapat merekonstruksi **`Counter 0` sampai `Counter N`** yang sama untuk menghasilkan aliran pengacak pembuka `Ciphertext` maupun pembanding `Tag GCM`. Menyimpan `Salt` dan `IV` bersama `Ciphertext` dan `Tag` di S3 tetap aman karena keduanya parameter publik (*non-secret*), sedangkan bahan kunci rahasia tetap berada di luar S3 (`ceph03`).

* **Batas Implementasi Kode Program vs Ilustrasi Teoretis Pustaka (`payload_crypto.py:196`):**
  * Dalam program [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L128-L200), kode aplikasi kita menulis langsung: validasi `K_master`, kompresi/dekompresi `zlib` (`level=6`), pembangkitan `Salt 16B` & `IV 12B` (`os.urandom`), penurunan `K_file`, validasi panjang minimal `44 byte`, pemotongan *offset* byte, serta **memanggil `AESGCM(k_file).encrypt(...)` dan `AESGCM(k_file).decrypt(...)` dari pustaka Python `cryptography`**.
  * Oleh sebab itu, **Flowchart 2 dan Flowchart 3 di bawah ini menampilkan diagram mekanisme internal AES-128-GCM (`Counter 0..4..N`, `E_K` 10 putaran, `+ XOR`, `H`, `mult_H`/`GHASH`, dan `0 || len(C)`) sebagai model cara kerja teoretis standar algoritma AES-GCM menurut rujukan Dworkin (2007 — NIST SP 800-38D) dan McGrew & Viega (2004)** yang mendasari pustaka `AESGCM` — **bukan klaim bahwa program mengkodekan blok-blok tersebut secara manual, dan bukan klaim urutan eksekusi internal baris demi baris di dalam pustaka `AESGCM.decrypt`**.
  * Hal yang **dapat dipastikan langsung dari kode program** saat dekripsi (`payload_crypto.py#L196-L212`) adalah: ketika verifikasi autentikasi di `AESGCM.decrypt` gagal, pustaka memunculkan `InvalidTag`, lalu fungsi `decrypt_payload_aes128` menangkapnya menjadi `IntegrityVerificationError` **sehingga tidak ada satu byte pun data hasil dekripsi yang diteruskan ke tahap `zlib.decompress` maupun dikembalikan kepada pemanggil (*fail-closed*)**.

* **Pemisahan Rancangan Tambahan Aplikasi NetBackup vs Standar Algoritma AES-GCM:**
  * **Rancangan pembungkus aplikasi NetBackup ([`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py)):** kompresi `zlib` level 6 sebelum enkripsi, pembangkitan `Salt` 16 byte, penurunan kunci per berkas `K_file = SHA-256(K_master || Salt)[0..15]`, dan kemasan biner 44 byte (`Salt 16B || IV 12B || Ciphertext || Tag GCM 16B`). Bagian ini merupakan rancangan aplikasi yang membungkus AES-GCM, bukan syarat wajib standar AES-GCM.
  * **Mekanisme standar algoritma AES-128-GCM (NIST SP 800-38D / Dworkin, 2007):** menerima kunci simetris 128-bit (`K_file`), `IV` 12 byte, data masukan (`P_comp`), dan `AAD` (`None`), lalu memproses blok memakai **Counter (`Counter 0..N`, `E_K`, `XOR`)** serta autentikasi **GHASH (`mult_H`)** untuk menghasilkan dan memverifikasi **Tag GCM (16 byte)**.

###### Flowchart 2 — Ilustrasi Cara Kerja Enkripsi AES-128-GCM (`encrypt_payload_aes128` + Model Teoretis NIST SP 800-38D)

*(Fungsi `encrypt_payload_aes128` menerima masukan **`raw_bytes`** dan menjalankan kompresi `zlib` level 6 di dalamnya sebelum memanggil `AESGCM.encrypt`. Penamaan waktu pada `benchmark_crypto_test.py` untuk `encrypt_payload` mencakup seluruh alur ini, bukan waktu AES murni.)*

```mermaid
flowchart TD
    Start(["Mulai: encrypt_payload_aes128"]) --> InKey["Input 1: Bahan Kunci K_master\n(Aplikasi: dari master_password DB + APP_SECRET .env di luar S3;\nUji Lokal: dari BACKUP_MASTER_KEY .env)"]
    InKey --> ChkKey{"Apakah K_master Valid\n(Tidak Kosong)?"}
    ChkKey -- "TIDAK" --> ErrKey["HENTIKAN (Fail-Closed)\nLempar EncryptionError"]
    ChkKey -- "YA" --> InRaw["Input 2: Terima Byte Konfigurasi Asli (raw_bytes)"]

    InRaw --> Comp["1. Kompresi di Dalam Fungsi [Rancangan Aplikasi]:\nP_comp = zlib.compress(raw_bytes, level=6)"]
    Comp --> PrepKey["2. Bangkitkan Salt Acak 16B & Turunkan K_file [Rancangan Aplikasi]:\nK_file = SHA-256(K_master || Salt)[0..15]"]
    PrepKey --> PrepIV["3. Bangkitkan IV Acak 12 Byte (os.urandom(12))\n(Standar 96-bit NIST SP 800-38D)"]

    Comp -. "Serahkan P_comp utuh" .-> LibCall
    PrepIV --> LibCall["4. Panggil Pustaka AESGCM(K_file).encrypt(IV, P_comp, None)\n[Mekanisme Standar AES-GCM NIST SP 800-38D di Dalam Pustaka:]"]

    LibCall --> C0["Counter 0 = IV || 0x00000001"]
    C0 --> EK0(["E_K: AES-128\n(10 Putaran, K_file)"])

    C0 --> Incr1(["incr (+1)"]) --> C1["Counter 1"]
    C1 --> Incr2(["incr (+1)"]) --> C2["Counter 2"]
    C2 --> Incr3(["incr (+1)"]) --> C3["Counter 3"]
    C3 --> Incr4(["incr (+1)"]) --> C4["Counter 4"]
    C4 -. "Jika Data > 64 Byte:\nLanjut incr hingga Counter N" .-> NoteEnc["... Berlanjut ke Blok P_5 .. P_N"]

    C1 --> EK1(["E_K (10 Putaran)"])
    C2 --> EK2(["E_K (10 Putaran)"])
    C3 --> EK3(["E_K (10 Putaran)"])
    C4 --> EK4(["E_K (10 Putaran)"])

    LibCall --> P1["Blok Data P_1"] --> X1(("+ XOR"))
    EK1 --> X1 --> CT1["Ciphertext 1 (C_1)"]

    LibCall --> P2["Blok Data P_2"] --> X2(("+ XOR"))
    EK2 --> X2 --> CT2["Ciphertext 2 (C_2)"]

    LibCall --> P3["Blok Data P_3"] --> X3(("+ XOR"))
    EK3 --> X3 --> CT3["Ciphertext 3 (C_3)"]

    LibCall --> P4["Blok Data P_4"] --> X4(("+ XOR"))
    EK4 --> X4 --> CT4["Ciphertext 4 (C_4)"]

    CT1 --> M1(["mult_H (GHASH)"])
    M1 --> XG2(("+ XOR"))
    CT2 --> XG2 --> M2(["mult_H"])
    M2 --> XG3(("+ XOR"))
    CT3 --> XG3 --> M3(["mult_H"])
    M3 --> XG4(("+ XOR"))
    CT4 --> XG4 --> M4(["mult_H"])

    M4 --> XGL(("+ XOR"))
    LEN["Panjang Data:\n0 || len(C) (AAD = None)"] --> XGL --> ML(["mult_H"])

    EK0 --> XGT(("+ XOR"))
    ML --> XGT --> TAG["Tag Autentikasi GCM\n(16 Byte)"]

    CT4 --> Pack["5. Kemas Paket Biner S3 [Rancangan Aplikasi, +44B Tetap]:\nSalt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)\n-> Lapis Log 1: SEC_PAYLOAD_ENCRYPT_SUCCESS"]
    TAG --> Pack
    Pack --> Finish(["Selesai: Dikembalikan ke S3Service untuk Diunggah ke Ceph RGW"])
```

* **Penjelasan Komponen Flowchart 2 (Enkripsi — Cara Pembentukan, Rumus, Letak Simpan, & Fungsi):**
  1. **`Input 1: Bahan Kunci (K_master, 16 Byte / 128-bit)` & Pengecekan Validitas:**
     * *Cara pembentukan & rumus ([`_resolve_master_key`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L41-L77)):*
       * **Pada alur aplikasi (`S3Service.put_config_object`):** `APP_SECRET` (`.env`) membuka `master_key_encrypted` (`storage_repositories` PostgreSQL) menjadi `master_password`, lalu `_resolve_master_key` menurunkannya di RAM `ceph03` dengan rumus $\text{K\_master} = \text{SHA-256}(\text{master\_password})_{[0..15]}$ (16 byte).
       * **Pada skrip uji lokal (`benchmark_crypto_test.py`):** bahan kunci diambil dari `BACKUP_MASTER_KEY` di `.env` dan dinormalkan menjadi 16 byte oleh fungsi `_resolve_master_key` yang sama (jika hex 32 karakter langsung didekodekan ke 16 byte; jika passphrase panjang bebas dihitung `SHA-256` lalu diambil 16 byte pertama).
     * *Letak simpan & fungsi:* Hanya berada sementara di RAM `ceph03` saat proses berlangsung dan **tidak disimpan sebagai kunci di dalam bucket data backup**. Bila bahan kunci kosong atau tipe datanya salah, proses berhenti (*fail-closed*) dengan `EncryptionError`.
  2. **`Input 2: Data Asli (raw_bytes)` $\to$ `zlib.compress` $\to$ `P_comp` (Masukan Utuh ke `AESGCM.encrypt`):**
     * *Cara pembentukan & rumus:* Fungsi `encrypt_payload_aes128` menerima **`raw_bytes`** (teks konfigurasi asli dalam bentuk byte di RAM `ceph03`), lalu menjalankan `P_comp = zlib.compress(raw_bytes, level=6)` (kompresi DEFLATE RFC 1950 dengan level `6` dan checksum footer Adler-32) dan menyerahkan **`P_comp` secara utuh** ke pustaka **`AESGCM.encrypt`**. Di dalam ilustrasi internal model algoritma AES-GCM (`NIST SP 800-38D`), data masukan `P_comp` tersebut diproses dalam blok **16 byte** (`P_1..P_4 ... P_N`) tanpa penambahan byte pengganjal (*tanpa padding* pada blok terakhir karena mode CTR memotong aliran kunci sesuai sisa panjang byte).
  3. **`Salt` (16 Byte) & Kunci Khusus Berkas (`K_file` — 16 Byte / 128-bit) *[Rancangan Tambahan Aplikasi]*:**
     * *Cara pembentukan & rumus:* `Salt` dibangkitkan secara acak oleh generator kriptografis kernel Linux (`os.urandom(16)`, ruang $2^{128}$) lalu ditempel pada **byte `0..15`** paket S3. Setelah itu `derive_file_key` membentuk kunci kerja unik untuk berkas tersebut di RAM `ceph03` dengan rumus:
       $$\text{K\_file} = \text{SHA-256}(\text{K\_master} \parallel \text{Salt})_{[0..15]}$$
     * *Fungsi:* Agar meskipun `K_master` di tingkat repositori tetap, kunci kerja **`K_file`** yang masuk ke `AESGCM` berganti secara acak pada setiap enkripsi berkas. `Salt` disertakan terbuka di awal paket S3 agar saat dekripsi `K_file` yang sama dapat dibentuk ulang memakai `K_master` yang sah.
  4. **`IV` / Nonce (12 Byte) & `Counter 0` s.d. `Counter N` *[Standar AES-GCM NIST SP 800-38D]*:**
     * *Cara pembentukan & rumus:* `IV` dibangkitkan melalui `os.urandom(12)` (96-bit, panjang rekomendasi standar NIST SP 800-38D) dan disimpan pada **byte `16..27`** paket S3. Di dalam `AESGCM.encrypt`, karena panjang `IV` tepat 12 byte, `Counter 0` ($J_0$) dibentuk langsung dengan rumus:
       $$\text{Counter}_0 = \text{IV} \parallel \text{0x00000001}$$
       Blok penghitung berikutnya dinaikkan pada 32-bit paling kanan ($\text{inc}_{32}$): `Counter 1 = IV || 0x00000002`, `Counter 2`, dan seterusnya hingga `Counter N`.
     * *Fungsi:* Menjamin berkas yang isinya identik tetap menghasilkan `Ciphertext` berbeda dan menjadi pengacak utama blok counter (`Counter 0` dipakai pada `Tag GCM`; `Counter 1..N` mengacak blok data `P_1..P_N`).
  5. **Model Teoretis Internal `AESGCM.encrypt` (`E_K`, `+ XOR`, `H`, `mult_H` / `GHASH`, `0 || len(C)`, `Tag GCM`):**
     * *Cara pembentukan & rumus:* Seluruh operasi di dalam `AESGCM(k_file).encrypt(iv, P_comp, None)` mengikuti spesifikasi **NIST SP 800-38D**:
       * **Enkripsi Counter (`Ciphertext`):** Setiap `Counter_i` ($i = 1..N$) diproses oleh fungsi maju AES-128 (`E_K`, 10 putaran memakai `K_file`) lalu di-`XOR`-kan ke blok data ($C_i = P_i \oplus E_{\text{K\_file}}(\text{Counter}_i)$), menghasilkan **`Ciphertext`** pada **byte `28..akhir-17`**.
       * **Subkey & Rantai GHASH (`Tag GCM`):** Subkey autentikasi dibentuk dari blok nol $H = E_{\text{K\_file}}(0^{128})$. Karena `AAD = None` (panjang 0), rantai akumulator di medan Galois $GF(2^{128})$ dimulai dari $Y_0 = 0^{128}$, dikalikan berantai $Y_i = (Y_{i-1} \oplus C_i) \cdot H$, ditambah blok panjang data 128-bit ($\text{len}_{\text{bit}}(\text{AAD}) \parallel \text{len}_{\text{bit}}(C)$) menghasilkan $\text{GHASH}$, lalu di-`XOR`-kan dengan enkripsi `Counter 0`:
         $$\text{Tag} = \text{GHASH} \oplus E_{\text{K\_file}}(\text{Counter}_0)$$
     * *Fungsi:* Menghasilkan **`Ciphertext`** yang tidak terbaca serta **`Tag GCM` (16 byte)** di akhir paket S3 sebagai bukti keaslian isi dan kunci.
  6. **Paket Biner Final S3 (+44 Byte Tetap) *[Rancangan Kemasan Aplikasi]*:**
     * *Rumus penggabungan & letak simpan:* `payload_crypto.py` menggabungkan `Salt (16B) || IV (12B) || Ciphertext || Tag GCM (16B)` (tambahan ukuran tetap **44 byte** di luar ukuran `P_comp`), mencatat event `SEC_PAYLOAD_ENCRYPT_SUCCESS` ke logger Python (`security_logging.py`), lalu menyerahkan paket ke `S3Service` untuk diunggah ke bucket **Ceph RGW**.

###### Flowchart 3 — Dekripsi & Verifikasi AES-128-GCM (`decrypt_payload_aes128` + Model Teoretis NIST SP 800-38D)

*(Catatan penting batas implementasi: kode di [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L196-L243) memanggil `AESGCM(k_file).decrypt(iv, ciphertext_and_tag, None)`. Gambar berikut menampilkan langkah nyata yang ditulis di kode aplikasi dan ilustrasi alur logis AEAD menurut **NIST SP 800-38D Algorithm 5** di dalam pustaka. Hal yang dipastikan program adalah apabila autentikasi gagal (`InvalidTag`), fungsi tidak meneruskan data terdekripsi ke tahap `zlib.decompress` maupun pemanggil.)*

```mermaid
flowchart TD
    DStart(["Mulai: decrypt_payload_aes128"]) --> DKey["Input 1: Bahan Kunci K_master\n(Aplikasi: dari master_password DB + APP_SECRET .env di luar S3;\nfallback manifest lama hanya untuk arsip historis; Uji: BACKUP_MASTER_KEY .env)"]
    DKey --> DChkKey{"Apakah K_master Valid\n(Tidak Kosong)?"}
    DChkKey -- "TIDAK" --> DErrKey["HENTIKAN (Fail-Closed)\nLempar DecryptionError"]
    DChkKey -- "YA" --> DData["Input 2: Terima Paket Objek dari Ceph RGW (data)"]

    DData --> DChkLen{"Apakah len(data) >= 44 Byte?\n(16B Salt + 12B IV + 16B Tag)"}
    DChkLen -- "TIDAK" --> DErrLen["HENTIKAN (Fail-Closed)\nLempar DecryptionError"]
    DChkLen -- "YA" --> DSplit["1. Pemotongan Paket oleh payload_crypto.py:\nSalt [0..15] | IV [16..27] | Ciphertext+Tag [28..akhir]"]

    DSplit --> DKfile["2. Hitung Ulang Kunci Berkas oleh payload_crypto.py:\nK_file = SHA-256(K_master || Salt)[0..15]"]

    DKfile --> LibDec["3. Panggil Pustaka AESGCM(K_file).decrypt(IV, Ciphertext+Tag, None)\n[Ilustrasi Alur Logis Model Teoretis NIST SP 800-38D Algorithm 5:]"]

    LibDec --> DC0["Counter 0 = IV || 0x00000001"]
    DC0 --> DEK0(["E_K (10 Putaran, K_file)"])

    LibDec --> DC1_txt["Ciphertext 1 (C_1)"] --> DM1(["mult_H (GHASH)"])
    LibDec --> DC2_txt["Ciphertext 2 (C_2)"] --> DXG2(("+ XOR"))
    LibDec --> DC3_txt["Ciphertext 3 (C_3)"] --> DXG3(("+ XOR"))
    LibDec --> DC4_txt["Ciphertext 4 (C_4)"] --> DXG4(("+ XOR"))

    DM1 --> DXG2 --> DM2(["mult_H"])
    DM2 --> DXG3 --> DM3(["mult_H"])
    DM3 --> DXG4 --> DM4(["mult_H"])

    DM4 --> DXGL(("+ XOR"))
    DLEN["Panjang Data: 0 || len(C) (AAD = None)"] --> DXGL --> DML(["mult_H"])

    DEK0 --> DXGT(("+ XOR"))
    DML --> DXGT --> DTagP["Hitung Tag Pembanding (T')"]

    LibDec --> DInc1(["incr (+1) dari Counter 0"]) --> DC1["Counter 1"]
    DC1 --> DInc2(["incr (+1)"]) --> DC2["Counter 2"]
    DC2 --> DInc3(["incr (+1)"]) --> DC3["Counter 3"]
    DC3 --> DInc4(["incr (+1)"]) --> DC4["Counter 4"]
    DC4 -. "Jika > 64 Byte:\nLanjut hingga Counter N" .-> DNoteMore["... Blok C_5 .. C_N"]

    DC1 --> DEK1(["E_K (10 Putaran)"]) --> DX1(("+ XOR"))
    DC1_txt --> DX1 --> DP1["Kandidat Blok P_1"]
    DC2 --> DEK2(["E_K (10 Putaran)"]) --> DX2(("+ XOR"))
    DC2_txt --> DX2 --> DP2["Kandidat Blok P_2"]
    DC3 --> DEK3(["E_K (10 Putaran)"]) --> DX3(("+ XOR"))
    DC3_txt --> DX3 --> DP3["Kandidat Blok P_3"]
    DC4 --> DEK4(["E_K (10 Putaran)"]) --> DX4(("+ XOR"))
    DC4_txt --> DX4 --> DP4["Kandidat Blok P_4"]

    DTagP --> DGate{"4. Batas Pasti Kode Program:\nApakah Autentikasi AESGCM.decrypt Lolos\n(T' == Tag Tersimpan T)?"}
    DSplit -. "Tag T [16B Akhir]" .-> DGate
    DP1 --> DGate
    DP2 --> DGate
    DP3 --> DGate
    DP4 --> DGate

    DGate -- "GAGAL (InvalidTag)" --> DReject["TOLAK & HENTIKAN (Fail-Closed):\nData Hasil Dekripsi TIDAK Diteruskan\nLapis Log 1: SEC_PAYLOAD_INTEGRITY_FAILED -> Lempar IntegrityVerificationError"]
    DGate -- "LOLOS" --> DDecomp["5. Kembalikan Data Terkompresi P_comp -> Jalankan zlib.decompress\n-> Lapis Log 1: SEC_PAYLOAD_DECRYPT_SUCCESS"]
    DDecomp --> DFinish(["Selesai: Dikembalikan ke Pemanggil untuk Cek object_sha256"])
```

* **Penjelasan Komponen Flowchart 3 (Dekripsi & Verifikasi — Pembentukan Ulang, Rumus, Batas Pustaka, & Fungsi):**
  1. **Langkah Nyata Pemotongan & Rekonstruksi Kunci di Kode Aplikasi (`payload_crypto.py`):** Fungsi `decrypt_payload_aes128` memvalidasi `K_master`, memeriksa panjang minimal paket $\ge 44$ byte (`16B Salt + 12B IV + 16B Tag`), memotong `Salt = data[0..15]`, `IV = data[16..27]`, dan `Ciphertext || Tag = data[28..akhir]`, lalu menghitung ulang kunci berkas dengan rumus yang sama: $\text{K\_file} = \text{SHA-256}(\text{K\_master} \parallel \text{Salt})_{[0..15]}$.
  2. **Pemanggilan Pustaka `AESGCM.decrypt` vs Ilustrasi Teoretis NIST SP 800-38D:** Seluruh proses pembentukan ulang `Counter 0 = IV || 0x00000001` hingga `Counter N`, pemulihan aliran kunci via `E_K(Counter_i)`, pembukaan blok $P_i = C_i \oplus E_{\text{K\_file}}(\text{Counter}_i)$, serta perhitungan ulang Tag pembanding **`T'`** ($T' = \text{GHASH} \oplus E_{\text{K\_file}}(\text{Counter}_0)$ via rantai `mult_H`) ditangani oleh pustaka **`AESGCM(k_file).decrypt`** sesuai spesifikasi teoretis **NIST SP 800-38D Algorithm 5**. Program tidak menyatakan ataupun bergantung pada asumsi urutan baris internal C/OpenSSL mengenai kapan `Counter` dihitung terhadap pengecekan `T' == T`.
  3. **Jaminan Perilaku *Fail-Closed* Kode Program (`InvalidTag`):** Yang dijamin oleh pemanggilan [`payload_crypto.py#L197-L212`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L197-L212) adalah apabila verifikasi Tag gagal (`T' != T`, baik karena isi paket diubah ataupun kunci salah), pustaka memunculkan `InvalidTag`; fungsi segera mencatat `SEC_PAYLOAD_INTEGRITY_FAILED` (`security_logging.py`) dan melempar **`IntegrityVerificationError`** sehingga **data tidak pernah diteruskan ke tahap `zlib.decompress` maupun ke pemanggil**.
  4. **Dekompresi `zlib` & Tahap Setelah Dekripsi:** Jika autentikasi di `AESGCM.decrypt` berhasil, `decrypt_payload_aes128` menjalankan `zlib.decompress` (memulihkan `P_comp` kembali ke `raw_bytes` serta memverifikasi checksum internal stream DEFLATE), mencatat `SEC_PAYLOAD_DECRYPT_SUCCESS` (`security_logging.py`), lalu mengembalikan byte konfigurasi ke pemanggil (`S3Service`, lalu endpoint `/snapshots/{id}/download`) untuk pencocokan **`object_sha256`** terhadap database PostgreSQL.

##### 3. Ringkasan Asal, Lokasi Penyimpanan, dan Fungsi Setiap Komponen

| Komponen | Asal Pembuatan & Rumus Pembentukan | Lokasi Penyimpanan | Fungsi Utama & Batas Implementasi |
| :--- | :--- | :--- | :--- |
| **`Plaintext` (`raw_bytes`)** | Diambil NetBackup dari perangkat jaringan via SSH (`Port 22`), lalu `collected.text.encode(encoding)` | RAM `ceph03` (saat proses berjalan) | Teks konfigurasi jaringan asli yang dicadangkan dan diamankan |
| **`object_sha256`** | Dihitung sebelum kompresi: `hashlib.sha256(raw_bytes).hexdigest()` | PostgreSQL (`config_objects`) di `ceph03` | Pembanding integritas biner penuh pasca-dekripsi pada tahap `VERIFYING` dan saat unduh (**Gerbang 2**) |
| **`content_sha256`** | Dihitung sebelum kompresi dari teks ternormalisasi: `hashlib.sha256(normalized.encode("utf-8")).hexdigest()` | PostgreSQL (`backup_jobs` & `config_objects`) | Mendeteksi perubahan konfigurasi (*deduplication*) serta menamai path `s3_key` di Ceph RGW |
| **Data Terkompresi (`P_comp`)** | `zlib.compress(raw_bytes, level=6)` (DEFLATE RFC 1950 + Adler-32) | RAM `ceph03` (saat proses berjalan) | Mengurangi ukuran berkas teks sebelum dienkripsi (dilakukan sebelum `AESGCM.encrypt`) |
| **`K_master` (16 Byte / 128-bit)** | **Aplikasi:** `APP_SECRET` (`.env`) membuka `master_key_encrypted` DB menjadi `master_password`, lalu `_resolve_master_key` membentuk $\text{SHA-256}(\text{master\_password})_{[0..15]}$ (tersedia fallback manifest lama hanya untuk baca arsip historis). **Uji Lokal:** dari `BACKUP_MASTER_KEY` `.env`. | Server `ceph03` saja (di luar bucket S3); **tidak disimpan bersama objek backup** | Bahan kunci rahasia yang diturunkan menjadi `K_file` di RAM `ceph03` |
| **`Salt` (16 Byte)** | Angka acak kriptografis `os.urandom(16)` di `ceph03` | Awal paket file di **Ceph RGW** (`byte 0..15`) | Parameter acak publik agar tiap berkas menghasilkan `K_file` baru saat enkripsi, dan dibaca ulang saat dekripsi |
| **`K_file` (16 Byte / 128-bit)** | $\text{SHA-256}(\text{K\_master} \parallel \text{Salt})_{[0..15]}$ oleh `derive_file_key` | RAM `ceph03` saja | Kunci aktif 128-bit per berkas yang diteruskan ke `AESGCM(K_file)` |
| **`IV` (12 Byte / 96-bit)** | Angka acak kriptografis `os.urandom(12)` di `ceph03` | Paket file di **Ceph RGW** (`byte 16..27`) | Nonce publik pembentuk `Counter 0 = IV \|\| 0x00000001` agar objek identik menghasilkan ciphertext berbeda dan dapat dibuka kembali saat dekripsi |
| **`Counter 0..N`, `E_K`, `H`, `GHASH`** | Model teoretis internal **NIST SP 800-38D** di pustaka `AESGCM`: `Counter_i = inc_32(Counter_{i-1})`, $H = E_K(0^{128})$, $Y_i = (Y_{i-1} \oplus C_i)\cdot H$ | RAM `ceph03` (internal pustaka) | Membentuk aliran kunci AES-128 (10 putaran) untuk $C_i = P_i \oplus E_K(\text{Counter}_i)$ serta rantai autentikasi GHASH (`AAD = None`) |
| **`Ciphertext` (`C_1..C_N`)** | Keluaran `AESGCM.encrypt`: $P_i \oplus E_{\text{K\_file}}(\text{Counter}_i)$ | Tengah paket file di **Ceph RGW** (`byte 28..-17`) | Data konfigurasi terenkripsi berukuran sama dengan `P_comp` (tanpa padding blok) |
| **`Tag GCM` / `T'` (16 Byte)** | $\text{Tag} = \text{GHASH} \oplus E_{\text{K\_file}}(\text{Counter}_0)$ | 16 byte terakhir paket file di **Ceph RGW** | Mendeteksi modifikasi data maupun kunci salah; bila gagal, fungsi melempar `IntegrityVerificationError` tanpa meneruskan output |
| **Paket Final S3 (+44 Byte)** | Penggabungan `Salt \|\| IV \|\| Ciphertext \|\| Tag GCM` (`M + 44 byte`) di `payload_crypto.py` | Bucket **Ceph RGW** (`ceph01..03`) | Format berkas biner lengkap yang memuat data terenkripsi beserta `Salt`, `IV`, dan `Tag` agar dapat didekripsi ulang tanpa menyimpan parameter per file di DB |

#### C. Matriks Tahapan Metode Penelitian (5 Kolom: Tahap, Proses, Luaran, Indikator Ketercapaian, & Hasil Diharapkan — Mengacu Hal. 40 Poin 3)

| Tahap Penelitian | Proses | Luaran | Indikator Ketercapaian *(Rancangan & Implementasi)* | Hasil yang Diharapkan *(untuk Diuji pada BAB IV)* |
| :--- | :--- | :--- | :--- | :--- |
| **1. Analisis Alur Backup/Restore Eksisting** | Memetakan mekanisme pengambilan konfigurasi SSH serta pengiriman berkas polos ke Ceph RGW pada NetBackup eksisting. | Identifikasi celah penyimpanan *plaintext* pada Ceph RGW dan pemetaan titik integrasi `S3Service` + `payload_crypto.py`. | Terpetakannya batas perlindungan di `ceph03`, alur kunci (`storage_repositories.master_key_encrypted` + `APP_SECRET` $\to$ `K_master` di luar S3), dan verifikasi pasca-unduh. | Rancangan penguatan berjalan selaras dengan penarikan SSH & jadwal eksisting. |
| **2. Perancangan Pengamanan AES-128-GCM** | Merancang topologi (`ceph03` + proxy `10.11.50.0/24`), alur backup/unduh, parameter AES-128-GCM (`Salt 16B`, `IV 12B`, `Tag 16B`), dan verifikasi `object_sha256`. | Diagram topologi, flowchart, batas kode vs teori NIST SP 800-38D, serta pemisahan rancangan pembungkus aplikasi vs standar AES-GCM. | Spesifikasi pada BAB III selaras dengan arsitektur NetBackup dan kedua rumusan masalah. | Desain pengamanan berkas S3 siap diimplementasikan ke modul kode. |
| **3. Implementasi Pengamanan pada NetBackup** | Menerapkan dan mengintegrasikan modul [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py), [`manifest_crypto.py`](file:///opt/network-backup/backend/app/crypto/manifest_crypto.py), [`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py), [`storage_repository_service.py`](file:///opt/network-backup/backend/app/services/storage_repository_service.py), verifikasi `VERIFYING` di [`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py), penolakan unduhan di [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py), dan pengujian unit kode. | Kode modul kriptografi + integrasi layanan berjalan pada container `api`/`worker` dan lulus verifikasi unit test modul terkait (`test_crypto_standalone.py`, `test_storage_repository.py`, `test_review_hardening_items.py`, `test_security.py`). | Fungsi `encrypt_payload_aes128` dan `decrypt_payload_aes128` terpasang aktif pada alur unggah/unduh `S3Service`, membentuk kunci di luar S3 dari `master_password` + `Salt`, serta seluruh unit test terkait lolos tanpa regresi terhadap arsip lama. | Aplikasi NetBackup terpasang dengan pengamanan AES-128-GCM siap diuji pada bucket `gcm-test` dan dipantau 14 hari. |
| **4. Pengujian Terkontrol Keamanan (`UJI-01` s.d. `UJI-04`)** | Menjalankan jendela pengujian bucket terpisah `gcm-test` via UI NetBackup, inspeksi raw object `boto3`, manipulasi byte ke-35 (`^= 0xFF`), dan uji kunci salah di [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py). | Bukti objek biner Ceph S3 + pasangan pembanding plaintext versi awal, hasil `sha256sum`, log `RESTORE_DOWNLOAD_SUCCESS` dan `CRYPTO_HMAC_INTEGRITY_TAMPER`, serta penolakan kunci salah. | Seluruh kriteria keberhasilan `UJI-01` s.d. `UJI-04` terpenuhi tanpa mengubah berkas produksi di bucket `network-backup`. | Terbukti objek tersimpan terenkripsi dan pemulihan menolak data rusak atau kunci salah secara *fail-closed*. |
| **5. Pengukuran Kinerja Pendukung (`Tabel 3.4b`)** | Mengukur ukuran sebelum/sesudah kompresi dan enkripsi, rata-rata waktu 100 siklus per sampel, serta penggunaan CPU melalui [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py). | Catatan data pendukung ukuran (`raw_bytes`, `zlib`, `+44B`), `%` perubahan per sampel, rata-rata waktu (`zlib.compress`, `encrypt_payload`, `decrypt_payload`), dan CPU/siklus. | Pengukuran berjalan pada sampel representatif dengan pemisahan keterangan bahwa waktu enkripsi/dekripsi mencakup alur gabungan `zlib` + logging. | Data efisiensi waktu, ukuran, dan sumber daya server tersedia untuk menjawab Rumusan Masalah #2. |
| **6. Pengamatan Jaringan Internet Publik 14 Hari (`UJI-05`)** | Setelah implementasi final terpasang di `ceph03`, mengamati trafik internet nyata selama 14 hari ($336\text{ jam}$) via Nginx (ekspor harian ke host) dan `system_audit_logs`, serta memeriksa keutuhan objek hari ke-0 vs ke-14. | Rekapitulasi `Tabel 3.4c` (terpisah: *Uji mandiri*, *Aktivitas eksternal*, *Serangan teridentifikasi* berbasis bukti `endpoint`/`details`) dan `Tabel 3.4d` (verifikasi `object_sha256` & `ETag`). | Seluruh kriteria keberhasilan `UJI-05` (kelengkapan log 14 tanggal, uji deteksi terkontrol, respons tercatat, nol restore eksternal, dan keutuhan objek hari ke-14) terpenuhi. | Bukti observasi internet nyata untuk memenuhi indikator `2.17 d.3` pada BAB IV. |
| **7. Evaluasi Hasil & Kesimpulan** | Menganalisis seluruh bukti keamanan (`UJI-01` s.d. `UJI-05`), data kinerja pendukung (`Tabel 3.4b`), dan keterbatasan sistem. | Pembahasan lengkap serta kesimpulan yang menjawab kedua rumusan masalah BAB I. | Seluruh indikator kelulusan Topik Security (hal. 30) dan keterkaitan rumusan masalah dievaluasi objektif di BAB IV. | Laporan tervalidasi siap didemokan dan dipertanggungjawabkan pada sidang TA. |

---

### Subbab 3.4 Rancangan Pengujian
* **Ketentuan Panduan:** Selaras 1-on-1 dengan BAB IV dan memenuhi syarat pengujian internet publik minimal 14 hari (`2.17 d.3`). Pengujian dibuat ringkas dan langsung tertuju pada pembuktian keamanan enkripsi–dekripsi objek Ceph S3 serta catatan kinerja pendukung tanpa memperumit skenario.
* **Prinsip Pelaksanaan Tanpa Halaman UI Baru:** Karena kunci repositori dikelola otomatis oleh sistem dan aplikasi tidak menambah halaman antarmuka khusus pengujian, seluruh pengetesan terkontrol (`UJI-01` s.d. `UJI-04`) dijalankan menggunakan **UI NetBackup eksisting** (dengan bucket uji terpisah `gcm-test`), **inspeksi objek mentah di Ceph S3**, serta **eksekusi skrip dan CLI Python di terminal**.

#### A. Keterkaitan Pengujian dengan Rumusan Masalah (`BAB I.md`) & Sumber Bukti Pengujian

##### 1. Pemetaan Rumusan Masalah BAB I ke Skenario Uji
Berdasarkan **Subbab 1.2 `BAB I.md`**, penelitian ini menjawab dua rumusan masalah:
* **Rumusan Masalah #1:** *"Bagaimana menerapkan AES-128-GCM untuk mengamankan file backup konfigurasi perangkat jaringan sebelum disimpan pada S3-compatible storage dan memeriksa keutuhannya pada saat dipulihkan melalui aplikasi NetBackup di PT Lucky Mom Indonesia?"*
  * **Dipetakan ke:** **`UJI-01`** (penerapan enkripsi sebelum simpan di S3 & pembanding awal), **`UJI-02`** (alur dekripsi + verifikasi keutuhan `object_sha256` saat pemulihan), **`UJI-03` & `UJI-04`** (penghentian pemulihan saat integritas atau kunci tidak cocok), serta **`Tabel 3.4d`** pada `UJI-05` (keutuhan objek selama 14 hari).
* **Rumusan Masalah #2:** *"Bagaimana efektivitas keamanan dan kinerja alur backup setelah penerapan AES-128-GCM ditinjau dari aspek kerahasiaan data, validasi keutuhan file, serta efisiensi waktu proses, ukuran file, dan penggunaan sumber daya server?"*
  * **Dipetakan ke:** **`UJI-01`** (kerahasiaan objek), **`UJI-02`, `UJI-03`, `UJI-04`** (efektivitas validasi keutuhan & penolakan kunci salah), **`Tabel 3.4b`** (efisiensi waktu proses, ukuran file, dan penggunaan CPU), serta **`UJI-05` / `Tabel 3.4c`** (efektivitas ketahanan layanan web/API publik selama 14 hari).

##### 2. Sumber Bukti Pengujian (Pencatatan Log 2 Lapis Sesuai Kode Aktual)
Setiap skenario uji mengambil bukti terstruktur dari dua lapisan pencatatan log yang benar-benar ada di aplikasi:
* **Lapis 1 — Logger Keamanan Terstruktur Python ([`security_logging.py`](file:///opt/network-backup/backend/app/core/security_logging.py)):**
  * Pada **enkripsi** (`encrypt_payload_aes128`, [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L130)): event `SEC_PAYLOAD_ENCRYPT_SUCCESS` dicatat ke logger `"security"` di akhir fungsi enkripsi sebelum paket diunggah ke Ceph S3.
  * Pada **dekripsi** (`decrypt_payload_aes128`, [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L202-L232)): jika `AESGCM.decrypt` memunculkan `InvalidTag`, dicatat `SEC_PAYLOAD_INTEGRITY_FAILED` lalu dilempar `IntegrityVerificationError`. Bila `AESGCM.decrypt` dan `zlib.decompress` berhasil, `SEC_PAYLOAD_DECRYPT_SUCCESS` dicatat sebelum fungsi pemanggil mencocokkan `object_sha256`.
* **Lapis 2 — Tabel PostgreSQL `system_audit_logs` (`AuditLogService.record_event_standalone`):**
  * Pada **alur Backup** ([`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py#L879)): event `BACKUP_SUCCESS` (atau `BACKUP_FAILED_*`) ditulis ke `system_audit_logs` di akhir job setelah unggah Ceph S3, tahap `VERIFYING`, dan pembuatan `Snapshot` selesai.
  * Pada **alur Unduh / *Restore*** ([`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L234-L295)): apabila dekripsi gagal pada `s3_service.get_config_object`, dicatat `CRYPTO_HMAC_INTEGRITY_TAMPER` atau `PAYLOAD_DECRYPTION_FAILED` ke `system_audit_logs`. Bila dekripsi lolos lalu pengecekan `object_sha256` gagal (`OBJECT_CHECKSUM_MISMATCH`), endpoint mencatat error ke logger aplikasi (`logger.error`) dan menolak HTTP `500` *(tanpa baris `system_audit_logs` khusus)*. Event **`RESTORE_DOWNLOAD_SUCCESS`** baru ditulis ke `system_audit_logs` setelah `object_sha256` cocok sebelum berkas dikirim ke Administrator.
  * Pada **Inspeksi HTTP/API Publik (`UJI-05`)**: [`security_middleware.py`](file:///opt/network-backup/backend/app/core/security_middleware.py#L90-L212) mencatat event seperti `SCANNER_PROBING`, `SQLI_ATTEMPT` (blokir HTTP `400`), `XSS_ATTEMPT` (blokir HTTP `400`), `PATH_TRAVERSAL_ATTEMPT` (blokir HTTP `403`), `ACCESS_DENIED_403`, `SUSPICIOUS_PATH_PROBE` (HTTP `404`), dan `PATH_NOT_FOUND_404` ke `system_audit_logs` lengkap dengan kolom `endpoint`, `source_ip`, `user_agent`, dan `details` (`JSONB`).

#### B. Prosedur Bucket Uji, Langkah `UJI-03`, Kriteria Keberhasilan, & Tabel 5 Skenario Utama

##### 1. Prosedur Jendela Pengujian Bucket `gcm-test` (`UJI-01` s.d. `UJI-04`)
Aplikasi NetBackup hanya mengizinkan **satu repositori aktif** dalam satu waktu (`uq_storage_repositories_single_active`). Oleh karena itu, pengujian `UJI-01` s.d. `UJI-04` dijalankan dalam satu jendela pengujian khusus **`[Tanggal ..., pukul ... s.d. ... WIB]`** dengan urutan sebagai berikut:
1. **Menonaktifkan backup terjadwal sementara:** menghentikan layanan penjadwal **Celery Beat** (`docker compose stop beat`) agar tidak ada tugas backup produksi terjadwal yang berjalan selama jendela uji.
2. **Mengaktifkan repositori `gcm-test`:** masuk ke menu **`S3 Storage Management`** dan mengaktifkan repositori `gcm-test` (sistem otomatis mengarsipkan pengaturan perangkat milik repositori produksi sebelumnya).
3. **Menjalankan rangkaian pengujian (`UJI-01` s.d. `UJI-04`)** beserta pengambilan bukti screenshot.
4. **Mengaktifkan kembali repositori produksi (`network-backup`)** melalui menu **`S3 Storage Management`**.
5. **Menyalakan lagi layanan backup terjadwal:** menjalankan kembali Celery Beat (`docker compose start beat`).

*(Catatan operasional: snapshot hasil pengujian `gcm-test` hanya dapat diunduh selama `gcm-test` menjadi repositori aktif, karena apabila repositori aktif telah dikembalikan ke produksi, endpoint unduhan menolak akses dengan status HTTP `409` berkode **`REPOSITORY_MISMATCH`**.)*

##### 2. Langkah Manipulasi `UJI-03` & Catatan Penamaan Event Audit
* **Langkah teknis `UJI-03`:** Objek uji hasil `UJI-01` diunduh langsung dari bucket `gcm-test` menggunakan skrip **Python `boto3` melalui container `api`** (`docker compose exec -T api python -c ...`, memakai CA `ceph-s3.crt` yang sama dengan `S3Service`). Byte pada indeks ke-35 (yang terletak di bagian *ciphertext*, yakni mulai byte ke-28 dan seterusnya) dibalik seluruh 8 bit-nya memakai operasi **`^= 0xFF`**. Objek yang telah dimodifikasi tersebut lalu diunggah kembali ke bucket `gcm-test` menimpa **`s3_key` yang sama**, kemudian tombol **`Download`** ditekan pada modal `Download Archives` di UI NetBackup. Nilai **`SHA-256` objek S3 sebelum dan sesudah dimanipulasi** dicatat sebagai bukti bahwa biner objek di S3 memang telah berubah. *(Selain uji UI tersebut, skenario lokal di [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L132-L147) juga membalik byte indeks ke-35 via `tampered_bytes[35] ^= 0xFF`.)*
* **Catatan konsistensi penamaan kode audit (`Hal. 43 Poin 9`):** Pada kode aktual [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py#L238), `event_type` bernama **`CRYPTO_HMAC_INTEGRITY_TAMPER`** digunakan untuk mencatat kegagalan autentikasi **Tag GCM AES-128-GCM** ketika `s3_service.get_config_object` mendeteksi kerusakan/manipulasi payload. Penamaan tersebut berasal dari konvensi *legacy* skema log audit dan dipertahankan pada kode agar rekaman log historis tetap konsisten.

##### 3. Kriteria Keberhasilan Per Pengujian (`UJI-01` s.d. `UJI-05`)
* **`UJI-01`:** 64 byte awal objek mentah di bucket Ceph S3 tidak memuat teks konfigurasi yang terbaca sebagai *plaintext*, dan ukuran objek S3 sama persis dengan $\text{len}(P_{\text{comp}}) + 44\text{ byte}$ (`16B Salt + 12B IV + 16B Tag GCM`).
  * *Cara memperoleh `len(P_comp)` & bukti kondisi versi awal:* Nilai `len(P_comp)` diperoleh dengan menjalankan `zlib.compress(raw_bytes, level=6)` pada berkas hasil unduhan `UJI-02` di dalam container `api` (yang memakai versi pustaka `zlib` yang sama dengan aplikasi), lalu hasilnya ditambah `44 byte` dan dibandingkan dengan `ContentLength` objek dari `boto3` `head_object` (karena `config_objects.size_bytes` di DB menyimpan ukuran `raw_bytes`, bukan `len(P_comp)`). Sebagai bukti kondisi versi awal, satu objek *plaintext* lama (`[KONFIRMASI: s3_key objek pra-pembaruan yang masih tersimpan di S3 atau salinan baseline pra-enkripsi sebelum penguatan]`) dibaca dengan cara yang sama dan ditampilkan berdampingan dengan objek terenkripsi hasil `UJI-01`.
* **`UJI-02`:** keluaran `sha256sum` berkas konfigurasi hasil unduhan sama persis dengan `object_sha256` di PostgreSQL, dan tercatat baris **`RESTORE_DOWNLOAD_SUCCESS`** pada `system_audit_logs`.
* **`UJI-03`:** endpoint mengembalikan respons **HTTP `500`** berkode **`INTEGRITY_VERIFICATION_FAILED`**, tercatat baris **`CRYPTO_HMAC_INTEGRITY_TAMPER`** (`CRITICAL`) pada `system_audit_logs`, dan tidak ada berkas konfigurasi yang diterima Administrator.
* **`UJI-04`:** fungsi `decrypt_payload_aes128` memunculkan **`IntegrityVerificationError`** (*fail-closed*) tanpa mengeluarkan satu byte pun teks konfigurasi (serta pada uji opsional *Unlock* bucket `gcm-test` memakai `Master Password` salah di `S3 Storage Management`, muncul penolakan HTTP `400 INVALID_REPO_PASSWORD`).
* **`UJI-05`:**
  1. Log akses Nginx (hasil ekspor harian) dan `system_audit_logs` tersedia lengkap untuk **14 tanggal berturut-turut**, tanpa tanggal yang hilang.
  2. Uji deteksi terkontrol dari IP peneliti (satu permintaan berpola SQL injection ke rute `/api/` dan satu permintaan ke path sensitif) tercatat sebagai **`SQLI_ATTEMPT`** dengan HTTP **`400`** dan sebagai **`SUSPICIOUS_PATH_PROBE`**.
  3. Setiap kejadian pada tingkat **"Serangan teridentifikasi"** memiliki respons sistem yang tercatat.
  4. **Tidak ada** event **`RESTORE_DOWNLOAD_SUCCESS`** yang berasal dari **IP eksternal**.
  5. Seluruh objek pada **`Tabel 3.4d`** lolos pencocokan `object_sha256` dan `ETag` pada hari ke-14.

##### 4. Tabel 3.4a Rancangan 5 Pengujian Inti Penelitian

| ID Uji | Pengujian | Cara Eksekusi & Objek yang Diuji | Tujuan & Kriteria Rancangan yang Diperiksa | Bukti Nyata yang Ditampilkan di BAB IV | Hasil Aktual *(Diisi BAB IV)* | Status |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| **UJI-01** | **Backup melalui aplikasi ke Ceph S3** | Eksekusi **`Backup Now`** pada UI NetBackup selama `gcm-test` aktif, lalu baca objek mentah langsung di Ceph RGW (`S3Service` + `master_password` di luar S3 + `payload_crypto.py`) | 64 byte awal objek bukan *plaintext* konfigurasi yang terbaca, dan ukuran objek S3 sama dengan $\text{len}(P_{\text{comp}}) + 44\text{ byte}$ | Screenshot modal **`Download Archives`** (`object_sha256` & waktu WIB) **dan** screenshot pembacaan raw object + ukuran biner dari Ceph S3 (`boto3`) | `...` | `...` |
| **UJI-02** | **Unduh melalui aplikasi dengan kunci benar** | Klik tombol **`Download`** pada modal **`Download Archives`** di UI NetBackup untuk snapshot hasil `UJI-01` (memakai kunci sah otomatis dari `master_key_encrypted` DB + `APP_SECRET` `.env`) | Keluaran `sha256sum` berkas unduhan sama dengan `object_sha256` di PostgreSQL dan tercatat baris **`RESTORE_DOWNLOAD_SUCCESS`** | Screenshot isi berkas hasil unduh yang terbaca utuh, hasil `sha256sum` yang cocok `object_sha256`, **dan** baris **`RESTORE_DOWNLOAD_SUCCESS`** di **`Audit & Security Logs`** | `...` | `...` |
| **UJI-03** | **Manipulasi *ciphertext* pada objek uji** | Unduh objek `gcm-test` via Python `boto3`, balik 8 bit byte indeks ke-35 (`^= 0xFF`), unggah ulang ke `s3_key` yang sama, lalu tekan **`Download`** di UI (ditambah [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L132-L147)) | Respons **HTTP `500 INTEGRITY_VERIFICATION_FAILED`**, tercatat **`CRYPTO_HMAC_INTEGRITY_TAMPER`** di log, dan tidak ada berkas yang diterima | Catatan `SHA-256` objek S3 sebelum vs sesudah `^= 0xFF`, screenshot error HTTP 500 di UI, baris **`CRYPTO_HMAC_INTEGRITY_TAMPER`** (`CRITICAL`) di **`Audit & Security Logs`**, **serta** screenshot terminal | `...` | `...` |
| **UJI-04** | **Dekripsi dengan kunci salah** | Menguji dekripsi melalui terminal memakai [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L151-L162) maupun `decrypt_payload_aes128` atas objek dari `gcm-test` memakai kunci palsu (`"0"*32` atau `"f"*32`), ditambah opsional uji *Unlock* bucket `gcm-test` memakai `Master Password` salah di **`S3 Storage Management`** | Muncul **`IntegrityVerificationError`** secara *fail-closed* tanpa mengeluarkan byte konfigurasi (serta penolakan `INVALID_REPO_PASSWORD` saat *Unlock* salah) | Screenshot terminal utuh (perintah yang diketik, kunci palsu uji, dan pesan `IntegrityVerificationError`), plus opsional screenshot gagal *Unlock* pada UI | `...` | `...` |
| **UJI-05** | **Pengamatan internet publik minimal 14 hari** | Server `ceph03` beroperasi pada domain publik (`ISP -> Firewall -> DMZ -> ceph03`) selama **14 hari berturut-turut** ($336\text{ jam}$, tanggal `... s.d. ...`) | Memenuhi indikator `2.17 d.3` dengan mencatat aktivitas internal vs eksternal beserta **indikasi serangan teridentifikasi dan respons sistem** (`Nginx logs` dan `system_audit_logs`), serta memeriksa keutuhan `object_sha256` objek S3 dari hari ke-0 ke hari ke-14 | Rekap `Tabel 3.4c` dan `Tabel 3.4d` disertai lampiran screenshot **`Audit & Security Logs`** / cuplikan log Nginx yang diberi nomor lampiran log | `...` | `...` |

* **Standar Penyajian Bukti Pengujian Terkontrol di BAB IV (Agar Terverifikasi & Tidak Terkesan Rekaan):**
  1. **Satu pasangan utuh per skenario:** Setiap hasil pada `UJI-01` s.d. `UJI-04` dan `Tabel 3.4b` disajikan sebagai pasangan **tabel ringkas + screenshot bukti nyata + paragraf penjelasan fungsi** (`Hal. 36 Poin 4 & 5`).
  2. **Jejak identitas yang konsisten antar-bukti:** Setiap screenshot pada 1 skenario harus memperlihatkan keterkaitan nyata yang sama, yaitu **hostname sampel uji (`gcm-test`), nilai 64 hex `object_sha256` atau `s3_key` / `display_filename`, serta timestamp WIB** yang berurutan antara `Backup History & Logs`, isi objek di Ceph S3, `Audit & Security Logs` (`LOG-xxxxxx`), dan `sha256sum` berkas hasil unduhan.
  3. **Menampilkan perintah pada screenshot terminal:** Untuk screenshot pengujian CLI dan [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py#L166-L201), tangkapan layar wajib menyertakan **baris perintah yang diketik**, nama sampel, dan seluruh tabel hasil agar jelas berasal dari eksekusi nyata. *(Catatan konsistensi saat menyalin ke BAB IV: nilai `avg_enc_time` dan `avg_dec_time` pada skrip benchmark tersebut merupakan waktu alur gabungan termasuk `zlib` dan logging, serta teks keluaran baris 187 bertuliskan `"Ubah 1 Byte acak di indeks 35"` sedangkan kode baris 134 menjalankan `tampered_bytes[35] ^= 0xFF`.)*

#### C. Pengukuran Kinerja Pendukung Sederhana (Untuk Menjawab Rumusan Masalah #2)
Pengukuran berikut dijalankan memakai [`benchmark_crypto_test.py`](file:///opt/network-backup/backend/app/cli/benchmark_crypto_test.py) secara lokal di memori (**100 siklus per sampel**) sebagai **data pendukung sederhana** mengenai efisiensi waktu, ukuran file, dan sumber daya server **tanpa mematok ambang batas angka target kaku** (`< 10 ms` dan `>= 60%` tidak ditetapkan sebagai syarat wajib karena belum memiliki dasar penetapan). Karena bersifat lokal di memori, ukuran waktu `encrypt_payload` dan `decrypt_payload` mencakup alur gabungan di `payload_crypto.py` (termasuk `zlib` + derivasi kunci + logging), bukan waktu AES murni maupun latensi jaringan Ceph S3.

* **Tabel 3.4b Template Pencatatan Waktu, Ukuran, dan Sumber Daya Pendukung (100 Siklus per Sampel)**

| Sampel Perangkat Uji | Ukuran Asli (`raw_bytes`) | Ukuran `zlib` (Byte) | Ukuran Terenkripsi (+44B) | Perubahan Ukuran per Sampel (%) | Rata-rata `zlib.compress` (ms) | Rata-rata `encrypt_payload` (ms) | Rata-rata `decrypt_payload` (ms) | CPU / Siklus *(Opsional Pendukung)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Sampel Uji 1 (`...`) | `...` | `...` | `...` | `... %` | `...` | `...` | `...` | `... ms (... %)` |
| Sampel Uji 2 (`...`) | `...` | `...` | `...` | `... %` | `...` | `...` | `...` | `... ms (... %)` |

*(Catatan: Pengujian opsional seperti `throughput` maupun kompatibilitas pembacaan objek pra-enkripsi lama `_is_positively_identified_legacy` tidak dijadikan pengujian inti terpisah agar rancangan tetap fokus pada kedua rumusan masalah.)*

#### D. Rincian Rancangan Pengamatan Internet Publik 14 Hari (`UJI-05` / `Indikator 2.17 d.3`)
1. **Komponen yang Diamati, Periode, & Pra-Syarat Dimulai:**
   * **Domain, port, dan endpoint yang terpapar:** Domain publik `https://netbackup.makuku.co.id` yang melayani antarmuka web (`/`, `/index.html`), endpoint autentikasi (`POST /api/v1/auth/login`), dan endpoint API (`/api/v1/...`) melalui reverse proxy (`10.11.50.0/24` $\to$ Nginx `listen 80` / host port `8081` $\to$ FastAPI `:8000`). `[KONFIRMASI: konfirmasi bahwa endpoint Ceph RGW port 7443 bersifat internal-only dan hanya layanan HTTPS port 443 domain aplikasi yang terpapar publik]`.
   * **Periode & syarat mulai:** Server `ceph03` diamati selama **14 hari kalender berturut-turut** ($336\text{ jam}$, rentang tanggal `... s.d. ...`), yang **dimulai hanya setelah seluruh implementasi final kode dan pengamanan terpasang di server `ceph03`**.
2. **Sumber Log, Penyimpanan Log Nginx, & Sinkronisasi Waktu:**
   * **Sumber log:** Log akses/error **Nginx** (teks per baris) dan tabel PostgreSQL **`system_audit_logs`** (`details` JSONB) yang mencatat IP klien melalui `X-Forwarded-For` / `X-Real-IP` ([`nginx.conf`](file:///opt/network-backup/nginx/nginx.conf)).
   * **Penyimpanan persisten log Nginx & sinkronisasi waktu:** Karena [`nginx.conf`](file:///opt/network-backup/nginx/nginx.conf) belum memiliki direktif `access_log` ke file host (log Nginx ditulis ke *stdout* container sehingga dapat hilang jika container dibuat ulang), peneliti mengekspor log container Nginx secara berkala setiap hari (`docker compose logs nginx` ke berkas arsip harian host selama 14 hari) dan menyinkronkan jam sistem `ceph03` terhadap NTP zona waktu `Asia/Jakarta` (WIB) agar stempel waktu Nginx cocok dengan `system_audit_logs`.
   * **Batas teknis log:** Permintaan ke `/` dan `/index.html` memakai `mirror /_security_inspect` (pencatatan non-blokir), sedangkan rute `/api/` dan fallback `@backend_inspect` diproses sinkron oleh `security_audit_middleware`; lalu lintas yang sudah ditolak di Firewall luar tidak tercatat di log aplikasi tanpa log Firewall.
3. **Kriteria Penggolongan Kejadian `Tabel 3.4c` (Berbasis Bukti, Bukan Sekadar Label):**
   Penggolongan kejadian ke dalam tiga tingkat pada `Tabel 3.4c` dilakukan secara objektif sebagai berikut:
   * **Uji mandiri:** seluruh permintaan dari daftar IP peneliti dan jaringan internal `[KONFIRMASI: daftar IP publik peneliti dan rentang segmen jaringan internal perusahaan]`, termasuk uji deteksi terkontrol (1 permintaan pola SQL injection ke `/api/` dan 1 permintaan ke path sensitif).
   * **Aktivitas eksternal:** seluruh permintaan dari IP di luar daftar IP peneliti dan jaringan internal tersebut.
   * **Serangan teridentifikasi:** bagian dari aktivitas eksternal yang memenuhi minimal satu kriteria bukti berikut:
     * **(a)** isi permintaan memuat pola SQL injection, XSS, atau path traversal, dan polanya dikonfirmasi ulang dengan memeriksa kolom `endpoint` serta `details` (`pattern_matched`, `query_sample`);
     * **(b)** permintaan menuju path yang tidak ada di aplikasi dan umum dipakai untuk mencari celah (misalnya `/.env`, `/wp-admin`, atau `/phpmyadmin`) yang terkonfirmasi pada kolom `endpoint`;
     * **(c)** **5 kali atau lebih `LOGIN_FAILED`** dari IP sumber yang sama dalam rentang **10 menit**.
   * *Aturan penyaringan label:* Label `event_type` dari `security_audit_middleware` hanya digunakan sebagai penyaring awal. Event `SCANNER_PROBING` dicatat tanpa diblokir oleh middleware, sehingga **dimasukkan ke "Serangan teridentifikasi" hanya bila permintaan tersebut memenuhi kriteria bukti (a) atau (b)** (bila hanya User-Agent scanner tanpa pola (a)/(b), dicatat pada "Aktivitas eksternal"). Demikian pula **`LOGIN_FAILED` tunggal** tetap digolongkan sebagai **"Aktivitas eksternal"**, bukan serangan teridentifikasi. Kategori dan angka pada tabel diisi murni dari bukti log setelah 14 hari berakhir.

* **Tabel 3.4c Template Rekapitulasi Pengamatan Log Internet Publik 14 Hari**

| Tingkat *(Uji mandiri / Aktivitas eksternal / Serangan teridentifikasi)* | Kategori | Sumber log | Jumlah kejadian | Jumlah IP unik | Respons sistem | Bukti *(nomor lampiran log)* |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **Uji mandiri** | Akses internal, uji fungsional, dan uji deteksi terkontrol (`SQLI_ATTEMPT` + `SUSPICIOUS_PATH_PROBE` dari IP peneliti) | `system_audit_logs` & Nginx | `...` | `...` | Uji deteksi diblokir HTTP `400` (`SQLI_ATTEMPT`) / dicatat (`SUSPICIOUS_PATH_PROBE`); dipisahkan dari trafik eksternal | `...` |
| **Aktivitas eksternal** | Lalu lintas akses HTTP/HTTPS eksternal umum (termasuk `PATH_NOT_FOUND_404` biasa, `LOGIN_FAILED` tunggal, dan `SCANNER_PROBING` tanpa pola a/b) | Nginx & `system_audit_logs` | `...` | `...` | Dilayani atau ditolak `401`/`404`; tidak memenuhi kriteria bukti serangan | `...` |
| **Serangan teridentifikasi** | Percobaan path celah umum terkonfirmasi `endpoint` — kriteria bukti `(b)` (`SUSPICIOUS_PATH_PROBE` + `SCANNER_PROBING` berpola `(b)`) | `system_audit_logs` & Nginx | `...` | `...` | `...` *(ditolak HTTP `404` oleh Nginx & dicatat `security_audit_middleware`)* | `...` |
| **Serangan teridentifikasi** | Percobaan payload serangan terkonfirmasi `endpoint` & `details` — kriteria bukti `(a)` (`SQLI_ATTEMPT`, `XSS_ATTEMPT`, `PATH_TRAVERSAL_ATTEMPT`) | `system_audit_logs` | `...` | `...` | `...` *(diblokir middleware pada `/api/` & `@backend_inspect`: SQLi/XSS HTTP `400`, Traversal HTTP `403`)* | `...` |
| **Serangan teridentifikasi** | Percobaan *brute-force* login ($\ge 5\text{x}$ `LOGIN_FAILED` per IP dalam 10 menit) — kriteria bukti `(c)` & pelanggaran akses terblokir (`ACCESS_DENIED_403` sesuai bukti) | `system_audit_logs` | `...` | `...` | `...` *(ditolak HTTP `401`/`403` dan dicatat pada audit log)* | `...` |
| **TOTAL KEJADIAN (14 Hari / 336 Jam)** | **Gabungan Seluruh Tingkat** | **Gabungan Log Terverifikasi** | **`...`** | **`...`** | **`...`** | **`...`** |

* **Tabel 3.4d Template Verifikasi Integritas Objek Bucket Ceph S3 Selama Periode Pengamatan 14 Hari**

| Objek *(s3_key / Snapshot)* | `object_sha256` hari ke-0 | Hasil hari ke-14 | Cocok/Tidak |
| :--- | :--- | :--- | :---: |
| Objek Produksi Sampel 1 (`...`) | `...` | `...` | `...` |
| Objek Produksi Sampel 2 (`...`) | `...` | `...` | `...` |

* **Prosedur Verifikasi `Tabel 3.4d`:** Objek yang diverifikasi adalah **snapshot produksi yang dibuat pada hari ke-0 di repositori aktif `network-backup`** (yang tetap aktif selama pengamatan 14 hari). *(Catatan alternatif: bila memilih objek bucket uji `gcm-test`, jendela pengaktifan `gcm-test` pada prosedur bagian `3.4 B.1` harus diulang kembali pada hari ke-14 agar tidak terkena `REPOSITORY_MISMATCH`.)* Pada hari ke-0 dicatat **`s3_key`**, **`object_sha256`**, dan **`etag`** dari tabel PostgreSQL `config_objects`. Pada hari ke-14, objek diunduh melalui tombol **`Download`** di UI NetBackup. Objek dinyatakan **Cocok** apabila respons unduhan berhasil, hasil `sha256sum` berkas sama persis dengan `object_sha256`, dan nilai **`ETag`** dari `boto3` `head_object` sama dengan `config_objects.etag`.

---

### Subbab 3.5 Rancangan Basis Data
* **Ketentuan Panduan (Hal. 40 Poin 5):** Disajikan dalam bentuk **Class Diagram**, **Logical Record Structure (LRS)**, dan **Spesifikasi Basis Data**.
* **Pendekatan Penulisan (Opsi A — Tetap Patuh Struktur Pedoman & Jujur terhadap Sistem Eksisting):**
  * Judul subbab tetap dipertahankan **`Subbab 3.5 Rancangan Basis Data`** agar selaras dengan daftar isi pedoman resmi, lalu pada paragraf pembuka ditegaskan secara eksplisit mengenai **Basis Data yang Terlibat dalam NetBackup Eksisting**: aplikasi NetBackup telah memiliki skema basis data PostgreSQL operasional di server `ceph03`, sehingga pemodelan *Class Diagram*, *LRS*, dan *Spesifikasi Basis Data* pada subbab ini difokuskan pada **6 tabel inti yang terlibat langsung** dalam alur enkripsi, penyimpanan S3, dekripsi/verifikasi pemulihan, dan pencatatan uji publik 14 hari (plus tabel `users` hanya sebagai referensi *foreign key* otorisasi).

#### A. Diagram Relasi Entitas / Acuan Persiapan LRS & UML Class Diagram (6 Tabel Inti + Referensi `users`)
*(Catatan penyusunan gambar BAB III: Diagram Mermaid `erDiagram` di bawah ini adalah acuan relasi PK/FK antar-kolom. Pada naskah Word/Skripsi final, **Class Diagram (notasi UML dengan atribut + method/perilaku)** dan **Logical Record Structure (LRS)** **harus digambar terpisah** agar memenuhi Hal. 40 Poin 5.)*

```mermaid
erDiagram
    devices {
        bigint id PK
        varchar_64 zabbix_host_id UK
        varchar_255 hostname
        inet ip_address
        varchar_128 vendor
        varchar_128 model
        varchar_255 host_group
        varchar_16 availability_status
    }

    storage_repositories {
        uuid id PK
        varchar_128 name
        varchar_255 endpoint
        varchar_128 bucket
        varchar_128 access_key
        varchar_512 secret_key_encrypted
        boolean secure
        boolean is_active
        boolean is_initialized
        varchar_512 master_key_encrypted
    }

    users {
        bigint id PK
        varchar_64 username UK
        varchar_16 role
        boolean is_active
    }

    backup_jobs {
        uuid id PK
        bigint device_id FK
        uuid repository_id FK
        bigint requested_by FK
        varchar_16 trigger_type
        varchar_40 state
        char_64 content_sha256
        bigint raw_size_bytes
        bigint normalized_size_bytes
        varchar_40 failure_stage
        varchar_64 failure_code
        bigint duration_ms
    }

    config_objects {
        bigint id PK
        bigint device_id FK
        uuid repository_id FK
        char_64 content_sha256
        char_64 object_sha256
        varchar_255 s3_bucket
        text s3_key
        varchar_16 extension
        bigint size_bytes
        varchar_255 etag
        varchar_16 storage_status
        timestamptz uploaded_at
        timestamptz verified_at
    }

    snapshots {
        bigint id PK
        bigint device_id FK
        uuid backup_job_id FK
        bigint config_object_id FK
        uuid repository_id FK
        timestamptz captured_at
        varchar_16 change_status
        varchar_32 retention_policy_at_capture
        varchar_255 display_filename
        boolean is_retained
    }

    system_audit_logs {
        bigint id PK
        timestamptz created_at
        varchar_32 category
        varchar_16 severity
        varchar_64 event_type
        varchar_64 source_ip
        bigint user_id FK
        varchar_128 username
        varchar_255 endpoint
        text message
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

#### B. Spesifikasi Basis Data Lengkap 6 Tabel Inti (Sesuai Model PostgreSQL Aktual)

1. **`config_objects` ([`config_object.py`](file:///opt/network-backup/backend/app/models/config_object.py)) — Metadata & Pembanding Integritas Objek S3:**
   | Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Enkripsi & Dekripsi |
   | :--- | :--- | :--- | :--- |
   | `id` | `BIGINT` | `PK`, Auto-increment | Identitas unik catatan objek S3 |
   | `device_id` | `BIGINT` | `FK -> devices.id`, `NOT NULL` | Pemilik perangkat dari objek konfigurasi |
   | `repository_id` | `UUID` | `FK -> storage_repositories.id`, `NULL` | Repositori Ceph S3 tempat objek disimpan |
   | `content_sha256` | `CHAR(64)` | `NOT NULL`, Unique Index `uq_config_object_content (repository_id, device_id, content_sha256)` | Hash SHA-256 konfigurasi ternormalisasi untuk cek perubahan (*deduplication*) & verifikasi semantik |
   | `object_sha256` | `CHAR(64)` | `NOT NULL` | **Hash SHA-256 teks asli (`raw_bytes`)** sebelum kompresi/enkripsi; dicocokkan ulang saat `VERIFYING` & saat `download_snapshot` (**Gerbang 2**) |
   | `s3_bucket` | `VARCHAR(255)` | `NOT NULL`, bagian dari `uq_config_object_s3_key (repository_id, s3_bucket, s3_key)` | Nama bucket Ceph RGW tempat paket terenkripsi disimpan |
   | `s3_key` | `TEXT` | `NOT NULL`, Unique Index `uq_config_object_s3_key (repository_id, s3_bucket, s3_key)` | Alamat jalur objek di Ceph S3 (`network-config/{device.id}/objects/...`) |
   | `extension` | `VARCHAR(16)` | `NOT NULL` | Ekstensi keluaran berkas konfigurasi (mis. `txt`, `cfg`) |
   | `size_bytes` | `BIGINT` | `NOT NULL` | Ukuran byte mentah asli (`len(raw_bytes)`) yang dicatat saat penyimpanan objek |
   | `etag` | `VARCHAR(255)` | `NULL` | Nilai `ETag` respons Ceph RGW saat unggah S3 berhasil |
   | `storage_status` | `VARCHAR(16)` | `NOT NULL` (`available`, `deleted`, `error`, `pending_delete`) | Status ketersediaan fisik objek di bucket Ceph S3 |
   | `uploaded_at` | `TIMESTAMPTZ` | `NULL` | Waktu objek terenkripsi selesai diunggah ke Ceph RGW |
   | `verified_at` | `TIMESTAMPTZ` | `NULL` | Waktu verifikasi baca-dekripsi (`VERIFYING`) dinyatakan cocok |
   | `deleted_at`, `created_at` | `TIMESTAMPTZ` | `deleted_at NULL`, `created_at NOT NULL` | Jejak waktu penghapusan retensi dan pembuatan catatan |

2. **`snapshots` ([`snapshot.py`](file:///opt/network-backup/backend/app/models/snapshot.py)) — Indeks Arsip Pemulihan / *Restore*:**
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

3. **`backup_jobs` ([`backup_job.py`](file:///opt/network-backup/backend/app/models/backup_job.py)) — Pencatatan Tahap & Kinerja Eksekusi Backup:**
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

4. **`storage_repositories` ([`storage_repository.py`](file:///opt/network-backup/backend/app/models/storage_repository.py)) — Endpoint S3 & Referensi Kunci Aktif:**
   | Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Enkripsi & Dekripsi S3 |
   | :--- | :--- | :--- | :--- |
   | `id` | `UUID` | `PK` | Identitas unik konfigurasi repositori S3 |
   | `name`, `endpoint`, `bucket` | `VARCHAR(128)` / `VARCHAR(255)` | `NOT NULL` | Nama profil serta alamat endpoint & bucket Ceph RGW aktif |
   | `access_key`, `secret_key_encrypted` | `VARCHAR(128)` / `VARCHAR(512)` | `NOT NULL` | Kredensial autentikasi koneksi `S3Service` ke Ceph RGW |
   | `secure`, `is_active`, `is_initialized` | `BOOLEAN` | `NOT NULL` (Unique partial index `is_active = true`) | Status TLS, repositori aktif tunggal, dan inisialisasi |
   | `master_key_encrypted`, `repo_manifest` | `VARCHAR(512)` / `JSONB` | `NULL` | `master_key_encrypted` menyimpan password repositori terenkripsi (`APP_SECRET` `.env`) untuk menurunkan `K_master` di luar bucket S3 saat `put_config_object` dan `get_config_object`; sedangkan `repo_manifest` mencatat status verifikasi `repo_manifest.enc` (penanda inisialisasi bucket dan *Unlock*) |
   | `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | Jejak waktu pembuatan & pembaruan konfigurasi repositori |

5. **`devices` ([`device.py`](file:///opt/network-backup/backend/app/models/device.py)) — Master Perangkat Jaringan:**
   | Kolom | Tipe Data | Key / Konstrain | Fungsi dalam Alur Backup |
   | :--- | :--- | :--- | :--- |
   | `id` | `BIGINT` | `PK`, Auto-increment | ID perangkat dan penentu prefiks jalur `s3_key` (`network-config/{id}/objects/...`) |
   | `zabbix_host_id`, `hostname`, `ip_address` | `VARCHAR` / `INET` | `zabbix_host_id UNIQUE`, `NOT NULL` | Identitas perangkat dan alamat IP sasaran penarikan konfigurasi SSH |
   | `vendor`, `model`, `host_group` | `VARCHAR` | `host_group NOT NULL` | Kategori perangkat (`Router`, `Switch`, `AP`) |
   | `availability_status`, `source_present` | `VARCHAR(16)` / `BOOLEAN` | `NOT NULL` | Ketersediaan perangkat dan sinkronisasi dari Zabbix (`created_at`, `updated_at`, `availability_checked_at`, `zabbix_last_sync_at`) |

6. **`system_audit_logs` ([`audit_log.py`](file:///opt/network-backup/backend/app/models/audit_log.py)) — Audit Keamanan & Instrumen Uji Publik 14 Hari:**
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
   * **`S3 Storage Management`** *(`#s3-management-btn`, khusus `admin`)* — mengatur repositori aktif (termasuk pengalihan bucket uji `gcm-test`) dan melakukan *Unlock* dengan `Master Password` (mendukung uji `UJI-04` opsional).
   * **`Audit & Security Logs`** *(`#logs-monitoring-btn`, dapat diakses login `admin`/`viewer` pada [`api/audit_logs.py`](file:///opt/network-backup/backend/app/api/audit_logs.py#L62-L133); dipakai Admin untuk audit pengujian)* — menampilkan tabel `system_audit_logs` sebagai bukti `UJI-02`, `UJI-03`, dan `UJI-05` beserta ekspor `.xlsx`/`.pdf`.
   * **Di luar ruang lingkup inti pengamanan objek S3:**
     * **`Encryption & Compression Visualizer`** *(`/crypto-animation.html`)* — dinyatakan **di luar ruang lingkup operasional inti** (hanya berupa halaman simulator visual edukatif / media bantu opsional penjelasan rumus saat sidang, bukan bagian alur backup–restore utama).
     * **`Backup Worker Management`** *(`admin`)* dan **`Manage account` (`#preferences-btn`, termasuk manajemen pengguna oleh `admin`)** — berada di luar ruang lingkup pengamanan objek S3.

#### B. Diagram Hierarki Menu NetBackup (Sesuai Ruang Lingkup Penelitian)

```mermaid
flowchart TD
    Root(["Aplikasi NetBackup Web UI"]) --> Auth["Login (#login-modal)\nAutentikasi & Peran: admin / viewer"]
    Auth --> Dash["Device List (Dashboard Utama)"]

    Dash --> M1["Backup (admin)\nMemicu Alur Enkripsi AES-128-GCM"]
    Dash --> M2["Backup History & Logs (admin / viewer)\nStatus Job, Ukuran, Durasi, content_sha256"]
    Dash --> M3["Download Archives (admin)\nDaftar Snapshot, object_sha256, Trigger Dekripsi"]
    Dash --> M4["Export (admin / viewer)\nRekap Riwayat Backup (.xlsx / .pdf)"]
    Dash --> Hdr["Menu Header (#admin-menu)"]

    Hdr --> H1["S3 Storage Management (admin)\nPilih Repo Aktif (gcm-test) & Unlock"]
    Hdr --> H2["Audit & Security Logs (admin / viewer)\nBukti UJI-02, UJI-03, UJI-05"]
    Hdr -. "Di Luar Ruang Lingkup Inti" .-> H3["Encryption & Compression Visualizer\n(Media Bantu Sidang Opsional)"]
    Hdr -. "Di Luar Ruang Lingkup Inti" .-> H4["Backup Worker Management (admin)\n& Manage account / Users"]
```

---

### Subbab 3.7 Rancangan Layar
* **Ketentuan Panduan:** Sketsa/wireframe rancangan layar yang selaras dengan menu dalam ruang lingkup Subbab 3.6 untuk diwujudkan dan didokumentasikan di BAB IV.
* **Daftar Layar yang Dibuat Wireframe + Keterangan Komponennya (Selaras Subbab 3.6):**
  1. **Layar `Login`** (gerbang autentikasi peran `admin` vs `viewer`).
  2. **Layar Utama Dashboard `Device List`** (tabel perangkat, tombol `Backup`, akses ke `Backup History & Logs`, `Download Archives`, `Export`, serta dropdown menu header).
  3. **Layar / Modal `Backup History & Logs`** (ringkasan status job, ukuran, durasi, serta kolom `content_sha256`).
  4. **Layar / Modal `Download Archives`** (daftar snapshot, tampilan `object_sha256`, serta tombol `Download` pemicu dekripsi & verifikasi dua gerbang).
  5. **Layar / Modal `Export`** (pemilihan format `.xlsx` atau `.pdf` beserta filter rentang tanggal).
  6. **Layar / Modal `S3 Storage Management`** (pengalihan repositori aktif `network-backup` vs `gcm-test` dan form *Unlock* `Master Password`).
  7. **Layar / Modal `Audit & Security Logs`** (filter periode/kategori/event untuk menampilkan bukti `RESTORE_DOWNLOAD_SUCCESS`, `CRYPTO_HMAC_INTEGRITY_TAMPER`, dan log eksternal `UJI-05`).
  *(Catatan: `Encryption & Compression Visualizer`, `Backup Worker Management`, dan `Manage account` tidak dibuatkan wireframe inti karena berada di luar ruang lingkup pengamanan objek S3.)*
* **Kewajiban Panduan (Hal. 36 Poin 4 & 5):** Setiap halaman yang menampilkan wireframe rancangan layar **wajib disertai teks keterangan dan penjelasan fungsi komponen** agar halaman dihitung dalam ketentuan jumlah halaman minimum.

---

## 4. Checklist Validasi & Hal yang Masih Perlu Dilengkapi Sebelum BAB III Final

1. **Tetap Lurus pada 2 Rumusan Masalah:** Tidak membahas fitur antarmuka tambahan maupun membedah rumus internal brankas `NBV1`/`NBM1`, namun menjelaskan secara akurat bahwa kunci data (`K_master` $\to$ `K_file`) diturunkan di luar S3 dari `master_password` repositori (`storage_repositories.master_key_encrypted` + `APP_SECRET` `.env`) dan `Salt` acak, sementara `repo_manifest.enc` hanya menandai inisialisasi/*Unlock* (disertai fallback baca arsip historis pra-pembaruan).
2. **Proporsi & Tebal Halaman (Hal. 36):** Total halaman **BAB III + BAB IV > BAB I + BAB II + BAB V**, dengan total BAB I–V **minimal 40 halaman** (tidak termasuk lampiran).
3. **Setiap Gambar/Diagram Wajib Ada Penjelasan Teks (Hal. 36 Poin 4 & 5):** Halaman yang hanya memuat gambar, topologi, LRS, flowchart, atau wireframe saja tidak dihitung.
4. **Kesesuaian Algoritma, Urutan Log, & Batas Pustaka (`Hal. 43 Poin 9`):** Parameter (`AES-128-GCM`, `Salt 16B`, `IV 12B`, `Tag 16B`, `K_file = SHA-256(K_master || Salt)[0..15]`, `zlib level 6`, `AAD = None`), pemisahan 2 lapis log (`security_logging.py` vs `system_audit_logs`), dan batas pemanggilan pustaka `AESGCM` (`cryptography`) vs model teoretis NIST SP 800-38D harus konsisten dengan [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py), [`s3_service.py`](file:///opt/network-backup/backend/app/services/s3_service.py), [`backup_execution_service.py`](file:///opt/network-backup/backend/app/services/backup_execution_service.py), dan [`api/snapshots.py`](file:///opt/network-backup/backend/app/api/snapshots.py).
5. **Daftar Bagian yang Masih Perlu Dilengkapi Peneliti untuk BAB III Final:**
   * **Daftar konkret sampel uji & status infrastruktur untuk BAB III final:** mengisi tabel `Subbab 3.1` (`Jumlah Sampel`, `hostname`, `config_objects.extension`), mengisi tanggal mulai–selesai 14 hari (`UJI-05` pasca-implementasi final) serta jendela pengujian `gcm-test`, mengonfirmasi firewall proxy TLS `10.11.50.0/24` & keterpaparan non-publik RGW `:7443`, mengisi daftar IP publik peneliti dan segmen jaringan internal, menentukan `s3_key` objek pembanding pra-enkripsi (`UJI-01`), serta menyiapkan ekspor harian log Nginx (`docker compose logs nginx`) dan sinkronisasi NTP `Asia/Jakarta`;
   * **Diagram resmi siap cetak Word/Skripsi:** menggambar rapi **UML Class Diagram dan LRS secara terpisah** (`Subbab 3.5`), **Diagram Hierarki Menu** (`Subbab 3.6`), dan **7 Wireframe Layar + Keterangan Komponen** (`Subbab 3.7`);
   * **Pelaksanaan uji & pengumpulan bukti (`UJI-01` s.d. `UJI-05`, `Tabel 3.4b`, `Tabel 3.4c`, `Tabel 3.4d`):** screenshot berpasangan UI + raw Ceph S3 (`boto3`, `len(P_comp)+44`, hexdump 64B) + terminal `benchmark_crypto_test.py`, catatan `SHA-256` objek S3 sebelum/sesudah `^= 0xFF` pada `UJI-03`, uji deteksi terkontrol `SQLI_ATTEMPT` + `SUSPICIOUS_PATH_PROBE`, serta verifikasi hari ke-0 vs hari ke-14 pada `Tabel 3.4d` beserta nomor lampiran log;
   * **Kelengkapan Syarat Sidang:** Nilai *Similarity* Turnitin **maksimal 30%** (upload H-2 sebelum sidang — hal. 36 poin 6) dan melampirkan **Surat Keterangan Riset resmi dari PT Lucky Mom Indonesia** (hal. 36 poin 9 & hal. 38 poin q).
