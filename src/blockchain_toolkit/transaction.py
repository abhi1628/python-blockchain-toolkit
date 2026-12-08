from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

from .hashing import canonical_json, sha256_hex
from .wallet import Wallet, address_from_public_key, is_address, verify_signature

COINBASE = "coinbase"


class InvalidTransactionError(ValueError):
    pass


@dataclass
class Transaction:
    """A transfer between accounts.

    ``sender`` is the sender's compressed public key, not their address, so
    anyone can check the signature without a key lookup. Amounts are integers
    in the smallest unit to avoid floating-point rounding.

    ``nonce`` is the sender's transaction counter. A transaction is only valid
    when its nonce equals the number of transactions the sender has already
    had confirmed, which stops the same signed transfer being replayed.
    """

    sender: str
    recipient: str
    amount: int
    fee: int = 0
    nonce: int = 0
    timestamp: float = field(default_factory=time.time)
    signature: str | None = None

    @classmethod
    def create(cls, wallet: Wallet, recipient: str, amount: int, fee: int = 0, nonce: int = 0) -> Transaction:
        tx = cls(wallet.public_key, recipient, amount, fee=fee, nonce=nonce)
        tx.sign(wallet)
        return tx

    @classmethod
    def coinbase(cls, recipient: str, amount: int, height: int) -> Transaction:
        # The height goes in the nonce so two coinbase payouts to the same
        # miner never share an id.
        return cls(COINBASE, recipient, amount, fee=0, nonce=height, timestamp=0.0)

    @property
    def is_coinbase(self) -> bool:
        return self.sender == COINBASE

    @property
    def sender_address(self) -> str:
        if self.is_coinbase:
            return COINBASE
        return address_from_public_key(self.sender)

    def payload(self) -> dict[str, Any]:
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount": self.amount,
            "fee": self.fee,
            "nonce": self.nonce,
            "timestamp": self.timestamp,
        }

    def signing_bytes(self) -> bytes:
        return canonical_json(self.payload()).encode()

    @property
    def tx_id(self) -> str:
        return sha256_hex(self.signing_bytes())

    def sign(self, wallet: Wallet) -> None:
        if wallet.public_key != self.sender:
            raise InvalidTransactionError("wallet does not own the sending key")
        self.signature = wallet.sign(self.signing_bytes())

    def validate(self) -> None:
        """Checks that need no ledger: shape, ranges and the signature."""
        if not isinstance(self.amount, int) or isinstance(self.amount, bool):
            raise InvalidTransactionError("amount must be an integer")
        if not isinstance(self.fee, int) or isinstance(self.fee, bool):
            raise InvalidTransactionError("fee must be an integer")
        if self.amount <= 0:
            raise InvalidTransactionError("amount must be positive")
        if self.fee < 0:
            raise InvalidTransactionError("fee cannot be negative")
        if not is_address(self.recipient):
            raise InvalidTransactionError(f"bad recipient address: {self.recipient!r}")
        if self.is_coinbase:
            if self.signature is not None or self.fee:
                raise InvalidTransactionError("coinbase must be unsigned and fee-free")
            return
        if not self.signature:
            raise InvalidTransactionError("transaction is not signed")
        if not verify_signature(self.sender, self.signing_bytes(), self.signature):
            raise InvalidTransactionError("signature does not match sender")

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["tx_id"] = self.tx_id
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Transaction:
        fields = ("sender", "recipient", "amount", "fee", "nonce", "timestamp", "signature")
        missing = [name for name in ("sender", "recipient", "amount") if name not in data]
        if missing:
            raise InvalidTransactionError(f"missing fields: {', '.join(missing)}")
        return cls(**{name: data[name] for name in fields if name in data})
