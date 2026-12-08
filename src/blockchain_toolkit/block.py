from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .hashing import hash_object
from .merkle import merkle_root
from .transaction import Transaction


def meets_difficulty(block_hash: str, difficulty: int) -> bool:
    """Difficulty is the number of leading hex zeros the hash must have."""
    return block_hash.startswith("0" * difficulty)


@dataclass
class Block:
    index: int
    previous_hash: str
    transactions: list[Transaction]
    difficulty: int
    timestamp: float = field(default_factory=time.time)
    nonce: int = 0

    @property
    def merkle_root(self) -> str:
        return merkle_root([tx.tx_id for tx in self.transactions])

    def header(self) -> dict[str, Any]:
        # Transactions are committed to through the Merkle root, so the
        # header stays small no matter how many transactions the block holds.
        return {
            "index": self.index,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "difficulty": self.difficulty,
            "timestamp": self.timestamp,
            "nonce": self.nonce,
        }

    @property
    def hash(self) -> str:
        return hash_object(self.header())

    def mine(self, max_nonce: int | None = None) -> str:
        """Search nonces until the hash meets the difficulty target."""
        header = self.header()
        while True:
            block_hash = hash_object(header)
            if meets_difficulty(block_hash, self.difficulty):
                self.nonce = header["nonce"]
                return block_hash
            header["nonce"] += 1
            if max_nonce is not None and header["nonce"] > max_nonce:
                raise RuntimeError(f"no valid nonce found up to {max_nonce}")

    def to_dict(self) -> dict[str, Any]:
        data = self.header()
        data["hash"] = self.hash
        data["transactions"] = [tx.to_dict() for tx in self.transactions]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Block:
        return cls(
            index=data["index"],
            previous_hash=data["previous_hash"],
            transactions=[Transaction.from_dict(tx) for tx in data["transactions"]],
            difficulty=data["difficulty"],
            timestamp=data["timestamp"],
            nonce=data["nonce"],
        )
