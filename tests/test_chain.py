import pytest

from blockchain_toolkit import (
    Block,
    Blockchain,
    ChainValidationError,
    InvalidTransactionError,
    Transaction,
)


def test_genesis_is_deterministic():
    assert Blockchain().tip.hash == Blockchain(difficulty=5).tip.hash


def test_mining_pays_reward(funded_chain, alice):
    assert funded_chain.height == 1
    assert funded_chain.balance_of(alice.address) == 50
    assert funded_chain.tip.hash.startswith("0")
    assert funded_chain.is_valid()


def test_transfer_moves_funds_and_pays_fee(funded_chain, alice, bob, miner):
    funded_chain.submit_transaction(Transaction.create(alice, bob.address, 30, fee=2))
    funded_chain.mine_block(miner.address)
    assert funded_chain.balance_of(alice.address) == 18
    assert funded_chain.balance_of(bob.address) == 30
    assert funded_chain.balance_of(miner.address) == 52
    assert len(funded_chain.mempool) == 0


def test_insufficient_funds(funded_chain, alice, bob):
    with pytest.raises(InvalidTransactionError, match="insufficient"):
        funded_chain.submit_transaction(Transaction.create(alice, bob.address, 50, fee=1))


def test_cannot_double_spend_through_mempool(funded_chain, alice, bob):
    funded_chain.submit_transaction(Transaction.create(alice, bob.address, 40, nonce=0))
    with pytest.raises(InvalidTransactionError, match="insufficient"):
        funded_chain.submit_transaction(Transaction.create(alice, bob.address, 40, nonce=1))


def test_replay_is_rejected(funded_chain, alice, bob, miner):
    tx = Transaction.create(alice, bob.address, 5)
    funded_chain.submit_transaction(tx)
    funded_chain.mine_block(miner.address)
    with pytest.raises(InvalidTransactionError, match="nonce"):
        funded_chain.submit_transaction(tx)


def test_next_nonce_counts_pending(funded_chain, alice, bob):
    assert funded_chain.next_nonce(alice.address) == 0
    funded_chain.submit_transaction(Transaction.create(alice, bob.address, 1))
    assert funded_chain.next_nonce(alice.address) == 1


def test_high_fee_child_waits_for_parent(funded_chain, alice, bob, miner):
    # nonce 1 pays more, so it sorts first, but it can only go in after nonce 0.
    first = Transaction.create(alice, bob.address, 1, fee=0, nonce=0)
    second = Transaction.create(alice, bob.address, 1, fee=9, nonce=1)
    funded_chain.submit_transaction(first)
    funded_chain.submit_transaction(second)
    block = funded_chain.mine_block(miner.address)
    assert block.transactions[1:] == [first, second]


def test_block_size_limit(alice, bob, miner):
    chain = Blockchain(difficulty=1, max_block_txs=2)
    chain.mine_block(alice.address)
    for nonce in range(3):
        chain.submit_transaction(Transaction.create(alice, bob.address, 1, nonce=nonce))
    assert len(chain.mine_block(miner.address).transactions) == 3  # coinbase + 2
    assert len(chain.mempool) == 1


def test_tampering_is_detected(funded_chain, alice, bob, miner):
    funded_chain.submit_transaction(Transaction.create(alice, bob.address, 10))
    funded_chain.mine_block(miner.address)
    funded_chain.mine_block(miner.address)
    funded_chain.blocks[2].transactions[1].amount = 49
    with pytest.raises(ChainValidationError, match="block 2"):
        funded_chain.validate()
    assert not funded_chain.is_valid()


def test_remining_a_tampered_block_breaks_the_next_link(funded_chain, miner):
    funded_chain.mine_block(miner.address)
    target = funded_chain.blocks[1]
    target.transactions[0].recipient = miner.address
    target.mine()
    with pytest.raises(ChainValidationError, match="block 2: previous_hash"):
        funded_chain.validate()


def test_add_block_rejects_bad_reward(funded_chain, miner):
    block = Block(
        index=2,
        previous_hash=funded_chain.tip.hash,
        transactions=[Transaction.coinbase(miner.address, 1_000, height=2)],
        difficulty=funded_chain.difficulty,
        timestamp=funded_chain.tip.timestamp,
    )
    block.mine()
    with pytest.raises(ChainValidationError, match="coinbase pays 1000"):
        funded_chain.add_block(block)
    assert funded_chain.height == 1


def test_add_block_rejects_insufficient_work(funded_chain, miner):
    block = Block(
        index=2,
        previous_hash=funded_chain.tip.hash,
        transactions=[Transaction.coinbase(miner.address, 50, height=2)],
        difficulty=funded_chain.difficulty,
        timestamp=funded_chain.tip.timestamp,
    )
    while block.hash.startswith("0"):
        block.nonce += 1
    with pytest.raises(ChainValidationError, match="difficulty"):
        funded_chain.add_block(block)


def test_save_and_load(tmp_path, funded_chain, alice, bob, miner):
    funded_chain.submit_transaction(Transaction.create(alice, bob.address, 7, fee=1))
    funded_chain.mine_block(miner.address)
    path = tmp_path / "chain.json"
    funded_chain.save(path)

    loaded = Blockchain.load(path)
    assert loaded.tip.hash == funded_chain.tip.hash
    assert loaded.balance_of(bob.address) == 7
    assert loaded.balance_of(miner.address) == 51


def test_load_rejects_edited_file(tmp_path, funded_chain):
    path = tmp_path / "chain.json"
    funded_chain.save(path)
    path.write_text(path.read_text().replace('"amount": 50', '"amount": 5000'))
    with pytest.raises(ChainValidationError):
        Blockchain.load(path)


def test_replace_chain_prefers_longer_valid_chain(alice, miner):
    ours = Blockchain(difficulty=1)
    ours.mine_block(alice.address)

    theirs = Blockchain(difficulty=1)
    for _ in range(3):
        theirs.mine_block(miner.address)

    assert ours.replace_chain(theirs.blocks)
    assert ours.height == 3
    assert ours.balance_of(miner.address) == 150
    assert ours.balance_of(alice.address) == 0
    assert not ours.replace_chain(theirs.blocks[:2])


def test_replace_chain_rejects_invalid(alice, miner):
    ours = Blockchain(difficulty=1)
    theirs = Blockchain(difficulty=1)
    for _ in range(2):
        theirs.mine_block(miner.address)
    theirs.blocks[1].transactions[0].amount = 999
    assert not ours.replace_chain(theirs.blocks)
    assert ours.height == 0
