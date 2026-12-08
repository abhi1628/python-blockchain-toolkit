"""HTTP interface to a single in-memory node. Requires Flask (``pip install .[api]``)."""

from __future__ import annotations

from flask import Flask, jsonify, request

from .chain import Blockchain
from .hashing import sha256_hex
from .mempool import MempoolError
from .transaction import InvalidTransactionError, Transaction
from .wallet import is_address


def create_app(chain: Blockchain | None = None) -> Flask:
    app = Flask(__name__)
    app.config["CHAIN"] = chain if chain is not None else Blockchain()

    def node() -> Blockchain:
        return app.config["CHAIN"]

    def error(message: str, status: int = 400):
        return jsonify({"error": message}), status

    @app.get("/")
    def index():
        return jsonify(
            {
                "height": node().height,
                "difficulty": node().difficulty,
                "endpoints": {
                    "GET /chain": "all blocks",
                    "GET /blocks/<index>": "one block",
                    "GET /validate": "replay and validate the chain",
                    "GET /accounts/<address>": "balance and next nonce",
                    "GET /mempool": "pending transactions, highest fee first",
                    "POST /transactions": "submit a signed transaction",
                    "POST /mine": 'mine a block, body: {"miner": "0x..."}',
                    "GET /hash/<text>": "SHA-256 of text",
                },
            }
        )

    @app.get("/chain")
    def get_chain():
        return jsonify({"height": node().height, "blocks": [b.to_dict() for b in node().blocks]})

    @app.get("/blocks/<int:index>")
    def get_block(index: int):
        if index > node().height:
            return error(f"no block at height {index}", 404)
        return jsonify(node().blocks[index].to_dict())

    @app.get("/validate")
    def validate():
        try:
            node().validate()
        except ValueError as exc:
            return jsonify({"valid": False, "error": str(exc)})
        return jsonify({"valid": True, "height": node().height})

    @app.get("/accounts/<address>")
    def account(address: str):
        if not is_address(address):
            return error("not an address")
        return jsonify(
            {
                "address": address,
                "balance": node().balance_of(address),
                "next_nonce": node().next_nonce(address),
            }
        )

    @app.get("/mempool")
    def mempool():
        return jsonify(
            {
                "stats": node().mempool.stats(),
                "transactions": [tx.to_dict() for tx in node().mempool.by_fee()],
            }
        )

    @app.post("/transactions")
    def submit_transaction():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return error("expected a JSON object")
        try:
            tx = Transaction.from_dict(body)
            tx_id = node().submit_transaction(tx)
        except (InvalidTransactionError, MempoolError, TypeError) as exc:
            return error(str(exc))
        return jsonify({"tx_id": tx_id}), 201

    @app.post("/mine")
    def mine():
        body = request.get_json(silent=True) or {}
        miner = body.get("miner", "")
        if not is_address(miner):
            return error("body must include a valid 'miner' address")
        block = node().mine_block(miner)
        return jsonify(block.to_dict()), 201

    @app.get("/hash/<path:text>")
    def hash_text(text: str):
        return jsonify({"input": text, "sha256": sha256_hex(text)})

    return app
