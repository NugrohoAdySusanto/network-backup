"""Pembuat laporan: Laporan_Pengujian_NetBackup.xlsx dan .pdf dari data hasil pengujian.

Masukan : data/uji_*.json, waktu_mentah.csv, data/contoh_tahap.json, data/kondisi.json
Keluaran: Laporan_Pengujian_NetBackup.xlsx, Laporan_Pengujian_NetBackup.pdf
Angka pada PDF dihitung dari data yang sama dengan rumus pada Excel (nilai tersimpan Excel = nilai PDF).
Dijalankan dengan Python yang memiliki xlsxwriter, reportlab, dan matplotlib.
"""
import csv
import json
import math
import os
import re
import sys

import xlsxwriter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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

# ----------------------------------------------------------------------------- data
uji = {h: json.load(open(f"{H}/data/uji_{h}.json", encoding="utf-8")) for h in HOSTS}
contoh = json.load(open(f"{H}/data/contoh_tahap.json", encoding="utf-8"))
kond = json.load(open(f"{H}/data/kondisi.json", encoding="utf-8"))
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


def vals(host, versi, op):
    return [r["ms"] for r in rows if r["hostname"] == host and r["versi"] == versi and r["operasi"] == op and counted(r)]


def vals_alt(host, versi, key):
    """Backup saja: key 'sd' (finished_at - created_at) atau 'aq' (antrean created_at - started_at)."""
    return [r[key] for r in rows if r["hostname"] == host and r["versi"] == versi and r["operasi"] == "Backup" and counted(r) and r[key] is not None]


def mean(v):
    return math.fsum(v) / len(v) if v else None


def pct(new, old):
    return (new - old) / old * 100 if (new is not None and old) else None


STAT = {}
for h in HOSTS:
    for v in ("awal", "penguatan"):
        for op in ("Backup", "Unduh"):
            x = vals(h, v, op)
            STAT[(h, v, op)] = (len(x), mean(x))
ALT = {(h, v, k): mean(vals_alt(h, v, k)) for h in HOSTS for v in ("awal", "penguatan") for k in ("sd", "aq")}
UK = {h: uji[h].get("ukuran") or {} for h in HOSTS}


def fnum(x, d=2):
    return "-" if x is None else f"{x:,.{d}f}"


def fint(x):
    return "-" if x is None else f"{x:,}"


def ukpct(h):
    u = UK[h]
    return pct(u.get("objek"), u.get("asli")) if u.get("objek") and u.get("asli") else None


# ----------------------------------------------------------------------------- Excel
XL = f"{H}/Laporan_Pengujian_NetBackup.xlsx"
wb = xlsxwriter.Workbook(XL)
f_h = wb.add_format({"bold": True, "bg_color": "#1F3864", "font_color": "#FFFFFF", "border": 1, "text_wrap": True, "valign": "vcenter"})
f_t = wb.add_format({"text_wrap": True, "valign": "top", "border": 1})
f_n = wb.add_format({"num_format": "#,##0", "border": 1, "valign": "top"})
f_d = wb.add_format({"num_format": "#,##0.00", "border": 1, "valign": "top"})
f_ok = wb.add_format({"bg_color": "#C6EFCE", "font_color": "#006100", "border": 1, "valign": "top", "align": "center"})
f_bad = wb.add_format({"bg_color": "#FFC7CE", "font_color": "#9C0006", "border": 1, "valign": "top", "align": "center"})
f_mono = wb.add_format({"font_name": "Consolas", "text_wrap": True, "valign": "top", "border": 1})


def status_fmt(s):
    return f_ok if s == "Lulus" else f_bad


def header(ws, r, labels, widths=None):
    for c, l in enumerate(labels):
        ws.write(r, c, l, f_h)
    if widths:
        for c, w in enumerate(widths):
            ws.set_column(c, c, w)
    ws.freeze_panes(r + 1, 0)


# --- urutan sheet sesuai brief
_sh = {nm: wb.add_worksheet(nm) for nm in ["Ringkasan", "Uji Terkontrol", "Ukuran File", "Waktu", "Contoh Tahap", "Data Mentah", "Kondisi Ukur"]}

# --- Ringkasan
ws = _sh["Ringkasan"]
header(ws, 0, ["Uji"] + [f"{j}\n{h}" for j, h in DEVICES] + ["Jumlah lulus (dari 6)", "Catatan"], [26, 17, 17, 17, 17, 17, 17, 14, 60])
ws.set_row(0, 48)
for i, code in enumerate(UJI, start=1):
    ws.write(i, 0, f"{code} {INFO[code][0]}", f_t)
    for c, h in enumerate(HOSTS, start=1):
        s = uji[h]["uji"][code]["status"]
        ws.write(i, c, s, status_fmt(s))
    lulus = sum(1 for h in HOSTS if uji[h]["uji"][code]["status"] == "Lulus")
    ws.write_formula(i, 7, f'=COUNTIF(B{i+1}:G{i+1},"Lulus")', f_n, lulus)
    ws.write(i, 8, INFO[code][2], f_t)
    ws.set_row(i, 62)

# --- Uji Terkontrol
ws = _sh["Uji Terkontrol"]
header(ws, 0, ["ID", "Hostname", "Cara", "Hasil diharapkan", "Hasil aktual", "Status", "Nomor bukti", "Waktu (WIB)"], [9, 18, 52, 44, 60, 10, 26, 20])
r = 1
for code in UJI:
    for h in HOSTS:
        x = uji[h]["uji"][code]
        ws.write(r, 0, code, f_t); ws.write(r, 1, h, f_t); ws.write(r, 2, INFO[code][1], f_t)
        ws.write(r, 3, INFO[code][2], f_t); ws.write(r, 4, x["hasil"], f_t)
        ws.write(r, 5, x["status"], status_fmt(x["status"])); ws.write(r, 6, x.get("bukti", ""), f_t)
        ws.write(r, 7, uji[h].get("selesai", ""), f_t)
        ws.set_row(r, 92)
        r += 1

# --- Data Mentah (dipakai rumus)
wd = _sh["Data Mentah"]
header(wd, 0, ["waktu_wib", "versi", "hostname", "operasi", "putaran", "job_id / snapshot_id", "ms (dipakai laporan: Backup = duration_ms, Unduh = curl)", "status", "dihitung",
               "Backup: finished_at − created_at (ms)", "Backup: antrean created_at → started_at (ms)"],
       [20, 11, 18, 9, 9, 40, 22, 22, 10, 20, 22])
wd.set_row(0, 62)
for i, rr in enumerate(rows, start=1):
    wd.write(i, 0, rr["waktu_wib"]); wd.write(i, 1, rr["versi"]); wd.write(i, 2, rr["hostname"]); wd.write(i, 3, rr["operasi"])
    wd.write_number(i, 4, rr["putaran"]); wd.write(i, 5, rr["id"])
    if rr["ms"] is not None:
        wd.write_number(i, 6, rr["ms"], f_d)
    wd.write(i, 7, rr["status"])
    if rr["sd"] is not None:
        wd.write_number(i, 9, rr["sd"], f_d)
    if rr["aq"] is not None:
        wd.write_number(i, 10, rr["aq"], f_d)
    wd.write_formula(i, 8, f'=IF(AND(E{i+1}>=1,OR(LEFT(H{i+1},7)="SUCCESS",H{i+1}="OK"),ISNUMBER(G{i+1})),1,0)', None, 1 if counted(rr) else 0)
NR = len(rows) + 1

# --- Waktu
ws = _sh["Waktu"]
header(ws, 0, ["Jenis perangkat", "Hostname", "Backup awal (ms)", "Backup penguatan (ms)", "Unduh awal (ms)", "Unduh penguatan (ms)",
               "Perubahan Backup (%)", "Perubahan Unduh (%)", "n Backup awal", "n Backup penguatan", "n Unduh awal", "n Unduh penguatan"],
       [20, 18, 16, 18, 16, 18, 16, 16, 11, 14, 11, 14])
ws.set_row(0, 34)
D = "'Data Mentah'!"


def avgifs(r, col, versi, op):
    return (f'=AVERAGEIFS({D}$G$2:$G${NR},{D}$B$2:$B${NR},"{versi}",{D}$C$2:$C${NR},$B{r},'
            f'{D}$D$2:$D${NR},"{op}",{D}$I$2:$I${NR},1)')


def cnt(r, versi, op):
    return (f'=COUNTIFS({D}$B$2:$B${NR},"{versi}",{D}$C$2:$C${NR},$B{r},{D}$D$2:$D${NR},"{op}",{D}$I$2:$I${NR},1)')


for i, (j, h) in enumerate(DEVICES, start=1):
    r1 = i + 1
    ws.write(i, 0, j, f_t); ws.write(i, 1, h, f_t)
    ws.write_formula(i, 2, avgifs(r1, "C", "awal", "Backup"), f_d, STAT[(h, "awal", "Backup")][1])
    ws.write_formula(i, 3, avgifs(r1, "D", "penguatan", "Backup"), f_d, STAT[(h, "penguatan", "Backup")][1])
    ws.write_formula(i, 4, avgifs(r1, "E", "awal", "Unduh"), f_d, STAT[(h, "awal", "Unduh")][1])
    ws.write_formula(i, 5, avgifs(r1, "F", "penguatan", "Unduh"), f_d, STAT[(h, "penguatan", "Unduh")][1])
    ws.write_formula(i, 6, f"=(D{r1}-C{r1})/C{r1}*100", f_d, pct(STAT[(h, "penguatan", "Backup")][1], STAT[(h, "awal", "Backup")][1]))
    ws.write_formula(i, 7, f"=(F{r1}-E{r1})/E{r1}*100", f_d, pct(STAT[(h, "penguatan", "Unduh")][1], STAT[(h, "awal", "Unduh")][1]))
    for c, (v, op) in enumerate([("awal", "Backup"), ("penguatan", "Backup"), ("awal", "Unduh"), ("penguatan", "Unduh")], start=8):
        ws.write_formula(i, c, cnt(r1, v, op), f_n, STAT[(h, v, op)][0])
ws.write(8, 0, "Waktu Backup = duration_ms pekerjaan (finished_at − started_at), sama dengan yang ditampilkan aplikasi. Rata-rata Backup dan Unduh dihitung dari putaran 1 sampai 20 yang berhasil; putaran 0 (pemanasan) dan pekerjaan gagal tidak dihitung.", f_t)

# pembanding: ukuran waktu Backup lain dan jeda antrean (kolom J dan K pada Data Mentah)
header(ws, 10, ["Jenis perangkat", "Hostname", "Backup awal: finished_at − created_at (ms)", "Backup penguatan: finished_at − created_at (ms)",
                "Antrean awal (ms)", "Antrean penguatan (ms)", "Perubahan finished_at − created_at (%)", "Selisih antrean penguatan − awal (ms)"],
       [20, 18, 16, 18, 16, 18, 16, 16])
ws.set_row(10, 62)


def avgifs_alt(r, col, versi):
    return (f'=AVERAGEIFS({D}${col}$2:${col}${NR},{D}$B$2:$B${NR},"{versi}",{D}$C$2:$C${NR},$B{r},'
            f'{D}$D$2:$D${NR},"Backup",{D}$I$2:$I${NR},1)')


for i, (j, h) in enumerate(DEVICES, start=11):
    r1 = i + 1
    ws.write(i, 0, j, f_t); ws.write(i, 1, h, f_t)
    ws.write_formula(i, 2, avgifs_alt(r1, "J", "awal"), f_d, ALT[(h, "awal", "sd")])
    ws.write_formula(i, 3, avgifs_alt(r1, "J", "penguatan"), f_d, ALT[(h, "penguatan", "sd")])
    ws.write_formula(i, 4, avgifs_alt(r1, "K", "awal"), f_d, ALT[(h, "awal", "aq")])
    ws.write_formula(i, 5, avgifs_alt(r1, "K", "penguatan"), f_d, ALT[(h, "penguatan", "aq")])
    ws.write_formula(i, 6, f"=(D{r1}-C{r1})/C{r1}*100", f_d, pct(ALT[(h, "penguatan", "sd")], ALT[(h, "awal", "sd")]))
    ws.write_formula(i, 7, f"=F{r1}-E{r1}", f_d, ALT[(h, "penguatan", "aq")] - ALT[(h, "awal", "aq")])
ws.write(18, 0, "finished_at − created_at = jeda antrean + duration_ms. Ukuran ini tidak ditampilkan aplikasi dan dipertahankan hanya untuk penelusuran terhadap hasil sebelumnya.", f_t)

# --- Ukuran File
ws = _sh["Ukuran File"]
header(ws, 0, ["Jenis perangkat", "Hostname", "File asli (byte)", "Hasil zlib level 6 (byte)", "Objek S3 penguatan (byte)",
               "Perubahan (%)", "zlib + 44 (byte)", "Selisih objek - (zlib + 44)", "Objek S3 versi awal (byte)"], [20, 18, 14, 16, 18, 14, 14, 18, 18])
ws.set_row(0, 48)
for i, (j, h) in enumerate(DEVICES, start=1):
    u = UK[h]; r1 = i + 1
    ws.write(i, 0, j, f_t); ws.write(i, 1, h, f_t)
    if u:
        ws.write_number(i, 2, u["asli"], f_n); ws.write_number(i, 3, u["zlib"], f_n); ws.write_number(i, 4, u["objek"], f_n)
        ws.write_formula(i, 5, f"=(E{r1}-C{r1})/C{r1}*100", f_d, ukpct(h))
        ws.write_formula(i, 6, f"=D{r1}+44", f_n, u["zlib"] + 44)
        ws.write_formula(i, 7, f"=E{r1}-G{r1}", f_n, u["objek"] - u["zlib"] - 44)
        if u.get("objek_awal"):
            ws.write_number(i, 8, u["objek_awal"], f_n)

# --- Contoh Tahap
ws = _sh["Contoh Tahap"]
header(ws, 0, ["Tahap", "Contoh nilai"], [44, 100])
tahap = [
    ("Masukan: file konfigurasi hasil unduhan", f"{contoh['sumber']}; ukuran {contoh['ukuran_asli']} byte"),
    ("SHA-256 file asli (object_sha256)", contoh["object_sha256"]),
    ("Hasil kompresi zlib level 6", f"{contoh['ukuran_zlib']} byte"),
    ("Kunci uji", contoh["kunci_uji"]),
    ("K_master = SHA-256(kunci uji)[0..15]", contoh["k_master"]),
    ("Salt (byte 0 sampai 15 paket)", contoh["salt"]),
    ("IV (byte 16 sampai 27 paket)", contoh["iv"]),
    ("K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)", contoh["k_file"]),
    ("16 byte awal ciphertext", contoh["ciphertext_16_byte_awal"]),
    ("Tag GCM (16 byte akhir paket)", contoh["tag"]),
    ("Ukuran paket (Salt + IV + CT + Tag)", f"{contoh['ukuran_paket']} byte (= {contoh['ukuran_zlib']} + 44)"),
    ("Hasil dekripsi sama dengan file asli", "Ya" if contoh["dekripsi_sama_dengan_asli"] else "TIDAK"),
]
for i, (a, b) in enumerate(tahap, start=1):
    ws.write(i, 0, a, f_t); ws.write(i, 1, b, f_mono)
    ws.set_row(i, 32)

# --- Kondisi Ukur
ws = _sh["Kondisi Ukur"]
header(ws, 0, ["Butir", "Nilai"], [34, 110])
for i, (a, b) in enumerate(kond["butir"], start=1):
    ws.write(i, 0, a, f_t); ws.write(i, 1, b, f_t)
    ws.set_row(i, 32 if len(b) > 100 else 18)
wb.close()
print("xlsx ok", XL)

# ----------------------------------------------------------------------------- PDF
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVM", FD + "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
B = ParagraphStyle("b", fontName="DV", fontSize=10, leading=13.5)
BC = ParagraphStyle("bc", parent=B, alignment=TA_CENTER)
CELL = ParagraphStyle("cell", parent=B, fontSize=10, leading=12.5)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="DVB", textColor=colors.white)
MONO = ParagraphStyle("mono", fontName="DVM", fontSize=10, leading=12.5, wordWrap="CJK")
H1 = ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, spaceBefore=6, spaceAfter=8, keepWithNext=1, textColor=colors.HexColor("#1F3864"))
H2 = ParagraphStyle("h2", fontName="DVB", fontSize=12, leading=16, spaceBefore=8, spaceAfter=4, keepWithNext=1)
TITLE = ParagraphStyle("t", fontName="DVB", fontSize=22, leading=28, alignment=TA_CENTER, textColor=colors.HexColor("#1F3864"))
W = A4[0] - 4 * cm


def P(t, st=CELL):
    return Paragraph(str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"), st)


def PM(t):
    return Paragraph(str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"), MONO)


def mkt(data, widths, head=1, zebra=True, extra=None):
    t = Table(data, colWidths=widths, repeatRows=head)
    st = ([("BACKGROUND", (0, 0), (-1, head - 1), colors.HexColor("#1F3864"))] if head else []) + [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#8C8C8C")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if zebra:
        for i in range(head, len(data)):
            if (i - head) % 2 == 1:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F2F2F2")))
    if extra:
        st += extra
    t.setStyle(TableStyle(st))
    return t


def hd(labels):
    return [Paragraph(l.replace("&", "&amp;"), CELLB) for l in labels]


def stat_cell(s):
    col = "#006100" if s == "Lulus" else "#9C0006"
    return Paragraph(f'<font color="{col}"><b>{s}</b></font>', CELL)


# --- grafik
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
C1, C2, C3 = "#4C78A8", "#E45756", "#72B7B2"


def bar_chart(path, cats, series, labels, colors_, ylabel, fmt="{:,.0f}", hh=3.3):
    fig, ax = plt.subplots(figsize=(7.2, hh), dpi=170)
    k = len(series); width = 0.8 / k
    xs = range(len(cats))
    for i, (s, lab, c) in enumerate(zip(series, labels, colors_)):
        pos = [x - 0.4 + width / 2 + i * width for x in xs]
        bars = ax.bar(pos, [v or 0 for v in s], width, label=lab, color=c)
        for b, v in zip(bars, s):
            if v is not None:
                ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v), ha="center", va="bottom", fontsize=10.5, rotation=90)
    ax.set_xticks(list(xs)); ax.set_xticklabels([c.replace(" ", "\n") for c in cats])
    ax.set_ylabel(ylabel); ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=k, fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); ax.margins(y=0.40)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


os.makedirs(f"{H}/data/grafik", exist_ok=True)
cats = [j for j, _ in DEVICES]
bar_chart(f"{H}/data/grafik/ukuran.png", cats, [[UK[h].get("asli") for h in HOSTS], [UK[h].get("zlib") for h in HOSTS], [UK[h].get("objek") for h in HOSTS]],
          ["File asli", "Hasil zlib", "Objek S3 (terenkripsi)"], [C1, C3, C2], "Ukuran (byte)")
bar_chart(f"{H}/data/grafik/backup.png", cats, [[STAT[(h, "awal", "Backup")][1] for h in HOSTS], [STAT[(h, "penguatan", "Backup")][1] for h in HOSTS]],
          ["Versi awal", "Versi penguatan"], [C1, C2], "Waktu Backup rata-rata (ms)", "{:,.0f}", 2.9)
bar_chart(f"{H}/data/grafik/unduh.png", cats, [[STAT[(h, "awal", "Unduh")][1] for h in HOSTS], [STAT[(h, "penguatan", "Unduh")][1] for h in HOSTS]],
          ["Versi awal", "Versi penguatan"], [C1, C2], "Waktu Unduh rata-rata (ms)", "{:,.1f}", 2.9)

# --- isi
S = []
S += [Spacer(1, 5 * cm), Paragraph("Laporan Pengujian NetBackup", TITLE), Spacer(1, 0.6 * cm),
      Paragraph("Implementasi AES-128-GCM untuk file backup konfigurasi perangkat jaringan pada S3-compatible storage", BC), Spacer(1, 1.2 * cm)]
cover = [["Tanggal pengujian", kond["tanggal"]], ["Server", kond["server_ringkas"]], ["Versi penguatan (diuji)", kond["versi_penguatan"]],
         ["Versi awal (pembanding)", kond["versi_awal"]], ["Bucket uji", kond["bucket"]],
         ["Waktu mulai dan selesai", kond["mulai_selesai"]]]
S.append(mkt([[P(a), P(b)] for a, b in cover], [5 * cm, W - 5 * cm], head=0, zebra=False,
             extra=[("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#DCE6F1"))]))
S.append(PageBreak())

# Ringkasan
S.append(Paragraph("1. Ringkasan", H1))
S.append(Paragraph("Matriks status lima uji terkontrol pada enam perangkat (Lulus atau Gagal).", B))
S.append(Spacer(1, 4))
tab = [[P("Uji", CELLB)] + [Paragraph(j.replace("&", "&amp;"), CELLB) for j, _ in DEVICES] + [P("Jumlah", CELLB)]]
for code in UJI:
    ln = sum(1 for h in HOSTS if uji[h]["uji"][code]["status"] == "Lulus")
    tab.append([P(code)] + [stat_cell(uji[h]["uji"][code]["status"]) for h in HOSTS] + [P(f"{ln} dari 6")])
_w = [1.7 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 2.9 * cm, 2.2 * cm, 2.0 * cm]
S.append(mkt(tab, _w + [W - sum(_w)]))
S.append(Spacer(1, 8))
tot = sum(1 for h in HOSTS for c in UJI if uji[h]["uji"][c]["status"] == "Lulus")
S.append(Paragraph("Temuan utama", H2))
for t in kond["temuan"]:
    S.append(Paragraph("• " + t.replace("&", "&amp;"), B))
    S.append(Spacer(1, 3))
S.append(Paragraph(f"Total: {tot} dari {len(HOSTS) * len(UJI)} hasil uji lulus.", B))
S.append(PageBreak())

# UJI
for n_i, code in enumerate(UJI, start=2):
    S.append(Paragraph(f"{n_i}. {code}: {INFO[code][0]}", H1))
    S.append(Paragraph("<b>Tujuan dan cara.</b> " + INFO[code][1].replace("&", "&amp;").replace("<", "&lt;"), B)); S.append(Spacer(1, 3))
    S.append(Paragraph("<b>Hasil diharapkan.</b> " + INFO[code][2].replace("&", "&amp;").replace("<", "&lt;"), B)); S.append(Spacer(1, 6))
    tab = [hd(["Perangkat", "Status", "Hasil aktual"])]
    for h in HOSTS:
        x = uji[h]["uji"][code]
        tab.append([P(f"{JENIS[h]}\n{h}"), stat_cell(x["status"]), P(x["hasil"])])
    S.append(mkt(tab, [4.2 * cm, 1.8 * cm, W - 6.0 * cm]))
    S.append(Spacer(1, 4))
    S.append(Paragraph(f"Berkas bukti: bukti/{code}_&lt;hostname&gt;.txt (satu berkas per perangkat).", B))
    S.append(Spacer(1, 6))
    cut = open(f"{H}/bukti/{code}_MKK-HQ_AP-01.txt", encoding="utf-8").read().strip().splitlines()
    S.append(KeepTogether([Paragraph(f"Cuplikan bukti ({code}, MKK-HQ_AP-01)", H2),
                           Table([[PM("\n".join(cut)[:1800])]], colWidths=[W],
                                 style=[("BOX", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F7F7")),
                                        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)])]))
    S.append(PageBreak())

# Ukuran
S.append(Paragraph("7. Ukuran file", H1))
S.append(Paragraph("Perubahan ukuran = (ukuran objek S3 − ukuran file asli) ÷ ukuran file asli × 100. Nilai negatif berarti penghematan ruang. Ukuran dicatat dari Backup yang sama dengan UJI-01 pada setiap perangkat.", B))
S.append(Spacer(1, 6))
tab = [hd(["Perangkat", "File asli (B)", "Hasil zlib (B)", "Objek S3 (B)", "Perubahan (%)", "Objek awal (B)"])]
for j, h in DEVICES:
    u = UK[h]
    tab.append([P(f"{j}\n{h}"), P(fint(u.get("asli"))), P(fint(u.get("zlib"))), P(fint(u.get("objek"))), P(fnum(ukpct(h))), P(fint(u.get("objek_awal")))])
S.append(mkt(tab, [4.2 * cm, 2.4 * cm, 2.5 * cm, 2.5 * cm, 2.6 * cm, W - 14.2 * cm]))
S.append(Spacer(1, 8))
S.append(Image(f"{H}/data/grafik/ukuran.png", width=W, height=W * 3.3 / 7.2))
S.append(PageBreak())

# Waktu
S.append(Paragraph("8. Waktu Backup dan Unduh", H1))
S.append(Paragraph("Waktu Backup = duration_ms pekerjaan (finished_at − started_at, ms), yaitu nilai yang ditampilkan aplikasi pada riwayat Backup; jeda antrean sebelum worker mulai bekerja tidak termasuk. Waktu Unduh = curl time_total pada sesi administrator yang sudah masuk (ms). Setiap nilai adalah rata-rata 20 putaran berhasil per perangkat dan versi; satu putaran pemanasan tidak dihitung. Perubahan waktu = (rata-rata penguatan − rata-rata awal) ÷ rata-rata awal × 100.", B))
S.append(Spacer(1, 6))
tab = [hd(["Perangkat", "Backup awal (ms)", "Backup penguatan (ms)", "Perubahan (%)", "Unduh awal (ms)", "Unduh penguatan (ms)", "Perubahan (%)"])]
for j, h in DEVICES:
    ba, bp, ua, up = (STAT[(h, "awal", "Backup")][1], STAT[(h, "penguatan", "Backup")][1], STAT[(h, "awal", "Unduh")][1], STAT[(h, "penguatan", "Unduh")][1])
    tab.append([P(j), P(fnum(ba)), P(fnum(bp)), P(fnum(pct(bp, ba))), P(fnum(ua)), P(fnum(up)), P(fnum(pct(up, ua)))])
S.append(mkt(tab, [2.6 * cm, 2.1 * cm, 2.6 * cm, 2.6 * cm, 1.9 * cm, 2.6 * cm, W - 14.4 * cm]))
S.append(Spacer(1, 4))
ns = sorted(set(STAT[k][0] for k in STAT))
S.append(Paragraph(f"Jumlah data per sel: {', '.join(str(x) for x in ns)} putaran berhasil.", B))
S.append(Spacer(1, 6))
S.append(Image(f"{H}/data/grafik/backup.png", width=W, height=W * 2.9 / 7.2))
S.append(Spacer(1, 6))
S.append(Image(f"{H}/data/grafik/unduh.png", width=W, height=W * 2.9 / 7.2))
S.append(Spacer(1, 8))
S.append(Paragraph("Pembanding: finished_at − created_at dan jeda antrean", H2))
S.append(Paragraph("Ukuran finished_at − created_at (dipakai pada hasil awal pengujian ini) sama dengan jeda antrean ditambah duration_ms. Ukuran ini tidak ditampilkan aplikasi, sehingga angkanya berbeda dari riwayat Backup. Jeda antrean (created_at sampai started_at) terjadi sebelum proses Backup dimulai.", B))
S.append(Spacer(1, 6))
tab = [hd(["Perangkat", "finished_at − created_at awal (ms)", "finished_at − created_at penguatan (ms)", "Perubahan (%)", "Antrean awal (ms)", "Antrean penguatan (ms)"])]
for j, h in DEVICES:
    sa, sp = ALT[(h, "awal", "sd")], ALT[(h, "penguatan", "sd")]
    tab.append([P(j), P(fnum(sa)), P(fnum(sp)), P(fnum(pct(sp, sa))), P(fnum(ALT[(h, "awal", "aq")])), P(fnum(ALT[(h, "penguatan", "aq")]))])
S.append(mkt(tab, [2.7 * cm, 2.9 * cm, 3.3 * cm, 2.7 * cm, 2.6 * cm, W - 14.2 * cm]))
S.append(PageBreak())

# Contoh
S.append(Paragraph("9. Contoh masukan dan keluaran tiap tahap (Tabel 4.5)", H1))
S.append(Paragraph(f"Masukan: file hasil unduhan MKK-HQ_AP-01 ({contoh['ukuran_asli']} byte) dan kunci uji {contoh['kunci_uji']} (bukan kata sandi repository). Semua nilai dalam heksadesimal.", B))
S.append(Spacer(1, 6))
tab = [hd(["Tahap", "Contoh nilai"])]
for a, b in tahap:
    tab.append([P(a), PM(b)])
S.append(mkt(tab, [5.2 * cm, W - 5.2 * cm]))
S.append(PageBreak())

# Catatan
S.append(Paragraph("10. Catatan", H1))
for sec, items in kond["catatan"]:
    S.append(Paragraph(sec, H2))
    for it in items:
        S.append(Paragraph("• " + it.replace("&", "&amp;").replace("<", "&lt;"), B)); S.append(Spacer(1, 3))
S.append(Paragraph("Kondisi ukur", H2))
tab = [hd(["Butir", "Nilai"])] + [[P(a), P(b)] for a, b in kond["butir"]]
S.append(mkt(tab, [4.6 * cm, W - 4.6 * cm]))


def footer(c, d):
    c.saveState(); c.setFont("DV", 10); c.setFillColor(colors.HexColor("#555555"))
    c.drawString(2 * cm, 1.2 * cm, "Laporan Pengujian NetBackup (AES-128-GCM)")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Halaman {d.page}")
    c.restoreState()


doc = SimpleDocTemplate(f"{H}/Laporan_Pengujian_NetBackup.pdf", pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                        title="Laporan Pengujian NetBackup", author="Pengujian NetBackup")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("pdf ok")
