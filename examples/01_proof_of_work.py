"""How much work does each extra leading zero cost?

Each hex zero cuts the chance of a hit by 16, so the expected number of
hashes is 16 ** difficulty. Averaging over a few blocks makes that visible.
"""

import time

from blockchain_toolkit import Block

TRIALS = 5

print(f"{'zeros':>5}  {'expected':>9}  {'avg nonce':>9}  {'avg ms':>7}  {'hashes/s':>9}")
for difficulty in range(1, 5):
    nonces, seconds = [], 0.0
    for trial in range(TRIALS):
        block = Block(trial, "0" * 64, [], difficulty=difficulty, timestamp=float(trial))
        start = time.perf_counter()
        block.mine()
        seconds += time.perf_counter() - start
        nonces.append(block.nonce + 1)
    avg = sum(nonces) / TRIALS
    rate = sum(nonces) / seconds
    ms = seconds / TRIALS * 1000
    print(f"{difficulty:>5}  {16**difficulty:>9}  {avg:>9.0f}  {ms:>7.1f}  {rate:>9,.0f}")
