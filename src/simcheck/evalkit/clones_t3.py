"""Type-3 clone generator: a few statement-level edits, then renaming."""

import ast
import copy
import random

from simcheck.evalkit.clones_t12 import rename_identifiers


class CloneError(Exception):
    """Raised when no edit could be applied to a file."""


class _Canon(ast.NodeTransformer):
    """Mimic the normalizer on an AST: every name and literal becomes a fixed label."""

    def visit_Name(self, node):
        return ast.Name(id="ID", ctx=node.ctx)

    def visit_arg(self, node):
        self.generic_visit(node)
        node.arg = "ID"
        return node

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.name = "ID"
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = "ID"
        return node

    def visit_keyword(self, node):
        self.generic_visit(node)
        node.arg = "ID" if node.arg else None
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, bool) or node.value is None:
            return node
        return ast.Constant(value=0 if isinstance(node.value, int | float | complex) else "s")


def canonical(tree: ast.AST) -> str:
    return ast.dump(_Canon().visit(copy.deepcopy(tree)))


def _blocks(tree: ast.AST):
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list) and block and isinstance(block[0], ast.stmt):
                yield block


def _names(node: ast.AST, ctx) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ctx)}


def swap_independent(tree, rng) -> bool:
    options = []
    for block in _blocks(tree):
        for i in range(len(block) - 1):
            a, b = block[i], block[i + 1]
            if isinstance(a, ast.Assign) and isinstance(b, ast.Assign):
                wa, wb = _names(a, ast.Store), _names(b, ast.Store)
                ra, rb = _names(a.value, ast.Load), _names(b.value, ast.Load)
                if not (wa & rb or wb & ra or wa & wb):
                    options.append((block, i))
    if not options:
        return False
    block, i = rng.choice(options)
    block[i], block[i + 1] = block[i + 1], block[i]
    return True


def swap_branches(tree, rng) -> bool:
    options = [n for n in ast.walk(tree) if isinstance(n, ast.If) and n.orelse]
    if not options:
        return False
    node = rng.choice(options)
    node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    node.body, node.orelse = node.orelse, node.body
    return True


def for_to_while(tree, rng) -> bool:
    options = []
    for block in _blocks(tree):
        for i, st in enumerate(block):
            if (
                isinstance(st, ast.For)
                and isinstance(st.target, ast.Name)
                and isinstance(st.iter, ast.Call)
                and isinstance(st.iter.func, ast.Name)
                and st.iter.func.id == "range"
                and len(st.iter.args) == 1
                and not st.orelse
                and not any(isinstance(n, ast.Continue) for n in ast.walk(st))
            ):
                options.append((block, i))
    if not options:
        return False
    block, i = rng.choice(options)
    st, var = block[i], block[i].target.id
    limit = ast.unparse(st.iter.args[0])
    new = ast.parse(f"{var} = 0\nwhile {var} < {limit}:\n    pass\n").body
    new[1].body = st.body + ast.parse(f"{var} += 1").body
    block[i : i + 1] = new
    return True


def insert_statement(tree, rng) -> bool:
    block = rng.choice(list(_blocks(tree)))
    stmt = ast.parse(f"unused_{rng.randrange(1000)} = {rng.randint(1, 9)}").body[0]
    block.insert(rng.randint(1, len(block)), stmt)
    return True


def delete_statement(tree, rng) -> bool:
    options = [
        (b, i)
        for b in _blocks(tree)
        if len(b) >= 3
        for i, s in enumerate(b[1:-1], 1)
        if isinstance(s, ast.Expr | ast.Assign)
    ]
    if not options:
        return False
    block, i = rng.choice(options)
    del block[i]
    return True


OPS = {
    "swap_independent": swap_independent,
    "swap_branches": swap_branches,
    "for_to_while": for_to_while,
    "insert_statement": insert_statement,
    "delete_statement": delete_statement,
}


def make_t3(src: str, rng: random.Random, n_ops: int = 2) -> tuple[str, list[str]]:
    tree = ast.parse(src)
    before = canonical(tree)
    applied: list[str] = []
    for name in rng.sample(sorted(OPS), len(OPS)):
        if len(applied) >= n_ops and canonical(tree) != before:
            break
        if OPS[name](tree, rng):
            applied.append(name)
    if not applied or canonical(tree) == before:
        raise CloneError("edits left the normalized structure unchanged")
    ast.fix_missing_locations(tree)
    out = rename_identifiers(ast.unparse(tree) + "\n", rng)
    ast.parse(out)  # must still be valid Python
    return out, applied + ["rename"]
