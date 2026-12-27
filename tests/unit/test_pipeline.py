from simcheck.models import Settings, Status
from simcheck.pipeline import prepare_file


def test_ok_file_gets_tokens_and_hashes(ex):
    rec = prepare_file("F1", "a.py", ex["files"]["A"].encode(), Settings(n=3, w=3))
    assert rec.status is Status.OK
    assert rec.n_tokens == 15 and len(rec.hashes) == 13 and len(rec.lines) == 15


def test_too_short_for_ngram():
    rec = prepare_file("F1", "s.py", b"x = 1\n", Settings(n=5, w=4))
    assert rec.status is Status.TOO_SHORT_NGRAM and rec.hashes == []
    assert "lower n" in rec.message


def test_too_short_for_window_keeps_hashes_but_is_not_comparable():
    rec = prepare_file("F1", "s.py", b"a = b + c\n", Settings(n=5, w=4))  # L = 6, needs 8
    assert rec.status is Status.TOO_SHORT_WINDOW and len(rec.hashes) == 2


def test_boundary_is_n_plus_w_minus_1():
    ok = prepare_file("F1", "s.py", b"a = b + c + d\n", Settings(n=5, w=4))  # L = 8
    assert ok.status is Status.OK


def test_rejected_files_keep_status_and_message():
    assert prepare_file("F1", "x.txt", b"x", Settings()).status is Status.NOT_PY
    bad = prepare_file("F2", "b.py", b"def f(:\n", Settings())
    assert bad.status is Status.SYNTAX_ERROR and "line 1" in bad.message and bad.tokens == []
