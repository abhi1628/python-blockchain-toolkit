import pytest

from blockchain_toolkit.contracts import (
    Contract,
    ContractRuntime,
    Escrow,
    Token,
    external,
    require,
)

ALICE, BOB, CAROL = "0xalice", "0xbob", "0xcarol"


@pytest.fixture
def runtime():
    return ContractRuntime()


@pytest.fixture
def token(runtime):
    return runtime.deploy(Token, ALICE, "Demo", "DMO", 1_000)


def balance(runtime, token, who):
    return runtime.call(token, who, "balance_of", who).result


def test_deployer_gets_supply(runtime, token):
    assert balance(runtime, token, ALICE) == 1_000


def test_transfer_emits_event(runtime, token):
    receipt = runtime.call(token, ALICE, "transfer", BOB, 250)
    assert receipt.success
    assert receipt.events == [{"event": "Transfer", "sender": ALICE, "recipient": BOB, "amount": 250}]
    assert balance(runtime, token, BOB) == 250


def test_failed_call_reverts_state(runtime, token):
    receipt = runtime.call(token, BOB, "transfer", CAROL, 1)
    assert not receipt.success
    assert receipt.error == "insufficient balance"
    assert balance(runtime, token, CAROL) == 0


class Ledgerish(Contract):
    def setup(self):
        self.storage["log"] = []

    @external
    def append_then_fail(self, item):
        self.storage["log"].append(item)
        self.emit("Appended", item=item)
        require(False, "changed my mind")


def test_revert_undoes_partial_writes(runtime):
    address = runtime.deploy(Ledgerish, ALICE)
    receipt = runtime.call(address, ALICE, "append_then_fail", "x")
    assert not receipt.success
    assert receipt.events == []
    assert runtime.at(address).storage == {"log": []}


def test_allowance_flow(runtime, token):
    runtime.call(token, ALICE, "approve", BOB, 100)
    assert runtime.call(token, BOB, "transfer_from", ALICE, CAROL, 60).success
    assert runtime.call(token, ALICE, "allowance", ALICE, BOB).result == 40
    assert not runtime.call(token, BOB, "transfer_from", ALICE, CAROL, 41).success
    assert balance(runtime, token, CAROL) == 60


def test_internal_methods_are_not_callable(runtime, token):
    with pytest.raises(AttributeError):
        runtime.call(token, ALICE, "_move", ALICE, BOB, 1)
    with pytest.raises(AttributeError):
        runtime.call(token, ALICE, "setup", "x", "y", 1)


def test_unknown_contract(runtime):
    with pytest.raises(KeyError):
        runtime.call("0xnothing", ALICE, "transfer", BOB, 1)


def test_deploy_addresses_are_unique(runtime):
    a = runtime.deploy(Token, ALICE, "A", "A", 1)
    b = runtime.deploy(Token, ALICE, "A", "A", 1)
    assert a != b


def test_escrow_happy_path(runtime):
    escrow = runtime.deploy(Escrow, ALICE, BOB, CAROL, 100)
    assert not runtime.call(escrow, BOB, "deposit", 100).success
    assert not runtime.call(escrow, ALICE, "deposit", 99).success
    assert runtime.call(escrow, ALICE, "deposit", 100).result == "funded"
    assert not runtime.call(escrow, BOB, "confirm_delivery").success
    assert runtime.call(escrow, ALICE, "confirm_delivery").result == BOB
    status = runtime.call(escrow, CAROL, "status").result
    assert status["state"] == "closed"
    assert status["paid_to"] == BOB


def test_escrow_arbiter_refund(runtime):
    escrow = runtime.deploy(Escrow, ALICE, BOB, CAROL, 100)
    runtime.call(escrow, ALICE, "deposit", 100)
    assert not runtime.call(escrow, BOB, "resolve", False).success
    assert runtime.call(escrow, CAROL, "resolve", True).result == ALICE
    assert not runtime.call(escrow, CAROL, "resolve", False).success
