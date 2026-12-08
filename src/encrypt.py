import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def encrypt(data: bytes) -> bytes:
    nonce = os.urandom(12)
    return nonce + AESGCM(bytes.fromhex(os.environ["ENCRYPTION_KEY"])).encrypt(nonce, data, None)


def decrypt(blob: bytes) -> bytes:
    return AESGCM(bytes.fromhex(os.environ["ENCRYPTION_KEY"])).decrypt(blob[:12], blob[12:], None)
