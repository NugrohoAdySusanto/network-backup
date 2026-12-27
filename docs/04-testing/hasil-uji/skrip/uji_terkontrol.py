"""UJI-01, 02, 03, 04, dan 06 untuk satu perangkat (stack penguatan 8081, repository uji).

Pemakaian: NB_USER=... NB_PASS=... python3 uji_terkontrol.py <hostname>
Hasil: data/uji_<hostname>.json dan bukti/UJI-xx_<hostname>.txt
"""
import json
import os
import re
import subprocess
import sys
import time
import zlib

import nb_common as n

SENS = re.compile(rb"(password|passwd|secret|community|hash|key|md5|sha|token|snmp)", re.I)
host = sys.argv[1]
dev = next(d for d in n.DEVICES if d[1] == host)
jenis, _, dev_id, driver, ext = dev
os.makedirs(f"{n.HASIL}/data", exist_ok=True)
os.makedirs(f"{n.HASIL}/bukti", exist_ok=True)
res = {"hostname": host, "jenis": jenis, "device_id": dev_id, "mulai": n.wib_now(), "uji": {}}


def bukti(code, lines):
    p = f"{n.HASIL}/bukti/{code}_{host}.txt"
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return os.path.basename(p)


def mask_preview(raw, limit=3):
    out = []
    for ln in raw.decode("utf-8", "replace").splitlines():
        if not ln.strip():
            continue
        out.append("[disamarkan]" if SENS.search(ln.encode()) else ln[:90])
        if len(out) >= limit:
            break
    return out


def hex64(raw):
    h = raw[:64]
    return "[disamarkan: memuat kata kunci sensitif]" if SENS.search(h) else h.hex()


def db_now():
    return n.dbq("penguatan", "select now();")[0][0]


def audit_count(event, snap, since):
    r = n.dbq("penguatan", f"""select count(*) from system_audit_logs where event_type='{event}'
        and (details->>'snapshot_id')='{snap}' and created_at >= '{since}';""")
    return int(r[0][0])


def audit_rows(event, snap, since):
    return n.dbq("penguatan", f"""select id, created_at, severity, event_type from system_audit_logs
        where event_type='{event}' and (details->>'snapshot_id')='{snap}' and created_at >= '{since}' order by id;""")


repo = n.assert_repo("penguatan")
sess = n.Session("penguatan")
st, _ = sess.login()
assert st == 200, f"login gagal: {st}"
t_start = db_now()

# --------------------------------------------------------------- Backup (dasar UJI-01)
job = n.run_backup(sess, dev_id)
res["backup"] = {k: job.get(k) for k in ("job_id", "state", "ms", "failure", "change_status", "raw_size_bytes")}
if job.get("state") not in ("SUCCESS_CHANGED", "SUCCESS_NO_CHANGE"):
    res["uji"] = {c: {"status": "Belum diuji", "catatan": f"Backup gagal: {job.get('failure')}"} for c in
                  ("UJI-01", "UJI-02", "UJI-03", "UJI-04", "UJI-06")}
    res["selesai"] = n.wib_now()
    json.dump(res, open(f"{n.HASIL}/data/uji_{host}.json", "w"), indent=1, ensure_ascii=False)
    print(host, "BACKUP GAGAL", res["backup"])
    sys.exit(0)

snap_id = job["snapshot"]["id"]
info = n.snapshot_info("penguatan", snap_id, repo)
key, oid, osha = info["s3_key"], info["object_id"], info["object_sha256"]
res["snapshot"] = info
res["waktu_uji"] = {"mulai_db": t_start}

# --------------------------------------------------------------- UJI-01
u = {}
raw = n.s3_get("penguatan", repo, key)
head = n.s3_head("penguatan", repo, key)
dl = f"{n.WORK}/{host}_uji01.cfg"
http, ms, size = n.curl_download(sess, snap_id, dl)
cfg = open(dl, "rb").read() if http == 200 else b""
zl = len(zlib.compress(cfg, 6)) if cfg else None
expected = zl + 44 if zl is not None else None
lines = [l.strip() for l in cfg.decode("utf-8", "replace").splitlines() if len(l.strip()) >= 8][:60]
terbaca = [l for l in lines if l.encode() in raw]
# versi awal sebagai pembanding
so = n.Session("awal")
so.login()
repo_old = n.assert_repo("awal")
job_o = n.run_backup(so, dev_id)
awal = {"state": job_o.get("state"), "job_id": job_o.get("job_id"), "failure": job_o.get("failure")}
if job_o.get("state") in ("SUCCESS_CHANGED", "SUCCESS_NO_CHANGE"):
    info_o = n.snapshot_info("awal", job_o["snapshot"]["id"], repo_old)
    raw_o = n.s3_get("awal", repo_old, info_o["s3_key"])
    head_o = n.s3_head("awal", repo_old, info_o["s3_key"])
    awal.update({"snapshot_id": info_o["snapshot_id"], "s3_key": info_o["s3_key"], "ukuran_objek": head_o["ContentLength"],
                 "hex64": hex64(raw_o), "pratinjau": mask_preview(raw_o), "terbaca": len(raw_o) > 0 and raw_o[:1].isascii()})
u1_ok = (http == 200 and not terbaca and head["ContentLength"] == expected and raw[:1] != b"" )
u["UJI-01"] = {"status": "Lulus" if u1_ok else "Gagal",
               "hasil": f"objek {head['ContentLength']} B; len(zlib)+44 = {expected}; baris config terbaca di objek = {len(terbaca)}",
               "data": {"ukuran_asli": len(cfg), "ukuran_zlib": zl, "ukuran_objek": head["ContentLength"],
                        "expected": expected, "hex64": raw[:64].hex(), "etag": head["ETag"], "awal": awal}}
res["ukuran"] = {"asli": len(cfg), "zlib": zl, "objek": head["ContentLength"], "objek_awal": awal.get("ukuran_objek")}
u["UJI-01"]["bukti"] = bukti("UJI-01", [
    f"UJI-01 {host} snapshot_id={snap_id} s3_key={key} waktu={n.wib_now()} WIB",
    f"objek 8081: ContentLength={head['ContentLength']} ETag={head['ETag']}",
    f"hex 64 byte pertama objek 8081: {raw[:64].hex()}",
    f"file hasil unduh: {len(cfg)} B; zlib level 6: {zl} B; zlib+44 = {expected}",
    f"baris konfigurasi (>= 8 karakter, maks 60 baris) yang ditemukan pada objek terenkripsi: {len(terbaca)}",
    f"pembanding versi awal (8082): {json.dumps(awal, ensure_ascii=False)}"])

# --------------------------------------------------------------- UJI-02
sha_dl = n.sha256(cfg)
cnt = audit_count("RESTORE_DOWNLOAD_SUCCESS", snap_id, t_start)
u["UJI-02"] = {"status": "Lulus" if (http == 200 and sha_dl == osha and cnt >= 1) else "Gagal",
               "hasil": f"sha256(unduh)={sha_dl[:16]}.. object_sha256={osha[:16]}.. cocok={sha_dl == osha}; RESTORE_DOWNLOAD_SUCCESS={cnt}",
               "data": {"sha256_unduh": sha_dl, "object_sha256": osha, "audit": cnt}}
u["UJI-02"]["bukti"] = bukti("UJI-02", [
    f"UJI-02 {host} snapshot_id={snap_id} waktu={n.wib_now()} WIB",
    f"sha256sum file unduhan = {sha_dl}", f"config_objects.object_sha256 = {osha}", f"cocok = {sha_dl == osha}",
    f"system_audit_logs RESTORE_DOWNLOAD_SUCCESS untuk snapshot {snap_id}: {json.dumps(audit_rows('RESTORE_DOWNLOAD_SUCCESS', snap_id, t_start), default=str)}"])

# --------------------------------------------------------------- UJI-03
orig = raw
orig_path = f"{n.WORK}/{host}_uji03.orig"
fd = os.open(orig_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, orig); os.close(fd)
sha_before = n.sha256(orig)
tam = bytearray(orig); tam[35] ^= 0xFF
t03 = db_now()
rec = {"sha_sebelum": sha_before}
restored = False
try:
    n.s3_put("penguatan", repo, key, bytes(tam))
    rec["sha_diubah"] = n.sha256(n.s3_get("penguatan", repo, key))
    out = f"{n.WORK}/{host}_uji03.out"
    h03, _, sz03 = n.curl_download(sess, snap_id, out)
    body = open(out, "rb").read()
    try:
        code03 = json.loads(body).get("error", {}).get("code")
    except Exception:
        code03 = None
    rec.update({"http": h03, "kode": code03, "ukuran_respons": sz03,
                "isi_konfigurasi_diterima": bool(body) and code03 is None})
    rec["audit_tamper"] = audit_count("CRYPTO_HMAC_INTEGRITY_TAMPER", snap_id, t03)
finally:
    try:
        n.s3_put("penguatan", repo, key, orig)
        rec["sha_dikembalikan"] = n.sha256(n.s3_get("penguatan", repo, key))
        restored = rec["sha_dikembalikan"] == sha_before
    except Exception as exc:  # pemulihan gagal harus terlihat jelas
        rec["pemulihan_galat"] = str(exc)[:200]
out2 = f"{n.WORK}/{host}_uji03.re"
h_re, _, _ = n.curl_download(sess, snap_id, out2)
re_ok = h_re == 200 and n.sha256(open(out2, "rb").read()) == osha
rec["unduh_ulang_http"] = h_re
u["UJI-03"] = {"status": "Lulus" if (rec.get("http") == 500 and rec.get("kode") == "INTEGRITY_VERIFICATION_FAILED"
                                      and rec.get("audit_tamper", 0) >= 1 and not rec.get("isi_konfigurasi_diterima")
                                      and restored and re_ok) else "Gagal",
               "hasil": f"HTTP {rec.get('http')} {rec.get('kode')}; CRYPTO_HMAC_INTEGRITY_TAMPER={rec.get('audit_tamper')}; objek dikembalikan={restored}; unduh ulang HTTP {h_re}",
               "data": rec}
u["UJI-03"]["bukti"] = bukti("UJI-03", [
    f"UJI-03 {host} snapshot_id={snap_id} s3_key={key} waktu={n.wib_now()} WIB",
    f"SHA-256 objek sebelum diubah   = {sha_before}", f"SHA-256 objek setelah diubah   = {rec.get('sha_diubah')}",
    f"SHA-256 objek setelah dikembalikan = {rec.get('sha_dikembalikan')}",
    f"respons unduh saat diubah: HTTP {rec.get('http')} kode={rec.get('kode')} ukuran={rec.get('ukuran_respons')} B",
    f"audit CRYPTO_HMAC_INTEGRITY_TAMPER (snapshot {snap_id}): {rec.get('audit_tamper')}",
    f"unduh ulang setelah dikembalikan: HTTP {h_re}, sha cocok object_sha256 = {re_ok}"])

# --------------------------------------------------------------- UJI-04
code04 = r'''
import sys
from app.services.s3_service import S3Service
from app.crypto.payload_crypto import decrypt_payload_aes128
from app.core.security_errors import IntegrityVerificationError
s3 = S3Service(repo_id=sys.argv[1])
raw = s3._client.get_object(Bucket=s3.bucket_name, Key=sys.argv[2])["Body"].read()
try:
    out = decrypt_payload_aes128(raw, "0" * 32)
    print("HASIL:TIDAK_ADA_GALAT:%d" % len(out))
except IntegrityVerificationError:
    print("HASIL:IntegrityVerificationError:0")
except Exception as e:
    print("HASIL:%s:0" % type(e).__name__)
'''
rc, out, err = n.container_py("penguatan", code04, [repo, key])
m = [l for l in out.decode().splitlines() if l.startswith("HASIL:")]
cls, outlen = (m[-1].split(":")[1], m[-1].split(":")[2]) if m else ("TIDAK_ADA_HASIL", "?")
u["UJI-04"] = {"status": "Lulus" if (cls == "IntegrityVerificationError" and outlen == "0") else "Gagal",
               "hasil": f"{cls}; panjang keluaran = {outlen} B", "data": {"galat": cls, "panjang_keluaran": outlen}}
u["UJI-04"]["bukti"] = bukti("UJI-04", [f"UJI-04 {host} snapshot_id={snap_id} waktu={n.wib_now()} WIB",
                                         "decrypt_payload_aes128(raw, '0' * 32) di container api",
                                         f"hasil: {cls}; panjang keluaran = {outlen} B"])

# --------------------------------------------------------------- UJI-06
orig_sha = n.dbq("penguatan", f"select object_sha256 from config_objects where id={oid} and repository_id='{repo}';")[0][0]
assert orig_sha == osha
fd = os.open(f"{n.WORK}/{host}_uji06.orig", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, orig_sha.encode()); os.close(fd)
bad = orig_sha[:-1] + ("0" if orig_sha[-1] != "0" else "1")
t06 = db_now()
import datetime as _d
t06_log = (_d.datetime.now(_d.timezone.utc) - _d.timedelta(seconds=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
rec6 = {"nilai_asli": orig_sha, "nilai_diubah": bad}
restored6 = False
try:
    r = n.dbq("penguatan", f"update config_objects set object_sha256='{bad}' where id={oid} and repository_id='{repo}' returning id;")
    rec6["baris_diubah"] = len(r)
    out6 = f"{n.WORK}/{host}_uji06.out"
    h6, _, sz6 = n.curl_download(sess, snap_id, out6)
    body6 = open(out6, "rb").read()
    try:
        code6 = json.loads(body6).get("error", {}).get("code")
    except Exception:
        code6 = None
    time.sleep(1)
    logs = subprocess.run(["docker", "logs", n.STACKS["penguatan"]["api"], "--since", t06_log],
                          capture_output=True, text=True)
    mism = [l for l in (logs.stdout + logs.stderr).splitlines() if f"Checksum mismatch for snapshot {snap_id}" in l]
    rec6.update({"http": h6, "kode": code6, "ukuran_respons": sz6, "log_api_mismatch": len(mism),
                 "cuplikan_log": [re.sub(r"[0-9a-f]{64}", lambda x: x.group()[:12] + "..", l)[-200:] for l in mism[:1]],
                 "restore_success_baru": audit_count("RESTORE_DOWNLOAD_SUCCESS", snap_id, t06)})
finally:
    r2 = n.dbq("penguatan", f"update config_objects set object_sha256='{orig_sha}' where id={oid} and repository_id='{repo}' and object_sha256='{bad}' returning id;")
    cur = n.dbq("penguatan", f"select object_sha256 from config_objects where id={oid} and repository_id='{repo}';")[0][0]
    restored6 = cur == orig_sha
    rec6["dikembalikan"] = restored6
out6b = f"{n.WORK}/{host}_uji06.re"
h6b, _, _ = n.curl_download(sess, snap_id, out6b)
re6 = h6b == 200 and n.sha256(open(out6b, "rb").read()) == orig_sha
rec6["unduh_ulang_http"] = h6b
u["UJI-06"] = {"status": "Lulus" if (rec6.get("http") == 500 and rec6.get("kode") == "OBJECT_CHECKSUM_MISMATCH"
                                      and rec6.get("log_api_mismatch", 0) >= 1 and rec6.get("restore_success_baru", 1) == 0
                                      and restored6 and re6) else "Gagal",
               "hasil": f"HTTP {rec6.get('http')} {rec6.get('kode')}; log 'Checksum mismatch'={rec6.get('log_api_mismatch')}; RESTORE_DOWNLOAD_SUCCESS baru={rec6.get('restore_success_baru')}; nilai dikembalikan={restored6}; unduh ulang HTTP {h6b}",
               "data": rec6}
u["UJI-06"]["bukti"] = bukti("UJI-06", [
    f"UJI-06 {host} snapshot_id={snap_id} config_objects.id={oid} waktu={n.wib_now()} WIB",
    f"object_sha256 asli    = {orig_sha}", f"object_sha256 diubah  = {bad}",
    f"respons unduh: HTTP {rec6.get('http')} kode={rec6.get('kode')}",
    f"cuplikan log api: {rec6.get('cuplikan_log')}",
    f"RESTORE_DOWNLOAD_SUCCESS baru selama uji: {rec6.get('restore_success_baru')}",
    f"nilai dikembalikan = {restored6}; unduh ulang HTTP {h6b}, sha cocok = {re6}"])

res["uji"] = u
res["selesai"] = n.wib_now()
json.dump(res, open(f"{n.HASIL}/data/uji_{host}.json", "w"), indent=1, ensure_ascii=False, default=str)
print(host, {k: v["status"] for k, v in u.items()})
for k, v in u.items():
    print("  ", k, v["status"], "-", v["hasil"])
