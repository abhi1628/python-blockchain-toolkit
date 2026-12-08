import pytest

from blockchain_toolkit import Mempool, MempoolError, Transaction


def make(wallet, recipient, fee, nonce=0):
    return Transaction.create(wallet, recipient.address, 1, fee=fee, nonce=nonce)


def test_orders_by_fee_then_arrival(alice, bob):
    pool = Mempool()
    low, high, tie = make(alice, bob, 1, 0), make(alice, bob, 5, 1), make(alice, bob, 1, 2)
    for tx in (low, high, tie):
        pool.add(tx)
    assert pool.by_fee() == [high, low, tie]


def test_rejects_duplicates(alice, bob):
    pool = Mempool()
    tx = make(alice, bob, 1)
    pool.add(tx)
    with pytest.raises(MempoolError, match="already"):
        pool.add(tx)


def test_full_pool_evicts_cheapest(alice, bob):
    pool = Mempool(max_size=2)
    cheap, mid = make(alice, bob, 1, 0), make(alice, bob, 2, 1)
    pool.add(cheap)
    pool.add(mid)
    with pytest.raises(MempoolError, match="fee too low"):
        pool.add(make(alice, bob, 1, 2))
    evicted = pool.add(make(alice, bob, 3, 3))
    assert evicted == cheap
    assert cheap.tx_id not in pool
    assert len(pool) == 2


def test_stats(alice, bob):
    pool = Mempool()
    assert pool.stats()["average_fee"] == 0
    pool.add(make(alice, bob, 2, 0))
    pool.add(make(alice, bob, 4, 1))
    assert pool.stats() == {"count": 2, "total_fees": 6, "average_fee": 3, "max_fee": 4}
