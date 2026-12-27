"""Type-1 and Type-2 clone generators. Both keep the normalized token list unchanged."""

import ast
import builtins
import io
import keyword
import random
import re
import tokenize

SKIP = {tokenize.COMMENT, tokenize.NL, tokenize.ENCODING, tokenize.ENDMARKER}
PREFIXES = ["tmp", "val", "item", "res", "obj", "acc"]


def _tokens(src: str) -> list[tokenize.TokenInfo]:
    return list(tokenize.generate_tokens(io.StringIO(src).readline))


def _line_sets(src: str) -> tuple[set[int], set[int]]:
    """Lines where a logical line starts, and lines where one ends (NEWLINE token)."""
    starts, ends, at_start = set(), set(), True
    for t in _tokens(src):
        if t.type == tokenize.NEWLINE:
            ends.add(t.start[0])
            at_start = True
        elif t.type in SKIP or t.type in (tokenize.INDENT, tokenize.DEDENT):
            continue
        elif at_start:
            starts.add(t.start[0])
            at_start = False
    return starts, ends


def add_layout_noise(src: str, rng: random.Random, p: float = 0.3) -> str:
    """Type-1: add comment lines, blank lines and trailing comments. Code tokens stay the same."""
    starts, ends = _line_sets(src)
    out = []
    for i, line in enumerate(src.split("\n"), 1):
        if i in starts and rng.random() < p:
            out.append(rng.choice(["", "# checked", "# TODO review", "    "]))
        if i in ends and rng.random() < p:
            line += rng.choice(["  # ok", "  # step", "   "])
        out.append(line)
    return "\n".join(out)


def _rename_targets(tree: ast.AST) -> set[str]:
    names, imported, kwargs = set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Import | ast.ImportFrom):
            imported.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.keyword) and node.arg:
            kwargs.add(node.arg)
    bad = imported | kwargs
    return {
        n
        for n in names - bad
        if not keyword.iskeyword(n) and not hasattr(builtins, n) and not n.startswith("__")
    }


def rename_identifiers(src: str, rng: random.Random) -> str:
    """Type-2: consistently rename user-defined names. Attribute names are left alone."""
    tokens = _tokens(src)
    used = {t.string for t in tokens if t.type == tokenize.NAME}
    mapping: dict[str, str] = {}
    for old in sorted(_rename_targets(ast.parse(src))):
        while True:
            new = f"{rng.choice(PREFIXES)}{rng.randrange(10000)}"
            if new not in used and new not in mapping.values():
                break
        mapping[old] = new
    edits, prev = [], None
    for t in tokens:
        if t.type == tokenize.NAME and t.string in mapping and not (prev and prev.string == "."):
            edits.append((t.start[0], t.start[1], t.end[1], mapping[t.string]))
        if t.type not in (tokenize.NL, tokenize.COMMENT):
            prev = t
    lines = src.split("\n")
    for row, c0, c1, new in sorted(edits, reverse=True):
        lines[row - 1] = lines[row - 1][:c0] + new + lines[row - 1][c1:]
    return "\n".join(lines)


def change_literals(src: str, rng: random.Random) -> str:
    """Type-2: change plain integers and simple one-line strings (NUM and STR stay NUM and STR)."""
    edits = []
    for t in _tokens(src):
        if t.type == tokenize.NUMBER and re.fullmatch(r"[1-9]\d*", t.string):
            edits.append((t.start[0], t.start[1], t.end[1], str(rng.randint(2, 99))))
        elif t.type == tokenize.STRING and re.fullmatch(r"([\"'])[^\"'\\\n]*\1", t.string):
            q = t.string[0]
            edits.append((t.start[0], t.start[1], t.end[1], f"{q}txt{rng.randint(0, 99)}{q}"))
    lines = src.split("\n")
    for row, c0, c1, new in sorted(edits, reverse=True):
        lines[row - 1] = lines[row - 1][:c0] + new + lines[row - 1][c1:]
    return "\n".join(lines)


def make_t1(src: str, rng: random.Random) -> tuple[str, list[str]]:
    out = add_layout_noise(src, rng)
    ops = ["layout_noise"]
    if rng.random() < 0.5:
        out = out.replace("\n", "\r\n")
        ops.append("crlf")
    return out, ops


def make_t2(src: str, rng: random.Random) -> tuple[str, list[str]]:
    out = change_literals(rename_identifiers(src, rng), rng)
    return add_layout_noise(out, rng, p=0.15), ["rename", "literals", "layout_noise"]
