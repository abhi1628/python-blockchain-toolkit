import pytest

from blockchain_toolkit import ecdsa


def test_generator_public_key():
    assert ecdsa.encode_point(ecdsa.public_key(1)) == (
        "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
    )


def test_rfc6979_vector():
    # Widely published secp256k1/SHA-256 vector: key = 1, message "Satoshi Nakamoto".
    signature = ecdsa.sign(1, b"Satoshi Nakamoto")
    assert ecdsa.encode_signature(signature) == (
        "934b1ea10a4b3c1757e2b0c017d0b6143ce3c9a7e6a4a49860d7a6ab210ee3d8"
        "2442ce9d2b916064108014783e923ec36b49743e2ffa1c4496f01a512aafd9e5"
    )


def test_sign_and_verify_roundtrip():
    key = 0xC0FFEE
    point = ecdsa.public_key(key)
    signature = ecdsa.sign(key, b"hello")
    assert ecdsa.verify(point, b"hello", signature)
    assert not ecdsa.verify(point, b"hellO", signature)
    assert not ecdsa.verify(ecdsa.public_key(key + 1), b"hello", signature)


def test_high_s_is_rejected():
    key = 7
    r, s = ecdsa.sign(key, b"msg")
    assert not ecdsa.verify(ecdsa.public_key(key), b"msg", (r, ecdsa.N - s))


@pytest.mark.parametrize("key", [3, 2**128 + 1, ecdsa.N - 1])
def test_point_compression_roundtrip(key):
    point = ecdsa.public_key(key)
    assert ecdsa.decode_point(ecdsa.encode_point(point)) == point


@pytest.mark.parametrize("bad", ["", "zz", "04" + "00" * 32, "02" + "ff" * 32])
def test_decode_point_rejects_garbage(bad):
    with pytest.raises(ecdsa.InvalidKeyError):
        ecdsa.decode_point(bad)


@pytest.mark.parametrize("key", [0, ecdsa.N])
def test_private_key_range(key):
    with pytest.raises(ecdsa.InvalidKeyError):
        ecdsa.public_key(key)
