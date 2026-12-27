"""Print what is inside a folder so nobody has to guess a dataset layout.

python scripts/inspect_tree.py PATH [--depth 3]
"""

import argparse
from collections import Counter
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--depth", type=int, default=3)
    a = p.parse_args()
    root = Path(a.path)
    print(
        "extensions:", dict(Counter(f.suffix or "(none)" for f in root.rglob("*") if f.is_file()))
    )
    for d in sorted(x for x in root.rglob("*") if x.is_dir()):
        depth = len(d.relative_to(root).parts)
        if depth <= a.depth:
            n = sum(1 for f in d.iterdir() if f.is_file())
            print("  " * depth + f"{d.name}/  ({n} files)")
    sample = next(
        (
            f
            for f in sorted(root.rglob("*"))
            if f.is_file() and f.suffix in {".txt", ".csv", ".py", ".json"}
        ),
        None,
    )
    if sample:
        print(f"first lines of {sample}:")
        print(sample.read_text(errors="replace")[:600])


if __name__ == "__main__":
    main()
