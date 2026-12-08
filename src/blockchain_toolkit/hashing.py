from __future__ import annotations

import hashlib
import json
from typing import Any


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj: Any) -> str:
    """Stable JSON encoding used everywhere something gets hashed or signed."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def hash_object(obj: Any) -> str:
    return sha256_hex(canonical_json(obj))
