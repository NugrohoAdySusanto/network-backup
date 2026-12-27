# Laporan Pengujian NetBackup

*Implementasi AES-128-GCM untuk file backup konfigurasi perangkat jaringan pada S3-compatible storage*

| Butir | Nilai |
| :--- | :--- |
| **Tanggal pengujian** | 27 Desember 2026 |
| **Server** | ceph03 (Intel(R) Core(TM) i7-10700 CPU @ 2.90GHz, 16 CPU logis, 46,9 GiB RAM) |
| **Versi penguatan (diuji)** | network-backup, commit 0c2dfe1, port 8081 |
| **Versi awal (pembanding)** | network-backup-old, commit 2e1c138, port 8082 |
| **Bucket uji** | netbackup-testing (8081); netbackup-old (8082) |
| **Waktu mulai dan selesai** | 2026-12-27 09:33:57 sampai 2026-12-27 10:02:05 WIB |


## 1. Ringkasan

Matriks status lima uji terkontrol pada enam perangkat (Lulus atau Gagal).

| Uji | Access Point | Core Switch | DMZ Switch | Distribution Switch | Firewall | Router | Jumlah |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| UJI-01 | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | 6 dari 6 |
| UJI-02 | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | 6 dari 6 |
| UJI-03 | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | 6 dari 6 |
| UJI-04 | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | 6 dari 6 |
| UJI-06 | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | **Lulus** | 6 dari 6 |


### Temuan utama

- 30 dari 30 hasil uji terkontrol (5 uji pada 6 perangkat) lulus.
- UJI-01: ukuran objek terenkripsi sama dengan len(zlib) + 44 pada 6 dari 6 perangkat; tidak ada baris konfigurasi yang terbaca pada objek terenkripsi, sedangkan objek versi awal terbaca sebagai teks.
- UJI-03 dan UJI-06 menguji dua gerbang yang berbeda: perubahan ciphertext ditolak oleh pemeriksaan tag GCM (INTEGRITY_VERIFICATION_FAILED), dan nilai SHA-256 yang tidak cocok ditolak walaupun tag GCM lolos (OBJECT_CHECKSUM_MISMATCH). Objek dan nilai yang diubah dikembalikan pada setiap perangkat dan unduhan ulang berhasil.
- Ukuran objek terenkripsi lebih kecil daripada file asli pada 6 dari 6 perangkat; perubahan berkisar dari −81,35% (MKK-HQ_Router) sampai −64,02% (MKK-HQ_Core).
- Waktu Backup versi penguatan terhadap versi awal berubah antara 0,20% dan 11,18%; waktu Unduh berubah antara 194,63% dan 260,90%. Waktu Backup (duration_ms) mencakup seluruh alur sejak worker mulai memproses (SSH ke perangkat, kompresi, pembentukan kunci, enkripsi atau dekripsi, pemeriksaan SHA-256, dan transfer ke Ceph RGW) tanpa jeda antrean, dan bukan biaya enkripsi saja.
- Setiap Backup yang berhasil pada versi penguatan menghasilkan satu snapshot dan satu objek baru, walaupun isi konfigurasi tidak berubah (deduplikasi dimatikan): jumlah snapshot sama dengan jumlah objek dan sama dengan jumlah Backup berhasil pada semua perangkat.

Total: 30 dari 30 hasil uji lulus.


## 2. UJI-01: Objek terenkripsi di Ceph RGW

**Tujuan dan cara.** Backup perangkat, baca objek mentah dari bucket uji, simpan hex 64 byte pertama, unduh file yang sama, hitung len(zlib.compress(file, 6)) + 44 dan bandingkan dengan ukuran objek. Satu objek versi awal dibaca sebagai pembanding.

**Hasil diharapkan.** Teks konfigurasi tidak terbaca pada objek dan ukuran objek sama persis dengan len(zlib) + 44.

| Perangkat | Status | Hasil aktual |
| :--- | :--- | :--- |
| Access Point<br>MKK-HQ_AP-01 | **Lulus** | objek 1743 B; len(zlib)+44 = 1743; baris config terbaca di objek = 0 |
| Core Switch<br>MKK-HQ_Core | **Lulus** | objek 1309 B; len(zlib)+44 = 1309; baris config terbaca di objek = 0 |
| DMZ Switch<br>MKK-HQ_DMZ | **Lulus** | objek 848 B; len(zlib)+44 = 848; baris config terbaca di objek = 0 |
| Distribution Switch<br>MKK-HQ_DS-01 | **Lulus** | objek 889 B; len(zlib)+44 = 889; baris config terbaca di objek = 0 |
| Firewall<br>MKK-HQ_Firewall | **Lulus** | objek 8134 B; len(zlib)+44 = 8134; baris config terbaca di objek = 0 |
| Router<br>MKK-HQ_Router | **Lulus** | objek 8423 B; len(zlib)+44 = 8423; baris config terbaca di objek = 0 |

Berkas bukti: bukti/UJI-01_<hostname>.txt (satu berkas per perangkat).


### Cuplikan bukti (UJI-01, MKK-HQ_AP-01)

```text
UJI-01 MKK-HQ_AP-01 snapshot_id=101 s3_key=network-config/1/objects/e2116a008b7123565bd4f0027cbfd4ec8cd9ed120d49848f5231458cf15167cc_1798338840_fae4b751.text waktu=2026-12-27 09:34:11 WIB
objek 8081: ContentLength=1743 ETag="00264c73812594c9f5a6557fdfe5dfed"
hex 64 byte pertama objek 8081: d2929db843ed573a7cd616b89db66dba85f0d1d0105ec30236831eb10ae0b759f837fe93569890d97259da73a4ccf679df36f7451ae53ad13fe56b4302532e7e
file hasil unduh: 6151 B; zlib level 6: 1699 B; zlib+44 = 1743
baris konfigurasi (>= 8 karakter, maks 60 baris) yang ditemukan pada objek terenkripsi: 0
pembanding versi awal (8082): {"state": "SUCCESS_CHANGED", "job_id": "346ded1d-a296-4998-8918-82045ec7ef86", "failure": null, "snapshot_id": 8, "s3_key": "network-config/1/objects/e2116a008b7123565bd4f0027cbfd4ec8cd9ed120d49848f5231458cf15167cc_1798338848_346ded1d.text", "ukuran_objek": 6151, "hex64": "0a4275696c64696e6720636f6e66696775726174696f6e2e2e2e0a43757272656e7420636f6e66696775726174696f6e3a20363339332062797465730a0a7665", "pratinjau": ["Building configuration...", "Current configuration: 6393 bytes", "version AP_RGOS 11.9(6)W3B1, Release(11190308)"], "terbaca": true}
```


## 3. UJI-02: Pemulihan file

**Tujuan dan cara.** Unduh snapshot melalui API, hitung SHA-256 file hasil unduhan dan bandingkan dengan config_objects.object_sha256; periksa system_audit_logs.

**Hasil diharapkan.** SHA-256 sama dan RESTORE_DOWNLOAD_SUCCESS tercatat.

| Perangkat | Status | Hasil aktual |
| :--- | :--- | :--- |
| Access Point<br>MKK-HQ_AP-01 | **Lulus** | sha256(unduh)=5cf8571139740acc.. object_sha256=5cf8571139740acc.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |
| Core Switch<br>MKK-HQ_Core | **Lulus** | sha256(unduh)=71e6d80de62fb8a8.. object_sha256=71e6d80de62fb8a8.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |
| DMZ Switch<br>MKK-HQ_DMZ | **Lulus** | sha256(unduh)=457de58f0df44a52.. object_sha256=457de58f0df44a52.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |
| Distribution Switch<br>MKK-HQ_DS-01 | **Lulus** | sha256(unduh)=18ad6f010dd4f490.. object_sha256=18ad6f010dd4f490.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |
| Firewall<br>MKK-HQ_Firewall | **Lulus** | sha256(unduh)=681f8b32a09724e7.. object_sha256=681f8b32a09724e7.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |
| Router<br>MKK-HQ_Router | **Lulus** | sha256(unduh)=7ffaa20882b5382e.. object_sha256=7ffaa20882b5382e.. cocok=True; RESTORE_DOWNLOAD_SUCCESS=1 |

Berkas bukti: bukti/UJI-02_<hostname>.txt (satu berkas per perangkat).


### Cuplikan bukti (UJI-02, MKK-HQ_AP-01)

```text
UJI-02 MKK-HQ_AP-01 snapshot_id=101 waktu=2026-12-27 09:34:11 WIB
sha256sum file unduhan = 5cf8571139740acc33b8dbed76e73c94d4286a42d4a03e661181d2420a0bda65
config_objects.object_sha256 = 5cf8571139740acc33b8dbed76e73c94d4286a42d4a03e661181d2420a0bda65
cocok = True
system_audit_logs RESTORE_DOWNLOAD_SUCCESS untuk snapshot 101: [["2671", "2026-12-27 02:34:04.524236+00", "INFO", "RESTORE_DOWNLOAD_SUCCESS"]]
```


## 4. UJI-03: Ciphertext diubah

**Tujuan dan cara.** Simpan objek asli, balik byte indeks ke-35 (^= 0xFF), unggah ke s3_key yang sama, unduh melalui API, lalu kembalikan objek asli dan unduh ulang.

**Hasil diharapkan.** HTTP 500 INTEGRITY_VERIFICATION_FAILED, CRYPTO_HMAC_INTEGRITY_TAMPER tercatat, tidak ada isi file diterima; setelah objek dikembalikan unduhan berhasil.

| Perangkat | Status | Hasil aktual |
| :--- | :--- | :--- |
| Access Point<br>MKK-HQ_AP-01 | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |
| Core Switch<br>MKK-HQ_Core | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |
| DMZ Switch<br>MKK-HQ_DMZ | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |
| Distribution Switch<br>MKK-HQ_DS-01 | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |
| Firewall<br>MKK-HQ_Firewall | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |
| Router<br>MKK-HQ_Router | **Lulus** | HTTP 500 INTEGRITY_VERIFICATION_FAILED; CRYPTO_HMAC_INTEGRITY_TAMPER=1; objek dikembalikan=True; unduh ulang HTTP 200 |

Berkas bukti: bukti/UJI-03_<hostname>.txt (satu berkas per perangkat).


### Cuplikan bukti (UJI-03, MKK-HQ_AP-01)

```text
UJI-03 MKK-HQ_AP-01 snapshot_id=101 s3_key=network-config/1/objects/e2116a008b7123565bd4f0027cbfd4ec8cd9ed120d49848f5231458cf15167cc_1798338840_fae4b751.text waktu=2026-12-27 09:34:17 WIB
SHA-256 objek sebelum diubah   = b2bba19b8eeeefcd9ab4b00ba45c43853d4e904d9fd5252d5c5d2e08e2cd7967
SHA-256 objek setelah diubah   = c9853839915efe44725fcbd01943a3019475903de11cfcaa5a205f1d9b9dd175
SHA-256 objek setelah dikembalikan = b2bba19b8eeeefcd9ab4b00ba45c43853d4e904d9fd5252d5c5d2e08e2cd7967
respons unduh saat diubah: HTTP 500 kode=INTEGRITY_VERIFICATION_FAILED ukuran=211 B
audit CRYPTO_HMAC_INTEGRITY_TAMPER (snapshot 101): 1
unduh ulang setelah dikembalikan: HTTP 200, sha cocok object_sha256 = True
```


## 5. UJI-04: Kunci salah

**Tujuan dan cara.** Ambil objek asli lalu panggil decrypt_payload_aes128(raw, "0" * 32) di container api.

**Hasil diharapkan.** IntegrityVerificationError tanpa keluaran plaintext. Uji Unlock dengan kata sandi salah dilakukan peneliti pada UI.

| Perangkat | Status | Hasil aktual |
| :--- | :--- | :--- |
| Access Point<br>MKK-HQ_AP-01 | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |
| Core Switch<br>MKK-HQ_Core | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |
| DMZ Switch<br>MKK-HQ_DMZ | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |
| Distribution Switch<br>MKK-HQ_DS-01 | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |
| Firewall<br>MKK-HQ_Firewall | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |
| Router<br>MKK-HQ_Router | **Lulus** | IntegrityVerificationError; panjang keluaran = 0 B |

Berkas bukti: bukti/UJI-04_<hostname>.txt (satu berkas per perangkat).


### Cuplikan bukti (UJI-04, MKK-HQ_AP-01)

```text
UJI-04 MKK-HQ_AP-01 snapshot_id=101 waktu=2026-12-27 09:34:18 WIB
decrypt_payload_aes128(raw, '0' * 32) di container api
hasil: IntegrityVerificationError; panjang keluaran = 0 B
```


## 6. UJI-06: SHA-256 tidak cocok

**Tujuan dan cara.** Catat config_objects.object_sha256, ganti satu karakter heksadesimal (dibatasi id objek dan repository uji), unduh, lalu kembalikan nilai asli dan unduh ulang.

**Hasil diharapkan.** HTTP 500 OBJECT_CHECKSUM_MISMATCH, log api memuat Checksum mismatch, tidak ada RESTORE_DOWNLOAD_SUCCESS baru; setelah nilai dikembalikan unduhan berhasil.

| Perangkat | Status | Hasil aktual |
| :--- | :--- | :--- |
| Access Point<br>MKK-HQ_AP-01 | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |
| Core Switch<br>MKK-HQ_Core | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |
| DMZ Switch<br>MKK-HQ_DMZ | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |
| Distribution Switch<br>MKK-HQ_DS-01 | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |
| Firewall<br>MKK-HQ_Firewall | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |
| Router<br>MKK-HQ_Router | **Lulus** | HTTP 500 OBJECT_CHECKSUM_MISMATCH; log 'Checksum mismatch'=1; RESTORE_DOWNLOAD_SUCCESS baru=0; nilai dikembalikan=True; unduh ulang HTTP 200 |

Berkas bukti: bukti/UJI-06_<hostname>.txt (satu berkas per perangkat).


### Cuplikan bukti (UJI-06, MKK-HQ_AP-01)

```text
UJI-06 MKK-HQ_AP-01 snapshot_id=101 config_objects.id=34 waktu=2026-12-27 09:34:20 WIB
object_sha256 asli    = 5cf8571139740acc33b8dbed76e73c94d4286a42d4a03e661181d2420a0bda65
object_sha256 diubah  = 5cf8571139740acc33b8dbed76e73c94d4286a42d4a03e661181d2420a0bda60
respons unduh: HTTP 500 kode=OBJECT_CHECKSUM_MISMATCH
cuplikan log api: ['Checksum mismatch for snapshot 101: expected 5cf857113974.., got 5cf857113974..']
RESTORE_DOWNLOAD_SUCCESS baru selama uji: 0
nilai dikembalikan = True; unduh ulang HTTP 200, sha cocok = True
```


## 7. Ukuran file

Perubahan ukuran = (ukuran objek S3 − ukuran file asli) ÷ ukuran file asli × 100. Nilai negatif berarti penghematan ruang. Ukuran dicatat dari Backup yang sama dengan UJI-01 pada setiap perangkat.

| Perangkat | File asli (B) | Hasil zlib (B) | Objek S3 (B) | Perubahan (%) | Objek awal (B) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Access Point<br>MKK-HQ_AP-01 | 6.151 | 1.699 | 1.743 | −71,66 | 6.151 |
| Core Switch<br>MKK-HQ_Core | 3.638 | 1.265 | 1.309 | −64,02 | 3.638 |
| DMZ Switch<br>MKK-HQ_DMZ | 2.718 | 804 | 848 | −68,80 | 2.718 |
| Distribution Switch<br>MKK-HQ_DS-01 | 3.369 | 845 | 889 | −73,61 | 3.369 |
| Firewall<br>MKK-HQ_Firewall | 43.004 | 8.090 | 8.134 | −81,09 | 42.780 |
| Router<br>MKK-HQ_Router | 45.170 | 8.379 | 8.423 | −81,35 | 45.170 |

![Grafik ukuran file asli, hasil zlib, dan objek S3 per perangkat](data/grafik/ukuran.png)


## 8. Waktu Backup dan Unduh

Waktu Backup = duration_ms pekerjaan (finished_at − started_at, ms), yaitu nilai yang ditampilkan aplikasi pada riwayat Backup; jeda antrean sebelum worker mulai bekerja tidak termasuk. Waktu Unduh = curl time_total pada sesi administrator yang sudah masuk (ms). Setiap nilai adalah rata-rata 20 putaran berhasil per perangkat dan versi; satu putaran pemanasan tidak dihitung. Perubahan waktu = (rata-rata penguatan − rata-rata awal) ÷ rata-rata awal × 100.

| Perangkat | Backup awal (ms) | Backup penguatan (ms) | Perubahan (%) | Unduh awal (ms) | Unduh penguatan (ms) | Perubahan (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Access Point | 3.104,35 | 3.372,00 | 8,62 | 59,93 | 193,76 | 223,34 |
| Core Switch | 3.322,50 | 3.566,95 | 7,36 | 58,04 | 193,79 | 233,88 |
| DMZ Switch | 4.358,30 | 4.604,50 | 5,65 | 69,62 | 205,12 | 194,63 |
| Distribution Switch | 3.493,40 | 3.883,90 | 11,18 | 55,01 | 192,41 | 249,76 |
| Firewall | 10.980,45 | 11.002,35 | 0,20 | 60,17 | 217,17 | 260,90 |
| Router | 3.049,30 | 3.300,65 | 8,24 | 57,66 | 191,99 | 232,97 |

Jumlah data per sel: 20 putaran berhasil.

![Grafik waktu Backup rata-rata versi awal dan penguatan](data/grafik/backup.png)

![Grafik waktu Unduh rata-rata versi awal dan penguatan](data/grafik/unduh.png)


### Pembanding: finished_at − created_at dan jeda antrean

Ukuran finished_at − created_at (dipakai pada hasil awal pengujian ini) sama dengan jeda antrean ditambah duration_ms. Ukuran ini tidak ditampilkan aplikasi, sehingga angkanya berbeda dari riwayat Backup. Jeda antrean (created_at sampai started_at) terjadi sebelum proses Backup dimulai.

| Perangkat | finished_at − created_at awal (ms) | finished_at − created_at penguatan (ms) | Perubahan (%) | Antrean awal (ms) | Antrean penguatan (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Access Point | 3.283,57 | 3.636,80 | 10,76 | 178,75 | 264,15 |
| Core Switch | 3.482,98 | 3.799,87 | 9,10 | 159,95 | 232,30 |
| DMZ Switch | 4.540,87 | 4.866,43 | 7,17 | 182,10 | 261,50 |
| Distribution Switch | 3.672,09 | 4.109,44 | 11,91 | 178,30 | 225,05 |
| Firewall | 11.163,03 | 11.220,64 | 0,52 | 182,15 | 217,75 |
| Router | 3.230,87 | 3.595,17 | 11,28 | 181,05 | 293,95 |


## 9. Contoh masukan dan keluaran tiap tahap (Tabel 4.5)

Masukan: file hasil unduhan MKK-HQ_AP-01 (6.151 byte) dan kunci uji kunci-uji-tabel45 (bukan kata sandi repository). Semua nilai dalam heksadesimal.

| Tahap | Contoh nilai |
| :--- | :--- |
| Masukan: file konfigurasi hasil unduhan | hasil unduhan MKK-HQ_AP-01 (stack 8081); ukuran 6.151 byte |
| SHA-256 file asli (object_sha256) | `5cf8571139740acc33b8dbed76e73c94d4286a42d4a03e661181d2420a0bda65` |
| Hasil kompresi zlib level 6 | 1.699 byte |
| Kunci uji | `kunci-uji-tabel45` |
| K_master = SHA-256(kunci uji)[0..15] | `d7e183a616561182a4c7cfae02bfb679` |
| Salt (byte 0 sampai 15 paket) | `5731c64ca6b46f119a8c92b004e01244` |
| IV (byte 16 sampai 27 paket) | `883bf4232f851a1f6a9705d0` |
| K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16) | `118e6b9e4e041be1cdbaeb4a054fe6b5` |
| 16 byte awal ciphertext | `541e6d3c724d0fbd8aca0099b08163c6` |
| Tag GCM (16 byte akhir paket) | `1bcd1cc4629d6351b6b352ef22d4a00c` |
| Ukuran paket (Salt + IV + CT + Tag) | 1.743 byte (= 1.699 + 44) |
| Hasil dekripsi sama dengan file asli | Ya |


## 10. Catatan


### Uji yang gagal atau diulang

- Tidak ada pekerjaan Backup atau Unduh yang gagal pada pengukuran waktu final.
- Percobaan pengukuran waktu pertama (pukul 09:37 WIB) dibuang. Urutan versi yang berganti tiap putaran membuat Backup versi yang sama berjalan berturut-turut dan ditolak dengan CONCURRENT_BACKUP (kunci perangkat belum dilepas). Skrip diubah menjadi urutan tetap awal lalu penguatan dan jeda minimal 3 detik antarpekerjaan versi yang sama; data percobaan itu disimpan pada data/waktu_percobaan_dibuang_0937.csv dan tidak dihitung.
- Satu Backup versi penguatan pada MKK-HQ_AP-01 (pekerjaan 0d7afcc6-ae1b-4b1d-91df-57144b683f10, snapshot 111, pukul 09:38:05 WIB) sedang berjalan ketika skrip percobaan pertama dihentikan. Pekerjaan itu selesai berhasil di server (duration_ms 3,4 detik) tetapi tidak tercatat pada CSV, sehingga tidak dihitung pada rata-rata; snapshot dan objeknya tetap ada pada repository uji.
- Seluruh uji terkontrol (UJI-01, 02, 03, 04, dan 06) lulus pada percobaan pertama untuk keenam perangkat; tidak ada uji yang diulang.


### Batasan pengukuran

- Waktu Backup (duration_ms) mencakup koneksi SSH ke perangkat, pengambilan konfigurasi, dan pengunggahan sejak worker mulai memproses; jeda antrean Celery tidak termasuk. Selisih antarversi dibaca sebagai dampak keseluruhan alur, bukan biaya enkripsi saja.
- Kedua versi berjalan pada server yang sama tetapi dengan kode yang berbeda (versi awal tanpa kompresi dan tanpa enkripsi), sehingga perbedaan kode selain enkripsi ikut memengaruhi selisih waktu.
- Waktu Unduh diukur dengan curl dari server itu sendiri ke Nginx lokal (127.0.0.1) pada sesi administrator yang sudah masuk; waktu jaringan klien tidak termasuk.
- Waktu Backup bergantung pada waktu respons perangkat jaringan dan beban perangkat saat pengukuran; nilai pada laporan hanya berlaku untuk kondisi ukur yang tercatat.
- Ukuran file dicatat dari satu Backup per perangkat (Backup pada UJI-01). Isi konfigurasi dapat berubah antar Backup, sehingga ukuran pada Backup lain dapat berbeda sedikit.


### Yang belum dilakukan dalam pengujian ini

- Uji Unlock dengan kata sandi repository yang salah (INVALID_REPO_PASSWORD) dilakukan peneliti melalui UI.
- Tangkapan layar tidak diambil; daftar layar yang dibutuhkan ada pada daftar-screenshot.md.
- UJI-05 (pengamatan 14 hari) tidak termasuk dalam pengujian ini.
- Cadangan basis data (pg_dump) tidak dibuat karena izin dari peneliti belum diberikan; perubahan nilai pada UJI-06 hanya satu kolom pada baris objek uji dan dikembalikan segera.


### Kondisi ukur

| Butir | Nilai |
| :--- | :--- |
| Tanggal | 27 Desember 2026 |
| Waktu pengujian (WIB) | UJI terkontrol mulai 2026-12-27 09:33:57; pengukuran waktu selesai 2026-12-27 10:02:05 |
| Versi penguatan (8081) | stack network-backup, commit 0c2dfe1 2026-12-26 21:18 WIB; berkas terlacak yang belum di-commit: 0; AES-128-GCM dengan kompresi zlib level 6, K_file dari PBKDF2-HMAC-SHA256 100.000 iterasi; tanpa deduplikasi |
| Versi awal (8082) | stack network-backup-old, commit 2e1c138 2026-12-26 21:17 WIB; berkas terlacak yang belum di-commit: 0; unggah tanpa kompresi dan tanpa enkripsi; tanpa deduplikasi |
| Server | ceph03; Intel(R) Core(TM) i7-10700 CPU @ 2.90GHz, 16 CPU logis, RAM 46,9 GiB; Ubuntu 24.04.4 LTS, kernel 6.8.0-155-generic; Docker version 29.3.0 |
| Python dan cryptography (container api 8081) | 3.12.15 50.0.2 |
| Endpoint S3 8081 | https://10.11.50.50:7443 (TLS aktif); bucket netbackup-testing |
| Endpoint S3 8082 | https://10.11.50.50:7443 (TLS aktif); bucket netbackup-old |
| Repository aktif saat uji | 8081: netbackup-testing; 8082: netbackup-old (diperiksa sebelum setiap Backup) |
| Jadwal Backup otomatis | Tidak ada yang aktif (8081: 0 perangkat terjadwal; 8082: 0 perangkat terjadwal) |
| Perangkat uji | Enam perangkat: MKK-HQ_AP-01, MKK-HQ_Core, MKK-HQ_DMZ, MKK-HQ_DS-01, MKK-HQ_Firewall, MKK-HQ_Router |
| Putaran waktu | 1 pemanasan (tidak dihitung) dan 20 putaran per perangkat, versi, dan operasi; jumlah data berhasil per sel: 20 |
| Urutan | Berurutan, tidak paralel; versi awal lalu penguatan pada setiap putaran; setiap Backup disusul Unduh snapshot yang baru dibuat |
| Alat ukur | Backup: duration_ms (finished_at − started_at) dari API backup-jobs, sama dengan yang ditampilkan aplikasi (ms). Unduh: curl -w %{time_total} (ms) |
| Beban server | Load average (1, 5, 15 menit) awal pengukuran: 2,07 1,46 1,13; akhir pengukuran: 0,70 1,11 1,16. Pada server yang sama berjalan layanan Ceph dan tumpukan NetBackup lain tanpa beban terjadwal dari NetBackup; tidak ada pengukuran lain yang dijalankan bersamaan. |
| Status Ceph | HEALTH_WARN 32 auth client entities with insecure key types; Monitors are configured to allow auth using insecure key types; Monitors are configured to allow creation of insecure key types |
| Kode yang berjalan | Kesesuaian kode yang berjalan dengan kode pada disk dibuktikan lewat perilaku: objek 8081 terenkripsi dan tidak ada deduplikasi, objek 8082 berupa teks tanpa enkripsi |

