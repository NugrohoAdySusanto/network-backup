"""Langkah 2: waktu Backup dan Unduh, 6 perangkat x 2 versi, 1 pemanasan + 20 putaran.

Selang-seling: pada setiap putaran versi awal (8082) dijalankan lebih dulu, lalu versi penguatan (8081).
Berurutan, tidak paralel. (Urutan yang berganti tiap putaran sempat dicoba, tetapi membuat Backup versi
yang sama berjalan berturut-turut dan ditolak CONCURRENT_BACKUP; percobaan itu dibuang dan disimpan di data/.)
Waktu Backup = finished_at - created_at (ms). Waktu Unduh = curl %{time_total} (ms).
Pekerjaan gagal tetap dicatat; putaran yang sama diulang sampai berhasil (batas 6 gagal berturut-turut).
Pemakaian: NB_USER=.. NB_PASS=.. python3 waktu.py [hostname ...]
"""
import csv
import os
import sys
import time

import nb_common as n

CSV = f"{n.HASIL}/waktu_mentah.csv"
COLS = ["waktu_wib", "versi", "hostname", "operasi", "putaran", "id", "ms", "status"]
VERSI = {"awal": "awal", "penguatan": "penguatan"}
N = 20
MAXFAIL = 6

targets = sys.argv[1:] or [d[1] for d in n.DEVICES]
new = not os.path.exists(CSV)
fh = open(CSV, "a", newline="", encoding="utf-8")
w = csv.writer(fh)
if new:
    w.writerow(COLS)
    fh.flush()


def done_rows():
    d = {}
    with open(CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] in ("SUCCESS_CHANGED", "SUCCESS_NO_CHANGE", "OK"):
                d[(r["hostname"], r["versi"], r["operasi"], int(r["putaran"]))] = True
    return d


sessions, born, last_end = {}, {}, {}


def get_sess(stack):
    if stack not in sessions or time.time() - born[stack] > 900:
        s = n.Session(stack)
        st, _ = s.login()
        assert st == 200, f"login {stack}: {st}"
        sessions[stack], born[stack] = s, time.time()
    return sessions[stack]


def rec(versi, host, op, put, ident, ms, status):
    w.writerow([n.wib_now(), versi, host, op, put, ident, f"{ms:.2f}" if ms is not None else "", status])
    fh.flush()


repos = {s: n.assert_repo(s) for s in ("penguatan", "awal")}
print("mulai", n.wib_now(), flush=True)
for jenis, host, dev_id, drv, ext in [d for d in n.DEVICES if d[1] in targets]:
    done = done_rows()
    for put in range(0, N + 1):
        order = ["awal", "penguatan"]   # urutan tetap A,P,A,P: tidak ada Backup berturut-turut pada versi yang sama
        for stack in order:
            if done.get((host, stack, "Backup", put)) and done.get((host, stack, "Unduh", put)):
                continue
            consecutive = 0
            while True:
                n.assert_repo(stack)          # aturan 2: repository aktif harus repository uji
                gap = 3.0 - (time.time() - last_end.get(stack, 0))
                if gap > 0:
                    time.sleep(gap)            # beri waktu kunci perangkat dilepas (di luar interval waktu terukur)
                sess = get_sess(stack)
                job = n.run_backup(sess, dev_id, poll=0.5)
                ok = job.get("state") in ("SUCCESS_CHANGED", "SUCCESS_NO_CHANGE")
                if not ok:
                    fail = job.get("failure") or {}
                    rec(stack, host, "Backup", put, job.get("job_id") or "", job.get("ms"),
                        "FAILED:" + str(fail.get("code") or job.get("http") or job.get("state")))
                    consecutive += 1
                    if consecutive >= MAXFAIL:
                        print("BERHENTI", host, stack, "gagal berturut-turut", flush=True)
                        break
                    time.sleep(2)
                    continue
                last_end[stack] = time.time()
                rec(stack, host, "Backup", put, job["job_id"], job["ms"], job["state"])
                snap = job["snapshot"]["id"]
                out = f"{n.WORK}/dl_{stack}.tmp"
                http, ms, size = n.curl_download(sess, snap, out)
                if http != 200:
                    rec(stack, host, "Unduh", put, snap, ms, f"FAILED:HTTP{http}")
                    consecutive += 1
                    if consecutive >= MAXFAIL:
                        break
                    continue
                rec(stack, host, "Unduh", put, snap, ms, "OK")
                break
    print("selesai", host, n.wib_now(), flush=True)
print("semua selesai", n.wib_now(), flush=True)
