import pytest

from simcheck.models import Status
from simcheck.validate import validate_file


def test_valid_file_is_ok():
    status, text, msg = validate_file("a.py", b"x = 1\n")
    assert (status, text, msg) == (Status.OK, "x = 1\n", "")


def test_extension_check_ignores_case_and_rejects_others():
    assert validate_file("A.PY", b"x = 1\n")[0] is Status.OK
    assert validate_file("notes.txt", b"x = 1\n")[0] is Status.NOT_PY
    assert validate_file("script.py.txt", b"x = 1\n")[0] is Status.NOT_PY


def test_syntax_error_reports_line():
    status, text, msg = validate_file("bad.py", b"x = 1\ndef f(:\n    pass\n")
    assert status is Status.SYNTAX_ERROR and text == ""
    assert "line 2" in msg


@pytest.mark.parametrize("src", [b"print 'hello'\n", b"if x:\n\tfoo\n        bar\n"])
def test_python2_and_tab_errors_are_syntax_errors(src):
    assert validate_file("old.py", src)[0] is Status.SYNTAX_ERROR


@pytest.mark.parametrize("raw", [b"", b"   \n\n"])
def test_empty_files(raw):
    assert validate_file("e.py", raw)[0] is Status.EMPTY


@pytest.mark.parametrize("raw", [b"x = 1\x00\n", b"x = '\xe9'\n"])
def test_undecodable_files(raw):
    assert validate_file("d.py", raw)[0] is Status.DECODE_ERROR


def test_coding_cookie_and_bom_are_honoured():
    latin = b"# -*- coding: latin-1 -*-\nx = '\xe9'\n"
    assert validate_file("l.py", latin)[0] is Status.OK
    status, text, _ = validate_file("b.py", b"\xef\xbb\xbfx = 1\n")
    assert status is Status.OK and text == "x = 1\n"


def test_crlf_and_cr_become_lf():
    _, text, _ = validate_file("c.py", b"x = 1\r\ny = 2\rz = 3\n")
    assert text == "x = 1\ny = 2\nz = 3\n"


def test_invalid_escape_warning_is_not_an_error():
    assert validate_file("w.py", b"x = '\\d+'\n")[0] is Status.OK
