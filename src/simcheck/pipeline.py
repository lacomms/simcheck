"""Per-file preparation: validate, normalize, hash. Later phases add IDF, winnowing, scoring."""

import tokenize

from simcheck.models import FileRecord, Settings, Status, min_tokens
from simcheck.ngrams import build_hashes
from simcheck.tokens import normalize_text
from simcheck.validate import validate_file


def prepare_file(file_id: str, name: str, raw: bytes, settings: Settings) -> FileRecord:
    """Run Increment 1 on one file. The record's status says whether it can be compared (D7)."""
    record = FileRecord(file_id=file_id, name=name)
    status, text, message = validate_file(name, raw)
    if status is not Status.OK:
        record.status, record.message = status, message
        return record
    try:
        record.tokens, record.lines = normalize_text(text)
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        record.status, record.message = Status.SYNTAX_ERROR, f"Cannot tokenize: {exc}"
        return record
    n_tok = record.n_tokens
    if n_tok < settings.n:
        record.status = Status.TOO_SHORT_NGRAM
        record.message = f"{n_tok} tokens, fewer than n = {settings.n}; lower n"
    elif n_tok < min_tokens(settings.n, settings.w):
        record.status = Status.TOO_SHORT_WINDOW
        record.message = (
            f"{n_tok} tokens, fewer than n + w - 1 = {min_tokens(settings.n, settings.w)}"
        )
    record.hashes = build_hashes(record.tokens, settings.n)
    return record
