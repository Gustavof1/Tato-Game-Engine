"""Read project files without silently accepting ambiguous JSON."""

import json
import math
from pathlib import Path


def _fields(pairs: list[tuple]) -> dict:
    # The default decoder keeps only the last occurrence. That can silently
    # drop an entity property, a test expectation or attribution information.
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f"duplicate field {key!r}")
        record[key] = value
    return record


def _number(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"expected a finite JSON number, got {token}")
    return value


def load_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=_fields,
                      parse_constant=_number, parse_float=_number)
