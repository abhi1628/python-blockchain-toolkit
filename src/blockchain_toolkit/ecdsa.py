"""ECDSA over secp256k1, written out by hand.

This is the same curve Bitcoin and Ethereum use. The arithmetic is plain
Python integers so every step is visible; it is not constant-time and should
not guard anything of value. Nonces are derived with RFC 6979, so signing the
same message with the same key always gives the same signature.
"""

from __future__ import annotations

import hashlib
import hmac

# Curve parameters: y^2 = x^3 + 7 over the prime field P.
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)

Point = tuple[int, int] | None  # None is the point at infinity


class InvalidKeyError(ValueError):
    pass


def point_add(a: Point, b: Point) -> Point:
    if a is None:
        return b
    if b is None:
        return a
    x1, y1 = a
    x2, y2 = b
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if a == b:
        slope = 3 * x1 * x1 * pow(2 * y1, -1, P)
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, P)
    x3 = (slope * slope - x1 - x2) % P
    y3 = (slope * (x1 - x3) - y1) % P
    return (x3, y3)


def scalar_mult(k: int, point: Point = G) -> Point:
    result = None
    addend = point
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    return result


def is_on_curve(point: Point) -> bool:
    if point is None:
        return True
    x, y = point
    return (y * y - x * x * x - 7) % P == 0


def public_key(private_key: int) -> tuple[int, int]:
    if not 1 <= private_key < N:
        raise InvalidKeyError("private key out of range")
    return scalar_mult(private_key)


def encode_point(point: tuple[int, int]) -> str:
    """SEC1 compressed encoding, as hex (66 characters)."""
    x, y = point
    prefix = "03" if y & 1 else "02"
    return prefix + f"{x:064x}"


def decode_point(encoded: str) -> tuple[int, int]:
    try:
        raw = bytes.fromhex(encoded)
    except ValueError as exc:
        raise InvalidKeyError("public key is not hex") from exc
    if len(raw) != 33 or raw[0] not in (2, 3):
        raise InvalidKeyError("expected a 33-byte compressed public key")
    x = int.from_bytes(raw[1:], "big")
    if x >= P:
        raise InvalidKeyError("x coordinate out of range")
    y = pow((x * x * x + 7) % P, (P + 1) // 4, P)
    if (y * y - x * x * x - 7) % P != 0:
        raise InvalidKeyError("point is not on the curve")
    if (y & 1) != (raw[0] & 1):
        y = P - y
    return (x, y)


def _deterministic_k(private_key: int, digest: bytes) -> int:
    """RFC 6979 section 3.2, with HMAC-SHA256."""
    x = private_key.to_bytes(32, "big")
    h = (int.from_bytes(digest, "big") % N).to_bytes(32, "big")
    v = b"\x01" * 32
    k = b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + h, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + h, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest()
        candidate = int.from_bytes(v, "big")
        if 1 <= candidate < N:
            return candidate
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()


def sign(private_key: int, message: bytes) -> tuple[int, int]:
    digest = hashlib.sha256(message).digest()
    z = int.from_bytes(digest, "big")
    k = _deterministic_k(private_key, digest)
    r = scalar_mult(k)[0] % N
    s = pow(k, -1, N) * (z + r * private_key) % N
    # Use the low-s form so each signature has exactly one valid encoding.
    if s > N // 2:
        s = N - s
    return r, s


def verify(public: tuple[int, int], message: bytes, signature: tuple[int, int]) -> bool:
    r, s = signature
    if not (1 <= r < N and 1 <= s <= N // 2):
        return False
    if not is_on_curve(public):
        return False
    z = int.from_bytes(hashlib.sha256(message).digest(), "big")
    w = pow(s, -1, N)
    point = point_add(scalar_mult(z * w % N), scalar_mult(r * w % N, public))
    return point is not None and point[0] % N == r


def encode_signature(signature: tuple[int, int]) -> str:
    r, s = signature
    return f"{r:064x}{s:064x}"


def decode_signature(encoded: str) -> tuple[int, int]:
    if len(encoded) != 128:
        raise ValueError("signature must be 64 bytes of hex")
    return int(encoded[:64], 16), int(encoded[64:], 16)
