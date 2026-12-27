"""Build labeled collections (one collection = one assignment) with planted clones.

  python scripts/build_collections.py --source codenet --interim data/interim --out data
  python scripts/build_collections.py --source py150   --interim data/interim --out data
  python scripts/build_collections.py --source gpt     --interim data/interim --out data
Writes <out>/<split>/files/<collection>/<file_id>.py plus files.csv and pairs.csv per split.
"""

import argparse
import hashlib
import itertools
import random
import shutil
from pathlib import Path

import dataio
from simcheck.evalkit.clones_t3 import CloneError, make_t3
from simcheck.evalkit.clones_t12 import make_t1, make_t2

PREFIX = {"codenet": "cn", "py150": "py", "gpt": "gpt"}
NEG_KIND = {"codenet": "neg_same_problem", "py150": "neg_mixed", "gpt": "neg_gpt"}
FILE_FIELDS = [
    "source", "collection_id", "file_id", "group_id", "relpath", "origin_id",
    "role", "family_id", "clone_type", "ops", "sha256", "n_lines",
]  # fmt: skip
PAIR_FIELDS = ["source", "collection_id", "file_a", "file_b", "label", "pair_kind"]


def read_interim(interim: Path, rel: str) -> str:
    return (interim / rel).read_bytes().decode("utf-8")


def plan_codenet(rows, a):
    groups = {}
    for r in rows:
        groups.setdefault(r["group_id"], []).append(r)
    order = sorted(groups, key=lambda g: hashlib.sha256(g.encode()).hexdigest())
    taken = {"calibration": 0, "evaluation": 0}
    for g in order:
        split = dataio.split_of(g)
        if len(groups[g]) >= a.originals and taken[split] < a.collections:
            taken[split] += 1
            yield f"cn_{g}", split, groups[g]


def plan_py150(rows, a):
    by_repo = {}
    for r in rows:
        by_repo.setdefault(r["group_id"], []).append(r)
    rng = random.Random(a.seed)
    pool = [rng.choice(v) for _, v in sorted(by_repo.items())]  # one file per repository
    rng.shuffle(pool)
    for k in range(min(a.collections, len(pool) // a.originals)):
        yield f"py_c{k + 1:03d}", "evaluation", pool[k * a.originals : (k + 1) * a.originals]


def make_clone(kind, text, rng):
    for _ in range(5):
        try:
            return {"T1": make_t1, "T2": make_t2, "T3": make_t3}[kind](text, rng)
        except CloneError:
            continue
    return None


def write_entries(out, split, cid, source, entries, rng):
    """entries: dicts with text, group_id, origin_id, role, clone_type, ops, family (key)."""
    rng.shuffle(entries)
    for i, e in enumerate(entries, 1):
        e["file_id"] = f"{cid}_f{i:03d}"
    first = {}
    for e in entries:
        first.setdefault(e["family"], e["file_id"])
    files, pairs = [], []
    for e in entries:
        rel = f"files/{cid}/{e['file_id']}.py"
        path = out / split / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(e["text"].encode("utf-8"))
        files.append(
            dict(
                source=source, collection_id=cid, file_id=e["file_id"], group_id=e["group_id"],
                relpath=rel, origin_id=e["origin_id"], role=e["role"], family_id=e["family"],
                clone_type=e["clone_type"], ops=e["ops"],
                sha256=dataio.sha256_text(e["text"].replace("\r\n", "\n")),
                n_lines=e["text"].count("\n") + 1,
            )
        )  # fmt: skip
    kind_of = {e["family"]: e["clone_type"] for e in entries if e["clone_type"] != "none"}
    for x, y in itertools.combinations(sorted(entries, key=lambda e: e["file_id"]), 2):
        same = x["family"] == y["family"]
        pairs.append(
            dict(
                source=source, collection_id=cid, file_a=x["file_id"], file_b=y["file_id"],
                label=int(same), pair_kind=kind_of[x["family"]] if same else NEG_KIND[source],
            )
        )  # fmt: skip
    return files, pairs


def original_entry(row, interim):
    return {
        "text": read_interim(interim, row["relpath"]),
        "group_id": row["group_id"],
        "origin_id": row["item_id"],
        "role": "original",
        "clone_type": "none",
        "ops": "",
        "family": f"{row['group_id']}/{row['item_id']}",
    }


def build_one(cid, split, rows, a, interim, out):
    rng = random.Random(f"{a.seed}:{cid}")
    entries = [original_entry(r, interim) for r in rng.sample(rows, a.originals)]
    kinds = ["T1"] * a.t1 + ["T2"] * a.t2 + ["T3"] * a.t3
    for kind, parent in zip(kinds, rng.sample(entries[:], len(kinds)), strict=True):
        made = make_clone(kind, parent["text"], rng)
        if made:
            entries.append(
                dict(parent, text=made[0], role="clone", clone_type=kind, ops=";".join(made[1]))
            )
    return write_entries(out, split, cid, a.source, entries, rng)


def build_gpt(a, interim, out):
    pairs = dataio.read_csv(interim / "gptclonebench_pairs.csv")
    rng = random.Random(a.seed)
    rng.shuffle(pairs)
    for k in range(min(a.collections, len(pairs) // a.gpt_pairs)):
        entries = []
        for p in pairs[k * a.gpt_pairs : (k + 1) * a.gpt_pairs]:
            for side in ("file_a", "file_b"):
                entries.append(
                    dict(text=read_interim(interim, p[side]), group_id=p["pair_id"],
                         origin_id=p[side], role="fragment", clone_type=p["kind"], ops="",
                         family=p["pair_id"])
                )  # fmt: skip
        yield (
            f"gpt_c{k + 1:03d}",
            "evaluation",
            write_entries(out, "evaluation", f"gpt_c{k + 1:03d}", "gpt", entries, rng),
        )


def clean(out: Path, source: str):
    for split in ("calibration", "evaluation"):
        for d in (out / split / "files").glob(f"{PREFIX[source]}_*"):
            shutil.rmtree(d)
        for name, fields in (("files.csv", FILE_FIELDS), ("pairs.csv", PAIR_FIELDS)):
            path = out / split / name
            if path.exists():
                keep = [r for r in dataio.read_csv(path) if r["source"] != source]
                dataio.write_csv(path, fields, keep)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=list(PREFIX), required=True)
    p.add_argument("--interim", default="data/interim")
    p.add_argument("--out", default="data")
    p.add_argument("--collections", type=int, default=20)
    p.add_argument("--originals", type=int, default=30)
    p.add_argument("--t1", type=int, default=3)
    p.add_argument("--t2", type=int, default=3)
    p.add_argument("--t3", type=int, default=4)
    p.add_argument("--gpt-pairs", type=int, default=20)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    interim, out = Path(a.interim), Path(a.out)
    clean(out, a.source)
    acc = {"calibration": ([], []), "evaluation": ([], [])}
    if a.source == "gpt":
        results = build_gpt(a, interim, out)
    else:
        rows = dataio.read_csv(interim / f"{a.source}_index.csv")
        plan = {"codenet": plan_codenet, "py150": plan_py150}[a.source](rows, a)
        results = (
            (cid, split, build_one(cid, split, g, a, interim, out)) for cid, split, g in plan
        )
    for _cid, split, (files, pairs) in results:
        acc[split][0].extend(files)
        acc[split][1].extend(pairs)
    for split, (files, pairs) in acc.items():
        for name, fields, new in (
            ("files.csv", FILE_FIELDS, files),
            ("pairs.csv", PAIR_FIELDS, pairs),
        ):
            path = out / split / name
            old = dataio.read_csv(path) if path.exists() else []
            dataio.write_csv(path, fields, old + new)
        pos = sum(int(q["label"]) for q in pairs)
        print(split, "files:", len(files), "pairs:", len(pairs), "positives:", pos)


if __name__ == "__main__":
    main()
