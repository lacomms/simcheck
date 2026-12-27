"""Table 6 tests for Increment 1 on the Phase 1 calibration data (skipped if it is absent)."""

import csv
from pathlib import Path

import pytest

from simcheck.models import Settings, Status
from simcheck.pipeline import prepare_file
from simcheck.tokens import normalize_text

ROOT = Path(__file__).resolve().parents[2] / "data" / "calibration"
pytestmark = pytest.mark.skipif(not (ROOT / "pairs.csv").exists(), reason="no calibration data")


def _rows(name):
    with open(ROOT / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _tokens(relpath):
    raw = (ROOT / relpath).read_bytes()
    rec = prepare_file("x", "f.py", raw, Settings(n=3, w=3))
    assert rec.status is not Status.SYNTAX_ERROR, relpath
    return rec.tokens


def test_clone_labels_hold_with_the_real_normalizer():
    path = {r["file_id"]: r["relpath"] for r in _rows("files.csv")}
    checked = {"T1": 0, "T2": 0, "T3": 0}
    for r in _rows("pairs.csv"):
        kind = r["pair_kind"]
        if kind not in checked:
            continue
        same = _tokens(path[r["file_a"]]) == _tokens(path[r["file_b"]])
        assert same == (kind in ("T1", "T2")), (kind, r["file_a"], r["file_b"])
        checked[kind] += 1
    assert all(checked.values()), checked


def test_hash_count_matches_expected_count():
    for r in _rows("files.csv")[:60]:
        raw = (ROOT / r["relpath"]).read_bytes()
        rec = prepare_file(r["file_id"], "f.py", raw, Settings(n=5, w=4))
        text_tokens, _ = normalize_text(raw.decode("utf-8").replace("\r\n", "\n"))
        assert len(rec.hashes) == max(0, len(text_tokens) - 5 + 1)
