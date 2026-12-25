# Rangkuman dan Analisis Empat Contoh Skripsi Bidang Security

**Nama dokumen:** skripsi-example.md  
**Tema acuan:** Implementasi AES, AES-GCM, pengamanan file, serta pengujian keamanan sistem  
**Konteks pemanfaatan:** Tugas Akhir NetBackup di PT Lucky Mom Indonesia  
**Tanggal penyusunan:** 21 Desember 2026

---

## Daftar isi

1. [Tujuan, identitas sumber dan peta halaman](#1-tujuan-dan-cara-menggunakan-dokumen)
2. [S1: AES-256 dan SHA-256 untuk file](#2-skripsi-s1--aes-256-dan-sha-256-untuk-enkripsi-serta-validasi-file)
3. [S2: ASCON-128 dan AES-128-GCM pada ESP32](#3-skripsi-s2--evaluasi-ascon-128-dan-aes-128-gcm-pada-esp32)
4. [S3: AES-GCM pada sistem IoT](#4-skripsi-s3--implementasi-end-to-end-payload-encryption-dengan-aes-gcm)
5. [S4: AES pada repository online](#5-skripsi-s4--implementasi-aes-pada-sistem-repository-berbasis-online)
6. [Perbandingan menyeluruh](#6-perbandingan-menyeluruh-empat-skripsi)
7. [Sintesis penyusunan BAB I–V NetBackup](#7-sintesis-untuk-penyusunan-skripsi-netbackup)
8. [Catatan konsistensi dan batas penerapan](#8-catatan-konsistensi-dan-hal-yang-tidak-boleh-diadopsi-begitu-saja)
9. [Kesimpulan](#9-kesimpulan-akhir)
10. [Daftar sumber](#10-daftar-sumber-dokumen-yang-dirangkum)

## 1. Tujuan dan cara menggunakan dokumen

Dokumen ini merangkum empat naskah skripsi yang diberikan pengguna. Rangkuman tidak hanya mengambil abstrak atau kesimpulan, tetapi membahas latar belakang, perumusan masalah, batasan, landasan teori, metodologi, rancangan sistem, implementasi, cara pengujian, hasil, kelebihan, keterbatasan, dan pola penulisan masing-masing penelitian.

Dokumen juga membandingkan keempat contoh dengan kebutuhan Tugas Akhir berjudul **Implementasi AES-128-GCM untuk Pengamanan File Backup Konfigurasi Perangkat Jaringan pada S3-Compatible Storage melalui Aplikasi NetBackup di PT Lucky Mom Indonesia**. Judul tersebut menjadi konteks analisis, bukan bukti bahwa setiap rincian rancangan NetBackup telah diterapkan atau diuji.

### 1.1 Daftar sumber primer

| ID | Penulis, tahun dan institusi | Judul skripsi | Jumlah halaman PDF |
|---|---|---|---:|
| S1 | Nabila Yusra (2026), Universitas Muhammadiyah Sumatera Utara | Algoritma AES-256 untuk Proses Enkripsi–Dekripsi File dan Algoritma SHA-256 untuk Validasi Integritas File | 74 |
| S2 | Maulana Muslih (2025), Universitas Muhammadiyah Yogyakarta | Evaluasi Performa Algoritma ASCON-128 dan AES-128 GCM pada ESP32 dalam Studi Kasus Pemantauan Data Kesehatan | 189 |
| S3 | Kayla Nisrina Azzahra Rifananda (2026), Universitas Dinamika | Implementasi End-to-End Payload Encryption Menggunakan AES-GCM pada Sistem IoT | 64 |
| S4 | Subhan Abdul Hakim (2021), UIN Syarif Hidayatullah Jakarta | Implementasi Advanced Encryption Standard pada Sistem Repository Berbasis Online (Studi Kasus: PT BPRS Al Salaam Amal Salman) | 152 |

Nama berkas sumber:
- S1 — `ALGORITMA AES-256 UNTUK PROSES ENKRIPSI.pdf`
- S2 — `EVALUASI PERFORMA ALGORITMA ASCON-128 DAN.pdf`
- S3 — `IMPLEMENTASI END-TO-END PAYLOAD ENCRYPTION.pdf`
- S4 — `IMPLEMENTASI ADVANCED ENCRYPTION STANDARD PADA SISTEM.pdf`

### 1.2 Pedoman membaca dan mengutip

- **PDF hlm.** berarti nomor halaman fisik, dihitung mulai dari halaman pertama berkas termasuk sampul, bukan nomor tercetak pada halaman naskah. Hal ini memudahkan pencarian meskipun ada selisih penomoran di daftar isi.
- Bagian berjudul **Isi penelitian** menjelaskan hal yang dituliskan peneliti. Bagian **Catatan kritis** dan **Pelajaran untuk NetBackup** merupakan analisis penyusun rangkuman, bukan kesimpulan dari penulis asli.
- Angka hasil penelitian dipertahankan mengikuti sumber, dengan tanda desimal disesuaikan ke penulisan Indonesia jika diperlukan. Perhitungan tambahan dinyatakan sebagai hasil turunan.
- Keempat sumber merupakan skripsi, bukan empat artikel jurnal. Gunakan terutama untuk mempelajari pola penyusunan dan penelitian terdahulu yang relevan. Status kelayakannya sebagai referensi wajib harus mengikuti panduan kampus. Metadata publikasi jurnal, DOI, akreditasi atau status kelulusan tidak diverifikasi melalui situs eksternal.
- Hasil uji penelitian lain tidak boleh disalin menjadi hasil NetBackup.
- Lampiran S3 disebutkan dalam daftar isi tetapi tidak tersedia dalam PDF yang diberikan. PDF tersebut berakhir pada Daftar Pustaka.
- Dokumen ini merupakan parafrasa dan analisis; bukan reproduksi skripsi, bukan pengganti membaca sumber primer, dan bukan revisi TA-Master.

### 1.3 Peta lokasi isi dalam berkas

| Bagian | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| BAB I | PDF 17–22 | PDF 17–20 | PDF 13–15 | PDF 22–31 |
| BAB II | PDF 23–34 | PDF 21–47 | PDF 16–35 | PDF 32–71 |
| BAB III | PDF 35–48 | PDF 48–77 | PDF 36–47 | PDF 72–76 |
| BAB IV | PDF 49–66 | PDF 78–103 | PDF 48–61 | PDF 77–137 |
| BAB V | PDF 67–68 | PDF 104–106 | PDF 62–63 | PDF 138–145 |
| BAB VI | — | — | — | PDF 146–147 |
| Referensi dan bagian akhir | PDF 69–74 | PDF 107–189 | PDF 64 | PDF 148–152 |

## 2. Skripsi S1 — AES-256 dan SHA-256 untuk enkripsi serta validasi file

### 2.1 Identitas dan gambaran penelitian

- Penulis: Nabila Yusra.
- Tahun: 2026.
- Program studi: Sistem Informasi, Fakultas Ilmu Komputer dan Teknologi Informasi, Universitas Muhammadiyah Sumatera Utara.
- Objek: file digital, terutama dokumen teks, PDF, dan dokumen pengolah kata.
- Metode pengamanan: AES-256 untuk menjaga kerahasiaan isi file dan SHA-256 untuk memeriksa kesamaan isi file.
- Produk penelitian: aplikasi web yang dijalankan secara lokal, dengan fitur memilih file, memasukkan kata sandi, mengenkripsi, mendekripsi, memeriksa hash dan mengunduh hasil.
- Lingkup: perlindungan file, bukan sistem penyimpanan cloud atau keamanan jaringan.
- Fokus pembuktian: data berubah menjadi bentuk terenkripsi, dapat dipulihkan, dan hash hasil pemulihan sama dengan hash awal, disertai pengukuran waktu.

Skripsi ini relevan karena sama-sama mengamankan **file utuh**, bukan hanya atribut basis data atau pesan teks kecil. Perbedaannya dengan NetBackup adalah file diolah melalui interaksi pengguna, sedangkan backup konfigurasi direncanakan diamankan melalui alur aplikasi secara otomatis. S1 juga menggunakan SHA-256 sebagai metode validasi terpisah, sedangkan AES-GCM menyediakan autentikasi data melalui tag.

### 2.2 BAB I — Pendahuluan (PDF 17–22)

#### Latar belakang

Peneliti berangkat dari peningkatan penggunaan file digital dalam kegiatan pribadi dan organisasi. Semakin banyak informasi penting disimpan dalam bentuk digital, semakin besar kebutuhan untuk mencegah pihak yang tidak berhak membaca file, serta memastikan file tidak berubah tanpa diketahui.

Latar belakang membahas dua kebutuhan yang berbeda:

1. **Kerahasiaan**: isi file tidak dapat dibaca secara langsung tanpa kunci yang sesuai.
2. **Integritas**: isi file yang dipulihkan harus sesuai dengan isi file sebelum diamankan.

Peneliti kemudian mengusulkan AES-256 untuk enkripsi dan SHA-256 untuk menghasilkan sidik digital file. Hash sebelum enkripsi dibandingkan dengan hash setelah dekripsi untuk menunjukkan apakah isi yang dipulihkan sama.

Alur penulisan latar belakang bergerak dari masalah umum, kebutuhan pengamanan, pemilihan metode, kemudian penelitian yang ingin dilakukan. Ini lebih tepat untuk BAB I daripada memulai langsung dengan perhitungan AES.

#### Rumusan masalah dan tujuan

Lima pertanyaan penelitian (PDF hlm. 20) dapat diparafrasakan sebagai berikut, dengan tujuan yang sepadan pada PDF hlm. 21:

| Fokus rumusan masalah | Tujuan yang terkait |
|---|---|
| Penerapan AES-256 untuk enkripsi dan dekripsi | Menjaga isi file tetap rahasia dan memungkinkan pemulihan |
| Penggunaan SHA-256 untuk mengecek keutuhan file | Menerapkan pemeriksaan kesamaan isi file |
| Pengujian integritas melalui hash awal dan akhir | Membuktikan pemeriksaan bekerja pada sampel |
| Tingkat keamanan dari gabungan kedua algoritma | Mengevaluasi perlindungan terhadap perubahan tidak sah |
| Waktu enkripsi, dekripsi dan validasi | Menilai performa sistem |

Secara substansi peneliti ingin menunjukkan bahwa proses pengamanan dan pemulihan bisa berlangsung dengan benar. Walaupun validasi disebut dalam tujuan pengukuran waktu, hasil tabel tidak memisahkan durasi validasi hash.

#### Batasan

- File yang ditangani difokuskan pada beberapa format dokumen, antara lain TXT, PDF, dan DOCX.
- Aplikasi berjalan secara lokal.
- Pemanfaatan AES dan SHA menjadi pusat penelitian; jaringan, penyimpanan online, multiuser, distribusi/pengamanan kunci tidak menjadi fokus penerapan.
- Evaluasi diarahkan pada fungsi dan waktu proses dalam lingkungan pengujian penelitian.

**Pelajaran:** rumusan masalah sebaiknya dapat dijawab langsung oleh skenario pengujian. Untuk NetBackup, rumusan mengenai kerahasiaan dan deteksi perubahan dapat dijawab melalui pemeriksaan isi objek terenkripsi dan penolakan dekripsi ketika data atau kunci tidak sesuai.

### 2.3 BAB II — Landasan teori (PDF 23–34)

| Kelompok teori | Isi pembahasan | Peranan dalam penelitian |
|---|---|---|
| Keamanan informasi | Kerahasiaan, integritas, ketersediaan | Menjelaskan kebutuhan pengamanan file |
| Kriptografi | Plaintext, ciphertext, kunci, kriptografi simetris | Memperkenalkan pengamanan dan pemulihan |
| AES | Algoritma simetris berbasis blok 128 bit, variasi kunci | Dasar metode enkripsi |
| AES-256 | Rangkaian transformasi enkripsi dan dekripsi | Menjelaskan jalannya algoritma |
| SHA-256 | Fungsi hash dengan keluaran 256 bit, perubahan input memengaruhi hash | Pemeriksaan isi file |
| Fungsi hash | Determinisme, sifat satu arah dan karakteristik hash | Dasar pembandingan nilai hash |
| Alat pengembangan | Python, Visual Studio Code | Mendukung pembangunan aplikasi |
| Penelitian terdahulu | Tabel ringkasan lima studi terkait | Menunjukkan hubungan dengan penelitian yang diusulkan |

Pada bagian kriptografi, gambar skema simetris menjelaskan bahwa kunci yang sama digunakan untuk proses enkripsi dan dekripsi. Bagian AES menjelaskan transformasi SubBytes, ShiftRows, MixColumns dan AddRoundKey serta kebalikan transformasi pada proses dekripsi AES sesuai mekanisme bloknya.

Ukuran blok AES selalu 128 bit. Perbedaan AES-128, AES-192, AES-256 terletak pada panjang kunci dan jumlah round: masing-masing 10, 12, dan 14. Apabila ada istilah yang menyiratkan variasi ukuran blok berdasarkan panjang kunci dalam sumber, jangan mengikutinya.

S1 umumnya menggunakan diagram dan uraian tahapan, bukan tabel perhitungan manual lengkap untuk seluruh round AES. SHA-256 juga dijelaskan melalui kegunaan dan sifatnya, bukan melalui perhitungan semua putaran fungsi hash.

#### Penelitian terdahulu

Tabel 2.1 mencakup lima kelompok penelitian:

1. Purwanti dan rekan (2025): AES-256 untuk pengamanan basis data mahasiswa.
2. Indrayani dan rekan: enkripsi/dekripsi berbagai jenis file (terdapat perbedaan tahun antara tabel dan uraian; verifikasi sumber asli sebelum memasukkan ke daftar pustaka).
3. Fathurrozi dan Selviyani (2021): pengamanan file menggunakan AES-256-CBC dan SHA-256.
4. Herman dan rekan (2021): dokumen digital dengan AES-128 dan SHA-256.
5. Latip (2025): kajian AES dan Vigenere untuk teks.

Tabel menggunakan identitas, judul dan hasil penelitian. Ini memudahkan pembaca melihat tema, tetapi belum secara eksplisit memperlihatkan perbedaan objek, mode enkripsi, titik pengamanan dan indikator pengujian dengan penelitian baru.

**Pelajaran:** Tabel penelitian terdahulu NetBackup dapat menambahkan kolom objek data, algoritma dan mode, titik penerapan, jenis pengujian, hasil, serta perbedaan. Hindari hanya menumpuk judul dan kesimpulan.

### 2.4 BAB III — Analisis dan perancangan (PDF 35–48)

#### Data penelitian

File diperoleh dari dataset publik Kaggle dan dipilih dalam beberapa format serta ukuran. Tabel 3.1 (PDF hlm. 37) mencantumkan antara lain file berita teks, dokumen, PDF, dan kumpulan surel teks. Contoh nama yang tertulis meliputi `bbc-news-data.txt`, `dokumen 1.doc`, `file1.pdf`, `emails.txt` dan `File R.pdf`.

Tabel menuliskan ukuran seperti 4.962 KB, 16.656 KB, 7.886 KB dan 30.511 KB sebagaimana notasi sumber. Daftar yang ditampilkan mengandung tanda kelanjutan, sehingga tidak cukup untuk menyimpulkan jumlah seluruh dataset dari contoh tersebut saja. Ekstensi pada beberapa nama juga tidak sepenuhnya konsisten dengan label jenis file dalam tabel; bukan alasan untuk mengubah data sumber.

Pada penelitian file, data perlu dideskripsikan hingga pembaca tahu apa yang dilindungi, format, asal, dan ukuran. Ini merupakan contoh yang dapat diterapkan pada file konfigurasi perangkat jaringan.

#### Metode penelitian

Diagram penelitian (Gambar 3.1, PDF hlm. 38) membentuk urutan dari identifikasi masalah, pengumpulan data, perancangan aplikasi, implementasi, pengujian hingga analisis. Terdapat pemisahan antara proses penelitian keseluruhan dan proses teknis aplikasi.

Rancangan sistem (Gambar 3.2, PDF hlm. 43) menjelaskan hubungan enkripsi, dekripsi dan validasi file di tingkat alur aplikasi.

#### Rancangan proses file

Alur dapat diringkas sebagai berikut:

1. Pengguna memilih file.
2. Pengguna memasukkan kata sandi untuk menjalankan fungsi enkripsi.
3. Sistem menghitung SHA-256 file awal sebagai nilai acuan.
4. Sistem menjalankan enkripsi AES-256.
5. File terenkripsi disimpan atau diunduh.
6. Pada pemulihan, pengguna memberikan file terenkripsi dan kata sandi.
7. Sistem mendekripsi file.
8. SHA-256 file hasil dekripsi dihitung.
9. Sistem membandingkan kedua hash dan menampilkan status.

Perlu diketahui bahwa metode pembentukan kunci AES dari kata sandi (misalnya apakah ada KDF, salt, iterasi) dan pengelolaan nilai hash acuan yang tepercaya tidak diperinci secara cukup untuk menyimpulkan bahwa rancangan perlindungan kuncinya sudah kuat. Rangkuman tidak menganggap kata sandi teks otomatis merupakan kunci AES-256 yang benar.

#### Rancangan tampilan dan penanganan kegagalan

Mockup pada PDF hlm. 46–47 memperlihatkan kebutuhan pengguna: kolom pemilihan file, kata sandi, tombol Encrypt/Decrypt, keluaran hash, hasil validasi, dan unduhan. Sistem dirancang memberikan pemberitahuan jika hash tidak cocok dan file tidak berstatus valid.

Ini contoh baik untuk membedakan rancangan layar dari hasil implementasinya. Untuk NetBackup, enkripsi berlangsung di belakang layar sehingga desain yang relevan dapat menggambarkan halaman backup, daftar status dan riwayat, serta pengambilan file, bukan menambah menu kriptografi yang tidak dibutuhkan.

### 2.5 BAB IV — Hasil dan pembahasan (PDF 49–66)

#### Lingkungan implementasi

Aplikasi dikembangkan dengan Python, Flask untuk web lokal, pustaka PyCryptodome untuk fungsi AES, hashlib untuk fungsi hash, serta Visual Studio Code dan browser. Peneliti menyebut kebutuhan perangkat dengan Windows 10/11, kelas prosesor Intel Core i3 dan RAM minimal 4 GB.

#### Bukti implementasi sistem

Rangkaian gambar pada bagian hasil memperlihatkan:

- Gambar 4.1–4.2: tampilan aplikasi enkripsi/dekripsi yang telah dibangun.
- Gambar 4.3–4.5: file sumber, pemilihan file/kata sandi, enkripsi dan keluaran hash.
- Gambar 4.6: contoh file dalam bentuk terenkripsi.
- Gambar 4.7–4.9: pemilihan file terenkripsi, dekripsi, validasi dan file hasil pemulihan.
- Gambar 4.10: kondisi hash tidak cocok.
- Gambar 4.11: kondisi kata sandi belum diisi.

Pendekatannya bukan hanya menjelaskan bahwa program bisa bekerja, tetapi memperlihatkan bukti input, proses melalui antarmuka, output dan penanganan kegagalan.

#### Pengujian waktu

Tabel 4.1 pada PDF hlm. 65 menuliskan tiga contoh pengukuran:

| File pada tabel | Ukuran (notasi sumber) | Enkripsi (detik) | Dekripsi (detik) |
|---|---:|---:|---:|
| dokumen 5.doc | 1.132 KB | 0,057 | 0,127 |
| pdf 1.pdf | 10 KB | 0,2957 | 0,115 |
| file 3.txt | 30.511 KB | 1,305 | 0,8843 |

Waktu bervariasi menurut file dan lingkungan. Tidak semua angka mengikuti hubungan ukuran-waktu yang seragam. Data tersebut merupakan pengukuran dari skenario peneliti; tidak cukup untuk menyimpulkan bahwa format tertentu selalu paling cepat atau bahwa ukuran secara mutlak menentukan waktu. Batas pengukuran, jumlah repetisi, variasi waktu, dan biaya fungsi SHA secara terpisah belum ditunjukkan secara memadai.

#### Pengujian integritas

Tabel 4.2 (PDF hlm. 65–66) memperlihatkan nilai SHA-256 sebelum enkripsi dan setelah dekripsi untuk tiga file. Ketiganya dilaporkan cocok sehingga ketiga file pada tabel berhasil dipulihkan tanpa perbedaan yang terdeteksi melalui hash.

Makna hasil:
- File terenkripsi dapat didekripsi menggunakan mekanisme yang disediakan.
- Hash hasil dekripsi cocok dengan hash file awal pada sampel pengujian.
- Kesesuaian ini mendukung keberhasilan pemulihan data pada sampel, tetapi bukan bukti bahwa semua ancaman terhadap integritas telah diatasi.

Hash tanpa kunci hanya dapat digunakan untuk memeriksa kesamaan terhadap nilai referensi yang tepercaya. Bila penyerang bisa mengubah file dan hash referensinya, hash biasa tidak memberikan autentikasi berkas. SHA-256 juga tidak menjamin secara matematis setiap dua input pasti menghasilkan hash berbeda; sifat yang dimaksud adalah ketahanan praktis terhadap collision.

### 2.6 BAB V — Penutup (PDF 67–68)

Peneliti menyimpulkan AES-256 dan SHA-256 dapat diintegrasikan pada aplikasi pengamanan file, file dapat dienkripsi dan dipulihkan, dan pemeriksaan hash membuktikan kesamaan isi untuk sampel yang dilaporkan. Pengujian waktu menunjukkan variasi berdasarkan pekerjaan yang dilakukan.

Arah pengembangan lebih lanjut mencakup penggunaan sistem secara online/cloud, multiuser, perluasan variasi file dan ukuran, mekanisme tanda tangan digital, serta pengujian algoritma lain.

### 2.7 Catatan kritis S1

**Kelebihan:**
- Objek file utuh dekat dengan NetBackup.
- Penyajian proses awal hingga file pemulihan mudah dipahami.
- Tabel waktu dan hasil validasi memberikan bukti konkret.
- Pemisahan kerahasiaan dari pemeriksaan kesamaan isi cukup jelas untuk pembaca awam.

**Keterbatasan:**
- Mode AES, IV/nonce, format ciphertext, dan pengelolaan kunci berdasarkan kata sandi tidak dijelaskan rinci dalam laporan yang diberikan.
- Hash biasa bukan tag autentikasi berkunci.
- Pengujian gagal yang ditampilkan belum setara dengan pengujian manipulasi sistematis atas ciphertext, nonce, tag, dan AAD.
- Data performa terbatas dan tidak memperlihatkan statistik pengukuran berulang.
- Belum melibatkan storage eksternal, akses jaringan, otomatisasi atau integrasi aplikasi backup.

**Relevansi untuk NetBackup:** tinggi untuk cara menyajikan sampel file, bukti enkripsi/dekripsi, tampilan sebelum/sesudah, dan durasi fungsi. Sedang untuk keamanan kriptografi karena berbeda mode dan mekanisme integritas. Tidak perlu mengadopsi SHA-256 sebagai komponen pengamanan tambahan hanya karena penelitian ini menggunakannya.

---
## 3. Skripsi S2 — Evaluasi ASCON-128 dan AES-128 GCM pada ESP32

### 3.1 Identitas dan gambaran penelitian

- Penulis: Maulana Muslih.
- Tahun: 2025.
- Program studi: Teknik Elektro, Fakultas Teknik, Universitas Muhammadiyah Yogyakarta.
- Objek: data pemantauan kesehatan yang diperoleh dari perangkat IoT.
- Metode: perbandingan algoritma ASCON-128 dan AES-128-GCM dengan kondisi tanpa enkripsi sebagai acuan.
- Lingkungan: ESP32 untuk node dan gateway, BLE, Wi-Fi, MQTT, backend Node-RED, Mosquitto dan InfluxDB.
- Tujuan: membangun sistem pemantauan kesehatan dan mengevaluasi tambahan beban pengamanan pada perangkat dengan sumber daya terbatas.
- Indikator: waktu enkripsi dan dekripsi, sisa heap dan stack, latensi ujung ke ujung, serta estimasi daya berdasarkan lama penggunaan baterai.

S2 merupakan contoh penting karena menggunakan **AES-128-GCM** secara eksplisit dan memisahkan pengujian keamanan dari pengujian biaya komputasi. Perbedaan konteksnya adalah data sensor berukuran relatif kecil yang dikirim berkala pada perangkat tertanam, bukan file konfigurasi yang disimpan sebagai objek storage.

### 3.2 BAB I — Pendahuluan (PDF 17–20)

#### Latar belakang

Peneliti memperkenalkan perkembangan Internet of Things dan kebutuhan kriptografi yang dapat dijalankan pada perangkat dengan sumber daya terbatas. Dalam Internet of Medical Things, data kesehatan yang dipertukarkan dapat mengandung informasi pribadi. Keamanan data perlu diperhatikan tanpa membuat perangkat terlalu lambat, boros memori atau boros energi.

Peneliti menghubungkan:

1. Pemantauan kesehatan melalui sensor.
2. Pengiriman data antarperangkat dan server.
3. Risiko pesan dibaca pihak lain.
4. Kebutuhan perlindungan payload.
5. Keterbatasan komputasi ESP32.
6. Alasan membandingkan ASCON-128 dan AES-128-GCM.

Fokusnya bukan menentukan satu algoritma yang terbaik untuk seluruh aplikasi, melainkan mengukur performa keduanya dalam sistem uji tertentu.

#### Rumusan masalah, tujuan dan ruang lingkup

Pertanyaan utama berhubungan dengan performa dua algoritma pada sistem pemantauan kesehatan. Tujuan terdiri atas membangun sistem dan mengevaluasi performa pengamanan yang dijalankan.

Sistem memakai node dan gateway ESP32 dengan komunikasi BLE yang dilindungi passkey pada skenario terkait, dilanjutkan Wi-Fi dan MQTT menuju backend. Parameter dibatasi pada indikator yang dapat diukur. Peneliti juga menyadari keterbatasan sensor, termasuk nilai detak jantung yang tidak selalu akurat; penelitian tidak bermaksud menjadikan prototipe sebagai alat diagnosis kesehatan.

**Pelajaran:** setiap indikator memiliki hubungan dengan masalah yang dipilih. Untuk NetBackup, performa waktu dan overhead ukuran file lebih relevan daripada konsumsi baterai atau sisa stack ESP32. Tidak wajib menyalin semua indikator dari contoh.

### 3.3 BAB II — Tinjauan pustaka dan dasar teori (PDF 21–47)

#### Tinjauan penelitian terdahulu

Tabel 2.1 lebih kaya dibandingkan tabel S1. Peneliti membandingkan karya terdahulu menggunakan identitas penelitian, perangkat keras, sensor, data yang diamankan, algoritma, parameter evaluasi, serta hasil. Tinjauan pustaka menghubungkan penelitian kriptografi ringan dengan implementasi IoT dan biaya komputasi.

Pola ini membuat pembaca bisa melihat celah penelitian: bukan sekadar dua algoritma dapat mengenkripsi data, tetapi bagaimana keduanya bekerja dalam sistem IoT dengan parameter yang sama.

#### Kelompok teori dan fungsi

| Kelompok | Pokok bahasan | Tujuan pembahasan |
|---|---|---|
| IoT/IoMT | Hubungan perangkat sensor, komunikasi dan backend | Menjelaskan objek penelitian |
| ASCON-128 | Struktur state, permutation, fase AEAD | Dasar algoritma pembanding |
| AEAD | Kerahasiaan dan autentikasi dalam satu proses | Dasar keamanan kedua algoritma |
| AES-GCM | AES sebagai block cipher, CTR, GHASH dan tag | Dasar metode utama dan pembanding |
| ESP32 dan sensor | Karakteristik alat, pengambilan data kesehatan dan lokasi | Menjelaskan platform |
| BLE, Wi-Fi dan MQTT | Komunikasi node, gateway dan backend | Menjelaskan pengiriman data |
| FreeRTOS, queue dan NTP | Penjadwalan tugas, antrean data dan waktu | Menjelaskan arsitektur eksperimen |
| Backend dan alat bantu | Node-RED, penyimpanan data, alat observasi | Menjelaskan penerimaan dan pengukuran |

#### ASCON-128

Peneliti menjelaskan ASCON sebagai algoritma authenticated encryption dengan struktur duplex/sponge. Tahapannya meliputi:

- Inisialisasi state menggunakan parameter awal, kunci dan nonce.
- Penyerapan associated data ke state (jika terdapat AAD).
- Pemrosesan plaintext menjadi ciphertext melalui state dan operasi permutasi.
- Finalisasi untuk memperoleh tag.

Pembahasan menunjukkan perbedaan ASCON-128 dan ASCON-128a pada rate dan jumlah round permutasi (blok/rate 64 versus 128 bit, serta permutasi antara data dengan 6 atau 8 round; permutasi awal/final 12 round). Ini merupakan teori dari varian yang dibahas oleh penelitian, bukan alasan untuk mengganti metode NetBackup.

#### AEAD dan AES-128-GCM

Gambar 2.4 memberi gambaran antarmuka authenticated encryption with associated data:

- Masukan enkripsi: kunci, nonce, plaintext dan associated data.
- Luaran: ciphertext dan tag autentikasi.
- Masukan dekripsi: kunci, nonce, ciphertext, tag dan associated data yang sesuai.
- Luaran: plaintext jika autentikasi berhasil, atau status gagal jika tidak berhasil.

Bagian AES-GCM (termasuk Gambar 2.5) menjelaskan bahwa CTR menangani kerahasiaan, sementara GHASH menjadi bagian perhitungan autentikasi. AES-128 menggunakan 10 round, dengan blok AES tetap 128 bit.

Salah satu hubungan penting yang dibahas adalah subkunci autentikasi:

$$
H = AES_K(0^{128})
$$

Hasil AES atas blok nol menggunakan kunci K dipakai sebagai hash subkey internal GHASH. Nilai H bukan kunci aplikasi kedua yang perlu dimasukkan pengguna.

Nonce atau IV 96 bit digunakan untuk memperoleh blok awal counter sesuai GCM. Counter berubah untuk setiap blok data; aliran kunci dari AES dikombinasikan dengan plaintext menggunakan XOR. GHASH memproses AAD dan ciphertext sesuai struktur GCM. Tag diperiksa saat dekripsi.

Catatan: nonce harus unik untuk penggunaan kunci yang sama. Keunikan nonce penting bagi keamanan GCM, tetapi tidak sendirinya membuat protokol menolak pemutaran ulang paket yang sebelumnya valid. Pencegahan replay memerlukan pemeriksaan tambahan bila ancaman tersebut termasuk ruang lingkup.

S2 menyajikan matematika dan diagram yang menjelaskan hubungan komponen. Tidak ada keharusan menyalin seluruh perhitungan round ASCON ke penelitian yang hanya menggunakan AES-GCM.

### 3.4 BAB III — Metode penelitian (PDF 48–77)

#### Perangkat dan lingkungan

- Node: ESP32, sensor MAX30102 dan MLX90614.
- Gateway: ESP32, sensor MPU6050 dan modul NEO-6M; jalur pemrosesan data kesehatan diteruskan ke fungsi enkripsi.
- Infrastruktur: laptop, mini PC/backend, access point.
- Arduino IDE 2.3.6, Docker Desktop, Mosquitto, Node-RED, InfluxDB.
- Wireshark dan CoolTerm untuk observasi data dan pengambilan log.
- Pustaka Crypto.h/CryptoLW pada perangkat, dan pustaka JavaScript terkait AES serta ASCON di backend.

Data sensor, perangkat jaringan dan waktu pengukuran mempunyai fungsi masing-masing. Dalam implementasi yang dilaporkan, informasi sensor tambahan GPS/MPU pada gateway tetap diproses lokal, tidak semuanya menjadi payload kesehatan yang dikirim dan dienkripsi.

#### Arsitektur sistem

Alur penelitian dapat direkonstruksi dari rancangan:

```text
Sensor pada node ESP32
        |
        | Data kesehatan melalui BLE
        v
Gateway ESP32
        |
        | Membentuk payload
        | Skenario tanpa enkripsi / ASCON-128 / AES-128-GCM
        v
Wi-Fi + MQTT
        |
        v
Broker Mosquitto
        |
        v
Node-RED (pemrosesan dan dekripsi pada skenario terenkripsi)
        |
        +--> Dashboard
        +--> InfluxDB
```

Node memperoleh data, membentuk payload JSON, dan meneruskan data ke gateway. Gateway memproses data dari antrean, mengenkripsi payload jika skenario mengharuskannya, lalu menerbitkan pesan MQTT. Backend menerima pesan, memilih fungsi dekripsi sesuai skenario, dan hanya memproses data yang diterima dengan benar. Data yang berhasil didekripsi dapat ditampilkan serta disimpan sebagai data yang dapat dibaca pada backend.

#### Pengelolaan tugas dan waktu

Peneliti menggunakan dua core dengan tugas-tugas yang dipisah, antara lain pembacaan GPS/MPU secara berkala dan pemrosesan BLE, enkripsi, serta MQTT. Antrean untuk data sebelum dan sesudah enkripsi membantu memisahkan tahap akuisisi dari pengiriman.

Timestamp dari sistem waktu tersinkronisasi digunakan untuk menghitung latensi dari node menuju backend. Interval sampling dirancang berkala, tetapi waktu aktual dipengaruhi pekerjaan pembacaan sensor dan komunikasi.

Poin utama: waktu enkripsi, waktu pengiriman dan latensi keseluruhan adalah metrik yang berbeda. Latensi keseluruhan tidak dapat diartikan sebagai durasi algoritma saja.

#### Skenario uji yang direncanakan

- Sistem tanpa enkripsi sebagai baseline.
- Sistem dengan ASCON-128.
- Sistem dengan AES-128-GCM.
- Uji fungsi masing-masing komponen.
- Observasi lalu lintas dengan skenario pengamatan pesan.
- Pengukuran durasi enkripsi dan dekripsi.
- Pengukuran free heap dan free stack.
- Pengukuran latensi end-to-end.
- Pengujian lama operasional perangkat menggunakan baterai.

Peneliti memperlihatkan konfigurasi perangkat dan software secara sangat rinci, termasuk tangkapan layar konfigurasi. Gaya ini mengikuti susunan penelitian S2. Untuk panduan TA NetBackup yang membatasi BAB III pada rancangan, langkah konfigurasi aktual, kode yang berjalan, dan bukti output sebaiknya ditempatkan di BAB IV.

### 3.5 BAB IV — Hasil dan pembahasan (PDF 78–103)

#### Pengujian fungsional

Fungsionalitas dibuktikan dari keberhasilan node membaca sensor, gateway memperoleh data, komunikasi bekerja, pesan diterima backend, lalu dashboard menampilkan data hasil pemrosesan. Peneliti menguji kondisi tanpa enkripsi terlebih dahulu sehingga sistem dapat berfungsi sebagai baseline.

Pengujian juga melihat pengaruh pengamanan BLE melalui passkey. Pengukuran tidak menyatakan sensor sebagai alat medis terkalibrasi.

#### Observasi kerahasiaan payload

Dengan Wireshark dan skenario pengamatan pesan MQTT, peneliti memperlihatkan perbedaan data tanpa enkripsi versus data yang sudah dienkripsi:

- Dalam kondisi tanpa enkripsi, nilai kesehatan dapat terlihat dalam payload.
- Dalam kondisi terenkripsi, bagian data yang dilindungi berbentuk ciphertext dan bukan lagi data kesehatan langsung.
- Beberapa metadata, termasuk indikator waktu dan memori yang dipakai untuk eksperimen, masih dapat terlihat. Enkripsi payload tidak menyembunyikan seluruh metadata komunikasi.

Peneliti menyebut skenario ini MITM. Dari bukti yang disajikan, observasi paket/payload terutama memperlihatkan perlindungan terhadap pembacaan langsung dalam lingkungan uji; ini bukan pembuktian seluruh jenis serangan aktif atau penolakan setiap perubahan data.

#### Cara pengukuran

Pengukuran tiap skenario dilakukan dalam interval 10 menit untuk parameter waktu dan sumber daya yang dilaporkan.

- Pada gateway, durasi enkripsi diukur dengan timer mikrosekon di sekitar proses enkripsi dan perhitungan tag.
- Pada backend, durasi dekripsi menggunakan pengukuran berbasis `performance.now()` yang dikonversikan dari milidetik menjadi mikrodetik; operasi persiapan data juga dapat termasuk pada batas ukur.
- Heap dan stack dievaluasi sebagai memori tersisa.
- Latensi mencakup alur pengambilan, komunikasi, pemrosesan dan penerimaan, tidak hanya fungsi kriptografi.
- Baterai diuji hingga batas akhir operasional yang digunakan oleh peneliti.

Karena enkripsi berlangsung pada ESP32 sedangkan dekripsi pada backend dengan platform dan pustaka berbeda, durasi enkripsi dan dekripsi tidak dapat digunakan untuk menyatakan sifat intrinsik kedua arah algoritma pada hardware yang sama.

#### Hasil performa

Ringkasan Tabel 4.3–4.9 dan bagian penutup:

| Indikator (rata-rata kecuali lama baterai) | Tanpa enkripsi | ASCON-128 | AES-128-GCM |
|---|---:|---:|---:|
| Waktu enkripsi (µs) | — | 49,39 | 116,18 |
| Waktu dekripsi (µs) | — | 715,43 | 1.167,38 |
| Free heap gateway (byte) | 107.436,07 | 99.203,77 | 98.199,45 |
| Free stack tugas terkait (byte) | — | 1.268,28 | 1.252 |
| Latensi end-to-end (ms) | 1.483,44 | 1.845,98 | 2.023,68 |
| Lama baterai gateway | 10 jam 53 menit | 10 jam 51 menit | 10 jam 47 menit |
| Estimasi daya gateway (W) | 1,27 | 1,27 | 1,28 |

Free stack yang besar menunjukkan lebih banyak sisa ruang pada stack yang dialokasikan. Dari alokasi stack 4.096 byte, penggunaan yang diperoleh dengan pengurangan nilai rata-rata tersebut sekitar 2.827,72 byte untuk ASCON dan 2.844 byte untuk AES-GCM. Nilai ini jangan diartikan sebagai ukuran stack semua proses atau total RAM.

Pada sistem uji, AES-GCM memerlukan waktu enkripsi sekitar 2,35 kali ASCON dan waktu dekripsi sekitar 1,63 kali ASCON. Rasio tidak dapat digeneralisasikan untuk server atau platform berbeda.

**Perhitungan tambahan dari tabel, bukan hasil baru eksperimen:**

- Tambahan latensi ASCON dibanding tanpa enkripsi = sekitar 362,54 ms atau 24,44%.
- Tambahan latensi AES-GCM dibanding tanpa enkripsi = sekitar 540,24 ms atau 36,42%.

Perubahan ini mencakup overhead keseluruhan sistem. Selisih tidak seluruhnya dapat diatribusikan kepada operasi AES-GCM karena jaringan, antrean dan pekerjaan lain juga memengaruhi hasil.

#### Pengukuran baterai

Untuk uji baterai gateway, naskah juga membedakan passkey: kondisi baseline disebut tanpa enkripsi dan tanpa passkey, sedangkan dua skenario enkripsi memakai passkey. Karena terdapat lebih dari satu perubahan kondisi, selisih lama baterai tidak dapat diatribusikan hanya kepada AES-GCM. Node tanpa passkey dilaporkan bertahan 9 jam 54 menit, dengan passkey 9 jam 47 menit. Estimasi daya masing-masing sekitar 1,40 W dan 1,42 W.

Pendekatan estimasi yang dipakai peneliti menghitung tegangan rata-rata dari awal dan akhir, energi berbasis kapasitas nominal baterai, kemudian membagi energi dengan waktu:

$$
V_{avg} = \frac{V_{awal}+V_{akhir}}{2}
$$

$$
E \approx V_{avg} \times C_{Ah}
$$

$$
P \approx \frac{E}{t}
$$

Dengan tegangan yang dilaporkan 6,5 V dan 4,6 V, rata-rata sekitar 5,55 V serta kapasitas nominal 2,5 Ah, energi diperkirakan sekitar 13,87 Wh. Nilai daya tersebut merupakan pendekatan, bukan hasil pengukuran daya sesaat menggunakan alat ukur yang merekam kurva konsumsi.

### 3.6 BAB V — Penutup (PDF 104–106)

Peneliti menyatakan sistem IoT dapat dibangun dan diuji menggunakan kedua algoritma. Pada lingkungan ESP32 yang digunakan, ASCON-128 lebih ringan terhadap indikator waktu dan sebagian sumber daya yang dilaporkan. AES-GCM tetap berfungsi, dengan tambahan overhead.

Saran meliputi perbaikan akurasi sensor, penghematan energi dengan mekanisme deep sleep, penambahan TLS/DTLS dan pengujian lebih banyak node. Lampiran dalam berkas PDF hlm. 112–189 menyediakan materi firmware/configurasi dari beberapa skenario. Lampiran ini berguna untuk melihat bentuk dokumentasi kode, bukan untuk menyalin kode ke NetBackup.

### 3.7 Catatan kritis S2

**Kelebihan:**
- Memperlihatkan penggunaan AES-128-GCM dalam sistem yang nyata.
- Menjelaskan AEAD dan fungsi tag, tidak hanya AES sebagai algoritma blok.
- Memiliki kondisi pembanding tanpa enkripsi.
- Mendefinisikan parameter, lingkungan perangkat dan cara observasi.
- Mengaitkan tambahan keamanan dengan beban komputasi dan sumber daya.

**Keterbatasan:**
- Objeknya paket sensor dan hardware ESP32, bukan file storage.
- Algoritma dijalankan menggunakan pustaka yang berbeda dan pada arsitektur tertentu.
- Durasi enkripsi/dekripsi tidak berasal dari lingkungan hardware yang sama.
- Interval 10 menit dan rata-rata hasil belum cukup untuk menyatakan perbedaan universal atau signifikansi statistik.
- Observasi ciphertext terutama menjadi bukti kerahasiaan pada skenario yang dilihat, bukan rangkaian uji manipulasi selengkap S3.
- Metadata yang tidak terenkripsi dan plaintext pada backend tetap berada di luar perlindungan ciphertext saat transit.

**Relevansi untuk NetBackup:** sangat tinggi sebagai acuan AES-128-GCM dan prinsip pengukuran sebelum/sesudah enkripsi. Gunakan untuk menentukan cara mendefinisikan waktu dan overhead, bukan untuk mengambil nilai mikrosekon ESP32 sebagai target server.

---

## 4. Skripsi S3 — Implementasi end-to-end payload encryption dengan AES-GCM

### 4.1 Identitas dan gambaran penelitian

- Penulis: Kayla Nisrina Azzahra Rifananda.
- Tahun: 2026.
- Program studi: S1 Teknik Komputer, Fakultas Teknologi dan Informatika, Universitas Dinamika.
- Objek: pesan/payload pada sistem IoT berbasis MQTT.
- Metode: AES-GCM menggunakan kunci 128 bit, dengan counter sebagai AAD dan bagian pemeriksaan anti-replay.
- Produk: sistem demonstrasi komunikasi antara perangkat publisher dan subscriber.
- Fokus: kerahasiaan isi pesan, autentikasi ciphertext dan metadata, serta penolakan pesan duplikat atau yang telah diubah.

S3 merupakan sumber paling langsung untuk mempelajari **pengujian keamanan mekanisme AES-GCM**, terutama saat data terenkripsi sengaja dimodifikasi. Perbedaannya: ancaman utama S3 terdapat pada pertukaran pesan melalui broker, sementara penelitian NetBackup berfokus pada perlindungan file yang disimpan di S3-compatible storage.

### 4.2 BAB I — Pendahuluan (PDF 13–15)

#### Latar belakang

Penelitian diawali dari semakin banyaknya perangkat IoT yang mengirim data melalui jaringan. MQTT digunakan sebagai protokol pesan, tetapi payload aplikasi tidak otomatis mendapat enkripsi ujung-ke-ujung ketika menggunakan MQTT biasa.

Pada desain yang melibatkan broker perantara, peneliti ingin data hanya dapat dibaca oleh pengirim dan penerima yang memiliki kunci. Ancaman yang diangkat meliputi pengamatan data, perubahan pesan dan pengiriman ulang pesan sebelumnya yang masih valid.

AES-GCM dipilih karena menggabungkan enkripsi dan autentikasi. Mekanisme counter ditambahkan agar penerima dapat membedakan pesan baru dari pesan lama.

#### Rumusan masalah dan tujuan

Dua kelompok masalah berpusat pada:
1. Cara menerapkan AES-GCM pada payload agar pengiriman memiliki perlindungan ujung-ke-ujung.
2. Cara mencegah replay melalui pemeriksaan urutan pesan.

Tujuan penelitian dihubungkan dengan keberhasilan proses tersebut, termasuk kemampuan sistem menolak data yang tidak sah.

#### Batasan

- Mekanisme replay menggunakan sequence number atau counter.
- Ukuran input dibatasi pada pesan pendek dengan panjang maksimum yang sesuai 256 bit (32 byte untuk data satu byte per karakter pada demonstrasi).
- Komunikasi melibatkan dua perangkat dengan kunci yang sama.
- Pengelolaan kunci berskala besar, perluasan data dan performa menjadi ruang yang masih dapat dikembangkan.

**Pelajaran:** AES-GCM menjaga autentikasi data; anti-replay diterapkan sebagai logika tersendiri. NetBackup tidak otomatis memerlukan counter urutan pesan seperti S3, sebab pengambilan kembali versi backup terdahulu dapat merupakan kegiatan yang sah.

### 4.3 BAB II — Landasan teori (PDF 16–35)

| Subbab | Pokok pembahasan |
|---|---|
| 2.1 Internet of Things | Perangkat yang saling terhubung dan proses pertukaran data |
| 2.2 ESP32 | Perangkat pengendali dan konektivitas |
| 2.3 MQTT | Publisher, broker, subscriber dan alur pesan |
| 2.4 AES | Struktur blok, AES-128, transformasi round, key expansion |
| 2.5 AES-GCM | CTR, GHASH, nonce, AAD, ciphertext, tag dan dekripsi |
| 2.6 Replay attack dan pencegahannya | Pemutaran ulang paket serta pemeriksaan sequence number |

#### Pembahasan AES

Dibandingkan S1, S3 memberikan penjelasan lebih terperinci tentang struktur algoritma. Plaintext sepanjang 16 byte untuk satu blok AES dipetakan ke state 4 × 4 byte secara kolom. Transformasi dijelaskan sebagai:

- **SubBytes:** substitusi byte menggunakan S-box. Contoh dalam sumber: 0x48 menjadi 0x52.
- **ShiftRows:** pergeseran baris state sesuai posisi baris.
- **MixColumns:** transformasi kolom dalam medan hingga GF(2⁸).
- **AddRoundKey:** XOR state dengan round key. Contoh operasi: 0x52 XOR 0x2B = 0x79.
- **Key expansion:** membentuk round key yang diperlukan dari kunci awal; AES-128 memakai 10 round dan 11 round key termasuk round key awal.

Round terakhir AES tidak memiliki MixColumns. Sumber memperlihatkan potongan contoh perhitungan untuk menjelaskan konsep, bukan membuktikan keamanan algoritma dengan menghitung semua round dari setiap data penelitian.

#### Pembahasan AES-GCM

AES-GCM memadukan penggunaan AES sebagai pembangkit keystream pada Counter Mode dan GHASH untuk autentikasi.

Hubungan enkripsi pada blok ke-i:

$$
C_i=P_i\oplus AES_K(Ctr_i)
$$

Hubungan pemulihan data:

$$
P_i=C_i\oplus AES_K(Ctr_i)
$$

K adalah kunci; P adalah plaintext; C adalah ciphertext; Ctr adalah blok counter; XOR adalah operasi eksklusif. Untuk blok terakhir yang tidak lengkap, keystream dipakai sesuai panjang data.

Contoh XOR sederhana pada sumber memperlihatkan plaintext 0x41 dan keystream 0xB7 menghasilkan ciphertext 0xF6. Mengulangi XOR dengan keystream yang sama mengembalikan 0x41.

GHASH memproses data untuk menghasilkan nilai autentikasi internal. Notasi teorinya dapat disajikan sebagai:

$$
H=AES_K(0^{128})
$$

$$
X_0=0,\quad X_i=(X_{i-1}\oplus Y_i)\cdot H
$$

Perkalian dilakukan dalam GF(2¹²⁸). Blok Y mencakup AAD, ciphertext dan informasi panjang sesuai definisi GCM, bukan hanya plaintext biasa. Tag menggabungkan hasil tersebut dengan keluaran AES pada blok awal J0; notasi sederhana untuk tag t-bit adalah:

$$
T=MSB_t(AES_K(J_0)\oplus GHASH_H(A,C))
$$

GHASH sendiri bukan SHA-256, bukan algoritma hash file terpisah, dan bukan tag lengkap tanpa langkah GCM yang lain. Untuk dekripsi, autentikasi harus berhasil sebelum plaintext dilepas untuk digunakan aplikasi. Hubungan tersebut dijelaskan pada Gambar 2.9 (PDF hlm. 32).

#### Replay attack

Pesan valid dapat dikirim ulang tanpa harus mengetahui kunci. Karena tag pesan lama mungkin masih sah, sistem menambahkan aturan counter. Counter baru harus lebih besar daripada counter valid terakhir, sedangkan nilai yang sama atau lebih kecil ditolak. Counter termasuk dalam AAD sehingga perubahan counter juga tidak dapat dianggap valid hanya karena angka lebih besar.

Terdapat kekeliruan penulisan pertidaksamaan/hasil pada uraian contoh di BAB II (PDF hlm. 34, nomor tercetak 22). Namun, contoh numerik serta logika BAB III dan BAB IV memperlihatkan maksud yang konsisten: urutan lebih tinggi dapat dilanjutkan ke validasi autentikasi; urutan lama atau duplikat ditolak.

### 4.4 BAB III — Metodologi penelitian (PDF 36–47)

#### Tahapan penelitian

Gambar 3.1 (PDF hlm. 36) mencakup enam tahap: studi literatur, analisis kebutuhan, perancangan, implementasi, pengujian dan analisis hasil. Diagram ini memberi peta pekerjaan sebelum penjelasan teknis.

#### Rancangan sistem dan perangkat

Sistem menggunakan dua ESP32-S3, Arduino IDE, pustaka WiFi, PubSubClient, Crypto/AES/GCM, dan ArduinoJson. Publisher menerima masukan dari Serial Monitor, melakukan enkripsi, membentuk JSON, kemudian menerbitkan ke broker MQTT. Subscriber membaca pesan, melakukan pemeriksaan dan menampilkan hasil jika valid. MQTT memakai konfigurasi port 1883 pada prototipe; TLS tidak digunakan pada jalur uji tersebut.

Gambar 3.2 (PDF hlm. 39) memperlihatkan hubungan publisher, broker dan subscriber. Diagram publisher dan subscriber masing-masing muncul sebagai Gambar 3.3 (PDF hlm. 40) dan Gambar 3.4 (PDF hlm. 45).

#### Komponen pengamanan yang dirancang

| Komponen | Implementasi yang dijelaskan |
|---|---|
| Kunci | Kunci simetris 16 byte, sama pada kedua perangkat, didefinisikan dalam kode prototipe |
| Plaintext | Pesan pendek yang dimasukkan pengguna |
| Nonce | 12 byte atau 96 bit; dibentuk oleh mekanisme acak yang dijelaskan peneliti |
| Counter | Bilangan 32 bit, bermula dari 1 pada publisher |
| AAD | Representasi counter, 4 byte |
| Ciphertext | Data pesan terenkripsi |
| Tag | 16 byte atau 128 bit |
| Counter terakhir | State pemeriksaan pada subscriber, bermula dari 0 |
| Format JSON | Counter, nonce, ciphertext dan tag |
| Encoding | Representasi hex untuk nonce, ciphertext dan tag |

Pada prototipe, mekanisme acak menggunakan generator yang disemai dengan sumber seperti `esp_random`. Naskah tersebut tidak cukup untuk menyimpulkan jaminan keunikan nonce selama seluruh masa penggunaan kunci atau setelah restart. Kunci yang ditempatkan langsung pada kode pun merupakan keterbatasan prototipe, bukan rekomendasi pengelolaan rahasia untuk aplikasi produksi.

#### Rancangan publisher

1. Menerima pesan dari Serial Monitor.
2. Membentuk nonce.
3. Menginisialisasi mekanisme AES-GCM menggunakan kunci dan nonce.
4. Menjadikan counter sebagai AAD.
5. Mengenkripsi plaintext dan memperoleh tag.
6. Mengubah komponen biner menjadi representasi hex untuk JSON.
7. Menerbitkan JSON ke broker MQTT.
8. Menaikkan counter setelah publikasi berhasil.

#### Rancangan subscriber

1. Menerima JSON.
2. Memeriksa kelengkapan, panjang dan format komponen.
3. Menolak counter yang tidak lebih besar dari nilai terakhir yang diterima secara valid.
4. Mengubah representasi hex menjadi data biner sesuai format.
5. Menggunakan kunci, nonce dan AAD yang sesuai untuk autentikasi/dekripsi.
6. Menolak hasil yang tag-nya tidak valid.
7. Memperbarui counter terakhir dan menggunakan plaintext hanya setelah autentikasi berhasil.

Secara internal beberapa pustaka dapat melakukan operasi dekripsi sebelum penyelesaian pemeriksaan tag. Yang wajib adalah tidak menerbitkan/menggunakan plaintext yang belum terautentikasi, dan tidak memperbarui state penerimaan saat tag gagal.

Counter pada prototipe dijaga sebagai state perangkat saat sesi berjalan. Tanpa penyimpanan state lintas restart, perlindungan replay tidak dapat dianggap terjamin setelah perangkat kembali ke nilai awal.

### 4.5 BAB IV — Hasil dan pembahasan (PDF 48–61)

#### Pengujian komunikasi normal

Pengujian menggunakan 30 pesan normal. Tabel 4.1 (PDF hlm. 50), 4.2 (PDF hlm. 51–52) dan 4.3 (PDF hlm. 52–53) memperlihatkan pemeriksaan counter, kecocokan tag dan hasil pemulihan pesan pada rangkaian normal. Seluruh 30 pesan dalam rangkaian tersebut dilaporkan diterima dan dipulihkan sesuai input.

Ketiga tabel menjelaskan aspek berbeda dari rangkaian pengujian normal, sehingga tidak boleh dijumlahkan menjadi 90 pengiriman normal independen.

Uraian bagian 4.1.1 menyebut plaintext dalam konteks payload/log yang ditampilkan, tetapi rancangan JSON dan diagram menunjukkan kolom yang dikirim adalah counter, nonce, ciphertext dan tag. Bedakan plaintext yang terlihat di log pengirim untuk pembuktian dengan plaintext yang benar-benar dikirim melalui broker.

#### Pengujian manipulasi counter

Pada 30 pesan dalam skenario ini, setiap pesan ketiga dimodifikasi. Sepuluh pesan memperoleh nilai counter yang tidak lebih baru dibanding pesan valid sebelumnya (contoh counter 3 diubah menjadi 2). Hasil dalam Tabel 4.4 (PDF hlm. 55–56):

- 20 pesan yang tidak diubah diterima.
- 10 pesan yang diubah ditolak.

Uji ini mendukung fungsi pemeriksaan urutan/counter. Karena perubahan counter ditolak pada tahap pemeriksaan replay, hasil ini tidak sendirinya membuktikan bahwa perubahan AAD dengan nilai counter yang melewati pemeriksaan urutan selalu teruji.

#### Pengujian manipulasi tag

Setiap pesan ketiga pada 30 pesan uji mengalami perubahan komponen tag (contoh modifikasi byte awal). Tabel 4.5 (PDF hlm. 56–58) memperlihatkan:

- 20 pesan normal diterima.
- 10 pesan dengan tag berubah ditolak.

Ini menunjukkan bahwa hasil dekripsi tidak boleh diserahkan kepada penerima apabila autentikasi gagal.

#### Pengujian manipulasi ciphertext

Dalam skenario terpisah, setiap pesan ketiga pada 30 pesan uji diubah pada bagian ciphertext. Tabel 4.6 (PDF hlm. 58–61) melaporkan:

- 20 pesan normal diterima.
- 10 ciphertext hasil manipulasi ditolak.

Ini merupakan bukti penting untuk NetBackup: integritas yang dilindungi oleh GCM dapat diuji dengan memodifikasi salinan ciphertext kemudian memeriksa bahwa pengambilan plaintext gagal secara aman.

#### Rekap hasil dari tabel

| Skenario | Total pesan | Normal diterima | Dimodifikasi dan ditolak | Tujuan |
|---|---:|---:|---:|---|
| Normal | 30 | 30 | 0 | Memastikan alur dasar berhasil |
| Counter diubah | 30 | 20 | 10 | Pemeriksaan urutan/replay |
| Tag diubah | 30 | 20 | 10 | Pemeriksaan autentikasi |
| Ciphertext diubah | 30 | 20 | 10 | Deteksi perubahan data terenkripsi |
| **Total turunan** | **120** | **90** | **30** | Rekap empat skenario |

Angka total merupakan perhitungan tambahan atas tabel-tabel sumber, bukan penambahan sampel baru. Seluruh 90 pesan normal yang dihitung dalam empat kelompok berhasil diterima, dan seluruh 30 pesan yang dimodifikasi sesuai skenario ditolak. Kesimpulan ini berlaku pada data uji tersebut, bukan jaminan empiris 100% terhadap semua manipulasi yang mungkin terjadi.

S3 tidak melaporkan pengukuran waktu, memori atau daya secara terperinci dan tidak memperlihatkan skenario salah kunci atau perubahan nonce sebagai kelompok pengujian terpisah.

### 4.6 BAB V — Penutup (PDF 62–63)

Peneliti menyimpulkan bahwa AES-GCM berhasil diterapkan sebagai perlindungan payload MQTT, validasi tag dapat menolak perubahan ciphertext/tag, serta pemeriksaan counter mendukung pencegahan replay dalam ruang lingkup uji.

Saran penelitian lanjutan meliputi variasi ukuran data, evaluasi waktu dan pemakaian sumber daya, serta perluasan jumlah perangkat.

**Kelengkapan:** berkas yang diberikan berakhir pada daftar pustaka (PDF hlm. 64, nomor tercetak 52). Daftar isi merujuk lampiran hingga halaman tercetak 147, tetapi halaman lampiran itu tidak ikut tersedia. Rangkuman tidak mengklaim sudah memeriksa listing kode lengkap atau isi lampiran yang tidak tersedia.

### 4.7 Catatan kritis S3

**Kelebihan:**
- Menggunakan AES-GCM dengan pembahasan teoritis yang paling terhubung dengan topik NetBackup.
- Membahas enkripsi dan dekripsi serta setiap komponen AEAD.
- Diagram pengirim dan penerima dipisahkan.
- Menyediakan pengujian positif dan negatif secara sistematis.
- Memberikan data uji yang cukup banyak dan rekap hasil yang mudah dibaca.

**Keterbatasan:**
- Penelitian menggunakan pesan pendek, bukan file biner/teks dengan berbagai ukuran.
- Kunci statis dalam kode prototipe tidak menggambarkan sistem manajemen kunci produksi.
- Jaminan keunikan nonce dan persistensi anti-replay setelah restart tidak ditunjukkan.
- Tidak ada evaluasi biaya waktu dan penyimpanan yang dapat diterapkan ke NetBackup.
- Ancaman data-at-rest pada cloud object storage belum diuji.
- Lampiran kode lengkap tidak tersedia pada PDF yang diberikan.

**Relevansi untuk NetBackup:** sangat tinggi. S3 merupakan acuan utama untuk cara menjelaskan AES-GCM dan pengujian penolakan ciphertext/tag yang diubah. Konsep counter anti-replay dari S3 jangan otomatis dijadikan kebutuhan NetBackup jika sasaran penelitian hanya kerahasiaan dan autentikasi file backup.

---
## 5. Skripsi S4 — Implementasi AES pada sistem repository berbasis online

### 5.1 Identitas dan gambaran penelitian

- Penulis: Subhan Abdul Hakim.
- Tahun: 2021.
- Program studi: Teknik Informatika, Fakultas Sains dan Teknologi, UIN Syarif Hidayatullah Jakarta.
- Studi kasus: PT BPRS Al Salaam Amal Salman.
- Objek: dokumen operasional yang sebelumnya disimpan dalam bentuk arsip fisik dan digital.
- Solusi: pembangunan repository berbasis web dengan enkripsi AES saat file masuk dan dekripsi saat diambil.
- Metode pengembangan: Rapid Application Development (RAD), observasi, wawancara, studi literatur, perancangan UML dan black-box testing/UAT.
- Teknologi: PHP, Apache, MySQL dan CodeIgniter.

S4 berhubungan paling dekat dengan alur kerja NetBackup sebagai aplikasi yang mengamankan file secara transparan sebelum disimpan. Meskipun demikian, mekanisme kriptografi yang dituliskan tidak identik dengan AES-128-GCM dan terdapat ketidaksesuaian antara pseudocode dan screenshot kode. Jangan menggunakannya sebagai acuan utama keamanan AES-GCM.

### 5.2 BAB I — Pendahuluan (PDF 22–31)

#### Latar belakang

Peneliti memulai dari perkembangan teknologi informasi dan kebutuhan organisasi beralih menuju pengelolaan informasi digital. Profil dan kegiatan organisasi diperkenalkan untuk menjelaskan mengapa bagian operasional membutuhkan penyimpanan dokumen.

Proses berjalan menggunakan dokumen asli dan salinan fisik atau digital. Berkas disimpan oleh staf, dan pencatatan berkaitan dengan pencarian data belum sepenuhnya terstruktur dalam repository.

Permasalahan yang dibahas meliputi keterlambatan mencari arsip, kemungkinan kehilangan atau kerusakan dokumen, serta risiko informasi dibaca orang yang tidak berhak.

Solusi yang diusulkan adalah menggabungkan fungsi pengarsipan digital dengan enkripsi AES pada saat dokumen masuk ke penyimpanan. Fungsi ini diharapkan meningkatkan keteraturan pencarian dan menjaga kerahasiaan isi file.

#### Rumusan masalah, tujuan dan manfaat

Pertanyaan utama berkaitan dengan implementasi AES dalam sistem repository online. Tujuan spesifik diarahkan pada dukungan terhadap pekerjaan bagian operasional dan penerapan perlindungan dokumen.

Peneliti memisahkan manfaat bagi peneliti, universitas dan instansi. Pembahasan ini menunjukkan hubungan antara nilai keilmuan dan manfaat operasional organisasi.

#### Batasan

- Studi kasus berfokus pada bagian operasional organisasi yang diteliti.
- Pengumpulan data dari wawancara, observasi dan studi pustaka.
- Pengembangan sistem menggunakan RAD dan diagram UML.
- Teknologi implementasi meliputi PHP 5.6.40, framework CodeIgniter 3.1, Apache serta MySQL (versi alat pada naskah merupakan kondisi tahun 2021, bukan rekomendasi teknologi modern).
- Perlindungan jaringan dan pengelolaan distribusi kunci tidak menjadi fokus utama.

**Pelajaran:** sebagaimana S4, NetBackup memiliki organisasi dan proses operasional yang benar-benar menjadi latar belakang. BAB I perlu menunjukkan kondisi awal backup perangkat jaringan dan masalah spesifik perlindungan file, bukan hanya mengenalkan AES.

### 5.3 BAB II — Tinjauan pustaka dan landasan teori (PDF 32–71)

#### Tinjauan pustaka

Peneliti merangkum studi mengenai evaluasi beberapa algoritma kriptografi, AES untuk penyandian file dokumen, dan AES dibandingkan dengan Blowfish. Studi ini memperkuat alasan memilih AES pada repository.

#### Landasan teori

| Kelompok | Isi | Kegunaan |
|---|---|---|
| Kriptografi | Definisi dan penggolongan sistem kunci, plaintext/ciphertext | Memperkenalkan prinsip perlindungan |
| AES | Struktur dan transformasi enkripsi/dekripsi | Menjelaskan algoritma |
| Repository dan kearsipan | Definisi penyimpanan, pengelolaan dan pencarian arsip | Menjelaskan objek masalah |
| PHP | Pemrograman server | Mendukung implementasi |
| HMVC, framework, CodeIgniter | Arsitektur pengembangan aplikasi web | Mendukung pemisahan komponen sistem |
| UML | Use case, activity, sequence dan class diagram beserta simbol | Mendukung rancangan sistem |
| RAD | Fase pengembangan dan kelebihan/kekurangan metode | Mendukung metode pembangunan |
| SLR | Pemilihan dan pembandingan penelitian terdahulu | Menunjukkan posisi usulan |

Pembahasan UML dan RAD sangat luas karena penelitian juga berorientasi pada pembangunan aplikasi repository. NetBackup adalah pengembangan fitur keamanan dari aplikasi yang telah tersedia, sehingga tidak harus menjelaskan seluruh framework web dan setiap jenis UML jika tidak berperan pada rumusan masalah.

#### Matriks studi pustaka

Tabel 2.3 (PDF hlm. 69–71) membandingkan karya terdahulu berdasarkan kelebihan dan kekurangan. Kajian yang dirujuk mencakup enkripsi pada sistem anggaran, lampiran surat elektronik, pengelolaan surat dan kajian algoritma kriptografi.

Tabel 2.4 (PDF hlm. 71) memakai pembandingan berdasarkan fitur atau variabel penelitian, termasuk usulan S4:

| Karya | Sistem repository | Menggunakan AES | Enkripsi saat input |
|---|---|---|---|
| Muhammad Akif (2019), sistem revisi anggaran dengan Blowfish | Ya | Tidak | Ya |
| Veronica Lusiana dan Budi Hartono (2014), keamanan lampiran surat elektronik | Ya | Ya | Tidak |
| Zulpriansyah dan Dafid (2014), sistem dokumen persuratan | Ya | Tidak | Tidak |
| Mohammed Nazeh Abdul Wahid dan rekan (2018), perbandingan algoritma | Tidak | Ya | Tidak |
| Subhan Abdul Hakim (2021), repository online | Ya | Ya | Ya |

Isi tanda Ya/Tidak mengikuti klasifikasi peneliti, bukan penilaian independen terhadap artikel asli. Tabel ini berguna sebagai contoh memperlihatkan posisi penelitian usulan secara eksplisit, tetapi klaim keunggulan keamanan tidak cukup didasarkan pada tanda centang. Untuk laporan baru, gunakan sumber primer yang memenuhi ketentuan usia referensi.

### 5.4 BAB III — Metodologi penelitian (PDF 72–76)

#### Metode pengumpulan data

1. Wawancara dengan pihak terkait di organisasi untuk mengetahui proses penyimpanan dan masalah yang dihadapi. BAB III menuliskan tanggal 6 April 2021, sementara transkrip wawancara pada lampiran menyebut 6 Agustus 2021. Terdapat ketidaksesuaian tanggal dalam sumber yang perlu dibedakan.
2. Observasi proses pengarsipan di organisasi, dilaporkan pada 6 Agustus 2021.
3. Studi literatur sejenis untuk mengetahui pilihan solusi dan penelitian pembanding.

#### Metode pengembangan RAD

Metode ini membagi proses menjadi:

- Perencanaan kebutuhan atau requirements planning: mengidentifikasi tujuan dan kebutuhan aplikasi.
- Workshop design: merancang proses, database, interface dan pengembangan kode dengan mempertimbangkan tanggapan pengguna.
- Implementasi: menerapkan AES saat unggah dan melakukan pengujian.

Gambar 3.2 (PDF hlm. 75) memperlihatkan kerangka berpikir yang menghubungkan pengumpulan data, identifikasi kebutuhan, perancangan, implementasi, beberapa tingkat pengujian, dan kesimpulan. Dalam penelitian S4, detail analisis/perancangan ditempatkan di BAB IV karena skripsi menggunakan enam BAB.

**Pelajaran:** tidak harus mengambil RAD sebagai metode penelitian NetBackup. Pilih tahapan yang benar-benar dilakukan, misalnya analisis sistem awal, perancangan pengamanan, penerapan, pengujian dan evaluasi.

### 5.5 BAB IV — Analisis dan perancangan sistem (PDF 77–137)

#### Analisis kondisi organisasi

Peneliti menjelaskan profil perusahaan, bagian yang menggunakan aplikasi, struktur dan proses kerja. Pemaparan ini mendukung identifikasi pihak yang terlibat dan kebutuhan penyimpanan arsip.

Alur awal secara ringkas:

```text
Staf menyiapkan dokumen
   -> menyerahkan dokumen untuk pengarsipan
   -> salinan disimpan
   -> dokumen asli dikembalikan sesuai proses
   -> pencarian arsip saat dibutuhkan
```

Dalam praktik yang dicatat, nama dan lokasi penyimpanan file terkadang tidak diingat dan pencarian dokumen kertas memerlukan waktu. Lampiran wawancara PDF hlm. 150–151 mendukung persoalan tersebut.

#### Sistem yang diusulkan

```text
Pengguna mengunggah file
   -> aplikasi memproses file
   -> enkripsi dilakukan pada saat file masuk
   -> file terenkripsi disimpan dan informasi dicatat

Pengguna meminta file
   -> aplikasi membaca file terenkripsi
   -> proses dekripsi
   -> file dapat diunduh kembali
```

Gambar proses berjalan/usulan dan rancangan proses enkripsi/dekripsi muncul pada sekitar PDF hlm. 87–90. Enkripsi menjadi bagian fungsi upload dan dekripsi menjadi bagian fungsi download. Pengguna tidak harus menjalankan aplikasi enkripsi terpisah.

#### Rancangan proses dan peran

Use case membedakan aktor Admin dan Staff. Fungsi antara lain:

- Login dan pengelolaan profil.
- Unggah dan unduh dokumen.
- Pengelolaan data staf.
- Pengelolaan kategori file dan kategori jabatan.
- Pencarian serta pengaksesan data repository menurut fungsi yang dirancang.

Hubungan upload dengan enkripsi serta download dengan dekripsi menjadi bagian dari rancangan proses. Activity diagram mendukung urutan kerja, sequence diagram memperlihatkan pesan antarobjek, dan class/database diagram digunakan untuk menjelaskan struktur aplikasi.

#### Rancangan basis data

Desain menyertakan data staf, kategori file, kategori jabatan dan data file. Tujuan pencatatan adalah mendukung pencarian, pengelompokan, dan pengelolaan akses melalui aplikasi. Rancangan basis data tersebut tidak sama dengan mekanisme AES.

Pelajaran bagi NetBackup: perubahan fitur keamanan tidak harus menghasilkan seluruh tabel baru. Data yang benar-benar diperlukan oleh proses backup/restore perlu dirancang dan dijelaskan perannya. Gunakan nama tabel, relasi dan kolom berdasarkan schema aplikasi yang sebenarnya, bukan salinan dari S4.

#### Rancangan layar

PDF hlm. 123–126 berisi rancangan tampilan login, data staf, kategori, pengelolaan unggah dokumen, serta profil. Rancangan ini menjadi pembanding dengan tampilan jadi pada BAB V.

Jika langkah enkripsi berlangsung otomatis, rancangan layar cukup memperlihatkan aktivitas yang dilakukan pengguna dan status yang diperlukan. S4 mendukung bahwa fungsi kriptografi dapat diintegrasikan di belakang layar.

#### Pseudocode dan implementasi AES

Pada subbab 4.4 (PDF hlm. 126–137), S4 memberi penjelasan yang lebih mendalam tentang algoritma dan contoh perhitungan, antara lain:

1. AES cipher block pada Tabel 4.20.
2. Key expansion pada Tabel 4.21.
3. Pseudocode enkripsi pada Tabel 4.22.
4. Pembagian plaintext ke blok 16 byte.
5. Pembuatan counter block dan nonce 8 byte yang dijelaskan sebagai gabungan waktu dan nilai acak.
6. Pembangkitan round key.
7. AddRoundKey awal.
8. SubBytes, ShiftRows, MixColumns, AddRoundKey dalam round terkait.
9. Round terakhir.
10. XOR keystream hasil AES atas counter dengan plaintext.
11. Penggabungan ciphertext dan encoding.
12. Pseudocode dekripsi pada Tabel 4.23, dengan pembentukan ulang counter dari data yang disimpan dan XOR untuk memulihkan file.

Pseudocode tersebut menggunakan parameter 256 bit, bentuk CTR, dan key expansion AES-256. Contoh internal menunjukkan 60 word round-key AES-256. Gambar 4.47–4.57 memperlihatkan tahap/tampilan perhitungan pada contoh enkripsi.

**Temuan verifikasi gambar kode (penting):**

- Gambar 4.44 pada PDF hlm. 127, nomor tercetak 106, memuat kode PHP dengan dua bagian. Sebuah nilai penanda file dienkripsi menggunakan fungsi mcrypt, Rijndael-128 dan mode CBC; isi file diproses melalui kelas `AesCtr` dengan argumen ukuran kunci 128, kemudian hasilnya di-encode Base64.
- Gambar 4.58 pada PDF hlm. 136, nomor tercetak 115, memperlihatkan proses sebaliknya: pemeriksaan penanda CBC lalu pemrosesan payload melalui `AesCtr` dengan argumen 128.
- Pseudocode Tabel 4.22 dan 4.23 memakai parameter 256 bit. Dengan demikian, pseudocode 256-bit dan screenshot pemanggilan fungsi isi file dengan argumen 128 berbeda.
- Narasi juga tidak sepenuhnya konsisten mengenai kunci tetap versus kunci karakter acak yang dijelaskan pada contoh key expansion.

Kesimpulan yang aman: penelitian mendemonstrasikan enkripsi dokumen dengan konstruksi berbasis AES dan mekanisme CTR pada isi file, tetapi detail parameter aktual tidak seluruhnya selaras dengan uraian algoritma. Tidak ada dasar dalam naskah ini untuk menyebutnya implementasi AES-GCM atau menyatakan ciphertext diautentikasi dengan tag GCM.

Base64 hanya mengubah representasi biner menjadi teks; bukan lapisan enkripsi tambahan. Pola mcrypt/PHP lama dan konstruksi nonce contoh juga tidak boleh dijadikan rekomendasi kriptografi produksi tanpa kajian lain.

### 5.6 BAB V — Hasil dan pembahasan (PDF 138–145)

#### Hasil enkripsi dokumen

Gambar 5.1 dan 5.2 (PDF hlm. 138) menunjukkan dokumen sebelum enkripsi beserta isi yang dapat dibuka. Bagian berikutnya menunjukkan kondisi setelah file dienkripsi, yaitu tidak dapat dibaca secara normal seperti file asal. Bukti visual ini menjelaskan perbedaan sebelum dan sesudah perlindungan.

Bukti tersebut berguna untuk memperlihatkan perubahan representasi file dalam demonstrasi. Namun, file yang tidak dapat dibuka oleh aplikasi biasa saja belum menjadi bukti autentikasi, keamanan kunci, atau tidak adanya kerentanan.

#### Hasil antarmuka

Peneliti menunjukkan hasil layar aplikasi, termasuk login, data jabatan, kategori file, staf, repository dokumen dan profil. Hasil ini memperlihatkan bahwa rancangan UI telah diwujudkan.

#### Black-box testing

Tabel 5.1 (PDF hlm. 144) berisi 4 pengujian akun staf:

| Fungsi | Hasil |
|---|---|
| Input data | OK |
| Download data | OK |
| Update data staf | OK |
| Update profil | OK |

Tabel 5.2 (PDF hlm. 144–145) berisi 9 pengujian akun admin:

| Fungsi | Hasil |
|---|---|
| Menambah staf | OK |
| Input data | OK |
| Download data | OK |
| Update data staf | OK |
| Tambah kategori jabatan | OK |
| Update kategori jabatan | OK |
| Tambah kategori file | OK |
| Update kategori file | OK |
| Update profil | OK |

Total 13 skenario black-box tercatat berhasil berdasarkan tabel. Pengujian ini membuktikan fungsi aplikasi yang diuji, bukan jaminan keamanan kriptografi untuk semua file.

#### User acceptance testing

Setelah pengujian pengelola, aplikasi diberikan kepada pihak operasional untuk diuji. Lampiran 2 (PDF hlm. 152) memuat kondisi login, login salah, menambah/memperbarui data staf, perubahan profil/kata sandi, menambah, mengubah dan melihat file. Form berisi tanda OK pada kondisi yang tercantum.

UAT bermanfaat untuk menunjukkan bahwa mekanisme otomatis tidak merusak alur kerja pengguna. Untuk topik Security, UAT dan black-box fungsi umum tidak menggantikan pengujian data yang telah dimanipulasi atau kegagalan autentikasi.

### 5.7 BAB VI — Penutup (PDF 146–147)

Peneliti menyatakan repository dengan enkripsi dapat membantu penyimpanan arsip digital dan melindungi isi dokumen. Saran meliputi memperbanyak fungsi/jenis pemanfaatan sistem, berbagi dokumen, serta penerapan keamanan jaringan dan kebutuhan keamanan yang belum tercakup.

### 5.8 Catatan kritis S4

**Kelebihan:**
- Studi kasus perusahaan dengan observasi dan wawancara nyata.
- Menggambarkan peralihan dari proses awal menuju sistem baru.
- Enkripsi saat upload dan dekripsi saat download tidak menjadi pekerjaan manual pengguna.
- Diagram aktor, data, aktivitas dan rancangan UI disajikan secara lengkap.
- Implementasi dan hasil aplikasi disertai contoh gambar, black-box testing dan UAT.

**Keterbatasan:**
- Menggunakan teknologi tahun 2021 dan tidak menerapkan AES-GCM.
- Ketidaksesuaian panjang kunci pada pseudocode versus screenshot implementasi.
- Tidak menunjukkan pemeriksaan tag autentikasi file atau uji tamper/wrong key secara sistematis.
- Tidak menyertakan pengukuran performa yang setara dengan kebutuhan backup NetBackup.
- Keberhasilan fitur dan UAT tidak cukup untuk menyatakan keamanan kriptografi terjamin.
- Usia dokumen dan jenis publikasi berbeda dari persyaratan jurnal lima tahun terakhir.

**Relevansi untuk NetBackup:** sangat tinggi untuk model otomatisasi enkripsi saat penyimpanan, pemulihan saat pengambilan, analisis kondisi awal, desain halaman dan bukti implementasi. Rendah untuk referensi mekanisme AES-GCM karena konstruksi algoritmanya berbeda.

---

## 6. Perbandingan menyeluruh empat skripsi

### 6.1 Perbandingan substansi penelitian

| Dimensi | S1 — Yusra | S2 — Muslih | S3 — Rifananda | S4 — Hakim |
|---|---|---|---|---|
| Objek | File TXT/PDF/dokumen | Data kesehatan IoT | Pesan pendek MQTT | Dokumen repository |
| Lokasi perlindungan | Aplikasi file lokal | Gateway sebelum kirim | Publisher sebelum broker | Aplikasi sebelum storage |
| Algoritma | AES-256; SHA-256 terpisah | ASCON-128 dan AES-128-GCM | AES-GCM, kunci 128 bit | AES berbasis CTR pada isi file; parameter pseudocode vs kode tidak konsisten |
| Kerahasiaan | Enkripsi file | Enkripsi payload | Enkripsi end-to-end | Enkripsi dokumen |
| Integritas/autentikasi | Pemeriksaan hash terhadap acuan | Tag AEAD | Tag AEAD dan pemeriksaan counter | Tag GCM tidak ditunjukkan |
| Pembuktian pemulihan | Hash awal dan akhir cocok | Backend menampilkan data | Plaintext diterima sesuai pesan | Unduh/dekripsi file |
| Pengujian manipulasi | Kondisi hash tidak cocok | Observasi data komunikasi | Counter, tag dan ciphertext diubah | Belum sistematis |
| Pengukuran waktu | 3 contoh file | Detail enkripsi/dekripsi dan latensi | Tidak menjadi fokus | Tidak menjadi fokus |
| Pengujian fungsi/operasional | Form, file, status | Node/gateway/backend | Publisher/subscriber | Black-box staf/admin, UAT |
| Perbandingan algoritma | Tidak menjadi eksperimen utama | Ya | Tidak | Tidak menjadi eksperimen utama |
| Konteks organisasi | File umum | Sistem pemantauan prototipe | Sistem IoT prototipe | Perusahaan BPRS |
| Penerapan cloud S3 | Tidak | Tidak | Tidak | Repository online, tidak menunjukkan S3 |
| Jumlah BAB | 5 | 5 | 5 | 6 |

### 6.2 Perbandingan cara membuktikan security

| Aspek pembuktian | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| Membuktikan data berubah menjadi ciphertext | Ya | Ya | Ya | Ya |
| Memeriksa keberhasilan dekripsi | Ya | Ya | Ya | Ya |
| Memeriksa tag AES-GCM | Tidak sebagai metode yang diperlihatkan | Bagian dari AEAD | Ya, termasuk modifikasi tag | Tidak ditunjukkan |
| Memodifikasi ciphertext secara terkontrol | Tidak terperinci | Tidak menjadi rangkaian uji khusus yang dilaporkan | Ya | Tidak terperinci |
| Salah kunci sebagai uji tersendiri | Tidak terperinci | Tidak terperinci | Tidak terperinci | Tidak terperinci |
| Replay protection | Bukan fokus | Bukan fokus khusus | Ya, berbasis counter pada ruang lingkup prototipe | Bukan fokus |
| Baseline tanpa enkripsi | File awal sebagai acuan | Ya, eksperimen performa | Pesan awal sebagai acuan | Proses/file awal |
| Uji performa | Terbatas | Paling terperinci | Tidak dilaporkan | Tidak dilaporkan |

### 6.3 Perbandingan kedalaman rumus dan algoritma

| Sumber | Cara menjelaskan algoritma dalam landasan teori | Cara menjelaskan implementasi | Relevansi untuk NetBackup |
|---|---|---|---|
| S1 | Definisi, tahapan AES, ilustrasi hash | Bukti aplikasi dan contoh file | Menjelaskan konsep dengan sederhana |
| S2 | Diagram AEAD, struktur ASCON, CTR dan GHASH | Pemanggilan pustaka, proses perangkat, batas pengukuran | Dasar teori AES-GCM dan evaluasi |
| S3 | Komponen AES, contoh operasi, persamaan CTR dan GHASH | Alur publisher/subscriber dan pemeriksaan tag | Contoh paling relevan untuk penjelasan dan pengujian GCM |
| S4 | Teori AES dan pengembangan sistem | Pseudocode, contoh transformasi hingga beberapa round, screenshot kode | Contoh dokumentasi algoritma; jangan salin parameter yang tidak konsisten |

**Kesimpulan analisis:** ada lebih dari satu pendekatan penjelasan algoritma yang digunakan oleh skripsi-skripsi ini. S1 menggunakan uraian dan diagram, S2 membahas konstruksi dan evaluasi, S3 memberikan persamaan serta contoh operasi, S4 menyertakan perhitungan transformasi dan pseudocode. Keberadaan atau ketiadaan hitungan manual pada naskah contoh tidak membuktikan bahwa kampus NetBackup menentukan syarat yang sama. Ketentuan resmi dan arahan dosen pembimbing tetap menjadi acuan.

Untuk penelitian implementasi Security, pembahasan dasar AES-GCM diperlukan agar pembaca tahu mengapa metode dapat mengenkripsi sekaligus mengautentikasi data. Hitungan manual seluruh 10 round AES pada setiap file bukan kebutuhan yang dapat disimpulkan dari empat contoh, terutama bila aplikasi memakai pustaka kriptografi standar. Pembuktian implementasi dan hasil uji nyata adalah bagian terpisah dari penjelasan matematis.

### 6.4 Rekomendasi prioritas penggunaan

| Prioritas | Acuan | Alasan |
|---:|---|---|
| 1 | S3 — Rifananda | Paling dekat dengan AES-GCM, alur enkripsi/dekripsi, tag dan skenario manipulasi |
| 2 | S2 — Muslih | Memakai AES-128-GCM, menyediakan evaluasi waktu dan baseline |
| 3 | S4 — Hakim | Implementasi enkripsi otomatis pada repository perusahaan serta rancangan antarmuka |
| 4 | S1 — Yusra | Pengamanan file utuh, sampel berbagai file, bukti pemulihan dan penyajian hasil |

Urutan ini merupakan prioritas **pemanfaatan sebagai contoh** untuk kebutuhan NetBackup, bukan peringkat mutu akademik atau keamanan mutlak.

## 7. Sintesis untuk penyusunan skripsi NetBackup

### 7.1 Posisi dan batasan konteks NetBackup

Berdasarkan tema yang dikemukakan pengguna, penelitian berfokus pada penerapan AES-128-GCM untuk pengamanan file backup konfigurasi perangkat jaringan yang disimpan pada S3-compatible storage melalui aplikasi NetBackup.

Posisi ini berbeda dari S1 yang menggunakan SHA-256 sebagai pemeriksaan terpisah, S2 dan S3 yang mengamankan data dalam komunikasi IoT, serta S4 yang membangun repository dokumen berbasis web.

Pembeda yang dapat dibuktikan melalui sumber penelitian sendiri:

- Objek: file konfigurasi perangkat jaringan, bukan data kesehatan, pesan, atau dokumen administrasi.
- Titik pengamanan: sebelum data backup dikirim ke penyimpanan S3-compatible dan saat file diminta kembali melalui NetBackup.
- Mekanisme: authenticated encryption AES-128-GCM.
- Lingkungan: aplikasi backup perangkat jaringan yang telah tersedia.
- Fokus pengujian: akses isi objek terenkripsi, keberhasilan pemulihan, autentikasi saat data tidak valid, dan dampak fungsi pengamanan.

Ini belum merupakan klaim kebaruan universal, hasil riset, atau rincian konfigurasi yang sudah diverifikasi. Detail sumber data, format file, serialisasi, kunci, kompresi, salt, AAD dan nonce harus dicocokkan dengan versi kode/arsitektur NetBackup yang benar-benar dipakai. Dokumen ini menganalisis empat skripsi, tidak mengaudit repository NetBackup atau membuka TA-Master.

### 7.2 BAB I — Pendahuluan

**Pola yang disarankan:** masalah umum → pentingnya backup konfigurasi perangkat jaringan → kondisi nyata aplikasi/storage di perusahaan → risiko file backup yang dapat dibaca atau perubahan data → alasan memilih authenticated encryption → tujuan, ruang lingkup dan manfaat.

| Bagian | Arah isi | Contoh acuan |
|---|---|---|
| Latar belakang | Kebutuhan menjaga data konfigurasi perangkat untuk operasional dan pemulihan jaringan | S1, S4 |
| Masalah nyata | File backup penting disimpan pada storage; gambarkan risiko yang terbukti atau memang menjadi skenario penelitian | S4 |
| Pemilihan metode | AES-GCM dapat menjaga kerahasiaan serta autentikasi data dalam satu konstruksi | S2, S3 |
| Rumusan masalah | Penerapan dan pembuktian kerahasiaan, keutuhan/autentikasi, pemulihan; performa jika menjadi tujuan | S1, S2, S3 |
| Batasan | Objek, lokasi, algoritma, ancaman, pengujian yang ditentukan dan ruang lingkup key management | Semua |

Di BAB I, hindari membahas detail ukuran setiap komponen atau melakukan perhitungan round. Hindari pula mengatakan file pasti bocor bila belum ada bukti insiden; rumuskan risiko dan masalah berdasarkan kondisi yang dapat ditunjukkan.

### 7.3 BAB II — Landasan teori

Gunakan teori yang menjembatani BAB I ke BAB III dan BAB IV. Pembaca baru seharusnya memahami istilah ketika istilah tersebut muncul di diagram perancangan.

Urutan teori yang dapat dipertimbangkan:
1. Keamanan informasi, terutama kerahasiaan dan integritas/autentikasi.
2. Perangkat jaringan dan file backup konfigurasi.
3. Object storage dan S3-compatible storage.
4. Kriptografi simetris dan asimetris; jelaskan penelitian memilih simetris.
5. AES-128: ukuran blok dan kunci, 10 round, transformasi dasar.
6. GCM: CTR, GHASH, AAD dan tag, enkripsi serta dekripsi.
7. Komponen yang benar-benar dipakai pada NetBackup dengan definisi umum.
8. Teori pengujian yang terkait dan penelitian terdahulu sesuai format kampus.

Bagi pembaca awam, cukup jelaskan apa fungsi, sifat, dan alasan suatu komponen dibutuhkan. Asal nilai spesifik, format paket aplikasi, pemanggilan fungsi dan tahap pembentukan komponen diletakkan di BAB III/IV sesuai sifatnya.

| Komponen | Teori singkat yang dibutuhkan di BAB II | Detail yang dipindahkan ke BAB III/IV |
|---|---|---|
| Kunci AES-128 | Rahasia 128 bit untuk operasi simetris | Sumber, pembentukan, pengelolaan dan pemakaian oleh NetBackup |
| Nonce | Nilai yang wajib unik untuk penggunaan kunci yang sama pada GCM; tidak harus rahasia | Cara pembentukan, penyimpanan, penanganan keunikan |
| Plaintext | Data asli yang akan diamankan | Jenis file dan representasi byte yang memasuki fungsi |
| AAD | Data tambahan yang diautentikasi tetapi tidak dienkripsi | Field jika memang dipakai, encoding, pembentukan ulang |
| Ciphertext | Hasil enkripsi yang tidak memperlihatkan isi asli tanpa kunci | Format objek/file, penulisan dan pengambilan |
| Tag autentikasi | Nilai yang diperiksa untuk memvalidasi autentikasi data | Lokasi tag, ukuran sesuai implementasi, kegagalan dan penolakan |
| GHASH | Bagian internal autentikasi GCM | Tidak perlu mengimplementasikan GHASH sendiri apabila pustaka mengerjakannya |
| Salt (jika digunakan) | Nilai tambahan untuk fungsi derivasi kunci tertentu, berbeda dari nonce | Derivasi, format dan penyimpanan berdasarkan kode |
| Kompresi (jika digunakan) | Mengurangi ukuran data dengan metode yang dapat dipulihkan jika lossless | Alur sebelum enkripsi dan setelah dekripsi sesuai kode |

SHA-256 tidak perlu dijadikan teori utama hanya karena dipakai S1 atau secara internal pada fungsi lain. Jika masih ada SHA pada proses derivasi kunci atau checksum pengujian, jelaskan secara proporsional sesuai perannya yang nyata. Jangan mengklaim tag GCM sama dengan SHA-256 atau menggabungkan keduanya tanpa alasan penelitian.

### 7.4 Persamaan yang dapat dipilih secara proporsional

Berikut tiga kelompok persamaan inti yang dapat membantu menjelaskan cara kerja GCM. Ini sintesis teori dari contoh S2/S3, bukan ketentuan bahwa semua persamaan wajib masuk laporan. Apabila digunakan dalam BAB II, tuliskan sebagai formula terpisah, beri nomor persamaan sesuai pedoman kampus, jelaskan setiap variabel, dan kutip sumber teori primer yang sah (misalnya standar AES dan GCM yang berlaku; verifikasi sumber tersebut ketika menyusun daftar pustaka).

#### Kelompok A — Enkripsi dan dekripsi CTR

$$
C_i = P_i \oplus AES_K(Ctr_i)
$$

$$
P_i = C_i \oplus AES_K(Ctr_i)
$$

Kedua persamaan menunjukkan hubungan langsung data asli dengan hasil enkripsi. Operasi AES pada counter menghasilkan aliran kunci; XOR menggabungkannya dengan blok data sesuai panjang blok yang diproses.

#### Kelompok B — Pembentukan nilai autentikasi internal dan tag

$$
H = AES_K(0^{128})
$$

$$
T=MSB_t(AES_K(J_0)\oplus GHASH_H(A,C))
$$

H adalah subkunci autentikasi internal, J0 adalah blok awal counter, A adalah AAD bila ada, C adalah ciphertext, t adalah panjang tag. Fungsi GHASH pada notasi ini sudah mencakup struktur blok/padding/panjang data sesuai GCM.

Pemahaman yang dibutuhkan: autentikasi merupakan bagian integral AES-GCM. Peneliti tidak harus membentuk tag secara manual bila pustaka menyediakan authenticated encryption yang benar.

#### Kelompok C — Keputusan hasil dekripsi terautentikasi

$$
\operatorname{Dec}(K,N,A,C,T)=
\begin{cases}
P, & \text{autentikasi berhasil} \\
\operatorname{FAIL}, & \text{autentikasi gagal}
\end{cases}
$$

N adalah nonce. Formula ini menjelaskan antarmuka konseptual, bukan urutan internal library. Plaintext hanya dapat digunakan aplikasi jika autentikasi sukses. Kegagalan tidak berarti program boleh mengembalikan byte yang belum divalidasi.

Jika dosen memerlukan formula AES yang lebih rinci, AddRoundKey, S-box, perhitungan GHASH atau contoh XOR satu byte dapat ditambahkan seperlunya. Jangan memasukkan rumus derivasi kunci yang tidak digunakan, atau menganggap harus ada rumus matematis baru untuk menghasilkan kunci apabila desain sebenarnya hanya menggunakan kunci yang diperoleh dari sumber rahasia yang sesuai.

### 7.5 BAB III — Metodologi penelitian (perancangan, bukan hasil)

Mengikuti struktur bagian panduan yang telah disebutkan pengguna dalam diskusi, pola pembahasan dapat disusun demikian. Ini bukan pernyataan bahwa dokumen panduan terbaru telah diperiksa dalam pekerjaan ringkasan ini.

| Subbab | Isi yang perlu dipersiapkan | Acuan pola |
|---|---|---|
| 3.1 Data Penelitian | Sumber file, tipe perangkat, format, ukuran, jumlah, kriteria pemilihan dan cara melindungi data sensitif | S1, S4 |
| 3.2 Metode Pembanding | Hubungan penelitian terdahulu dengan NetBackup; objek, metode, lokasi, uji dan celah yang akan diteliti; baseline aplikasi jika digunakan | S2, S4 |
| 3.3 Metode Penelitian | Tahapan penelitian, input, proses, luaran dan indikator capaian; topologi, alur sistem awal/usulan, rancangan enkripsi/dekripsi | Semua, terutama S3 dan S4 |
| 3.4 Rancangan Pengujian | Skenario positif, negatif, performa bila ditetapkan, kriteria keberhasilan; tidak berisi angka hasil aktual | S1, S2, S3 |
| 3.5 Rancangan Basis Data (jika ada) | Struktur yang benar-benar relevan dengan backup dan status/metadata, sesuai ketentuan kampus | S4 |
| 3.6 Rancangan Menu | Menu yang telah/akan diakses pengguna; jelaskan enkripsi sebagai proses otomatis | S4 |
| 3.7 Rancangan Layar | Sketsa tindakan backup, riwayat/hasil/status, pengunduhan; bukan bukti hasil aplikasi | S1, S4 |

#### 7.5.1 Data penelitian

Gunakan inventaris sampel file sedetail yang relevan:

- ID sampel yang dapat dirujuk tanpa membuka informasi rahasia.
- Kategori perangkat (router, switch, access point atau kategori sebenarnya).
- Tipe perangkat/vendor sesuai batasan data yang tersedia.
- Format dan ekstensi.
- Ukuran byte.
- Jumlah sampel.
- Sumber dan cara memperoleh konfigurasi.
- Metode pemilihan sampel.
- Penyamaran nama perangkat, alamat, kredensial, token, community string atau bagian konfigurasi sensitif ketika dimasukkan ke laporan.
- Pemisahan data nyata dan data sintetis apabila keduanya dipakai.

S1 memperlihatkan contoh daftar file, S4 mendukung keperluan observasi sistem berjalan. Tidak boleh menggunakan file konfigurasi/perangkat yang tidak benar-benar tersedia lalu menyebutnya dataset nyata.

#### 7.5.2 Tahapan metode dan indikator

| Tahap | Proses yang dirancang | Luaran | Indikator capaian yang diharapkan |
|---|---|---|---|
| Analisis kondisi awal | Inventaris aplikasi, file backup dan lokasi penyimpanan | Dokumentasi alur awal | Titik penyimpanan dan risiko yang akan ditangani teridentifikasi |
| Studi literatur | Mengkaji AES-GCM dan karya terkait | Dasar pemilihan metode | Metode menjawab kebutuhan yang menjadi ruang lingkup |
| Perancangan pengamanan | Menetapkan proses file, komponen AES-GCM dan format data | Diagram, spesifikasi rancangan | Input, output, keputusan dan penanganan gagal jelas |
| Rencana penerapan | Menentukan titik integrasi pada proses backup/pengambilan | Rencana integrasi | Alur fungsi yang terdampak terdefinisi |
| Rancangan pengujian | Menetapkan sampel, skenario, kriteria dan cara ukur | Matriks pengujian | Setiap tujuan penelitian mempunyai pengujian |
| Evaluasi (dilaksanakan BAB IV) | Membandingkan hasil aktual terhadap kriteria | Rencana analisis hasil | Bukti cukup untuk menjawab rumusan masalah |

#### 7.5.3 Diagram dan penempatan

Diagram sebaiknya menjelaskan alur yang berbeda, tidak memperbanyak gambar yang mengulang hal yang sama:

1. Kerangka penelitian: tahapan riset dari masalah hingga evaluasi.
2. Topologi: perangkat jaringan, aplikasi dan S3-compatible storage; tandai lokasi pengamanan data.
3. Sistem berjalan dan usulan: perbedaan titik penanganan file backup.
4. Flowchart enkripsi: input data, persiapan yang benar-benar dipakai, proses AES-GCM, keluaran paket, penyimpanan.
5. Flowchart dekripsi: pengambilan paket, validasi, dekripsi terautentikasi, keluaran valid atau penolakan.
6. Diagram data/menu/layar sesuai kebutuhan, hanya jika relevan dan sejalan dengan aturan kampus.

Diagram dapat dibuat dengan PlantUML. Namun, diagram teknis perlu disusun dari implementasi final NetBackup, bukan diturunkan mentah-mentah dari publisher/subscriber S3.

#### 7.5.4 Rancangan pengujian keamanan

Contoh matriks rancangan; skenario di bawah bukan hasil pengujian yang sudah terjadi.

| ID | Skenario | Tindakan pada lingkungan uji | Hasil yang diharapkan |
|---|---|---|---|
| U1 | Backup baseline | Jalankan proses tanpa fitur pengamanan pada kondisi uji yang aman | Alur awal dapat diamati sebagai pembanding |
| U2 | Backup dengan enkripsi | Simpan file melalui NetBackup yang dilengkapi AES-GCM | Objek yang disimpan berbentuk data terenkripsi, bukan konfigurasi plaintext |
| U3 | Pengambilan valid | Ambil objek valid melalui aplikasi dan gunakan kunci sesuai | Data yang dipulihkan sama dengan file asli |
| U4 | Ciphertext dimodifikasi | Ubah bagian ciphertext pada salinan objek di storage uji | Dekripsi terautentikasi gagal; plaintext tidak dilepas |
| U5 | Tag dimodifikasi | Ubah tag pada salinan objek uji | Dekripsi ditolak |
| U6 | Kunci tidak sesuai | Jalankan pemulihan menggunakan kunci uji berbeda | Hasil gagal; plaintext tidak dilepas |
| U7 | Nonce diubah | Ubah nonce implementasi pada salinan paket uji | Pemulihan tidak valid dan gagal aman |
| U8 | AAD tidak sesuai (jika dipakai) | Ubah AAD, atau gunakan konteks berbeda sesuai desain | Autentikasi tidak berhasil |
| U9 | Paket terpotong/format salah | Gunakan salinan paket yang tidak lengkap | Parsing/dekripsi gagal aman |
| U10 | Overhead waktu dan ukuran | Bandingkan kondisi awal dan kondisi pengamanan menggunakan sampel yang sama | Overhead dapat diukur dan dijelaskan bila termasuk tujuan |

U4–U9 menilai cara aplikasi menolak data yang tidak sah, bukan cara menyerang infrastruktur produksi. Gunakan bucket atau lingkungan uji yang dikhususkan dan salinan data. Bukti bahwa aplikasi mengembalikan error belum cukup jika byte plaintext yang tidak valid sempat tersedia bagi pengguna atau tercatat dalam log.

U3 dapat dibuktikan dengan perbandingan byte antara input dan hasil. Bila hash digunakan untuk pembuktian kesamaan dalam pengujian, ini berbeda dari fungsi mekanisme pengamanan AES-GCM yang berjalan di aplikasi.

#### 7.5.5 Pengukuran performa bila disetujui sebagai ruang lingkup

Mengikuti metode S2 dan penyajian file S1, pisahkan:
- Waktu enkripsi/dekripsi murni (batas ukur jelas).
- Waktu total proses backup/pengambilan, termasuk jaringan dan storage.
- Ukuran file awal, data yang menjadi plaintext AES-GCM, paket terenkripsi, serta ukuran aktual objek.
- Kondisi baseline dan kondisi protected dengan input serta lingkungan yang sebanding.
- Pengulangan pengukuran; jumlahnya ditetapkan sebelum uji, dengan rata-rata dan ukuran variasi yang sesuai.

Jika kompresi termasuk proses aplikasi, ukuran sesudah kompresi tidak dapat dibandingkan dengan ukuran file awal lalu seluruh selisihnya disebut overhead AES-GCM. Pisahkan pengaruh kompresi, metadata header, nonce/tag, representasi encoding dan data lainnya.

Formula evaluasi sederhana (bukan formula algoritma AES):

$$
\Delta t=t_{protected}-t_{baseline}
$$

$$
Overhead_t(\%)=\frac{t_{protected}-t_{baseline}}{t_{baseline}}\times100\%
$$

Gunakan satuan waktu konsisten dan baseline lebih besar dari nol. Persentase keberhasilan uji dapat dihitung dari jumlah skenario/trial yang memenuhi kriteria dibagi total trial. Persentase 100% pada sampel tidak sama dengan jaminan keamanan mutlak.

### 7.6 BAB IV — Hasil dan pembahasan

BAB IV menjawab bagaimana rancangan benar-benar diterapkan dan dibuktikan.

| Bagian | Isi aktual yang perlu tersedia | Acuan |
|---|---|---|
| Lingkungan implementasi | Versi aplikasi, pustaka, OS, perangkat, storage uji yang digunakan | S1, S2 |
| Sistem sebelum pengamanan | Bukti kondisi file di storage dan proses aplikasi sebelum fitur diterapkan | S4 |
| Implementasi enkripsi | Potongan kode yang penting, hubungan komponen dan alur saat backup | S2, S3, S4 |
| Implementasi dekripsi | Pemrosesan paket, validasi autentikasi, penanganan gagal | S3 |
| Bukti file | Data asli yang telah disamarkan, ciphertext, file pemulihan | S1, S4 |
| Hasil pengujian keamanan | Bukti skenario normal dan gagal, status, tabel rekap | S3 |
| Hasil performa (bila termasuk tujuan) | Data ukur, pengulangan, statistik, analisis overhead | S1, S2 |
| Pembahasan | Makna hasil, hubungan dengan tujuan, perbandingan karya lain dan keterbatasan | Semua |

#### Contoh pola tabel hasil (template, belum diisi)

| ID uji | Sampel | Tindakan aktual | Hasil yang diharapkan | Hasil aktual | Bukti | Status |
|---|---|---|---|---|---|---|
| U3 | Diisi dari data penelitian | Pengambilan dengan kunci valid | Isi sama | Diisi setelah uji | Log/tabel/visual | Diisi |
| U4 | Diisi dari data penelitian | Ciphertext diubah pada salinan uji | Ditolak | Diisi setelah uji | Log/hasil | Diisi |
| U6 | Diisi dari data penelitian | Kunci tidak sesuai | Ditolak | Diisi setelah uji | Log/hasil | Diisi |

Pola tersebut menghindari klaim kelulusan uji yang masih berupa target. Status harus berasal dari hasil aktual, bukan dinyatakan otomatis OK.

Bukti yang disarankan:
- Daftar atau tampilan objek pada storage uji sebelum dan sesudah fitur.
- Tampilan konfigurasi awal dan keluaran yang sudah disamarkan.
- Pemeriksaan kesamaan file hasil dekripsi.
- Log autentikasi gagal untuk manipulasi yang direncanakan.
- Bukti tidak adanya plaintext yang dilepaskan pada kegagalan.
- Tabel pengukuran bila menjadi bagian tujuan.

Jangan menampilkan kunci master/rahasia, token S3, password perangkat, atau isi konfigurasi sensitif di laporan dan screenshot.

### 7.7 BAB V — Penutup

Kesimpulan perlu menjawab setiap rumusan masalah dengan temuan BAB IV, tanpa menambahkan klaim yang tidak diuji.

Saran penelitian lanjut dapat mencakup:
- Pengelolaan dan rotasi kunci yang lebih lengkap.
- Pemisahan otorisasi atau integrasi secret manager.
- Perluasan jumlah perangkat/file dan pengujian skala.
- Ketahanan terhadap penghapusan atau rollback objek melalui kontrol storage.
- Pengamanan jalur komunikasi, metadata atau audit lebih mendalam apabila di luar ruang lingkup.
- Evaluasi metode atau konfigurasi lain apabila memang tidak diuji dalam penelitian ini.

Penting: kekurangan yang merupakan syarat mendasar keamanan GCM (misalnya keunikan nonce untuk kunci yang sama, autentikasi sebelum menyerahkan plaintext, dan kerahasiaan kunci) tidak boleh sekadar ditunda menjadi saran jika metode tersebut sudah diklaim aman.

## 8. Catatan konsistensi dan hal yang tidak boleh diadopsi begitu saja

1. **Panjang kunci bukan ukuran blok.** AES-128 dan AES-256 sama-sama memiliki blok 128 bit.
2. **AES saja belum menetapkan mode operasi.** Bedakan AES-GCM, CBC dan CTR. S4 bahkan memperlihatkan ketidaksesuaian parameter pseudocode dan pemanggilan fungsi; jangan meniru inkonsistensi tersebut.
3. **Tag bukan SHA-256.** GCM menghasilkan tag dari konstruksi autentikasi berkunci; hash biasa tidak menyediakan autentikasi jika nilai acuannya bisa diubah.
4. **AAD tidak wajib berisi seluruh metadata.** AAD yang dipakai harus sama saat verifikasi; metadata yang tidak dimasukkan dalam lingkup autentikasi tidak otomatis dilindungi.
5. **Nonce bukan kunci atau salt.** Nonce GCM perlu keunikan per kunci, sedangkan salt memiliki fungsi berbeda dalam sejumlah mekanisme derivasi kunci.
6. **Jangan mengklaim enkripsi melindungi seluruh sistem.** Ukuran, nama objek, metadata yang tidak dienkripsi, izin akses, penghapusan, versi lama dan kompromi server/kunci merupakan persoalan tersendiri.
7. **Autentikasi bukan anti-replay lengkap.** Tag valid tidak membuktikan sebuah objek merupakan versi backup paling baru. Penggunaan versi lama mungkin disengaja untuk restore; seleksi versi dan anti-rollback memerlukan rancangan tersendiri.
8. **Base64 bukan encryption.** Encoding dapat menambah ukuran dan hanya mengubah representasi data.
9. **Performa dari ESP32 bukan performa server.** Hasil S2 tidak boleh digunakan sebagai hasil atau ambang keberhasilan NetBackup.
10. **File tidak terbaca bukan satu-satunya pengujian.** Harus ada bukti pemulihan valid dan penolakan data tidak sah sesuai ruang lingkup.
11. **Uji fungsi bukan keseluruhan uji keamanan.** UAT dan black-box S4 membantu membuktikan fungsi bisnis, bukan kriptografi seluruhnya.
12. **Bedakan rencana, implementasi dan hasil.** BAB III menjelaskan apa yang akan dilakukan; BAB IV menyajikan apa yang dilakukan dan hasil aktual.
13. **Jangan meniru tanggal, judul, nomor gambar atau isi tabel mentah.** Verifikasi sitasi, identitas, parameter dan keterangan pada sumber asli.
14. **Skripsi contoh tidak otomatis memenuhi kuota jurnal.** Jika panduan meminta sepuluh artikel jurnal lima tahun terakhir, empat skripsi ini tidak dapat dianggap memenuhi otomatis.
15. **Pilih sumber primer untuk landasan teori.** Skripsi dapat membantu memahami struktur dan contoh. Untuk persamaan serta persyaratan teknis, gunakan standar dan referensi akademik yang sah sesuai ketentuan kampus.

## 9. Kesimpulan akhir

Empat skripsi menunjukkan cara yang berbeda namun saling melengkapi untuk melakukan penelitian implementasi Security:

- S1 menekankan enkripsi file, pemulihan, validasi kesamaan isi dan penyajian hasil uji sederhana.
- S2 menunjukkan penerapan AES-128-GCM, desain baseline dan evaluasi overhead secara terukur.
- S3 paling kuat sebagai contoh pengujian negatif terhadap komponen yang telah dimodifikasi dan penjelasan AEAD.
- S4 memperlihatkan integrasi enkripsi otomatis pada aplikasi penyimpanan dokumen dalam konteks perusahaan, rancangan menu/layar, dan pengujian fungsi.

Pendekatan paling sesuai untuk NetBackup adalah mengambil rancangan pengamanan serta pengujian autentikasi dari S3, metode evaluasi terukur dari S2, pola pengujian file dari S1 dan pola integrasi otomatis serta studi kasus organisasi dari S4. Penelitian tidak harus mengulang perbandingan ASCON atau menambahkan SHA-256, counter anti-replay, atau algoritma lain apabila tidak dibutuhkan oleh ruang lingkup dan implementasi NetBackup.

Sajikan teori secara jelas dan secukupnya di BAB II, perancangan berdasarkan kode/arsitektur final di BAB III, bukti implementasi dan pengujian aktual di BAB IV, lalu kesimpulan berdasarkan bukti tersebut di BAB V. Gunakan panduan dan persetujuan dosen pembimbing sebagai otoritas tentang format dan indikator kelulusan.

## 10. Daftar sumber dokumen yang dirangkum

Bentuk berikut disusun dari identitas pada halaman sampul PDF. Sesuaikan tata cara sitasinya dengan format kampus dan tambahkan URL repository resmi hanya setelah diverifikasi.

- Yusra, N. (2026). *Algoritma AES-256 untuk proses enkripsi–dekripsi file dan algoritma SHA-256 untuk validasi integritas file* [Skripsi, Universitas Muhammadiyah Sumatera Utara].
- Muslih, M. (2025). *Evaluasi performa algoritma ASCON-128 dan AES-128 GCM pada ESP32 dalam studi kasus pemantauan data kesehatan* [Tugas akhir, Universitas Muhammadiyah Yogyakarta].
- Rifananda, K. N. A. (2026). *Implementasi end-to-end payload encryption menggunakan AES-GCM pada sistem IoT* [Tugas akhir, Universitas Dinamika].
- Hakim, S. A. (2021). *Implementasi Advanced Encryption Standard pada sistem repository berbasis online (Studi kasus: PT BPRS Al Salaam Amal Salman)* [Skripsi, UIN Syarif Hidayatullah Jakarta].

**Catatan pemanfaatan:** dokumen ini adalah ringkasan sumber yang disediakan dan sintesis penyusun atas relevansinya. Ketika mengutip teori dari penelitian yang dirujuk keempat skripsi tersebut, periksa artikel/standar aslinya terlebih dahulu. Daftar pustaka skripsi contoh tidak otomatis merupakan daftar pustaka yang telah diverifikasi untuk NetBackup.
