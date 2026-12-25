"""
Unit tests for modular cryptographic package (app.crypto).
Verifies that each of the 3 encryption points functions as a standalone AES-128-GCM module:
- Point 1: Database Vault Cryptography (vault_crypto.py - AES-128-GCM)
- Point 2: S3 Repository Manifest Envelope (manifest_crypto.py - AES-128-GCM)
- Point 3: At-Rest Network Config Payload (payload_crypto.py - AES-128-GCM)
- Key Derivation: PBKDF2-HMAC-SHA256 (kdf.py - 128-bit key)
"""
import pytest
from app.crypto.kdf import constant_time_equal, derive_key_aes128_gcm
from app.crypto.manifest_crypto import (
    create_repo_manifest,
    verify_and_read_repo_manifest,
)
from app.crypto.payload_crypto import (
    PBKDF2_ITERATIONS,
    _resolve_master_key,
    decrypt_payload_aes128,
    derive_file_key,
    encrypt_payload_aes128,
)
from app.crypto.vault_crypto import (
    decrypt_secret,
    encrypt_secret,
)
from app.core.security_errors import (
    CredentialDecryptionError,
    DecryptionError,
    EncryptionError,
    IntegrityVerificationError,
    RepositoryManifestVerificationError,
)


def test_kdf_standalone():
    """Verify PBKDF2-HMAC-SHA256 key derivation produces a 16-byte (128-bit) key."""
    salt = b"0123456789abcdef"
    enc_key = derive_key_aes128_gcm("MyTestPassword123!", salt)
    assert len(enc_key) == 16

    # Constant time equal
    assert constant_time_equal("secret_token_123", "secret_token_123") is True
    assert constant_time_equal("secret_token_123", "secret_token_456") is False


def test_point1_vault_crypto_roundtrip():
    """Point 1: Test DB Vault AES-128-GCM (AEAD) encryption, tamper detection, and fail-closed security."""
    import base64

    secret_text = "s3_aws_secret_key_super_confidential_999!"
    custom_master = "MasterKeyForVault123!@#"

    # Encrypt with custom key
    encrypted = encrypt_secret(secret_text, key_material=custom_master)
    assert isinstance(encrypted, str)
    assert encrypted != secret_text

    # Verify modern envelope format: begins with magic b"NBV1"
    raw = base64.urlsafe_b64decode(encrypted.encode("utf-8"))
    assert raw[:4] == b"NBV1"
    assert len(raw) >= 48

    # Decrypt with custom key
    decrypted = decrypt_secret(encrypted, key_material=custom_master)
    assert decrypted == secret_text

    # Decrypt with wrong key fails with IntegrityVerificationError
    with pytest.raises(IntegrityVerificationError):
        decrypt_secret(encrypted, key_material="WrongPassword12345!")

    # Tamper nonce in AAD header (byte 25) -> fails integrity verification
    tampered_nonce = bytearray(raw)
    tampered_nonce[25] ^= 0x01
    with pytest.raises(IntegrityVerificationError):
        decrypt_secret(base64.urlsafe_b64encode(tampered_nonce).decode("utf-8"), key_material=custom_master)

    # Tamper ciphertext / tag (last byte) -> fails integrity verification
    tampered_tag = bytearray(raw)
    tampered_tag[-1] ^= 0x01
    with pytest.raises(IntegrityVerificationError):
        decrypt_secret(base64.urlsafe_b64encode(tampered_tag).decode("utf-8"), key_material=custom_master)


def test_point2_manifest_envelope_crypto_roundtrip():
    """Point 2: Test S3 Repository Manifest AES-128-GCM envelope encryption and rotation."""
    master_kek = "MasterPasswordRepoKEK987#"
    repo_id = "repo-uuid-test-1234"

    # Create manifest
    manifest_bytes = create_repo_manifest(master_kek, repo_id=repo_id)
    assert isinstance(manifest_bytes, bytes)
    assert len(manifest_bytes) >= 80

    # Modern format magic header NBM1
    assert manifest_bytes[:4] == b"NBM1"

    # Verify and parse manifest (new manifests do not store payload DEK inside S3)
    parsed = verify_and_read_repo_manifest(manifest_bytes, master_kek)
    assert parsed["magic"] == "NETWORK_BACKUP_REPO_V1"
    assert parsed["cipher"] == "AES-128-GCM"
    assert parsed["repo_id"] == repo_id
    assert "dek" not in parsed
    assert "dek_hex" not in parsed

    # Fallback resolution uses caller master password when manifest embeds no DEK
    assert (parsed.get("dek") or parsed.get("dek_hex") or master_kek) == master_kek

    # Legacy manifest with embedded DEK is still readable
    legacy_manifest = create_repo_manifest(master_kek, repo_id=repo_id, dek="0123456789abcdef0123456789abcdef")
    legacy_parsed = verify_and_read_repo_manifest(legacy_manifest, master_kek)
    assert legacy_parsed["dek"] == "0123456789abcdef0123456789abcdef"

    # Verify fail-closed with wrong master password
    with pytest.raises(RepositoryManifestVerificationError):
        verify_and_read_repo_manifest(manifest_bytes, "IncorrectMasterPass!")

    # Tamper nonce in AAD header (byte 25) -> fails manifest verification
    tampered_nonce = bytearray(manifest_bytes)
    tampered_nonce[25] ^= 0x01
    with pytest.raises(RepositoryManifestVerificationError):
        verify_and_read_repo_manifest(bytes(tampered_nonce), master_kek)

    # Tamper tag (last byte) -> fails manifest verification
    tampered_tag = bytearray(manifest_bytes)
    tampered_tag[-1] ^= 0x01
    with pytest.raises(RepositoryManifestVerificationError):
        verify_and_read_repo_manifest(bytes(tampered_tag), master_kek)


def test_point3_payload_crypto_roundtrip(monkeypatch):
    """Point 3: Test At-Rest Network Config Payload zlib compression + AES-128-GCM (AEAD)."""
    import hashlib
    from app.config import settings

    master_raw = b"0123456789abcdef"
    salt_sample = b"fedcba9876543210"
    expected_k_file = hashlib.pbkdf2_hmac("sha256", master_raw, salt_sample, PBKDF2_ITERATIONS, dklen=16)
    assert derive_file_key(master_raw, salt_sample) == expected_k_file
    assert PBKDF2_ITERATIONS == 100_000

    # All key formats (16-byte raw bytes, 32/64-char hex strings) must be hashed with SHA-256[:16]
    hex32 = "4f8a9c2b1e7d3a5f6e8c0b2d4a6f8e1a"
    hex64 = "4f8a9c2b1e7d3a5f6e8c0b2d4a6f8e1a0123456789abcdef0123456789abcdef"
    assert _resolve_master_key(master_raw) == hashlib.sha256(master_raw).digest()[:16]
    assert _resolve_master_key(hex32) == hashlib.sha256(hex32.encode("utf-8")).digest()[:16]
    assert _resolve_master_key(hex64) == hashlib.sha256(hex64.encode("utf-8")).digest()[:16]

    config_data = b"hostname Core-Switch-01\ninterface GigabitEthernet0/1\n switchport mode access\n vlan 10\n"
    key_material = "4f8a9c2b1e7d3a5f6e8c0b2d4a6f8e1a"

    # Encrypt payload with AES-128-GCM (44 bytes fixed overhead: 16B Salt + 12B IV + 16B Tag)
    encrypted_blob = encrypt_payload_aes128(config_data, key_material=key_material)
    assert isinstance(encrypted_blob, bytes)
    assert encrypted_blob != config_data
    assert len(encrypted_blob) >= 44

    # Verify envelope structure: Salt (16B) || IV (12B) || Ciphertext (M Bytes) || Tag (16B)
    salt = encrypted_blob[:16]
    iv = encrypted_blob[16:28]
    assert len(salt) == 16
    assert len(iv) == 12

    # Decrypt payload
    decrypted_config = decrypt_payload_aes128(encrypted_blob, key_material=key_material)
    assert decrypted_config == config_data

    # Fail closed on explicit empty key even if settings.backup_master_key is configured
    monkeypatch.setattr(settings, "backup_master_key", key_material)
    with pytest.raises(EncryptionError):
        encrypt_payload_aes128(config_data, key_material="")
    with pytest.raises(DecryptionError):
        decrypt_payload_aes128(encrypted_blob, key_material="")
    with pytest.raises(EncryptionError):
        encrypt_payload_aes128(config_data, master_password="")

    # Encrypt/Decrypt using configured settings.backup_master_key
    encrypted_default = encrypt_payload_aes128(config_data)
    decrypted_default = decrypt_payload_aes128(encrypted_default)
    assert decrypted_default == config_data

    # Fail closed when settings.backup_master_key is empty
    monkeypatch.setattr(settings, "backup_master_key", "")
    with pytest.raises(EncryptionError):
        encrypt_payload_aes128(config_data)

    # Fail closed on wrong key
    with pytest.raises(IntegrityVerificationError):
        decrypt_payload_aes128(encrypted_blob, key_material="99999999999999999999999999999999")

    # Fail closed on tamper: tamper GMAC tag (last byte)
    tampered_tag = bytearray(encrypted_blob)
    tampered_tag[-1] ^= 0x01
    with pytest.raises(IntegrityVerificationError):
        decrypt_payload_aes128(bytes(tampered_tag), key_material=key_material)

    # Fail closed on tamper: tamper IV (byte 20 within 16..27 IV)
    tampered_iv = bytearray(encrypted_blob)
    tampered_iv[20] ^= 0x01
    with pytest.raises(IntegrityVerificationError):
        decrypt_payload_aes128(bytes(tampered_iv), key_material=key_material)

    # Fail closed on tamper: tamper Salt (byte 5 within 0..15 Salt)
    tampered_salt = bytearray(encrypted_blob)
    tampered_salt[5] ^= 0x01
    with pytest.raises(IntegrityVerificationError):
        decrypt_payload_aes128(bytes(tampered_salt), key_material=key_material)

    # Fail closed on corrupt envelope or too short (< 44 bytes)
    with pytest.raises(DecryptionError):
        decrypt_payload_aes128(b"TOO_SHORT", key_material=key_material)


def test_integrated_3points_flow():
    """Simulate full lifecycle: Vault master_password -> Manifest check -> Encrypted Config Payload (outside-S3 key + per-file Salt)."""
    # 1. Database Vault stores Master Password encrypted under APP_SECRET
    app_secret = "ClusterAppSecret2026!"
    master_password = "UserEnteredMasterPassword@2026"
    stored_in_db = encrypt_secret(master_password, key_material=app_secret)

    # 2. Worker decrypts master password from DB Vault
    recovered_master = decrypt_secret(stored_in_db, key_material=app_secret)
    assert recovered_master == master_password

    # 3. Manifest on S3 acts strictly as initialization/unlock verifier without embedded payload DEK
    manifest_bytes = create_repo_manifest(recovered_master, repo_id="repo-01")
    manifest = verify_and_read_repo_manifest(manifest_bytes, recovered_master)
    assert "dek" not in manifest

    # 4. Worker encrypts network configuration using key derived outside S3 from recovered_master (+ random per-file Salt -> K_file)
    raw_config = b"sysname Router-HQ\nospf 1\n area 0.0.0.0\n  network 10.0.0.0 0.0.0.255\n"
    s3_object = encrypt_payload_aes128(raw_config, key_material=recovered_master)

    # 5. User downloads config: worker decrypts s3_object using recovered_master derived outside S3
    downloaded = decrypt_payload_aes128(s3_object, key_material=recovered_master)
    assert downloaded == raw_config
