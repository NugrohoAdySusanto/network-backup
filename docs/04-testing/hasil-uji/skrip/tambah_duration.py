"""Ganti ukuran waktu Backup pada waktu_mentah.csv menjadi duration_ms (finished_at - started_at).

Alasan: antarmuka NetBackup menampilkan duration_ms; finished_at - created_at memuat jeda antrean
(created_at sampai started_at) sehingga angkanya berbeda dari yang tampak pada aplikasi.

Perubahan pada waktu_mentah.csv:
  ms                 Backup: duration_ms (dipakai laporan).  Unduh: curl time_total (tidak berubah).
  selesai_dibuat_ms  Backup: nilai lama finished_at - created_at (ms), disimpan untuk penelusuran.
  antrean_ms         Backup: started_at - created_at (ms).
Salinan berkas sebelum perubahan: data/waktu_mentah_sebelum_duration_ms.csv.
Hanya membaca baris backup_jobs pada repository uji (SELECT); tidak ada yang diubah di basis data.
Aman dijalankan ulang: bila kolom selesai_dibuat_ms sudah ada, berkas tidak diubah lagi.
"""
import csv
import os
import re
import shutil

import nb_common as n

SRC = f"{n.HASIL}/waktu_mentah.csv"
BAK = f"{n.HASIL}/data/waktu_mentah_sebelum_duration_ms.csv"
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

with open(SRC, encoding="utf-8", newline="") as fh:
    rd = csv.DictReader(fh)
    cols = list(rd.fieldnames)
    rows = list(rd)
if "selesai_dibuat_ms" in cols:
    print("sudah diubah sebelumnya; tidak ada yang dilakukan")
    raise SystemExit(0)

shutil.copyfile(SRC, BAK)
ids = {"awal": [], "penguatan": []}
for r in rows:
    if r["operasi"] == "Backup" and UUID.match(r["id"]) and r["status"].startswith("SUCCESS"):
        ids[r["versi"]].append(r["id"])

info = {}
for stack, lst in ids.items():
    if not lst:
        continue
    n.assert_repo(stack)   # hanya pekerjaan pada repository uji
    sql = ("select id, duration_ms, round(extract(epoch from (started_at - created_at)) * 1000), "
           "round(extract(epoch from (finished_at - created_at)) * 1000) from backup_jobs where id in ("
           + ",".join("'" + i + "'" for i in lst) + ");")
    for jid, dur, antre, total in n.dbq(stack, sql):
        info[jid] = (float(dur), float(antre), float(total))

hilang = [i for lst in ids.values() for i in lst if i not in info]
assert not hilang, f"job tidak ditemukan di basis data: {hilang[:3]}"

out_cols = cols + ["selesai_dibuat_ms", "antrean_ms"]
sama = 0
for r in rows:
    r["selesai_dibuat_ms"], r["antrean_ms"] = "", ""
    if r["id"] in info:
        dur, antre, total = info[r["id"]]
        # nilai lama harus sama (dibulatkan ke ms) dengan finished_at - created_at dari basis data
        assert abs(float(r["ms"]) - total) < 1.0, (r["id"], r["ms"], total)
        sama += 1
        r["selesai_dibuat_ms"] = r["ms"]
        r["antrean_ms"] = f"{antre:.2f}"
        r["ms"] = f"{dur:.2f}"
tmp = SRC + ".tmp"
with open(tmp, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=out_cols)
    w.writeheader()
    w.writerows(rows)
os.replace(tmp, SRC)
print(f"{sama} baris Backup diperbarui; salinan lama: {BAK}")
