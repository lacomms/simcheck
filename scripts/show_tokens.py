"""Print the normalized tokens and hashes of one file, for debugging.

python scripts/show_tokens.py path/to/file.py --n 3
"""

import argparse
from pathlib import Path

from simcheck.models import Settings
from simcheck.pipeline import prepare_file


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--n", type=int, default=5)
    p.add_argument("--w", type=int, default=4)
    a = p.parse_args()
    path = Path(a.path)
    rec = prepare_file("F1", path.name, path.read_bytes(), Settings(n=a.n, w=a.w))
    print(f"status={rec.status} message={rec.message!r} L={rec.n_tokens} hashes={len(rec.hashes)}")
    print("tokens:", " ".join(rec.tokens))
    for i, h in enumerate(rec.hashes, 1):
        gram = " ".join(rec.tokens[i - 1 : i - 1 + a.n])
        print(f"{i:4d}  {h:016x}  {gram}")


if __name__ == "__main__":
    main()
