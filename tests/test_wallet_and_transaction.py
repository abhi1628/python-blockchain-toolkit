import pytest

from blockchain_toolkit import InvalidTransactionError, Transaction, Wallet, verify_signature
from blockchain_toolkit.wallet import is_address


def test_wallet_roundtrip_through_hex(alice):
    restored = Wallet.from_hex(alice.export_private_key())
    assert restored.address == alice.address
    assert restored.public_key == alice.public_key


def test_address_format(alice):
    assert is_address(alice.address)
    assert not is_address("0x123")
    assert not is_address("1x" + "0" * 40)
    assert not is_address("0x" + "g" * 40)


def test_generated_wallets_differ():
    assert Wallet.generate().address != Wallet.generate().address


def test_verify_signature_handles_malformed_input(alice):
    sig = alice.sign(b"data")
    assert verify_signature(alice.public_key, b"data", sig)
    assert not verify_signature("not-a-key", b"data", sig)
    assert not verify_signature(alice.public_key, b"data", "abcd")


def test_signed_transaction_validates(alice, bob):
    tx = Transaction.create(alice, bob.address, 10, fee=1)
    tx.validate()
    assert tx.sender_address == alice.address


def test_tampered_transaction_fails(alice, bob):
    tx = Transaction.create(alice, bob.address, 10)
    tx.amount = 1000
    with pytest.raises(InvalidTransactionError, match="signature"):
        tx.validate()


def test_cannot_sign_with_someone_elses_wallet(alice, bob):
    tx = Transaction(alice.public_key, bob.address, 10)
    with pytest.raises(InvalidTransactionError):
        tx.sign(bob)


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"amount": 0}, "positive"),
        ({"amount": 1.5}, "integer"),
        ({"amount": True}, "integer"),
        ({"fee": -1}, "negative"),
        ({"recipient": "bob"}, "recipient"),
    ],
)
def test_basic_validation(alice, bob, changes, message):
    fields = {"recipient": bob.address, "amount": 5, "fee": 0} | changes
    tx = Transaction(alice.public_key, **fields)
    tx.signature = alice.sign(tx.signing_bytes())
    with pytest.raises(InvalidTransactionError, match=message):
        tx.validate()


def test_unsigned_transaction_rejected(alice, bob):
    with pytest.raises(InvalidTransactionError, match="not signed"):
        Transaction(alice.public_key, bob.address, 5).validate()


def test_dict_roundtrip(alice, bob):
    tx = Transaction.create(alice, bob.address, 3, fee=1, nonce=4)
    data = tx.to_dict()
    clone = Transaction.from_dict(data)
    assert clone == tx
    assert data["tx_id"] == tx.tx_id


def test_from_dict_requires_fields():
    with pytest.raises(InvalidTransactionError, match="missing"):
        Transaction.from_dict({"sender": "x"})


def test_coinbase_ids_are_unique_per_height(miner):
    a = Transaction.coinbase(miner.address, 50, height=1)
    b = Transaction.coinbase(miner.address, 50, height=2)
    a.validate()
    assert a.tx_id != b.tx_id
