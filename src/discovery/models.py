"""
Typed dataclasses for the page type discovery pipeline.
No imports beyond stdlib. No methods beyond __init__.
Every component communicates exclusively through these types.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional


# ── Fingerprint ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class PageFingerprint:
    """
    Content-based feature vector for a single page.
    All features are computed from extracted text — independent of x/y layout.
    The boolean bitmap value is used for fast identity hashing.
    """

    has_uuid: bool
    has_date: bool
    has_timezone: bool
    has_star_marker: bool
    has_small_enum: bool
    has_agency: bool
    has_integer: bool
    has_free_text: bool
    text_block_count: int
    unique_text_ratio: float
    avg_text_length: float

    @property
    def bitmap(self) -> int:
        """Pack 8 booleans into a single integer for hashing/grouping."""
        return (
            (int(self.has_uuid) << 0)
            | (int(self.has_date) << 1)
            | (int(self.has_timezone) << 2)
            | (int(self.has_star_marker) << 3)
            | (int(self.has_small_enum) << 4)
            | (int(self.has_agency) << 5)
            | (int(self.has_integer) << 6)
            | (int(self.has_free_text) << 7)
        )


# ── Page sample ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SampledPage:
    """A single page sampled from the PDF for discovery."""
    page_number: int
    fingerprint: PageFingerprint
    text_blocks: list[tuple[float, float, list[str]]]  # (x, y, [strings])


# ── Clustering / type discovery ───────────────────────────────────────

@dataclass(frozen=True)
class PageTypeGroup:
    """
    A discovered page type: all pages sharing the same boolean fingerprint.
    If future expansion requires advanced clustering, replace the grouping
    logic in type_discoverer.py — this data type remains the same.
    """
    type_id: int
    bitmap: int
    sampled_pages: list[SampledPage]

    @property
    def page_count(self) -> int:
        return len(self.sampled_pages)

    @property
    def sample_page_numbers(self) -> list[int]:
        return [p.page_number for p in self.sampled_pages]


@dataclass(frozen=True)
class TypeDiscoveryResult:
    """
    Strategy-agnostic result of page type discovery.
    Currently uses bitmap hashing. The `strategy` field documents
    the method so future clustering approaches are traceable.
    """
    strategy: str  # "bitmap_hashing" | "kmeans_silhouette" | ...
    groups: list[PageTypeGroup]
    total_pages_sampled: int
    total_types_found: int
    unclassified_pages: list[SampledPage]  # pages with no matching group


# ── Column and type profile ───────────────────────────────────────────

@dataclass(frozen=True)
class ColumnInfo:
    name: str
    x_center: float
    x_min: float
    x_max: float
    data_type: str  # "uuid" | "datetime" | "integer" | "enum" | "text"
    presence: str   # "constant" | "intermittent"
    appearance_rate: float  # 0.0–1.0, fraction of pages this column appears on
    sample_values: list[str]


@dataclass(frozen=True)
class TypeProfile:
    type_id: int
    semantic_label: str  # e.g. "Agency Roster", "Time-Series Events"
    estimated_page_count: int
    rows_per_page: int
    has_header: bool
    columns: list[ColumnInfo]


# ── Arrangement ───────────────────────────────────────────────────────

class ArrangementKind(Enum):
    CONTIGUOUS_BLOCKS = auto()
    REPEATING_CYCLE = auto()
    IRREGULAR = auto()


@dataclass(frozen=True)
class PageRange:
    start: int
    end: int
    type_id: int


@dataclass(frozen=True)
class ArrangementMap:
    kind: ArrangementKind
    blocks: Optional[list[PageRange]] = None
    cycle_period: Optional[int] = None
    cycle_pattern: Optional[list[int]] = None
    confidence: float = 1.0  # 0.0–1.0, how confident the detection is


# ── File-level schema ─────────────────────────────────────────────────

@dataclass
class FileSchema:
    file_name: str
    total_pages: int
    types: list[TypeProfile]
    arrangement: ArrangementMap
    warnings: list[str] = field(default_factory=list)
    verdict: str = "needs_review"  # "go" | "needs_review" | "no_go"
    unknown_pages: int = 0
