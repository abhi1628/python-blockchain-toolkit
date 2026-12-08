from __future__ import annotations

from .transaction import Transaction


class MempoolError(ValueError):
    pass


class Mempool:
    """Unconfirmed transactions waiting to be mined.

    When full, a new transaction is only accepted if it pays a higher fee than
    the cheapest one already waiting, which is then evicted.
    """

    def __init__(self, max_size: int = 1000):
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self.max_size = max_size
        self._txs: dict[str, Transaction] = {}

    def __len__(self) -> int:
        return len(self._txs)

    def __contains__(self, tx_id: str) -> bool:
        return tx_id in self._txs

    def __iter__(self):
        return iter(list(self._txs.values()))

    def add(self, tx: Transaction) -> Transaction | None:
        """Add ``tx``. Returns the evicted transaction, if one had to go."""
        if tx.tx_id in self._txs:
            raise MempoolError("transaction already in mempool")
        evicted = None
        if len(self._txs) >= self.max_size:
            cheapest = min(self._txs.values(), key=lambda t: t.fee)
            if tx.fee <= cheapest.fee:
                raise MempoolError("mempool full and fee too low to replace anything")
            evicted = self._txs.pop(cheapest.tx_id)
        self._txs[tx.tx_id] = tx
        return evicted

    def by_fee(self) -> list[Transaction]:
        # Ties keep arrival order, since dicts preserve insertion order and
        # sorted() is stable.
        return sorted(self._txs.values(), key=lambda t: t.fee, reverse=True)

    def remove(self, tx_ids) -> None:
        for tx_id in tx_ids:
            self._txs.pop(tx_id, None)

    def stats(self) -> dict[str, float]:
        fees = [tx.fee for tx in self._txs.values()]
        return {
            "count": len(fees),
            "total_fees": sum(fees),
            "average_fee": sum(fees) / len(fees) if fees else 0,
            "max_fee": max(fees, default=0),
        }
