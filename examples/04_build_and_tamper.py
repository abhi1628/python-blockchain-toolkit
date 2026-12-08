"""Build a short chain, save it, then try to rewrite history in a few ways."""

import json
import tempfile
from pathlib import Path

from blockchain_toolkit import Blockchain, ChainValidationError, Transaction, Wallet

chain = Blockchain(difficulty=3)
alice, bob, miner, mallory = (Wallet.generate() for _ in range(4))

chain.mine_block(alice.address)
chain.submit_transaction(Transaction.create(alice, bob.address, 30, fee=1))
chain.mine_block(miner.address)
chain.mine_block(miner.address)

for block in chain.blocks:
    print(f"#{block.index}  {block.hash[:20]}...  prev {block.previous_hash[:12]}...")
print(f"bob has {chain.balance_of(bob.address)}, chain valid: {chain.is_valid()}\n")


def attempt(label):
    try:
        chain.validate()
        print(f"{label:<40} accepted")
    except ChainValidationError as exc:
        print(f"{label:<40} {exc}")


# 1. Edit the saved file. The stored hash no longer matches the contents.
path = Path(tempfile.mkdtemp()) / "demo.chain.json"
chain.save(path)
data = json.loads(path.read_text())
data["blocks"][2]["transactions"][1]["amount"] = 45
path.write_text(json.dumps(data))
try:
    Blockchain.load(path)
except ChainValidationError as exc:
    print(f"{'edit amount in saved file:':<40} {exc}")

# 2. Change alice's signed transfer and redo the proof of work so the block
#    hash is fine again. The signature still only matches the old amount.
block = chain.blocks[2]
original_amount, original_nonce = block.transactions[1].amount, block.nonce
block.transactions[1].amount = 45
block.mine()
attempt("edit a signed transfer, re-mine:")
block.transactions[1].amount, block.nonce = original_amount, original_nonce

# 3. Redirect the miner's reward in block 2 and redo its proof of work.
#    Block 3 still points at the old hash.
chain.blocks[2].transactions[0].recipient = mallory.address
chain.blocks[2].mine()
attempt("steal a reward, re-mine that block:")

# 4. Re-mine every block after it as well. Now it validates: nothing in a
#    lone chain stops someone willing to redo the work. On a network the
#    honest chain keeps growing, and the rewrite has to overtake it.
chain.blocks[3].previous_hash = chain.blocks[2].hash
chain.blocks[3].mine()
attempt("steal a reward, re-mine all later ones:")
