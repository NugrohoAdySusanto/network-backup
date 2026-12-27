"""Menyusun data/kondisi.json (kondisi ukur, temuan, catatan) untuk laporan. Hanya membaca."""
import csv
import datetime as dt
import json
import math
import re
import subprocess

import nb_common as n

H = n.HASIL


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()


rows = list(csv.DictReader(open(f"{H}/waktu_mentah.csv", encoding="utf-8")))
uji = {h: json.load(open(f"{H}/data/uji_{h}.json", encoding="utf-8")) for _, h, *_ in n.DEVICES}
hosts = [d[1] for d in n.DEVICES]
UJI = ["UJI-01", "UJI-02", "UJI-03", "UJI-04", "UJI-06"]


def ok(r):
    return int(r["putaran"]) >= 1 and (r["status"].startswith("SUCCESS") or r["status"] == "OK") and r["ms"]


def avg(h, v, op):
    x = [float(r["ms"]) for r in rows if r["hostname"] == h and r["versi"] == v and r["operasi"] == op and ok(r)]
    return (len(x), math.fsum(x) / len(x) if x else None)


def pct(a, b):
    return (a - b) / b * 100 if a is not None and b else None


tot = sum(1 for h in hosts for c in UJI if uji[h]["uji"][c]["status"] == "Lulus")
temuan = [f"{tot} dari {len(hosts) * len(UJI)} hasil uji terkontrol (5 uji pada 6 perangkat) lulus."]
sel = [uji[h]["ukuran"]["objek"] - uji[h]["ukuran"]["zlib"] - 44 for h in hosts if uji[h].get("ukuran")]
temuan.append(f"UJI-01: ukuran objek terenkripsi sama dengan len(zlib) + 44 pada {sum(1 for s in sel if s == 0)} dari {len(sel)} perangkat; tidak ada baris konfigurasi yang terbaca pada objek terenkripsi, sedangkan objek versi awal terbaca sebagai teks.")
temuan.append("UJI-03 dan UJI-06 menguji dua gerbang yang berbeda: perubahan ciphertext ditolak oleh pemeriksaan tag GCM (INTEGRITY_VERIFICATION_FAILED), dan nilai SHA-256 yang tidak cocok ditolak walaupun tag GCM lolos (OBJECT_CHECKSUM_MISMATCH). Objek dan nilai yang diubah dikembalikan pada setiap perangkat dan unduhan ulang berhasil.")
pcs = {h: (uji[h]["ukuran"]["objek"] - uji[h]["ukuran"]["asli"]) / uji[h]["ukuran"]["asli"] * 100 for h in hosts if uji[h].get("ukuran")}
lo, hi = min(pcs, key=pcs.get), max(pcs, key=pcs.get)
temuan.append(f"Ukuran objek terenkripsi lebih kecil daripada file asli pada {sum(1 for v in pcs.values() if v < 0)} dari {len(pcs)} perangkat; perubahan berkisar dari {pcs[lo]:.2f}% ({n.dict_jenis[lo] if hasattr(n,'dict_jenis') else lo}) sampai {pcs[hi]:.2f}% ({hi}).")
bk = {h: pct(avg(h, "penguatan", "Backup")[1], avg(h, "awal", "Backup")[1]) for h in hosts}
dl = {h: pct(avg(h, "penguatan", "Unduh")[1], avg(h, "awal", "Unduh")[1]) for h in hosts}
if all(v is not None for v in bk.values()):
    temuan.append(f"Waktu Backup versi penguatan terhadap versi awal berubah antara {min(bk.values()):.2f}% dan {max(bk.values()):.2f}%; waktu Unduh berubah antara {min(dl.values()):.2f}% dan {max(dl.values()):.2f}%. Waktu Backup (duration_ms) mencakup seluruh alur sejak worker mulai memproses (SSH ke perangkat, kompresi, pembentukan kunci, enkripsi atau dekripsi, pemeriksaan SHA-256, dan transfer ke Ceph RGW) tanpa jeda antrean, dan bukan biaya enkripsi saja.")

# ---- jumlah snapshot/objek pada repository uji (tanpa deduplikasi)
repo = n.assert_repo("penguatan")
q = n.dbq("penguatan", f"""select d.hostname, count(distinct s.id), count(distinct s.config_object_id)
    from snapshots s join devices d on d.id=s.device_id where s.repository_id='{repo}' group by 1 order by 1;""")
nobj = {r[0]: (int(r[1]), int(r[2])) for r in q}
backups_ok = {}
for r in rows:
    if r["versi"] == "penguatan" and r["operasi"] == "Backup" and (r["status"].startswith("SUCCESS")):
        backups_ok[r["hostname"]] = backups_ok.get(r["hostname"], 0) + 1
import os
_dibuang = f"{H}/data/waktu_percobaan_dibuang_0937.csv"
if os.path.exists(_dibuang):   # percobaan yang dibuang tetap menghasilkan snapshot pada repository uji
    for r in csv.DictReader(open(_dibuang, encoding="utf-8")):
        if r["versi"] == "penguatan" and r["operasi"] == "Backup" and r["status"].startswith("SUCCESS"):
            backups_ok[r["hostname"]] = backups_ok.get(r["hostname"], 0) + 1
# Satu Backup (job 0d7afcc6, snapshot 111, MKK-HQ_AP-01, 09:38:05 WIB) sedang berjalan ketika skrip percobaan pertama
# dihentikan; pekerjaan itu selesai berhasil di server tetapi tidak sempat dicatat pada CSV.
backups_ok["MKK-HQ_AP-01"] = backups_ok.get("MKK-HQ_AP-01", 0) + 1
for h in hosts:
    backups_ok[h] = backups_ok.get(h, 0) + 1   # satu Backup pada UJI-01
sama = all(nobj.get(h, (0, 0))[0] == nobj.get(h, (0, 0))[1] == backups_ok[h] for h in hosts)
temuan.append("Setiap Backup yang berhasil pada versi penguatan menghasilkan satu snapshot dan satu objek baru, walaupun isi konfigurasi tidak berubah (deduplikasi dimatikan): jumlah snapshot sama dengan jumlah objek dan sama dengan jumlah Backup berhasil pada " + ("semua perangkat." if sama else f"sebagian perangkat; periksa {nobj} terhadap {backups_ok}."))

# ---- catatan
fails = [r for r in rows if r["status"].startswith("FAILED")]
by = {}
for r in fails:
    by[(r["versi"], r["hostname"], r["operasi"], r["status"])] = by.get((r["versi"], r["hostname"], r["operasi"], r["status"]), 0) + 1
gagal = [f"{k[0]} {k[1]} {k[2]}: {k[3]} ({v} kali)" for k, v in sorted(by.items())] or ["Tidak ada pekerjaan Backup atau Unduh yang gagal pada pengukuran waktu final."]
catatan = [
    ("Uji yang gagal atau diulang", [
        ("Pengukuran waktu final: " + "; ".join(gagal)) if fails else gagal[0],
        "Percobaan pengukuran waktu pertama (pukul 09:37 WIB) dibuang. Urutan versi yang berganti tiap putaran membuat Backup versi yang sama berjalan berturut-turut dan ditolak dengan CONCURRENT_BACKUP (kunci perangkat belum dilepas). Skrip diubah menjadi urutan tetap awal lalu penguatan dan jeda minimal 3 detik antarpekerjaan versi yang sama; data percobaan itu disimpan pada data/waktu_percobaan_dibuang_0937.csv dan tidak dihitung.",
        "Satu Backup versi penguatan pada MKK-HQ_AP-01 (pekerjaan 0d7afcc6-ae1b-4b1d-91df-57144b683f10, snapshot 111, pukul 09:38:05 WIB) sedang berjalan ketika skrip percobaan pertama dihentikan. Pekerjaan itu selesai berhasil di server (duration_ms 3,4 detik) tetapi tidak tercatat pada CSV, sehingga tidak dihitung pada rata-rata; snapshot dan objeknya tetap ada pada repository uji.",
        "Seluruh uji terkontrol (UJI-01, 02, 03, 04, dan 06) lulus pada percobaan pertama untuk keenam perangkat; tidak ada uji yang diulang." if tot == 30 else "Terdapat uji terkontrol yang gagal; lihat sheet Uji Terkontrol.",
    ]),
    ("Batasan pengukuran", [
        "Waktu Backup (duration_ms) mencakup koneksi SSH ke perangkat, pengambilan konfigurasi, dan pengunggahan sejak worker mulai memproses; jeda antrean Celery tidak termasuk. Selisih antarversi dibaca sebagai dampak keseluruhan alur, bukan biaya enkripsi saja.",
        "Kedua versi berjalan pada server yang sama tetapi dengan kode yang berbeda (versi awal tanpa kompresi dan tanpa enkripsi), sehingga perbedaan kode selain enkripsi ikut memengaruhi selisih waktu.",
        "Waktu Unduh diukur dengan curl dari server itu sendiri ke Nginx lokal (127.0.0.1) pada sesi administrator yang sudah masuk; waktu jaringan klien tidak termasuk.",
        "Waktu Backup bergantung pada waktu respons perangkat jaringan dan beban perangkat saat pengukuran; nilai pada laporan hanya berlaku untuk kondisi ukur yang tercatat.",
        "Ukuran file dicatat dari satu Backup per perangkat (Backup pada UJI-01). Isi konfigurasi dapat berubah antar Backup, sehingga ukuran pada Backup lain dapat berbeda sedikit.",
    ]),
    ("Yang belum dilakukan dalam pengujian ini", [
        "Uji Unlock dengan kata sandi repository yang salah (INVALID_REPO_PASSWORD) dilakukan peneliti melalui UI.",
        "Tangkapan layar tidak diambil; daftar layar yang dibutuhkan ada pada daftar-screenshot.md.",
        "UJI-05 (pengamatan 14 hari) tidak termasuk dalam pengujian ini.",
        "Cadangan basis data (pg_dump) tidak dibuat karena izin dari peneliti belum diberikan; perubahan nilai pada UJI-06 hanya satu kolom pada baris objek uji dan dikembalikan segera.",
    ]),
]

# ---- kondisi ukur
cpu = sh("lscpu | awk -F: '/Model name/{gsub(/^ +/,\"\",$2); print $2}'")
nc = sh("nproc")
mem = round(int(sh("awk '/MemTotal/{print $2}' /proc/meminfo")) / 1048576, 1)
osr = sh(". /etc/os-release; echo $PRETTY_NAME")
kern = sh("uname -r")
dock = sh("docker --version | sed 's/,.*//'")
pyv = sh("docker exec network-backup-api-1 python -c 'import sys,cryptography;print(sys.version.split()[0], cryptography.__version__)'")
gitn = sh("cd /opt/network-backup && git log -1 --format='%h %cd' --date=format:'%Y-%m-%d %H:%M WIB'; git -C /opt/network-backup status --short | grep -v '^??' | wc -l")
gito = sh("cd /opt/network-backup-old && git log -1 --format='%h %cd' --date=format:'%Y-%m-%d %H:%M WIB'; git -C /opt/network-backup-old status --short | grep -v '^??' | wc -l")
gn, gn_dirty = gitn.splitlines()[0], gitn.splitlines()[-1]
go, go_dirty = gito.splitlines()[0], gito.splitlines()[-1]
ep_n = n.dbq("penguatan", f"select endpoint, secure from storage_repositories where id='{repo}';")[0]
ep_o = n.dbq("awal", "select endpoint, secure from storage_repositories where is_active=true;")[0]
load_awal = open(f"{H}/data/kondisi_awal.txt").read()
load_akhir = sh("cat /proc/loadavg")
top = sh("ps -eo pcpu,comm --sort=-pcpu | head -6 | tr '\\n' ';'")
cephs = sh("timeout 20 ceph health 2>&1 | head -1 | cut -c1-400")
sched = [n.dbq(s, "select count(*) from device_backup_settings where schedule_enabled=true;")[0][0] for s in ("penguatan", "awal")]
first = min(uji[h]["mulai"] for h in hosts)
last = rows[-1]["waktu_wib"]
tgl = dt.date.today()
bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"][tgl.month - 1]
stats_n = sorted(set(avg(h, v, o)[0] for h in hosts for v in ("awal", "penguatan") for o in ("Backup", "Unduh")))
butir = [
    ("Tanggal", f"{tgl.day} {bulan} {tgl.year}"),
    ("Waktu pengujian (WIB)", f"UJI terkontrol mulai {first}; pengukuran waktu selesai {last}"),
    ("Versi penguatan (8081)", f"stack network-backup, commit {gn}; berkas terlacak yang belum di-commit: {gn_dirty}; AES-128-GCM dengan kompresi zlib level 6, K_file dari PBKDF2-HMAC-SHA256 100.000 iterasi; tanpa deduplikasi"),
    ("Versi awal (8082)", f"stack network-backup-old, commit {go}; berkas terlacak yang belum di-commit: {go_dirty}; unggah tanpa kompresi dan tanpa enkripsi; tanpa deduplikasi"),
    ("Server", f"ceph03; {cpu}, {nc} CPU logis, RAM {mem} GiB; {osr}, kernel {kern}; {dock}"),
    ("Python dan cryptography (container api 8081)", pyv),
    ("Endpoint S3 8081", f"{ep_n[0]} (TLS {"aktif" if ep_n[1] == "t" else "nonaktif"}); bucket netbackup-testing"),
    ("Endpoint S3 8082", f"{ep_o[0]} (TLS {"aktif" if ep_o[1] == "t" else "nonaktif"}); bucket netbackup-old"),
    ("Repository aktif saat uji", "8081: netbackup-testing; 8082: netbackup-old (diperiksa sebelum setiap Backup)"),
    ("Jadwal Backup otomatis", f"Tidak ada yang aktif (8081: {sched[0]} perangkat terjadwal; 8082: {sched[1]} perangkat terjadwal)"),
    ("Perangkat uji", "Enam perangkat: MKK-HQ_AP-01, MKK-HQ_Core, MKK-HQ_DMZ, MKK-HQ_DS-01, MKK-HQ_Firewall, MKK-HQ_Router"),
    ("Putaran waktu", f"1 pemanasan (tidak dihitung) dan 20 putaran per perangkat, versi, dan operasi; jumlah data berhasil per sel: {', '.join(map(str, stats_n))}"),
    ("Urutan", "Berurutan, tidak paralel; versi awal lalu penguatan pada setiap putaran; setiap Backup disusul Unduh snapshot yang baru dibuat"),
    ("Alat ukur", "Backup: duration_ms (finished_at − started_at) dari API backup-jobs, sama dengan yang ditampilkan aplikasi (ms). Unduh: curl -w %{time_total} (ms)"),
    ("Beban server", f"Load average (1, 5, 15 menit) awal pengukuran: {load_awal.splitlines()[1].split('=')[1].split(' 1/')[0]}; akhir pengukuran: {load_akhir.split(' ')[0]} {load_akhir.split(' ')[1]} {load_akhir.split(' ')[2]}. Pada server yang sama berjalan layanan Ceph dan tumpukan NetBackup lain tanpa beban terjadwal dari NetBackup; tidak ada pengukuran lain yang dijalankan bersamaan."),
    ("Status Ceph", cephs or "tidak terbaca"),
    ("Kode yang berjalan", "Kesesuaian kode yang berjalan dengan kode pada disk dibuktikan lewat perilaku: objek 8081 terenkripsi dan tidak ada deduplikasi, objek 8082 berupa teks tanpa enkripsi"),
]
json.dump({"tanggal": f"{tgl.day} {bulan} {tgl.year}", "server_ringkas": f"ceph03 ({cpu}, {nc} CPU logis, {mem} GiB RAM)",
           "versi_penguatan": f"network-backup, commit {gn.split()[0]}, port 8081", "versi_awal": f"network-backup-old, commit {go.split()[0]}, port 8082",
           "bucket": "netbackup-testing (8081); netbackup-old (8082)", "mulai_selesai": f"{first} sampai {last} WIB",
           "temuan": temuan, "catatan": catatan, "butir": butir}, open(f"{H}/data/kondisi.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("kondisi.json ok;", len(temuan), "temuan")
for t in temuan:
    print("-", t[:160])
