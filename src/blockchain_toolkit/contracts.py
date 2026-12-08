"""A small contract runtime.

Contracts are Python classes. Only methods decorated with ``@external`` can
be called from outside, every call sees who made it through ``self.caller``,
and a call that raises leaves storage exactly as it was before the call, the
same all-or-nothing behaviour a real chain gives you on revert.
"""

from __future__ import annotations

import copy
import itertools
from dataclasses import dataclass, field
from typing import Any

from .hashing import hash_object


class ContractError(Exception):
    """Raised by contract code to revert the current call."""


def external(method):
    method.__external__ = True
    return method


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


class Contract:
    def __init__(self):
        self.storage: dict[str, Any] = {}
        self.caller: str | None = None
        self.address: str | None = None
        self._events: list[dict[str, Any]] = []

    def setup(self, *args, **kwargs) -> None:
        """Called once at deploy time with ``self.caller`` set to the deployer."""

    def emit(self, name: str, **data: Any) -> None:
        self._events.append({"event": name, **data})


@dataclass
class Receipt:
    contract: str
    method: str
    caller: str
    success: bool
    result: Any = None
    error: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)


class ContractRuntime:
    def __init__(self):
        self.contracts: dict[str, Contract] = {}
        self.receipts: list[Receipt] = []
        self._deploy_counter = itertools.count()

    def deploy(self, contract_cls: type[Contract], deployer: str, *args, **kwargs) -> str:
        contract = contract_cls()
        address = "0x" + hash_object([contract_cls.__name__, deployer, next(self._deploy_counter)])[-40:]
        contract.address = address
        contract.caller = deployer
        try:
            contract.setup(*args, **kwargs)
        finally:
            contract.caller = None
            contract._events.clear()
        self.contracts[address] = contract
        return address

    def call(self, address: str, caller: str, method: str, *args, **kwargs) -> Receipt:
        contract = self.contracts.get(address)
        if contract is None:
            raise KeyError(f"no contract at {address}")
        func = getattr(contract, method, None)
        if func is None or not getattr(func, "__external__", False):
            raise AttributeError(f"{type(contract).__name__} has no external method {method!r}")

        snapshot = copy.deepcopy(contract.storage)
        contract.caller = caller
        contract._events = []
        try:
            result = func(*args, **kwargs)
            receipt = Receipt(address, method, caller, True, result, events=contract._events)
        except ContractError as exc:
            contract.storage = snapshot
            receipt = Receipt(address, method, caller, False, error=str(exc))
        finally:
            contract.caller = None
            contract._events = []
        self.receipts.append(receipt)
        return receipt

    def at(self, address: str) -> Contract:
        return self.contracts[address]


class Token(Contract):
    """A fungible token with the familiar transfer/approve/transferFrom shape."""

    def setup(self, name: str, symbol: str, supply: int):
        self.storage.update(name=name, symbol=symbol, supply=supply, balances={}, allowances={})
        self.storage["balances"][self.caller] = supply

    def _move(self, sender: str, recipient: str, amount: int) -> None:
        balances = self.storage["balances"]
        require(amount > 0, "amount must be positive")
        require(balances.get(sender, 0) >= amount, "insufficient balance")
        balances[sender] -= amount
        balances[recipient] = balances.get(recipient, 0) + amount
        self.emit("Transfer", sender=sender, recipient=recipient, amount=amount)

    @external
    def balance_of(self, owner: str) -> int:
        return self.storage["balances"].get(owner, 0)

    @external
    def transfer(self, recipient: str, amount: int) -> bool:
        self._move(self.caller, recipient, amount)
        return True

    @external
    def approve(self, spender: str, amount: int) -> bool:
        require(amount >= 0, "allowance cannot be negative")
        self.storage["allowances"].setdefault(self.caller, {})[spender] = amount
        self.emit("Approval", owner=self.caller, spender=spender, amount=amount)
        return True

    @external
    def allowance(self, owner: str, spender: str) -> int:
        return self.storage["allowances"].get(owner, {}).get(spender, 0)

    @external
    def transfer_from(self, owner: str, recipient: str, amount: int) -> bool:
        allowed = self.allowance(owner, self.caller)
        require(allowed >= amount, "allowance exceeded")
        self._move(owner, recipient, amount)
        self.storage["allowances"][owner][self.caller] = allowed - amount
        return True


class Escrow(Contract):
    """Holds a payment until the buyer confirms delivery or the arbiter steps in.

    It keeps its own ledger of deposits rather than moving real coins, which
    keeps the example focused on state transitions and access control.
    """

    def setup(self, seller: str, arbiter: str, price: int):
        require(price > 0, "price must be positive")
        self.storage.update(
            buyer=self.caller,
            seller=seller,
            arbiter=arbiter,
            price=price,
            deposited=0,
            state="awaiting_payment",
            paid_to=None,
        )

    @external
    def deposit(self, amount: int) -> str:
        s = self.storage
        require(self.caller == s["buyer"], "only the buyer can deposit")
        require(s["state"] == "awaiting_payment", f"cannot deposit while {s['state']}")
        require(amount == s["price"], f"deposit must be exactly {s['price']}")
        s["deposited"] = amount
        s["state"] = "funded"
        self.emit("Funded", amount=amount)
        return s["state"]

    def _release(self, to: str) -> str:
        s = self.storage
        require(s["state"] == "funded", f"cannot release while {s['state']}")
        s["paid_to"] = to
        s["state"] = "closed"
        self.emit("Released", to=to, amount=s["deposited"])
        return to

    @external
    def confirm_delivery(self) -> str:
        require(self.caller == self.storage["buyer"], "only the buyer can confirm")
        return self._release(self.storage["seller"])

    @external
    def resolve(self, refund_buyer: bool) -> str:
        require(self.caller == self.storage["arbiter"], "only the arbiter can resolve")
        to = self.storage["buyer"] if refund_buyer else self.storage["seller"]
        return self._release(to)

    @external
    def status(self) -> dict[str, Any]:
        return dict(self.storage)
