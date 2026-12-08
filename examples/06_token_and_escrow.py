"""Two contracts on the toy runtime: a token and a three-party escrow."""

from blockchain_toolkit.contracts import ContractRuntime, Escrow, Token

runtime = ContractRuntime()
alice, bob, carol = "alice", "bob", "carol"

token = runtime.deploy(Token, alice, "Demo Token", "DMO", 1_000)
print("token deployed at", token)


def show(receipt):
    status = "ok  " if receipt.success else "FAIL"
    detail = receipt.result if receipt.success else receipt.error
    print(f"  {status} {receipt.caller}.{receipt.method} -> {detail}")
    for event in receipt.events:
        print(f"         event {event}")


show(runtime.call(token, alice, "transfer", bob, 300))
show(runtime.call(token, bob, "transfer", carol, 500))
show(runtime.call(token, bob, "approve", carol, 100))
show(runtime.call(token, carol, "transfer_from", bob, carol, 60))
show(runtime.call(token, carol, "transfer_from", bob, carol, 60))
for who in (alice, bob, carol):
    print(f"  balance {who}: {runtime.call(token, who, 'balance_of', who).result}")

print("\nescrow: alice buys from bob, carol arbitrates")
escrow = runtime.deploy(Escrow, alice, bob, carol, 250)
show(runtime.call(escrow, alice, "deposit", 200))
show(runtime.call(escrow, alice, "deposit", 250))
show(runtime.call(escrow, bob, "confirm_delivery"))
show(runtime.call(escrow, carol, "resolve", True))
print("  final state:", runtime.call(escrow, carol, "status").result["state"])
