# Panduan Desain NetBackup

Dokumen ini memandu AI agent memperbarui UI/UX NetBackup. Ini adalah arah dan kriteria pekerjaan mendatang; jangan menganggap setiap ketentuan sudah ada dalam implementasi. Verifikasi kode dan perilaku sebelum melakukan perubahan.

## Tujuan produk

NetBackup adalah dashboard operasional untuk inventaris perangkat jaringan, pencadangan konfigurasi, arsip, penyimpanan dan audit. Admin dan viewer perlu melihat keadaan sistem dengan cepat, menemukan perangkat tertentu, memahami kegagalan dan melakukan tindakan sesuai haknya. Antarmuka harus tenang, jelas, padat secukupnya dan dapat digunakan dalam kondisi gangguan.

Prioritaskan informasi dan tindakan yang membantu pekerjaan operator. Jangan menambahkan dekorasi, data contoh atau animasi yang mengganggu pembacaan status. Perubahan visual harus mempertahankan perilaku yang sudah digunakan, kecuali perubahan perilaku memang diminta.

## Sumber kebenaran dan peta proyek

- Dashboard utama: `frontend/index.html`; CSS tambahan: `frontend/css/app.css`. Token tema juga berada di `index.html`. Frontend memakai HTML, JavaScript vanilla dan Tailwind CDN 3.4.17; tidak ada proses build frontend Node yang didokumentasikan.
- `frontend/js/api.js` menangani request same-origin dan CSRF. `auth.js` menangani autentikasi dan sesi; `devices.js` inventaris dan tindakan perangkat; `backups.js`, `archives.js`, `schedules.js`, `storage.js`, `workers.js`, `audit_logs.js`, `reports.js`, dan `users.js` menangani domain masing-masing. `theme.js` mengelola tema.
- Lihat `docs/01-product/DESIGN-FINAL.md`, `docs/01-product/FEATURE-FINAL.md`, `docs/02-architecture/API-CONTRACT-v1.0.md`, dan `docs/04-testing/test-script.md`. Periksa kode dan tes bila dokumentasi berbeda dari implementasi.
- `frontend/crypto-animation.html` adalah alat edukasi terpisah, bukan kontrol produksi. Rujukan teknisnya adalah `docs/03-design/enkripsi-backup-s3.md`.
- Skill lokal berada di `.agents/skills/`. Baca skill yang relevan dengan pekerjaan, termasuk panduan redesign, impeccable, antislop untuk UI, mobile dan copy, serta preservation. Terapkan sesuai kebutuhan dashboard; jangan mengikuti saran estetika yang merusak keterbacaan atau alur operasional.

## Prinsip pengalaman

1. **Status yang bermakna.** Bedakan perangkat offline, job backup gagal, storage terputus dan error storage. Sertakan label dan konteks, tidak hanya warna. Jangan menyimpulkan penyebab yang tidak diberikan sistem.
2. **Konteks sebelum tindakan.** Identitas perangkat, repository, waktu dan dampak tindakan harus mudah ditemukan. Pertahankan pencarian, filter dan posisi pengguna saat membuka atau menutup detail bila memungkinkan.
3. **Umpan balik yang jujur.** Tunjukkan progres selama request, konfirmasi setelah server menyatakan berhasil, serta error yang aman dan langkah berikutnya bila tersedia. Jangan menampilkan hasil, metrik atau kesehatan sistem palsu.
4. **Risiko terlihat.** Untuk tindakan seperti penghapusan, disconnect, aktivasi repository atau rotasi kredensial, tampilkan target dan konsekuensi yang diketahui serta konfirmasi yang sesuai dengan dampaknya.
5. **Akses setara.** Keyboard, pembaca layar, tema terang dan gelap, zoom serta layar sempit adalah bagian dari desain, bukan tahap kosmetik terakhir.

## Arah visual: sederhana, elegan, dan luwes

Bayangkan konsol kerja yang terasa rapi dan ramah untuk dipakai berjam-jam. Identitas NetBackup muncul melalui nuansa biru gelap, tipografi yang jernih, dan detail interaksi yang halus. Biarkan data menjadi pusat perhatian, dengan cukup ruang untuk membaca tanpa membuat operator harus terus menggulir.

- **Sederhana:** satu fokus utama per area. Tabel perangkat adalah pusat dashboard; ringkasan membantu membaca kondisi, bukan bersaing dengannya. Hindari membungkus setiap label, angka dan tombol dalam kartu atau border tersendiri.
- **Elegan:** gunakan hirarki ukuran dan ketebalan yang terbatas, garis lembut, jarak konsisten, dan warna aksen dengan hemat. Lebih baik menyempurnakan perataan, keterbacaan dan kondisi interaksi daripada menambah ornamen.
- **Luwes:** gunakan sudut yang sedikit membulat, kalimat yang natural, ruang yang cukup di sekitar kontrol, serta hover dan transisi singkat yang tenang. Variasikan kepadatan sesuai isi: tabel boleh lebih rapat daripada form atau dialog. Hindari menjadikan semua bagian sama besar, sama tinggi, atau mengikuti grid yang dipaksakan.

### Keputusan konkret untuk agent

- **Header:** identitas dan tindakan utama jelas; kelompokkan tindakan sekunder dalam menu yang mudah ditemukan. Jangan membuat header tinggi dengan judul besar yang menggeser tabel ke bawah.
- **Ringkasan:** tampilkan nilai dan label yang mudah dipindai, dengan status pendukung secukupnya. Kartu sejajar boleh dipertahankan bila memudahkan perbandingan; tidak perlu dibuat asimetris hanya agar terlihat unik.
- **Tabel:** utamakan nama perangkat, status dan aksi yang relevan. Gunakan pemisah ringan dan hover yang membantu mengikuti baris; hindari zebra yang terlalu kontras, badge untuk setiap sel, dan ikon tanpa label yang jelas.
- **Dialog:** beri judul spesifik dan ruang antar kelompok, dengan satu aksi utama yang jelas. Konten panjang mendapat area scroll; jangan menambahkan dialog baru untuk setiap informasi kecil bila keterangan inline lebih tepat.
- **Status:** gunakan warna secara hemat dan pertahankan label teks. Status normal tidak perlu lebih mencolok daripada masalah yang membutuhkan perhatian.
- **Gerak:** transisi warna atau opacity singkat dapat memberi respons pada interaksi. Hindari animasi masuk beruntun, efek melayang, parallax, shimmer terus-menerus, dan pergerakan yang memperlambat pekerjaan.

### Pemeriksaan anti-slop

Sebelum menyerahkan perubahan, lihat tampilan yang dirender dan tanyakan: apakah setiap kartu, badge, ikon, bayangan dan kalimat membantu operator? Apakah pola yang sama dipakai karena fungsi yang sama, bukan sekadar mengisi ruang? Hapus elemen yang tidak menjawab kebutuhan tersebut. Hindari gradien dekoratif generik, glassmorphism, ikon yang tidak relevan, teks promosi seperti “seamless” atau “powerful”, serta angka dan grafik yang dibuat-buat. Jangan mengganti font, warna atau tata letak hanya demi terlihat berbeda. Keunikan harus lahir dari ketepatan terhadap pekerjaan operator dan konsistensi detail.

## Bahasa visual

Gunakan token yang sudah ada sebagai baseline; jangan menduplikasi palet secara sembarang. Pastikan nilai aktual di kode sebelum mengubahnya.

| Peran | Light | Dark |
|---|---|---|
| Latar halaman | `#f5f7f8` | `#0b1319` |
| Surface | `#ffffff` | `#132029` |
| Teks utama | `#112330` | `#f1f5f9` |
| Teks sekunder | `#4b6171` | `#94a3b8` |
| Border | `#dbe4e8` | `#243846` |
| Accent | `#0f3d56` | `#38bdf8` |
| Success | `#15803d` | `#22c55e` |
| Danger | `#b91c1c` | `#f87171` |
| Warning | `#b45309` | `#fbbf24` |

DM Sans digunakan untuk teks UI dan Space Mono untuk informasi teknis. Gunakan angka tabular untuk metrik yang perlu dibandingkan. Buat hierarki melalui ukuran, berat, jarak dan pengelompokan yang konsisten. Teks UI mengikuti bahasa Inggris yang sudah digunakan proyek; gunakan istilah operasional yang konsisten dan kalimat pendek. Warna semantik selalu disertai teks atau ikon yang dapat dipahami.

Uji kontras pasangan warna aktual di kedua tema: target minimal 4,5:1 untuk teks biasa, dan 3:1 untuk teks besar serta indikator komponen dan fokus yang relevan. Komentar di CSS bukan bukti pengujian kontras.

## Pola antarmuka

### Dashboard dan tabel perangkat

Dashboard memusatkan pekerjaan pada ringkasan infrastruktur dan tabel perangkat. KPI harus menyebut apa yang dihitung, cakupan dan waktu pembaruan jika tersedia. Jangan menyamakan kesehatan Ceph dengan kondisi semua jenis storage. Pertahankan live search yang mudah ditemukan, dibersihkan dan digunakan dengan keyboard.

Gunakan tabel semantik dengan judul kolom jelas dan aksi yang dapat diidentifikasi per baris. Pada layar sempit, pertahankan informasi penting dan sediakan scroll horizontal yang dapat difokuskan. Header sticky harus memiliki latar solid dan tidak menutupi isi. Nilai panjang seperti IP, hash, nama file dan request ID harus tetap dapat diakses lengkap ketika dipotong.

### Dialog dan form

Dialog memiliki judul yang terhubung melalui `aria-labelledby`, `role="dialog"` dan `aria-modal="true"`. Pindahkan fokus ke dalam dialog saat dibuka, kelola fokus di dalamnya, dan kembalikan ke pemicu saat ditutup. Escape menutup dialog bila aman; operasi kritis yang sedang berjalan tidak boleh tertutup tanpa sengaja. Periksa perilaku dialog bertingkat dan scroll pada viewport kecil. Implementasi yang ada perlu diaudit: misalnya `s3-test-modal` tidak boleh diasumsikan sudah memenuhi seluruh persyaratan ini.

Setiap input memiliki label, petunjuk dan pesan validasi yang terkait secara aksesibel. Tombol ikon harus memiliki nama yang jelas. Jadwal menggunakan pilihan waktu kelipatan lima menit sesuai aturan backend. Pemilihan driver saat ini berada di tabel perangkat; jangan menambah duplikasi di form jadwal tanpa alasan yang terverifikasi.

### State dan pesan

Sediakan loading, kosong, tidak ada hasil filter, error, disabled dan sukses untuk area yang relevan. Bedakan nilai nol dari data yang belum dimuat. Cegah pengiriman ganda saat operasi berlangsung. Jelaskan alasan disabled bila diketahui dan sediakan retry bila aman. Gunakan live region yang sesuai untuk pesan penting tanpa mengumumkan ulang seluruh isi tabel.

Gunakan pesan langsung dan spesifik, misalnya “Could not load backup history. Try again.” Jangan menampilkan kredensial, konfigurasi sensitif, detail internal atau data tak tepercaya dalam toast dan error. Saat sesi kedaluwarsa, kembalikan pengguna ke login dan pastikan data sensitif lama tidak tetap terlihat.

## Izin dan keamanan

Backend adalah otoritas akhir RBAC; menyembunyikan tombol bukan pengamanan. `docs/01-product/DESIGN-FINAL.md` menyatakan viewer tidak dapat menjalankan backup atau sync, sedangkan README menyebut viewer dapat menjalankan backup. Sebelum menyentuh alur ini, periksa endpoint, kode frontend dan tes; catat ketidaksesuaian dan jangan mengasumsikan salah satu dokumen benar.

Gunakan wrapper `api.js` dan mekanisme session/CSRF yang ada. Jangan memanggil storage, Zabbix atau perangkat secara langsung dari browser. Perlakukan respons dan input sebagai data tak tepercaya: gunakan `textContent` atau escape yang benar sebelum menyisipkan HTML. Jangan menampilkan secret tersimpan. Hindari operasi destruktif terhadap data nyata saat memverifikasi desain.

## Responsif dan aksesibilitas

Breakpoint yang ada mencakup di bawah 640px, 640–1023px, dan mulai 1024px. Uji setidaknya lebar 320/375px, 768px dan 1440px, serta zoom 200%; tambahkan ukuran lain bila konten pecah. Ringkasan dapat berubah dari satu ke dua lalu tiga kolom. Toolbar boleh membungkus dan isi dialog harus dapat di-scroll tanpa memotong tombol penting. Targetkan area sentuh 44 × 44 CSS px untuk kontrol utama.

Gunakan HTML semantik, urutan fokus logis dan indikator `focus-visible` yang jelas. Jangan mengandalkan warna, hover atau `aria-hidden` saja untuk mengelola interaksi. Hormati `prefers-reduced-motion`; gunakan gerak singkat dan hanya jika membantu menjelaskan perubahan.

## Prosedur kerja AI agent

1. Baca instruksi proyek dan skill lokal yang relevan. Periksa status Git, markup, CSS, modul domain, kontrak API dan tes terkait; pertahankan perubahan pengguna yang sudah ada.
2. Identifikasi tujuan operator, keadaan data, izin, risiko dan perilaku yang harus dipertahankan. Catat temuan berdasarkan lokasi kode atau pengamatan aktual; bedakan asumsi dari hasil uji.
3. Buat perubahan kecil yang dapat ditinjau dengan stack dan token yang ada. Hindari migrasi framework, dependency baru atau perubahan endpoint tanpa kebutuhan yang jelas dan otorisasi sesuai konteks.
4. Uji melalui aplikasi yang disajikan Nginx dengan akun dan data aman. Membuka `file://` tidak memvalidasi session atau API. Verifikasi alur yang disentuh pada tema terang/gelap, perangkat sempit/desktop, keyboard, loading, error dan akses sesuai role.
5. Jalankan tes yang relevan. Bila perubahan melibatkan backend, pertimbangkan suite `PYTHONPATH=backend ./venv/bin/python -m pytest tests/ -q`. Laporkan hasil yang benar-benar diperoleh serta hal yang belum dapat diverifikasi.

## Kriteria penerimaan

- [ ] Pengguna memahami status, target dan dampak tindakan; data yang ditampilkan berasal dari sistem.
- [ ] Izin admin/viewer sesuai backend yang telah diverifikasi; session dan CSRF tetap berfungsi.
- [ ] State loading, kosong, filter kosong, error, disabled dan sukses ditangani sesuai konteks.
- [ ] Tabel, form dan dialog dapat dipakai dengan keyboard; fokus dan label dapat dipahami pembaca layar.
- [ ] Konten dan tindakan tetap tersedia pada layar sempit, zoom 200% dan kedua tema; kontras telah diperiksa.
- [ ] Alur yang disentuh, termasuk pencarian, jadwal, backup, arsip, storage dan audit, tidak mengalami regresi.
- [ ] Pengujian, keterbatasan dan perubahan perilaku didokumentasikan secara jujur.
