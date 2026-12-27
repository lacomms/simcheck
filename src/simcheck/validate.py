"""File validation: .py only, decodable, parses with ast (Table 3, Figure 4 decoder)."""

import ast
import io
import tokenize
import warnings

from simcheck.models import Status


def decode_bytes(raw: bytes) -> str:
    """Decode with the BOM or coding cookie; return text with LF line endings.

    Raises UnicodeDecodeError, LookupError or SyntaxError when the encoding is unusable.
    """
    encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
    text = raw.decode(encoding)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def validate_file(name: str, raw: bytes) -> tuple[Status, str, str]:
    """Return (status, text, message). text is empty unless status is OK."""
    if not name.lower().endswith(".py"):
        return Status.NOT_PY, "", "Only .py files are read"
    if b"\x00" in raw:
        return Status.DECODE_ERROR, "", "File contains null bytes"
    try:
        text = decode_bytes(raw)
    except (UnicodeDecodeError, LookupError, SyntaxError) as exc:
        return Status.DECODE_ERROR, "", f"Cannot decode file: {exc}"
    if not text.strip():
        return Status.EMPTY, "", "File is empty"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(text, filename=name)
    except SyntaxError as exc:
        where = f"line {exc.lineno}" if exc.lineno else "unknown line"
        return Status.SYNTAX_ERROR, "", f"Syntax error at {where}: {exc.msg}"
    except (ValueError, RecursionError, MemoryError) as exc:
        return Status.SYNTAX_ERROR, "", f"Cannot parse file: {type(exc).__name__}"
    return Status.OK, text, ""
