from __future__ import annotations

import hashlib
import secrets

from . import ecdsa


def address_from_public_key(public_key_hex: str) -> str:
    """Last 20 bytes of SHA-256(pubkey), Ethereum-style formatting."""
    digest = hashlib.sha256(bytes.fromhex(public_key_hex)).hexdigest()
    return "0x" + digest[-40:]


def is_address(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 42 or not value.startswith("0x"):
        return False
    try:
        int(value[2:], 16)
    except ValueError:
        return False
    return True


class Wallet:
    """A secp256k1 key pair plus the address derived from it."""

    def __init__(self, private_key: int):
        self._private_key = private_key
        self._public_point = ecdsa.public_key(private_key)
        self.public_key = ecdsa.encode_point(self._public_point)
        self.address = address_from_public_key(self.public_key)

    @classmethod
    def generate(cls) -> Wallet:
        return cls(secrets.randbelow(ecdsa.N - 1) + 1)

    @classmethod
    def from_hex(cls, private_key_hex: str) -> Wallet:
        return cls(int(private_key_hex, 16))

    def export_private_key(self) -> str:
        return f"{self._private_key:064x}"

    def sign(self, message: bytes) -> str:
        return ecdsa.encode_signature(ecdsa.sign(self._private_key, message))

    def __repr__(self) -> str:
        return f"Wallet(address={self.address!r})"


def verify_signature(public_key_hex: str, message: bytes, signature_hex: str) -> bool:
    try:
        point = ecdsa.decode_point(public_key_hex)
        signature = ecdsa.decode_signature(signature_hex)
    except ValueError:
        return False
    return ecdsa.verify(point, message, signature)
