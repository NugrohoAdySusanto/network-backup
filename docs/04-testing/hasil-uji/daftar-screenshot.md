# Daftar Tangkapan Layar yang Perlu Diambil

Ambil semua tangkapan layar dari aplikasi pada port 8081 dengan repository aktif `netbackup-testing` terlihat pada layar. Pengujian tidak mengambil tangkapan layar sendiri.

| No | Layar | Isi yang harus terlihat | Perangkat | Dipakai untuk |
|---|---|---|---|---|
| 1 | S3 Storage Management | Repository aktif `netbackup-testing`, status terinisialisasi | Tidak ada | Bukti kondisi ukur dan aturan 2 pada brief |
| 2 | Initialize Repository | Layar inisialisasi repository (kata sandi disamarkan) | Tidak ada | Tabel 4.x implementasi inisialisasi |
| 3 | Unlock Repository | Layar Unlock dengan kata sandi benar (kata sandi disamarkan) | Tidak ada | Implementasi Unlock |
| 4 | Unlock ditolak | Pesan galat `INVALID_REPO_PASSWORD` setelah kata sandi salah dimasukkan | Tidak ada | Uji kunci salah pada UI (pelengkap UJI-04); dilakukan peneliti sendiri |
| 5 | Backup History & Logs | Daftar pekerjaan Backup `MKK-HQ_AP-01` berstatus berhasil, ukuran, dan `content_sha256` | `MKK-HQ_AP-01` | Hasil UJI-01 |
| 6 | Download Archives | Daftar snapshot `MKK-HQ_AP-01` dengan tombol Download | `MKK-HQ_AP-01` | Hasil UJI-02 |
| 7 | Galat UJI-03 | Pesan `INTEGRITY_VERIFICATION_FAILED` pada unduhan ketika objek diubah | `MKK-HQ_AP-01` | Hasil UJI-03 (perangkat lain dibuktikan lewat log pada `bukti/`) |
| 8 | Galat UJI-06 | Pesan `OBJECT_CHECKSUM_MISMATCH` pada unduhan ketika `object_sha256` diubah | `MKK-HQ_AP-01` | Hasil UJI-06 (perangkat lain dibuktikan lewat log pada `bukti/`) |
| 9 | Audit & Security Logs | Kejadian `RESTORE_DOWNLOAD_SUCCESS` dan `CRYPTO_HMAC_INTEGRITY_TAMPER` pada hari pengujian | Tidak ada | UJI-02 dan UJI-03 |

Catatan: objek dan nilai basis data yang diubah pada UJI-03 dan UJI-06 sudah dikembalikan. Untuk mengulang tampilan galat, uji harus dijalankan ulang (`skrip/uji_terkontrol.py`).
