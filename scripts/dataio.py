"""Shared helpers for the dataset scripts (Phase 1). Standard library only."""

import ast
import csv
import hashlib
import io
import tokenize
import warnings
from pathlib import Path

MIN_TOKENS = 60  # A7: shorter files are dropped
MAX_LINES = 400  # A7
MAX_BYTES = 100_000  # A7
CAL_PERCENT = 50  # A8: share of groups (problems) sent to calibration
SKIP_TYPES = {tokenize.COMMENT, tokenize.NL, tokenize.ENCODING, tokenize.ENDMARKER}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def decode_source(raw: bytes) -> str | None:
    """Decode bytes with the file's own encoding cookie or BOM. None if impossible."""
    if b"\x00" in raw:
        return None
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        return raw.decode(encoding).replace("\r\n", "\n")
    except (SyntaxError, UnicodeDecodeError, LookupError):
        return None


def count_tokens(text: str) -> int:
    try:
        return sum(
            1
            for t in tokenize.generate_tokens(io.StringIO(text).readline)
            if t.type not in SKIP_TYPES
        )
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return 0


def keep_reason(raw: bytes, min_tokens: int = MIN_TOKENS) -> tuple[str, str | None]:
    """Return ('ok', text) or (reason_code, None)."""
    if len(raw) > MAX_BYTES:
        return "too_big", None
    text = decode_source(raw)
    if text is None:
        return "decode_error", None
    if text.count("\n") + 1 > MAX_LINES:
        return "too_many_lines", None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            ast.parse(text)
        except (SyntaxError, ValueError, RecursionError):
            return "syntax_error", None
    if count_tokens(text) < min_tokens:
        return "too_few_tokens", None
    return "ok", text


def split_of(group_id: str) -> str:
    """Deterministic split by group (problem or repository), never by file."""
    bucket = int(hashlib.sha256(group_id.encode()).hexdigest()[:8], 16) % 100
    return "calibration" if bucket < CAL_PERCENT else "evaluation"


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_interim(
    items, interim_root: Path, source: str, min_tokens: int = MIN_TOKENS
) -> dict[str, int]:
    """items: iterable of (group_id, item_id, raw_bytes). Writes filtered files and an index."""
    seen: set[str] = set()
    rows: list[dict] = []
    counts: dict[str, int] = {}
    for group_id, item_id, raw in items:
        reason, text = keep_reason(raw, min_tokens)
        if text is not None:
            digest = sha256_text(text)
            if digest in seen:
                reason, text = "duplicate", None
            else:
                seen.add(digest)
        counts[reason] = counts.get(reason, 0) + 1
        if text is None:
            continue
        rel = Path(source) / group_id.replace("/", "__") / f"{item_id}.py"
        out = interim_root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(text.encode("utf-8"))
        rows.append(
            {
                "source": source,
                "group_id": group_id,
                "item_id": item_id,
                "relpath": rel.as_posix(),
                "sha256": sha256_text(text),
                "n_tokens": count_tokens(text),
                "n_lines": text.count("\n") + 1,
            }
        )
    fields = ["source", "group_id", "item_id", "relpath", "sha256", "n_tokens", "n_lines"]
    write_csv(interim_root / f"{source}_index.csv", fields, rows)
    return counts
