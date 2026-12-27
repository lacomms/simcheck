import pytest

from simcheck.winnow import fingerprint_set, winnow


def test_tie_takes_rightmost_and_last_position_check():
    # H = [3,1,1,4,1], w = 3 -> 1-based [(1,3), (1,5)]; here 0-based positions 2 and 4
    assert winnow([3, 1, 1, 4, 1], 3) == [(1, 2), (1, 4)]


def test_w_one_keeps_every_hash():
    assert winnow([5, 2, 9], 1) == [(5, 0), (2, 1), (9, 2)]


def test_fewer_hashes_than_w_gives_empty():
    assert winnow([1, 2], 3) == []
    assert winnow([], 3) == []


def test_exactly_w_hashes_gives_one_fingerprint():
    assert winnow([7, 3, 9], 3) == [(3, 1)]


def test_ascending_and_descending():
    assert winnow([1, 2, 3, 4], 2) == [(1, 0), (2, 1), (3, 2)]
    assert winnow([4, 3, 2, 1], 2) == [(3, 1), (2, 2), (1, 3)]


def test_every_window_contains_a_fingerprint_position():
    hashes = [9, 4, 7, 4, 8, 1, 6, 1, 5, 3]
    w = 4
    positions = [p for _, p in winnow(hashes, w)]
    for start in range(len(hashes) - w + 1):
        assert any(start <= p < start + w for p in positions)


def test_positions_strictly_increase_and_values_match():
    hashes = [9, 4, 7, 4, 8, 1, 6, 1, 5, 3]
    out = winnow(hashes, 3)
    assert [p for _, p in out] == sorted({p for _, p in out})
    assert all(hashes[p] == v for v, p in out)


def test_bad_w():
    with pytest.raises(ValueError):
        winnow([1, 2], 0)


def test_fingerprint_set():
    assert fingerprint_set([(1, 2), (1, 4), (5, 6)]) == {1, 5}
