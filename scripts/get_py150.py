"""Py150 (eth_py150_open): filter an already-extracted copy into data/interim.

Usage:
  python scripts/get_py150.py ROOT data/interim --max-files 20000 [--license-csv LIC.csv]
ROOT: folder whose children are <owner>/<repo>/... (example: 0rpc/zerorpc-python/setup.py).
LIC.csv (optional) has the columns filepath,license (the field names used on the dataset card).
"""

import argparse
import random
from pathlib import Path

import dataio

PERMISSIVE = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "bsd", "isc", "unlicense"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("interim")
    p.add_argument("--max-files", type=int, default=20000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--license-csv")
    a = p.parse_args()
    root = Path(a.root)
    licenses = None
    if a.license_csv:
        licenses = {
            r["filepath"]: r["license"].lower() for r in dataio.read_csv(Path(a.license_csv))
        }
    else:
        print(
            "WARNING: no license file given; licences are NOT checked (record this in MANIFEST.md)"
        )
    paths = sorted(p for p in root.rglob("*.py") if p.is_file())
    random.Random(a.seed).shuffle(paths)
    items = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        if licenses is not None and licenses.get(rel) not in PERMISSIVE:
            continue
        parts = rel.split("/")
        if len(parts) < 3:
            continue
        group = "/".join(parts[:2])  # owner/repo
        items.append((group, "__".join(parts[2:]).removesuffix(".py"), path))
        if len(items) >= a.max_files:  # candidates read, before filtering
            break
    ok = ((g, i, p.read_bytes()) for g, i, p in items)
    counts = dataio.build_interim(ok, Path(a.interim), "py150")
    print(counts)


if __name__ == "__main__":
    main()
