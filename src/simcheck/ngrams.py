"""N-gram hashing: the manuscript's 'Build the hashed n-grams of one file' (decision D8)."""

import hashlib
from collections.abc import Sequence

from simcheck import config
from simcheck.models import HashList


def hash_ngram(gram: Sequence[str]) -> int:
    """64-bit unsigned hash of n tokens: blake2b, 8-byte digest, tokens joined by U+001F."""
    data = config.TOKEN_SEP.join(gram).encode("utf-8")
    digest = hashlib.blake2b(data, digest_size=config.HASH_BYTES).digest()
    return int.from_bytes(digest, "big")


def build_hashes(tokens: Sequence[str], n: int) -> HashList:
    """Return H with L - n + 1 hashes, or an empty list when L < n (step 2)."""
    if n < 1:
        raise ValueError("n must be at least 1")
    length = len(tokens)
    if length < n:
        return []
    return [hash_ngram(tokens[i : i + n]) for i in range(length - n + 1)]
