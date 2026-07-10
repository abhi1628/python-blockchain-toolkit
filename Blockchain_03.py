import time
import hashlib
import json

class Transaction:
    def __init__(self, sender, recipient, amount, fee=0):
        self.sender = sender
        self.recipient = recipient
        self.amount = amount
        self.fee = fee
        self.timestamp = time.time()
        self.tx_id = self._calculate_id()
        self.signature = None
    
    def _calculate_id(self):
        tx_data = f"{self.sender}{self.recipient}{self.amount}{self.timestamp}"
        return hashlib.sha256(tx_data.encode()).hexdigest()[:16]
    
    def sign(self, signature):
        self.signature = signature
    
    def to_dict(self):
        return {
            "tx_id": self.tx_id,
            "from": self.sender,
            "to": self.recipient,
            "amount": self.amount,
            "fee": self.fee,
            "timestamp": self.timestamp,
            "signature": self.signature[:20] + "..." if self.signature else None
        }


class Mempool:
    def __init__(self):
        self.pending = []
        self.confirmed = []
        self.max_size = 100
    
    def add_transaction(self, tx):
        if len(self.pending) >= self.max_size:
            raise Exception("Mempool full")
        
        # Basic validation
        if tx.amount <= 0:
            raise ValueError("Amount must be positive")
        if not tx.sender or not tx.recipient:
            raise ValueError("Invalid addresses")
        
        self.pending.append(tx)
        print(f"Added to mempool: {tx.tx_id}")
        return tx.tx_id
    
    def get_pending(self, limit=None):
        # Sort by fee (higher fee first) for mining priority
        sorted_tx = sorted(self.pending, key=lambda x: x.fee, reverse=True)
        return sorted_tx[:limit] if limit else sorted_tx
    
    def confirm_transactions(self, tx_ids):
        confirmed = []
        for tx in self.pending[:]:
            if tx.tx_id in tx_ids:
                self.pending.remove(tx)
                self.confirmed.append(tx)
                confirmed.append(tx)
        return confirmed
    
    def get_mempool_stats(self):
        total_fees = sum(tx.fee for tx in self.pending)
        return {
            "pending_count": len(self.pending),
            "confirmed_count": len(self.confirmed),
            "total_pending_fees": total_fees,
            "avg_fee": total_fees / len(self.pending) if self.pending else 0
        }


if __name__ == '__main__':
    pool = Mempool()
    
    # Create some transactions
    txs = [
        Transaction("Abhishek", "Zohaib", 50, fee=0.001),
        Transaction("Zohaib", "Nirdesh", 25, fee=0.005),
        Transaction("Nirdesh", "Raj", 10, fee=0.002),
        Transaction("Raj", "Abhishek", 5, fee=0.01),
    ]
    
    print("=== Adding to Mempool ===")
    for tx in txs:
        tx.sign("dummy_signature_12345")
        pool.add_transaction(tx)
    
    print(f"\n=== Mempool Stats ===")
    stats = pool.get_mempool_stats()
    for k, v in stats.items():
        print(f"{k}: {v}")
    
    print(f"\n=== Mining Priority (by fee) ===")
    for tx in pool.get_pending():
        print(f"{tx.tx_id}: {tx.amount} BTC (fee: {tx.fee})")
