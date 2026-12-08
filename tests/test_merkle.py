import pytest

from blockchain_toolkit.hashing import sha256_hex
from blockchain_toolkit.merkle import EMPTY_ROOT, merkle_proof, merkle_root, verify_proof

LEAVES = [sha256_hex(f"tx{i}") for i in range(7)]


def test_empty_and_single():
    assert merkle_root([]) == EMPTY_ROOT
    assert merkle_root(LEAVES[:1]) == LEAVES[0]


def test_two_leaves():
    expected = sha256_hex(bytes.fromhex(LEAVES[0]) + bytes.fromhex(LEAVES[1]))
    assert merkle_root(LEAVES[:2]) == expected


def test_odd_count_duplicates_last_leaf():
    assert merkle_root(LEAVES[:3]) == merkle_root(LEAVES[:3] + [LEAVES[2]])


def test_order_matters():
    assert merkle_root(LEAVES) != merkle_root(list(reversed(LEAVES)))


@pytest.mark.parametrize("count", [1, 2, 3, 4, 5, 7])
def test_every_proof_verifies(count):
    leaves = LEAVES[:count]
    root = merkle_root(leaves)
    for i, leaf in enumerate(leaves):
        assert verify_proof(leaf, merkle_proof(leaves, i), root)


def test_proof_fails_for_other_leaf():
    root = merkle_root(LEAVES)
    proof = merkle_proof(LEAVES, 2)
    assert not verify_proof(LEAVES[3], proof, root)


def test_proof_index_out_of_range():
    with pytest.raises(IndexError):
        merkle_proof(LEAVES, len(LEAVES))
