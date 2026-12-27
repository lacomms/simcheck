import math

import pytest

from conftest import FILES, FP_POS_A, FP_POS_C
from simcheck.collection import build_collection
from simcheck.models import Settings, Status
from simcheck.pipeline import prepare_file

S = Settings(n=3, w=3)


def records(files=FILES, settings=S):
    return [prepare_file(k, f"{k}.py", v.encode(), settings) for k, v in files.items()]


def test_example_fingerprints_match_section_c():
    col = build_collection(records(), S)
    by_id = {r.file_id: r for r in col.comparable}
    assert [p + 1 for _, p in by_id["A"].fingerprints] == FP_POS_A
    assert [p + 1 for _, p in by_id["C"].fingerprints] == FP_POS_C
    assert len(by_id["B"].fingerprints) == 8


def test_example_idf_values():
    col = build_collection(records(), S)
    assert col.n_files == 3
    assert sorted({round(v, 4) for v in col.idf.values()}) == [1.0, 1.2877, 1.6931]
    # df comes from the full hash lists: B has one hash twice but df counts the file once
    assert max(col.df.values()) == 3 and all(d <= 3 for d in col.df.values())


def test_every_fingerprint_has_an_idf_weight():
    col = build_collection(records(), S)
    for r in col.comparable:
        assert all(h in col.idf for h, _ in r.fingerprints)


def test_bad_and_short_files_are_set_aside_not_counted():
    files = dict(FILES) | {"D": "def f(:\n", "E": "x\n"}
    col = build_collection(records(files), S)
    assert col.n_files == 3
    assert {r.file_id for r in col.skipped} == {"D", "E"}
    assert all(r.status is not Status.OK for r in col.skipped)
    assert all(r.fingerprints == [] for r in col.skipped)
    assert max(col.idf.values()) == pytest.approx(math.log(4 / 2) + 1)


def test_fewer_than_two_comparable_files_raises():
    with pytest.raises(ValueError, match="at least 2"):
        build_collection(records({"A": FILES["A"]}), S)


def test_changing_n_changes_hash_counts_not_status_of_long_files():
    s5 = Settings(n=5, w=4)
    col = build_collection(records(settings=s5), s5)
    assert {r.file_id: len(r.hashes) for r in col.comparable} == {"A": 11, "B": 17, "C": 12}
