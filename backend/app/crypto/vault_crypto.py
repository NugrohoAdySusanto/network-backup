"""
Point 1: Database Credential Vault Cryptography Module.
Encrypts and decrypts sensitive database credentials (S3 Secret Keys, Master Passwords)
stored in the PostgreSQL database.

Standards:
- AEAD Cipher: AES-128 in GCM mode (NIST SP 800-38D / NIST FIPS 197)
- Key Derivation: PBKDF2-HMAC-SHA256, 100,000 iterations (RFC 8018) deriving 128-bit key
- Nonce: 12 bytes (96 bits) cryptographically random (CSPRNG)
- Salt: 16 bytes cryptographically random (CSPRNG)
- Authentication Tag: 16 bytes (128 bits) GMAC tag appended to ciphertext
- Additional Authenticated Data (AAD): Envelope prefix [b"NBV1" || salt || nonce] (32 bytes)
- Modern Envelope Format (AES-128-GCM):
    Base64URL([magic (4B, b"NBV1")] || [salt (16B)] || [nonce (12B)] || [ciphertext] || [gmac_tag (16B)])
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings
from app.core.security_errors import (
    CredentialDecryptionError,
    EncryptionError,
    IntegrityVerificationError,
)
from app.core.security_logging import log_security_event
from app.crypto.kdf import derive_key_aes128_gcm

MAGIC_VAULT_HEADER = b"NBV1"


def encrypt_secret(plain_text: str, key_material: str | None = None) -> str:
    """
    Encrypts sensitive credentials stored in DB using AES-128-GCM (AEAD).
    Header [b"NBV1" (4B) || salt (16B) || nonce (12B)] is bound as AAD.

    Envelope format (AES-128-GCM):
      Base64URL([b"NBV1" (4B)] || [salt (16B)] || [nonce (12B)] || [ciphertext + 16B GMAC tag])
    """
    if not plain_text:
        return ""

    secret_key = key_material or settings.app_secret
    if not secret_key:
        log_security_event(
            event_code="SEC_VAULT_ENCRYPT_FAILED",
            component="vault",
            operation="encrypt_secret",
            result="FAILURE",
            error_class="EncryptionError",
            details="Missing secret key",
        )
        raise EncryptionError("App secret key is missing for vault encryption.")

    try:
        salt = os.urandom(16)
        nonce = os.urandom(12)
        enc_key = derive_key_aes128_gcm(secret_key, salt)

        header = MAGIC_VAULT_HEADER + salt + nonce  # 32 bytes AAD
        aesgcm = AESGCM(enc_key)
        raw_data = plain_text.encode("utf-8")
        ciphertext_and_tag = aesgcm.encrypt(nonce, raw_data, header)

        envelope = header + ciphertext_and_tag
        res = base64.urlsafe_b64encode(envelope).decode("utf-8")
        log_security_event(
            event_code="SEC_VAULT_ENCRYPT_SUCCESS",
            component="vault",
            operation="encrypt_secret",
            result="SUCCESS",
        )
        return res
    except Exception as exc:
        log_security_event(
            event_code="SEC_VAULT_ENCRYPT_FAILED",
            component="vault",
            operation="encrypt_secret",
            result="FAILURE",
            error_class=exc.__class__.__name__,
            details="Vault encryption error",
        )
        raise EncryptionError(f"Vault encryption failed: {exc}") from exc


def decrypt_secret(cipher_text: str, key_material: str | None = None) -> str:
    """
    Decrypts database credentials fail-closed using AES-128-GCM AEAD.
    Envelope must begin with magic marker b"NBV1" (minimum 48 bytes base64 decoded).
    """
    if not cipher_text:
        return ""

    secret_key = key_material or settings.app_secret
    if not secret_key:
        log_security_event(
            event_code="SEC_VAULT_DECRYPT_FAILED",
            component="vault",
            operation="decrypt_secret",
            result="FAILURE",
            error_class="CredentialDecryptionError",
            details="Missing secret key",
        )
        raise CredentialDecryptionError("App secret key is missing for vault decryption.")

    try:
        raw = base64.urlsafe_b64decode(cipher_text.encode("utf-8"))
    except Exception as exc:
        log_security_event(
            event_code="SEC_VAULT_DECRYPT_FAILED",
            component="vault",
            operation="decrypt_secret",
            result="FAILURE",
            error_class="CredentialDecryptionError",
            details="Invalid base64 encoding",
        )
        raise CredentialDecryptionError("Invalid base64 encoding for vault ciphertext.") from exc

    if not raw.startswith(MAGIC_VAULT_HEADER) or len(raw) < 48:
        log_security_event(
            event_code="SEC_VAULT_DECRYPT_FAILED",
            component="vault",
            operation="decrypt_secret",
            result="FAILURE",
            error_class="CredentialDecryptionError",
            details="Vault envelope unrecognized or too short",
        )
        raise CredentialDecryptionError("Vault envelope is invalid, too short, or unrecognized format.")

    salt = raw[4:20]
    nonce = raw[20:32]
    ciphertext_and_tag = raw[32:]
    aad = raw[:32]  # Entire header is authenticated via AAD

    enc_key = derive_key_aes128_gcm(secret_key, salt)
    try:
        aesgcm = AESGCM(enc_key)
        decrypted = aesgcm.decrypt(nonce, ciphertext_and_tag, aad)
        res = decrypted.decode("utf-8")
        log_security_event(
            event_code="SEC_VAULT_DECRYPT_SUCCESS",
            component="vault",
            operation="decrypt_secret",
            result="SUCCESS",
        )
        return res
    except InvalidTag:
        # Fallback for pre-migration 256-bit vault records to allow seamless zero-downtime transition
        try:
            legacy_key = hashlib.pbkdf2_hmac("sha256", secret_key.encode("utf-8"), salt, 100_000, dklen=32)
            aesgcm = AESGCM(legacy_key)
            decrypted = aesgcm.decrypt(nonce, ciphertext_and_tag, aad)
            res = decrypted.decode("utf-8")
            log_security_event(
                event_code="SEC_VAULT_DECRYPT_SUCCESS",
                component="vault",
                operation="decrypt_secret_legacy_transition",
                result="SUCCESS",
            )
            return res
        except InvalidTag as exc:
            log_security_event(
                event_code="SEC_VAULT_INTEGRITY_FAILED",
                component="vault",
                operation="decrypt_secret",
                result="FAILURE",
                error_class="IntegrityVerificationError",
                details="Vault authentication tag mismatch or wrong key",
            )
            raise IntegrityVerificationError(
                "Vault authentication failed: invalid secret key or tampered ciphertext."
            ) from exc
    except Exception as exc:
        log_security_event(
            event_code="SEC_VAULT_DECRYPT_FAILED",
            component="vault",
            operation="decrypt_secret",
            result="FAILURE",
            error_class="CredentialDecryptionError",
            details=f"Vault decryption error: {exc}",
        )
        raise CredentialDecryptionError(f"Vault decryption failed: {exc}") from exc
