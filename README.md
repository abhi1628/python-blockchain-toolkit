# Python Blockchain Toolkit

[![CI](https://github.com/abhi1628/python-blockchain-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/abhi1628/python-blockchain-toolkit/actions/workflows/ci.yml)

Small, readable implementations of the parts that make up a blockchain:
proof of work, secp256k1 key pairs and signatures, Merkle trees and proofs,
a fee-ordered mempool, an account-based chain with full validation, a toy
smart-contract runtime, and an HTTP API to drive it all.

The core package uses only the standard library. Flask is needed only for
the API. Everything is meant to be read and stepped through; none of it is
meant to hold real value.

## Install

Python 3.11 or newer.

```bash
git clone https://github.com/abhi1628/python-blockchain-toolkit.git
cd python-blockchain-toolkit
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"     # or ".[api]" for just Flask, or "." for the core only
pytest
```

## Command line

Installing the package adds a `bctk` command.

```console
$ bctk demo --save demo.chain.json
#0  9babdecab70ca0b0  nonce=0      txs=0
#1  00032f67e0ef06d9  nonce=13     txs=1
#2  000fc864287c22dd  nonce=1085   txs=3
#3  000b0c76852e644d  nonce=4182   txs=2

alice    29
bob      12
miner   109

valid: True
saved to demo.chain.json

$ bctk validate demo.chain.json
valid: 4 blocks, tip 000b0c76852e644d

$ bctk pow --max-difficulty 5
difficulty       nonce   seconds  hash
         1           5     0.000  08373f6b9293bf8e9c5671bd...
         2         319     0.001  001a7248b94926dbce0c7984...
         3        3696     0.014  000ce4851de501847be32a15...
         4       26157     0.079  0000e691f9c3880b94d080e9...
         5     1543973     5.934  000007c426e3202ba57dd1d2...
```

Other commands: `bctk wallet` (new key pair, or `--private-key HEX` to
inspect one), `bctk hash TEXT`, and `bctk serve` (see [HTTP API](#http-api)).
Hashes and timings above will differ on your machine, except the genesis
block, which is fixed.

## Using the library

```python
from blockchain_toolkit import Blockchain, Transaction, Wallet

chain = Blockchain(difficulty=3, block_reward=50)
alice, bob, miner = Wallet.generate(), Wallet.generate(), Wallet.generate()

chain.mine_block(alice.address)  # alice earns the first reward

tx = Transaction.create(alice, bob.address, amount=20, fee=2, nonce=chain.next_nonce(alice.address))
chain.submit_transaction(tx)  # signature, nonce and balance checked here
chain.mine_block(miner.address)

chain.balance_of(alice.address)  # 28
chain.balance_of(bob.address)  # 20
chain.balance_of(miner.address)  # 52  (reward + fee)
chain.is_valid()  # True
```

Change anything in an old block and `chain.validate()` raises a
`ChainValidationError` that names the block and the rule it broke.

## Examples

Each script in `examples/` runs on its own and prints what it is showing.

| Script | Shows |
|---|---|
| `01_proof_of_work.py` | Average work per difficulty level against the expected 16^d |
| `02_wallets_and_signatures.py` | Keys, addresses, and why an edited transaction fails verification |
| `03_mempool_fee_priority.py` | Fee-ordered block building that still respects each sender's nonce order |
| `04_build_and_tamper.py` | Four ways to rewrite history and which check catches each |
| `05_merkle_proofs.py` | Proving one transaction is in a block with a few hashes |
| `06_token_and_escrow.py` | A token and an escrow contract, including reverted calls |
| `07_api_walkthrough.py` | The HTTP API end to end, using Flask's test client |

Output of `python examples/04_build_and_tamper.py`:

```
#0  9babdecab70ca0b0d04d...  prev 000000000000...
#1  000e8faf38a1725e09bb...  prev 9babdecab70c...
#2  000378726dac83cff41f...  prev 000e8faf38a1...
#3  000c63239008be0c15b2...  prev 000378726dac...
bob has 30, chain valid: True

edit amount in saved file:               block 2: stored hash does not match contents
edit a signed transfer, re-mine:         block 2: signature does not match sender
steal a reward, re-mine that block:      block 3: previous_hash does not match block 2
steal a reward, re-mine all later ones:  accepted
```

The last line is the point: hashes alone don't make history immutable.
Someone willing to redo the work can rewrite a chain nobody else is
extending. Security comes from the rest of the network out-mining them,
which `Blockchain.replace_chain` models with the longest-valid-chain rule.

The notebook in `notebooks/proof_of_work.ipynb` is the original
proof-of-work experiment this project grew from, cleaned up. It has no
dependencies and runs in Colab.

## HTTP API

```bash
pip install -e ".[api]"
bctk serve --difficulty 2            # http://127.0.0.1:5000
```

| Method | Path | |
|---|---|---|
| GET | `/chain` | All blocks |
| GET | `/blocks/<index>` | One block |
| GET | `/validate` | Replay the chain from genesis |
| GET | `/accounts/<address>` | Balance and the next nonce to use |
| GET | `/mempool` | Pending transactions, highest fee first |
| POST | `/transactions` | Submit a signed transaction (`Transaction.to_dict()` as JSON) |
| POST | `/mine` | Mine a block, body `{"miner": "0x..."}` |
| GET | `/hash/<text>` | SHA-256 of a string |

```console
$ curl -s -X POST localhost:5000/mine -H 'content-type: application/json' \
       -d '{"miner": "0x29e562f73488c8a2bb9dbc5700b361d54b9b0554"}'
{"difficulty":2,"hash":"0043f4539c1dbfed...","index":1,"merkle_root":"e5e1aecf...","nonce":323,...}

$ curl -s localhost:5000/accounts/0x29e562f73488c8a2bb9dbc5700b361d54b9b0554
{"address":"0x29e562f73488c8a2bb9dbc5700b361d54b9b0554","balance":50,"next_nonce":0}
```

Transactions are signed client-side; the server never sees a private key.
`examples/07_api_walkthrough.py` shows the full round trip.

## Project layout

```
src/blockchain_toolkit/
    ecdsa.py         secp256k1 point math, RFC 6979 signing, verification
    wallet.py        key pairs and addresses
    transaction.py   signed transfers and coinbase payouts
    merkle.py        Merkle roots and inclusion proofs
    block.py         block header, hashing, mining
    mempool.py       pending transactions with fee-based eviction
    chain.py         ledger, block validation, persistence, fork choice
    contracts.py     contract runtime plus Token and Escrow contracts
    api.py           Flask app factory
    cli.py           the bctk command
examples/            runnable scripts, one idea each
notebooks/           the original proof-of-work notebook
tests/               pytest suite, including a run of every example
```

## Design notes

**Accounts, not UTXOs.** Balances live in a `Ledger` keyed by address,
which is easier to follow than Bitcoin's unspent outputs. Each sender has
a nonce that must go up by exactly one per transaction, so a signed
transfer cannot be replayed.

**The ledger is derived, never trusted.** `Blockchain.validate()` rebuilds
balances by replaying every block from genesis. `add_block`, `load` and
`replace_chain` all go through the same path, so there is one definition
of a valid block.

**Integer amounts.** Floats would make `0.1 + 0.2` a consensus problem.

**Real signatures.** `ecdsa.py` implements secp256k1 directly so the math
is visible. Nonces come from RFC 6979, which makes signing deterministic
and removes the classic reused-nonce key leak. Signatures are normalised to
low-s so each has a single valid form. The test suite checks against a
published test vector. It is not constant-time: do not reuse it for
anything that matters.

**Difficulty counts hex zeros.** Each step is 16 times harder. Real chains
compare the hash against a numeric target, which allows finer steps; hex
zeros are easier to see in output.

**Blocks commit to transactions through a Merkle root.** The header hash
covers the root, not the transaction list, which is what makes the
inclusion proofs in `merkle.py` possible.

**Contracts revert atomically.** `ContractRuntime.call` snapshots storage
and restores it if the contract raises `ContractError`, so a failed call
leaves nothing half-written. Contracts are Python classes rather than
bytecode; only `@external` methods are callable from outside.

## Not covered

Networking and peer discovery, difficulty retargeting, transaction fees
priced by size, and any form of persistence beyond a JSON file. Those are
the natural next steps if you want to extend it.

## License

MIT, see [LICENSE](LICENSE).
