import hashlib
import secrets
import base64

class Wallet:
    def __init__(self, owner_name):
        self.owner = owner_name
        # Generate a simple private key (in real blockchain, use elliptic curve)
        self.private_key = secrets.token_hex(32)
        self.public_key = self._derive_public_key()
        self.address = self._generate_address()
        self.balance = 100  # Starting balance for demo
    
    def _derive_public_key(self):
        # Simplified: hash of private key
        return hashlib.sha256(self.private_key.encode()).hexdigest()
    
    def _generate_address(self):
        # Take first 20 bytes of double-hashed public key (simplified)
        hash1 = hashlib.sha256(self.public_key.encode()).digest()
        hash2 = hashlib.sha256(hash1).hexdigest()
        return "0x" + hash2[:40]
    
    def sign_transaction(self, transaction_data):
        # Simplified signature: HMAC-like construction
        signature_input = f"{self.private_key}{transaction_data}"
        return hashlib.sha256(signature_input.encode()).hexdigest()
    
    def get_info(self):
        return {
            "owner": self.owner,
            "address": self.address,
            "public_key": self.public_key[:20] + "...",
            "balance": self.balance
        }


class WalletManager:
    def __init__(self):
        self.wallets = {}
    
    def create_wallet(self, owner_name):
        wallet = Wallet(owner_name)
        self.wallets[wallet.address] = wallet
        return wallet
    
    def get_wallet(self, address):
        return self.wallets.get(address)
    
    def list_wallets(self):
        for addr, wallet in self.wallets.items():
            print(f"{wallet.owner}: {addr} (Balance: {wallet.balance})")


if __name__ == '__main__':
    manager = WalletManager()
    
    abhi = manager.create_wallet("Abhishek")
    zohaib = manager.create_wallet("Zohaib")
    
    print("=== Wallets Created ===")
    manager.list_wallets()
    
    print(f"\nAbhishek signs a transaction:")
    tx_data = "Abhishek->Zohaib:50"
    signature = abhi.sign_transaction(tx_data)
    print(f"Signature: {signature[:40]}...")
