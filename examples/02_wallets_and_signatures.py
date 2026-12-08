"""Key pairs, addresses, and what a signature does and does not prove."""

from blockchain_toolkit import Transaction, Wallet, verify_signature

alice = Wallet.generate()
bob = Wallet.generate()

print("alice address:   ", alice.address)
print("alice public key:", alice.public_key)

message = b"pay bob 10"
signature = alice.sign(message)
print("\nsignature:", signature[:32] + "...")
print("valid for alice's key:        ", verify_signature(alice.public_key, message, signature))
print("valid for bob's key:          ", verify_signature(bob.public_key, message, signature))
print("valid for an edited message:  ", verify_signature(alice.public_key, b"pay bob 99", signature))
print("same key, same message, same signature:", alice.sign(message) == signature)

tx = Transaction.create(alice, bob.address, amount=10, fee=1)
print("\ntransaction", tx.tx_id[:16], "from", tx.sender_address, "to", tx.recipient)
tx.validate()
print("validates: yes")

tx.amount = 10_000
try:
    tx.validate()
except ValueError as exc:
    print("after changing the amount:", exc)
