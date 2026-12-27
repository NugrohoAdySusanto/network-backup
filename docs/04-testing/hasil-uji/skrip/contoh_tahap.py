"""Langkah 3: contoh masukan dan keluaran tiap tahap (Tabel 4.5).

Masukan: file hasil unduhan MKK-HQ_AP-01 (UJI-01, stack 8081) dan kunci uji 'kunci-uji-tabel45'
(bukan kata sandi repository). Pengerjaan di container api memakai fungsi aplikasi yang sama.
Hasil: data/contoh_tahap.json (heksadesimal). Isi konfigurasi tidak ditampilkan.
"""
import base64
import json
import sys

import nb_common as n

src = f"{n.WORK}/MKK-HQ_AP-01_uji01.cfg"
raw = open(src, "rb").read()
code = r'''
import sys, json, base64, hashlib, zlib
from app.crypto.payload_crypto import encrypt_payload_aes128, decrypt_payload_aes128, derive_file_key
KUNCI = "kunci-uji-tabel45"
raw = base64.b64decode(sys.stdin.read())
k_master = hashlib.sha256(KUNCI.encode()).digest()[:16]
pkg = encrypt_payload_aes128(raw, KUNCI)
salt, iv, tag = pkg[:16], pkg[16:28], pkg[-16:]
ct = pkg[28:-16]
k_file = derive_file_key(k_master, salt)
back = decrypt_payload_aes128(pkg, KUNCI)
out = {
  "ukuran_asli": len(raw),
  "object_sha256": hashlib.sha256(raw).hexdigest(),
  "ukuran_zlib": len(zlib.compress(raw, 6)),
  "k_master": k_master.hex(),
  "salt": salt.hex(), "iv": iv.hex(), "k_file": k_file.hex(),
  "ciphertext_16_byte_awal": ct[:16].hex(), "ukuran_ciphertext": len(ct),
  "tag": tag.hex(), "ukuran_paket": len(pkg),
  "dekripsi_sama_dengan_asli": back == raw, "sha256_hasil_dekripsi": hashlib.sha256(back).hexdigest(),
}
import cryptography, sys as _s
out["versi"] = {"python": _s.version.split()[0], "cryptography": cryptography.__version__}
print("JSON:" + json.dumps(out))
'''
rc, out, err = n.container_py("penguatan", code, [], base64.b64encode(raw))
line = [l for l in out.decode().splitlines() if l.startswith("JSON:")]
if rc != 0 or not line:
    print("GAGAL", err[-300:])
    sys.exit(1)
d = json.loads(line[-1][5:])
d["sumber"] = "hasil unduhan MKK-HQ_AP-01 (stack 8081)"
d["kunci_uji"] = "kunci-uji-tabel45"
d["waktu_wib"] = n.wib_now()
json.dump(d, open(f"{n.HASIL}/data/contoh_tahap.json", "w"), indent=1)
print({k: (v if k in ("ukuran_asli", "ukuran_zlib", "ukuran_ciphertext", "ukuran_paket", "dekripsi_sama_dengan_asli") else v[:16] + ".." if isinstance(v, str) else v) for k, v in d.items()})
