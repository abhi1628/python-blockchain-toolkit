from __future__ import annotations

import argparse
import json
import sys
import time

from . import __version__
from .block import Block
from .chain import Blockchain, ChainValidationError
from .hashing import sha256_hex
from .transaction import Transaction
from .wallet import Wallet


def cmd_wallet(args) -> int:
    wallet = Wallet.from_hex(args.private_key) if args.private_key else Wallet.generate()
    print(
        json.dumps(
            {
                "address": wallet.address,
                "public_key": wallet.public_key,
                "private_key": wallet.export_private_key(),
            },
            indent=2,
        )
    )
    return 0


def cmd_hash(args) -> int:
    print(sha256_hex(args.text))
    return 0


def cmd_pow(args) -> int:
    print(f"{'difficulty':>10}  {'nonce':>10}  {'seconds':>8}  hash")
    for difficulty in range(1, args.max_difficulty + 1):
        block = Block(1, "0" * 64, [], difficulty=difficulty, timestamp=0.0)
        start = time.perf_counter()
        block_hash = block.mine()
        elapsed = time.perf_counter() - start
        print(f"{difficulty:>10}  {block.nonce:>10}  {elapsed:>8.3f}  {block_hash[:24]}...")
    return 0


def cmd_demo(args) -> int:
    chain = Blockchain(difficulty=args.difficulty)
    alice, bob, miner = Wallet.generate(), Wallet.generate(), Wallet.generate()
    names = {alice.address: "alice", bob.address: "bob", miner.address: "miner"}

    chain.mine_block(alice.address)
    chain.submit_transaction(Transaction.create(alice, bob.address, 20, fee=2, nonce=0))
    chain.submit_transaction(Transaction.create(alice, miner.address, 5, fee=1, nonce=1))
    chain.mine_block(miner.address)
    chain.submit_transaction(Transaction.create(bob, alice.address, 7, fee=1, nonce=0))
    chain.mine_block(miner.address)

    for block in chain.blocks:
        print(f"#{block.index}  {block.hash[:16]}  nonce={block.nonce:<6} txs={len(block.transactions)}")
    print()
    for address, name in names.items():
        print(f"{name:<6} {chain.balance_of(address):>4}")
    print(f"\nvalid: {chain.is_valid()}")
    if args.save:
        chain.save(args.save)
        print(f"saved to {args.save}")
    return 0


def cmd_validate(args) -> int:
    try:
        chain = Blockchain.load(args.path)
    except (ChainValidationError, KeyError, ValueError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    print(f"valid: {chain.height + 1} blocks, tip {chain.tip.hash[:16]}")
    return 0


def cmd_serve(args) -> int:
    try:
        from .api import create_app
    except ImportError:
        print("the API needs Flask: pip install 'blockchain-toolkit[api]'", file=sys.stderr)
        return 1
    chain = Blockchain.load(args.chain) if args.chain else Blockchain(difficulty=args.difficulty)
    create_app(chain).run(host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bctk", description="Blockchain toolkit command line.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("wallet", help="generate a key pair, or show one from a private key")
    p.add_argument("--private-key", help="existing private key in hex")
    p.set_defaults(func=cmd_wallet)

    p = sub.add_parser("hash", help="SHA-256 of a string")
    p.add_argument("text")
    p.set_defaults(func=cmd_hash)

    p = sub.add_parser("pow", help="time proof of work at increasing difficulty")
    p.add_argument("--max-difficulty", type=int, default=4)
    p.set_defaults(func=cmd_pow)

    p = sub.add_parser("demo", help="build a small chain with a few transfers")
    p.add_argument("--difficulty", type=int, default=3)
    p.add_argument("--save", metavar="PATH", help="write the chain to a JSON file")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("validate", help="load a saved chain and validate every block")
    p.add_argument("path")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("serve", help="run the HTTP API")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5000)
    p.add_argument("--difficulty", type=int, default=3)
    p.add_argument("--chain", metavar="PATH", help="start from a saved chain")
    p.set_defaults(func=cmd_serve)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
