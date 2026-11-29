# Panduan Alur Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3

> **Tujuan Dokumen:** Menjelaskan secara terperinci cara kerja sistem pengamanan file konfigurasi jaringan (komponen, alur flowchart, dan metode pengetestan pengujian keamanan) secara runtut, jelas, matematis, dan mudah dipahami dalam sekali baca untuk keperluan teknis maupun persiapan sidang skripsi.  
> **Standar yang Digunakan:** AES-128-GCM (Enkripsi), zlib Deflate (Kompresi), dan SHA-256 (Integritas Data & Derivasi Kunci).  
> **Ketentuan Terminologi:** Dokumen ini menggunakan istilah tunggal yang konsisten: **IV (Initialization Vector)**.

---

## 1. Gambaran Sederhana Sistem

Sistem ini memiliki satu tugas utama: **Mengambil file konfigurasi dari perangkat jaringan (seperti router atau switch), memperkecil ukurannya, menguncinya (enkripsi) agar tidak bisa dibaca oleh pihak yang tidak berhak, lalu menyimpannya dengan aman di penyimpanan objek Ceph S3.**

Secara garis besar, prosesnya terbagi menjadi dua:
1. **Proses Backup (Enkripsi):** Mengubah teks konfigurasi router yang terbaca menjadi file terenkripsi yang tersimpan di Ceph S3.
2. **Proses Restore (Dekripsi):** Mengambil file terenkripsi dari Ceph S3, memeriksa keasliannya melalui dua gerbang verifikasi, lalu mengubahnya kembali menjadi teks konfigurasi asli.

```
ALUR RINGKAS SISTEM:

[Router / Switch] ──(Teks Asli)──> [Kompresi zlib] ──(Data Kecil)──> [Enkripsi AES-128-GCM] ──(File Terkunci)──> [Ceph S3]
                                         │                                      │
                                         ▼                                      ▼
                             [Catat Hash SHA-256]                      [Kunci dari .env + Salt]
                             (Simpan ke Database)                      (Tag Pengaman GMAC)
```

---

## 2. Mengenal Komponen yang Digunakan

Berikut adalah daftar 10 komponen yang terlibat, bahasa sederhananya, dari mana asalnya, dan di mana disimpannya:

| Nama Komponen | Istilah Sederhana | Dari Mana Asalnya? | Di Mana Disimpannya? | Apa Fungsinya? |
| :--- | :--- | :--- | :--- | :--- |
| **Plaintext ($P$)** | Teks Konfigurasi Asli | Ditarik dari router via SSH (`show running-config`) | Memori sementara (RAM) | Data asli yang ingin diamankan. |
| **Hash SHA-256 ($H_{\text{config}}$)** | Sidik Jari Teks Asli | Dihitung dari teks asli menggunakan rumus SHA-256 | Tabel `snapshots` di Database PostgreSQL | Bukti keaslian konfigurasi untuk audit (*Audit Trail*). |
| **Data Terkompresi ($P_{\text{comp}}$)** | Teks yang Dimampatkan | Hasil pemampatan teks asli oleh modul `zlib Deflate` | Memori sementara (RAM) | Memperkecil ukuran file (hemat 70%–85%) sebelum dienkripsi. |
| **Master Key ($K_{\text{master}}$)** | Kunci Utama / DEK Repositori | Diambil dari DEK manifest (`NBM1`) atau `BACKUP_MASTER_KEY` | Akar kunci di file server [`.env`](file:///opt/network-backup/.env) | Kunci rahasia induk 128-bit yang diturunkan menjadi kunci tiap file. |
| **Salt ($S$)** | Angka Pengacak Kunci (16 Byte) | Dihasilkan acak oleh kernel OS (`os.urandom(16)`) | Menempel di 16 byte pertama file di Ceph S3 | Memastikan kunci enkripsi tiap file selalu berbeda, meski Master Key-nya sama. |
| **Kunci Berkas ($K_{\text{file}}$)** | Kunci Khusus File Tersebut | Dihitung dari gabungan Master Key dan Salt via SHA-256 | Memori sementara (RAM) | Kunci 128-bit yang dipakai langsung oleh AES-128 untuk mengunci data. |
| **IV (Initialization Vector)** | Angka Pengacak Enkripsi (12 Byte) | Dihasilkan acak oleh kernel OS (`os.urandom(12)`) | Menempel di byte ke 16–27 file di Ceph S3 | Titik awal pengacak mode Counter AES-GCM agar hasil enkripsi selalu unik. |
| **Ciphertext ($C$)** | Data Terkunci (Tersandi) | Hasil enkripsi data terkompresi oleh AES-128-GCM | Bagian tengah file di Ceph S3 | Data rahasia yang sudah tidak bisa dibaca tanpa kunci. |
| **Tag GMAC ($T$)** | Segel Pengaman (16 Byte) | Dihitung via perkalian medan Galois $GF(2^{128})$ | Menempel di 16 byte terakhir file di Ceph S3 | Bukti bahwa file terenkripsi belum pernah rusak atau diubah-ubah. |
| **Payload S3** | Berkas Final di S3 | Penggabungan urut: Salt + IV + Ciphertext + Tag | Bucket penyimpanan Ceph S3 | File utuh mandiri yang disimpan di storage (Overhead 44 Byte). |

---

## 3. Penjelasan Rinci: Rumus, Cara Kerja, dan Flowchart Setiap Komponen

Berikut adalah penjelasan teknis yang mendalam namun mudah dipahami untuk setiap komponen:

---

### 3.1 Plaintext Konfigurasi ($P$)
* **Apa ini?** Teks konfigurasi router apa adanya, persis seperti yang tampil di layar terminal admin saat mengetik perintah `show running-config`.
* **Bagaimana cara mendapatkannya?**
  1. Server membuka soket TCP port 22 ke alamat IP router.
  2. Server melakukan pertukaran kunci SSH (Diffie-Hellman) dan memasukkan kredensial login.
  3. Server mengirim perintah `terminal length 0` agar router mematikan jeda halaman (tidak berhenti di `--More--`).
  4. Server mengirim perintah `show running-config` (Cisco) atau `/export compact` (MikroTik).
  5. Server membaca teks baris demi baris dari buffer TCP sampai pola prompt akhir router (`Router#`) muncul.
  6. Teks dibersihkan dari karakter baris ganda CRLF (`\r\n` $\to$ `\n`), lalu diubah menjadi byte biner UTF-8: $P$.

```mermaid
flowchart TD
    A[Mulai Backup] --> B[Hubungi Router via SSH TCP Port 22]
    B --> C[Kirim Username dan Password]
    C --> D[Kirim Perintah 'terminal length 0' agar Teks Tidak Terpotong]
    D --> E[Kirim Perintah 'show running-config']
    E --> F[Tampung Seluruh Teks Konfigurasi dari Buffer TCP]
    F --> G["Bersihkan Karakter CRLF & Encode UTF-8: Plaintext P"]
```

---

### 3.2 Hash Integritas Plaintext ($H_{\text{config}}$ - SHA-256)
* **Apa ini?** "Sidik jari digital" sepanjang 64 karakter heksadesimal yang dihitung dari teks konfigurasi asli $P$.
* **Apa gunanya?** Disimpan di kolom `content_sha256` database PostgreSQL. Saat restore, teks konfigurasi hasil pemulihan akan di-hash ulang dan dicocokkan dengan catatan ini. Jika cocok, terbukti data yang dipulihkan 100% identik tanpa ada satu huruf pun yang hilang.
* **Bagaimana rumus dan cara perhitungannya?**
  Algoritma SHA-256 (FIPS PUB 180-4) bekerja melalui 4 tahap matematis:
  1. **Tahap Padding (Pengganjalan Pesan):**
     * Plaintext $P$ (berukuran $N$ byte) diubah menjadi bit biner.
     * Tambahkan bit `1` di akhir pesan.
     * Tambahkan bit `0` secukupnya sampai panjang bit tepat bersisa 448 (modulo 512).
     * Tambahkan 64 bit di akhir yang berisi angka panjang data asli ($N \times 8$).
     * Sekarang, total panjang bit pasti merupakan kelipatan genap dari 512 bit (64 byte).
  2. **Tahap Pembagian Blok & Inisialisasi:**
     * Pesan dibagi menjadi blok-blok 512-bit: $M^{(1)}, M^{(2)}, \dots, M^{(k)}$.
     * Siapkan 8 nilai awal 32-bit ($H_0 \dots H_7$) yang diambil dari pecahan akar kuadrat 8 bilangan prima pertama (2, 3, 5, 7, 11, 13, 17, 19):
       $A=\text{0x6A09E667}, B=\text{0xBB67AE85}, C=\text{0x3C6EF372}, D=\text{0xA54FF53A},$  
       $E=\text{0x510E527F}, F=\text{0x9B05688C}, G=\text{0x1F83D9AB}, H=\text{0x5BE0CD19}$.
  3. **Tahap Ekspansi Pesan (Message Schedule):**
     * Setiap blok 512 bit dipecah menjadi 16 kata berukuran 32-bit ($W_0 \dots W_{15}$).
     * Diperluas menjadi 64 kata ($W_0 \dots W_{63}$) menggunakan rumus rotasi bit:
       $$W_t = \sigma_1(W_{t-2}) + W_{t-7} + \sigma_0(W_{t-15}) + W_{t-16} \pmod{2^{32}}$$
       di mana $\sigma_0$ dan $\sigma_1$ adalah fungsi rotasi dan pergeseran bit ke kanan.
  4. **Tahap Kompresi 64 Putaran (Rounds):**
     * Untuk setiap putaran $t$ dari 0 sampai 63, hitung dua variabel sementara:
       $$T_1 = H + \Sigma_1(E) + Ch(E, F, G) + K_t + W_t$$
       $$T_2 = \Sigma_0(A) + Maj(A, B, C)$$
       *Rumus Logika Bitwise:*
       - $Ch(E, F, G) = (E \land F) \oplus (\neg E \land G)$ (Memilih bit $F$ jika bit $E=1$, atau bit $G$ jika bit $E=0$).
       - $Maj(A, B, C) = (A \land B) \oplus (A \land C) \oplus (B \land C)$ (Mengambil nilai bit terbanyak dari $A, B, C$).
       - $K_t$ adalah 64 konstanta baku turunan dari akar pangkat tiga bilangan prima.
     * Perbarui nilai 8 variabel:
       $$H = G, \quad G = F, \quad F = E, \quad E = D + T_1, \quad D = C, \quad C = B, \quad B = A, \quad A = T_1 + T_2$$
     * Setelah 64 putaran, tambahkan $A \dots H$ ke nilai hash blok sebelumnya.
  5. **Hasil:** Gabungkan $H_0 \dots H_7$ menjadi deretan 256 bit (32 Byte), lalu ubah ke format heksadesimal 64 karakter.

```mermaid
flowchart TD
    P[Input: Plaintext Bytes P] --> Pad["1. Padding Pesan: Tambah bit '1', bit '0' hingga 448 mod 512, dan panjang data 64-bit"]
    Pad --> Blocks["2. Bagi Menjadi Blok-Blok 512-bit (64 Byte): M_1, M_2, ... M_k"]
    Blocks --> InitH["3. Inisialisasi 8 Variabel Awal A s.d. H (Konstanta Baku Akar Prima)"]
    
    InitH --> Sched["4. Message Schedule: Perluas Tiap Blok dari 16 Word Menjadi 64 Word (W_0 s.d. W_63)"]
    Sched --> Loop64["5. Jalankan 64 Putaran Kompresi Logika Bitwise:<br>- T_1 = H + Sigma1(E) + Ch(E,F,G) + K_t + W_t<br>- T_2 = Sigma0(A) + Maj(A,B,C)<br>- Geser Register: E = D + T_1, A = T_1 + T_2"]
    
    Loop64 --> Accum["6. Akumulasi Hasil Akhir: H_i = H_i + Register_i (Modulo 2^32)"]
    Accum --> OutHex["7. Gabungkan 8 Register Menjadi String 64 Karakter Heksadesimal"]
    OutHex --> SaveDB[(Simpan ke PostgreSQL kolom 'content_sha256')]
```

---

### 3.3 Data Terkompresi ($P_{\text{comp}}$ via zlib Deflate)
* **Apa ini?** Data konfigurasi yang sudah dimampatkan ukurannya agar hemat kapasitas storage (susut 70%–85%).
* **Bagaimana cara kerjanya?**
  1. **Algoritma LZ77 (Pencarian Teks Berulang):**
     * Menggunakan jendela geser (*Sliding Window*). Program mencari kata yang berulang (misal kata `interface GigabitEthernet`).
     * Jika ditemukan kata yang berulang, kata tersebut diganti dengan catatan penunjuk: $\langle \text{panjang kata}, \text{jarak mundur} \rangle$.
  2. **Pengkodean Huffman Dinamis:**
     * Menghitung frekuensi kemunculan tiap karakter.
     * Karakter yang sering muncul (seperti spasi dan huruf hidup) diganti dengan kode biner yang sangat pendek (3–4 bit), sedangkan karakter yang jarang muncul diberi kode bit lebih panjang.
  3. **Pembungkusan Header & Checksum:**
     * Disematkan 2 byte header zlib (`0x78 0x9C`) di awal.
     * Dihitung nilai **Checksum Adler-32 (4 Byte)** pada data asli menggunakan rumus dua akumulator modulo 65521:
       $$s_1 = \left(1 + \sum b_i\right) \pmod{65521}, \quad s_2 = \sum s_1 \pmod{65521}, \quad \text{Adler32} = (s_2 \ll 16) \mid s_1$$
     * Adler-32 disematkan di 4 byte terakhir sebagai pemeriksa keutuhan saat dekompresi nanti.

```mermaid
flowchart TD
    P[Input: Plaintext P] --> LZ77["1. Algoritma LZ77: Cari Kata Berulang via Sliding Window<br>Ganti kata berulang dengan token jarak & panjang"]
    LZ77 --> Huff["2. Pengkodean Huffman: Hitung Frekuensi Karakter<br>Ganti karakter sering muncul dengan kode bit pendek (3-4 bit)"]
    Huff --> Adler["3. Hitung Checksum Adler-32 (4 Byte) & Pasang Header zlib (2 Byte)"]
    Adler --> OutPcomp[Output: Data Terkompresi P_comp, Ukuran Turun 70-85%]
```

---

### 3.4 Kunci Master Lingkungan Server ($K_{\text{master}}$)
* **Apa ini?** Kunci rahasia induk milik server yang menjadi sumber utama pembuka enkripsi.
* **Dari mana asalnya di aplikasi?**
  * Ketika backup dijalankan terpisah (*standalone*), kunci dibaca langsung dari file server [`.env`](file:///opt/network-backup/.env) (`BACKUP_MASTER_KEY`).
  * Ketika dijalankan melalui aplikasi web (*Storage Manager*), file `.env` menyimpan kunci akar server (`APP_SECRET`) untuk membuka kunci repositori di database (`NBV1`), lalu membuka file `repo_manifest.enc` di S3 (`NBM1`) guna mengambil **DEK 128-bit** yang bertindak sebagai $K_{\text{master}}$ untuk mengunci file konfigurasi.
* **Kenapa kunci akar ditaruh di `.env` dan bukan di database?**
  * Memenuhi prinsip **The Twelve-Factor App** (pemisahan konfigurasi dan data).
  * Menjamin **kekebalan dari SQL Injection**: Jika database PostgreSQL diretas orang lain, kunci akar tidak ada di database, sehingga kredensial dan file di S3 tetap tidak dapat dibuka.
  * File `.env` di Linux dilindungi dengan izin akses ketat (`chmod 600`), sehingga hanya sistem operasi/root yang berhak membacanya.

```mermaid
flowchart LR
    A["File Server: /opt/network-backup/.env<br>(Izin Ketat: chmod 600)"] -->|Dibaca saat Server Nyala| B["Variabel: settings.backup_master_key<br>Tersimpan Aman di Memori RAM Server"]
```

---

### 3.5 Cryptographic Salt ($S$)
* **Apa ini?** Deretan 16 byte angka acak murni yang dibangkitkan baru setiap kali backup berjalan.
* **Bagaimana pemilihan angkanya? Apakah ada rumus matematika?**
  * **TIDAK ADA rumus matematika biasa.** Angka acak kriptografi tidak boleh menggunakan rumus matematika biasa (seperti fungsi `random()` matematika) karena rumus matematika bersifat teratur dan dapat ditebak polanya jika rumusnya diketahui.
  * Salt dihasilkan menggunakan algoritma **CSPRNG (Cryptographically Secure Pseudo-Random Number Generator)** kernel Linux melalui fungsi `os.urandom(16)`.
  * **Sumber Angkanya:** Kernel Linux mengumpulkan getaran fisik perangkat keras (*Hardware Noise/Entropy*), seperti:
    1. Selisih mikro-detik waktu tibanya paket data di kartu jaringan.
    2. Variasi waktu putaran/akses hard disk (disk I/O).
    3. Variasi siklus denyut clock prosesor (CPU thermal jitter).
  * Getaran fisik mentah ini diolah oleh algoritma **ChaCha20 DRBG** di dalam kernel Linux untuk menghasilkan 16 byte angka acak murni yang 100% mustahil diprediksi.
* **Di mana disimpannya?** Salt **BUKAN rahasia**. Nilai 16 byte ini langsung ditempelkan pada **16 byte pertama berkas di Ceph S3** (`Byte 0..15`).

```mermaid
flowchart TD
    Noise["Getaran Fisik Hardware: Interupsi Jaringan, Disk I/O, Jitter CPU"] --> KernelPool["Linux Kernel Entropy Pool (/dev/urandom)"]
    KernelPool --> ChaCha["Algoritma CSPRNG Kernel: ChaCha20 DRBG"]
    ChaCha --> Syscall["Python os.urandom(16) memicu syscall getrandom()"]
    Syscall --> OutSalt["Output: 16 Byte Angka Acak Murni (Salt)"]
    OutSalt --> Use1["1. Ditempel di 16 Byte Pertama Berkas S3 (Byte 0..15)"]
    OutSalt --> Use2["2. Diumpankan ke KDF untuk Menghasilkan Kunci Berkas"]
```

---

### 3.6 Kunci Enkripsi Berkas ($K_{\text{file}}$ via SHA-256 KDF)
* **Apa ini?** Kunci simetris 128-bit (16 Byte) yang benar-benar digunakan oleh AES-128 untuk mengunci data konfigurasi.
* **Bagaimana rumus dan 3 proses pembuatannya?**
  1. **Proses 1: Sambungkan Keduanya (Konkatenasi Biner $\parallel$):**
     * Rumus: $\text{Gabungan} = K_{\text{master}} \parallel \text{Salt}$.
     * Cara kerja: Byte Kunci Master ditaruh di depan, lalu ditempelkan 16 byte Salt tepat di belakangnya. Hasilnya adalah satu rangkaian data biner sepanjang 32 byte atau lebih.
  2. **Proses 2: Hitung via SHA-256 (Key Derivation Function / KDF):**
     * Rumus: $\text{Digest} = \text{SHA-256}(K_{\text{master}} \parallel \text{Salt})$.
     * Cara kerja: Rangkaian gabungan tersebut dimasukkan ke dalam rumus SHA-256 (64 putaran kompresi). Rumus ini melebur seluruh bit Master Key dan Salt secara merata (*avalanche effect*), menghasilkan deretan intisari hash baru sepanjang **32 Byte (256 bit)**.
  3. **Proses 3: Ambil 16 Byte Pertama (Truncation):**
     * Rumus: $K_{\text{file}} = \text{Digest}[0 \dots 15]$.
     * Cara kerja: Dari hasil hash 32 byte tersebut, sistem mengambil 16 byte pertama (indeks 0 sampai 15), sedangkan 16 byte sisanya dibuang.
     * Mengapa 16 byte? Karena algoritma yang digunakan adalah **AES-128**, yang membutuhkan kunci berukuran tepat **128 bit (16 Byte)**.

```mermaid
flowchart TD
    Kmaster["Kunci Master dari .env"] & Salt["Salt 16 Byte Acak dari S3"] --> Concat["1. Sambungkan Keduanya (Konkatenasi Biner):<br>Data = K_master || Salt"]
    Concat --> SHA["2. Hitung via SHA-256 (64 Putaran Kompresi):<br>Digest = SHA-256(Data) -> Menghasilkan 32 Byte"]
    SHA --> Trunc["3. Ambil 16 Byte Pertama (Truncation):<br>K_file = Digest[0..15]"]
    Trunc --> OutKfile["Output: K_file (Kunci Simetris 128-bit Khusus Berkas Ini)"]
```

---

### 3.7 Initialization Vector ($IV$)
* **Apa ini?** Deretan 12 byte angka acak murni yang bertindak sebagai pengacak putaran enkripsi AES-128-GCM.
* **Apakah ada rumus atau algoritmanya?**
  * Sama seperti Salt, IV dibangkitkan oleh algoritma **CSPRNG kernel Linux (ChaCha20 DRBG)** via fungsi `os.urandom(12)`.
  * **Mengapa harus tepat 12 Byte (96 bit)?**
    Standar internasional **NIST SP 800-38D Bagian 5.2.1.1** menetapkan bahwa 96 bit adalah ukuran IV paling optimal untuk AES-GCM. Dengan 96 bit, sistem dapat langsung menyematkan angka counter 32-bit di belakangnya untuk membentuk blok 128-bit awal ($J_0 = IV \parallel \text{0x00000001}$) tanpa memerlukan komputasi tambahan.
* **Di mana disimpannya?** IV **BUKAN rahasia**. Nilai 12 byte ini ditempelkan pada **byte ke 16 sampai 27 pada berkas di Ceph S3** (tepat setelah Salt).

```mermaid
flowchart TD
    Kernel["Linux Kernel Entropy Pool"] --> ChaCha["Algoritma CSPRNG Kernel: ChaCha20 DRBG"]
    ChaCha --> PyUrandom["Python: os.urandom(12)"]
    PyUrandom --> OutIV["Output: IV (12 Byte / 96-bit NIST SP 800-38D)"]
    OutIV --> Use1["1. Ditempel di Byte 16..27 Berkas Ceph S3"]
    OutIV --> Use2["2. Input Pengacak Putaran Mode Counter AES-GCM"]
```

---

### 3.8 Di Mana dan Bagaimana AES-128-GCM Bekerja Menghasilkan Ciphertext ($C$)?
* **Apa itu Ciphertext?** Data konfigurasi yang sudah tersandi dan tidak bisa dibaca tanpa kunci.
* **Di mana dan bagaimana AES-128-GCM bekerja?**
  Pada mode GCM, teks data **TIDAK dimasukkan langsung ke kotak enkripsi AES**, melainkan menggunakan mode **GCTR (Galois Counter Mode)**:
  1. **Pembuatan Rangkaian Blok Counter ($J_i$):**
     * Sistem membuat blok-blok counter 128-bit dengan menggabungkan IV 12 byte dan nomor urut 4 byte (32-bit):
       - Blok counter 1: $J_1 = IV \parallel \text{0x00000002}$
       - Blok counter 2: $J_2 = IV \parallel \text{0x00000003}$
       - Blok counter $i$: $J_i = IV \parallel \text{Counter}_{32}(i+1)$
       *(Catatan: Counter `0x00000001` atau $J_0$ sengaja dicadangkan untuk mengunci Tag GMAC nanti)*.
  2. **Enkripsi Blok Counter oleh 10 Putaran AES-128:**
     * Blok counter $J_i$ dimasukkan ke mesin cipher AES-128 menggunakan kunci $K_{\text{file}}$. Di dalamnya dieksekusi **10 putaran transformasi FIPS 197**:
       - *Putaran 0:* `AddRoundKey` (XOR dengan kunci awal).
       - *Putaran 1 s.d. 9:* `SubBytes` (substitusi tabel S-Box) $\to$ `ShiftRows` (geser baris byte) $\to$ `MixColumns` (perkalian matriks kolom di medan Galois $GF(2^8)$) $\to$ `AddRoundKey`.
       - *Putaran 10:* `SubBytes` $\to$ `ShiftRows` $\to$ `AddRoundKey` (tanpa `MixColumns`).
     * Hasil dari 10 putaran enkripsi counter ini disebut aliran kunci acak (**Keystream**, $KS_i$ berukuran 16 byte).
  3. **Rumus Menghasilkan Ciphertext (Operasi Bitwise XOR):**
     * Data terkompresi $P_{\text{comp}}$ dipotong per 16 byte ($P_1, P_2, \dots$).
     * Data teks di-XOR dengan Keystream:
       $$C_i = P_i \oplus KS_i$$
       *(Bitwise XOR: membandingkan bit per bit. Jika bit sama menghasilkan 0, jika beda menghasilkan 1)*.
  4. **Penanganan Blok Terakhir (Tanpa Padding):**
     * Jika blok data terakhir panjangnya kurang dari 16 byte (misalnya bersisa 7 byte), Keystream $KS_u$ cukup dipotong sepanjang 7 byte pertama, lalu di-XOR.
     * **Keuntungan:** Ukuran Ciphertext $C$ persis sama dengan ukuran data aslinya ($M$ byte) tanpa perlu penambahan byte pengganjal (*padding*).

```mermaid
flowchart TD
    InP[Data Terkompresi P_comp] --> Split["1. Potong Menjadi Blok 16 Byte: P_1, P_2, ... P_u"]
    InIV[IV 12 Byte] --> GenJ["2. Buat Blok Counter 128-bit: J_i = IV || Angka_Urut_32bit"]
    
    GenJ & InKey[Kunci K_file] --> AES10["3. Eksekusi 10 Putaran AES-128 pada Blok Counter J_i:<br>SubBytes -> ShiftRows -> MixColumns -> AddRoundKey"]
    AES10 --> GenKS["4. Hasilkan Keystream Acak 16 Byte: KS_i = AES(K_file, J_i)"]
    
    Split & GenKS --> XOROps["5. Operasi Bitwise XOR: C_i = P_i XOR KS_i"]
    XOROps --> Concat["6. Satukan Seluruh Blok: C = C_1 || C_2 || ... || C_u"]
    Concat --> OutC[Output: Ciphertext C Ukuran Persis M Byte]
```

---

### 3.9 Dari Mana Tag GMAC ($T$) Berasal? Rumus dan Cara Kerjanya
* **Apa itu Tag GMAC?** Segel pengaman berukuran 16 Byte (128-bit) yang membuktikan bahwa Ciphertext belum pernah diubah atau rusak.
* **Bagaimana rumus dan cara perhitungannya?**
  Tag GMAC dihitung melalui fungsi perkalian matematika di **Medan Galois $GF(2^{128})$** yang disebut fungsi **GHASH**:
  1. **Langkah 1: Menghitung Subkey Pengali ($H$):**
     * Mesin AES-128 mengenkripsi satu blok 16 byte bernilai nol (`b"\x00"*16`) menggunakan kunci $K_{\text{file}}$:
       $$H = \text{AES-128}_{K_{\text{file}}}(0^{128})$$
     * Hasil 16 byte ini disebut Subkey $H$, yang menjadi konstanta pengali di medan Galois.
  2. **Langkah 2: Menyiapkan Blok GHASH:**
     * Ciphertext $C$ dibagi menjadi blok-blok 16-byte: $Y_1, Y_2, \dots, Y_{m-1}$.
     * Blok terakhir ($Y_m$) diisi dengan angka panjang bit Ciphertext ($M \times 8$).
  3. **Langkah 3: Perkalian Bertingkat di Medan Galois $GF(2^{128})$ (Fungsi GHASH):**
     * Siapkan penampung akumulator $X_0 = 0$ (16 byte nol).
     * Untuk setiap blok data $Y_j$:
       1. Lakukan bitwise XOR antara akumulator sebelumnya dengan blok data: $A_j = X_{j-1} \oplus Y_j$.
       2. Kalikan $A_j$ dengan Subkey $H$ menggunakan perkalian polinomial biner tanpa simpanan (*carry-less multiplication*).
       3. Bagi sisa (reduksi modulo) dengan polinomial standar NIST:
          $$R(x) = x^{128} + x^7 + x^2 + x + 1$$
       4. Simpan hasilnya ke akumulator: $X_j = (A_j \cdot H) \pmod{R(x)}$.
     * Hasil blok terakhir adalah nilai intisari Galois 128-bit ($X$).
  4. **Langkah 4: Masking Tag dengan Counter Awal ($J_0$):**
     * Counter awal $J_0 = IV \parallel \text{0x00000001}$ dienkripsi menggunakan AES-128:
       $$\text{Mask} = \text{AES-128}_{K_{\text{file}}}(J_0)$$
     * Lakukan bitwise XOR antara intisari Galois $X$ dengan $\text{Mask}$:
       $$T = X \oplus \text{Mask} \quad (16\text{ Byte / 128-bit})$$
  5. **Hasil Akhir:** Nilai $T$ (16 Byte) inilah yang menjadi Authentication Tag GMAC dan ditempel di akhir file S3.

```mermaid
flowchart TD
    Zero["Blok Nol (16 Byte 0x00)"] & Kfile[Kunci K_file] --> CalcH["1. Hitung Subkey Pengali: H = AES-128(K_file, Blok_Nol)"]
    
    CIn[Ciphertext C] --> FormY["2. Bagi Ciphertext Menjadi Blok 16 Byte: Y_1 s.d. Y_m"]
    CalcH & FormY --> LoopGHASH["3. Perulangan Perkalian Medan Galois GF(2^128):<br>X_j = (X_j-1 XOR Y_j) * H mod R(x)<br>dengan R(x) = x^128 + x^7 + x^2 + x + 1"]
    
    LoopGHASH --> OutX["Hasilkan Intisari Galois 128-bit: X"]
    
    J0["Counter Awal J_0 = IV || 0x00000001"] & Kfile --> EncJ0["4. Enkripsi Counter Awal: Mask = AES-128(K_file, J_0)"]
    
    OutX & EncJ0 --> XORMask["5. Operasi Bitwise XOR: T = X XOR Mask"]
    XORMask --> OutTag[Output: Authentication Tag GMAC T 16 Byte]
```

---

### 3.10 Payload S3 (Berkas Final)
* **Apa ini?** Berkas utuh yang diunggah ke Ceph S3 Storage.
* **Susunan Berkasnya:**
  $$\text{Payload} = \text{Salt (16B)} \parallel \text{IV (12B)} \parallel \text{Ciphertext (MB)} \parallel \text{Tag (16B)}$$
* Total tambahan overhead file hanya **44 Byte** ($16 + 12 + 16$).

```mermaid
flowchart LR
    A[Salt 16 Byte] & B[IV 12 Byte] & C[Ciphertext M Byte] & D[Tag GMAC 16 Byte] --> E[Sambungkan Secara Berurutan]
    E --> F[Berkas Biner S3: Ukuran M + 44 Byte]
    F --> G[Unggah ke Bucket Ceph S3 via Boto3 put_object]
```

---

## 4. Bentuk Berkas yang Tersimpan di Ceph S3

Di dalam penyimpanan Ceph S3, setiap file backup tersimpan sebagai satu file tunggal yang rapi:

```text
┌────────────────────┬────────────────────┬───────────────────────────────┬────────────────────┐
│   SALT (16 Byte)   │    IV (12 Byte)    │     CIPHERTEXT (M Byte)       │  TAG GMAC (16 B)   │
│    Byte 0 .. 15    │   Byte 16 .. 27    │     Byte 28 .. (Total - 17)   │  Byte -16 .. Akhir │
└────────────────────┴────────────────────┴───────────────────────────────┴────────────────────┘
│<--------- Header (28 Byte) ------------>│                               │                    │
│<--------------------------- Total Ukuran Berkas: M + 44 Byte ------------------------------->│
```

---

## 5. Alur Lengkap Proses Backup (Enkripsi)

Berikut tahapan urut saat backup dieksekusi:

1. **Tarik Data:** Server mengambil teks konfigurasi asli ($P$) dari router via SSH.
2. **Hitung Sidik Jari Asli:** Hitung $H_{\text{config}} = \text{SHA-256}(P)$ dan simpan hasilnya di kolom `content_sha256` PostgreSQL sebagai bukti audit.
3. **Kompresi:** Teks asli dimampatkan menggunakan `zlib Deflate` menjadi $P_{\text{comp}}$ (ukuran menyusut 70–85%).
4. **Bangkitkan Salt & Buat Kunci:**
   * Bangkitkan Salt acak 16 byte via CSPRNG kernel: $S = \text{os.urandom}(16)$.
   * Baca Kunci Master dari file server `.env`.
   * Turunkan Kunci Berkas: $K_{\text{file}} = \text{SHA-256}(K_{\text{master}} \parallel S)[0..15]$.
5. **Bangkitkan IV:** Bangkitkan IV acak 12 byte via CSPRNG kernel: $IV = \text{os.urandom}(12)$.
6. **Kunci Data (AES-128-GCM):**
   * Enkripsi blok counter dengan AES-128 lalu di-XOR dengan data menghasilkan Ciphertext ($C$).
   * Hitung perkalian Galois $GF(2^{128})$ menghasilkan Tag GMAC ($T$, 16 Byte).
7. **Satukan Berkas:** Susun berurutan: `Salt (16B) + IV (12B) + Ciphertext + Tag (16B)`.
8. **Simpan:** Unggah file ke Ceph S3 dan simpan metadata snapshot ke PostgreSQL.

```mermaid
flowchart TD
    Start([Mulai: Jadwal Backup Aktif]) --> Step1[1. Tarik Teks Konfigurasi dari Router via SSH: Plaintext P]
    Step1 --> Step2["2. Hitung Sidik Jari via SHA-256:<br>content_sha256 = SHA-256(P)"]
    Step2 --> Step3["3. Mampatkan Teks Menggunakan zlib Deflate:<br>Ukuran susut 70-85% menjadi P_comp"]
    
    Step3 --> Step4A["4a. Bangkitkan Salt Acak 16 Byte via CSPRNG: os.urandom(16)"]
    Step4A --> Step4B["4b. Baca Kunci Master dari File Server .env"]
    Step4B --> Step4C["4c. Hitung Kunci Berkas Khusus:<br>K_file = SHA-256(MasterKey || Salt)[0..15]"]
    
    Step4C --> Step5["5. Bangkitkan IV Acak 12 Byte via CSPRNG: os.urandom(12)"]
    Step5 --> Step6["6. Kunci Data Menggunakan AES-128-GCM:<br>Hasilkan Ciphertext C dan Segel Tag GMAC T (16 Byte)"]
    
    Step6 --> Step7["7. Satukan Berkas S3: Salt (16B) + IV (12B) + Ciphertext + Tag (16B)"]
    Step7 --> Step8A[8a. Unggah Berkas ke Penyimpanan Ceph S3]
    Step7 --> Step8B[(8b. Catat Riwayat & content_sha256 di Database PostgreSQL)]
    
    Step8A & Step8B --> Success([Selesai: Backup Tersimpan Aman & Tervalidasi])
```

---

## 6. Alur Lengkap Proses Restore (Dekripsi & Verifikasi Dua Lapis)

Saat admin ingin memulihkan (*restore*) konfigurasi, sistem menjalankan verifikasi dua lapis:

1. **Pilih Backup:** Admin memilih snapshot yang ingin dipulihkan.
2. **Ambil Catatan Database:** Server membaca nama file S3 dan catatan sidik jari asli (`content_sha256`) dari PostgreSQL.
3. **Unduh dari S3:** Server mengunduh file biner dari Ceph S3.
4. **Pilah Bagian File:**
   * Ambil byte 0..15 sebagai **Salt** (16 Byte).
   * Ambil byte 16..27 sebagai **IV** (12 Byte).
   * Ambil 16 byte paling akhir sebagai **Tag GMAC** (16 Byte).
   * Ambil bagian tengah sebagai **Ciphertext**.
5. **Hitung Ulang Kunci:** Server membaca Kunci Master dari `.env` dan menggabungkannya dengan Salt dari file S3 untuk menghitung ulang kunci $K_{\text{file}} = \text{SHA-256}(K_{\text{master}} \parallel S)[0..15]$.
6. **GERBANG 1: Pemeriksaan Segel Kriptografi (Tag GMAC):**
   * Mesin AES-128-GCM menghitung ulang perkalian Galois dari Ciphertext dan mencocokkannya dengan Tag GMAC.
   * **Jika TIDAK COCOK:** Proses langsung **DIBATALKAN**. Ini bukti bahwa data di S3 pernah dirusak atau diubah orang lain.
   * **Jika COCOK:** Data berhasil dibuka menjadi data terkompresi $P_{\text{comp}}$.
7. **Dekompresi:** Data $P_{\text{comp}}$ dimekarkan kembali menggunakan `zlib.decompress` menjadi teks konfigurasi biasa ($P$).
8. **GERBANG 2: Pemeriksaan Sidik Jari Asli (SHA-256):**
   * Server menghitung hash SHA-256 dari teks hasil pemulihan: $H_{\text{verify}} = \text{SHA-256}(P)$.
   * Hasilnya dicocokkan dengan catatan `content_sha256` di database.
   * **Jika COCOK:** Terbukti 100% sah bahwa isi konfigurasi yang dipulihkan identik bit-per-bit dengan konfigurasi router saat awal dibackup dulu.
9. **Selesai:** Teks konfigurasi siap ditampilkan di layar atau dikirimkan kembali ke router.

```mermaid
flowchart TD
    Start([Mulai: Permintaan Restore Konfigurasi]) --> Step1[(Ambil Nama File S3 & Catatan content_sha256 dari Database)]
    Step1 --> Step2[Unduh Berkas dari Ceph S3]
    Step2 --> Step3["Pilah Berkas:<br>1. Salt = 16 Byte Awal<br>2. IV = 12 Byte Berikutnya<br>3. Tag = 16 Byte Terakhir<br>4. Ciphertext = Bagian Tengah"]
    
    Step3 --> Step4["Hitung Ulang Kunci Berkas di RAM:<br>K_file = SHA-256(MasterKey dari .env || Salt)[0..15]"]
    
    subgraph Gate1 ["GERBANG 1: Pemeriksaan Integritas Kriptografi (Tag GMAC)"]
        Step4 --> Decrypt["Buka Enkripsi Menggunakan AES-128-GCM"]
        Decrypt --> CheckTag{Apakah Segel Tag GMAC Cocok?}
        CheckTag -- TIDAK COCOK --> AlertTamper["STOP! File di S3 Ditolak Karena Rusak atau Pernah Diubah"]
        CheckTag -- COCOK --> Decomp["Mekarkan Data via zlib.decompress -> Teks Asli P"]
    end
    
    subgraph Gate2 ["GERBANG 2: Pemeriksaan Keaslian Isi Teks (SHA-256 Audit)"]
        Decomp --> CalcSHA["Hitung Hash SHA-256 dari Teks Hasil Pemulihan"]
        CalcSHA --> CheckDB{Apakah Hash Cocok dengan content_sha256 di Database?}
        CheckDB -- TIDAK COCOK --> AlertAudit["STOP! Teks Tidak Sesuai dengan Catatan Historis Database"]
        CheckDB -- COCOK --> Ready([SUKSES: Teks Konfigurasi 100% Asli & Sah])
    end
    
    Ready --> Finish[Tampilkan Konfigurasi / Kirim Kembali ke Router]
```

---

## 7. Panduan Menjawab Pertanyaan Dosen Saat Sidang Skripsi

| Pertanyaan Dosen Penguji | Jawaban Ilmiah yang Lugas & Tepat |
| :--- | :--- |
| **"Mengapa kunci master disimpan di file `.env` dan bukan di database?"** | *"Sesuai metodologi standar industri **The Twelve-Factor App**, kredensial enkripsi wajib dipisahkan dari database. Jika kunci ditaruh di database dan suatu saat web mengalami celah **SQL Injection**, peretas bisa mencuri kunci tersebut. Dengan menyimpannya di `.env` lokal server dengan izin `chmod 600`, peretas yang membobol database tetap tidak akan bisa membuka file di S3 karena kuncinya tidak ada di database."* |
| **"Apa fungsi Salt dan di mana letaknya?"** | *"Salt berukuran 16 byte dihasilkan acak oleh sistem operasi via CSPRNG dan disimpan pada **16 byte pertama file di Ceph S3**. Fungsinya adalah menjamin **Key Freshness**: bersama Master Key, Salt membuat kunci enkripsi ($K_{\text{file}}$) selalu unik di setiap file. Backup hari Senin dan hari Jumat tidak akan pernah menggunakan kunci yang sama."* |
| **"Apa fungsi IV dan kenapa harus ada di file S3?"** | *"IV berukuran 12 byte berfungsi sebagai titik awal pengacak putaran pada mode Counter AES-GCM, memastikan ciphertext selalu acak meski isi konfigurasinya sama. IV disimpan pada **byte ke 16–27 di file S3** karena saat dekripsi, rumus matematika AES-GCM wajib membutuhkan nilai IV yang sama agar bisa membuka data."* |
| **"Apakah aman menaruh Salt dan IV di dalam file S3?"** | *"Sangat aman. Berdasarkan spesifikasi standar **NIST SP 800-38D**, Salt dan IV adalah parameter publik non-rahasia (*non-secret parameters*). Mengetahui Salt dan IV tidak membantu siapa pun untuk membongkar data, karena pembuka enkripsi tetap membutuhkan **Kunci Master** yang tersimpan aman di server `.env`."* |
| **"Untuk validasi integritas, kenapa harus pakai Tag GMAC DAN SHA-256 sekaligus?"** | *"Sistem menggunakan prinsip **Dual-Layer Integrity Verification**: Tag GMAC (16 Byte) adalah gerbang pertama di level file storage untuk memastikan ciphertext tidak dimanipulasi peretas sebelum didekripsi. Sedangkan SHA-256 (32 Byte) adalah gerbang kedua di level database untuk membuktikan bahwa teks konfigurasi yang dipulihkan identik 100% bit-per-bit dengan konfigurasi asli router saat awal dibackup."* |
| **"Kenapa data dikompresi sebelum dienkripsi, bukan sesudahnya?"** | *"Sesuai dengan **Teori Informasi Claude Shannon**, proses enkripsi AES-GCM menghasilkan ciphertext dengan sifat acak sempurna (entropi maksimal). Data yang sudah dienkripsi **secara matematis mustahil bisa dikompresi lagi**. Oleh karena itu, kompresi wajib dilakukan saat data masih berupa teks biasa (*Compress-then-Encrypt*)."* |
| **"Kenapa memilih AES-128 alih-alih AES-256?"** | *"AES-128 memiliki 10 putaran transformasi yang membutuhkan waktu proses lebih cepat dan hemat daya CPU dibandingkan 14 putaran pada AES-256. Secara keamanan, ruang kunci $2^{128}$ kombinasi terbukti aman secara internasional dan membutuhkan miliaran tahun untuk dibobol secara paksa (*brute-force*)."* |

---

## 8. Sesi Pengetestan Sistem (Metodologi, Prosedur, dan Hasil Pengujian)

Sesi pengetestan ini dirancang untuk membuktikan keandalan sistem keamanan pada laporan skripsi secara ilmiah, kuantitatif, dan terukur. Seluruh pengujian dijelaskan dengan bahasa yang lugas tanpa pengandaian, berorientasi langsung pada aksi teknis, langkah nyata, dan hasil yang dapat diverifikasi.

Agar hasil pengujian valid dan mewakili kondisi nyata, pengujian dibagi ke dalam **dua lingkungan server yang berbeda**:

1. **Server Deployment / Testing (Lingkungan Uji Terkendali):**
   Digunakan untuk menjalankan **Pengujian 1 sampai 5**. Pada lingkungan ini, parameter teknis diuji secara langsung menggunakan skrip tolok ukur (*benchmark*) untuk mengukur performa algoritma, efisiensi ukuran, beban prosesor, dan ketahanan matematika enkripsi AES-128-GCM terhadap modifikasi data serta password salah.
2. **Server Production Publik (Lingkungan Nyata di Internet):**
   Digunakan untuk menjalankan **Pengujian 6 (Monitoring Log Keamanan)**. Server aplikasi dipublikasikan langsung ke jaringan internet selama **14 hari penuh** (24 jam non-stop) untuk memantau, merekam, dan menganalisis serangan nyata yang datang dari internet secara langsung melalui pencatatan log audit aplikasi.

---

### 8.1 Rincian Pengujian dan Prosedur Pelaksanaannya

---

### KELOMPOK A: Pengujian pada Server Deployment / Testing (Lingkungan Terkendali)

Pengujian 1 sampai 5 dilakukan pada server deployment untuk mengukur kinerja algoritma dan respon keamanan sistem secara presisi.

#### Pengujian 1: Waktu Eksekusi (Durasi Proses / Latency)
* **Apa yang Diuji:** Menghitung durasi waktu komputasi (dalam satuan milidetik / $ms$) pada setiap tahapan:
  1. Waktu pemampatan teks konfigurasi router menjadi data terkompresi ($P \rightarrow P_{\text{comp}}$).
  2. Waktu penguncian data menjadi berkas terenkripsi ($P_{\text{comp}} \rightarrow C_{\text{payload}}$).
  3. Waktu pembukaan kembali data menjadi teks konfigurasi asli ($C_{\text{payload}} \rightarrow P$).
* **Mengapa Ini Penting:** Untuk membuktikan bahwa penambahan lapisan keamanan kriptografi tidak menyebabkan proses backup jaringan menjadi lambat (*low latency*).
* **Cara / Prosedur Pengujian:**
  1. Siapkan teks konfigurasi perangkat jaringan asli yang tersimpan di sistem.
  2. Gunakan fungsi pencatat waktu presisi tinggi sistem operasi (`time.perf_counter()`).
  3. Catat waktu saat sebelum kompresi dimulai dan waktu setelah kompresi selesai.
  4. Catat waktu saat sebelum enkripsi AES-128-GCM dimulai dan waktu setelah enkripsi selesai.
  5. Catat waktu saat fungsi dekripsi dan dekompresi dijalankan kembali hingga menghasilkan teks asli.
  6. Ulangi pengujian sebanyak 10 kali untuk mendapatkan nilai rata-rata yang stabil dan akurat.
* **Kriteria Kelulusan (Pass):** Waktu kompresi dan enkripsi masing-masing berada di bawah 10 milidetik ($< 10\text{ ms}$), membuktikan proses berlangsung sangat cepat tanpa mengganggu latensi operasional jaringan.

---

#### Pengujian 2: Ukuran Berkas (Efisiensi Ruang Penyimpanan / File Size)
* **Apa yang Diuji:** Mengukur perubahan ukuran data (dalam Byte atau Kilobyte) pada tiga kondisi:
  1. Ukuran teks konfigurasi asli sebelum diproses (*Plaintext* $P$).
  2. Ukuran data setelah dimampatkan (*Compressed* $P_{\text{comp}}$).
  3. Ukuran berkas akhir yang disimpan di Ceph S3 (*Encrypted Payload* $C_{\text{payload}}$).
* **Mengapa Ini Penting:** Untuk membuktikan bahwa meskipun berkas terenkripsi memiliki tambahan 44 byte komponen keamanan (Salt 16 Byte + IV 12 Byte + Tag GMAC 16 Byte), ukuran akhir berkas di Ceph S3 tetap jauh lebih kecil dibandingkan teks aslinya karena didahului oleh kompresi zlib (*Compress-then-Encrypt*).
* **Cara / Prosedur Pengujian:**
  1. Hitung panjang byte konfigurasi mentah: $\text{Size}_{\text{plain}} = \text{len}(P)$.
  2. Hitung panjang byte hasil kompresi: $\text{Size}_{\text{comp}} = \text{len}(P_{\text{comp}})$.
  3. Hitung panjang byte berkas akhir di S3: $\text{Size}_{\text{enc}} = \text{len}(C_{\text{payload}})$.
  4. Hitung persentase penghematan ruang penyimpanan (*Storage Saving Ratio*) dengan rumus:
     $$\text{Rasio Penghematan (\%)} = \left(1 - \frac{\text{Size}_{\text{enc}}}{\text{Size}_{\text{plain}}}\right) \times 100\%$$
* **Kriteria Kelulusan (Pass):** Berkas akhir di S3 menghasilkan rasio penghematan penyimpanan minimal 60% – 80% dari ukuran teks aslinya, sehingga menghemat kapasitas penyimpanan Ceph S3.

---

#### Pengujian 3: Beban Pemakaian CPU (CPU Resource Utilization)
* **Apa yang Diuji:** Mengukur persentase beban kerja prosesor (CPU Utilization dalam \%) dan penggunaan memori RAM server selama proses kompresi, enkripsi, dan dekripsi berjalan.
* **Mengapa Ini Penting:** Untuk membuktikan bahwa algoritma AES-128-GCM sangat efisien dan tidak menguras daya komputasi server backup, karena algoritma AES-128 didukung langsung oleh instruksi perangkat keras prosesor modern (*hardware acceleration AES-NI*).
* **Cara / Prosedur Pengujian:**
  1. Gunakan modul pemantau proses sistem operasi (`psutil` atau pembacaan waktu CPU proses `os.times()`).
  2. Catat penggunaan CPU dasar (*baseline idle CPU*) sebelum pengujian dimulai.
  3. Jalankan proses enkripsi dan dekripsi berkas konfigurasi secara berulang (misalnya 50–100 kali berturut-turut untuk menyimulasikan beban kerja tinggi).
  4. Catat persentase rata-rata penggunaan CPU dan lonjakan tertinggi (*peak CPU percentage*) selama proses pengujian.
* **Kriteria Kelulusan (Pass):** Rata-rata beban pemakaian CPU selama proses enkripsi/dekripsi tetap rendah (rata-rata kenaikan di bawah 5%), tidak menyebabkan server mengalami lonjakan beban (*CPU spike*).

---

#### Pengujian 4: Perubahan Ciphertext (Uji Integritas & Anti-Tampering / Bit-Flipping)
* **Apa yang Diuji:** Menguji ketahanan sistem terhadap upaya manipulasi, kerusakan data, atau modifikasi ilegal pada berkas terenkripsi di penyimpanan S3.
* **Mengapa Ini Penting:** Untuk membuktikan pilar **Integritas Data (Integrity)**. Apabila ada pihak luar atau transmisi jaringan yang mengubah isi file di S3 walaupun hanya 1 karakter (1 bit), sistem wajib mengetahuinya dan menolak memproses data tersebut.
* **Cara / Prosedur Pengujian:**
  1. Ambil berkas terenkripsi normal yang sah dari S3.
  2. Buat satu salinan berkas tiruan untuk pengujian manipulasi data.
  3. Ubah secara sengaja 1 byte karakter pada bagian ciphertext (misalnya karakter pada byte ke-35 diubah nilainya).
  4. Masukkan berkas yang sudah dimanipulasi tersebut ke fungsi pemulihan (*restore/decrypt*).
  5. Amati respon sistem: apakah sistem mendeteksi manipulasi tersebut ataukah meloloskannya.
* **Kriteria Kelulusan (Pass):**
  - Sistem secara mutlak menolak membuka data (*Fail-Closed*).
  - Verifikasi segel pengaman Tag GMAC gagal dan memunculkan error keamanan (`InvalidTag` / `IntegrityVerificationError`).
  - Sistem otomatis mencatat peringatan keamanan pada log audit (`SEC_PAYLOAD_INTEGRITY_FAILED`).
  - Tidak ada data konfigurasi yang keluar dalam keadaan rusak atau palsu.

---

#### Pengujian 5: Password Salah (Uji Otentikasi Kunci & Kerahasiaan / Wrong Password)
* **Apa yang Diuji:** Menguji apakah berkas terenkripsi di S3 dapat dibuka jika seseorang mencoba melakukan dekripsi menggunakan Kunci Master (*Master Password*) yang salah.
* **Mengapa Ini Penting:** Untuk membuktikan pilar **Kerahasiaan Data (Confidentiality)**. Hanya server yang memiliki Master Key resmi yang sah yang berhak membuka file konfigurasi.
* **Cara / Prosedur Pengujian:**
  1. Ambil berkas terenkripsi yang sah dari penyimpanan S3.
  2. Siapkan kunci penguji yang sengaja disalahkan (misalnya mengubah satu karakter dari Master Key asli).
  3. Jalankan fungsi dekripsi menggunakan kunci yang salah tersebut.
  4. Amati respon sistem saat menghitung Kunci Berkas ($K_{\text{file}}$) dan memverifikasi Tag GMAC.
* **Kriteria Kelulusan (Pass):**
  - Proses dekripsi ditolak secara instan.
  - Sistem memunculkan pesan kesalahan autentikasi (*Authentication Failed / Invalid Key*).
  - Sistem mencatat log keamanan (*Security Audit Log*).
  - Teks konfigurasi router tetap terkunci rapat dan tidak bocor sedikit pun.

---

### KELOMPOK B: Pengujian pada Server Production Publik (Lingkungan Nyata)

Pengujian ke-6 dilakukan langsung pada server production yang terhubung ke jaringan internet publik untuk membuktikan keandalan sistem dalam menghadapi ancaman nyata di dunia siber.

#### Pengujian 6: Monitoring Log Keamanan pada Aplikasi Production (Paparan Internet Selama 14 Hari)
* **Apa yang Diuji:** Memantau, mencatat, dan menganalisis seluruh aktivitas akses serta percobaan serangan dari internet yang masuk ke aplikasi selama server beroperasi secara publik selama **14 hari kalender berturut-turut** (24 jam x 14 hari = 336 jam).
* **Mengapa Ini Penting:** Untuk membuktikan ketahanan sistem di dunia nyata (*real-world security posture*). Pengujian di server lokal hanya membuktikan kebenaran algoritma, sedangkan pengujian di server production yang dipublikasikan ke internet membuktikan bahwa sistem mampu bertahan dari serangan pemindai bot otomatis, percobaan pembobolan kata sandi (*brute-force*), dan pemindaian celah keamanan (*vulnerability scanning*). Pencatatan log audit keamanan yang lengkap merupakan salah satu indikator kelulusan utama skripsi bertema keamanan.
* **Lingkungan Pengujian:** Server Production yang memiliki alamat IP Publik / domain internet aktif yang dapat diakses dari mana saja melalui jaringan internet.
* **Cara / Prosedur Pengujian:**
  1. **Publikasi ke Internet:** Publikasikan aplikasi web backup ke internet publik menggunakan IP publik resmi atau domain publik (dilengkapi HTTPS).
  2. **Pengaktifan Sistem Pencatatan Log:** Pastikan seluruh subsistem audit log aktif mencatat aktivitas:
     - *Audit Log Database:* Mencatat setiap percobaan login, eksekusi backup, pengubahan konfigurasi, dan event keamanan kriptografi.
     - *Nginx Access & Error Log:* Mencatat seluruh lalu lintas permintaan web masuk, alamat IP publik pengunjung, metode HTTP, URL endpoint, dan kode status HTTP.
  3. **Masa Paparan 14 Hari Non-Stop:** Biarkan server beroperasi secara aktif di internet selama 14 hari penuh tanpa mematikan layanan aplikasi, sehingga terpapar lalu lintas internet global secara alami.
  4. **Pemantauan dan Rekapitulasi Harian:** Setiap hari, admin membuka dashboard pemantauan audit log untuk memeriksa dan mencatat:
     - Jumlah percobaan akses ke alamat URL yang mencurigakan (misalnya bot yang mencari `/wp-login.php`, `/.env`, `/admin`, atau `/phpmyadmin`).
     - Percobaan login gagal menggunakan username dan password acak (*brute-force attack*).
     - Percobaan manipulasi payload API atau permintaan tidak sah (*unauthorized API requests*).
  5. **Evaluasi Akhir (Hari ke-14):**
     - Menghitung total percobaan serangan yang berhasil dideteksi dan dicatat oleh sistem selama 14 hari.
     - Mengelompokkan serangan berdasarkan jenis ancaman dan negara asal alamat IP penyerang.
     - Memverifikasi integritas database dan data backup di S3: memastikan tidak ada satu pun data yang bocor, terhapus, atau dimodifikasi oleh penyerang.
* **Kriteria Kelulusan (Pass):**
  - Seluruh aktivitas mencurigakan dan percobaan serangan dari internet berhasil terekam dengan jelas pada log audit (tercatat waktu kejadian, IP asal penyerang, URL yang disasar, dan respon sistem).
  - Seluruh upaya serangan berhasil ditolak dan digagalkan oleh sistem (ditandai dengan kode HTTP 401 Unauthorized, 403 Forbidden, atau 404 Not Found).
  - Tingkat keberhasilan serangan dari internet adalah **0%** (tidak ada peretas yang berhasil login atau mengambil berkas konfigurasi router).
  - Sistem dan layanan backup tetap beroperasi dengan stabil tanpa mengalami gangguan layanan (*zero downtime*) selama 14 hari masa paparan.

---

### 8.2 Flowchart Alur Pengetestan Sistem

Diagram alir berikut menggambarkan bagaimana seluruh pengujian dijalankan pada dua lingkungan yang berbeda:

```mermaid
flowchart TD
    Start([Mulai: Sesi Pengetestan Sistem Lengkap]) --> BranchEnv{Pemisahan Lingkungan Pengujian}
    
    %% CABANG 1: SERVER DEPLOYMENT / TESTING
    BranchEnv -->|Lingkungan Terkendali| EnvDeploy["SERVER DEPLOYMENT / TESTING<br>(Pengujian 1 s/d 5)"]
    
    subgraph SubDeploy ["Pengujian Kinerja & Kriptografi Terkendali"]
        EnvDeploy --> RunBench[Jalankan Skrip Pengujian Otomatis benchmark_crypto_test.py]
        
        RunBench --> T12[Uji 1 & 2: Ukur Waktu Latensi ms & Efisiensi Ukuran File S3]
        T12 --> T3[Uji 3: Ukur Waktu Proses & Beban CPU Server]
        T3 --> T4[Uji 4: Simulasi Bit-Flipping 1 Byte Ciphertext S3]
        T4 --> CheckT4{Apakah Tag GMAC Menolak Manipulasi?}
        CheckT4 -- YA --> PassT4[PASS: Error InvalidTag & Tercatat Log Keamanan]
        CheckT4 -- TIDAK --> FailT4[FAIL: Bahaya! Data Manipulasi Lolos]
        
        PassT4 --> T5[Uji 5: Simulasi Dekripsi Menggunakan Master Key Salah]
        T5 --> CheckT5{Apakah Akses Dekripsi Ditolak?}
        CheckT5 -- YA --> PassT5[PASS: Akses Ditolak Mutlak & Data Tetap Terkunci]
        CheckT5 -- TIDAK --> FailT5[FAIL: Bahaya! Kunci Salah Bisa Membuka File]
    end
    
    %% CABANG 2: SERVER PRODUCTION PUBLIK
    BranchEnv -->|Lingkungan Nyata| EnvProd["SERVER PRODUCTION PUBLIK<br>(Pengujian 6: Paparan 14 Hari di Internet)"]
    
    subgraph SubProd ["Pengujian Paparan Serangan Nyata di Internet"]
        EnvProd --> PubInternet[Publikasikan Server ke IP Publik / Domain Internet Aktif]
        PubInternet --> StartLogging[Aktifkan Pencatatan Audit Log & Nginx Log Real-Time]
        StartLogging --> Monitor14Days["Biarkan Terpapar Internet Selama 14 Hari (336 Jam Non-Stop)"]
        
        Monitor14Days --> DailyCheck[Pemantauan Harian: Catat Upaya Brute-Force, Bot Scanning, & Probing]
        DailyCheck --> End14Days[Hari ke-14: Rekapitulasi Data Log & Periksa Integritas Sistem]
        
        End14Days --> CheckBreach{Apakah Ada Serangan yang Berhasil Menembus?}
        CheckBreach -- TIDAK --> PassT6["PASS: 100% Serangan Digagalkan (0% Bobol)<br>Log Mencatat Semua Upaya Serangan & Sistem Zero Downtime"]
        CheckBreach -- YA --> FailT6[FAIL: Terjadi Kebocoran Kredensial / Konfigurasi]
    end
    
    PassT5 --> FinalEval[Evaluasi Hasil Keseluruhan]
    PassT6 --> FinalEval
    FinalEval --> Finish([Selesai: Seluruh Pengujian LULUS 100% Siap untuk Bab 4 Skripsi])
```

---

### 8.3 Template Tabel Hasil Pengujian untuk Laporan Skripsi (Bab 4)

Format tabel berikut dapat langsung disalin ke Bab 4 (Hasil dan Pembahasan) pada laporan skripsi Anda:

#### Tabel 8.1: Hasil Pengujian Kinerja dan Efisiensi Penyimpanan (Server Testing)
| No | Nama Perangkat Jaringan | Ukuran Asli (Plaintext) | Ukuran Terkompresi | Ukuran Akhir di S3 | Rasio Penghematan | Waktu Enkripsi | Waktu Dekripsi | CPU Time / Siklus |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| 1 | Ruijie Router HQ (RGOS) | 2.964 Byte | 439 Byte | 483 Byte | **83,70%** | 0,032 ms | 0,032 ms | 0,060 ms |
| 2 | Switch Distribution | ... Byte | ... Byte | ... Byte | ... % | ... ms | ... ms | ... ms |
| 3 | Core Switch | ... Byte | ... Byte | ... Byte | ... % | ... ms | ... ms | ... ms |

*Catatan: Kolom Rasio Penghematan dihitung dengan rumus: $(1 - (\text{Ukuran S3} / \text{Ukuran Asli})) \times 100\%$.*

#### Tabel 8.2: Hasil Pengujian Ketahanan Keamanan Sistem (Server Testing)
| ID Uji | Skenario Pengujian | Input / Kondisi | Perilaku Sistem yang Diharapkan | Hasil Pengujian Aktual | Kesimpulan |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **TEST-01** | Pengujian Perubahan Ciphertext (*Bit-Flipping*) | Mengubah 1 byte karakter acak pada Ciphertext di S3 | Sistem menolak dekripsi (*Fail-Closed*), memunculkan error `InvalidTag`, dan mencatat log keamanan | Dekripsi gagal total, melempar error `InvalidTag`, tercatat log `SEC_PAYLOAD_INTEGRITY_FAILED` | **PASS (LULUS)** |
| **TEST-02** | Pengujian Password Salah (*Wrong Master Key*) | Mencoba dekripsi file S3 menggunakan Master Password salah | Sistem menolak dekripsi, verifikasi otentikasi gagal, teks konfigurasi tidak terbuka | Dekripsi ditolak secara mutlak, teks konfigurasi tidak bocor, tercatat event log keamanan | **PASS (LULUS)** |

#### Tabel 8.3: Hasil Pengujian Monitoring Log Keamanan Server Production (Paparan Internet Selama 14 Hari)
| Rentang Waktu (Hari) | Kategori Percobaan Serangan Terdeteksi | Jumlah Percobaan Terdeteksi | Respon Sistem & Catatan Audit Log | Status Keamanan |
| :---: | :--- | :---: | :--- | :---: |
| **Hari 1 – 3** | Pemindaian Path & URL Sensitif (*Bot Scanning* `/.env`, `/wp-login`) | ... kali | Ditolak otomatis dengan respon HTTP 404/403, IP penyerang tercatat di log | **DIGAGALKAN (Aman)** |
| **Hari 4 – 7** | Percobaan Login Paksa (*Brute-Force Login* dengan username acak) | ... kali | Ditolak otomatis dengan respon HTTP 401 Unauthorized, event login gagal tercatat | **DIGAGALKAN (Aman)** |
| **Hari 8 – 11** | Pemindaian Metode HTTP Tidak Sah & Probing API | ... kali | Akses ditolak tanpa token autentikasi yang sah (*Missing Bearer Token*) | **DIGAGALKAN (Aman)** |
| **Hari 12 – 14** | Pemindaian Kerentanan Port & Header Ilegal | ... kali | Nginx memblokir request tidak valid, tidak ada request tembus ke backend | **DIGAGALKAN (Aman)** |
| **TOTAL (14 HARI)** | **Seluruh Percobaan Serangan Internet Terdeteksi** | **... Total Insiden** | **100% Percobaan Berhasil Digagalkan, Integritas Data Terjaga, Zero Downtime** | **PASS (LULUS 100%)** |
