"""Deterministic, valid ULIDs (Crockford base32) so generated IDs load straight into the ledger.

A ULID is 48 bits of millisecond timestamp + 80 random bits, written as 26 base32 characters.
Using the transfer's own timestamp keeps IDs sorted by time, like the ledger's real IDs.
"""

import numpy as np

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32: no I, L, O, U


def _encode(value: int, length: int) -> str:
    chars = []
    for _ in range(length):
        chars.append(ALPHABET[value & 31])
        value >>= 5
    return "".join(reversed(chars))


def ulid(timestamp_ms: int, rng: np.random.Generator) -> str:
    randomness = int.from_bytes(rng.bytes(10), "big")  # 80 random bits
    return _encode(timestamp_ms, 10) + _encode(randomness, 16)


def prefixed(prefix: str, timestamp_ms: int, rng: np.random.Generator) -> str:
    return f"{prefix}_{ulid(timestamp_ms, rng)}"
