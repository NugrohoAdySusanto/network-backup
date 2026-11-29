"""
Key Derivation Function (KDF) & Cryptographic Primitives Module.
Standards:
- PBKDF2-HMAC-SHA256 (RFC 8018 / NIST SP 800-132)
- Constant-time comparison to prevent timing attacks.
"""
from __future__ import annotations

import hashlib
import hmac

from app.core.security_errors import SecurityError


def constant_time_equal(left: str, right: str) -> bool:
    """
    Performs constant-time comparison of two strings to prevent timing attacks.
    """
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def derive_key_aes128_gcm(password: str, salt: bytes) -> bytes:
    """
    Derives 16 bytes (128-bit key) using PBKDF2-HMAC-SHA256 (100,000 iterations)
    for AES-128-GCM AEAD encryption.

    Parameters:
        password: Secret passphrase or master key material.
        salt: Exactly 16 cryptographically random bytes.

    Returns:
        bytes: 16 bytes (128 bits) AES-128 key.
    """
    if not password:
        raise SecurityError("Password/key material cannot be empty for key derivation.")
    if not salt or len(salt) != 16:
        raise SecurityError("Salt must be exactly 16 bytes for PBKDF2 key derivation.")

    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=16)
