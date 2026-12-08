import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from blockchain_toolkit.cli import main

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.py"))


def test_wallet_command_is_deterministic_for_a_given_key(capsys):
    main(["wallet", "--private-key", "01"])
    out = json.loads(capsys.readouterr().out)
    assert out["public_key"].startswith("0279be667ef9dcbbac55")
    assert out["private_key"] == "0" * 63 + "1"


def test_hash_command(capsys):
    main(["hash", "abc"])
    assert capsys.readouterr().out.strip().startswith("ba7816bf")


def test_demo_save_then_validate(tmp_path, capsys):
    path = tmp_path / "demo.json"
    assert main(["demo", "--difficulty", "1", "--save", str(path)]) == 0
    assert "valid: True" in capsys.readouterr().out
    assert main(["validate", str(path)]) == 0
    assert "valid: 4 blocks" in capsys.readouterr().out


def test_validate_reports_broken_file(tmp_path, capsys):
    path = tmp_path / "demo.json"
    main(["demo", "--difficulty", "1", "--save", str(path)])
    data = json.loads(path.read_text())
    data["blocks"][1]["nonce"] += 1
    path.write_text(json.dumps(data))
    assert main(["validate", str(path)]) == 1
    assert "invalid" in capsys.readouterr().err


def test_pow_command(capsys):
    main(["pow", "--max-difficulty", "2"])
    assert len(capsys.readouterr().out.splitlines()) == 3


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda p: p.name)
def test_example_runs(script):
    if "api" in script.name:
        pytest.importorskip("flask")
    result = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        timeout=120,
        env={**os.environ, "PYTHONHASHSEED": "0"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip()
