"""Collection-level steps: pick comparable files, compute IDF, winnow each file."""

from dataclasses import dataclass, field

from simcheck.config import MIN_COMPARABLE_FILES
from simcheck.idf import build_idf
from simcheck.models import FileRecord, Settings, Status
from simcheck.winnow import winnow

COMPARABLE = (Status.OK,)


@dataclass
class Collection:
    """Result of Increment 2 for one upload."""

    comparable: list[FileRecord] = field(default_factory=list)
    skipped: list[FileRecord] = field(default_factory=list)  # shown in "Not compared"
    idf: dict[int, float] = field(default_factory=dict)
    df: dict[int, int] = field(default_factory=dict)

    @property
    def n_files(self) -> int:
        return len(self.comparable)


def build_collection(records: list[FileRecord], settings: Settings) -> Collection:
    """Split records, compute IDF over the comparable ones, then winnow them (D1, D7, D10)."""
    col = Collection()
    for rec in records:
        (col.comparable if rec.status in COMPARABLE else col.skipped).append(rec)
    if col.n_files < MIN_COMPARABLE_FILES:
        raise ValueError(
            f"Need at least {MIN_COMPARABLE_FILES} comparable files, got {col.n_files}"
        )
    col.idf, df = build_idf([r.hashes for r in col.comparable])
    col.df = dict(df)
    for rec in col.comparable:
        rec.fingerprints = winnow(rec.hashes, settings.w)
    return col
