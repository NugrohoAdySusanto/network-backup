# Buku Manual dan FAQ NetBackup

## Untuk siapa

Panduan ini ditujukan kepada admin dan viewer aplikasi. Admin dapat menjalankan operasi dan mengubah konfigurasi. Viewer hanya dapat melihat data yang tersedia.

URL aplikasi: `https://netbackup.makuku.co.id`

Kontak bantuan: [ISI: service desk atau kanal dukungan]

## Masuk dan keluar

### Login

1. Buka URL aplikasi.
2. Masukkan username dan password.
3. Pilih opsi remember session hanya pada perangkat kerja yang dikelola organisasi.
4. Pilih Sign In.

Jika login gagal, periksa penulisan username/password. Jangan mengirim password melalui tiket dukungan.

### Logout

Buka menu akun lalu pilih Logout. Tutup browser bila komputer dipakai bersama.

### Lupa password

1. Pilih Forgot Password.
2. Masukkan email akun.
3. Buka tautan reset yang dikirim ke email.
4. Buat password baru dan konfirmasi nilainya.

Respons aplikasi tetap sama untuk email terdaftar maupun tidak. Hubungi admin bila email tidak diterima setelah memeriksa folder spam dan masa tunggu wajar.

## Membaca dashboard

Dashboard menampilkan ringkasan perangkat, hasil backup, dan storage, lalu tabel perangkat.

| Informasi | Arti |
|---|---|
| Availability | Status terakhir dari Zabbix: up, down, atau unknown |
| Backup state | Tahap atau hasil job terakhir |
| Change status | Baseline, changed, atau no change |
| Driver | Implementasi yang mengambil konfigurasi perangkat |
| Schedule | Jadwal harian perangkat |
| Repository | Storage yang terkait dengan backup/snapshot |

Status `changed` bukan kegagalan. Status itu menyatakan konfigurasi normal berbeda dari snapshot sebelumnya.

## Menyinkronkan perangkat

Khusus admin:

1. Pilih Sync Zabbix.
2. Tunggu notifikasi bahwa task diterima.
3. Refresh daftar setelah task selesai.

Perangkat yang hilang dari Zabbix tidak langsung dihapus. Aplikasi menandainya tidak lagi present agar histori tetap tersedia.

## Mengatur backup perangkat

Khusus admin:

1. Pilih perangkat pada tabel dashboard, lalu klik tombol **Configure / Schedule**.
2. Pilih driver yang sesuai dengan tipe perangkat.
3. Aktifkan sakelar **Scheduled Backup Enabled** bila ingin backup harian otomatis.
4. Pilih waktu jadwal menggunakan dropdown terpisah:
   - **Hour**: `00` s/d `23`.
   - **Minute**: kelipatan diskrit 5 menit (`:00`, `:05`, `:10`, ..., `:55`).
5. Tentukan batas retensi (**Retention Days**, default 30 hari).
6. Simpan konfigurasi.

Satu slot waktu aktif tidak dapat dipakai dua perangkat bersamaan. Jika slot waktu tersebut sudah dialokasikan untuk perangkat lain, sistem akan menolak dan meminta operator memilih slot diskrit lain. Jangan memilih driver hanya berdasarkan nama vendor tanpa memastikan model/perintahnya sesuai.

## Menjalankan backup manual

Khusus admin:

1. Pastikan repository aktif.
2. Pastikan driver perangkat sudah disimpan.
3. Pilih Backup Now pada baris perangkat.
4. Buka histori untuk memantau job.

API hanya menerima job lalu worker menjalankannya. Status tidak langsung sukses setelah tombol dipilih.

Hasil umum:

| Hasil | Arti |
|---|---|
| `SUCCESS_CHANGED` | Konfigurasi valid dan tersimpan sebagai objek S3 & snapshot baru (metadata `change_status` mencatat `baseline`, `changed`, atau `no_change`) |
| `SUCCESS_NO_CHANGE` | (Status lama saat deduplikasi aktif; pada mode TA saat ini setiap backup tetap tersimpan sebagai objek baru) |
| `SKIPPED_DEVICE_DOWN` | Zabbix menyatakan perangkat down |
| `SKIPPED_STATUS_UNKNOWN` | Availability belum cukup meyakinkan |
| `FAILED` | Salah satu tahap gagal; lihat failure stage dan code |

## Melihat histori dan snapshot

Pilih perangkat, lalu buka histori backup untuk melihat job. Buka Backup Archives untuk melihat snapshot yang masih retained.

Job adalah catatan eksekusi. Snapshot adalah titik pemulihan logis. Pada mode TA saat ini, setiap eksekusi backup menyimpan objek fisik S3 dan baris `config_objects` baru secara terpisah.

> **Catatan UI terkini:**
> - Menu **Backup Status** tidak lagi menampilkan kolom `ACTION` / tombol `Download`. Pengunduhan dilakukan khusus melalui menu **Download (Backup Archives)**.
> - Menu **Download** tidak lagi menampilkan tab filter `31 Days Retention` / `Smart Retention` maupun kolom *search*.
> - Badge dan banner *backup category* (`31 Days Retention` / `Smart Retention`) hanya muncul jika jadwal backup perangkat sudah diaktifkan melalui menu **Backup** (tidak muncul untuk *Backup Now* saja).

## Mengunduh hasil restore

Khusus admin:

1. Buka Backup Archives perangkat.
2. Cari snapshot retained.
3. Pastikan repository asal aktif.
4. Pilih Download.
5. Simpan file pada lokasi yang disetujui organisasi.

Backend memverifikasi object sebelum mengirim file. Download bukan restore otomatis ke perangkat. Review file dan ikuti prosedur perubahan jaringan sebelum menerapkannya secara manual.

## Mengelola repository S3

Khusus admin.

### Repository baru

1. Buka S3 Storage Management.
2. Isi data koneksi.
3. Jalankan Test Connection.
4. Pilih Initialize.
5. Buat dan simpan password master sesuai kebijakan organisasi.

### Repository existing

Gunakan Unlock dengan koneksi dan password yang benar. Jangan memilih Initialize jika bucket sudah memiliki manifest.

### Mengganti repository aktif

Pilih Activate pada repository tujuan. Hanya satu repository aktif. Histori repository lain tidak dihapus, tetapi download snapshot memerlukan repository asal yang sesuai.

### Memutus storage

Disconnect menonaktifkan target aktif tanpa menghapus repository atau histori.

### Rotasi password master

Pilih Rotate Password, masukkan password saat ini dan password baru, lalu tunggu verifikasi. Sesudahnya, uji download satu snapshot lama. Detail penanganan kegagalan berada di [Runbook](runbook.md).

## Mengelola driver kustom

Khusus admin:

1. Buka Backup Worker Management.
2. Buat definisi driver dengan key yang stabil.
3. Isi perintah backup, paging, timeout, ekstensi, pola normalisasi, dan validasi.
4. Jalankan test pada perangkat sandbox.
5. Simpan hanya jika hasil valid.

Hasil test dapat berisi data sensitif. Jangan menyalinnya ke tiket atau dokumen umum.

## Export laporan

1. Buka Export Report.
2. Pilih format XLSX atau PDF.
3. Isi rentang tanggal dan filter opsional.
4. Unduh file.

Pastikan rentang waktu dan filter tercantum dalam konteks laporan saat file dibagikan.

## Memantau Audit & Security Logs

Menu **Audit & Security Logs** menyajikan visibilitas terpadu atas seluruh aktivitas administratif, peristiwa keamanan (WAF), eksekusi backup, dan operasi penyimpanan:

1. Buka menu **Audit & Security Logs** dari navigasi utama.
2. Filter data log berdasarkan:
   - **Category**: `ALL`, `STORAGE` (koneksi S3, rotasi master password, aktivasi bucket), `AUTH` (login, logout, session refresh, forgot password), `SECURITY` (WAF SQLi, XSS, Path Traversal, failed login), `AUDIT` (perubahan user/driver/perangkat), `BACKUP_JOB` (eksekusi backup manual/otomatis), `SYSTEM` (sinkronisasi Zabbix, startup).
   - **Severity**: `ALL`, `INFO` (biru), `WARNING` (kuning), `ERROR` (merah), `CRITICAL` (merah menyala).
   - **Search**: cari berdasarkan Log ID (`LOG-xxxxxx`), request ID, username, IP address, atau ringkasan pesan.
3. Klik tombol **Export Logs** untuk mengunduh laporan formal:
   - **Excel (.xlsx)**: berisikan lembar kerja rekapitulasi data log lengkap dengan metadata dan format tabel rapi.
   - **PDF Report (.pdf)**: dokumen 2-pass landscape formal ReportLab berisikan kartu KPI ringkasan, tabel insiden/audit, dan lembar verifikasi tanda tangan pimpinan IT.

## Mengelola pengguna

Khusus admin:

- Buat user dengan role `admin` atau `viewer`.
- Isi email bila user memerlukan reset password.
- Deactivate user yang tidak lagi membutuhkan akses.
- Admin tidak dapat menonaktifkan dirinya sendiri melalui endpoint ini.

## FAQ

### Apa saja kategori dalam Audit & Security Logs?

Terdapat 6 kategori log terstandarisasi:
1. `STORAGE`: Seluruh operasi S3 repository (tes koneksi, inisialisasi bucket, unlock, rotasi master password, perubahan active repository, dan download snapshot).
2. `AUTH`: Aktivitas autentikasi pengguna (login berhasil, logout, pergantian password, permintaan reset password, verifikasi token pemulihan).
3. `SECURITY`: Deteksi ancaman siber oleh WAF middleware (percobaan SQL Injection, Cross-Site Scripting / XSS, Directory/Path Traversal) dan kegagalan login berulang (*brute-force defense*).
4. `AUDIT`: Perubahan konfigurasi sistem, penambahan/penghapusan perangkat, pembaruan template driver worker, dan manajemen akun user.
5. `BACKUP_JOB`: Siklus pencadangan konfigurasi (manual trigger, scheduled run, status SUCCESS/FAILED/SKIPPED, perbandingan diff hash).
6. `SYSTEM`: Siklus hidup layanan, sinkronisasi inventaris Zabbix API, dan health check periodik.

### Mengapa jadwal backup hanya tersedia dalam kelipatan 5 menit?

Sistem penjadwalan terdistribusi (Celery Beat) dieksekusi dengan interval diskrit 5 menit (`:00`, `:05`, `:10`, ..., `:55`). Hal ini diterapkan untuk:
- Mencegah *scheduling drift* dan perebutan slot eksekusi antar perangkat.
- Menjamin setiap perangkat memiliki slot waktu eksklusif yang terprediksi sehingga beban antrean worker merata dan tidak terjadi lonjakan koneksi SSH ke core network secara bersamaan.
- Mempermudah operator memetakan jendela waktu maintenance perangkat.

### Bagaimana cara mengekspor log audit ke PDF dan Excel?

Pada halaman **Audit & Security Logs**, pilih filter kategori dan tingkat keparahan yang ingin dilaporkan, lalu klik tombol **Export PDF** atau **Export Excel**. Dokumen yang dihasilkan telah diformat secara profesional dengan header resmi, kartu statistik KPI, dan lembar tanda tangan pengesahan tim operasional/keamanan.

### Apa itu backup terenkripsi?

Sebelum dikirim ke penyimpanan objek Ceph S3, file teks konfigurasi dikecilkan ukurannya (dikompresi) lalu dikunci dengan standar **AES-128-GCM** sehingga isinya berubah menjadi kode biner acak yang tidak bisa dibaca oleh pihak luar. Saat admin mengunduh (*restore*) file, server lebih dulu memeriksa **Tag GMAC (16 byte)** untuk memastikan file belum pernah diubah atau rusak, membukanya kembali menjadi teks asli, lalu mencocokkan nilai sidik jari **SHA-256** dengan catatan database sebelum dikirimkan. Penjelasan sederhana dan lengkapnya dapat dibaca di [Komponen, Flowchart, dan Pengetestan Enkripsi-Dekripsi S3](../03-design/komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md) serta [Spesifikasi Enkripsi Backup S3](../03-design/enkripsi-backup-s3.md).

### Mengapa backup tidak langsung selesai?

Backup berjalan di Celery worker. Setelah API menerima request, job berpindah melalui beberapa state sampai sukses, skip, retry, atau gagal.

### Mengapa perangkat tidak dapat di-backup?

Penyebab umum adalah driver belum dipilih, repository tidak aktif, ada job aktif lain, perangkat tidak present, atau availability down/unknown. Lihat pesan aman pada histori job.

### Apakah `no_change` berarti tidak ada snapshot?

Tidak. Sistem dapat membuat snapshot logis baru yang menunjuk object lama setelah object tersebut berhasil dipulihkan dan diverifikasi.

### Mengapa saya tidak melihat tombol Backup atau Download?

Akun viewer tidak memiliki operasi admin. Pada akun admin, tombol juga dapat nonaktif bila resource belum siap, misalnya storage disconnected.

### Mengapa snapshot lama tidak bisa diunduh setelah pindah repository?

Snapshot tetap terikat pada repository asal. Aktifkan dan buka repository yang sesuai, lalu coba lagi. Jangan memindahkan relasi langsung di database.

### Apa arti integrity verification failed?

Object, material kunci, atau data yang dibaca tidak cocok dengan tag integritas. Jangan mencoba membuka byte mentah atau melewati validasi. Catat request/job/snapshot ID dan hubungi tim dukungan.

### Bagaimana jika lupa password?

Untuk password login, gunakan Forgot Password bila email dan SMTP tersedia atau hubungi admin. Untuk password master repository, aplikasi tidak memiliki recovery otomatis. Hubungi pemilik credential organisasi; jangan menginisialisasi ulang bucket existing karena dapat memutus akses dan merusak referensi manifest.

### Apakah rotasi password mengenkripsi ulang semua backup?

Tidak. Rotasi membungkus ulang manifest sambil mempertahankan DEK repository, sehingga backup lama tetap dapat dipulihkan bila rotasi berhasil.

### Apakah aplikasi mengembalikan konfigurasi ke perangkat?

Tidak. Restore menghasilkan file download yang sudah diverifikasi. Penerapan kembali ke perangkat mengikuti prosedur perubahan jaringan terpisah.

### Mengapa retention tidak langsung menghapus object?

Penghapusan memakai dua tahap. Object ditandai `pending_delete`, menunggu grace period, lalu diperiksa ulang sebelum purge.

### Apa arti status Sync / Not-Sync pada kartu Total Devices?

Di kartu Total Devices terdapat badge Zabbix (merah Zabbix `#d40000`) dan indikator status di bawahnya:
- **`Sync` (border hijau + dot hijau):** Menandakan proses sinkronisasi inventaris perangkat antara Zabbix NMS dan sistem NetBackup berstatus normal/OK.
- **`Not-Sync` (border merah + dot merah):** Menandakan komunikasi atau sinkronisasi dengan Zabbix mengalami kendala atau belum pernah tersinkronisasi. Admin dapat menekan tombol sinkronisasi manual pada notice bar bawah bila diperlukan.

### Bagaimana cara menggunakan fitur pencarian perangkat (Live Search)?

Toolbar daftar perangkat dilengkapi pencarian langsung yang responsif:
- **Desktop (layar besar):** Kolom pencarian selalu terbuka penuh di samping tombol Export. Ketik nama hostname, IP address, vendor, model, status, atau driver worker untuk memfilter tabel secara instan.
- **Tablet & Ponsel:** Tombol *Search* berikon kaca pembesar tampil ringkas. Tekan tombol tersebut untuk membuka kolom pencarian. Tombol akan memancarkan dot biru aktif jika ada filter yang sedang aktif menyaring tabel. Tekan tombol `✕` atau `Esc` untuk menutupnya kembali.

### Mengapa pemilihan backup driver ditiadakan dari modal Schedule?

Untuk mencegah redundansi data dan konflik konfigurasi, pemilihan driver kini dipusatkan secara eksklusif pada kolom **Backup Worker** di tabel perangkat utama. Modal Schedule kini hanya berfokus murni pada penentuan waktu backup harian (slot 5 menit diskrit) dan kebijakan retensi snapshot.

### Mengapa kartu Storage Cluster (Ceph Health) tidak muncul di dashboard?

Kartu metrik Ceph Cluster Health dirancang khusus hanya untuk pemantauan storage Ceph S3 (RADOS Gateway). Jika repositori S3 yang sedang aktif adalah MinIO, AWS S3, atau jika storage dalam kondisi terputus (*disconnected*), kartu tersebut otomatis disembunyikan agar operator tidak bingung dengan pembacaan status yang tidak relevan.

### Apa yang terjadi jika repositori S3 diputus (disconnect) atau diganti?

Sistem NetBackup memiliki mekanisme pengarsipan otomatis (`repository_device_setting_archives`). Saat repositori aktif diputus, pengaturan driver, jadwal, dan retensi perangkat dicadangkan per bucket. Jika repositori tersebut dihubungkan kembali di kemudian hari, konfigurasi backup perangkat akan dipulihkan secara otomatis.

### Apa maksud peringatan "Sesi Akan Segera Berakhir" (Idle Timeout Modal)?

Demi kepatuhan keamanan enterprise (mencegah akses tanpa izin pada komputer kerja yang ditinggalkan), sistem memantau aktivitas kursor dan ketikan. Jika tidak ada aktivitas selama batas waktu tertentu, muncul modal hitung mundur 60 detik. Klik "Lanjutkan Sesi" untuk memperpanjang sesi kerja Anda, atau biarkan hingga sesi tertutup secara otomatis demi keamanan data.

### Di mana melaporkan masalah?

Hubungi [ISI: service desk atau kanal insiden]. Sertakan waktu, timezone, request ID/job ID, state, dan error code. Jangan sertakan password, token, cookie, secret key, atau file konfigurasi.
