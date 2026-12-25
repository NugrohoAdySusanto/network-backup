#!/usr/bin/env python3
"""
Benchmark & Security Testing Script for Network Backup System.
Evaluates 5 Key Testing Parameters:
1. Waktu (Execution Latency ms)
2. Size (Storage Efficiency & Compression Ratio)
3. Resource CPU (Process CPU Utilization %)
4. Ciphertext Change (Anti-Tampering / Bit-Flipping Test)
5. Wrong Password (Fail-Closed / Authentication Rejection Test)
"""

import os
import sys
import time
import zlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Set path
sys.path.insert(0, "/opt/network-backup/backend")

from app.config import settings
from app.crypto.payload_crypto import encrypt_payload_aes128, decrypt_payload_aes128
from app.core.security import IntegrityVerificationError
from app.database import get_db_context
from app.models.storage_repository import StorageRepository
from app.services.s3_service import S3Service
from app.models.backup_job import BackupJob


def get_real_sample_config():
    """Retrieve actual router config from database/S3."""
    try:
        with get_db_context() as db:
            repo = db.query(StorageRepository).filter(StorageRepository.name == "gcm-test").first()
            if repo:
                s3 = S3Service(repo)
                job = (
                    db.query(BackupJob)
                    .filter(BackupJob.state.in_(["SUCCESS_CHANGED", "SUCCESS_NO_CHANGE"]))
                    .filter(BackupJob.snapshot.has())
                    .order_by(BackupJob.created_at.desc())
                    .first()
                )
                if job and job.snapshot and job.snapshot.config_object:
                    raw_bytes = s3.get_config_object(job.snapshot.config_object.s3_key)
                    if raw_bytes and len(raw_bytes) > 100:
                        dev_label = job.device.hostname if hasattr(job.device, "hostname") else f"Device-{job.device_id}"
                        return f"Ruijie Network Device ({dev_label})", raw_bytes
    except Exception as exc:
        print(f"[!] Warning reading DB/S3 sample: {exc}")

    # Fallback synthetic RGOS router configuration (realistic size ~6 KB)
    sample_text = (
        "!\n! Configuration of Ruijie Gateway Router (RGOS)\n!\n"
        "version RGOS_11.1(5)B31P1\nhostname MKK-HQ_AP-01\n"
        "service password-encryption\n!\nvlan 1\n!\nvlan 10\n name MANAGEMENT\n!\n"
        "vlan 20\n name USERS\n!\nvlan 30\n name SERVERS\n!\n"
        + ("interface GigabitEthernet 0/{}\n description LAN-PORT-{}\n switchport mode access\n switchport access vlan 20\n!\n" * 24).format(*[i for i in range(1, 25) for _ in (1, 2)])
        + "interface GigabitEthernet 0/25\n description TRUNK-TO-CORE\n switchport mode trunk\n!\n"
        "ip route 0.0.0.0 0.0.0.0 10.11.1.1\nsnmp-server community public ro\nend\n"
    )
    return "Ruijie Router (Sample RGOS Config)", sample_text.encode("utf-8")


def run_benchmark():
    dev_name, plaintext = get_real_sample_config()
    master_key = (settings.backup_master_key or "").strip()
    if not master_key:
        print("[!] ERROR: BACKUP_MASTER_KEY is empty. Fail-closed: cannot run benchmark without an explicit key.", file=sys.stderr)
        sys.exit(1)

    iterations = 100

    print("=" * 75)
    print("  HASIL PENGETESTAN SISTEM KEAMANAN & ENKRIPSI BACKUP JARINGAN")
    print("=" * 75)
    print(f"Perangkat Sampel  : {dev_name}")
    print(f"Ukuran Asli       : {len(plaintext):,} Byte ({len(plaintext)/1024:.2f} KB)")
    print(f"Jumlah Iterasi    : {iterations} siklus")
    print("-" * 75)

    # ---------------------------------------------------------
    # UJI 1 & 2: UKURAN (SIZE) & WAKTU (LATENCY) TERPISAH
    # ---------------------------------------------------------
    size_plain = len(plaintext)

    t0 = time.perf_counter()
    for _ in range(iterations):
        p_comp = zlib.compress(plaintext, level=6)
    avg_comp_time = ((time.perf_counter() - t0) / iterations) * 1000  # ms
    size_comp = len(p_comp)

    encrypted_samples: list[bytes] = []
    t0 = time.perf_counter()
    for _ in range(iterations):
        encrypted_samples.append(encrypt_payload_aes128(plaintext, master_key))
    avg_enc_time = ((time.perf_counter() - t0) / iterations) * 1000  # ms
    c_payload = encrypted_samples[-1]
    size_enc = len(c_payload)

    t0 = time.perf_counter()
    for blob in encrypted_samples:
        p_decrypted = decrypt_payload_aes128(blob, master_key)
    avg_dec_time = ((time.perf_counter() - t0) / iterations) * 1000  # ms

    assert p_decrypted == plaintext, "Decrypted text must match plaintext exactly!"

    saving_ratio = (1.0 - (size_enc / size_plain)) * 100.0

    # ---------------------------------------------------------
    # UJI 3: PENGGUNAAN CPU (CPU PROCESS TIME & UTILIZATION %)
    # ---------------------------------------------------------
    t_start = os.times()
    perf_start = time.perf_counter()
    for _ in range(iterations):
        enc = encrypt_payload_aes128(plaintext, master_key)
        _ = decrypt_payload_aes128(enc, master_key)
    t_end = os.times()
    elapsed = time.perf_counter() - perf_start

    cpu_user = t_end.user - t_start.user
    cpu_sys = t_end.system - t_start.system
    total_cpu_time = cpu_user + cpu_sys
    cpu_time_per_cycle = (total_cpu_time / iterations) * 1000  # ms per enc+dec cycle
    cpu_cores = os.cpu_count() or 1
    cpu_util_pct = ((total_cpu_time / (elapsed * cpu_cores)) * 100.0) if elapsed > 0 else 0.0
    ops_per_sec = (iterations * 2) / elapsed if elapsed > 0 else 0

    # ---------------------------------------------------------
    # UJI 4: PERUBAHAN CIPHERTEXT (CIPHERTEXT TAMPERING / BIT-FLIPPING)
    # ---------------------------------------------------------
    tampered_bytes = bytearray(c_payload)
    # Byte 35 is inside the ciphertext region (Salt 0..15, IV 16..27, Ciphertext 28..)
    tampered_bytes[35] ^= 0xFF  # Flip all 8 bits of 1 byte
    tampered_payload = bytes(tampered_bytes)

    tamper_passed = False
    tamper_error_msg = ""
    try:
        decrypt_payload_aes128(tampered_payload, master_key)
        tamper_error_msg = "UNEXPECTED: tampered payload succeeded!"
    except IntegrityVerificationError as exc:
        tamper_passed = True
        tamper_error_msg = str(exc)
    except Exception as exc:
        tamper_error_msg = f"Unexpected exception ({exc.__class__.__name__}): {exc}"

    # ---------------------------------------------------------
    # UJI 5: PASSWORD SALAH (WRONG PASSWORD / AUTH FAILURE)
    # ---------------------------------------------------------
    wrong_key = "0" * 32 if master_key != "0" * 32 else "f" * 32
    wrong_pwd_passed = False
    wrong_pwd_error_msg = ""
    try:
        decrypt_payload_aes128(c_payload, wrong_key)
        wrong_pwd_error_msg = "UNEXPECTED: wrong key decrypted payload!"
    except IntegrityVerificationError as exc:
        wrong_pwd_passed = True
        wrong_pwd_error_msg = str(exc)
    except Exception as exc:
        wrong_pwd_error_msg = f"Unexpected exception ({exc.__class__.__name__}): {exc}"

    # ---------------------------------------------------------
    # PRINT FORMATTED TABLES FOR THESIS REPORT (BAB 4)
    # ---------------------------------------------------------
    print("\n[1] TABEL HASIL PENGUJIAN KINERJA & EFISIENSI (BAB 4)")
    print("-" * 75)
    print(f"| Parameter Pengujian       | Nilai Terukur                                 |")
    print(f"|:--------------------------|:----------------------------------------------|")
    print(f"| Ukuran Plaintext Asli     | {size_plain:,} Byte ({size_plain/1024:.2f} KB)                   |")
    print(f"| Ukuran Terkompresi (zlib) | {size_comp:,} Byte ({size_comp/1024:.2f} KB)                   |")
    print(f"| Ukuran Terenkripsi di S3  | {size_enc:,} Byte ({size_enc/1024:.2f} KB)                   |")
    print(f"| Rasio Penghematan Storage | {saving_ratio:.2f}% (Hemat Ruang S3)               |")
    print(f"| Rata-rata Waktu Kompresi  | {avg_comp_time:.3f} ms per berkas                      |")
    print(f"| Rata-rata Waktu Enkripsi  | {avg_enc_time:.3f} ms per berkas                      |")
    print(f"| Rata-rata Waktu Dekripsi  | {avg_dec_time:.3f} ms per berkas                      |")
    print(f"| CPU Time per Siklus       | {cpu_time_per_cycle:.3f} ms ({cpu_util_pct:.2f}% host CPU)    |")
    print(f"| Throughput Kriptografi    | {ops_per_sec:,.0f} operasi per detik                 |")
    print("-" * 75)

    print("\n[2] TABEL HASIL PENGUJIAN KETAHANAN KEAMANAN (BAB 4)")
    print("-" * 75)
    print(f"| Skenario Pengujian     | Kondisi Input                | Respon Sistem           | Status |")
    print(f"|:-----------------------|:-----------------------------|:------------------------|:------:|")
    t_status = "PASS" if tamper_passed else "FAIL"
    w_status = "PASS" if wrong_pwd_passed else "FAIL"
    print(f"| Perubahan Ciphertext   | Ubah 1 Byte acak di indeks 35| Ditolak (Tag Mismatch)  |  {t_status}  |")
    print(f"| Password Salah         | Menggunakan Master Key palsu | Ditolak (Akses Dilarang)|  {w_status}  |")
    print("-" * 75)

    all_security_passed = tamper_passed and wrong_pwd_passed
    summary_text = (
        "SELURUH PENGUJIAN KEAMANAN LULUS (FAIL-CLOSED)."
        if all_security_passed
        else "TERDAPAT PENGUJIAN YANG GAGAL!"
    )

    print("\n[3] RINCIAN VERIFIKASI KEAMANAN:")
    print(f"  * Respons Uji Tampering : {tamper_error_msg}")
    print(f"  * Respons Uji Password  : {wrong_pwd_error_msg}")
    print(f"  * Kesimpulan Pengujian  : {summary_text}\n")

    if not all_security_passed:
        sys.exit(1)


if __name__ == "__main__":
    run_benchmark()
