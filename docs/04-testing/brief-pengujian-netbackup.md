# Brief: Pengambilan Data Pengujian NetBackup (AES-128-GCM)

## Tugas
Kumpulkan data BAB IV skripsi: UJI-01, 02, 03, 04, 06, ukuran file, waktu Backup/Unduh, dan contoh masukan/keluaran. **UJI-05 (pengamatan 14 hari) tidak termasuk.**

## Aturan wajib
Pengujian dijalankan di **server dan aplikasi produksi** (port 8081), hanya terhadap repository uji dengan bucket `network-backup-testing`.

1. Semua angka harus berasal dari eksekusi nyata. Jangan mengarang, membulatkan sesuka hati, atau membuang hasil gagal. Kalau gagal, catat galatnya.
2. Sebelum setiap Backup, unduh uji, atau manipulasi, pastikan repository aktif adalah `network-backup-testing`. Kalau bukan, berhenti.
3. Jangan membaca, mengubah, atau menghapus objek dan baris database milik repository operasional.
4. Perpindahan repository (ke uji dan kembali ke operasional) saya lakukan sendiri di menu S3 Storage Management.
5. Jangan mengubah kode aplikasi, migrasi, `.env`, jadwal backup, atau konfigurasi perangkat, dan jangan me-restart container. Kalau perlu, berhenti dan laporkan ke saya.
6. Jangan menghapus objek, repository, baris database, container, atau volume.
7. Jalankan di luar jadwal backup otomatis dan **di luar periode pengamatan 14 hari**. Catat waktu mulai dan selesai pengujian.
8. Kata sandi dibaca dari variabel lingkungan yang saya isi sendiri. Jangan dicetak, dicatat ke file, atau dimasukkan ke hasil. Jangan menampilkan isi `.env`.
9. Di cuplikan konfigurasi, samarkan kata sandi, secret, community SNMP, dan hash.
10. UJI-03 dan UJI-06 hanya boleh menyentuh data repository `network-backup-testing`. Simpan nilai asli ke file **sebelum** diubah, lalu kembalikan **segera**, termasuk kalau langkahnya gagal.

## Lingkungan
| Stack | Port | Peran | Repository / bucket |
|---|---|---|---|
| `network-backup` (produksi) | 8081 | Versi penguatan (diuji) | Repository uji / `network-backup-testing` |
| `network-backup-old` | 8082 | Versi awal (pembanding) | `Network-Backup-Old` / `network-backup-old` |

Server: `ceph03`. Cari folder tiap stack dengan `docker compose ls`. Jalankan perintah `docker compose` dari folder stack masing-masing.

Saya mengisi: `NB_USER`, `NB_PASS` (admin port 8081), `OLD_USER`, `OLD_PASS` (admin port 8082).

## Langkah 0: Pemeriksaan awal (lapor dulu sebelum lanjut)
1. Catat commit yang terpasang di 8081 dan 8082.
2. Container 8081 dan 8082 sehat. Catat ID repository operasional dan repository uji, lalu pastikan yang aktif di 8081 sudah `network-backup-testing`. Catat juga jadwal backup otomatis.
3. Keenam perangkat pada tabel "Perangkat yang diuji" ada **di kedua stack** dengan hostname dan driver yang sama. Kalau ada yang tidak ada, gagal terhubung, atau drivernya beda, berhenti dan laporkan. Jangan diganti perangkat lain.
4. **Cek indeks database 8081.** Migrasi `012` membuat indeks unik `uq_config_object_content`, sedangkan kode sekarang menyimpan objek baru di setiap backup.
   ```bash
   docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\d config_objects"'
   ```
   Kalau indeks itu masih ada dan `UNIQUE`, backup kedua dengan isi sama akan gagal. **Berhenti dan laporkan.** Jangan hapus sendiri.
5. Pastikan endpoint di 8082 sama dengan 8081 (cek router di kodenya). Kalau beda, sesuaikan skrip dan catat.
6. Minta izin saya, lalu buat `pg_dump` database 8081 sebagai cadangan. Simpan di luar folder `hasil-uji/`.

## Perangkat yang diuji
Semua uji dijalankan pada **keenam** perangkat ini, masing-masing satu per jenis.

| No | Jenis perangkat | Hostname | Driver (`driver_key`) | Format |
|---|---|---|---|---|
| 1 | Access Point | `MKK-HQ_AP-01` | Ruijie AP (`ruijie_ap`) | `.text` |
| 2 | Core Switch | `MKK-HQ_Core` | Ruijie Switch (`ruijie_switch`) | `.txt` |
| 3 | DMZ Switch | `MKK-HQ_DMZ` | Ruijie Switch (`ruijie_switch`) | `.txt` |
| 4 | Distribution Switch | `MKK-HQ_DS-01` | Ruijie Switch (`ruijie_switch`) | `.txt` |
| 5 | Firewall | `MKK-HQ_Firewall` | Sangfor NSF (`sangfor_nsf`) | `.txt` |
| 6 | Router | `MKK-HQ_Router` | MikroTik RouterOS (`mikrotik_routeros`) | `.rsc` |

## API yang dipakai
| Aksi | Endpoint |
|---|---|
| Login | `POST /api/v1/auth/login` `{username,password}` → cookie sesi dan `data.csrf_token` |
| Backup | `POST /api/v1/devices/{device_id}/backup` dengan header `X-CSRF-Token` |
| Status | `GET /api/v1/backup-jobs/{job_id}` sampai `SUCCESS_CHANGED`, `SUCCESS_NO_CHANGE`, atau `FAILED` |
| Daftar snapshot | `GET /api/v1/devices/{device_id}/snapshots` (cocokkan `backup_job_id`) |
| Unduh | `GET /api/v1/snapshots/{snapshot_id}/download` |

Akses S3 di 8081 lewat container `api`, sehingga kredensial tidak perlu dibaca:
```python
from app.services.s3_service import S3Service
s3 = S3Service(repo_id="<id repository aktif network-backup-testing>")
raw = s3._client.get_object(Bucket=s3.bucket_name, Key="<s3_key>")["Body"].read()
```

## Langkah 1: Pengujian terkontrol (8081, bucket `network-backup-testing`)
Jalankan UJI-01, 02, 03, 04, dan 06 **pada setiap perangkat** (5 uji × 6 perangkat = 30 hasil). Selesaikan satu perangkat, baru lanjut ke berikutnya. Catat waktu WIB, hostname, snapshot_id, dan s3_key untuk tiap uji. Uji Unlock cukup sekali karena berlaku untuk repository.

**UJI-01 (objek terenkripsi)**
- Backup perangkatnya, lalu baca objek mentah dari bucket. Simpan hex 64 byte pertama.
- Unduh file yang sama, hitung `len(zlib.compress(file, 6)) + 44`, bandingkan dengan ukuran objek.
- Baca juga satu objek versi awal sebagai pembanding.
- Lulus: teks konfigurasi tidak terbaca dan ukurannya sama persis.

**UJI-02 (pemulihan)**
- `sha256sum` file hasil unduhan dibandingkan dengan `object_sha256`.
- Lulus: sama, dan `system_audit_logs` mencatat `RESTORE_DOWNLOAD_SUCCESS`.

**UJI-03 (ciphertext diubah)**
- Simpan objek asli. Balik byte indeks ke-35 (`^= 0xFF`), unggah ke s3_key yang sama, lalu unduh lewat API.
- Lulus: HTTP 500 `INTEGRITY_VERIFICATION_FAILED`, tercatat `CRYPTO_HMAC_INTEGRITY_TAMPER`, tidak ada isi file yang diterima.
- Kembalikan objek asli, unduh ulang, pastikan berhasil. Catat SHA-256 objek sebelum, sesudah diubah, dan setelah dikembalikan.

**UJI-04 (kunci salah)**
- Ambil objek asli, panggil `decrypt_payload_aes128(raw, "0"*32)` di container `api`.
- Lulus: `IntegrityVerificationError` tanpa keluaran.
- Uji Unlock dengan kata sandi salah saya lakukan sendiri di UI (`INVALID_REPO_PASSWORD`). Ingatkan saya.

**UJI-06 (SHA-256 tidak cocok)**
- Catat `config_objects.object_sha256`, ganti satu karakter heksadesimal, lalu unduh. `UPDATE` wajib dibatasi `id` objek itu **dan** `repository_id` repository uji.
- Lulus: HTTP 500 `OBJECT_CHECKSUM_MISMATCH`, log `api` memuat `Checksum mismatch`, tidak ada `RESTORE_DOWNLOAD_SUCCESS` baru.
- Kembalikan nilai asli, unduh ulang, pastikan berhasil.

## Langkah 2: Ukuran dan waktu
Untuk 6 perangkat × 2 versi (8082 dan 8081):
- 1 kali pemanasan (tidak dihitung), lalu **20 kali** Backup dan **20 kali** Unduh.
- Jalankan berurutan, tidak paralel. Selang-seling versi awal dan penguatan pada setiap putaran agar kondisinya setara.
- **Waktu Backup** = `finished_at - created_at` (ms). Jangan pakai `duration_ms`.
- **Waktu Unduh** = `curl -w '%{time_total}'` (ms).
- Pekerjaan `FAILED` tetap dicatat, lalu diulang sampai ada 20 yang berhasil.
- Ukuran per perangkat: file asli, hasil zlib level 6, objek S3, dan perubahan = (objek − asli) / asli × 100.
- Perubahan waktu = (rata penguatan − rata awal) / rata awal × 100.
- Catat kondisi ukur: tanggal, commit kedua versi, spesifikasi server, endpoint S3, dan beban lain yang sedang berjalan.

## Langkah 3: Contoh masukan dan keluaran (Tabel 4.5)
Pakai file hasil unduhan `MKK-HQ_AP-01` dan **kunci uji** `kunci-uji-tabel45`, bukan kata sandi repository. Di container `api`, jalankan `encrypt_payload_aes128`, lalu ambil: ukuran asli, `object_sha256`, ukuran zlib, salt (byte 0–15), IV (byte 16–27), `K_file` (`derive_file_key(sha256(kunci_uji)[:16], salt)`), 16 byte awal ciphertext, tag (16 byte akhir), dan ukuran paket. Semua dalam heksadesimal. Pastikan hasil dekripsinya sama dengan file asli.

## Hasil yang diserahkan
Folder `hasil-uji/`:
- `Laporan_Pengujian_NetBackup.xlsx`
- `Laporan_Pengujian_NetBackup.pdf`
- `waktu_mentah.csv`: waktu, versi, hostname, operasi, putaran, job_id/snapshot_id, ms, status.
- `bukti/`: keluaran terminal, respons galat, cuplikan log, dan ekspor `system_audit_logs`, dinamai `UJI-xx_hostname_...`.
- `skrip/`: semua skrip yang dipakai, termasuk pembuat laporan, tanpa rahasia.
- `daftar-screenshot.md`: layar yang harus saya ambil sendiri (atau ambil kalau Anda punya akses browser), dengan port 8081 dan repository uji terlihat: Download Archives, pesan galat UJI-03 dan UJI-06 (cukup dari `MKK-HQ_AP-01`, perangkat lain dibuktikan lewat log), Unlock ditolak, Audit & Security Logs, serta layar Initialize dan Unlock Repository.

### Isi Excel
| Sheet | Isi (kolom) |
|---|---|
| `Ringkasan` | Matriks UJI (baris) × 6 hostname (kolom) berisi Lulus/Gagal, jumlah lulus dari 6, catatan singkat |
| `Uji Terkontrol` | ID, hostname, cara, hasil diharapkan, hasil aktual, status, nomor bukti, waktu |
| `Ukuran File` | Jenis perangkat, hostname, asli (byte), zlib (byte), objek S3 (byte), perubahan (%) |
| `Waktu` | Jenis perangkat, Backup awal, Backup penguatan, Unduh awal, Unduh penguatan (ms), perubahan Backup (%), perubahan Unduh (%) |
| `Contoh Tahap` | Tahap, contoh nilai |
| `Data Mentah` | Seluruh baris `waktu_mentah.csv`, termasuk yang gagal |
| `Kondisi Ukur` | Tanggal, commit, spesifikasi server, endpoint, bucket, beban lain |

- Rata-rata dan persentase di sheet `Waktu` dan `Ukuran File` memakai **rumus** yang merujuk ke data, bukan angka ketikan.
- Judul kolom tebal, baris judul dibekukan, lebar kolom disesuaikan, angka ms dua desimal, status diberi warna (hijau Lulus, merah Gagal).

### Susunan PDF
1. Halaman judul: nama pengujian, tanggal, server, versi, bucket.
2. Ringkasan: matriks status 5 uji × 6 perangkat (mendatar bila perlu) dan temuan utama.
3. UJI-01, 02, 03, 04, 06: tujuan, cara, hasil diharapkan, tabel hasil aktual dan status keenam perangkat, serta satu cuplikan bukti atau screenshot per uji.
4. Ukuran file: tabel dan grafik batang.
5. Waktu Backup dan Unduh: tabel dan grafik batang awal vs penguatan.
6. Contoh masukan dan keluaran tiap tahap.
7. Catatan: uji yang gagal atau diulang, dan batasan pengukuran. Data mentah tidak dicetak, cukup dirujuk ke Excel.

### Kerapian PDF
- A4, margin 2 cm, huruf minimal 10 pt, tegak; tabel lebar boleh mendatar.
- Tidak ada kolom terpotong atau teks bertumpuk. Nilai heksadesimal panjang dibungkus ke baris berikutnya.
- Judul kolom diulang bila tabel pindah halaman, judul bagian tidak terpisah dari isinya, dan ada nomor halaman.
- Angka PDF diambil dari data yang sama dengan Excel, jadi harus identik.
- **Sebelum diserahkan, render setiap halaman menjadi gambar, periksa satu per satu, dan perbaiki yang berantakan.**

Bagian yang datanya belum ada ditulis "Belum diuji", jangan diisi angka contoh.

Di akhir, laporkan uji yang gagal atau tidak bisa dijalankan beserta penyebabnya, pastikan objek serta nilai database yang diubah sudah kembali seperti semula, lalu **ingatkan saya memindahkan repository aktif kembali ke operasional** dan cek hasilnya.
