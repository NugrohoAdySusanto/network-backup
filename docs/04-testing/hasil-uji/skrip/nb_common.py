"""Pustaka bersama skrip pengujian NetBackup. Tidak memuat rahasia.

Kredensial login dibaca dari berkas .env stack (BOOTSTRAP_ADMIN_USERNAME dan
BOOTSTRAP_ADMIN_PASSWORD) di dalam proses dan tidak pernah dicetak atau disimpan.
"""
import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.request

STACKS = {
    "penguatan": {"base": "http://127.0.0.1:8081", "env": "/opt/network-backup/.env",
                  "dir": "/opt/network-backup", "api": "network-backup-api-1",
                  "db": "network-backup-postgres-1"},
    "awal": {"base": "http://127.0.0.1:8082", "env": "/opt/network-backup-old/.env",
             "dir": "/opt/network-backup-old", "api": "network-backup-old-api-1",
             "db": "network-backup-old-postgres-1"},
}


def read_env(path, keys):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.lstrip().startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k in keys:
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                out[k] = v
    return out


class Session:
    def __init__(self, stack):
        self.stack = stack
        self.cfg = STACKS[stack]
        self.base = self.cfg["base"]
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def login(self):
        # Kredensial: variabel lingkungan NB_USER/NB_PASS (penguatan) atau OLD_USER/OLD_PASS (awal)
        # bila ada; bila tidak, BOOTSTRAP_ADMIN_* pada .env stack. Tidak pernah dicetak.
        pre = "NB" if self.stack == "penguatan" else "OLD"
        user, pw = os.environ.get(pre + "_USER"), os.environ.get(pre + "_PASS")
        if not (user and pw):
            e = read_env(self.cfg["env"], {"BOOTSTRAP_ADMIN_USERNAME", "BOOTSTRAP_ADMIN_PASSWORD"})
            user, pw = e["BOOTSTRAP_ADMIN_USERNAME"], e["BOOTSTRAP_ADMIN_PASSWORD"]
        status, body = self.request("POST", "/api/v1/auth/login",
                                    {"username": user, "password": pw}, auth=False)
        if status == 200:
            self.csrf = body["data"]["csrf_token"]
            return status, {"role": body["data"]["user"].get("role")}
        return status, body

    def request(self, method, path, payload=None, auth=True, raw=False):
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        if auth and self.csrf and method != "GET":
            headers["X-CSRF-Token"] = self.csrf
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with self.opener.open(req, timeout=120) as r:
                content = r.read()
                status = r.status
        except urllib.error.HTTPError as exc:
            content = exc.read()
            status = exc.code
        if raw:
            return status, content
        try:
            return status, json.loads(content or b"{}")
        except ValueError:
            return status, {"_raw": content[:200].decode("utf-8", "replace")}


# ----------------------------------------------------------------------------
# Pembantu pengujian
# ----------------------------------------------------------------------------
import base64
import datetime as _dt
import hashlib
import subprocess

WORK = "/tmp/claude-0/s/128427110840/scratchpad/work"   # berkas sementara (bukan hasil)
HASIL = "/opt/network-backup/docs/04-testing/hasil-uji"
DEVICES = [  # (jenis, hostname, device_id, driver_key, format)
    ("Access Point", "MKK-HQ_AP-01", 1, "ruijie-ap", "text"),
    ("Core Switch", "MKK-HQ_Core", 12, "ruijie-switch", "txt"),
    ("DMZ Switch", "MKK-HQ_DMZ", 25, "ruijie-switch", "txt"),
    ("Distribution Switch", "MKK-HQ_DS-01", 13, "ruijie-switch", "txt"),
    ("Firewall", "MKK-HQ_Firewall", 23, "sangfor-nsf", "txt"),
    ("Router", "MKK-HQ_Router", 24, "mikrotik-routeros", "rsc"),
]
EXPECTED_REPO = {"penguatan": ("netbackup-testing", "netbackup-testing"),
                 "awal": ("netbackup-old", "netbackup-old")}
os.makedirs(WORK, exist_ok=True)


def wib_now():
    return _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S")


def dbq(stack, sql):
    """Jalankan SQL melalui psql di container postgres; kembalikan baris (daftar kolom)."""
    r = subprocess.run(["docker", "exec", "-i", STACKS[stack]["db"], "sh", "-c",
                        'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F "|" -v ON_ERROR_STOP=1'],
                       input=sql, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("psql: " + r.stderr.strip()[:300])
    return [ln.split("|") for ln in r.stdout.splitlines() if ln.strip() and not ln.startswith(("UPDATE", "INSERT"))]


def active_repo(stack):
    rows = dbq(stack, "select id,name,bucket from storage_repositories where is_active=true;")
    return rows[0] if len(rows) == 1 else None


def assert_repo(stack):
    """Aturan 2 brief: berhenti bila repository aktif bukan repository uji."""
    ar = active_repo(stack)
    exp = EXPECTED_REPO[stack]
    if not ar or (ar[1], ar[2]) != exp:
        raise SystemExit(f"BERHENTI: repository aktif {ar} bukan {exp} pada stack {stack}")
    return ar[0]


def container_py(stack, code, args=(), stdin=b""):
    r = subprocess.run(["docker", "exec", "-i", STACKS[stack]["api"], "python", "-c", code, *map(str, args)],
                       input=stdin, capture_output=True, timeout=300)
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")


_S3_GET = r'''
import sys, base64
from app.services.s3_service import S3Service
s3 = S3Service(repo_id=sys.argv[1])
r = s3._client.get_object(Bucket=s3.bucket_name, Key=sys.argv[2])
sys.stdout.write(base64.b64encode(r["Body"].read()).decode())
'''
_S3_HEAD = r'''
import sys, json
from app.services.s3_service import S3Service
s3 = S3Service(repo_id=sys.argv[1])
h = s3._client.head_object(Bucket=s3.bucket_name, Key=sys.argv[2])
print(json.dumps({"ContentLength": h["ContentLength"], "ETag": h["ETag"], "Bucket": s3.bucket_name}))
'''
_S3_PUT = r'''
import sys, base64
from app.services.s3_service import S3Service
s3 = S3Service(repo_id=sys.argv[1])
data = base64.b64decode(sys.stdin.read())
r = s3._client.put_object(Bucket=s3.bucket_name, Key=sys.argv[2], Body=data)
print(r["ETag"])
'''


def s3_get(stack, repo_id, key):
    rc, out, err = container_py(stack, _S3_GET, [repo_id, key])
    if rc != 0:
        raise RuntimeError("s3_get: " + err[-300:])
    return base64.b64decode(out)


def s3_head(stack, repo_id, key):
    rc, out, err = container_py(stack, _S3_HEAD, [repo_id, key])
    if rc != 0:
        raise RuntimeError("s3_head: " + err[-300:])
    return json.loads(out)


def s3_put(stack, repo_id, key, data):
    rc, out, err = container_py(stack, _S3_PUT, [repo_id, key], base64.b64encode(data))
    if rc != 0:
        raise RuntimeError("s3_put: " + err[-300:])
    return out.decode().strip()


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def _parse_ts(s):
    return _dt.datetime.fromisoformat(s)


TERMINAL = {"SUCCESS_CHANGED", "SUCCESS_NO_CHANGE", "FAILED"}


def run_backup(sess, device_id, poll=1.0, timeout=600):
    """Picu Backup melalui API dan tunggu status akhir. Waktu = finished_at - created_at (ms)."""
    st, body = sess.request("POST", f"/api/v1/devices/{device_id}/backup")
    if st != 202:
        return {"state": "FAILED", "http": st, "failure": body.get("error") or body, "ms": None, "job_id": None}
    job = body["data"]
    jid = job["id"]
    t0 = time.time()
    while job["state"] not in TERMINAL:
        if time.time() - t0 > timeout:
            return {"state": "TIMEOUT", "job_id": jid, "ms": None}
        time.sleep(poll)
        st, body = sess.request("GET", f"/api/v1/backup-jobs/{jid}")
        if st != 200:
            continue
        job = body["data"]
    ms = None
    if job.get("finished_at") and job.get("created_at"):
        ms = (_parse_ts(job["finished_at"]) - _parse_ts(job["created_at"])).total_seconds() * 1000
    job["ms"] = ms
    job["job_id"] = jid
    return job


def cookie_file(sess):
    path = f"{WORK}/cookie_{sess.stack}.txt"
    lines = ["# Netscape HTTP Cookie File"]
    for c in sess.jar:
        lines.append("\t".join(["127.0.0.1", "FALSE", c.path or "/", "FALSE", "0", c.name, c.value]))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def curl_download(sess, snapshot_id, outpath):
    """Unduh snapshot dengan curl; waktu = %{time_total} (ms). Kembalikan (http, ms, bytes, header)."""
    cj = cookie_file(sess)
    url = f"{sess.base}/api/v1/snapshots/{snapshot_id}/download"
    r = subprocess.run(["curl", "-s", "-b", cj, "-o", outpath, "-D", outpath + ".hdr",
                        "-w", "%{http_code} %{time_total} %{size_download}", url],
                       capture_output=True, text=True, timeout=300)
    parts = r.stdout.split()
    http, secs, size = int(parts[0]), float(parts[1]), int(parts[2])
    return http, secs * 1000.0, size


def snapshot_info(stack, snapshot_id, repo_id):
    """Ambil baris config_objects untuk snapshot, dibatasi repository uji."""
    rows = dbq(stack, f"""select s.id, s.device_id, o.id, o.s3_key, o.object_sha256, o.size_bytes, o.etag
        from snapshots s join config_objects o on o.id=s.config_object_id
        where s.id={int(snapshot_id)} and s.repository_id='{repo_id}' and o.repository_id='{repo_id}';""")
    if not rows:
        raise RuntimeError("snapshot tidak ada pada repository uji")
    r = rows[0]
    return {"snapshot_id": int(r[0]), "device_id": int(r[1]), "object_id": int(r[2]), "s3_key": r[3],
            "object_sha256": r[4], "size_bytes": int(r[5]), "etag": r[6]}
