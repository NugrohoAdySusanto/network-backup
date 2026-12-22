# Panduan Alur Komponen, Flowchart, dan Pengujian Keamanan Backup S3 (NetBackup — PT Lucky Mom Indonesia)

> **Rujukan Tugas Akhir:** *Implementasi AES-128-GCM untuk Pengamanan File Backup Konfigurasi Perangkat Jaringan pada S3-Compatible Storage Melalui Aplikasi NetBackup di PT Lucky Mom Indonesia*  
> **Tujuan Dokumen:** Menjelaskan komponen, alur kerja (*flowchart*), dan rancangan pengujian keamanan file backup konfigurasi perangkat jaringan secara langsung dan faktual agar mudah dipahami pembaca non-teknis dalam sekali baca, serta memuat rincian teknis untuk tim IT dan kebutuhan sidang skripsi.  
> **Teknologi Inti:** `zlib` (Kompresi pendukung penghematan ruang penyimpanan), **AES-128-GCM** dengan kunci 128 bit / 16 byte dan **Tag Autentikasi GCM** (Enkripsi + Pemeriksaan Keaslian Data Terenkripsi), serta **Checksum SHA-256** (Pembanding keutuhan isi file).  
> **Ketentuan Istilah:** Dokumen ini konsisten menggunakan istilah **IV (Initialization Vector)** untuk angka acak awal proses enkripsi AES-GCM dan **Tag GCM** untuk nilai pemeriksaan keaslian data terenkripsi.

---

## 1. Gambaran Umum Sistem (Ringkas dan Jelas)

Di PT Lucky Mom Indonesia, konfigurasi router dan switch merupakan daftar pengaturan operasional perangkat jaringan yang mencakup alamat IP, rute lalu lintas data, pembagian segmen jaringan, dan aturan akses. Aplikasi **NetBackup** mengambil salinan pengaturan tersebut dan menyimpannya pada layanan penyimpanan objek **Ceph** melalui **Ceph Object Gateway (RGW)** yang menyediakan antarmuka berstandar Amazon S3 (*S3-compatible storage*).

Pada **NetBackup Versi Awal**, file backup diunggah ke Ceph RGW **tanpa proses kompresi dan tanpa enkripsi**, sehingga isi pengaturan perangkat jaringan yang tersimpan di ruang penyimpanan dapat dibaca secara langsung.

Pada **NetBackup Versi Baru (Usulan Penelitian)**, setiap file backup diamankan dan diperiksa keutuhannya melalui dua proses utama berikut:

1. **Proses Backup (Pengamanan Sebelum Disimpan):**
   - NetBackup mengambil teks konfigurasi asli dari perangkat jaringan dan langsung menghitung nilai **Checksum SHA-256** teks tersebut untuk disimpan ke database sebagai nilai pembanding saat pemulihan.
   - Teks konfigurasi dikompresi dengan **`zlib`** agar ukuran file berkurang sebelum proses enkripsi.
   - Data hasil kompresi dikunci menggunakan **AES-128-GCM** yang menghasilkan data acak (*ciphertext*) sekaligus nilai pemeriksa **Tag GCM**, kemudian diunggah ke bucket Ceph RGW.

2. **Proses Pemulihan / *Restore* (Pemeriksaan Dua Tahap):**
   - NetBackup mengunduh file terenkripsi dari Ceph RGW dan memeriksa nilai **Tag GCM** saat proses dekripsi. Saat ditemukan perubahan sekecil 1 bit pada data terenkripsi ataupun ketidaksesuaian kunci pembuka, pemulihan langsung dihentikan sebelum file dibuka.
   - Ketika **Tag GCM** dinyatakan cocok, data hasil dekripsi dikembalikan dari format kompresi ke teks konfigurasi semula.
   - NetBackup menghitung ulang **Checksum SHA-256** teks hasil pemulihan dan membandingkannya dengan nilai SHA-256 awal di database sebelum menyerahkan file kepada Administrator untuk digunakan sesuai prosedur perusahaan.

### Perbandingan Alur Versi Awal vs Versi Baru

```mermaid
flowchart TD
    subgraph Awal ["VERSI AWAL (Kondisi Pembanding Penelitian - Tanpa Pengamanan)"]
        A1["1. Ambil Salinan Konfigurasi Perangkat Jaringan"] --> A2["2. Unggah Langsung ke Bucket Ceph RGW\n(Tanpa Kompresi & Tanpa Enkripsi)"]
        A2 --> A3["Hasil: File Tersimpan Terbuka\n(Isi Pengaturan Dapat Dibaca Langsung)"]
    end

    subgraph Baru ["VERSI BARU (Rancangan Penelitian - Aman & Terkompresi)"]
        B1["1. Ambil Salinan Konfigurasi Perangkat Jaringan"] --> B2["2. Hitung Checksum SHA-256 Teks Asli\n(Simpan ke Database sebagai Pembanding)"]
        B2 --> B3["3. Kompresi File dengan zlib\n(Perkecil Ukuran 70% - 85%)"]
        B3 --> B4["4. Enkripsi AES-128-GCM + Tag GCM\n(Kunci Isi File & Hasilkan Nilai Pemeriksa)"]
        B4 --> B5["5. Unggah ke Bucket Ceph RGW\n(Data Acak Tidak Terbaca & Hemat Ruang)"]
    end
```

---

## 2. Daftar Komponen Sistem dan Penjelasan Sederhana

Tabel berikut menjelaskan setiap komponen yang terlibat, penjelasan singkatnya, asal pembuatannya, lokasi penyimpanannya, dan fungsinya secara nyata dalam aplikasi NetBackup:

| Nama Komponen | Penjelasan Sederhana | Asal / Cara Dibuat | Lokasi Penyimpanan | Fungsi Utama |
| :--- | :--- | :--- | :--- | :--- |
| **Plaintext ($P$)** | Teks pengaturan asli perangkat jaringan | Disalin NetBackup dari perangkat jaringan melalui koneksi SSH | Memori kerja server (RAM) selama proses berlangsung | Data konfigurasi jaringan yang perlu diamankan dan dicadangkan. |
| **Checksum SHA-256** | Kode pengenal unik 64 karakter milik teks konfigurasi asli | Dihitung dengan algoritma SHA-256 sebelum file dikompresi dan dienkripsi | Database PostgreSQL (`content_sha256`) | Pembanding untuk membuktikan isi teks sesudah dipulihkan identik dengan teks awal sebelum enkripsi. |
| **Data Terkompresi ($P_{\text{comp}}$)** | Teks konfigurasi yang ukurannya telah diringkas | Hasil pemampatan teks asli oleh modul `zlib Deflate` | Memori kerja server (RAM) | Memperkecil ukuran file sebesar 70%–85% agar penggunaan kapasitas Ceph RGW lebih hemat. |
| **Kunci Master / DEK ($K_{\text{master}}$)** | Kunci utama pembuka dan pembuat kunci enkripsi | Kunci akar pada `.env` membuka DEK 128-bit dari `repo_manifest.enc` di S3 (atau langsung memakai `BACKUP_MASTER_KEY`) | File `.env` server (hak akses terbatas) dan RAM saat proses aktif | Kunci rahasia 128-bit yang diturunkan menjadi kunci enkripsi tiap berkas. |
| **Salt ($S$)** | Deretan 16 byte angka acak pembeda kunci antar berkas | Dibangkitkan acak oleh kernel Linux lewat `os.urandom(16)` | Disimpan pada 16 byte paling awal berkas di Ceph RGW | Memastikan kunci enkripsi yang dipakai tiap berkas selalu berbeda meskipun Kunci Masternya sama. |
| **Kunci Berkas ($K_{\text{file}}$)** | Kunci enkripsi 128-bit khusus untuk satu berkas backup | Hasil penggabungan Kunci Master dan Salt melalui fungsi SHA-256 | Memori kerja server (RAM), tidak pernah ditulis ke penyimpanan | Kunci aktif yang langsung digunakan algoritma AES-128-GCM untuk mengenkripsi dan mendekripsi satu berkas. |
| **IV (*Initialization Vector*)** | Deretan 12 byte angka acak titik awal enkripsi | Dibangkitkan acak oleh kernel Linux lewat `os.urandom(12)` | Disimpan pada byte ke-16 sampai 27 berkas di Ceph RGW | Memastikan proses pengacakan AES-GCM dimulai dari posisi berbeda sehingga teks yang sama menghasilkan hasil sandi yang berbeda. |
| **Ciphertext ($C$)** | Data konfigurasi terkompresi yang telah berubah menjadi sandi biner acak | Hasil operasi enkripsi AES-128-GCM terhadap data terkompresi | Bagian tengah berkas di Ceph RGW | Bentuk data terkunci yang tidak dapat dibaca oleh pihak tanpa kunci yang sah. |
| **Tag Autentikasi GCM ($T$)** | Nilai pemeriksa keaslian data terenkripsi sepanjang 16 byte | Dihitung otomatis oleh mode GCM berdasarkan Ciphertext dan Kunci Berkas | Disimpan pada 16 byte paling akhir berkas di Ceph RGW | Menghentikan dekripsi secara otomatis ketika data di Ceph RGW mengalami perubahan atau kunci yang dimasukkan salah. |
| **Payload S3** | Satu berkas biner utuh hasil pengemasan komponen enkripsi | Penggabungan berurutan: `Salt + IV + Ciphertext + Tag GCM` | Bucket Ceph Object Gateway (RGW) | Berkas final yang tersimpan di penyimpanan S3 dengan tambahan header/tag hanya **44 byte**. |

---

## 3. Cara Kerja dan Flowchart Setiap Komponen

Setiap komponen dijelaskan dengan urutan tetap: **Penjelasan Langsung**, **Flowchart Alur**, dan **Rincian Teknis**.

---

### 3.1 Teks Konfigurasi Asli (*Plaintext* $P$)

* **Penjelasan Langsung:**  
  Teks ini merupakan keseluruhan baris pengaturan perangkat jaringan yang diperoleh NetBackup secara otomatis melalui koneksi jarak jauh terenkripsi (SSH), sama dengan tampilan perintah pengambilan konfigurasi pada konsol perangkat.

```mermaid
flowchart TD
    A["Mulai: NetBackup Membuka Koneksi SSH ke Perangkat Jaringan"] --> B["Autentikasi Menggunakan Akun Akses Perangkat"]
    B --> C["Jalankan Perintah Ekspor Pengaturan\n(Antara lain 'show running-config' atau '/export compact')"]
    C --> D["Rapikan Format Baris Teks dan Ubah ke Biner UTF-8\n(Hasil: Teks Konfigurasi Asli P)"]
```

* **Rincian Teknis:** Driver perangkat pada NetBackup terhubung lewat SSH port 22, menonaktifkan pemotongan halaman terminal (`terminal length 0` atau interactive paging), membaca seluruh keluaran hingga prompt akhir perangkat, menormalkan akhir baris (`\r\n` $\to$ `\n`), dan mengonversinya menjadi array byte UTF-8 ($P$).

---

### 3.2 Checksum SHA-256 (*Kode Pembanding Isi Konfigurasi*)

* **Penjelasan Langsung:**  
  Sebelum teks konfigurasi diperkecil maupun dikunci, NetBackup menghitung kode unik sepanjang 64 karakter yang mewakili seluruh isi teks asli. Nilai ini dicatat ke dalam database PostgreSQL. Pada saat pemulihan selesai dilakukan nanti, teks hasil pemulihan dihitung ulang kode SHA-256-nya lalu dicocokkan dengan nilai di database untuk membuktikan bahwa teks tidak mengalami perubahan karakter sama sekali.

```mermaid
flowchart TD
    P["Input: Teks Konfigurasi Asli (Plaintext P)"] --> Pad["1. Penyesuaian Panjang Blok Data\n(Kelipatan 512-bit / 64 Byte)"]
    Pad --> Process["2. Pemrosesan 64 Putaran Kompresi Logika Bitwise\n(Setiap Perubahan 1 Bit Mengubah Seluruh Hasil)"]
    Process --> OutHex["3. Keluaran Kode Unik 64 Karakter Heksadesimal"]
    OutHex --> SaveDB[("4. Simpan ke Database PostgreSQL\n(Kolom 'content_sha256')")]
```

* **Rincian Teknis (FIPS PUB 180-4):** Masukan $P$ diberi *padding* kelipatan 512 bit (dengan panjang asli 64-bit di akhir), dipecah ke blok 64 byte, lalu diolah melalui 64 putaran operasi logika `Ch`, `Maj`, rotasi $\Sigma_0, \Sigma_1$, dan konstanta prima $K_t$ menghasilkan intisari tetap 256-bit (32 byte / 64 karakter hex).

---

### 3.3 Kompresi Data Menggunakan `zlib Deflate` ($P_{\text{comp}}$)

* **Penjelasan Langsung:**  
  Teks pengaturan perangkat jaringan banyak memuat kata berulang pada setiap antarmuka (antara lain kata `interface`, `switchport`, dan `description`). Modul `zlib` memampatkan pola kata berulang tersebut agar ukuran berkas menyusut rata-rata 70%–85% sebelum dikunci.  
  Kompresi dikerjakan **lebih dulu sebelum enkripsi** karena hasil enkripsi AES-128-GCM berupa angka acak yang sudah tidak memiliki pola pengulangan untuk dimampatkan.

```mermaid
flowchart TD
    P["Input: Teks Konfigurasi Asli"] --> LZ77["1. Pencarian Pola Berulang (Algoritma LZ77)\n(Mengganti Teks Berulang dengan Penunjuk Posisi & Panjang)"]
    LZ77 --> Huff["2. Pengkodean Frekuensi Karakter (Huffman)\n(Karakter yang Sering Muncul Memakai Kode Bit Lebih Pendek)"]
    Huff --> Adler["3. Penambahan Header zlib & Checksum Bawaan Adler-32\n(Untuk Memverifikasi Keutuhan Hasil Dekompresi)"]
    Adler --> OutPcomp["Output: Data Terkompresi (Ukuran Susut 70% - 85%)"]
```

* **Rincian Teknis:** Menggunakan `zlib.compress(raw_bytes, level=6)` berstandar RFC 1950 dengan header 2 byte (`0x78 0x9C`) dan checksum **Adler-32** 4 byte di bagian akhir.

---

### 3.4 Kunci Master dan Pengelolaan Kunci Repositori ($K_{\text{master}}$)

* **Penjelasan Langsung:**  
  Kunci pembuka utama dipisahkan secara fisik dari database PostgreSQL dan disimpan pada berkas konfigurasi server (`.env`) berhak akses terbatas. Dengan pemisahan ini, pihak yang memperoleh akses ke database PostgreSQL tetap tidak memperoleh kunci akar untuk membuka berkas backup di Ceph RGW. Pada operasional aplikasi web, kunci di `.env` (`APP_SECRET`) dipakai untuk membuka kunci repositori (DEK 128-bit) yang disimpan terenkripsi pada `repo_manifest.enc` di Ceph RGW dan hanya dimuat ke RAM saat dibutuhkan.

```mermaid
flowchart LR
    Env["File Konfigurasi Server (.env)\n(Akses Terbatas Sistem Operasi / Root)"] -->|"APP_SECRET Membuka Sandi"| RepoVault["Berkas Kunci Repositori (repo_manifest.enc)\ndi Ceph RGW (Format NBM1)"]
    Env -->|"Mode Uji Mandiri\n(BACKUP_MASTER_KEY)"| KeyRAM["Kunci Master 128-bit di RAM\n(Siap Diturunkan Menjadi Kunci Berkas)"]
    RepoVault -->|"DEK 128-bit Dimuat Sementara ke RAM\n(Tidak Disimpan Plaintext ke Database)"| KeyRAM
```

* **Rincian Teknis:** Dalam alur produksi (`s3_service.py` dan `manifest_crypto.py`), `APP_SECRET` menjaga kredensial brankas (`NBV1`) untuk mendekripsi `repo_manifest.enc` (`NBM1`) di S3 dan memperoleh DEK 128-bit hanya di memori kerja. Pada eksekusi benchmark atau pengujian terisolasi (`payload_crypto.py`), kunci juga dapat dipasok melalui `BACKUP_MASTER_KEY` pada `.env`.

---

### 3.5 Angka Pengacak Kunci / *Salt* ($S$, 16 Byte)

* **Penjelasan Langsung:**  
  Setiap kali NetBackup menjalankan proses enkripsi, sistem operasi membangkitkan 16 byte angka acak baru yang disebut **Salt**. Salt dicampurkan dengan Kunci Master untuk membentuk kunci enkripsi unik bagi berkas tersebut, sehingga dua proses backup berturut-turut tidak memakai kunci berkas yang identik. Salt bukan nilai rahasia; tanpa Kunci Master yang tersimpan di server, nilai Salt yang menempel pada awal berkas di Ceph RGW tidak dapat dipakai untuk membuka isi data.

```mermaid
flowchart TD
    Noise["Sumber Entropi Fisik Perangkat Keras\n(Waktu Paket Jaringan, Operasi Disk, Variasi Siklus CPU)"] --> Kernel["Penampung Acak Kernel Linux (/dev/urandom)"]
    Kernel --> Gen["Pembangkit Acak Kriptografis (ChaCha20 DRBG)\nMelalui Fungsi os.urandom(16)"]
    Gen --> Salt["Output: 16 Byte Angka Acak Murni (Salt)"]
    Salt --> Use1["Ditempel pada 16 Byte Terdepan Berkas di Ceph RGW"]
    Salt --> Use2["Digabungkan dengan Kunci Master untuk Membentuk Kunci Berkas"]
```

* **Rincian Teknis:** Menggunakan `os.urandom(16)` (syscall `getrandom()` pada kernel Linux), bukan generator acak biasa seperti `random()`, sehingga keluaran tidak berpola dan tidak dapat ditebak.

---

### 3.6 Kunci Enkripsi Khusus Berkas ($K_{\text{file}}$)

* **Penjelasan Langsung:**  
  Server menggabungkan **Kunci Master** dan **Salt** secara berurutan, lalu mengacak campurannya melalui fungsi **SHA-256** dan mengambil **16 byte pertama** sebagai **Kunci Berkas** (128 bit). Kunci inilah yang dipakai langsung oleh algoritma AES-128-GCM untuk mengunci dan membuka satu berkas tertentu, kemudian langsung dilepas dari RAM setelah proses selesai.

```mermaid
flowchart TD
    Kmaster["Kunci Master (dari .env / DEK)"] --> Concat["1. Gabungkan Berurutan: Kunci Master + Salt"]
    Salt["Salt 16 Byte"] --> Concat
    Concat --> Hash["2. Acak Campuran dengan SHA-256\n(Menghasilkan 32 Byte Intisari Hash)"]
    Hash --> Cut["3. Ambil 16 Byte Pertama (128-bit)\n(Menyesuaikan Panjang Kunci Standar AES-128)"]
    Cut --> Kfile["Output: Kunci Khusus Berkas (K_file) di RAM"]
```

* **Rincian Teknis:** Mengikuti fungsi `derive_file_key` pada [`payload_crypto.py`](file:///opt/network-backup/backend/app/crypto/payload_crypto.py#L76-L81):  
  $$K_{\text{file}} = \text{SHA-256}(K_{\text{master}} \parallel S)[0 \dots 15] \quad (16\text{ Byte / }128\text{ bit})$$

---

### 3.7 Angka Pengacak Awal Enkripsi / *IV — Initialization Vector* (12 Byte)

* **Penjelasan Langsung:**  
  **IV** adalah 12 byte angka acak yang menjadi posisi awal pengacakan dalam mode Counter AES-128-GCM. Kehadiran IV baru pada setiap eksekusi backup menjamin bahwa penguncian dua teks konfigurasi yang sama persis tetap menghasilkan deretan byte terenkripsi yang berbeda di Ceph RGW. IV juga bersifat non-rahasia dan ditempel di berkas agar mesin dekripsi dapat memulai proses pembukaan dari titik awal yang tepat.

```mermaid
flowchart TD
    Kernel["Penampung Acak Kernel Linux (/dev/urandom)"] --> PyUrandom["Pembangkit Acak Kriptografis os.urandom(12)"]
    PyUrandom --> OutIV["Output: IV 12 Byte (96-bit Standar NIST SP 800-38D)"]
    OutIV --> Place["1. Ditempel pada Byte ke-16 s.d. 27 Berkas di Ceph RGW"]
    OutIV --> Counter["2. Menjadi Titik Awal Penghitung Putaran Enkripsi AES-GCM"]
```

* **Rincian Teknis:** Ukuran **12 byte (96 bit)** mengikuti rekomendasi **NIST SP 800-38D Bagian 5.2.1.1**, sehingga blok awal (*counter*) dibentuk langsung dari $J_0 = IV \parallel \text{0x00000001}$ tanpa pemrosesan GHASH tambahan terhadap IV.

---

### 3.8 Mesin Enkripsi AES-128-GCM Menghasilkan Data Tersandi (*Ciphertext* $C$)

* **Penjelasan Langsung:**  
  Dalam mode AES-128-GCM, data konfigurasi tidak dipaksa pas ke kelipatan 16 byte memakai byte pengganjal (*padding*). Sebaliknya, mesin AES-128 memproses kombinasi **IV** dan **Kunci Berkas** melalui 10 putaran enkripsi untuk membentuk aliran angka acak (*keystream*), lalu menggabungkan setiap bit angka acak tersebut dengan bit data terkompresi lewat operasi logika `XOR`. Hasilnya adalah **Ciphertext** dengan ukuran tepat sama dengan data terkompresi aslinya.

```mermaid
flowchart TD
    InP["Data Terkompresi (P_comp)"] --> Split["1. Bagi Menjadi Potongan 16 Byte"]
    InIV["IV 12 Byte"] --> GenJ["2. Susun Blok Penghitung Berurut\n(J_1, J_2, dan seterusnya)"]
    GenJ --> AES10["3. Jalankan 10 Putaran AES-128 pada Blok Penghitung\nMemakai Kunci Berkas (K_file)"]
    InKey["Kunci Berkas (K_file)"] --> AES10
    AES10 --> KS["4. Dihasilkan Aliran Angka Acak (Keystream)"]
    Split --> XOROps["5. Gabungkan Bit Data & Bit Keystream (Operasi XOR)"]
    KS --> XOROps
    XOROps --> OutC["Output: Data Tersandi (Ciphertext C)\nUkuran Tepat Sama Tanpa Padding"]
```

* **Rincian Teknis (FIPS 197 + NIST SP 800-38D):** Blok penghitung $J_i = IV \parallel \text{Counter}_{32}(i+1)$ melewati 10 putaran AES-128 (`SubBytes`, `ShiftRows`, `MixColumns`, `AddRoundKey`) untuk menghasilkan *keystream* $KS_i$, kemudian dihitung $C_i = P_i \oplus KS_i$. Pada blok terakhir yang kurang dari 16 byte, *keystream* cukup dipakai sepanjang sisa byte data.

---

### 3.9 Nilai Pemeriksa Keaslian Data / *Tag Autentikasi GCM* ($T$, 16 Byte)

* **Penjelasan Langsung:**  
  Begitu enkripsi selesai menghasilkan *Ciphertext*, mode GCM langsung menghitung nilai pemeriksa sepanjang **16 byte** bernama **Tag Autentikasi GCM** dengan melibatkan **Kunci Berkas** dan seluruh isi *Ciphertext*.  
  Setiap perubahan minimal 1 bit pada berkas terenkripsi di Ceph RGW—atau kesalahan pada kunci yang dipakai untuk membuka berkas—menyebabkan nilai Tag GCM hasil perhitungan ulang saat dekripsi tidak cocok dengan Tag GCM yang tersimpan. Dalam kondisi tersebut, sistem langsung menghentikan proses dekripsi (*fail-closed*) sehingga isi data tidak dibuka.

```mermaid
flowchart TD
    CIn["Data Tersandi (Ciphertext C)"] --> GHASH["1. Proses Seluruh Blok Ciphertext dengan Fungsi GHASH\nMemakai Subkey Turunan Kunci Berkas (K_file)"]
    Kfile["Kunci Berkas (K_file)"] --> GHASH
    J0["Blok Penghitung Awal J_0"] --> Mask["2. Enkripsi Blok Awal J_0 dengan AES-128\nuntuk Menutup Hasil GHASH (Masking)"]
    Kfile --> Mask
    GHASH --> Comb["3. Gabungkan (Operasi XOR) Menjadi Nilai Pemeriksa"]
    Mask --> Comb
    Comb --> OutTag["Output: Tag Autentikasi GCM (16 Byte)\nDitempel di Bagian Akhir Berkas Ceph RGW"]
```

* **Rincian Teknis (GHASH di $GF(2^{128})$):** Sistem menghitung subkey pengali $H = \text{AES-128}_{K_{\text{file}}}(0^{128})$, melakukan perkalian polinomial biner (*carry-less multiplication*) atas setiap blok *Ciphertext* modulo $R(x) = x^{128} + x^7 + x^2 + x + 1$, lalu melakukan `XOR` dengan $\text{AES-128}_{K_{\text{file}}}(J_0)$ menghasilkan Tag GMAC $T$ sepanjang 16 byte.

---

### 3.10 Berkas Final pada Ceph RGW (*Payload S3*)

* **Penjelasan Langsung:**  
  Keempat komponen biner (**Salt**, **IV**, **Ciphertext**, dan **Tag GCM**) disusun berurutan menjadi satu berkas tunggal untuk diunggah ke Ceph RGW. Seluruh tambahan komponen keamanan ini hanya berjumlah **44 byte** per berkas.

```mermaid
flowchart LR
    A["Salt\n(16 Byte)"] --> Merge["Gabungkan Berurutan\nMenjadi 1 Berkas Biner"]
    B["IV\n(12 Byte)"] --> Merge
    C["Ciphertext\n(Data Tersandi)"] --> Merge
    D["Tag GCM\n(16 Byte)"] --> Merge
    Merge --> F["Berkas Utuh (Ukuran Data + 44 Byte)"]
    F --> G["Unggah ke Bucket Ceph RGW\nMelalui Antarmuka S3-Compatible"]
```

---

## 4. Susunan Byte Berkas di Dalam Bucket Ceph RGW

Setiap file backup terenkripsi yang tersimpan pada bucket Ceph RGW memiliki struktur biner tetap sebagai berikut:

```text
┌────────────────────┬────────────────────┬───────────────────────────────┬────────────────────┐
│   SALT (16 Byte)   │    IV (12 Byte)    │   CIPHERTEXT (M Byte Acak)    │  TAG GCM (16 Byte) │
│    Byte 0 .. 15    │   Byte 16 .. 27    │    Byte 28 .. (Total - 17)    │ Byte -16 .. Akhir  │
└────────────────────┴────────────────────┴───────────────────────────────┴────────────────────┘
│<-------- Bagian Pembuka (28 Byte) ----->│                               │                    │
│<--------------------------- Total Ukuran Berkas di Ceph S3: M + 44 Byte -------------------->│
```

---

## 5. Alur Lengkap Proses Backup (Pengamanan Sebelum Penyimpanan)

Urutan eksekusi yang dijalankan aplikasi NetBackup saat mencadangkan konfigurasi perangkat jaringan adalah:

1. **Pengambilan Konfigurasi:** NetBackup mengambil teks konfigurasi asli ($P$) dari perangkat jaringan melalui koneksi SSH.
2. **Penghitungan Checksum Awal:** NetBackup menghitung nilai **SHA-256** teks asli dan menyimpannya ke database PostgreSQL (`content_sha256`).
3. **Kompresi:** Teks asli dimampatkan menggunakan `zlib Deflate` hingga ukuran berkurang rata-rata 70%–85%.
4. **Pembuatan Salt dan Kunci Berkas:** Sistem membangkitkan **Salt** acak 16 byte, mengambil **Kunci Master / DEK** di RAM, lalu menurunkan **Kunci Berkas** ($K_{\text{file}}$) 128-bit.
5. **Pembuatan IV:** Sistem membangkitkan **IV** acak 12 byte.
6. **Enkripsi dan Pembuatan Tag GCM:** Data terkompresi dienkripsi dengan **AES-128-GCM** menghasilkan **Ciphertext** dan nilai pemeriksa **Tag GCM** (16 byte).
7. **Pengemasan dan Pengunggahan:** Komponen digabung berurutan (`Salt + IV + Ciphertext + Tag GCM`), diunggah ke bucket Ceph RGW, dan metadatanya dicatat pada PostgreSQL.

```mermaid
flowchart TD
    Start(["Mulai: Proses Backup di Aplikasi NetBackup"]) --> Step1["1. Ambil Salinan Konfigurasi Perangkat Jaringan via SSH"]
    Step1 --> Step2["2. Hitung Checksum SHA-256 dari Teks Asli\n(Untuk Nilai Pembanding Saat Pemulihan)"]
    Step2 --> Step3["3. Kompresi Teks dengan zlib Deflate\n(Ukuran Susut 70% - 85% Sebelum Enkripsi)"]
    Step3 --> Step4A["4a. Bangkitkan Salt Acak 16 Byte"]
    Step4A --> Step4B["4b. Muat Kunci Master / DEK ke Memori RAM"]
    Step4B --> Step4C["4c. Hitung Kunci Berkas 128-bit\n(SHA-256 dari Kunci Master + Salt, Ambil 16 Byte Awal)"]
    Step4C --> Step5["5. Bangkitkan IV Acak 12 Byte"]
    Step5 --> Step6["6. Enkripsi Data & Hitung Tag GCM Memakai AES-128-GCM\n(Hasil: Ciphertext + Tag Autentikasi GCM 16 Byte)"]
    Step6 --> Step7["7. Susun Berkas S3: Salt (16B) + IV (12B) + Ciphertext + Tag GCM (16B)"]
    Step7 --> Step8A["8a. Unggah Berkas Terenkripsi ke Bucket Ceph RGW"]
    Step7 --> Step8B[("8b. Simpan Metadata Snapshot & content_sha256 ke PostgreSQL")]
    Step8A --> Success(["Selesai: Backup Terenkripsi Tersimpan pada Ceph RGW"])
    Step8B --> Success
```

---

## 6. Alur Lengkap Proses Pemulihan / *Restore* (Pemeriksaan Dua Tahap)

Sesuai **Batasan Masalah #6** pada penelitian, proses pemulihan pada NetBackup berakhir ketika **file hasil pemeriksaan berhasil diterima oleh administrator** untuk diterapkan kembali sesuai prosedur operasional PT Lucky Mom Indonesia.

1. **Pemilihan Snapshot:** Administrator memilih riwayat salinan konfigurasi yang ingin dipulihkan pada antarmuka NetBackup.
2. **Pengambilan Referensi dan Berkas:** NetBackup mengambil lokasi objek S3 dan nilai `content_sha256` awal dari PostgreSQL, lalu mengunduh file terenkripsi dari bucket Ceph RGW.
3. **Pemisahan Komponen Berkas:** Sistem memisahkan 16 byte pertama (**Salt**), 12 byte berikutnya (**IV**), 16 byte paling akhir (**Tag GCM**), dan bagian tengah (**Ciphertext**).
4. **Penurunan Ulang Kunci Berkas:** Sistem menggabungkan Kunci Master/DEK dengan Salt dari berkas untuk menghitung ulang $K_{\text{file}}$ di RAM.
5. **GERBANG 1 — Pemeriksaan Tag Autentikasi GCM:**
   - Algoritma AES-128-GCM memverifikasi kesesuaian Tag GCM terhadap *Ciphertext* dengan kunci yang aktif.
   - **Saat Tag GCM gagal** (akibat perubahan data ataupun kunci pembuka salah), aplikasi langsung menghentikan pemulihan, menolak keluaran, dan mencatat insiden pada log keamanan.
6. **Dekripsi dan Dekompresi:** Saat Tag GCM dinyatakan sah, data didekripsi dan dikembalikan dari kompresi `zlib` ke bentuk teks konfigurasi semula.
7. **GERBANG 2 — Pemeriksaan Checksum SHA-256:**
   - Aplikasi menghitung **SHA-256** teks hasil dekripsi dan mencocokkannya dengan nilai `content_sha256` yang tercatat di database sebelum enkripsi.
   - **Saat nilai SHA-256 tidak cocok**, aplikasi menghentikan pemulihan dan memberi peringatan agar konfigurasi tidak dipakai.
   - **Saat nilai SHA-256 cocok**, keutuhan teks hasil pemulihan dinyatakan identik dengan konfigurasi awal.
8. **Penyerahan kepada Administrator:** File hasil pemeriksaan diserahkan kepada administrator untuk digunakan sesuai prosedur perusahaan.

```mermaid
flowchart TD
    Start(["Mulai: Permintaan Pemulihan oleh Administrator"]) --> Step1[("1. Ambil Info Objek S3 & Checksum SHA-256 Awal dari Database")]
    Step1 --> Step2["2. Unduh Berkas Terenkripsi dari Bucket Ceph RGW"]
    Step2 --> Step3["3. Pisahkan Bagian Berkas:\nSalt (16B Awal) | IV (12B) | Ciphertext (Tengah) | Tag GCM (16B Akhir)"]
    Step3 --> Step4["4. Hitung Ulang Kunci Berkas di RAM\n(Kunci Master + Salt Melalui SHA-256)"]

    subgraph Gate1 ["GERBANG 1: Pemeriksaan Keaslian Data Terenkripsi (Tag GCM)"]
        Step4 --> CheckTag{"Apakah Tag GCM Cocok\n& Kunci Pembuka Benar?"}
        CheckTag -- "TIDAK COCOK" --> StopTamper["PEMULIHAN DIHENTIKAN\nTag GCM Gagal atau Kunci Salah\nCatat Log Keamanan & Tolak Berkas"]
        CheckTag -- "COCOK" --> Decomp["5. Dekripsi Berhasil & Dekompresi Data (zlib)"]
    end

    subgraph Gate2 ["GERBANG 2: Pemeriksaan Kesesuaian Isi Asli (Checksum SHA-256)"]
        Decomp --> CalcSHA["6. Hitung Ulang Checksum SHA-256 dari Teks Hasil Pemulihan"]
        CalcSHA --> CheckDB{"Apakah SHA-256 Cocok dengan\nCatatan Sebelum Enkripsi?"}
        CheckDB -- "TIDAK COCOK" --> StopAudit["PEMULIHAN DIHENTIKAN\nIsi Berkas Menyimpang dari Data Awal\nIkuti Prosedur Penanganan Tim IT"]
        CheckDB -- "COCOK" --> Ready["Berkas Terbukti Utuh 100% Bit-per-Bit"]
    end

    Ready --> Finish(["Selesai: Berkas Hasil Pemeriksaan Diterima Administrator\n(Digunakan Sesuai Prosedur PT Lucky Mom Indonesia)"])
```

---

## 7. Daftar Tanya Jawab Sistem (Non-Teknis & Sidang Skripsi)

| Pertanyaan | Penjelasan Faktual dan Lugas |
| :--- | :--- |
| **"Apakah isi file backup di Ceph RGW dapat dibaca oleh pihak yang tidak memiliki kunci dekripsi?"** | Tidak. Berbeda dengan NetBackup versi awal yang mengunggah teks pengaturan tanpa enkripsi, pada versi baru seluruh isi berkas diubah menjadi byte acak (*Ciphertext*) oleh AES-128-GCM sehingga tidak ada baris konfigurasi yang terbaca tanpa kunci yang sah. |
| **"Mengapa kompresi dijalankan lebih dulu sebelum enkripsi?"** | Hasil enkripsi AES-128-GCM bersifat acak merata sehingga algoritma kompresi tidak dapat memperkecil ukurannya. Dengan menjalankan kompresi `zlib` lebih dulu (*Compress-then-Encrypt*), ukuran data turun 70%–85% sebelum dienkripsi dan menghemat kapasitas penyimpanan Ceph RGW. |
| **"Mengapa sistem memakai Tag Autentikasi GCM dan Checksum SHA-256 secara bersamaan?"** | Keduanya menjalankan pemeriksaan pada dua tahap yang berbeda: **Tag GCM** memverifikasi keaslian berkas terenkripsi sekaligus kecocokan kunci secara mandiri di tahap dekripsi sebelum data dibuka, sedangkan **Checksum SHA-256** memverifikasi kesamaan isi teks hasil dekompresi terhadap catatan teks asli sebelum enkripsi. |
| **"Apakah penyimpanan Salt dan IV di bagian depan file pada Ceph RGW mengurangi kerahasiaan data?"** | Tidak. Sesuai standar **NIST SP 800-38D**, Salt dan IV merupakan parameter publik non-rahasia. Pembukaan data tetap membutuhkan Kunci Master rahasia yang tidak disimpan di Ceph RGW maupun di dalam file tersebut. |
| **"Mengapa kunci akar disimpan pada file `.env` dan dipisahkan dari database PostgreSQL?"** | Sesuai prinsip pemisahan konfigurasi dan data (*Twelve-Factor App*). Dengan menaruh akar kunci di `.env` berhak akses sistem terbatas, tabel riwayat di PostgreSQL tidak memuat kunci pembuka file di Ceph RGW. |
| **"Mengapa penelitian ini memilih kunci 128-bit (AES-128-GCM)?"** | AES-128 menjalankan 10 putaran enkripsi sehingga latensi proses dan konsumsi CPU server tetap ringan, sementara ruang kuncinya ($2^{128}$ kombinasi) telah memenuhi standar keamanan kriptografi modern. |
| **"Di titik mana alur pemulihan sistem pada penelitian ini berakhir?"** | Mengacu pada Batasan Masalah #6, proses pemulihan berakhir saat file konfigurasi hasil pemeriksaan Tag GCM dan SHA-256 diterima oleh administrator untuk diterapkan ke perangkat sesuai prosedur PT Lucky Mom Indonesia. |

---

## 8. Rancangan Pengujian Sistem (Terkontrol dan Pengamatan Domain Publik 14 Hari)

Evaluasi dilakukan untuk membandingkan kinerja dan ketahanan **NetBackup Versi Awal** (tanpa kompresi dan tanpa enkripsi) dengan **NetBackup Versi Baru** (`zlib` + **AES-128-GCM** + **Checksum SHA-256**) pada dua lingkungan terpisah:

1. **Lingkungan Uji Terkendali (Salinan Backup dan Bucket Khusus Pengujian):**  
   Sesuai **Batasan Masalah #8**, pengujian keamanan dan pengukuran kinerja dilakukan menggunakan salinan backup pada bucket khusus pengujian yang terpisah dari bucket produksi, sehingga berkas backup operasional tidak berubah selama percobaan.
2. **Lingkungan Operasional di Domain Publik (14 Hari Berturut-Turut):**  
   Sesuai **Batasan Masalah #10**, aplikasi operasional yang terpasang pada domain publik diamati melalui catatan log sistem selama **14 hari penuh berturut-turut** ($14 \times 24\text{ jam} = 336\text{ jam}$).

---

### 8.1 Rincian Skenario Pengujian dan Kriteria Kelulusan

#### KELOMPOK A: Pengujian Terkendali (Bucket Khusus Pengujian)

1. **Pengujian 1 — Keterbacaan Berkas (*Confidentiality*): Versi Awal vs Versi Baru**
   * **Objek Uji:** Isi berkas objek mentah di dalam bucket Ceph RGW pada versi awal dan versi baru.
   * **Prosedur:** Membuka objek mentah hasil penyimpanan versi awal dan versi baru tanpa proses dekripsi.
   * **Kriteria Lulus:** Objek versi awal menampilkan teks pengaturan perangkat jaringan secara langsung, sedangkan objek versi baru hanya berisi byte acak yang tidak terbaca.

2. **Pengujian 2 — Waktu Pemrosesan (*Latency* Kompresi, Enkripsi, dan Dekripsi)**
   * **Objek Uji:** Durasi komputasi rata-rata dalam satuan milidetik (`ms`) pada tahap kompresi `zlib`, enkripsi AES-128-GCM, dan dekripsi/dekompresi berulang menggunakan `benchmark_crypto_test.py`.
   * **Kriteria Lulus:** Waktu kompresi, enkripsi, dan dekripsi masing-masing berada di bawah batas 10 ms per berkas konfigurasi.

3. **Pengujian 3 — Perbandingan Ukuran Berkas (*File Size & Storage Efficiency*)**
   * **Objek Uji:** Ukuran file asli (merepresentasikan ukuran simpan versi awal tanpa kompresi), ukuran setelah kompresi `zlib`, dan ukuran final di Ceph RGW (`Ciphertext + 44 byte`).
   * **Rumus Rasio Penghematan Ruang:**
     $$\text{Rasio Penghematan (\%)} = \left(1 - \frac{\text{Ukuran Final S3}}{\text{Ukuran File Asli}}\right) \times 100\%$$
   * **Kriteria Lulus:** Ukuran akhir berkas di Ceph RGW menghasilkan rasio penghematan ruang minimal 60% dibandingkan ukuran teks asli versi awal.

4. **Pengujian 4 — Penggunaan Sumber Daya Server (*CPU Time & CPU Utilization*)**
   * **Objek Uji:** Total waktu pemakaian CPU per siklus (`ms/siklus`) dan persentase utilisasi CPU host (`%`) selama eksekusi berulang 100 siklus enkripsi–dekripsi.
   * **Kriteria Lulus:** Beban pemakaian CPU tetap rendah dan tidak menyebabkan lonjakan beban berlebih pada server backup.

5. **Pengujian 5 — Respons Terhadap Perubahan Data (*Bit-Flipping* Ciphertext)**
   * **Objek Uji:** Salinan berkas terenkripsi yang dimodifikasi 1 byte pada bagian ciphertext (byte indeks ke-35).
   * **Prosedur:** Memasukkan berkas hasil modifikasi tersebut ke fungsi dekripsi `decrypt_payload()`.
   * **Kriteria Lulus:** Proses dekripsi ditolak secara mutlak (*fail-closed*), sistem memunculkan `IntegrityVerificationError` karena verifikasi Tag GCM gagal, tidak ada teks konfigurasi yang keluar, dan kejadian tercatat di log keamanan.

6. **Pengujian 6 — Respons Terhadap Penggunaan Kunci yang Salah (*Wrong Key Test*)**
   * **Objek Uji:** Berkas terenkripsi yang sah yang dicoba didekripsi memakai kunci berbeda dari kunci pengenkripsinya.
   * **Kriteria Lulus:** Verifikasi Tag GCM gagal, fungsi dekripsi melempar `IntegrityVerificationError` tanpa mengeluarkan plaintext, dan kegagalan dicatat pada log keamanan.

7. **Pengujian 7 — Kesesuaian Checksum SHA-256 Hasil Pemulihan**
   * **Objek Uji:** Perbandingan nilai SHA-256 teks asli sebelum enkripsi dengan nilai SHA-256 teks keluaran sesudah dekripsi dan dekompresi (serta penolakan ketika pembanding SHA-256 dibuat berbeda).
   * **Kriteria Lulus:** Pada berkas yang sah, nilai SHA-256 sebelum enkripsi dan setelah pemulihan cocok 100% dan berkas diterima administrator; saat nilai SHA-256 berbeda, pemulihan dihentikan.

---

#### KELOMPOK B: Pengamatan Operasional 14 Hari di Domain Publik

8. **Pengujian 8 — Pengamatan Log Sistem Aplikasi Operasional Selama 14 Hari**
   * **Objek Uji:** Rekaman log audit aplikasi (`system_audit_logs`) dan log akses web server Nginx selama aplikasi beroperasi di domain publik selama **14 hari kalender berturut-turut**.
   * **Data yang Didokumentasikan (Sesuai Batasan Masalah #10):**
     - Aktivitas akses normal dan pemindaian jalur sensitif (antara lain akses ke `/.env`, `/wp-login.php`, `/admin`).
     - Kegagalan autentikasi / percobaan login tidak sah.
     - Permintaan API tanpa izin maupun indikasi payload serangan.
   * **Kriteria Lulus:** Seluruh aktivitas akses, kegagalan, dan indikasi serangan terekam pada log sistem; permintaan tidak sah ditolak oleh aplikasi; layanan backup berjalan tanpa gangguan layanan; serta tidak ditemukan kebocoran ataupun perubahan data pada bucket Ceph RGW.

---

### 8.2 Flowchart Alur Pelaksanaan Pengujian Sistem

```mermaid
flowchart TD
    Start(["Mulai: Rangkaian Pengujian Sistem BAB I"]) --> EnvChoice{"Dua Lingkungan Pengujian"}

    EnvChoice -->|"Lingkungan 1: Uji Terkendali\n(Salinan Backup & Bucket Uji Khusus)"| T1["Uji 1: Periksa Keterbacaan Berkas di Ceph RGW\n(Versi Awal Terbaca vs Versi Baru Acak)"]
    T1 --> T234["Uji 2, 3, & 4: Ukur Waktu Proses (ms),\nRasio Ukuran Berkas (%), & Beban CPU"]
    T234 --> T5["Uji 5: Ubah 1 Byte pada Ciphertext Salinan Uji"]
    T5 --> GateT5{"Apakah Tag GCM\nMenolak Dekripsi?"}
    GateT5 -- "TIDAK" --> Fail1["GAGAL: Perubahan Data Lolos"]
    GateT5 -- "YA (Ditolak)" --> T6["Uji 6: Jalankan Dekripsi Memakai Kunci Salah"]
    T6 --> GateT6{"Apakah Kunci Salah\nDitolak Mutlak?"}
    GateT6 -- "TIDAK" --> Fail2["GAGAL: Kunci Salah Lolos"]
    GateT6 -- "YA (Ditolak)" --> T7["Uji 7: Cocokkan Checksum SHA-256\nSebelum Enkripsi vs Sesudah Pemulihan"]
    T7 --> PassCtrl["LULUS UJI TERKENDALI\n(Data Utuh 100% & Diterima Administrator)"]

    EnvChoice -->|"Lingkungan 2: Operasional Domain Publik\n(14 Hari Berturut-Turut)"| T8Start["Uji 8: Operasikan NetBackup di Domain Publik"]
    T8Start --> T8Log["Kumpulkan Log Audit Aplikasi & Log Nginx\nSelama 14 x 24 Jam (336 Jam)"]
    T8Log --> T8Eval["Rekap Aktivitas Akses, Kegagalan Login,\nPermintaan Tidak Sah, & Indikasi Serangan"]
    T8Eval --> PassPub["LULUS PENGAMATAN 14 HARI\n(Aktivitas Tercatat, Serangan Ditolak, Layanan Stabil)"]

    PassCtrl --> Final(["Selesai: Seluruh Hasil Pengujian Siap Dianalisis pada BAB IV"])
    PassPub --> Final
```

---

### 8.3 Template Tabel Hasil Pengujian untuk Laporan Skripsi (BAB IV)

*(Isi seluruh sel bertanda `...` sesuai keluaran aktual eksekusi `benchmark_crypto_test.py` dan rekap log sistem 14 hari pada periode pengujian.)*

#### Tabel 8.1: Perbandingan Keterbacaan, Efisiensi Ukuran, Waktu Proses, & Sumber Daya (Versi Awal vs Versi Baru)
| Sampel Perangkat Uji | Ukuran Asli / Versi Awal (Byte) | Ukuran Terkompresi `zlib` (Byte) | Ukuran Akhir S3 / Versi Baru (Byte) | Penghematan Storage (%) | Waktu Kompresi (ms) | Waktu Enkripsi (ms) | Waktu Dekripsi (ms) | Beban CPU / Siklus | Keterbacaan Berkas Mentah |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Sampel Uji 1 (`...`) | `...` | `...` | `...` | `... %` | `... ms` | `... ms` | `... ms` | `... ms (... %)` | Awal: Terbaca / Baru: **Tidak Terbaca** |
| Sampel Uji 2 (`...`) | `...` | `...` | `...` | `... %` | `... ms` | `... ms` | `... ms` | `... ms (... %)` | Awal: Terbaca / Baru: **Tidak Terbaca** |

#### Tabel 8.2: Pengujian Ketahanan Keamanan & Kesesuaian Pemulihan (Bucket Khusus Pengujian)
| ID Uji | Skenario Pengujian | Kondisi Masukan | Respons yang Diharapkan | Hasil Aktual Tercatat | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **SEC-01** | Perubahan Data (*Bit-Flipping*) | Ubah 1 byte ciphertext pada indeks 35 | Pemeriksaan Tag GCM gagal; dekripsi berhenti dengan `IntegrityVerificationError` | `...` | `PASS / FAIL` |
| **SEC-02** | Penggunaan Kunci Salah | Dekripsi berkas sah memakai kunci berbeda | Pemeriksaan Tag GCM gagal; akses ditolak mutlak tanpa kebocoran plaintext | `...` | `PASS / FAIL` |
| **INT-01** | Kesesuaian Checksum SHA-256 | Dekripsi normal objek uji dari bucket Ceph RGW | Checksum SHA-256 hasil pemulihan identik dengan catatan awal; berkas diterima admin | `...` | `PASS / FAIL` |

#### Tabel 8.3: Rekapitulasi Pengamatan Log Sistem Domain Publik Selama 14 Hari
| Rentang Waktu | Kategori Aktivitas / Indikasi yang Teramati | Jumlah Kejadian | Respons Aplikasi & Status Keamanan | Keterangan |
| :--- | :--- | :---: | :--- | :--- |
| **Hari 1 – 3** | Pemindaian path sensitif (*bot scanning*) | `...` | `...` | `...` |
| **Hari 4 – 7** | Percobaan login gagal / tidak sah | `...` | `...` | `...` |
| **Hari 8 – 11** | Permintaan API tidak sah / indikasi serangan payload | `...` | `...` | `...` |
| **Hari 12 – 14** | Aktivitas anomali lain & evaluasi stabilitas layanan | `...` | `...` | `...` |
| **TOTAL (14 HARI)** | **Seluruh Aktivitas Tercatat Selama 336 Jam** | **`...`** | **`...`** | **`...`** |
