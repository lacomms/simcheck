"""Shared types. Every module passes data in exactly these shapes."""

from dataclasses import dataclass, field
from enum import StrEnum

from simcheck import config

Token = str
TokenList = list[Token]
HashList = list[int]  # 64-bit unsigned ints, in token order
Fingerprints = list[tuple[int, int]]  # (hash, 0-based position in HashList)


class Status(StrEnum):
    OK = "OK"
    NOT_PY = "NOT_PY"
    DECODE_ERROR = "DECODE_ERROR"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    EMPTY = "EMPTY"
    TOO_SHORT_NGRAM = "TOO_SHORT_NGRAM"  # L < n
    TOO_SHORT_WINDOW = "TOO_SHORT_WINDOW"  # n <= L < n + w - 1


def min_tokens(n: int, w: int) -> int:
    """Smallest token count that yields at least one winnowing window (D7)."""
    return n + w - 1


@dataclass(frozen=True)
class Settings:
    n: int = config.DEFAULT_N
    w: int = config.DEFAULT_W
    tau: float | None = None  # set by calibration
    floor: float | None = None  # borderline floor, set by calibration

    def __post_init__(self) -> None:
        if self.n < 1 or self.w < 1:
            raise ValueError("n and w must be at least 1")
        for name in ("tau", "floor"):
            value = getattr(self, name)
            if value is not None and not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1")
        if self.tau is not None and self.floor is not None and self.floor > self.tau:
            raise ValueError("floor must not be above tau")


@dataclass
class FileRecord:
    """Everything the pipeline knows about one uploaded file (filled step by step)."""

    file_id: str
    name: str
    status: Status = Status.OK
    message: str = ""
    tokens: TokenList = field(default_factory=list)  # normalized tokens T'
    lines: list[int] = field(default_factory=list)  # 1-based source line of each token
    hashes: HashList = field(default_factory=list)  # H, one hash per n-gram
    fingerprints: Fingerprints = field(default_factory=list)  # winnowed (hash, position)

    @property
    def n_tokens(self) -> int:
        return len(self.tokens)
