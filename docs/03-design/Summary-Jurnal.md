# Summary Jurnal — Pengamanan File Backup NetBackup

**Topik TA:** Implementasi AES-128-GCM untuk pengamanan file backup konfigurasi perangkat jaringan pada S3-compatible storage melalui aplikasi NetBackup di PT Lucky Mom Indonesia.

**Revisi: 22 Desember 2026.** Jurnal 1–2 dipertahankan; referensi 3–10 diperbarui sesuai PDF terbaru. Daftar ini terdiri atas sembilan artikel jurnal (nomor 1–9) dan satu literatur skripsi (nomor 10). Angka hasil pengujian berasal dari dokumen masing-masing dan berlaku pada lingkungan uji penulis. Catatan untuk NetBackup merupakan analisis hubungan dengan TA. Judul TA menggunakan AES-128-GCM sebagai metode pengamanan. Jika suatu penelitian memakai SHA-256, RSA atau algoritma lainnya, perannya dicatat sesuai sumber dan tidak otomatis menjadi metode tambahan TA.

Rujukan halaman pada ringkasan 3–9 menggunakan nomor halaman tercetak artikel; pada nomor 10 digunakan halaman PDF dan nomor tercetak jika tersedia. Metadata dan DOI diambil dari PDF atau referensi yang sudah tercantum dalam dokumen sebelum revisi; keaslian publikasi, akreditasi dan status pengindeksan tidak diverifikasi secara independen melalui situs penerbit pada revisi ini.

## 1. Enkripsi Database Sistem Informasi Helpdesk Dengan Algoritme Kriptografi AES-128 dan Vigenere Chiper

**Ruswandi, M. A., & Windarto (2022).** SKANIKA, 5(2), 240–254. [DOI](https://doi.org/10.36080/skanika.v5i2.2957).

- **Masalah dan tujuan:** PT Royal Audrey Megah memerlukan sistem helpdesk untuk mencatat pekerjaan dan keluhan secara terpusat. Data dalam basis data aplikasi perlu dibatasi keterbacaannya apabila pihak yang tidak berwenang memperoleh akses ke tabel.
- **Objek dan metode:** Aplikasi web berbasis PHP dan MySQL. AES-128 dan Vigenere diterapkan pada kolom yang dipilih. Ruang lingkup meliputi data yang dikelola oleh fungsi helpdesk, termasuk akun, karyawan, dan tiket.
- **Alur:** Pengguna mengisi formulir atau memperbarui data. Aplikasi mengenkripsi nilai yang dipilih sebelum menulisnya ke MySQL. Ketika data diminta melalui fungsi yang berwenang, aplikasi mengambil dan mendekripsi nilai tersebut untuk ditampilkan.
- **Pengujian dan hasil:** Tabel pengujian memeriksa operasi aplikasi seperti membaca akun, menambah tiket, dan mengubah data karyawan. Penulis juga mengamati bahwa tabel yang diakses lewat skenario pengujian SQL injection masih berisi data terenkripsi pada kolom terpilih. Keberhasilan skenario itu menunjukkan kondisi data pada pengujian tersebut.
- **Keterbatasan:** Cakupan enkripsi hanya kolom tertentu. Penyimpanan membesar. Kunci yang berbeda mengganggu pemulihan data lama. Penulis juga mencatat risiko kunci ditemukan melalui celah aplikasi.
- **Relevansi:** Pertahankan sebagai penelitian Windarto dan contoh integrasi AES-128 di aplikasi. Pada TA, unit yang diamankan adalah satu file backup, disimpan sebagai objek, dan diperiksa dengan autentikasi GCM.

## 2. Sistem Enkripsi Dokumen Digital Melalui Kombinasi AES-128 dan Hashing SHA-256 Berbasis Salt

**Kaaffah, F. M., Nugroho, N., Nurnaningsih, D., & Harriansyah (2025).** Jurnal Ilmiah FIFO, 17(1), 78–90. [DOI](https://doi.org/10.22441/fifo.2025.v17i1.009).

- **Masalah dan tujuan:** Penulis membangun sistem web yang menggabungkan pengamanan isi dokumen dengan perlindungan kredensial serta menyediakan pengelolaan dokumen melalui antarmuka.
- **Objek dan metode:** File DOCX, PDF, dan XLSX. AES-128 mengenkripsi isi file. Artikel menjelaskan SHA-256 dalam dua peran: penggunaan 16 byte pertama hasil hash password untuk kunci AES pada contoh, serta hashing password dengan salt untuk verifikasi kredensial.
- **Alur:** Pengguna mengunggah file dan memasukkan password. Aplikasi memperoleh kunci dalam contoh studi kasus, mengenkripsi data, dan menyimpan keluaran berformat .rda. Untuk pemulihan, pengguna memilih file dan memasukkan password yang diverifikasi sebelum dekripsi.
- **Hasil:** File yang terenkripsi dapat dipulihkan ke bentuk semula dalam skenario yang berhasil. Contoh artikel mencatat XLSX 104 KB menjadi .rda 108 KB dengan waktu enkripsi sekitar 135 ms. Angka ini merupakan hasil contoh tertentu.
- **Keterbatasan:** Penulis mencatat ketiadaan fitur reset password enkripsi, ketergantungan pada server lokal, dan belum adanya pengujian keamanan lanjutan. Verifikasi integritas file disebut sebagai pengembangan berikutnya.
- **Relevansi:** Pembanding untuk alur unggah–enkripsi–pemulihan dan observasi waktu serta ukuran. Artikel menyebut AES-128, sehingga kekuatan perbandingannya ada pada ukuran kunci dan objek dokumen. Klaim penggunaan GCM memerlukan keterangan mode yang eksplisit.

## 3. Implementasi Algoritme AES-256 dan AES-GCM untuk Mengamankan Dokumen pada Sistem Data Rekam Medis Klinik Mulya

**Hernandi, R. M. H., & Chandra, J. C. (2024).** KRESNA: Jurnal Riset dan Pengabdian Masyarakat, 4(1), 12–22. [DOI](https://doi.org/10.36080/kresna.v4i1.131). Universitas Budi Luhur.

### Masalah dan tujuan

Klinik Mulya masih mengelola rekam medis secara manual. Digitalisasi mempermudah penyimpanan dan akses, namun dokumen medis berisi informasi sensitif yang harus dilindungi dari pihak tidak berwenang. Penelitian membangun sistem berbasis website untuk mengelola dokumen rekam medis dengan enkripsi pada saat penambahan dokumen dan dekripsi ketika file diminta oleh pengguna yang berhak.

### Data, metode penelitian dan algoritma

- Data berasal dari hasil pemindaian rekam medis pasien Klinik Mulya. Sistem menerima gambar dan PDF dengan batas ukuran 4 MB menurut pengujian.
- Pengumpulan data secara kualitatif mencakup wawancara, observasi alur penyimpanan/hak akses dan studi pustaka (hlm. 14–15).
- Pengembangan sistem menggunakan waterfall: analisis kebutuhan, perancangan, implementasi dan pengujian black-box.
- Metode keamanan terdiri atas dua tahap berurutan: AES-256 yang disebut penulis sebagai AES "tanpa mode", kemudian AES-GCM dengan kunci 256 bit. Pustaka yang disebut ialah Crypto.
- Teori AES membahas SubBytes, ShiftRows, MixColumns, AddRoundKey dan transformasi invers. GCM dijelaskan sebagai gabungan pengamanan berbasis counter dan autentikasi dengan IV serta tag (hlm. 15–16).

Istilah AES tanpa mode tidak cukup untuk menentukan konfigurasi operasional enkripsi blok untuk file yang lebih panjang dari satu blok. Jangan mengasumsikan mode tertentu tanpa kode. Panjang kunci AES yang standar adalah 128, 192 dan 256 bit; angka 169 pada uraian sumber merupakan ketidaktepatan.

### Alur proses

Gambar 2–3 (hlm. 16) dan Tabel 1–4/Gambar 4–7 (hlm. 17–19) memisahkan proses menjadi:

1. Pengguna menambahkan file rekam medis; sistem memeriksa ukuran, ekstensi dan tipe.
2. Inisialisasi AES-256 dan kunci, pembentukan buffer kunci serta cipher.
3. File asli dienkripsi menggunakan tahap AES-256.
4. Keluaran sebelumnya diproses dengan AES-GCM; sistem menyiapkan IV, cipher GCM dan memperoleh tag.
5. Data hasil enkripsi disimpan beserta informasi yang diperlukan untuk membalikkan proses.
6. Saat pengguna yang berwenang meminta unduhan, aplikasi menginisialisasi dekripsi GCM dengan kunci, IV dan tag.
7. Setelah tahap GCM, hasilnya didekripsi kembali dengan tahap AES-256 sehingga dokumen dapat dibuka.

Sistem juga menyediakan login, manajemen pengguna dan pemberian akses untuk dokumen tertentu.

### Pengujian dan hasil

Pengujian black-box pada hlm. 19 memperlihatkan delapan fungsi berhasil menurut tabel: login, manajemen pengguna, pemberian akses, tambah/ubah rekam medis, unduh, enkripsi dan dekripsi.

Tabel 6 (hlm. 21) melaporkan dua sampel:

| Sampel | Panjang data asli (byte) | Panjang hasil enkripsi (karakter) |
|---|---:|---:|
| Gambar 1 | 155.417 | 266.396 |
| Gambar 2 | 80.651 | 133.480 |

Penulis melaporkan hasil dekripsi mengembalikan ukuran dan keterbacaan file. Karena tabel membandingkan byte data awal dengan jumlah karakter representasi hasil, selisihnya tidak dapat langsung dianggap sebagai overhead AES-GCM dalam byte. Ukuran yang membesar juga bukan ukuran kekuatan keamanan.

### Kesimpulan, keterbatasan dan relevansi

- Sistem menunjukkan cara memasukkan enkripsi/dekripsi ke fitur pengelolaan dokumen. Saran penulis berfokus pada perbaikan antarmuka dan mekanisme berbagi akses.
- Pengujian utamanya fungsional dan perubahan bentuk file. Tidak ditampilkan rangkaian pengujian manipulasi tag, nonce atau salah kunci secara terpisah.
- **Relevansi tinggi:** membuktikan konteks penggunaan AES-GCM pada file sensitif serta memberikan contoh flowchart, pseudocode dan bukti pemulihan.
- **Pembeda NetBackup:** satu konstruksi AES-128-GCM untuk file konfigurasi perangkat jaringan sebelum penyimpanan pada S3-compatible storage, bukan dua tahap enkripsi dengan kunci 256 bit pada sistem rekam medis. Tidak perlu meniru enkripsi ganda hanya karena artikel ini menggunakannya.
- BAB II: konsep enkripsi file dan AES-GCM. BAB III: alur transformasi file dan penanganan unduhan. BAB IV: bukti enkripsi/dekripsi dan pengujian autentikasi yang sesuai rancangan sendiri.

## 4. Implementasi Enkripsi Hybrid AES-RSA pada Layanan Cloud Storage AWS S3

**Firdaus, M. R., Hilabi, S. S., Novalia, E., & Hananto, A. L. (2025).** Jutisi: Jurnal Ilmiah Teknik Informatika dan Sistem Informasi, 14(2), 1375–1385. [DOI](https://doi.org/10.35889/jutisi.v14i2.2724). Universitas Buana Perjuangan Karawang.

### Masalah dan tujuan

Penyimpanan file di cloud menimbulkan risiko pembacaan atau manipulasi data tanpa izin. Studi mengembangkan aplikasi LockNLoad yang dapat mengenkripsi file secara lokal sebelum diunggah ke AWS S3. AES berperan mengamankan konten, sedangkan RSA mengamankan kunci AES, sehingga cloud menerima keluaran terenkripsi.

### Data, metode dan rancangan

- Waterfall: analisis kebutuhan, rancangan antarmuka dan arsitektur, implementasi, black-box dan evaluasi. Pemeliharaan disebut sebagai tahap pengembangan tetapi tidak dilaksanakan dalam penelitian ini.
- Aplikasi desktop menggunakan Python, Tkinter, PyCryptodome dan integrasi API AWS S3.
- Skema hibrida menggunakan kunci AES yang dibuat sistem dan pasangan kunci RSA; kesimpulan merekomendasikan AES 256 bit dan RSA 2048 bit. Dokumen tidak memastikan mode AES tertentu secara eksplisit dalam uraian implementasi. Pesan kegagalan MAC pada pengujian bukan bukti yang cukup untuk mengidentifikasi GCM secara khusus.
- Tabel 1 (hlm. 1379) memuat sembilan file: tiga DOCX (100 KB, 1 MB, 5 MB); tiga JPG (1, 5, 10 MB); tiga MP4 (50, 100, 200 MB). Masing-masing pengukuran diulang tiga kali.

### Alur proses

Berdasarkan Gambar 2–4 (hlm. 1377–1378):

1. Pengguna menyiapkan pasangan kunci RSA dan memilih file serta public key.
2. Sistem membangkitkan kunci AES untuk mengenkripsi file.
3. Kunci AES dilindungi menggunakan public key RSA.
4. File terenkripsi disimpan di komputer lokal atau diunggah ke AWS S3.
5. Untuk pemulihan, jika file berada di S3 pengguna mengunduh hasil enkripsi ke lokal.
6. Private key RSA digunakan untuk membuka material kunci AES.
7. AES mendekripsi file, dan file hasil pemulihan disimpan lokal.

Perincian ini penting karena data tidak dienkripsi dengan RSA sebagai mekanisme utama untuk seluruh file. RSA menangani kunci dalam skema hibrida, AES menangani data.

### Pengujian dan hasil

Tabel 2 (hlm. 1380–1381) melaporkan 13 skenario black-box berhasil, termasuk pembentukan pasangan kunci, enkripsi lokal/cloud, validasi file, kunci dan bucket, serta proses dekripsi.

Tabel 3–5 (hlm. 1382–1383) memberikan hasil durasi rata-rata (detik) seperti berikut. Angka disalin dari kolom rata-rata sumber, termasuk pembulatannya.

| Jenis dan ukuran file | Enkripsi lokal | Enkripsi + unggah cloud | Dekripsi |
|---|---:|---:|---:|
| DOCX 100 KB | 0,02 | 1,96 | 0,15 |
| DOCX 1 MB | 0,02 | 1,84 | 0,10 |
| DOCX 5 MB | 0,04 | 2,29 | 0,11 |
| JPG 1 MB | 0,06 | 2,07 | 0,09 |
| JPG 5 MB | 0,04 | 2,37 | 0,11 |
| JPG 10 MB | 0,06 | 5,27 | 0,14 |
| MP4 50 MB | 0,50 | 20,46 | 0,54 |
| MP4 100 MB | 0,76 | 28,14 | 0,82 |
| MP4 200 MB | 2,67 | 58,22 | 2,30 |
| **Rata-rata yang dilaporkan** | **0,46** | **13,64** | **0,48** |

Koneksi internet 40 Mbps disebut pada pembahasan. Durasi cloud mencakup proses enkripsi dan upload, bukan waktu algoritma AES saja.

Tabel 6–8 (hlm. 1383) menguji perubahan kunci/material AES, perubahan ciphertext, serta private key RSA yang salah. Untuk sembilan file pada masing-masing skenario, hasil yang dilaporkan ialah:

| Skenario | Jumlah contoh | Hasil yang dilaporkan |
|---|---:|---|
| Perubahan bagian kunci AES | 9 | `Incorrect decryption` |
| Perubahan ciphertext | 9 | `Mac check failed` |
| Private key RSA yang tidak sesuai | 9 | `Incorrect decryption` |

Keterangan sumber menamai lokasi perubahan sebagai "bit 150", tetapi beberapa pasangan nilai heksadesimal yang ditampilkan tidak hanya berbeda satu bit. Kesimpulan yang dapat digunakan ialah penolakan data yang dimodifikasi pada contoh uji, bukan pembuktian bahwa seluruh percobaan merupakan pembalikan tepat satu bit.

### Kesimpulan, keterbatasan dan relevansi

- Sistem memperlihatkan penanganan file terenkripsi pada penyimpanan lokal dan AWS S3. Durasi cloud mendominasi waktu proses, khususnya untuk file besar.
- Penulis menyarankan penguatan metode dan perluasan dukungan layanan cloud lain. Hasil tidak dapat langsung diberlakukan pada Ceph atau layanan S3-compatible lain karena koneksi, hardware, pustaka dan operasi berbeda.
- **Relevansi sangat tinggi:** titik pengamanan sebelum unggah, pemulihan setelah pengambilan dari storage, pengujian dengan kunci/ciphertext tidak sesuai serta pemisahan pengukuran kriptografi dan jaringan.
- **Pembeda NetBackup:** fokus pada file backup konfigurasi perangkat jaringan, otomatisasi melalui aplikasi yang telah tersedia, AES-128-GCM, serta S3-compatible storage yang digunakan perusahaan; bukan aplikasi desktop hybrid RSA.
- BAB III: flowchart penyimpanan dan pemulihan serta matriks skenario. BAB IV: durasi per tahap dan bukti penolakan modifikasi.

## 5. Analisis Komparatif Performa AES-GCM dan ChaCha20-Poly1305 dalam Enkripsi Dokumen PDF Berbasis AEAD

**Patria, M., & Andriati, D. A. (2025).** Arcitech: Journal of Computer Science and Artificial Intelligence, 5(1), 49–69. [DOI](https://doi.org/10.29240/arcitech.v5i1.13645). Universitas Dian Nusantara.

### Masalah dan tujuan

Layanan pengelolaan dokumen elektronik tidak hanya perlu menjaga kerahasiaan dan autentikasi, tetapi juga harus memproses volume file tinggi dengan efisien. Penulis membandingkan dua metode AEAD pada dokumen PDF dalam skenario batch dan file individual besar. Fokus utamanya evaluasi performa, bukan pembangunan aplikasi backup atau perbandingan tingkat keamanan absolut.

### Data penelitian dan metode

- Eksperimen kuantitatif komparatif. Variabel bebas ialah algoritma, sedangkan indikator terikat mencakup durasi dan efisiensi pemrosesan.
- Skenario 1: 5.000 PDF berukuran 100 KB–8 MB. Skenario 2: PDF individual 1–200 MB. Sampel dipilih secara purposif. Setiap file diuji lima kali dan dirata-ratakan (hlm. 57–58).
- Lingkungan uji (Tabel 2): Ubuntu Server 22.04 LTS, Intel Xeon 8-core, RAM 32 GB DDR4, SSD 400 GB, Go 1.21, pustaka `crypto/cipher` dan `x/crypto/chacha20poly1305`.
- Alat eksperimen otomatis mencatat data dalam CSV. Lima indikator utama: rata-rata enkripsi, dekripsi, total waktu, standar deviasi enkripsi dan throughput; tambahan ukuran dievaluasi terpisah.

### Implementasi AES-GCM

Gambar 3 (hlm. 60) memuat kode Go yang membentuk cipher AES, membungkusnya dengan GCM, memperoleh nonce acak per iterasi, menjalankan `Seal` untuk enkripsi dan `Open` untuk dekripsi. AAD dalam potongan kode bernilai nil. Ciphertext hasil `Seal` mencakup tag; pengukuran ukuran menambahkan panjang nonce.

Kunci diterima fungsi sebagai parameter; panjang kunci tidak diperlihatkan oleh potongan kode ini. Jangan menyebut hasil studi sebagai benchmark khusus AES-128-GCM jika ukuran kunci yang digunakan belum dipastikan.

Timer mengukur bagian `Seal` dan `Open`, sedangkan penyiapan cipher/nonce berada di luar pengukuran yang terlihat. Ini bukan durasi jaringan atau upload. Pada screenshot, hasil dan error dekripsi tidak ditampung untuk pengujian integritas; peneliti mengusulkan evaluasi manipulasi ciphertext/tag sebagai pekerjaan lanjutan.

### Hasil performa

Tabel 3 dan 4 pada bagian 4.4 melaporkan:

| Metrik | Skenario 1 AES-GCM | Skenario 1 ChaCha20-Poly1305 | Skenario 2 AES-GCM | Skenario 2 ChaCha20-Poly1305 |
|---|---:|---:|---:|---:|
| Enkripsi (ms) | 2,19 | 2,65 | 602,53 | 675,12 |
| Dekripsi (ms) | 1,73 | 2,18 | 513,89 | 603,41 |
| Total (ms) | 3,92 | 4,83 | 1.116,42 | 1.278,53 |
| Standar deviasi enkripsi (ms) | 0,44 | 0,67 | 87,12 | 142,55 |
| Throughput (MB/detik) | 3,47 | 2,88 | 41,26 | 36,04 |

Dalam dua skenario penulis, AES-GCM memiliki rata-rata durasi dan deviasi enkripsi lebih rendah serta throughput lebih tinggi. Hasil dipengaruhi spesifikasi serta batas ukur, bukan bukti AES-GCM selalu lebih cepat pada seluruh sistem.

### Overhead dan rumus evaluasi

Bagian 4.3 (hlm. 63–65) menjelaskan bahwa format file yang diuji mempunyai overhead tetap 28 byte:

$$
\Delta S=S_{terenkripsi}-S_{asli}=12+16=28\ \text{byte}
$$

Dua komponennya adalah nonce 12 byte dan tag 16 byte; tidak ada padding eksplisit dalam format yang diuji. Overhead ini **bukan angka wajib untuk format NetBackup** apabila paketnya juga memuat salt, header, batas panjang, metadata, encoding atau kompresi. Ukuran harus diukur berdasarkan format yang sebenarnya.

Contoh cara pengukuran yang dapat diadaptasi:

$$
\bar{t}=\frac{\sum_{i=1}^{n}t_i}{n}
$$

$$
\text{Throughput}=\frac{\text{jumlah data}}{\text{durasi pemrosesan}}
$$

Satuan waktu, cakupan data dan definisi total harus konsisten. Standar deviasi dapat digunakan untuk melihat variasi antarpercobaan.

### Kesimpulan, keterbatasan dan relevansi

- AES-GCM unggul terhadap pembanding pada lingkungan server penelitian. Penulis menyarankan uji keamanan terhadap manipulasi data, tag, nonce dan side-channel.
- Studi tidak berfokus pada proses S3, file konfigurasi jaringan, atau uji penerimaan/penolakan objek dengan kunci tidak sesuai.
- **Relevansi tinggi:** acuan AEAD, dokumentasi pemanggilan API GCM, desain pengulangan, pencatatan waktu dan perhitungan perubahan ukuran.
- **Pembeda NetBackup:** tidak perlu memasukkan ChaCha20-Poly1305 sebagai metode pembanding algoritma. Pembanding operasional dapat berupa proses backup tanpa dan dengan fitur enkripsi, apabila sesuai rumusan masalah.
- BAB II: AES-GCM dan AEAD. BAB III: metode pengukuran. BAB IV: hasil performa berdasarkan sampel dan sistem NetBackup sendiri.

## 6. Cryptographic Framework for Cloud-Based Document Storage Using AES-256 and SHA-256 Hybrid Systems

**Surya, J., Louis, A., Rini, F., Mulyati, S., & Elzas. (2025).** JITK: Jurnal Ilmu Pengetahuan dan Teknologi Komputer, 11(2), 535–549. [DOI](https://doi.org/10.33480/jitk.v11i2.7132). Universitas Nurdin Hamzah, Jambi.

### Masalah dan tujuan

Penyimpanan dokumen di cloud memberikan kemudahan akses, tetapi menimbulkan risiko kebocoran dan perubahan tanpa izin. Penelitian mengusulkan kerangka perlindungan modular yang menggabungkan AES-256 untuk kerahasiaan dokumen, SHA-256 untuk pemeriksaan integritas, dan pengelolaan kunci/otentikasi pengguna. Konteksnya adalah dokumen penting perorangan, perusahaan maupun instansi publik.

### Metode dan arsitektur

Penelitian memakai pendekatan eksperimen dan prototipe. Arsitekturnya mencakup tiga modul pada bagian 4 (hlm. 540–543):

1. **Enkripsi/dekripsi:** melindungi dokumen dengan AES-256.
2. **Hashing dan verifikasi:** menghasilkan SHA-256 sebagai nilai acuan dan membandingkan nilai saat file diambil.
3. **Key Management System (KMS):** membahas pengelolaan/distribusi kunci, autentikasi berbasis password dan mekanisme OTP/email; integrasi/otomatisasi KMS yang lebih lengkap menjadi pengembangan yang disarankan.

Pada bagian implementasi (hlm. 544) artikel menyatakan mode operasi yang dipilih ialah **CBC**. Oleh karena itu, studi ini bukan implementasi AES-GCM. AES-CBC tidak memiliki tag autentikasi bawaan, sehingga penilaian kerahasiaan dan integritas dalam sistem perlu dibedakan.

Abstrak menyebut Google Drive, OneDrive dan MEGA sebagai platform yang akan diuji. Bukti integrasi prototipe yang ditampilkan secara konkret ialah Google Drive, dengan tampilan proses akses credentials dan OTP pada hlm. 545. Perbandingan fitur KMS dari berbagai penyedia tidak berarti seluruh penyedia telah diintegrasikan dalam pengujian yang setara.

### Alur proses

Menurut Gambar 2–4 (hlm. 540–542), dokumen diproses oleh modul AES dan SHA sebelum penyimpanan. File terenkripsi dikirim ke cloud, sedangkan nilai hash disimpan pada basis data hash terpisah. Pada saat pengambilan, sistem memperoleh file dan nilai acuan, menghitung ulang hash, membandingkannya, serta memberikan keluaran/status sesuai hasil.

**Catatan konsistensi sumber:** uraian unggah pada hlm. 541 menyebut hash dihitung terhadap dokumen asli sebelum enkripsi, sementara bagian verifikasi unduhan dan judul tabel contoh membahas hash file terenkripsi. Kedua representasi data tidak boleh dibandingkan secara langsung. Agar valid, hash sebelum dan saat pemeriksaan harus dihitung atas representasi byte yang sama (plaintext yang telah dipulihkan dibandingkan plaintext awal, atau ciphertext dibandingkan ciphertext awal). Ringkasan ini tidak menganggap inkonsistensi tersebut sebagai spesifikasi yang sudah terselesaikan.

### Pengujian dan hasil

Protokol evaluasi (hlm. 545–547) mencakup kinerja enkripsi/dekripsi, pemeriksaan perubahan data pada file, serta simulasi ancaman brute-force dan MITM. Peneliti membahas AES dibanding RSA/ECC untuk menunjukkan kesesuaian enkripsi simetris dalam pemrosesan file besar.

Tabel perbandingan pada Gambar 12 (hlm. 546) memuat sepuluh contoh file TXT, DOCX, PDF, XLSX, JPEG, dan MP4. Berikut beberapa nilai yang terbaca pada gambar tabel:

| Format dan ukuran asli (notasi sumber) | Enkripsi (detik) | Dekripsi (detik) |
|---|---:|---:|
| TXT 31,1 KB | 0,0064 | 0,0037 |
| DOCX 826 KB | 0,1089 | 0,0132 |
| XLSX 153 KB | 0,0080 | 0,0044 |
| JPEG 4,7 MB | 0,0865 | 0,0869 |
| PDF 66,9 MB | 0,9863 | 0,5508 |
| MP4 176,7 MB | 3,0978 | 1,5049 |

Sumber memberi status valid pada sampel yang ditampilkan. Peneliti melaporkan tingkat verifikasi 100% pada pengujian, dan menyatakan kombinasi metode mendukung keamanan dokumen. Tabel perbandingan umum ukuran/waktu RSA dan ECC pada hlm. 538 diberi keterangan *estimated*. Nilai perkiraan tersebut tidak boleh disajikan sebagai hasil benchmark langsung dengan desain eksperimen yang identik.

### Kesimpulan, keterbatasan dan relevansi

- Penelitian menyediakan contoh pemisahan fungsi perlindungan data, pemeriksaan integritas dan pengelolaan kunci dalam penyimpanan cloud.
- Penulis membahas tantangan distribusi/rotasi kunci, skala multiuser, overhead dan pengembangan KMS. Bukti rinci semua skenario serangan dan seluruh platform belum setara dengan klaim luas pada abstrak.
- Hash tanpa kunci dapat mendeteksi perubahan terhadap nilai referensi yang tepercaya. Jika file dan hash referensi sama-sama dapat diganti, hash biasa tidak mengautentikasi file terhadap pihak yang tidak memiliki kunci. Keberhasilan pada sampel bukan jaminan terhadap setiap serangan.
- **Relevansi tinggi:** perlindungan file sebelum penyimpanan awan dan hubungan kerahasiaan dengan integritas. 
- **Pembeda NetBackup:** AES-128-GCM menyediakan enkripsi dan tag autentikasi dalam satu konstruksi; tidak mengadopsi AES-256-CBC + SHA-256 terpisah, KMS, atau OTP hanya untuk meniru studi ini. Storage TA menggunakan layanan S3-compatible, bukan Google Drive.
- BAB I: risiko pengungkapan/modifikasi data pada cloud storage. BAB II: perbedaan konsep integritas dan autentikasi. BAB III: pembanding arsitektur penyimpanan. BAB IV: pengukuran pemulihan dan penolakan data tidak sah.

## 7. Implementasi Sistem Informasi Pengelolaan Arsip Elektronik Dengan Algoritma Hashing Untuk Integritas Data

**Dalimunthe, J. K., & Ikhwan, A. (2026).** CESS (Journal of Computer Engineering, System and Science), 11(1), 41–50. [DOI](https://doi.org/10.24114/cess.v11i1.70979). Universitas Islam Negeri Sumatera Utara.

### Masalah dan tujuan

Kantor Camat Deli Tua memerlukan pengelolaan arsip digital yang memudahkan pencarian serta pemeriksaan apakah suatu dokumen masih sama dengan kondisi saat dicatat. Penelitian mengembangkan aplikasi arsip elektronik yang mengintegrasikan SHA-256 sebagai pemeriksaan integritas dokumen.

### Data penelitian dan metode

- Data berupa arsip resmi kantor, antara lain surat keputusan, surat tugas dan laporan.
- Pengumpulan data: observasi, dokumentasi/literatur dan wawancara terstruktur dengan sepuluh pegawai.
- Pengembangan menggunakan waterfall yang dimodifikasi, perancangan UML, PHP dan MySQL (hlm. 43–45).
- Dua peran utama ialah administrator dan pegawai. Administrator mengelola pengguna, kategori dan persetujuan; pegawai menangani file dan verifikasi sesuai hak akses.
- SHA-256 menghasilkan nilai 256 bit (32 byte, atau 64 karakter heksadesimal). Nilainya disimpan bersama metadata arsip.
- Sistem mencatat aktivitas melalui audit log dan menerapkan kontrol akses.

### Alur pemeriksaan integritas

1. Pegawai mengunggah dokumen.
2. Sistem menghitung SHA-256 terhadap isi file.
3. Nilai hash acuan, nama/nomor dokumen, waktu dan informasi pengunggah disimpan di basis data.
4. Pada pemeriksaan atau unggah ulang, sistem menghitung hash dari data yang diperiksa.
5. Hash hasil pemeriksaan dibandingkan dengan hash awal. Nilai sama mendukung kesimpulan bahwa data sesuai dengan referensi; nilai berbeda menunjukkan data tidak sama.
6. Status verifikasi ditampilkan untuk pengguna, sesuai alur persetujuan sistem.

SHA-256 tidak mengenkripsi data dan tidak dapat didekripsi. Penelitian ini berfokus pada integritas, bukan kerahasiaan. Hash juga bukan tanda tangan digital; autentikasi sumber tidak otomatis diperoleh dari menyimpan hash biasa.

### Pengujian dan hasil

Tabel 1 (hlm. 47) menunjukkan empat contoh arsip: tiga berstatus Verified (dengan variasi Valid, Permanent dan Approved) dan satu Pending/Under Review. Nilai hash pada tabel ditampilkan dalam bentuk pendek; status Pending tidak identik dengan deteksi modifikasi.

Uraian hlm. 48 melaporkan dokumen identik menghasilkan hash sama dan perubahan kecil seperti spasi atau huruf menghasilkan hash berbeda. Evaluasi kinerja dilaporkan sebagai berikut:

| Indikator | Hasil menurut penulis |
|---|---|
| Pencarian arsip manual | 3–5 menit/dokumen |
| Pencarian melalui sistem | 5–10 detik/dokumen |
| Hashing file kecil–sedang | Kurang dari 0,2 detik |
| Hashing file besar | Kurang dari 1 detik |
| Evaluasi pengguna | 10 pegawai; penulis melaporkan peningkatan efisiensi dan kepercayaan pengguna |

Pencarian lebih cepat merupakan hasil digitalisasi/pengelolaan arsip, bukan pengaruh hash saja. Ukuran spesifik dan rincian seluruh ulangan hashing tidak diperlihatkan dalam tabel hasil tersebut.

### Kesimpulan, keterbatasan dan relevansi

- Sistem dapat memverifikasi kesamaan dokumen dengan nilai acuan serta membantu pencarian dan pencatatan aktivitas.
- Penelitian belum menggunakan enkripsi file dan penulis mengusulkan enkripsi serta autentikasi berlapis sebagai pengembangan. Evaluasi hanya dilakukan pada satu instansi dengan jumlah responden terbatas.
- **Relevansi sedang, khusus integritas:** menjadi pembanding bagaimana aplikasi mendeteksi perubahan file. Ini memperjelas bahwa pemeriksaan kesamaan berbasis hash dan authenticated encryption memiliki fungsi serta batasan berbeda.
- **Pembeda NetBackup:** data yang tersimpan dilindungi kerahasiaannya oleh AES-128-GCM dan tag diperiksa saat dekripsi. SHA-256 bukan metode pengamanan tambahan yang perlu dimasukkan hanya karena artikel ini membahasnya.
- BAB II: konsep integritas data; BAB III: pembanding mekanisme validasi; BAB IV: pembuktian bahwa file hasil pemulihan sama dan file tidak sah ditolak. Jangan mengklaim bahwa GCM dan hash biasa merupakan algoritma yang identik.

## 8. Otomatisasi Backup Konfigurasi Perangkat Jaringan Komputer Cisco

**Prasetyo, F. D. J., Sutarjo, H., Triantoro, D., & Sakti, D. V. S. Y. (2024).** MIND (Multimedia Artificial Intelligent Networking Database) Journal, 9(1), 99–112. [DOI](https://doi.org/10.26760/mindjournal.v9i1.99-112). Universitas Budi Luhur.

### Masalah dan tujuan

Administrator jaringan perlu memperoleh salinan konfigurasi perangkat secara berkala untuk mendukung pemeliharaan dan pemulihan jika terjadi masalah. Backup satu per satu berpotensi memakan waktu dan menyebabkan kesalahan manusia. Penelitian mengembangkan Automation Python Network Device (APND) berbasis web untuk mengambil konfigurasi perangkat Cisco beserta riwayat hasil pemrosesan.

### Metode penelitian dan objek data

- Metode Network Development Life Cycle (NDLC): analisis, desain, simulasi prototipe, implementasi, monitoring dan manajemen (hlm. 101–102).
- Analisis dilakukan melalui wawancara teknisi jaringan dan studi literatur. Topologi star, use case dan activity diagram digunakan dalam perancangan.
- Perangkat yang menjadi sasaran adalah router dan switch Cisco, dengan simulasi GNS3 dan uji internal.
- Aplikasi memakai Python untuk mengambil data, PHP/web sebagai antarmuka, serta HTML/CSS/JavaScript.
- Akses jaringan menggunakan VPN, gateway/core switch dan SSH. Daftar perangkat dimasukkan melalui file `ip_list.txt`.
- Informasi yang diambil dapat berbentuk teks konfigurasi aktif dan informasi hardware/kondisi perangkat. Sumber menyebut perintah `show run`, `show inv` dan `show env all` sesuai tujuan masing-masing.

### Alur proses backup

Gambar 2–5 (hlm. 102–105) memperlihatkan hubungan jaringan, pengguna, web dan script Python. Alur dapat diringkas:

1. Network engineer masuk ke aplikasi dan memastikan gateway dapat dijangkau.
2. Pengguna mengunggah daftar alamat perangkat yang ingin dicadangkan dan menentukan kebutuhan waktu pemrosesan.
3. Script Python berkomunikasi dengan perangkat Cisco melalui jaringan yang dapat dijangkau dan SSH yang telah diaktifkan.
4. Sistem mengambil konfigurasi/perintah informasi terkait.
5. Keluaran diproses dan disajikan sebagai file teks yang dapat diunduh pengguna.
6. Riwayat log dapat difilter dan diekspor melalui aplikasi.

VPN dan SSH mendukung keamanan akses/komunikasi ketika mengambil konfigurasi. Artikel tidak menunjukkan enkripsi file menggunakan AES-GCM sebelum hasil disimpan, sehingga keamanan jalur komunikasi tidak boleh dianggap sama dengan pengamanan file setelah penyimpanan.

### Pengujian dan hasil

Tabel 1–3 (hlm. 106–107) mendokumentasikan black-box untuk login, navigasi dan aktivitas halaman, termasuk input valid/tidak valid serta pengunduhan. Seluruh skenario yang dicantumkan berstatus Valid. Gambar 6–12 (hlm. 108–110) memperlihatkan koneksi gateway, proses, hasil konfigurasi dan riwayat.

Dalam bagian kesimpulan (hlm. 111), penulis melaporkan:

| Ukuran pengujian | Angka yang dilaporkan |
|---|---|
| 10 perangkat Cisco | Akurasi 99% |
| 50 perangkat Cisco | Keberhasilan 90% |
| Waktu proses default | 12 detik, dapat disesuaikan |
| Kondisi koneksi yang diacu | Ping di bawah 1.100 ms; penulis merekomendasikan di bawah 300 ms |

Abstrak menyebut model yang dilatih dengan dataset sintetis, namun bagian metodologi/hasil berfokus pada pengembangan aplikasi dan black-box. Dasar matematis angka akurasi dan denominator untuk setiap skenario tidak disajikan terperinci. Karena itu, gunakan angka sebagai laporan penulis, bukan bukti akurasi model yang telah diverifikasi atau target yang harus dicapai NetBackup.

Penurunan angka keberhasilan pada perangkat lebih banyak dikaitkan dengan keterlambatan koneksi. Penulis menyediakan pengaturan waktu pemrosesan untuk mengakomodasi kondisi tersebut.

### Kesimpulan, keterbatasan dan relevansi

- APND memudahkan pengumpulan file konfigurasi, pengunduhan dan pencatatan aktivitas pada perangkat Cisco. Pengujian baru dilakukan untuk kebutuhan internal dan memerlukan penyesuaian di lingkungan lain.
- Penelitian tidak menguji autentikasi file, ciphertext maupun kunci enkripsi pada penyimpanan. Tidak ada bukti pengamanan at-rest dengan AES-GCM.
- **Relevansi sangat tinggi pada objek penelitian:** file konfigurasi perangkat jaringan perlu dicadangkan untuk pemeliharaan/pemulihan; aplikasi otomatis dapat memperoleh dan mengelola hasil backup.
- **Pembeda NetBackup:** penelitian TA berfokus pada pengamanan file backup setelah proses pengambilan konfigurasi dan sebelum penyimpanan S3-compatible menggunakan AES-128-GCM, bukan pembangunan aplikasi otomasi Cisco sebagai fokus utama.
- BAB I: urgensi backup konfigurasi. BAB II: konsep konfigurasi, backup dan otomasi jaringan. BAB III: data penelitian, topologi dan alur sebelum pengamanan.

## 9. Otomasi Backup Konfigurasi Settingan Router Mikrotik Menggunakan Ansible dengan Metode Network DevOps

**Zulfikar, A., & Akbar, Y. (2025).** MALCOM: Indonesian Journal of Machine Learning and Computer Science, 5(1), 57–66. [DOI](https://doi.org/10.57152/malcom.v5i1.1591). Sekolah Tinggi Ilmu Komputer Cipta Karya Informatika. Terbit daring 24 November 2024; tahun edisi jurnal 2025.

### Masalah dan tujuan

PT Fcom Inti Teknologi sebagai penyedia layanan jaringan menghadapi kendala pengelolaan sejumlah router MikroTik secara manual. Backup serta perubahan konfigurasi memerlukan tenaga dan berpotensi menimbulkan kesalahan. Penelitian mengimplementasikan otomasi backup dan konfigurasi melalui Ansible agar tugas dapat dijalankan terpusat serta terjadwal.

### Metode dan data

- Menggunakan Network DevOps/NetDevOps: identifikasi masalah, pengumpulan data melalui studi literatur, observasi dan wawancara, perancangan, pengujian, implementasi dan evaluasi (Gambar 1, hlm. 59).
- Topologi melibatkan server Ansible, router utama dan router lantai 1, 2 serta 3 (Gambar 2, hlm. 60; Tabel 3, hlm. 62).
- Server: Ubuntu 18.04.6 LTS, Intel Core i3 3,30 GHz, RAM 8 GB, SSD 240 GB. Ansible, Winbox 3.40 dan PuTTY 0.80 digunakan dalam lingkungan penelitian.
- Ansible menggunakan inventaris host dan SSH key untuk autentikasi koneksi. Playbook YAML, script Bash dan cronjob mendukung otomasi.
- Data yang dikelola adalah file hasil backup konfigurasi router MikroTik, bukan pesan aplikasi atau dokumen administrasi.

### Alur proses

1. IT staff menyiapkan server otomasi dan inventaris perangkat MikroTik.
2. Server menghubungi perangkat melalui SSH dengan autentikasi kunci.
3. Playbook memberikan perintah backup serta membentuk nama file yang mendukung pengelompokan dan waktu pencadangan.
4. Backup bertanggal diambil ke server; salinan sementara terkait di perangkat dihapus setelah pengambilan untuk mengurangi pemakaian ruang.
5. Script Bash dan cronjob menjalankan tugas sesuai jadwal.
6. Hasil backup disimpan dalam struktur folder server sehingga administrator dapat mengakses versi yang diperlukan.

Sumber membahas jadwal harian/mingguan dan pengujian otomasi dengan interval lima menit. Interval lima menit adalah skenario uji, bukan berarti kebijakan produksi semua backup harus menggunakan interval tersebut.

### Pengujian dan hasil

Tabel 4 (hlm. 63) melaporkan:

| Skenario | Status | Bukti/keterangan sumber |
|---|---|---|
| Pembuatan user MikroTik | Berhasil | Pengguna dapat masuk |
| Penghapusan user MikroTik | Berhasil | Pengguna yang dihapus tidak dapat masuk |
| Backup MikroTik | Berhasil | Data berhasil dicadangkan |
| Otomasi | Berhasil | Backup terjadwal setiap lima menit |

Gambar di hlm. 62–63 memperlihatkan eksekusi backup, hasil di perangkat/server, script dan cronjob. Penulis menilai penggunaan Ansible membantu konsistensi, efisiensi, dan sentralisasi.

### Kesimpulan, keterbatasan dan relevansi

- Tugas backup dan konfigurasi dapat dijalankan otomatis dari satu server. Artikel tidak menyediakan perbandingan waktu numerik yang rinci untuk tiap operasi manual vs otomatis.
- Penulis mencatat tantangan kurva belajar, kompleksitas penerapan, kompatibilitas perangkat nonstandar, serta belum tersedianya monitoring/notifikasi otomatis ketika backup gagal.
- SSH key adalah kunci autentikasi untuk komunikasi antarperangkat; bukan kunci AES-128-GCM untuk mengamankan file di storage. Artikel tidak memperlihatkan pengujian enkripsi file at-rest atau verifikasi tag.
- **Relevansi sangat tinggi pada konteks NetBackup:** studi kasus perusahaan, otomasi backup konfigurasi router, penyimpanan terpusat dan penjadwalan.
- **Pembeda NetBackup:** menggunakan aplikasi NetBackup sebagai alur backup, dengan penambahan pengamanan pada file yang disimpan di S3-compatible storage. Penelitian tidak perlu mengganti mekanisme otomasi menjadi Ansible.
- BAB I: pentingnya backup terjadwal dan operasi perusahaan. BAB II: pengertian otomasi pencadangan konfigurasi. BAB III: pembanding alur pengambilan dan penyimpanan file.

## 10. Otomatisasi Manajemen File Konfigurasi Piranti Remote Laboratorium

**Liandaru, P. G. Q. B. (2024).** *Otomatisasi Manajemen File Konfigurasi Piranti Remote Laboratorium* [Skripsi, Program Studi Informatika, Fakultas Teknologi Informasi, Universitas Kristen Duta Wacana]. 

**Jenis publikasi: skripsi (literatur pendukung), bukan artikel jurnal.** Judul sampul dan tahun 2024 dijadikan acuan bibliografi; pada lembar kelengkapan ujian terdapat keterangan semester/kegiatan 2024/2025. Tidak ada DOI atau URL repositori resmi yang tertera dalam halaman identitas yang digunakan. Jika dimasukkan ke daftar pustaka, sesuaikan tahun dan URL dengan metadata resmi repositori kampus apabila diperlukan.

**Kelengkapan berkas:** PDF yang tersedia memiliki 27 halaman fisik. PDF hlm. 18–19 memuat intisari/abstrak, hlm. 20–24 memuat BAB I, hlm. 25 memuat BAB V (halaman tercetak 70) dan hlm. 26–27 daftar pustaka. BAB II–IV yang disebutkan dalam daftar isi tidak tersedia. Ringkasan berikut tidak merekonstruksi hasil uji atau konfigurasi yang tidak ada dalam PDF.

### Masalah dan tujuan

Laboratorium D Universitas Kristen Duta Wacana menggunakan perangkat jaringan dalam kegiatan praktikum remote. Pengubahan konfigurasi oleh banyak pengguna dapat menyebabkan kesalahan, gangguan jaringan, kehilangan konfigurasi atau menyulitkan pemulihan. Setelah praktikum, konfigurasi perlu disetel ulang untuk pengguna berikutnya. Metode backup dan pemulihan manual dinilai lambat serta rentan kesalahan.

Tujuan penelitian adalah membangun manajemen file konfigurasi terpusat yang dapat melakukan backup/pemulihan secara massal, memelihara versi, serta mengurangi waktu dan upaya yang dibutuhkan untuk mengelola perangkat.

### Data, metode dan ruang lingkup berdasarkan bagian tersedia

- BAB I (PDF hlm. 20, tercetak 16) menyebut inventaris laboratorium berupa 12 router Cisco, 16 switch Cisco dan 16 routerboard MikroTik. Jumlah 44 perangkat tersebut adalah inventaris yang disebut, bukan jumlah perangkat yang terbukti diuji.
- Target penelitian ialah perangkat jaringan di Laboratorium D; ruang lingkup file terbatas pada backup dan pemulihan konfigurasi.
- Metode Waterfall meliputi analisis kebutuhan, perancangan, implementasi, pengujian dan evaluasi (PDF hlm. 23).
- Abstrak menyatakan program dibuat menggunakan Python dan FTP server sebagai lokasi penyimpanan terpusat.
- Kesimpulan menyebut pengelolaan versi, database perangkat, modul penanganan jenis perangkat, dan penanganan kesalahan.
- Daftar isi menunjukkan rencana pembahasan topologi fisik, rancangan topologi, diagram aktivitas, kebutuhan fungsional/nonfungsional, konfigurasi FTP/database dan pengujian pencadangan/pemulihan menyeluruh atau sebagian. Detail pembahasan tersebut tidak tersedia untuk ditelaah.

### Alur fungsi pada tingkat konsep

Berdasarkan abstrak, ruang lingkup BAB I dan kesimpulan:

1. Sistem memperoleh konfigurasi dari perangkat yang terdaftar.
2. File backup dikumpulkan ke penyimpanan terpusat berbasis FTP.
3. Sistem mendukung pengelolaan file dan versinya.
4. File konfigurasi yang diperlukan diambil untuk pemulihan perangkat.
5. Operasi backup/pemulihan dapat dijalankan secara massal maupun terhadap perangkat yang dipilih; penanganan kesalahan menjadi bagian fungsi.

Alur ini merupakan parafrasa fungsi yang dilaporkan, bukan rekonstruksi langkah protokol atau perintah aktual pada BAB III–IV.

### Hasil, kesimpulan dan saran

Abstrak dan BAB V menyatakan sistem berhasil melakukan pencadangan serta pemulihan dengan/tanpa parameter, mendukung beberapa jenis perangkat, mengelola versi file dan menangani kesalahan saat proses berlangsung. Penulis menyebut sistem dapat diperluas apabila perangkat baru terdaftar di database dan modul penanganannya tersedia.

Tidak ada angka waktu backup manual vs otomatis, tabel jumlah percobaan, persentase keberhasilan independen atau bukti file hasil uji yang dapat diperiksa dari berkas yang diberikan. Jangan mengisi angka tersebut dengan dugaan. Klaim keberhasilan berasal dari abstrak/kesimpulan peneliti saja.

Saran pada PDF hlm. 25:
- Mendukung perangkat dengan kata sandi berbeda (peneliti menyebut perangkat laboratorium saat itu menggunakan kata sandi yang sama).
- Menangani pemulihan perangkat yang kehilangan alamat IP/konektivitas.
- Menyediakan antarmuka grafis.
- Memperluas akses melalui alamat publik dan IPv6.

### Relevansi dan pembeda terhadap NetBackup

**Relevansi tinggi pada objek backup konfigurasi:** contoh pengelolaan file terpusat dan perangkat lebih dari satu jenis/vendor, termasuk kebutuhan restore serta pemeliharaan versi. Juga mendukung pemahaman bahwa file konfigurasi harus dapat dipulihkan ketika dibutuhkan.

**Pembeda:** lingkungan laboratorium dibanding perusahaan, FTP dibanding S3-compatible storage, serta fokus otomasi manajemen file dibanding pengamanan file dengan AES-128-GCM. Naskah yang tersedia tidak menunjukkan bahwa file hasil backup dienkripsi menggunakan AES-GCM, sehingga tidak boleh dianggap penelitian kriptografi.

Gunakan sebagai literatur pendukung BAB I–III mengenai backup, pemulihan dan otomasi konfigurasi. Jika kampus mensyaratkan sepuluh artikel jurnal, tambahkan satu artikel jurnal yang memenuhi ketentuan; skripsi ini tidak dapat otomatis dihitung sebagai jurnal kesepuluh.

## Sintesis penelitian terdahulu

### A. Matriks pembanding seluruh referensi terbaru

| No. | Penelitian (tahun) | Objek data | Metode/teknologi utama | Lokasi penyimpanan/lingkungan | Fokus pengujian | Pembeda terhadap TA NetBackup |
|---:|---|---|---|---|---|---|
| 1 | Ruswandi & Windarto (2022) | Nilai/kolom basis data helpdesk | AES-128 dan Vigenere | PHP/MySQL | Fungsi, keterbacaan data pada akses tabel | Bukan file backup utuh, bukan GCM |
| 2 | Kaaffah dkk. (2025) | DOCX, PDF, XLSX | AES-128, SHA-256 dan salt | Sistem dokumen web lokal | Enkripsi, pemulihan, ukuran dan waktu | Bukan konfigurasi jaringan pada S3; mode GCM belum dipastikan |
| 3 | Hernandi & Chandra (2024) | File rekam medis JPG/PDF | AES-256 dilanjutkan AES-GCM 256 bit | Sistem rekam medis web | Black-box, perubahan keluaran dan pemulihan | Dua lapisan, objek rekam medis |
| 4 | Firdaus dkk. (2025) | DOCX, JPG, MP4 | AES dan RSA (hybrid) | AWS S3/lokal | Waktu, black-box, perubahan ciphertext/kunci | RSA untuk kunci, file umum, AWS S3; mode AES tidak dipastikan |
| 5 | Patria & Andriati (2025) | PDF | AES-GCM vs ChaCha20-Poly1305 | Standalone server | Waktu, stabilitas, throughput, overhead | Komparasi algoritma; tidak berfokus pada backup/storage S3 |
| 6 | Surya dkk. (2025) | Dokumen dan file umum | AES-256-CBC + SHA-256 | Prototipe cloud; Google Drive | Pemulihan, hash dan performa | Enkripsi dan hash terpisah, bukan GCM |
| 7 | Dalimunthe & Ikhwan (2026) | Arsip elektronik kantor | SHA-256 | PHP/MySQL, sistem arsip | Verifikasi hash dan waktu pencarian | Pemeriksaan integritas tanpa enkripsi file |
| 8 | Prasetyo dkk. (2024) | Konfigurasi router/switch Cisco | Python, SSH, VPN, NDLC | APND, hasil file teks | Otomasi, fungsi web, keberhasilan backup | Fokus pengambilan konfigurasi; tidak menunjukkan enkripsi objek |
| 9 | Zulfikar & Akbar (2025) | Backup konfigurasi router MikroTik | Ansible, SSH, Bash, cronjob, NetDevOps | Server otomasi | Backup terjadwal dan fungsi konfigurasi | Fokus otomasi; tidak menunjukkan AES-GCM pada file |
| 10 | Liandaru (2024) | Konfigurasi Cisco dan MikroTik | Python, FTP, Waterfall | Remote laboratorium, server FTP | Backup/pemulihan dan versi menurut abstrak/kesimpulan | Skripsi, lingkungan lab; bagian uji rinci PDF tidak tersedia |
| **TA** | **Usulan penelitian NetBackup** | **File backup konfigurasi perangkat jaringan** | **AES-128-GCM** | **S3-compatible storage melalui NetBackup di PT Lucky Mom Indonesia** | **Kerahasiaan, pemulihan, autentikasi dan evaluasi sesuai ruang lingkup** | **Pengamanan file konfigurasi pada alur backup yang telah tersedia** |

Kolom usulan TA adalah posisi penelitian, bukan hasil pengujian yang sudah diperoleh. Detail mekanisme pengambilan konfigurasi, format file hasil enkripsi, komponen paket dan parameter mengikuti versi implementasi NetBackup yang sebenarnya.

### B. Pengelompokan referensi berdasarkan fungsi dalam TA

| Kelompok kebutuhan | Referensi utama | Kegunaan yang tepat |
|---|---|---|
| Backup konfigurasi dan otomasi perangkat jaringan | 8, 9, 10 | Menjelaskan urgensi pencadangan, objek file konfigurasi, alur pengambilan, backup/pemulihan terpusat, konteks perangkat dan organisasi |
| Implementasi AES pada aplikasi | 1, 2, 3 | Menjelaskan penggunaan kriptografi simetris pada proses penyimpanan serta pemulihan data |
| AES-GCM / AEAD | 3, 5 | Teori dan praktik pemanggilan fungsi enkripsi terautentikasi, tag dan nonce; parameter TA harus mengikuti implementasinya |
| Perlindungan sebelum penyimpanan cloud | 4, 6 | Perbandingan alur enkripsi lokal/aplikasi, penyimpanan ciphertext, pengambilan dan pemulihan |
| Integritas dan autentikasi | 3, 4, 5, 6, 7 | Membedakan GCM/MAC (autentikasi berkunci) dari pemeriksaan hash terhadap referensi; merancang uji penolakan apabila data berubah |
| Pengukuran waktu dan ukuran | 2, 3, 4, 5, 6 | Menetapkan batas waktu, variasi ukuran, pengulangan dan pemisahan durasi transfer dari durasi kriptografi |
| Penelitian dosen pembimbing | 1 | Dipertahankan; penerapan AES-128 melalui aplikasi |
| Literatur nonjurnal | 10 | Konteks backup/pemulihan konfigurasi multivendor dan manajemen file; tidak dihitung otomatis sebagai jurnal |

Jurnal nomor 6 dan 7 memakai SHA-256, sedangkan jurnal nomor 1–2 merupakan referensi yang secara eksplisit dipertahankan. Keempatnya tidak memperluas judul atau metode utama penelitian NetBackup. Nomor 6 mendukung konsep pengamanan file pada cloud dan nomor 7 mendukung konsep integritas/perbandingan mekanisme validasi.

### C. Panduan penerapan dalam laporan TA

#### BAB I — Pendahuluan

- **Pentingnya file konfigurasi dan backup:** utamakan 8, 9 dan 10 untuk menjelaskan peranan backup terhadap pemeliharaan dan pemulihan jaringan.
- **Risiko file tersimpan:** gunakan 3, 4 dan 6 untuk menunjukkan masalah perlindungan informasi pada dokumen dan penyimpanan.
- **Pilihan AES-128-GCM:** gunakan 1–3 dan 5 sesuai peran masing-masing, dengan penjelasan bahwa AES-128 adalah ukuran kunci dan GCM adalah mode authenticated encryption. Jangan menyebut semua artikel tersebut memakai AES-128-GCM.
- **Celah penelitian:** rangkaian penelitian terdahulu membahas otomasi backup, enkripsi file, AEAD dan penyimpanan cloud dalam konteks yang berbeda. Penelitian TA menggabungkan titik persoalan yang relevan pada backup konfigurasi di NetBackup, dalam batas daftar literatur yang dikaji.

#### BAB II — Landasan teori

- Teori backup konfigurasi dan otomasi jaringan didukung nomor 8–10.
- Teori AES dan kriptografi simetris didukung nomor 1–3.
- AES-GCM dan AEAD didukung nomor 3 dan 5; gunakan sumber standar untuk definisi dan rumus.
- Cloud/object storage dan perlindungan sebelum penyimpanan didukung nomor 4 dan 6. Bedakan AWS S3 dan S3-compatible storage secara akurat.
- Integritas didukung nomor 5–7; jelaskan perbedaan hash dan tag autentikasi. Hash tidak memberi kerahasiaan dan tidak mengautentikasi data dengan kunci.
- Sumber teori primer dapat dicantumkan terpisah dari daftar jurnal: [FIPS 197](https://doi.org/10.6028/NIST.FIPS.197-upd1) dan [NIST SP 800-38D](https://doi.org/10.6028/NIST.SP.800-38D). Keduanya adalah standar, bukan artikel jurnal. Gunakan bersama artikel yang relevan sesuai pedoman kampus.
- BAB II tetap menjelaskan konsep, bukan konfigurasi atau source code NetBackup. Rancangan komponen dan alurnya berada di BAB III; kode serta hasil di BAB IV.

#### BAB III — Metodologi penelitian

| Subbab/kebutuhan | Rujukan pembanding | Adaptasi |
|---|---|---|
| Data penelitian | 8, 9, 10 | Inventaris perangkat, sumber file konfigurasi, format, ukuran dan jumlah sampel aktual |
| Metode pembanding | 1–10 | Perbedaan metode, objek, alur, lokasi penyimpanan dan cara pengujian; jangan hanya membandingkan nama algoritma |
| Topologi dan sistem awal | 8, 9, 10 | Gambarkan jalur perangkat menuju aplikasi sampai storage, tandai titik pengamanan |
| Rancangan enkripsi/dekripsi | 3, 4, 5, 6 | Alur kriptografi sebelum unggah, pengambilan file dan dekripsi terautentikasi; sesuaikan dengan kode final |
| Rancangan pengujian fungsional | 3, 4, 8, 9 | Skenario berhasil/gagal dan kriteria penerimaan |
| Rancangan pengujian autentikasi | 3, 4, 5, 7 | Bedakan keberhasilan fungsi, integritas data dan autentikasi; uji perubahan komponen yang relevan |
| Rancangan evaluasi waktu/ukuran | 2, 3, 4, 5, 6 | Input yang sama, unit konsisten, jumlah ulangan yang terdefinisi, pemisahan proses jaringan |
| Rancangan menu/layar | 3, 4, 7, 8 | Fitur pengguna yang terkait backup, riwayat/status dan pengambilan file, meskipun kriptografi berjalan di belakang layar |

#### BAB IV — Implementasi dan pengujian

Berdasarkan pembanding, bukti yang perlu dipersiapkan apabila sesuai rancangan TA:

1. Kondisi sistem dan file backup sebelum fitur AES-128-GCM ditambahkan.
2. Bukti objek hasil backup dengan fitur pengamanan, tanpa mengekspos kunci atau konfigurasi jaringan sensitif.
3. Bukti pengambilan file valid dan kesamaan byte hasil dekripsi dengan input (perbandingan file secara langsung atau metode ukur yang telah ditentukan).
4. Pengujian pada salinan objek di bucket/lingkungan uji: ciphertext atau tag diubah, kunci tidak sesuai, dan komponen autentikasi lain sesuai desain. Sistem harus menolak data tidak valid dan tidak memberikan plaintext yang belum terautentikasi.
5. Pengukuran durasi kriptografi dan durasi backup/pengambilan secara terpisah, apabila merupakan indikator penelitian yang disepakati.
6. Pengukuran ukuran aktual format penyimpanan. Jika kompresi digunakan, pisahkan perubahan ukuran akibat kompresi dari tambahan paket enkripsi.
7. Rekap hasil nyata dan pembahasan keterbatasan. Jangan menggunakan angka performa sumber sebagai angka hasil penelitian sendiri.

### D. Posisi penelitian (contoh rumusan)

> Penelitian terdahulu telah membahas otomatisasi backup konfigurasi perangkat jaringan untuk mempermudah pencadangan dan pemulihan, penerapan AES untuk melindungi file, serta perlindungan dokumen sebelum disimpan pada penyimpanan awan. Penelitian ini berfokus pada penerapan AES-128-GCM untuk pengamanan file backup konfigurasi perangkat jaringan pada S3-compatible storage melalui aplikasi NetBackup di PT Lucky Mom Indonesia. Evaluasi diarahkan pada keberhasilan pemulihan file, penolakan data yang tidak dapat diautentikasi, serta dampak pemrosesan sesuai indikator penelitian.

Pernyataan ini mendeskripsikan pembeda terhadap sepuluh sumber yang dipilih, bukan klaim bahwa penelitian merupakan implementasi pertama di dunia atau bahwa semua sistem terdahulu tidak aman.

### E. Catatan administratif dan akademik

1. **Daftar kini berisi 9 jurnal + 1 skripsi.** Referensi 10 merupakan literatur yang relevan, tetapi belum memenuhi kuota sepuluh artikel jurnal jika kuota tersebut diwajibkan. Tahun publikasi jurnal pada daftar 1–9 berada pada 2022–2026.
2. Referensi 3–5 sebelumnya sudah muncul dalam daftar lama pada nomor 4, 8 dan 9; sekarang dinomori ulang. Entri lama nomor 3 (data siswa), 5 (Endecrypt), 6 (EduChat), 7 (kriptografi kunci publik) dan 10 (steganografi) telah digantikan. Referensi baru yang ditambahkan ialah nomor 6–10.
3. Daftar ini mencampurkan penelitian tentang **algoritma/metode keamanan**, **penyimpanan**, dan **objek backup konfigurasi**. Tidak semua jurnal harus membahas AES-GCM jika relevansinya memang untuk objek dan konteks penelitian. Tidak perlu mengubah penelitian agar mengikuti semua metode yang dirujuk.
4. Cek DOI serta metadata sumber saat menyusun daftar pustaka final. Untuk nomor 10, gunakan naskah lengkap/metadata repository resmi bila hendak mengutip metodologi atau angka hasil yang belum ada di berkas lampiran.
5. Catatan kritis pada setiap ringkasan bertujuan menjaga konsistensi ilmiah. Jangan mengulang klaim bahwa ukuran ciphertext yang lebih besar membuktikan kekuatan enkripsi, bahwa SHA-256 identik dengan tag GCM, atau bahwa keamanan jaringan SSH dengan sendirinya melindungi file pada storage.
