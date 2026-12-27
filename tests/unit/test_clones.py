import ast
import io
import keyword
import random
import tokenize

import pytest

from simcheck.evalkit.clones_t3 import CloneError, make_t3
from simcheck.evalkit.clones_t12 import make_t1, make_t2

SRC = """import sys


def avg(values, scale=1):
    total = 0
    for v in values:
        total += v * 2
    if total > 10:
        label = "big"
    else:
        label = "small"
    print(label, total, file=sys.stdout)
    return total / len(values)


n = int(input())
data = [int(x) for x in input().split()]
count = 0
for i in range(n):
    if data[i] % 2 == 0:
        count += 1
    else:
        count -= 3
print(avg(data, scale=3), count)
"""


def sig(text: str) -> list[str]:
    """Temporary stand-in for simcheck.tokens (Phase 2 replaces it). No f-strings here."""
    drop = {tokenize.COMMENT, tokenize.NL, tokenize.ENCODING, tokenize.ENDMARKER}
    out = []
    for t in tokenize.generate_tokens(io.StringIO(text.replace("\r\n", "\n")).readline):
        if t.type in drop:
            continue
        if t.type == tokenize.NAME:
            out.append(t.string if keyword.iskeyword(t.string) else "ID")
        elif t.type == tokenize.NUMBER:
            out.append("NUM")
        elif t.type == tokenize.STRING:
            out.append("STR")
        else:
            out.append(t.string if t.type == tokenize.OP else tokenize.tok_name[t.type])
    return out


@pytest.mark.parametrize("seed", range(25))
def test_t1_and_t2_keep_normalized_tokens(seed):
    rng = random.Random(seed)
    for make in (make_t1, make_t2):
        text, _ops = make(SRC, rng)
        ast.parse(text)
        assert sig(text) == sig(SRC)


def test_t2_really_renames():
    text, _ = make_t2(SRC, random.Random(1))
    assert "total" not in text and "values" not in text


@pytest.mark.parametrize("seed", range(25))
def test_t3_changes_structure_and_stays_valid(seed):
    try:
        text, ops = make_t3(SRC, random.Random(seed))
    except CloneError:
        pytest.skip("no edit possible for this seed")
    ast.parse(text)
    assert sig(text) != sig(SRC)
    assert ops[-1] == "rename"


def test_same_seed_gives_same_clone():
    assert make_t3(SRC, random.Random(7)) == make_t3(SRC, random.Random(7))
