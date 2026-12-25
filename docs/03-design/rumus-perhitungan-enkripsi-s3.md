# Rumus dan Perhitungan Kriptografi Enkripsi Konfigurasi ke S3 Storage

> **Tujuan Dokumen:** Menjabarkan seluruh rumus matematis yang benar-benar dijalankan oleh sistem NetBackup saat mengamankan data hingga memulihkannya kembali, lengkap dengan penjelasan sederhana arti setiap rumus agar pembaca yang baru mempelajari kriptografi bisa langsung memahaminya.
>
> Untuk arsitektur umum silakan baca [Spesifikasi Enkripsi Backup S3](enkripsi-backup-s3.md), dan untuk panduan penjelasan per komponen dan 6 pengujian sistem lihat [Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3](komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md).

---

## Ringkasan Peta Rumus ke Kode Program

| Tahap Proses | File Kode Sumber | Perhitungan Utama yang Dijalankan |
| :--- | :--- | :--- |
| **1. Sidik Jari Asli & Deduplikasi** | `backend/app/services/backup_execution_service.py` | Menghitung hash **SHA-256** pada teks asli mentah dan teks yang sudah dinormalisasi. |
| **2. Pembuka Kunci Vault & Manifest** | `backend/app/crypto/kdf.py`, `vault_crypto.py`, `manifest_crypto.py` | Menurunkan kunci 128-bit (16 byte) dengan **PBKDF2-HMAC-SHA256** ($100\,000$ putaran) lalu membuka **AES-128-GCM**. |
| **3. Kompresi Teks Konfigurasi** | `backend/app/crypto/payload_crypto.py` | Memampatkan teks dengan **`zlib` DEFLATE (Level 6)** + checksum **Adler-32** (tanpa header tambahan). |
| **4. Pembuatan Kunci Khusus File** | `backend/app/crypto/payload_crypto.py` (`derive_file_key`) | Memproses Kunci Induk + **Salt 16 byte acak** dengan **PBKDF2-HMAC-SHA256** (100.000 putaran, keluaran 16 byte). |
| **5. Penguncian & Segel Data** | `backend/app/crypto/payload_crypto.py` (`AESGCM`) | Menjalankan **AES-128-GCM** (10 putaran mode Counter **GCTR** + perkalian **GHASH** di $GF(2^{128})$ untuk **Tag GMAC 16 byte**). |
| **6. Verifikasi Dua Lapis Saat Restore** | `payload_crypto.py` & `backup_execution_service.py` | Memeriksa **Tag GMAC 16 byte** terlebih dahulu, mendekompresi data, lalu mencocokkan **SHA-256** terhadap database. |

---

## 1. Perhitungan Hash Integritas & Deduplikasi (Sebelum Enkripsi)

Saat konfigurasi ditarik dari router atau switch via SSH, sistem langsung menghitung dua nilai hash **SHA-256** (FIPS PUB 180-4) untuk keperluan pencatatan jejak audit dan pengecekan perubahan (*deduplikasi*):

$$\text{object\_sha256} = \text{Hex}\Big(\text{SHA-256}\big(\text{raw\_bytes}\big)\Big)$$

$$\text{content\_sha256} = \text{Hex}\Big(\text{SHA-256}\big(\text{UTF8}(\text{normalize\_config}(\text{collected.text}))\big)\Big)$$

### Penjelasan Sederhana:
* **`raw_bytes`**: Data biner teks konfigurasi persis seperti yang keluar dari perangkat jaringan.
* **`normalize_config(...)`**: Membersihkan baris yang berubah otomatis setiap detik (misalnya jam atau lama menyala/*uptime*) agar sistem tidak mengira ada perubahan konfigurasi padahal isinya sama.
* **`object_sha256`**: Dipakai saat pemulihan (*restore*) untuk membuktikan bahwa teks yang dikembalikan sama persis bit-per-bit dengan file awal.
* **`content_sha256`**: Dipakai untuk deduplikasi. Jika nilainya sama dengan backup sebelumnya, sistem mencatat `SUCCESS_NO_CHANGE` dan tidak mengunggah file ganda ke Ceph S3.
* **Panjang hasil SHA-256**: Selalu tepat **256 bit = 32 byte = 64 karakter heksadesimal**, tidak peduli seberapa besar atau kecil file konfigurasinya.

---

## 2. Perhitungan Derivasi Kunci pada Vault Database & Manifest S3 (`PBKDF2-HMAC-SHA256`)

Digunakan pada **Titik 1** (`vault_crypto.py` — membuka `master_key_encrypted` di database menggunakan `APP_SECRET`) dan **Titik 2** (`manifest_crypto.py` — membuka `repo_manifest.enc` di S3 menggunakan *Master Password* untuk memperoleh kunci DEK).

$$K_{\text{derived}} = \text{PBKDF2-HMAC-SHA256}(P,\ S,\ c = 100\,000,\ dklen = 16)$$

Di balik layar, fungsi ini menggabungkan hasil dari $100\,000$ putaran berantai:

$$U_1 = \text{HMAC-SHA256}\big(P,\ S \parallel \text{INT\_32\_BE}(1)\big)$$

$$U_i = \text{HMAC-SHA256}\big(P,\ U_{i-1}\big), \qquad 2 \le i \le 100\,000$$

$$K_{\text{derived}} = \big(U_1 \oplus U_2 \oplus \dots \oplus U_{100\,000}\big)[0..15]$$

Setiap satu kali pemanggilan `HMAC-SHA256` menjalankan $2$ operasi SHA-256:

$$\text{HMAC-SHA256}(K,\ m) = \text{SHA-256}\Big((K' \oplus \text{opad}) \parallel \text{SHA-256}\big((K' \oplus \text{ipad}) \parallel m\big)\Big)$$

### Penjelasan & Angka Pasti:
* **$P$**: Rahasia induk manusia/server (`APP_SECRET` atau *Master Password* repositori).
* **$S$**: **Salt 16 byte** acak dari sistem operasi (`os.urandom(16)`).
* **$c = 100\,000$ putaran**: Sengaja dibuat mengulang sebanyak $2 \times 100\,000 = 200\,000$ kali proses hash SHA-256 agar peretas yang mencoba menebak password menggunakan program otomatis (*brute-force*) dipaksa bekerja sangat lambat.
* **$dklen = 16\text{ byte}$ (128-bit)**: Menghasilkan kunci AES-128 sepanjang 16 byte.
* **Header AAD (32 Byte)**: Baik `NBV1` (Vault) maupun `NBM1` (Manifest) mengikat 32 byte header awal (`Magic(4B) || Salt(16B) || IV(12B)`) ke dalam tag autentikasi agar header tidak bisa diubah.
* **Efisiensi Memori**: Hasil DEK repositori yang sudah dibuka disimpan sementara di memori (`self._cached_dek`) sehingga proses lambat 100.000 putaran ini cukup terjadi sekali saat membuka repositori, tidak memperlambat setiap file backup.

---

## 3. Perhitungan Kompresi Payload (`zlib` DEFLATE Level 6)

Sebelum dikunci, teks konfigurasi dimampatkan menggunakan standar `zlib.compress(raw_bytes, level=6)` (RFC 1950 / RFC 1951):

$$P_{\text{comp}} = \text{Header}_{\text{zlib}}(2\text{B}) \parallel \text{Stream DEFLATE}_{L=6}(\text{raw\_bytes}) \parallel \text{Adler-32}(4\text{B})$$

Rasio ukuran dan persentase penghematan ruang penyimpanan dihitung dengan rumus:

$$R_{\text{comp}} = \frac{|P_{\text{comp}}|}{|\text{raw\_bytes}|} \times 100\%, \qquad \text{Penghematan} = \left(1 - \frac{|P_{\text{comp}}|}{|\text{raw\_bytes}|}\right) \times 100\%$$

### Cara Kerja Checksum Adler-32 di dalam `zlib`:
Untuk setiap byte data asli $b_i$ dari awal sampai akhir, `zlib` menyisipkan 4 byte checksum **Adler-32** di akhir data terkompresi sebagai pemeriksa keutuhan internal saat dekompresi nanti:

$$s_1 = \left(1 + \sum_{k=1}^{N} b_k\right) \bmod 65521, \qquad s_2 = \left(\sum_{k=1}^{N} s_{1,k}\right) \bmod 65521$$

$$\text{Adler-32} = (s_2 \times 65536) + s_1 \quad (4\text{ byte})$$

---

## 4. Resolusi Kunci Induk ($K_{\text{master}}$) dan Pembentukan Kunci Khusus Berkas ($K_{\text{file}}$)

Sumber: `backend/app/crypto/payload_crypto.py` (`_resolve_master_key` & `derive_file_key`).

### 4.1 Penyelesaian Kunci Induk 128-bit ($K_{\text{master}}$)
Dari DEK repositori (32 karakter hex) atau konfigurasi `.env` (`BACKUP_MASTER_KEY`), kunci selalu dipastikan tepat **16 byte (128 bit)**:

$$K_{\text{master}} = \begin{cases} k, & \text{jika } k \in \text{bytes} \land |k| = 16\text{ byte} \\ \text{bytes.fromhex}(k), & \text{jika } k \in \text{str} \land |k| = 32\text{ karakter hex} \\ \text{bytes.fromhex}(k)[0..15], & \text{jika } k \in \text{str} \land |k| = 64\text{ karakter hex (DEK lama)} \\ \text{SHA-256}(\text{UTF8}(k))[0..15], & \text{jika format teks/byte bebas lainnya} \end{cases}$$

### 4.2 Pembuatan Kunci Unik Tiap Berkas ($K_{\text{file}}$)
Untuk setiap file backup yang akan diunggah, sistem membangkitkan **Salt 16 byte** acak baru (`os.urandom(16)`), lalu memprosesnya bersama $K_{\text{master}}$ memakai PBKDF2-HMAC-SHA256 (rumus yang sama dengan Bagian 2, dengan $dklen = 16$):

$$S = \text{os.urandom}(16), \qquad |S| = 16\text{ byte}$$

$$K_{\text{file}} = \text{PBKDF2-HMAC-SHA256}\big(K_{\text{master}},\ S,\ c = 100\,000,\ dklen = 16\big), \qquad |K_{\text{file}}| = 16\text{ byte } (128\text{ bit})$$

### Mengapa Memakai PBKDF2 dengan 100.000 Putaran?
* Pengulangan 100.000 putaran HMAC-SHA256 membuat setiap percobaan menebak `master_password` memerlukan perhitungan berulang. Biayanya adalah tambahan waktu CPU pada setiap enkripsi dan dekripsi berkas, yang diukur pada pengujian kinerja.
* Karena setiap berkas memiliki **Salt 16 byte** acak yang baru, nilai $K_{\text{file}}$ selalu berbeda untuk setiap berkas backup (*Key Freshness*).
* Panjang kunci 128-bit memiliki $2^{128} \approx 3{,}40 \times 10^{38}$ kemungkinan kombinasi kunci.

---

## 5. Perhitungan Internal Enkripsi & Segel Keutuhan `AES-128-GCM`

Sumber: `backend/app/crypto/payload_crypto.py` (Standar NIST SP 800-38D & FIPS PUB 197).

### 5.1 Pembentukan IV, Counter Awal ($J_0$), dan Konstanta Pengali Galois ($H$)

1. Bangkitkan **Initialization Vector ($IV$)** sepanjang **12 byte (96 bit)** dari generator acak aman sistem operasi (ChaCha20 DRBG kernel Linux):
   $$IV = \text{os.urandom}(12), \qquad |IV| = 12\text{ byte} = 96\text{ bit}$$
2. Bentuk **Counter Awal ($J_0$)** sepanjang 16 byte (128 bit) dengan menempelkan angka `1` (4 byte big-endian) di belakang $IV$:
   $$J_0 = IV \parallel \texttt{0x00000001}, \qquad |J_0| = 96 + 32 = 128\text{ bit}$$
3. Hitung **Hash Subkey ($H$)** dengan mengenkripsi satu blok berisi angka nol semua ($16$ byte bernilai `0x00`) menggunakan AES-128:
   $$H = \text{AES-128}_{K_{\text{file}}}\big(0^{128}\big)$$

---

### 5.2 Perhitungan Ciphertext via Mode Counter ($\text{GCTR}$ — Kerahasiaan Data)

Data terkompresi $P = P_{\text{comp}}$ (berukuran $M$ byte) dipecah menjadi $n$ blok berukuran 16 byte (128 bit):

$$n = \left\lceil \frac{M}{16} \right\rceil$$

Setiap blok counter berikutnya dihitung dengan menambah $1$ pada 32 bit paling kanan:

$$\text{inc}_{32}(X) = \text{MSB}_{96}(X) \parallel \Big(\big(\text{int}(\text{LSB}_{32}(X)) + 1\big) \bmod 2^{32}\Big)$$

$$CB_i = \text{inc}_{32}^{i}(J_0), \qquad i = 1, 2, \dots, n$$

Lalu setiap blok counter dienkripsi oleh **10 putaran AES-128** (`SubBytes`, `ShiftRows`, `MixColumns`, `AddRoundKey`) dan di-XOR-kan ($\oplus$) dengan blok data:

$$C_i = P_i \oplus \text{AES-128}_{K_{\text{file}}}(CB_i), \qquad i = 1, 2, \dots, n - 1$$

Jika blok terakhir ($P_n^*$) ukurannya kurang dari 16 byte (misal bersisa $b$ byte), hasil enkripsi counter cukup dipotong sepanjang $b$ byte pertamanya, sehingga **tidak butuh padding PKCS#7**:

$$C_n^* = P_n^* \oplus \text{MSB}_{|P_n^*|}\Big(\text{AES-128}_{K_{\text{file}}}(CB_n)\Big)$$

$$C = C_1 \parallel C_2 \parallel \dots \parallel C_n^*, \qquad |C| = M\text{ byte}$$

---

### 5.3 Perhitungan Segel Keutuhan ($\text{GHASH}$ & $\text{Tag GMAC}$ 16 Byte)

Pada modul `payload_crypto.py`, data tambahan AAD bernilai kosong ($|A|_{\text{bit}} = 0$). Oleh karena itu, seluruh input autentikasi hanya berasal dari Ciphertext $C$ ditambah padding nol sementara di memori agar kelipatan 16 byte, diikuti blok informasi panjang data 16 byte:

$$u = 128 \cdot \left\lceil \frac{|C|_{\text{bit}}}{128} \right\rceil - |C|_{\text{bit}} \quad (\text{bit nol sementara di memori})$$

$$X_{\text{input}} = C \parallel 0^u \parallel \big[0\big]_{64} \parallel \big[|C|_{\text{bit}}\big]_{64}$$

Susunan $X_{\text{input}}$ membentuk $m = n + 1$ blok 128-bit ($X_1, X_2, \dots, X_m$), terdiri dari $n$ blok ciphertext dan $1$ blok panjang bit.

Selanjutnya, sistem menjalankan perkalian berantai dalam **Medan Galois ($GF(2^{128})$)**:

$$Y_0 = 0^{128}$$

$$Y_i = (Y_{i-1} \oplus X_i) \bullet H \pmod{R(x)}, \qquad i = 1, 2, \dots, m$$

dengan polinomial reduksi standar NIST:

$$R(x) = x^{128} + x^7 + x^2 + x + 1$$

Terakhir, hasil $\text{GHASH}$ dikunci dengan hasil enkripsi counter awal $J_0$ untuk menghasilkan **Tag GMAC (16 Byte)**:

$$T = \text{GHASH}_H(C) \oplus \text{AES-128}_{K_{\text{file}}}(J_0), \qquad |T| = 16\text{ byte } (128\text{ bit})$$

---

## 6. Susunan Akhir File S3 & Persamaan Validasi Restore (*Fail-Closed*)

### 6.1 Susunan dan Ukuran Total Berkas di Ceph S3

$$\text{Envelope}_{\text{S3}} = \underbrace{S}_{16\text{ byte}} \parallel \underbrace{IV}_{12\text{ byte}} \parallel \underbrace{C}_{M\text{ byte}} \parallel \underbrace{T}_{16\text{ byte}}$$

$$\text{Overhead Tetap} = 16\text{ (Salt)} + 12\text{ (IV)} + 16\text{ (Tag GMAC)} = 44\text{ byte}$$

$$\big|\text{Envelope}_{\text{S3}}\big| = M + 44 = \big|\text{zlib}_{L=6}(\text{raw\_bytes})\big| + 44\text{ byte}$$

$$\big|\text{Envelope}_{\text{S3}}\big|_{\min} = 16 + 12 + 0 + 16 = 44\text{ byte}$$

### 6.2 Syarat Wajib Validasi Saat Restore (*Fail-Closed*)
Saat file diunduh kembali dari Ceph S3, data hanya boleh dipulihkan jika **keempat syarat berurutan ini lolos 100%**:

1. **Cek Ukuran Minimum:**
   $$\big|\text{Envelope}_{\text{S3}}\big| \ge 44\text{ byte}$$
2. **Hitung Ulang Kunci File & Cek Segel Tag GMAC (Gerbang 1):**
   $$K_{\text{file}} = \text{PBKDF2-HMAC-SHA256}(K_{\text{master}},\ S_{\text{S3}},\ 100\,000,\ 16)$$
   $$T_{\text{hitung}} = \text{GHASH}_H(C_{\text{S3}}) \oplus \text{AES-128}_{K_{\text{file}}}(J_0) \stackrel{?}{=} T_{\text{S3}}$$
   *(Jika berbeda walau 1 bit pada Salt, IV, Ciphertext, Tag, atau kunci salah $\implies$ langsung lempar `IntegrityVerificationError` dan batalkan sebelum dekripsi!)*
3. **Dekripsi & Dekompresi:**
   $$P_{\text{comp}} = \text{GCTR}_{K_{\text{file}}}(\text{inc}_{32}(J_0),\ C_{\text{S3}}), \qquad P = \text{zlib.decompress}(P_{\text{comp}})$$
4. **Cek Sidik Jari Asli SHA-256 terhadap Database (Gerbang 2):**
   $$\text{Hex}(\text{SHA-256}(P)) \stackrel{?}{=} \text{object\_sha256}_{\text{DB}}$$

---

## 7. Contoh Simulasi Perhitungan Nyata (Sampel Router Ruijie)

Menggunakan data sampel riil dari pengujian server (`benchmark_crypto_test.py`):
* Ukuran konfigurasi asli ($|\text{raw\_bytes}|$) = **$2\,964\text{ byte}$** ($2{,}89\text{ KB}$)
* Ukuran setelah kompresi `zlib` ($M = |P_{\text{comp}}|$) = **$439\text{ byte}$** ($0{,}43\text{ KB}$)

Mari kita hitung langkah demi langkah:

1. **Efisiensi Kompresi `zlib`:**
   $$R_{\text{comp}} = \frac{439}{2\,964} \times 100\% \approx 14{,}81\% \quad (\text{berkas menyusut sebesar } 85{,}19\%)$$

2. **Jumlah Blok Counter AES-128-GCM ($\text{GCTR}$):**
   $$n = \left\lceil \frac{439}{16} \right\rceil = 28\text{ blok}$$
   *(Karena $439 \div 16 = 27$ sisa $7$, yaitu $27$ blok penuh $16\text{ byte}$ ditambah $1$ blok akhir sepanjang $7\text{ byte}$ tanpa perlu padding).*

3. **Jumlah Blok Perkalian Galois ($\text{GHASH}$):**
   * Karena blok ke-28 hanya berisi $7\text{ byte}$, di memori ditambahkan pad nol sementara sebesar $u = 16 - 7 = 9\text{ byte}$ ($72\text{ bit}$).
   * Jumlah blok input autentikasi:
     $$m = 28\text{ (Ciphertext genap)} + 1\text{ (Length Block } 16\text{B)} = 29\text{ blok perkalian } GF(2^{128})$$

4. **Ukuran Akhir File Terenkripsi di Ceph S3:**
   $$\big|\text{Envelope}_{\text{S3}}\big| = 16\text{ (Salt)} + 12\text{ (IV)} + 439\text{ (Ciphertext)} + 16\text{ (Tag GMAC)} = 483\text{ byte } (0{,}47\text{ KB})$$

5. **Total Penghematan Storage Akhir di S3 (Setelah Ditambah 44B Komponen Keamanan):**
   $$\text{Penghematan Total} = \left(1 - \frac{483}{2\,964}\right) \times 100\% = 83{,}70\%$$

Terbukti bahwa meskipun file sudah dikunci dengan keamanan penuh **AES-128-GCM**, ukuran file yang disimpan ke Ceph S3 tetap hemat **$83{,}70\%$** dibanding ukuran teks konfigurasi aslinya.

---

## Referensi Kode & Pengujian Terkait

- Dokumen arsitektur utama: [Spesifikasi Enkripsi Backup S3](enkripsi-backup-s3.md)
- Dokumen panduan sidang & pengujian lengkap: [Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3](komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md)
- Simulator visual Web Crypto API: [crypto-animation.html](../../frontend/crypto-animation.html)
- Skrip tolok ukur & pengujian lapangan: [`benchmark_crypto_test.py`](../../backend/app/cli/benchmark_crypto_test.py)
- Pengujian unit otomatis (*112/112 lulus*): [`test_crypto_standalone.py`](../../tests/unit/test_crypto_standalone.py)
