from flask import Flask, jsonify, request
import hashlib
import time
import json

app = Flask(__name__)

# Simple in-memory blockchain
class SimpleBlock:
    def __init__(self, index, data, previous_hash):
        self.index = index
        self.timestamp = time.time()
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()
    
    def calculate_hash(self):
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def mine(self, difficulty=3):
        target = "0" * difficulty
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()


# Initialize chain
blockchain = [SimpleBlock(0, "Genesis", "0")]

@app.route('/')
def home():
    return jsonify({
        "message": "Python Blockchain API",
        "endpoints": [
            "/chain - View full blockchain",
            "/mine - Mine a new block (POST)",
            "/validate - Check chain validity",
            "/hash/<text> - Get SHA-256 hash of text"
        ]
    })

@app.route('/chain')
def get_chain():
    chain_data = []
    for block in blockchain:
        chain_data.append({
            "index": block.index,
            "timestamp": block.timestamp,
            "data": block.data,
            "hash": block.hash,
            "previous_hash": block.previous_hash,
            "nonce": block.nonce
        })
    return jsonify({
        "length": len(blockchain),
        "chain": chain_data
    })

@app.route('/mine', methods=['POST'])
def mine_block():
    data = request.json.get("data", "Empty Block")
    previous = blockchain[-1]
    new_block = SimpleBlock(len(blockchain), data, previous.hash)
    new_block.mine(difficulty=3)
    blockchain.append(new_block)
    return jsonify({
        "message": "Block mined successfully",
        "block": {
            "index": new_block.index,
            "hash": new_block.hash,
            "nonce": new_block.nonce,
            "data": new_block.data
        }
    })

@app.route('/validate')
def validate():
    for i in range(1, len(blockchain)):
        current = blockchain[i]
        previous = blockchain[i-1]
        if current.hash != current.calculate_hash():
            return jsonify({"valid": False, "error": f"Block {i} hash mismatch"})
        if current.previous_hash != previous.hash:
            return jsonify({"valid": False, "error": f"Block {i} link broken"})
    return jsonify({"valid": True, "blocks": len(blockchain)})

@app.route('/hash/<text>')
def get_hash(text):
    return jsonify({
        "input": text,
        "sha256": hashlib.sha256(text.encode()).hexdigest()
    })

if __name__ == '__main__':
    print("Starting Blockchain API on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
