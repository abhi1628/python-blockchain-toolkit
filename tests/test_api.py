import pytest

pytest.importorskip("flask")

from blockchain_toolkit import Transaction  # noqa: E402
from blockchain_toolkit.api import create_app  # noqa: E402


@pytest.fixture
def client(chain):
    return create_app(chain).test_client()


def test_index(client):
    body = client.get("/").get_json()
    assert body["height"] == 0
    assert "POST /mine" in body["endpoints"]


def test_full_flow(client, alice, bob, miner):
    assert client.post("/mine", json={"miner": alice.address}).status_code == 201

    nonce = client.get(f"/accounts/{alice.address}").get_json()["next_nonce"]
    tx = Transaction.create(alice, bob.address, 12, fee=3, nonce=nonce)
    resp = client.post("/transactions", json=tx.to_dict())
    assert resp.status_code == 201
    assert resp.get_json()["tx_id"] == tx.tx_id

    pending = client.get("/mempool").get_json()
    assert pending["stats"]["count"] == 1

    block = client.post("/mine", json={"miner": miner.address}).get_json()
    assert block["index"] == 2
    assert len(block["transactions"]) == 2

    assert client.get(f"/accounts/{bob.address}").get_json()["balance"] == 12
    assert client.get("/validate").get_json() == {"valid": True, "height": 2}
    assert client.get("/chain").get_json()["height"] == 2
    assert client.get("/blocks/2").get_json()["hash"] == block["hash"]


def test_rejects_bad_transactions(client, alice, bob):
    tx = Transaction.create(alice, bob.address, 5)
    resp = client.post("/transactions", json=tx.to_dict())
    assert resp.status_code == 400
    assert "insufficient" in resp.get_json()["error"]

    assert client.post("/transactions", data="nope").status_code == 400
    assert client.post("/transactions", json={"sender": "x"}).status_code == 400


def test_validation_errors(client):
    assert client.post("/mine", json={}).status_code == 400
    assert client.get("/accounts/bob").status_code == 400
    assert client.get("/blocks/9").status_code == 404


def test_hash(client):
    body = client.get("/hash/hello").get_json()
    assert body["sha256"].startswith("2cf24dba")


def test_validate_reports_tampering(chain, client, alice):
    client.post("/mine", json={"miner": alice.address})
    chain.blocks[1].transactions[0].amount = 1
    body = client.get("/validate").get_json()
    assert body["valid"] is False
    assert "block 1" in body["error"]
