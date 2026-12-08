"""Drive the HTTP API end to end.

Uses Flask's test client so it runs without a server. Against a real node
(``bctk serve``) the same requests work with ``requests`` or curl.
"""

from blockchain_toolkit import Blockchain, Transaction, Wallet
from blockchain_toolkit.api import create_app

client = create_app(Blockchain(difficulty=2)).test_client()
alice, bob = Wallet.generate(), Wallet.generate()

block = client.post("/mine", json={"miner": alice.address}).get_json()
print("POST /mine ->", block["index"], block["hash"][:16])

account = client.get(f"/accounts/{alice.address}").get_json()
print("GET /accounts/alice ->", account["balance"], "nonce", account["next_nonce"])

tx = Transaction.create(alice, bob.address, 15, fee=2, nonce=account["next_nonce"])
resp = client.post("/transactions", json=tx.to_dict())
print("POST /transactions ->", resp.status_code, resp.get_json())

resp = client.post("/transactions", json=tx.to_dict())
print("POST /transactions (again) ->", resp.status_code, resp.get_json())

print("GET /mempool ->", client.get("/mempool").get_json()["stats"])
client.post("/mine", json={"miner": alice.address})
print("GET /accounts/bob ->", client.get(f"/accounts/{bob.address}").get_json()["balance"])
print("GET /validate ->", client.get("/validate").get_json())
