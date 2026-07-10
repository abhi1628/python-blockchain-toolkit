# Python Blockchain Toolkit

A collection of educational Python scripts demonstrating blockchain concepts — from basic proof-of-work mining to a full blockchain with validation, wallets, and smart contract simulation.

## Files Overview

| File | What It Does |
|------|-------------|
| `Blockchain_00- proof_of_work.ipynb` | Basic SHA-256 mining with adjustable difficulty |
| `Blockchain_01- blockchain_class.py` | Full blockchain with block creation and chain validation |
| `Blockchain_02- wallet_system.py` | Simple wallet generation with public/private key simulation |
| `Blockchain_03- transaction_pool.py` | Mempool simulation with transaction verification |
| `Blockchain_04- smart_contract.py` | Basic smart contract execution engine |
| `Blockchain_05- flask_api.py` | REST API to interact with the blockchain via HTTP |

## Quick Start

```bash
# Run any file
python 01_proof_of_work.py

# Start the API
python 06_flask_api.py
# Then visit http://127.0.0.1:5000/chain
