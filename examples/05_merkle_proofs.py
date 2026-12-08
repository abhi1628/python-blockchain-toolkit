"""Prove a transaction is in a block without sending the whole block."""

from blockchain_toolkit import Blockchain, Transaction, Wallet, merkle_proof, verify_proof

chain = Blockchain(difficulty=2)
alice, bob, miner = Wallet.generate(), Wallet.generate(), Wallet.generate()
chain.mine_block(alice.address)
for nonce in range(6):
    chain.submit_transaction(Transaction.create(alice, bob.address, 1, nonce=nonce))
block = chain.mine_block(miner.address)

ids = [tx.tx_id for tx in block.transactions]
target = 4
proof = merkle_proof(ids, target)

print(f"block {block.index} holds {len(ids)} transactions, merkle root {block.merkle_root[:16]}...")
print(f"proof for transaction {target} ({ids[target][:16]}...) has {len(proof)} steps:")
for side, sibling in proof:
    print(f"  {side:<5} {sibling[:16]}...")
print("verifies against the header:", verify_proof(ids[target], proof, block.merkle_root))
print("verifies for a different tx:", verify_proof(ids[target - 1], proof, block.merkle_root))
