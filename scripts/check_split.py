"""Fail loudly if calibration and evaluation data are mixed or labels are inconsistent.

python scripts/check_split.py data
"""

import sys
from collections import Counter
from pathlib import Path

import dataio


def load(root: Path, split: str):
    return dataio.read_csv(root / split / "files.csv"), dataio.read_csv(root / split / "pairs.csv")


def main(root: Path) -> int:
    errors = []
    cal_f, cal_p = load(root, "calibration")
    ev_f, ev_p = load(root, "evaluation")
    for col in ("group_id", "sha256", "collection_id", "origin_id"):
        both = {r[col] for r in cal_f} & {r[col] for r in ev_f}
        if both:
            errors.append(f"{col} appears in both splits: {sorted(both)[:5]}")
    for split, files, pairs in (("calibration", cal_f, cal_p), ("evaluation", ev_f, ev_p)):
        ids = [r["file_id"] for r in files]
        if len(ids) != len(set(ids)):
            errors.append(f"{split}: duplicate file_id")
        for r in files:
            if not (root / split / r["relpath"]).is_file():
                errors.append(f"{split}: missing file {r['relpath']}")
        size = Counter(r["collection_id"] for r in files)
        want = Counter()
        for r in pairs:
            want[r["collection_id"]] += 1
        for cid, n in size.items():
            if want[cid] != n * (n - 1) // 2:
                errors.append(f"{split}/{cid}: {want[cid]} pairs, expected {n * (n - 1) // 2}")
        fam = Counter((r["collection_id"], r["family_id"]) for r in files)
        expect = Counter()
        for (cid, _), k in fam.items():
            expect[cid] += k * (k - 1) // 2
        got = Counter()
        for r in pairs:
            got[r["collection_id"]] += int(r["label"])
        for cid in size:
            if expect[cid] != got[cid]:
                errors.append(
                    f"{split}/{cid}: {got[cid]} positive pairs, families give {expect[cid]}"
                )
        kinds = Counter(r["pair_kind"] for r in pairs)
        print(split, "files:", len(files), "collections:", len(size), "pair kinds:", dict(kinds))
        if not any(r["label"] == "1" for r in pairs):
            errors.append(f"{split}: no positive pairs")
    for e in errors:
        print("ERROR:", e)
    print("SPLIT CHECK", "FAILED" if errors else "PASSED")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "data")))
