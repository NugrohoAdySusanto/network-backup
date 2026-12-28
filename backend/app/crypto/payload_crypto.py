"""
Point 3: At-Rest Network Config Payload Cryptography Module.
Encrypts and decrypts captured network device configurations before storing in Ceph S3 object storage.

Standards and Architecture Reference:
- Document: docs/03-design/komponen-flowchart-dan-pengetestan-enkripsi-dekripsi-s3.md
- Compression: DEFLATE via zlib (level=6, RFC 1950) with Adler-32 checksum (Compress-then-Encrypt)
- Master Key (K_master): 16-byte symmetric key loaded from settings.backup_master_key (.env)
- Cryptographic Salt (S): 16 bytes CSPRNG (os.urandom(16)) stored at bytes 0..15 in S3 payload
- Key Derivation Function (KDF): PBKDF2-HMAC-SHA256(K_master, Salt, 100_000, dklen=16) (128-bit key K_file)
- Initialization Vector (IV): 12 bytes CSPRNG (os.urandom(12)) NIST SP 800-38D, stored at bytes 16..27
- AEAD Cipher: AES-128 in GCM mode (NIST SP 800-38D / FIPS 197)
- GMAC Tag (T): 16 bytes (128 bits) authentication tag stored at the last 16 bytes
- Final S3 Envelope Format (Total overhead: 44 bytes):
    [Salt (16B)] || [IV (12B)] || [Ciphertext (M Bytes)] || [Tag GMAC (16B)]
"""
from __future__ import annotations

import hashlib
import os
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.security_errors import (
    DecryptionError,
    EncryptionError,
    IntegrityVerificationError,
    SecurityError,
)
from app.core.security_logging import log_security_event

# Ukuran header dan komponen amplop (envelope) biner S3 dalam satuan byte:
ENVELOPE_HEADER_SIZE = 28  # 16 byte Salt + 12 byte IV (indeks byte 0..27)
SALT_SIZE = 16             # Panjang Salt acak untuk derivasi kunci unik per berkas
IV_SIZE = 12               # Panjang IV / Nonce standar AES-GCM (96 bit, NIST SP 800-38D)
TAG_SIZE = 16              # Panjang Tag autentikasi GMAC (128 bit) di akhir paket
MIN_ENVELOPE_SIZE = SALT_SIZE + IV_SIZE + TAG_SIZE  # 44 byte (ukuran minimum saat ciphertext 0 byte)
PBKDF2_ITERATIONS = 100_000  # Jumlah iterasi PBKDF2-HMAC-SHA256 untuk memperlambat brute-force


def _resolve_master_key(key_material: str | bytes | None = None) -> bytes:
    """
    Menormalkan bahan kunci induk menjadi tepat 16 byte (128 bit) untuk AES-128-GCM:
    - Jika None: membaca nilai settings.backup_master_key dari environment/.env.
    - Input selalu di-hash memakai SHA-256 lalu diambil 16 byte pertama ([:16]).
    """
    # Jika tidak ada argumen kunci yang dikirim, ambil dari konfigurasi aplikasi (.env)
    if key_material is None:
        from app.config import settings
        key_material = getattr(settings, "backup_master_key", "")

    # Jika input sudah bertipe bytes, pastikan tidak kosong lalu hash SHA-256 dan potong 16 byte
    if isinstance(key_material, bytes):
        if not key_material:
            raise SecurityError("Master key cannot be empty.")
        # .digest() mengembalikan 32 byte biner mentah; [:16] mengambil 16 byte pertama (128 bit)
        return hashlib.sha256(key_material).digest()[:16]

    # Jika input bertipe str, buang spasi di awal/akhir (.strip()), ubah ke byte UTF-8, lalu hash SHA-256
    if isinstance(key_material, str):
        key_str = key_material.strip()
        if not key_str:
            raise SecurityError("Master key cannot be empty.")
        return hashlib.sha256(key_str.encode("utf-8")).digest()[:16]

    # Tolak tipe data selain bytes, str, atau None
    raise SecurityError("Invalid key material type for master key.")


def derive_file_key(master_key: bytes, salt: bytes) -> bytes:
    """
    Menurunkan kunci enkripsi khusus per berkas (K_file, 16 byte / 128 bit):
    K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100_000, dklen=16)
    """
    # Pastikan master_key tidak kosong dan panjang salt tepat 16 byte
    if not master_key:
        raise SecurityError("Master key cannot be empty for PBKDF2 key derivation.")
    if not salt or len(salt) != SALT_SIZE:
        raise SecurityError("Salt must be exactly 16 bytes for PBKDF2 key derivation.")
    # hashlib.pbkdf2_hmac menjalankan 100.000 putaran HMAC-SHA256; dklen=16 menghasilkan kunci 16 byte
    return hashlib.pbkdf2_hmac("sha256", master_key, salt, PBKDF2_ITERATIONS, dklen=16)


def encrypt_payload_aes128(
    raw_bytes: bytes,
    key_material: str | bytes | None = None,
    master_password: str | None = None,
) -> bytes:
    """
    Compresses payload using zlib (level 6) and encrypts using AES-128-GCM.

    Pipeline:
    1. Resolve Master Key (K_master) from key_material or settings.backup_master_key.
    2. Compress plaintext: P_comp = zlib.compress(raw_bytes, level=6).
    3. Generate 16-byte CSPRNG Salt.
    4. Derive 16-byte file key: K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100_000, dklen=16).
    5. Generate 12-byte CSPRNG IV.
    6. Encrypt with AES-128-GCM: Ciphertext + 16B Tag = AESGCM(K_file).encrypt(IV, P_comp, None).
    7. Assemble envelope: Salt (16B) || IV (12B) || Ciphertext (M Bytes) || Tag (16B).
       Total fixed overhead = 44 bytes.
    """
    # Pilih parameter key_material jika diisi; jika None gunakan master_password (kompatibilitas pemanggil)
    key = key_material if key_material is not None else master_password
    # Tahap 1: bentuk K_master 16 byte; bila gagal, catat ke log keamanan dan hentikan proses (fail-closed)
    try:
        master_key = _resolve_master_key(key)
    except Exception as exc:
        log_security_event(
            event_code="SEC_PAYLOAD_ENCRYPT_FAILED",
            component="payload",
            operation="encrypt_payload",
            result="FAILURE",
            error_class="EncryptionError",
            details=f"Master key resolution failed: {exc}",
        )
        raise EncryptionError(f"Master key resolution failed: {exc}") from exc

    try:
        # Tahap 2: kompresi raw_bytes memakai zlib DEFLATE level 6 (Compress-then-Encrypt)
        compressed_bytes = zlib.compress(raw_bytes, level=6)
        # Tahap 3: bangkitkan Salt acak 16 byte dari CSPRNG sistem operasi
        salt = os.urandom(SALT_SIZE)  # 16 byte
        # Tahap 4: turunkan kunci unik per berkas (K_file, 16 byte) dari K_master dan Salt
        k_file = derive_file_key(master_key, salt)  # 16 byte
        # Tahap 5: bangkitkan IV / Nonce acak 12 byte dari CSPRNG sistem operasi
        iv = os.urandom(IV_SIZE)  # 12 byte

        # Tahap 6: inisialisasi objek AES-128-GCM dari pustaka cryptography dengan K_file
        aesgcm = AESGCM(k_file)
        # aesgcm.encrypt(iv, data, aad=None) mengembalikan gabungan Ciphertext || Tag GMAC (16 byte)
        ciphertext_and_tag = aesgcm.encrypt(iv, compressed_bytes, None)

        # Catat peristiwa sukses enkripsi (tanpa pernah mencatat isi konfigurasi atau kunci)
        log_security_event(
            event_code="SEC_PAYLOAD_ENCRYPT_SUCCESS",
            component="payload",
            operation="encrypt_payload",
            result="SUCCESS",
            details="AES-128-GCM AEAD payload encryption succeeded (overhead: 44 bytes)",
        )
        # Tahap 7: gabungkan byte menjadi amplop S3: Salt (16B) || IV (12B) || Ciphertext || Tag (16B)
        return salt + iv + ciphertext_and_tag
    except Exception as exc:
        log_security_event(
            event_code="SEC_PAYLOAD_ENCRYPT_FAILED",
            component="payload",
            operation="encrypt_payload",
            result="FAILURE",
            error_class="EncryptionError",
            details=f"Payload encryption error: {exc}",
        )
        raise EncryptionError(f"Payload encryption failed: {exc}") from exc


def decrypt_payload_aes128(
    data: bytes,
    key_material: str | bytes | None = None,
    master_password: str | None = None,
) -> bytes:
    """
    Decrypts configuration payload using AES-128-GCM with fail-closed integrity verification.

    Envelope layout:
      [Salt (16B)] || [IV (12B)] || [Ciphertext (M Bytes)] || [Tag GMAC (16B)]
    Minimum size: 44 bytes (16 + 12 + 0 + 16).
    """
    # Pilih parameter key_material jika diisi; jika None gunakan master_password
    key = key_material if key_material is not None else master_password
    # Tahap 1: bentuk ulang K_master 16 byte; bila gagal, hentikan proses (fail-closed)
    try:
        master_key = _resolve_master_key(key)
    except Exception as exc:
        log_security_event(
            event_code="SEC_PAYLOAD_DECRYPT_FAILED",
            component="payload",
            operation="decrypt_payload",
            result="FAILURE",
            error_class="DecryptionError",
            details=f"Master key resolution failed: {exc}",
        )
        raise DecryptionError(f"Master key resolution failed: {exc}") from exc

    # Tahap 2: tolak paket kosong atau lebih pendek dari 44 byte (16B Salt + 12B IV + 16B Tag)
    if not data or len(data) < MIN_ENVELOPE_SIZE:
        log_security_event(
            event_code="SEC_PAYLOAD_DECRYPT_FAILED",
            component="payload",
            operation="decrypt_payload",
            result="FAILURE",
            error_class="DecryptionError",
            details=f"Payload envelope invalid or shorter than {MIN_ENVELOPE_SIZE} bytes",
        )
        raise DecryptionError(
            f"Payload envelope is invalid or too short (minimum {MIN_ENVELOPE_SIZE} bytes: 16B Salt + 12B IV + 16B Tag)."
        )

    # Tahap 3: potong (slice) amplop biner S3 sesuai offset tetap:
    salt = data[:SALT_SIZE]                         # Indeks byte 0..15  (16 byte Salt)
    iv = data[SALT_SIZE:ENVELOPE_HEADER_SIZE]       # Indeks byte 16..27 (12 byte IV)
    ciphertext_and_tag = data[ENVELOPE_HEADER_SIZE:]  # Indeks byte 28..akhir (Ciphertext + 16 byte Tag GMAC)

    # Tahap 4: turunkan kembali K_file 16 byte memakai K_master dan Salt dari amplop
    k_file = derive_file_key(master_key, salt)

    # Tahap 5: verifikasi autentikasi Tag GMAC dan dekripsi AES-128-GCM via pustaka cryptography
    try:
        aesgcm = AESGCM(k_file)
        # AESGCM.decrypt memeriksa Tag GMAC 16 byte di akhir ciphertext_and_tag;
        # jika kunci salah atau ada byte yang berubah, InvalidTag dilempar dan data tidak diteruskan ke dekompresi
        compressed = aesgcm.decrypt(iv, ciphertext_and_tag, None)
    except InvalidTag as exc:
        log_security_event(
            event_code="SEC_PAYLOAD_INTEGRITY_FAILED",
            component="payload",
            operation="decrypt_payload_gcm",
            result="FAILURE",
            error_class="IntegrityVerificationError",
            details="Payload GCM authentication tag mismatch or wrong key",
        )
        raise IntegrityVerificationError(
            "Payload authentication failed: invalid key material or corrupted ciphertext/tag."
        ) from exc
    except Exception as exc:
        log_security_event(
            event_code="SEC_PAYLOAD_DECRYPT_FAILED",
            component="payload",
            operation="decrypt_payload_gcm",
            result="FAILURE",
            error_class="DecryptionError",
            details=f"Payload GCM decryption error: {exc}",
        )
        raise DecryptionError(f"Payload AES-128-GCM decryption failed: {exc}") from exc

    # Tahap 6: dekompresi stream zlib kembali menjadi byte konfigurasi asli (raw_bytes)
    try:
        decompressed = zlib.decompress(compressed)
        log_security_event(
            event_code="SEC_PAYLOAD_DECRYPT_SUCCESS",
            component="payload",
            operation="decrypt_payload_zlib",
            result="SUCCESS",
        )
        return decompressed
    except Exception as zerr:
        log_security_event(
            event_code="SEC_PAYLOAD_DECRYPT_FAILED",
            component="payload",
            operation="decrypt_payload_zlib",
            result="FAILURE",
            error_class="DecryptionError",
            details=f"Decompression failed: {zerr}",
        )
        raise DecryptionError(f"Decompression of decrypted payload failed: {zerr}") from zerr
