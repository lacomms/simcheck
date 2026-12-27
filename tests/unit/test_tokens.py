import pytest

from simcheck.tokens import normalize_text


@pytest.mark.parametrize("key", ["A", "B", "C"])
def test_section_c_examples(ex, key):
    tokens, lines = normalize_text(ex["files"][key])
    assert tokens == ex["tokens"][key]
    assert len(lines) == len(tokens)


def test_line_numbers_for_file_a(ex):
    _, lines = normalize_text(ex["files"]["A"])
    assert lines == [1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3]


def test_comments_and_blank_lines_are_dropped():
    src = "# header\n\nx = 1  # trailing\n\n\ny = 2\n"
    assert normalize_text(src)[0] == "ID = NUM NEWLINE ID = NUM NEWLINE".split()


def test_missing_final_newline_still_ends_with_newline_token():
    assert normalize_text("x = 1")[0] == ["ID", "=", "NUM", "NEWLINE"]


def test_keywords_kept_and_soft_keywords_are_id():
    assert normalize_text("x = None if True else 0\n")[0][:6] == [
        "ID",
        "=",
        "None",
        "if",
        "True",
        "else",
    ]
    assert normalize_text("match = 1\n")[0] == ["ID", "=", "NUM", "NEWLINE"]


def test_builtins_are_ids():
    assert normalize_text("print(len(x))\n")[0] == "ID ( ID ( ID ) ) NEWLINE".split()


def test_operators_and_symbols_kept():
    toks = normalize_text("a = b ** c // d\n@dec\ndef f(): ...\n")[0]
    assert "**" in toks and "//" in toks and "@" in toks and "..." in toks


def test_unicode_identifier_is_id():
    assert normalize_text("π = 3\n")[0] == ["ID", "=", "NUM", "NEWLINE"]


@pytest.mark.parametrize(
    "src",
    [
        'x = f"a{b + 1}c"\n',
        "x = f'{y!r:>{width}}'\n",
        "x = f\"{f'{y}'}\"\n",
        'x = rf"\\d{y}"\n',
    ],
)
def test_fstring_is_one_str_token(src):
    assert normalize_text(src)[0] == ["ID", "=", "STR", "NEWLINE"]


def test_implicit_string_concatenation_is_two_tokens():
    assert normalize_text('x = "a" f"b{c}"\n')[0] == ["ID", "=", "STR", "STR", "NEWLINE"]


def test_dedent_tokens_at_end_of_file_are_kept():
    toks = normalize_text("if x:\n    if y:\n        z = 1\n")[0]
    assert toks[-2:] == ["DEDENT", "DEDENT"]


def test_renamed_copy_gives_identical_tokens():
    a = "def total(items):\n    s = 0\n    for x in items:\n        s += x * 2\n    return s\n"
    b = "def acc(vals):\n    r = 0  # start\n    for v in vals:\n        r += v * 9\n\n    return r\n"  # noqa: E501
    assert normalize_text(a)[0] == normalize_text(b)[0]
