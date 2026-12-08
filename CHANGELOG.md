# Changelog

## 0.2.0

Restructured the loose `Blockchain_0X.py` scripts into an installable package.

- Real secp256k1 ECDSA signatures replace the hash-of-private-key "signatures".
- Transactions are signed, carry nonces, and are checked against balances
  before they reach the mempool and again when a block is validated.
- Blocks commit to their transactions through a Merkle root; inclusion proofs added.
- Mempool orders by fee, rejects duplicates and evicts the cheapest entry when full.
- Chain validation replays from genesis and reports which block failed and why.
- Chains can be saved to and loaded from JSON; loading re-validates everything.
- Longest-valid-chain replacement.
- Contract runtime with atomic revert, plus Token and Escrow contracts.
- The Flask API now runs on the shared chain code and accepts signed transactions.
- `bctk` command line, seven runnable examples, pytest suite, GitHub Actions CI.
- The proof-of-work notebook is kept under `notebooks/` and cleaned up.

## 0.1.0

Initial collection of standalone scripts: proof of work, a basic chain,
wallets, mempool, smart contract simulation and a Flask API.
