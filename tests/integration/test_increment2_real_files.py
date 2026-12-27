"""Increment 2 on real calibration files: IDF and winnowing invariants (Table 6)."""

import csv
import math
from pathlib import Path

import pytest

from simcheck.collection import build_collection
from simcheck.models import Settings
from simcheck.pipeline import prepare_file

ROOT = Path(__file__).resolve().parents[2] / "data" / "calibration"
pytestmark = pytest.mark.skipif(not (ROOT / "files.csv").exists(), reason="no calibration data")
S = Settings(n=5, w=4)


def load(limit=80):
    with open(ROOT / "files.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))[:limit]
    out = []
    for row in rows:
        path = ROOT / row["relpath"]
        if path.exists():
            out.append(prepare_file(row["file_id"], path.name, path.read_bytes(), S))
    return out


def test_idf_and_winnowing_invariants():
    col = build_collection(load(), S)
    n = col.n_files
    assert n >= 2
    for rec in col.comparable:
        positions = [p for _, p in rec.fingerprints]
        assert positions == sorted(set(positions))  # strictly increasing
        assert all(rec.hashes[p] == h for h, p in rec.fingerprints)
        assert rec.fingerprints, rec.file_id  # D7 guarantees at least one window
        assert all(h in col.idf for h, _ in rec.fingerprints)
        # every window of w hashes holds a chosen position
        for start in range(len(rec.hashes) - S.w + 1):
            assert any(start <= p < start + S.w for p in positions)
    assert all(1.0 <= v <= math.log((1 + n) / 2) + 1.0 for v in col.idf.values())
