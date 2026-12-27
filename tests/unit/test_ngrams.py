import pytest

from simcheck.ngrams import build_hashes, hash_ngram
from simcheck.tokens import normalize_text


@pytest.mark.parametrize("key", ["A", "B", "C"])
def test_hashes_match_hand_example(ex, key):
    tokens, _ = normalize_text(ex["files"][key])
    hashes = build_hashes(tokens, 3)
    assert [f"{h:016x}"[:8] for h in hashes] == ex["hash8"][key]


@pytest.mark.parametrize("n", [1, 2, 3, 5, 8, 15])
def test_hash_count_is_l_minus_n_plus_1(ex, n):
    tokens = ex["tokens"]["A"]
    assert len(build_hashes(tokens, n)) == len(tokens) - n + 1


def test_guard_when_fewer_tokens_than_n():
    assert build_hashes(["ID", "=", "NUM"], 4) == []
    assert build_hashes([], 1) == []
    assert len(build_hashes(["ID", "=", "NUM"], 3)) == 1


def test_n_below_one_is_rejected():
    with pytest.raises(ValueError):
        build_hashes(["ID"], 0)


def test_hash_properties():
    h = hash_ngram(["ID", "=", "NUM"])
    assert 0 <= h < 2**64
    assert h == hash_ngram(("ID", "=", "NUM"))
    assert hash_ngram(["a", "b"]) != hash_ngram(["b", "a"])
    assert hash_ngram(["ab", "c"]) != hash_ngram(["a", "bc"])  # separator works


def test_hash_value_is_stable_across_runs():
    assert f"{hash_ngram(['ID', '=', 'NUM']):016x}".startswith("972195b0")
