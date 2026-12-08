"""Merkle trees in the Bitcoin style: an odd node at any level is paired with itself."""

from __future__ import annotations

from .hashing import sha256_hex

EMPTY_ROOT = sha256_hex(b"")


def _parent(left: str, right: str) -> str:
    return sha256_hex(bytes.fromhex(left) + bytes.fromhex(right))


def _next_level(level: list[str]) -> list[str]:
    if len(level) % 2:
        level = level + [level[-1]]
    return [_parent(level[i], level[i + 1]) for i in range(0, len(level), 2)]


def merkle_root(leaves: list[str]) -> str:
    if not leaves:
        return EMPTY_ROOT
    level = list(leaves)
    while len(level) > 1:
        level = _next_level(level)
    return level[0]


def merkle_proof(leaves: list[str], index: int) -> list[tuple[str, str]]:
    """Return the sibling path for ``leaves[index]``.

    Each step is ``(side, sibling_hash)`` where side says whether the sibling
    sits on the "left" or "right" of the running hash.
    """
    if not 0 <= index < len(leaves):
        raise IndexError("leaf index out of range")
    proof = []
    level = list(leaves)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        if index % 2:
            proof.append(("left", level[index - 1]))
        else:
            proof.append(("right", level[index + 1]))
        level = _next_level(level)
        index //= 2
    return proof


def verify_proof(leaf: str, proof: list[tuple[str, str]], root: str) -> bool:
    current = leaf
    for side, sibling in proof:
        if side == "left":
            current = _parent(sibling, current)
        elif side == "right":
            current = _parent(current, sibling)
        else:
            raise ValueError(f"bad proof step: {side!r}")
    return current == root
