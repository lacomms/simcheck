"""GPTCloneBench: read pairs, keep valid Python fragments, write the interim pair list.

Step 1: run  python scripts/inspect_tree.py <extracted folder>  and note the layout in
        docs/data_plan.md.
Step 2: implement read_pairs() below for that layout.
Step 3: python scripts/get_gptclonebench.py <extracted folder> data/interim
"""

import argparse
import ast
import textwrap
import warnings
from collections.abc import Iterator
from pathlib import Path

import dataio

MIN_TOKENS_FRAGMENT = 30  # A7: fragments are shorter than whole programs
KINDS = {"gpt_t1t2", "gpt_t3t4"}  # false semantic (Type-1/2) and true semantic (Type-3/4)

# Layout found with inspect_tree.py: standalone/<kind folder>/py/**/*.py
# One file holds one whole pair: two code fragments one after the other.
FOLDERS = (
    ("gpt_t1t2", "false_semantic_clones"),
    ("gpt_t3t4", "true_semantic_clones"),
)


def _parses(code: str) -> bool:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(textwrap.dedent(code))
        return True
    except (SyntaxError, ValueError):
        return False


def split_pair(text: str) -> tuple[str, str] | None:
    """Split one file into its two fragments, or return None if no valid split exists.

    A cut is only allowed after a blank line, before a line that starts with the same first
    word as the file (for example 'def'), whatever its indentation, and only if both halves
    are valid Python. The most even split wins.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    first = next((ln for ln in lines if ln.strip()), "")
    first_word = first.split()[0] if first.split() else ""
    best = None
    for i in range(1, len(lines)):
        line = lines[i]
        if not line.strip() or lines[i - 1].strip():
            continue
        words = line.split()
        if not words or words[0] != first_word:
            continue
        a = "\n".join(lines[:i]).strip("\n")
        b = "\n".join(lines[i:]).strip("\n")
        if a and b and _parses(a) and _parses(b):
            gap = abs(len(a) - len(b))
            if best is None or gap < best[0]:
                best = (gap, a, b)
    if best is None:
        return None
    return textwrap.dedent(best[1]), textwrap.dedent(best[2])


def read_pairs(root: Path) -> Iterator[tuple[str, str, bytes, bytes]]:
    """Yield (pair_id, kind, fragment_a_bytes, fragment_b_bytes) for Python pairs only."""
    base = root / "standalone"
    failed = []
    for kind, folder in FOLDERS:
        files = sorted((base / folder / "py").rglob("*.py"))
        ok = 0
        for i, f in enumerate(files):
            text = f.read_text(encoding="utf-8", errors="replace")
            pair = split_pair(text)
            if pair is None:
                failed.append(f"{kind}\t{f}")
                continue
            ok += 1
            a, b = pair
            yield f"{kind}_{i:05d}", kind, a.encode("utf-8"), b.encode("utf-8")
        print(f"{kind}: {len(files)} files, split {ok}, failed {len(files) - ok}")
    Path("data/interim").mkdir(parents=True, exist_ok=True)
    Path("data/interim/gptclonebench_unsplit.txt").write_text("\n".join(failed), encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("interim")
    a = p.parse_args()
    interim = Path(a.interim)
    rows, seen = [], {}
    for pair_id, kind, raw_a, raw_b in read_pairs(Path(a.root)):
        assert kind in KINDS, kind
        ra, ta = dataio.keep_reason(raw_a, MIN_TOKENS_FRAGMENT)
        rb, tb = dataio.keep_reason(raw_b, MIN_TOKENS_FRAGMENT)
        seen[ra if ra != "ok" else rb] = seen.get(ra if ra != "ok" else rb, 0) + 1
        if ta is None or tb is None:
            continue
        rels = []
        for side, text in (("a", ta), ("b", tb)):
            rel = f"gptclonebench/{pair_id}_{side}.py"
            (interim / rel).parent.mkdir(parents=True, exist_ok=True)
            (interim / rel).write_bytes(text.encode("utf-8"))
            rels.append(rel)
        rows.append({"pair_id": pair_id, "kind": kind, "file_a": rels[0], "file_b": rels[1]})
    dataio.write_csv(
        interim / "gptclonebench_pairs.csv", ["pair_id", "kind", "file_a", "file_b"], rows
    )
    print(f"kept {len(rows)} pairs; reasons: {seen}")


if __name__ == "__main__":
    main()
