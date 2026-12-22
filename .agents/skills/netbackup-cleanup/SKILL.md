---
name: netbackup-cleanup
description: Audit dan rapikan kode proyek NetBackup secara bertahap dengan menjaga perilaku operasional dan memakai dokumen pengujian kriptografi yang ditentukan pengguna.
---

# Perapihan kode NetBackup

Gunakan untuk audit dan refactoring di `/opt/network-backup`, bukan untuk redesign tampilan atau perubahan fitur. Ikuti permintaan pengguna dan instruksi proyek; pertahankan perubahan Git yang sudah ada.

## Pemetaan

Baca README, `DESIGN.MD` jika menyentuh frontend, konfigurasi deployment, dependency, entry point dan modul yang terkena dampak. Frontend statis berada di `frontend/index.html`, `frontend/css/`, dan `frontend/js/`; backend FastAPI di `backend/app/`, dengan service, API, worker Celery, driver, penyimpanan dan kriptografi terpisah. Telusuri pemanggil, transaksi dan aliran data sebelum mengubah fungsi. Gunakan `.agents/skills/ponytail-audit` untuk audit dan `ponytail-review` untuk review bila relevan; baca instruksinya saat digunakan.

Mulai dari masalah yang dapat dibuktikan: duplikasi yang harus berubah bersama, kode tidak terpakai yang sudah diperiksa seluruh referensinya, fungsi dengan tanggung jawab berbeda, atau penanganan error yang menghasilkan perilaku salah. Panjang file dan `except Exception` adalah petunjuk untuk penyelidikan, bukan bukti cacat. Sertakan lokasi, skenario dan dampak dalam temuan; jangan mengklaim audit menyeluruh jika hanya sebagian yang ditelusuri.

## Perubahan

Kerjakan unit kecil yang dapat ditinjau. Pertahankan API, hak akses, skema, perilaku job, lock, retensi, format data, handling error dan UI kecuali pengguna meminta sebaliknya. Jangan menghapus kode yang mungkin digunakan secara dinamis tanpa memeriksa rute, konfigurasi, registri dan pemanggil. Hindari dependency dan abstraksi baru yang tidak perlu. Rahasia, file `.env`, konfigurasi aktual, snapshot dan storage produksi tidak boleh diungkap atau diubah sebagai efek perapihan.

Area risiko tinggi mencakup `backend/app/crypto/`, `services/backup_execution_service.py`, `services/storage_repository_service.py`, `services/s3_service.py`, autentikasi dan worker. Jangan mengubah algoritma, format payload atau urutan transaksi hanya demi kerapian. Jika tidak ada cara memverifikasi perubahan secara memadai dalam cakupan pengujian yang disetujui, laporkan keterbatasannya dan tunda perubahan berisiko.

## Pengujian yang disepakati

Untuk pekerjaan ini, rujukan pengujian adalah `docs/03-design/komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md`, khususnya bagian 8: latensi, ukuran, CPU, perubahan ciphertext, kunci salah dan monitoring 14 hari. Periksa kesesuaian skrip `backend/app/cli/benchmark_crypto_test.py` dengan prosedur sebelum menjalankannya; gunakan lingkungan uji terkendali dan data aman. Laporkan pengukuran, kondisi dan keterbatasannya; jangan mengubah hasil contoh menjadi hasil aktual.

Monitoring produksi selama 14 hari bukan tes lokal instan. Jangan mempublikasikan, mengubah atau mengganggu sistem produksi untuk menjalankannya tanpa instruksi dan otorisasi yang sesuai. Data log saja tidak membuktikan tidak adanya kebocoran atau bahwa seluruh serangan tertangkap. Ambang performa dan kompresi bergantung pada input serta lingkungan; laporkan hasil dan metode tanpa klaim universal.

Pengujian kriptografi ini tidak mencakup seluruh alur UI, API, RBAC atau job. Jangan menyatakan seluruh aplikasi aman atau bebas regresi berdasarkan pengujian tersebut. Jika perapihan di luar cakupannya memerlukan verifikasi tambahan, jelaskan batas tersebut dan jangan diam-diam memperluas acuan pengujian yang ditetapkan pengguna.

## Pelaporan

Sampaikan temuan yang dibuktikan, perubahan yang dilakukan, metode dan hasil pengujian aktual, bagian yang belum ditinjau, serta risiko yang tersisa. Jangan menyebut proyek sepenuhnya clean hanya karena tidak ditemukan masalah dalam pemeriksaan terbatas.
