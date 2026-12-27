"""Winnowing: pick fingerprints from a hash list (rightmost minimum, last-position check)."""

from collections.abc import Sequence

from simcheck.models import Fingerprints


def winnow(hashes: Sequence[int], w: int) -> Fingerprints:
    """Return [(hash, position)] with 0-based positions in `hashes`.

    For each window of w consecutive hashes take the minimum; on a tie take the
    rightmost one. Record it only if its position differs from the last recorded
    position. Returns [] when there are fewer than w hashes.
    """
    if w < 1:
        raise ValueError("w must be at least 1")
    chosen: Fingerprints = []
    last = -1
    for start in range(len(hashes) - w + 1):
        window = hashes[start : start + w]
        smallest = min(window)
        pos = start + w - 1 - window[::-1].index(smallest)  # rightmost minimum
        if pos != last:
            chosen.append((hashes[pos], pos))
            last = pos
    return chosen


def fingerprint_set(chosen: Fingerprints) -> set[int]:
    """The hash values only. Later phases score on this set."""
    return {value for value, _ in chosen}
