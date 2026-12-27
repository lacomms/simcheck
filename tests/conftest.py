"""Shared fixture: the hand-worked example of section C (3 files, n = 3, w = 3)."""

import pytest

FILES = {
    "A": "a = 1\nb = a + 2\nprint(b)\n",
    "B": "x = 5\ny = x + 9\nprint(y)\nz = y * 2\n",
    "C": "for i in range(3):\n    print(i)\n",
}
TOKENS = {
    "A": "ID = NUM NEWLINE ID = ID + NUM NEWLINE ID ( ID ) NEWLINE".split(),
    "B": ("ID = NUM NEWLINE ID = ID + NUM NEWLINE ID ( ID ) NEWLINE ID = ID * NUM NEWLINE").split(),
    "C": "for ID in ID ( NUM ) : NEWLINE INDENT ID ( ID ) NEWLINE DEDENT".split(),
}
# First 8 hex digits of each 64-bit hash, n = 3 (section C2).
HASH8_A = (
    "972195b0 604f1aab 8d7a30d0 3f8cfc5d 6761c3d5 571cd70b 27cfb068 "
    "c8a91e1e 8d7a30d0 86e0c60d 44316d78 927a27d4 36288966"
).split()
HASH8_B = HASH8_A + "4ed9ed3d 3f8cfc5d 6761c3d5 28d172c5 afae52c2 b94694a5".split()
HASH8_C = (
    "f4ccd2ba 266b9bf2 b6359c58 dc4a3a0c eda2d387 62b0b0d3 329a7fb9 "
    "967a9906 1832d627 6ddf6cd0 44316d78 927a27d4 36288966 8cafabdd"
).split()
HASH8 = {"A": HASH8_A, "B": HASH8_B, "C": HASH8_C}


@pytest.fixture
def ex():
    return {"files": FILES, "tokens": TOKENS, "hash8": HASH8}


# Winnowing, n = 3, w = 3 (section C3), 1-based positions as in the doc.
FP_POS_A = [2, 4, 7, 10, 11, 13]
FP_POS_C = [2, 3, 6, 7, 9, 11, 13]
