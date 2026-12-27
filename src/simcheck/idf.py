"""IDF weights over one collection (manuscript: IDF step; decisions D1, D10)."""

import math
from collections import Counter
from collections.abc import Iterable, Sequence

from simcheck.models import HashList


def document_frequency(hash_lists: Iterable[Sequence[int]]) -> Counter[int]:
    """df[x] = number of files whose hash list contains x. A file counts once per hash."""
    df: Counter[int] = Counter()
    for hashes in hash_lists:
        df.update(set(hashes))
    return df


def idf_weight(df: int, n_files: int) -> float:
    """Smoothed IDF: ln((1 + N) / (1 + df)) + 1. Always >= 1 when df <= N."""
    if n_files < 1:
        raise ValueError("N must be at least 1")
    if not 0 <= df <= n_files:
        raise ValueError("df must be between 0 and N")
    return math.log((1 + n_files) / (1 + df)) + 1.0


def build_idf(hash_lists: Sequence[HashList]) -> tuple[dict[int, float], Counter[int]]:
    """Return (idf, df) for the comparable files. N = len(hash_lists)."""
    n_files = len(hash_lists)
    df = document_frequency(hash_lists)
    return {x: idf_weight(d, n_files) for x, d in df.items()}, df
