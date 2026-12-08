import pytest

from blockchain_toolkit import Blockchain, Wallet


@pytest.fixture
def alice():
    return Wallet(0xA11CE)


@pytest.fixture
def bob():
    return Wallet(0xB0B)


@pytest.fixture
def miner():
    return Wallet(0x313E5)


@pytest.fixture
def chain():
    # Difficulty 1 keeps mining near-instant while still exercising the check.
    return Blockchain(difficulty=1, block_reward=50)


@pytest.fixture
def funded_chain(chain, alice):
    chain.mine_block(alice.address)
    return chain
