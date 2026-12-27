"""Membuat Laporan_Pengujian_NetBackup.md dan data/laporan_model.json (masukan untuk skrip Word).

Isi dan angka sama dengan Laporan_Pengujian_NetBackup.pdf (data/uji_*.json, waktu_mentah.csv,
data/contoh_tahap.json, data/kondisi.json). Format angka mengikuti kebiasaan Indonesia
(titik ribuan, koma desimal). Hanya membaca data; tidak mengakses server.
"""
import csv
import json
import math
import os
import re

H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DEVICES = [("Access Point", "MKK-HQ_AP-01"), ("Core Switch", "MKK-HQ_Core"), ("DMZ Switch", "MKK-HQ_DMZ"),
           ("Distribution Switch", "MKK-HQ_DS-01"), ("Firewall", "MKK-HQ_Firewall"), ("Router", "MKK-HQ_Router")]
HOSTS = [h for _, h in DEVICES]
JENIS = dict((h, j) for j, h in DEVICES)
UJI = ["UJI-01", "UJI-02", "UJI-03", "UJI-04", "UJI-06"]
INFO = {
    "UJI-01": ("Objek terenkripsi di Ceph RGW",
               "Backup perangkat, baca objek mentah dari bucket uji, simpan hex 64 byte pertama, unduh file yang sama, hitung len(zlib.compress(file, 6)) + 44 dan bandingkan dengan ukuran objek. Satu objek versi awal dibaca sebagai pembanding.",
               "Teks konfigurasi tidak terbaca pada objek dan ukuran objek sama persis dengan len(zlib) + 44."),
    "UJI-02": ("Pemulihan file",
               "Unduh snapshot melalui API, hitung SHA-256 file hasil unduhan dan bandingkan dengan config_objects.object_sha256; periksa system_audit_logs.",
               "SHA-256 sama dan RESTORE_DOWNLOAD_SUCCESS tercatat."),
    "UJI-03": ("Ciphertext diubah",
               "Simpan objek asli, balik byte indeks ke-35 (^= 0xFF), unggah ke s3_key yang sama, unduh melalui API, lalu kembalikan objek asli dan unduh ulang.",
               "HTTP 500 INTEGRITY_VERIFICATION_FAILED, CRYPTO_HMAC_INTEGRITY_TAMPER tercatat, tidak ada isi file diterima; setelah objek dikembalikan unduhan berhasil."),
    "UJI-04": ("Kunci salah",
               "Ambil objek asli lalu panggil decrypt_payload_aes128(raw, \"0\" * 32) di container api.",
               "IntegrityVerificationError tanpa keluaran plaintext. Uji Unlock dengan kata sandi salah dilakukan peneliti pada UI."),
    "UJI-06": ("SHA-256 tidak cocok",
               "Catat config_objects.object_sha256, ganti satu karakter heksadesimal (dibatasi id objek dan repository uji), unduh, lalu kembalikan nilai asli dan unduh ulang.",
               "HTTP 500 OBJECT_CHECKSUM_MISMATCH, log api memuat Checksum mismatch, tidak ada RESTORE_DOWNLOAD_SUCCESS baru; setelah nilai dikembalikan unduhan berhasil."),
}

uji = {h: json.load(open(f"{H}/data/uji_{h}.json", encoding="utf-8")) for h in HOSTS}
contoh = json.load(open(f"{H}/data/contoh_tahap.json", encoding="utf-8"))
kond = json.load(open(f"{H}/data/kondisi.json", encoding="utf-8"))


def localize(t):
    """Angka desimal berformat Indonesia pada teks bebas; nomor versi (lebih dari satu titik) dan nama produk (GHz) tidak diubah."""
    t = re.sub(r"(?<![\w.])-(\d)", r"−\1", t) if "%" in t else t
    return re.sub(r"(?<![\d.])(\d+)\.(\d{1,2})(?!\d|\.\d|GHz)", r"\1,\2", t)


def deep(o):
    if isinstance(o, str):
        return localize(o)
    if isinstance(o, list):
        return [deep(x) for x in o]
    if isinstance(o, dict):
        return {k: deep(v) for k, v in o.items()}
    return o


kond = deep(kond)
rows = []
with open(f"{H}/waktu_mentah.csv", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        r["putaran"] = int(r["putaran"])
        r["ms"] = float(r["ms"]) if r["ms"] else None
        r["sd"] = float(r["selesai_dibuat_ms"]) if r.get("selesai_dibuat_ms") else None
        r["aq"] = float(r["antrean_ms"]) if r.get("antrean_ms") else None
        rows.append(r)


def counted(r):
    return r["putaran"] >= 1 and (r["status"].startswith("SUCCESS") or r["status"] == "OK") and r["ms"] is not None


def stat(h, v, op):
    x = [r["ms"] for r in rows if r["hostname"] == h and r["versi"] == v and r["operasi"] == op and counted(r)]
    return len(x), (math.fsum(x) / len(x) if x else None)


def alt(h, v, key):
    """Backup saja: 'sd' = finished_at - created_at, 'aq' = antrean (created_at sampai started_at)."""
    x = [r[key] for r in rows if r["hostname"] == h and r["versi"] == v and r["operasi"] == "Backup" and counted(r) and r[key] is not None]
    return math.fsum(x) / len(x)


def pct(new, old):
    return (new - old) / old * 100 if (new is not None and old) else None


def idn(x, d=2):
    """Format Indonesia: titik ribuan, koma desimal, minus sebenarnya."""
    if x is None:
        return "-"
    s = f"{abs(x):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 else "") + s


def iint(x):
    return "-" if x is None else f"{x:,}".replace(",", ".")


UK = {h: uji[h].get("ukuran") or {} for h in HOSTS}


def ukpct(h):
    u = UK[h]
    return pct(u.get("objek"), u.get("asli")) if u.get("objek") and u.get("asli") else None


tot = sum(1 for h in HOSTS for c in UJI if uji[h]["uji"][c]["status"] == "Lulus")
B = []  # blok model


def add(t, **kw):
    B.append(dict(type=t, **kw))


# ---------------------------------------------------------------- sampul
add("title", text="Laporan Pengujian NetBackup")
add("subtitle", text="Implementasi AES-128-GCM untuk file backup konfigurasi perangkat jaringan pada S3-compatible storage")
add("table", head=None, widths=[30, 70], rows=[["Tanggal pengujian", kond["tanggal"]], ["Server", kond["server_ringkas"]],
    ["Versi penguatan (diuji)", kond["versi_penguatan"]], ["Versi awal (pembanding)", kond["versi_awal"]],
    ["Bucket uji", kond["bucket"]], ["Waktu mulai dan selesai", kond["mulai_selesai"]]], firstcol=True)

# ---------------------------------------------------------------- 1. ringkasan
add("h1", text="1. Ringkasan")
add("p", text="Matriks status lima uji terkontrol pada enam perangkat (Lulus atau Gagal).")
head = ["Uji"] + [j for j, _ in DEVICES] + ["Jumlah"]
trs = []
for c in UJI:
    ln = sum(1 for h in HOSTS if uji[h]["uji"][c]["status"] == "Lulus")
    trs.append([c] + [uji[h]["uji"][c]["status"] for h in HOSTS] + [f"{ln} dari 6"])
add("table", head=head, widths=[10, 12, 12, 12, 17, 13, 12, 12], rows=trs, status=True)
add("h2", text="Temuan utama")
add("bullets", items=kond["temuan"])
add("p", text=f"Total: {tot} dari {len(HOSTS) * len(UJI)} hasil uji lulus.")

# ---------------------------------------------------------------- 2-6. UJI
for i, c in enumerate(UJI, start=2):
    add("h1", text=f"{i}. {c}: {INFO[c][0]}")
    add("labeled", label="Tujuan dan cara.", text=INFO[c][1])
    add("labeled", label="Hasil diharapkan.", text=INFO[c][2])
    trs = [[f"{JENIS[h]}\n{h}", uji[h]["uji"][c]["status"], uji[h]["uji"][c]["hasil"]] for h in HOSTS]
    add("table", head=["Perangkat", "Status", "Hasil aktual"], widths=[26, 12, 62], rows=trs, status=True)
    add("p", text=f"Berkas bukti: bukti/{c}_<hostname>.txt (satu berkas per perangkat).")
    add("h2", text=f"Cuplikan bukti ({c}, MKK-HQ_AP-01)")
    add("code", text=open(f"{H}/bukti/{c}_MKK-HQ_AP-01.txt", encoding="utf-8").read().strip())

# ---------------------------------------------------------------- 7. ukuran
add("h1", text="7. Ukuran file")
add("p", text="Perubahan ukuran = (ukuran objek S3 − ukuran file asli) ÷ ukuran file asli × 100. Nilai negatif berarti penghematan ruang. Ukuran dicatat dari Backup yang sama dengan UJI-01 pada setiap perangkat.")
trs = [[f"{j}\n{h}", iint(UK[h].get("asli")), iint(UK[h].get("zlib")), iint(UK[h].get("objek")), idn(ukpct(h)), iint(UK[h].get("objek_awal"))] for j, h in DEVICES]
add("table", head=["Perangkat", "File asli (B)", "Hasil zlib (B)", "Objek S3 (B)", "Perubahan (%)", "Objek awal (B)"],
    widths=[26, 15, 15, 15, 15, 14], rows=trs, num=True)
add("image", path="data/grafik/ukuran.png", alt="Grafik ukuran file asli, hasil zlib, dan objek S3 per perangkat", ratio=3.3 / 7.2)

# ---------------------------------------------------------------- 8. waktu
add("h1", text="8. Waktu Backup dan Unduh")
add("p", text="Waktu Backup = duration_ms pekerjaan (finished_at − started_at, ms), yaitu nilai yang ditampilkan aplikasi pada riwayat Backup; jeda antrean sebelum worker mulai bekerja tidak termasuk. Waktu Unduh = curl time_total pada sesi administrator yang sudah masuk (ms). Setiap nilai adalah rata-rata 20 putaran berhasil per perangkat dan versi; satu putaran pemanasan tidak dihitung. Perubahan waktu = (rata-rata penguatan − rata-rata awal) ÷ rata-rata awal × 100.")
trs = []
for j, h in DEVICES:
    ba, bp, ua, up = stat(h, "awal", "Backup")[1], stat(h, "penguatan", "Backup")[1], stat(h, "awal", "Unduh")[1], stat(h, "penguatan", "Unduh")[1]
    trs.append([j, idn(ba), idn(bp), idn(pct(bp, ba)), idn(ua), idn(up), idn(pct(up, ua))])
add("table", head=["Perangkat", "Backup awal (ms)", "Backup penguatan (ms)", "Perubahan (%)", "Unduh awal (ms)", "Unduh penguatan (ms)", "Perubahan (%)"],
    widths=[17, 14, 15, 13, 13, 15, 13], rows=trs, num=True)
ns = sorted(set(stat(h, v, o)[0] for h in HOSTS for v in ("awal", "penguatan") for o in ("Backup", "Unduh")))
add("p", text=f"Jumlah data per sel: {', '.join(str(x) for x in ns)} putaran berhasil.")
add("image", path="data/grafik/backup.png", alt="Grafik waktu Backup rata-rata versi awal dan penguatan", ratio=2.9 / 7.2)
add("image", path="data/grafik/unduh.png", alt="Grafik waktu Unduh rata-rata versi awal dan penguatan", ratio=2.9 / 7.2)
add("h2", text="Pembanding: finished_at − created_at dan jeda antrean")
add("p", text="Ukuran finished_at − created_at (dipakai pada hasil awal pengujian ini) sama dengan jeda antrean ditambah duration_ms. Ukuran ini tidak ditampilkan aplikasi, sehingga angkanya berbeda dari riwayat Backup. Jeda antrean (created_at sampai started_at) terjadi sebelum proses Backup dimulai.")
trs = []
for j, h in DEVICES:
    sa, sp = alt(h, "awal", "sd"), alt(h, "penguatan", "sd")
    trs.append([j, idn(sa), idn(sp), idn(pct(sp, sa)), idn(alt(h, "awal", "aq")), idn(alt(h, "penguatan", "aq"))])
add("table", head=["Perangkat", "finished_at − created_at awal (ms)", "finished_at − created_at penguatan (ms)", "Perubahan (%)", "Antrean awal (ms)", "Antrean penguatan (ms)"],
    widths=[17, 19, 20, 14, 15, 15], rows=trs, num=True)

# ---------------------------------------------------------------- 9. contoh
add("h1", text="9. Contoh masukan dan keluaran tiap tahap (Tabel 4.5)")
add("p", text=f"Masukan: file hasil unduhan MKK-HQ_AP-01 ({iint(contoh['ukuran_asli'])} byte) dan kunci uji {contoh['kunci_uji']} (bukan kata sandi repository). Semua nilai dalam heksadesimal.")
tahap = [
    ("Masukan: file konfigurasi hasil unduhan", f"{contoh['sumber']}; ukuran {iint(contoh['ukuran_asli'])} byte"),
    ("SHA-256 file asli (object_sha256)", contoh["object_sha256"]),
    ("Hasil kompresi zlib level 6", f"{iint(contoh['ukuran_zlib'])} byte"),
    ("Kunci uji", contoh["kunci_uji"]),
    ("K_master = SHA-256(kunci uji)[0..15]", contoh["k_master"]),
    ("Salt (byte 0 sampai 15 paket)", contoh["salt"]),
    ("IV (byte 16 sampai 27 paket)", contoh["iv"]),
    ("K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)", contoh["k_file"]),
    ("16 byte awal ciphertext", contoh["ciphertext_16_byte_awal"]),
    ("Tag GCM (16 byte akhir paket)", contoh["tag"]),
    ("Ukuran paket (Salt + IV + CT + Tag)", f"{iint(contoh['ukuran_paket'])} byte (= {iint(contoh['ukuran_zlib'])} + 44)"),
    ("Hasil dekripsi sama dengan file asli", "Ya" if contoh["dekripsi_sama_dengan_asli"] else "TIDAK"),
]
add("table", head=["Tahap", "Contoh nilai"], widths=[36, 64], rows=[list(t) for t in tahap], mono_col=1)

# ---------------------------------------------------------------- 10. catatan
add("h1", text="10. Catatan")
for sec, items in kond["catatan"]:
    add("h2", text=sec)
    add("bullets", items=items)
add("h2", text="Kondisi ukur")
add("table", head=["Butir", "Nilai"], widths=[28, 72], rows=[list(b) for b in kond["butir"]])

json.dump({"blocks": B}, open(f"{H}/data/laporan_model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- Markdown
def cell(t, mono=False):
    t = str(t).replace("|", "\\|").replace("\n", "<br>")
    return f"`{t}`" if mono and (re.fullmatch(r"[0-9a-f]{8,}", t) or t == contoh["kunci_uji"]) else t


out = []
for b in B:
    t = b["type"]
    if t == "title":
        out.append(f"# {b['text']}\n")
    elif t == "subtitle":
        out.append(f"*{b['text']}*\n")
    elif t == "h1":
        out.append(f"\n## {b['text']}\n")
    elif t == "h2":
        out.append(f"\n### {b['text']}\n")
    elif t == "p":
        out.append(b["text"] + "\n")
    elif t == "labeled":
        out.append(f"**{b['label']}** {b['text']}\n")
    elif t == "bullets":
        out.append("\n".join("- " + i for i in b["items"]) + "\n")
    elif t == "code":
        out.append("```text\n" + b["text"] + "\n```\n")
    elif t == "image":
        out.append(f"![{b['alt']}]({b['path']})\n")
    elif t == "table":
        head = b["head"] or ["Butir", "Nilai"]
        out.append("| " + " | ".join(head) + " |")
        out.append("|" + "|".join(" :--- " if i == 0 or not b.get("num") else " ---: " for i in range(len(head))) + "|")
        for r in b["rows"]:
            cs = []
            for i, c in enumerate(r):
                cs.append(cell(c, mono=(b.get("mono_col") == i)))
            if b.get("firstcol"):
                cs[0] = f"**{cs[0]}**"
            if b.get("status"):
                cs = [("**" + c + "**") if c in ("Lulus", "Gagal") else c for c in cs]
            out.append("| " + " | ".join(cs) + " |")
        out.append("")
open(f"{H}/Laporan_Pengujian_NetBackup.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("md ok;", len(B), "blok")
