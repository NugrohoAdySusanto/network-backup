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

ENVELOPE_HEADER_SIZE = 28  # 16 bytes Salt + 12 bytes IV
SALT_SIZE = 16
IV_SIZE = 12
TAG_SIZE = 16
MIN_ENVELOPE_SIZE = SALT_SIZE + IV_SIZE + TAG_SIZE  # 44 bytes
PBKDF2_ITERATIONS = 100_000


def _resolve_master_key(key_material: str | bytes | None = None) -> bytes:
    """
    Resolves a 16-byte (128-bit) symmetric master key for AES-128-GCM derivation:
    - If None: read from settings.backup_master_key.
    - If 16 raw bytes: used directly.
    - If 32-character hex string (16 bytes hex): decoded directly.
    - If 64-character hex string (32 bytes hex DEK): decoded and truncated/hashed to 16 bytes.
    - Otherwise (passphrase/raw bytes): hashed with single-pass SHA-256 and truncated to 16 bytes.
    """
    if key_material is None:
        from app.config import settings
        key_material = getattr(settings, "backup_master_key", "")

    if isinstance(key_material, bytes):
        if not key_material:
            raise SecurityError("Master key cannot be empty.")
        if len(key_material) == 16:
            return key_material
        return hashlib.sha256(key_material).digest()[:16]

    if isinstance(key_material, str):
        key_str = key_material.strip()
        if not key_str:
            raise SecurityError("Master key cannot be empty.")
        if len(key_str) == 32:
            try:
                return bytes.fromhex(key_str)
            except ValueError:
                pass
        elif len(key_str) == 64:
            try:
                return bytes.fromhex(key_str)[:16]
            except ValueError:
                pass
        return hashlib.sha256(key_str.encode("utf-8")).digest()[:16]

    raise SecurityError("Invalid key material type for master key.")


def derive_file_key(master_key: bytes, salt: bytes) -> bytes:
    """
    Derives a 16-byte (128-bit) file encryption key (K_file):
    K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100_000, dklen=16)
    """
    if not master_key:
        raise SecurityError("Master key cannot be empty for PBKDF2 key derivation.")
    if not salt or len(salt) != SALT_SIZE:
        raise SecurityError("Salt must be exactly 16 bytes for PBKDF2 key derivation.")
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
    key = key_material if key_material is not None else master_password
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
        compressed_bytes = zlib.compress(raw_bytes, level=6)
        salt = os.urandom(SALT_SIZE)  # 16 bytes
        k_file = derive_file_key(master_key, salt)  # 16 bytes
        iv = os.urandom(IV_SIZE)  # 12 bytes

        aesgcm = AESGCM(k_file)
        # AESGCM.encrypt returns ciphertext concatenated with 16-byte authentication tag
        ciphertext_and_tag = aesgcm.encrypt(iv, compressed_bytes, None)

        log_security_event(
            event_code="SEC_PAYLOAD_ENCRYPT_SUCCESS",
            component="payload",
            operation="encrypt_payload",
            result="SUCCESS",
            details="AES-128-GCM AEAD payload encryption succeeded (overhead: 44 bytes)",
        )
        # Envelope: Salt (16B) + IV (12B) + Ciphertext + Tag (16B)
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
    key = key_material if key_material is not None else master_password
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

    salt = data[:SALT_SIZE]  # 0..15 (16B)
    iv = data[SALT_SIZE:ENVELOPE_HEADER_SIZE]  # 16..27 (12B)
    ciphertext_and_tag = data[ENVELOPE_HEADER_SIZE:]  # 28..end (Ciphertext + 16B Tag)

    k_file = derive_file_key(master_key, salt)

    try:
        aesgcm = AESGCM(k_file)
        # AESGCM.decrypt validates the GMAC tag at the end of ciphertext_and_tag.
        # If tampered or wrong key, raises InvalidTag (Gate 1: GMAC Verification)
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

    # Decompress zlib stream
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
