"""CodeNet Python subset: list, extract metadata, select, extract chosen files, filter.

Usage (from the repo root, venv active):
  python scripts/get_codenet.py list    ARCHIVE data/raw/codenet_listing.txt
  python scripts/get_codenet.py meta    ARCHIVE data/raw/codenet_meta
  python scripts/get_codenet.py select  data/raw/codenet_meta data/raw/codenet_selection.csv
  python scripts/get_codenet.py extract ARCHIVE data/raw/codenet_selection.csv data/raw/codenet
  python scripts/get_codenet.py filter  data/raw/codenet data/interim
"""

import argparse
import random
import re
import tarfile
from pathlib import Path

import dataio

META_COLS = {"submission_id", "problem_id", "user_id", "language", "status", "filename_ext"}
DATA_RE = re.compile(r"/data/(p\d{5})/Python/(s\d{9})\.py$")


def cmd_list(a):
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(a.archive, "r|gz") as tf, open(a.out, "w", encoding="utf-8") as out:
        for m in tf:
            out.write(m.name + "\n")


def cmd_meta(a):
    out = Path(a.out)
    with tarfile.open(a.archive, "r|gz") as tf:
        for m in tf:
            if m.isfile() and "/metadata/" in m.name and m.name.endswith(".csv"):
                out.mkdir(parents=True, exist_ok=True)
                (out / Path(m.name).name).write_bytes(tf.extractfile(m).read())


def cmd_select(a):
    rng = random.Random(a.seed)
    allowed = None
    if a.problems_file:
        allowed = set(Path(a.problems_file).read_text().split())
    candidates = {}
    for f in sorted(Path(a.meta).glob("p?????.csv")):
        rows = dataio.read_csv(f)
        if rows and not META_COLS <= set(rows[0]):
            raise SystemExit(f"{f.name}: unexpected columns {sorted(rows[0])}; edit META_COLS")
        by_user = {}
        for r in rows:
            if (
                r["language"] == "Python"
                and r["status"] == "Accepted"
                and r["filename_ext"] == "py"
            ):
                by_user.setdefault(r["user_id"], r)  # one submission per user
        pid = f.stem
        if len(by_user) >= a.per_problem and (allowed is None or pid in allowed):
            candidates[pid] = list(by_user.values())
    chosen = rng.sample(sorted(candidates), min(a.problems, len(candidates)))
    rows = []
    for pid in sorted(chosen):
        for r in rng.sample(candidates[pid], a.per_problem):
            rows.append({k: r[k] for k in ("problem_id", "submission_id", "user_id")})
    dataio.write_csv(Path(a.out), ["problem_id", "submission_id", "user_id"], rows)
    print(f"{len(candidates)} eligible problems, selected {len(chosen)}, {len(rows)} files")


def cmd_extract(a):
    wanted = {(r["problem_id"], r["submission_id"]) for r in dataio.read_csv(Path(a.selection))}
    out = Path(a.out)
    got = 0
    with tarfile.open(a.archive, "r|gz") as tf:
        for m in tf:
            hit = DATA_RE.search(m.name) if m.isfile() else None
            if hit and hit.groups() in wanted:
                d = out / hit.group(1)
                d.mkdir(parents=True, exist_ok=True)
                (d / f"{hit.group(2)}.py").write_bytes(tf.extractfile(m).read())
                got += 1
    print(f"extracted {got} of {len(wanted)}")


def cmd_filter(a):
    raw = Path(a.raw)
    items = (
        (p.parent.name, p.stem, p.read_bytes()) for p in sorted(raw.glob("p?????/s?????????.py"))
    )
    counts = dataio.build_interim(items, Path(a.interim), "codenet")
    print(counts)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(required=True)

    def add(name, func, *positional):
        sp = sub.add_parser(name)
        for arg in positional:
            sp.add_argument(arg)
        sp.set_defaults(f=func)
        return sp

    add("list", cmd_list, "archive", "out")
    add("meta", cmd_meta, "archive", "out")
    sel = add("select", cmd_select, "meta", "out")
    sel.add_argument("--problems", type=int, default=60)
    sel.add_argument("--per-problem", type=int, default=40)
    sel.add_argument("--seed", type=int, default=42)
    sel.add_argument("--problems-file")
    add("extract", cmd_extract, "archive", "selection", "out")
    add("filter", cmd_filter, "raw", "interim")
    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
