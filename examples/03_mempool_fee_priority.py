"""Miners pick the best-paying transactions, but nonce order still wins.

Carol sends two transactions. The second pays the highest fee in the pool,
yet it cannot be mined before the first one, because nonces must be used
in sequence.
"""

from blockchain_toolkit import Blockchain, Transaction, Wallet

chain = Blockchain(difficulty=2, max_block_txs=3)
alice, bob, carol, miner = (Wallet.generate() for _ in range(4))
names = {w.address: n for w, n in [(alice, "alice"), (bob, "bob"), (carol, "carol")]}

for wallet in (alice, bob, carol):
    chain.mine_block(wallet.address)

pending = [
    Transaction.create(alice, miner.address, 5, fee=2, nonce=0),
    Transaction.create(bob, miner.address, 5, fee=4, nonce=0),
    Transaction.create(carol, miner.address, 5, fee=1, nonce=0),
    Transaction.create(carol, miner.address, 5, fee=9, nonce=1),
]
for tx in pending:
    chain.submit_transaction(tx)

print("mempool, highest fee first:")
for tx in chain.mempool.by_fee():
    print(f"  {names[tx.sender_address]:<6} nonce={tx.nonce} fee={tx.fee}")

for _ in range(2):
    block = chain.mine_block(miner.address)
    print(f"\nblock {block.index} ({len(block.transactions) - 1} of max {chain.max_block_txs}):")
    for tx in block.transactions[1:]:
        print(f"  {names[tx.sender_address]:<6} nonce={tx.nonce} fee={tx.fee}")
    print(f"  coinbase pays {block.transactions[0].amount}")
