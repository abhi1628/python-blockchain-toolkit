import hashlib
import time
import json

class Block:
    def __init__(self, index, transactions, previous_hash, nonce=0):
        self.index = index
        self.timestamp = time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.calculate_hash()
    
    def calculate_hash(self):
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def mine_block(self, difficulty):
        target = "0" * difficulty
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()
        print(f"Block {self.index} mined: {self.hash}")


class Blockchain:
    def __init__(self, difficulty=4):
        self.chain = [self.create_genesis_block()]
        self.difficulty = difficulty
        self.pending_transactions = []
        self.mining_reward = 100
    
    def create_genesis_block(self):
        return Block(0, ["Genesis Block"], "0")
    
    def get_latest_block(self):
        return self.chain[-1]
    
    def mine_pending_transactions(self, mining_reward_address):
        reward_tx = {
            "from": "network",
            "to": mining_reward_address,
            "amount": self.mining_reward
        }
        self.pending_transactions.append(reward_tx)
        
        new_block = Block(
            len(self.chain),
            self.pending_transactions,
            self.get_latest_block().hash
        )
        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)
        self.pending_transactions = []
    
    def add_transaction(self, transaction):
        if not transaction.get("from") or not transaction.get("to"):
            raise ValueError("Transaction must include from and to addresses")
        self.pending_transactions.append(transaction)
    
    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            
            if current.hash != current.calculate_hash():
                return False
            if current.previous_hash != previous.hash:
                return False
        return True
    
    def print_chain(self):
        for block in self.chain:
            print(f"\nBlock #{block.index}")
            print(f"Hash: {block.hash}")
            print(f"Previous: {block.previous_hash}")
            print(f"Transactions: {block.transactions}")
            print(f"Nonce: {block.nonce}")


if __name__ == '__main__':
    my_chain = Blockchain(difficulty=3)
    
    my_chain.add_transaction({"from": "Abhishek", "to": "Zohaib", "amount": 50})
    my_chain.add_transaction({"from": "Zohaib", "to": "Nirdesh", "amount": 25})
    
    print("Mining block 1...")
    my_chain.mine_pending_transactions("Abhishek")
    
    my_chain.add_transaction({"from": "Nirdesh", "to": "Raj", "amount": 10})
    print("\nMining block 2...")
    my_chain.mine_pending_transactions("Abhishek")
    
    print(f"\nIs chain valid? {my_chain.is_chain_valid()}")
    my_chain.print_chain()
