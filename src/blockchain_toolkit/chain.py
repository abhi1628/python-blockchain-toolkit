from __future__ import annotations

import json
import time
from itertools import pairwise
from pathlib import Path

from .block import Block, meets_difficulty
from .mempool import Mempool
from .transaction import InvalidTransactionError, Transaction
from .wallet import is_address

GENESIS_PREVIOUS_HASH = "0" * 64


class ChainValidationError(ValueError):
    pass


class Ledger:
    """Account balances and nonces, built by replaying blocks."""

    def __init__(self):
        self.balances: dict[str, int] = {}
        self.nonces: dict[str, int] = {}

    def copy(self) -> Ledger:
        clone = Ledger()
        clone.balances = dict(self.balances)
        clone.nonces = dict(self.nonces)
        return clone

    def balance(self, address: str) -> int:
        return self.balances.get(address, 0)

    def nonce(self, address: str) -> int:
        return self.nonces.get(address, 0)

    def check(self, tx: Transaction) -> None:
        sender = tx.sender_address
        expected = self.nonce(sender)
        if tx.nonce != expected:
            raise InvalidTransactionError(f"nonce {tx.nonce} does not match expected {expected}")
        if self.balance(sender) < tx.amount + tx.fee:
            raise InvalidTransactionError(
                f"insufficient funds: has {self.balance(sender)}, needs {tx.amount + tx.fee}"
            )

    def apply(self, tx: Transaction) -> None:
        if tx.is_coinbase:
            self.balances[tx.recipient] = self.balance(tx.recipient) + tx.amount
            return
        self.check(tx)
        sender = tx.sender_address
        self.balances[sender] -= tx.amount + tx.fee
        self.balances[tx.recipient] = self.balance(tx.recipient) + tx.amount
        self.nonces[sender] = self.nonce(sender) + 1


class Blockchain:
    def __init__(self, difficulty: int = 3, block_reward: int = 50, max_block_txs: int = 100):
        if difficulty < 0:
            raise ValueError("difficulty cannot be negative")
        self.difficulty = difficulty
        self.block_reward = block_reward
        self.max_block_txs = max_block_txs
        self.blocks: list[Block] = [self.genesis_block()]
        self.ledger = Ledger()
        self.mempool = Mempool()

    @staticmethod
    def genesis_block() -> Block:
        # Fixed timestamp and no proof of work, so every node agrees on it.
        return Block(0, GENESIS_PREVIOUS_HASH, [], difficulty=0, timestamp=0.0)

    @property
    def tip(self) -> Block:
        return self.blocks[-1]

    @property
    def height(self) -> int:
        return len(self.blocks) - 1

    def balance_of(self, address: str) -> int:
        return self.ledger.balance(address)

    def next_nonce(self, address: str) -> int:
        """The nonce the address should use for its next transaction,
        counting ones already waiting in the mempool."""
        pending = sum(1 for tx in self.mempool if tx.sender_address == address)
        return self.ledger.nonce(address) + pending

    def submit_transaction(self, tx: Transaction) -> str:
        if tx.is_coinbase:
            raise InvalidTransactionError("coinbase transactions are created by miners only")
        tx.validate()
        # Check against the confirmed ledger plus everything this sender
        # already has pending, so they cannot double-spend through the mempool.
        scratch = self.ledger.copy()
        pending = sorted(
            (p for p in self.mempool if p.sender_address == tx.sender_address),
            key=lambda p: p.nonce,
        )
        for earlier in pending:
            scratch.apply(earlier)
        scratch.check(tx)
        self.mempool.add(tx)
        return tx.tx_id

    def _select_transactions(self) -> list[Transaction]:
        """Pick the highest-fee transactions that are valid in sequence.

        A high-fee transaction may depend on a lower-fee one from the same
        sender (nonce order), so keep sweeping until nothing more fits.
        """
        scratch = self.ledger.copy()
        chosen: list[Transaction] = []
        remaining = self.mempool.by_fee()
        progress = True
        while progress and len(chosen) < self.max_block_txs:
            progress = False
            for tx in list(remaining):
                if len(chosen) >= self.max_block_txs:
                    break
                try:
                    scratch.apply(tx)
                except InvalidTransactionError:
                    continue
                chosen.append(tx)
                remaining.remove(tx)
                progress = True
        return chosen

    def mine_block(self, miner_address: str) -> Block:
        if not is_address(miner_address):
            raise ValueError(f"bad miner address: {miner_address!r}")
        selected = self._select_transactions()
        fees = sum(tx.fee for tx in selected)
        reward = Transaction.coinbase(miner_address, self.block_reward + fees, self.height + 1)
        block = Block(
            index=self.height + 1,
            previous_hash=self.tip.hash,
            transactions=[reward, *selected],
            difficulty=self.difficulty,
            timestamp=max(time.time(), self.tip.timestamp),
        )
        block.mine()
        self.add_block(block)
        return block

    def _validate_block(self, block: Block, previous: Block, ledger: Ledger) -> None:
        """Validate ``block`` on top of ``previous`` and apply it to ``ledger``."""
        where = f"block {block.index}"
        if block.index != previous.index + 1:
            raise ChainValidationError(f"{where}: index does not follow {previous.index}")
        if block.previous_hash != previous.hash:
            raise ChainValidationError(f"{where}: previous_hash does not match block {previous.index}")
        if block.difficulty != self.difficulty:
            raise ChainValidationError(f"{where}: difficulty {block.difficulty} != {self.difficulty}")
        if not meets_difficulty(block.hash, block.difficulty):
            raise ChainValidationError(f"{where}: hash does not meet difficulty")
        if block.timestamp < previous.timestamp:
            raise ChainValidationError(f"{where}: timestamp goes backwards")
        if not block.transactions or not block.transactions[0].is_coinbase:
            raise ChainValidationError(f"{where}: first transaction must be the coinbase")
        if len(block.transactions) - 1 > self.max_block_txs:
            raise ChainValidationError(f"{where}: too many transactions")

        coinbase, *transfers = block.transactions
        seen = set()
        for tx in block.transactions:
            if tx.tx_id in seen:
                raise ChainValidationError(f"{where}: duplicate transaction {tx.tx_id[:12]}")
            seen.add(tx.tx_id)
        try:
            coinbase.validate()
            if coinbase.nonce != block.index:
                raise InvalidTransactionError("coinbase height does not match block")
            for tx in transfers:
                if tx.is_coinbase:
                    raise InvalidTransactionError("only one coinbase allowed")
                tx.validate()
                ledger.apply(tx)
        except InvalidTransactionError as exc:
            raise ChainValidationError(f"{where}: {exc}") from exc

        expected_reward = self.block_reward + sum(tx.fee for tx in transfers)
        if coinbase.amount != expected_reward:
            raise ChainValidationError(
                f"{where}: coinbase pays {coinbase.amount}, expected {expected_reward}"
            )
        ledger.apply(coinbase)

    def add_block(self, block: Block) -> None:
        """Append a block received from elsewhere, after full validation."""
        ledger = self.ledger.copy()
        self._validate_block(block, self.tip, ledger)
        self.blocks.append(block)
        self.ledger = ledger
        self.mempool.remove(tx.tx_id for tx in block.transactions)
        self._drop_stale_transactions()

    def _drop_stale_transactions(self) -> None:
        stale = [tx.tx_id for tx in self.mempool if tx.nonce < self.ledger.nonce(tx.sender_address)]
        self.mempool.remove(stale)

    def validate(self, blocks: list[Block] | None = None) -> Ledger:
        """Replay ``blocks`` (default: this chain) from genesis.

        Returns the resulting ledger, or raises ChainValidationError naming
        the first problem found.
        """
        blocks = self.blocks if blocks is None else blocks
        if not blocks or blocks[0].hash != self.genesis_block().hash:
            raise ChainValidationError("genesis block does not match")
        ledger = Ledger()
        for previous, block in pairwise(blocks):
            self._validate_block(block, previous, ledger)
        return ledger

    def is_valid(self) -> bool:
        try:
            self.validate()
        except ChainValidationError:
            return False
        return True

    def replace_chain(self, candidate: list[Block]) -> bool:
        """Longest-valid-chain rule. Returns True if ``candidate`` was adopted."""
        if len(candidate) <= len(self.blocks):
            return False
        try:
            ledger = self.validate(candidate)
        except ChainValidationError:
            return False
        self.blocks = list(candidate)
        self.ledger = ledger
        confirmed = {tx.tx_id for block in candidate for tx in block.transactions}
        self.mempool.remove(confirmed)
        self._drop_stale_transactions()
        return True

    def to_dict(self) -> dict:
        return {
            "difficulty": self.difficulty,
            "block_reward": self.block_reward,
            "max_block_txs": self.max_block_txs,
            "blocks": [block.to_dict() for block in self.blocks],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Blockchain:
        chain = cls(
            difficulty=data["difficulty"],
            block_reward=data["block_reward"],
            max_block_txs=data.get("max_block_txs", 100),
        )
        blocks = [Block.from_dict(b) for b in data["blocks"]]
        for stored, block in zip(data["blocks"], blocks, strict=True):
            if stored.get("hash") not in (None, block.hash):
                raise ChainValidationError(f"block {block.index}: stored hash does not match contents")
        chain.ledger = chain.validate(blocks)
        chain.blocks = blocks
        return chain

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2))

    @classmethod
    def load(cls, path: str | Path) -> Blockchain:
        return cls.from_dict(json.loads(Path(path).read_text()))
